from warehome.domain.layout import GridLayout
from warehome.domain.models import CompartmentIn, StorageUnit, StorageUnitCreate, StorageUnitIn
from warehome.repositories.storage_units import CompartmentRepository, StorageUnitRepository


class UnitService:
    def __init__(self, unit_repository: StorageUnitRepository, compartment_repository: CompartmentRepository):
        self.unit_repository = unit_repository
        self.compartment_repository = compartment_repository

    @staticmethod
    def default_label(unit_columns: int, cell_row: int, cell_column: int) -> str:
        # Spreadsheet style "B3" reads naturally on a grid; single columns (drawer towers) just count.
        if unit_columns == 1:
            return str(cell_row)
        return f"{chr(ord('A') + cell_column - 1)}{cell_row}" if unit_columns <= 26 else f"{cell_column}/{cell_row}"

    def create(self, unit_create: StorageUnitCreate) -> StorageUnit:
        storage_unit = self.unit_repository.create(StorageUnitIn(**unit_create.model_dump(exclude={"unit_fill_compartments"})))
        if unit_create.unit_fill_compartments:
            self.fill_free_cells(storage_unit.unit_id)
        return self.unit_repository.get(storage_unit.unit_id)

    def fill_free_cells(self, unit_id: int) -> StorageUnit:
        storage_unit = self.unit_repository.get(unit_id)
        unit_layout = GridLayout(storage_unit.unit_columns, storage_unit.unit_rows)
        for cell_row, cell_column in unit_layout.free_cells(storage_unit.compartments):
            self.compartment_repository.create(
                unit_id,
                CompartmentIn(
                    compartment_label=self.default_label(storage_unit.unit_columns, cell_row, cell_column),
                    compartment_row=cell_row,
                    compartment_column=cell_column,
                ),
            )
        return self.unit_repository.get(unit_id)
