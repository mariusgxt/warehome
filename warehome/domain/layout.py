from collections.abc import Iterable

from warehome.domain.models import CompartmentIn


class LayoutError(ValueError):
    pass


class GridLayout:
    """Checks that compartments fit into a unit's grid without overlapping.

    Kept separate from the repositories so the same rules can later run in an
    import step or a 3D placement view without touching the database.
    """

    def __init__(self, layout_columns: int, layout_rows: int):
        self.layout_columns = layout_columns
        self.layout_rows = layout_rows

    @staticmethod
    def cells_of(compartment: CompartmentIn) -> set[tuple[int, int]]:
        return {
            (cell_row, cell_column)
            for cell_row in range(compartment.compartment_row, compartment.compartment_row + compartment.compartment_row_span)
            for cell_column in range(
                compartment.compartment_column, compartment.compartment_column + compartment.compartment_column_span
            )
        }

    def check_fits(self, compartment: CompartmentIn) -> None:
        compartment_last_row = compartment.compartment_row + compartment.compartment_row_span - 1
        compartment_last_column = compartment.compartment_column + compartment.compartment_column_span - 1
        if compartment_last_row > self.layout_rows or compartment_last_column > self.layout_columns:
            raise LayoutError(
                f"'{compartment.compartment_label}' does not fit into a {self.layout_columns}x{self.layout_rows} grid"
            )

    def check_no_overlap(self, compartment: CompartmentIn, other_compartments: Iterable[CompartmentIn]) -> None:
        compartment_cells = self.cells_of(compartment)
        for other_compartment in other_compartments:
            if compartment_cells & self.cells_of(other_compartment):
                raise LayoutError(
                    f"'{compartment.compartment_label}' overlaps '{other_compartment.compartment_label}'"
                )

    def validate(self, compartment: CompartmentIn, other_compartments: Iterable[CompartmentIn]) -> None:
        self.check_fits(compartment)
        self.check_no_overlap(compartment, other_compartments)

    def free_cells(self, compartments: Iterable[CompartmentIn]) -> list[tuple[int, int]]:
        layout_taken: set[tuple[int, int]] = set()
        for compartment in compartments:
            layout_taken |= self.cells_of(compartment)
        return [
            (cell_row, cell_column)
            for cell_row in range(1, self.layout_rows + 1)
            for cell_column in range(1, self.layout_columns + 1)
            if (cell_row, cell_column) not in layout_taken
        ]
