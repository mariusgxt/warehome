from warehome.domain.models import Compartment, StorageUnit


class LocationResolver:
    """Builds human readable paths like "Kallax > B2 > Box blue > Screws".

    Takes a snapshot of units and compartments so a whole search or item list
    resolves without one query per row.
    """

    _max_depth = 10  # guards against accidental cycles between nested units

    def __init__(self, storage_units: list[StorageUnit]):
        self.units_by_id = {storage_unit.unit_id: storage_unit for storage_unit in storage_units}
        self.compartments_by_id: dict[int, Compartment] = {
            compartment.compartment_id: compartment
            for storage_unit in storage_units
            for compartment in storage_unit.compartments
        }

    def unit_path(self, unit_id: int) -> list[str]:
        path_parts: list[str] = []
        unit_current = self.units_by_id.get(unit_id)
        depth_counter = 0
        while unit_current is not None and depth_counter < self._max_depth:
            path_parts.insert(0, unit_current.unit_name)
            parent_compartment = self.compartments_by_id.get(unit_current.parent_compartment_id or -1)
            if parent_compartment is None:
                break
            path_parts.insert(0, parent_compartment.compartment_label)
            unit_current = self.units_by_id.get(parent_compartment.unit_id)
            depth_counter += 1
        return path_parts

    def compartment_path(self, compartment_id: int | None) -> list[str]:
        compartment = self.compartments_by_id.get(compartment_id or -1)
        if compartment is None:
            return []
        return [*self.unit_path(compartment.unit_id), compartment.compartment_label]

    def unit_of_compartment(self, compartment_id: int | None) -> int | None:
        compartment = self.compartments_by_id.get(compartment_id or -1)
        return compartment.unit_id if compartment else None
