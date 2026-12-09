from warehome.domain.layout import GridLayout, LayoutError
from warehome.domain.models import Compartment, CompartmentIn, StorageUnit, StorageUnitIn
from warehome.repositories.base import NotFoundError, Repository


class CompartmentRepository(Repository):
    json_columns = ("compartment_keywords",)

    _select_sql = """
        SELECT c.*, (SELECT COUNT(*) FROM items i WHERE i.compartment_id = c.compartment_id) AS compartment_item_count
        FROM compartments c
    """

    def list_for_unit(self, unit_id: int) -> list[Compartment]:
        compartment_rows = self.database.query_all(
            self._select_sql + " WHERE c.unit_id = ? ORDER BY c.compartment_row, c.compartment_column", (unit_id,)
        )
        return [Compartment(**self.row_to_dict(row)) for row in compartment_rows]

    def list_all(self) -> list[Compartment]:
        return [Compartment(**self.row_to_dict(row)) for row in self.database.query_all(self._select_sql)]

    def get(self, compartment_id: int) -> Compartment:
        compartment_row = self.database.query_one(self._select_sql + " WHERE c.compartment_id = ?", (compartment_id,))
        if compartment_row is None:
            raise NotFoundError(f"compartment {compartment_id}")
        return Compartment(**self.row_to_dict(compartment_row))

    def _layout_for(self, unit_id: int) -> GridLayout:
        unit_row = self.database.query_one("SELECT unit_columns, unit_rows FROM storage_units WHERE unit_id = ?", (unit_id,))
        if unit_row is None:
            raise NotFoundError(f"unit {unit_id}")
        return GridLayout(unit_row["unit_columns"], unit_row["unit_rows"])

    def create(self, unit_id: int, compartment_in: CompartmentIn) -> Compartment:
        self._layout_for(unit_id).validate(compartment_in, self.list_for_unit(unit_id))
        with self.database.transaction() as db_connection:
            db_cursor = db_connection.execute(
                """INSERT INTO compartments (unit_id, compartment_label, compartment_row, compartment_column,
                       compartment_row_span, compartment_column_span, compartment_keywords, compartment_notes,
                       compartment_value_min, compartment_value_max, compartment_value_unit)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    unit_id,
                    compartment_in.compartment_label,
                    compartment_in.compartment_row,
                    compartment_in.compartment_column,
                    compartment_in.compartment_row_span,
                    compartment_in.compartment_column_span,
                    self.dump_json(compartment_in.compartment_keywords),
                    compartment_in.compartment_notes,
                    compartment_in.compartment_value_min,
                    compartment_in.compartment_value_max,
                    compartment_in.compartment_value_unit,
                ),
            )
        return self.get(db_cursor.lastrowid)

    def update(self, compartment_id: int, compartment_in: CompartmentIn) -> Compartment:
        compartment_existing = self.get(compartment_id)
        compartment_siblings = [
            sibling for sibling in self.list_for_unit(compartment_existing.unit_id) if sibling.compartment_id != compartment_id
        ]
        self._layout_for(compartment_existing.unit_id).validate(compartment_in, compartment_siblings)
        with self.database.transaction() as db_connection:
            db_connection.execute(
                """UPDATE compartments SET compartment_label = ?, compartment_row = ?, compartment_column = ?,
                       compartment_row_span = ?, compartment_column_span = ?, compartment_keywords = ?,
                       compartment_notes = ?, compartment_value_min = ?, compartment_value_max = ?,
                       compartment_value_unit = ?
                   WHERE compartment_id = ?""",
                (
                    compartment_in.compartment_label,
                    compartment_in.compartment_row,
                    compartment_in.compartment_column,
                    compartment_in.compartment_row_span,
                    compartment_in.compartment_column_span,
                    self.dump_json(compartment_in.compartment_keywords),
                    compartment_in.compartment_notes,
                    compartment_in.compartment_value_min,
                    compartment_in.compartment_value_max,
                    compartment_in.compartment_value_unit,
                    compartment_id,
                ),
            )
        return self.get(compartment_id)

    def delete(self, compartment_id: int) -> None:
        self.get(compartment_id)
        with self.database.transaction() as db_connection:
            db_connection.execute("DELETE FROM compartments WHERE compartment_id = ?", (compartment_id,))


class StorageUnitRepository(Repository):
    json_columns = ("unit_placement",)

    def __init__(self, database, compartment_repository: CompartmentRepository):
        super().__init__(database)
        self.compartment_repository = compartment_repository

    def _hydrate(self, unit_row) -> StorageUnit:
        unit_data = self.row_to_dict(unit_row)
        unit_data["compartments"] = self.compartment_repository.list_for_unit(unit_data["unit_id"])
        return StorageUnit(**unit_data)

    def list_all(self) -> list[StorageUnit]:
        unit_rows = self.database.query_all("SELECT * FROM storage_units ORDER BY unit_sort_order, unit_id")
        return [self._hydrate(row) for row in unit_rows]

    def get(self, unit_id: int) -> StorageUnit:
        unit_row = self.database.query_one("SELECT * FROM storage_units WHERE unit_id = ?", (unit_id,))
        if unit_row is None:
            raise NotFoundError(f"unit {unit_id}")
        return self._hydrate(unit_row)

    def _unit_values(self, unit_in: StorageUnitIn) -> tuple:
        return (
            unit_in.unit_name,
            unit_in.unit_kind.value,
            unit_in.unit_preset,
            unit_in.unit_columns,
            unit_in.unit_rows,
            unit_in.unit_description,
            unit_in.unit_sort_order,
            self.dump_json(unit_in.unit_placement.model_dump()) if unit_in.unit_placement else None,
            unit_in.parent_compartment_id,
        )

    def create(self, unit_in: StorageUnitIn) -> StorageUnit:
        with self.database.transaction() as db_connection:
            db_cursor = db_connection.execute(
                """INSERT INTO storage_units (unit_name, unit_kind, unit_preset, unit_columns, unit_rows,
                       unit_description, unit_sort_order, unit_placement, parent_compartment_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                self._unit_values(unit_in),
            )
        return self.get(db_cursor.lastrowid)

    def update(self, unit_id: int, unit_in: StorageUnitIn) -> StorageUnit:
        unit_existing = self.get(unit_id)
        # Shrinking the grid must not cut off existing compartments.
        unit_layout = GridLayout(unit_in.unit_columns, unit_in.unit_rows)
        for compartment in unit_existing.compartments:
            unit_layout.check_fits(compartment)
        if unit_in.parent_compartment_id is not None:
            parent_compartment = self.compartment_repository.get(unit_in.parent_compartment_id)
            if parent_compartment.unit_id == unit_id:
                raise LayoutError("a unit cannot be stored inside itself")
        with self.database.transaction() as db_connection:
            db_connection.execute(
                """UPDATE storage_units SET unit_name = ?, unit_kind = ?, unit_preset = ?, unit_columns = ?,
                       unit_rows = ?, unit_description = ?, unit_sort_order = ?, unit_placement = ?,
                       parent_compartment_id = ?
                   WHERE unit_id = ?""",
                (*self._unit_values(unit_in), unit_id),
            )
        return self.get(unit_id)

    def delete(self, unit_id: int) -> None:
        self.get(unit_id)
        with self.database.transaction() as db_connection:
            db_connection.execute("DELETE FROM storage_units WHERE unit_id = ?", (unit_id,))
