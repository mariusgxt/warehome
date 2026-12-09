from dataclasses import asdict, dataclass

from warehome.domain.models import UnitKind


@dataclass(frozen=True)
class UnitPreset:
    """Starting point for common furniture. Sizes are outer dimensions in cm, meant for the later room view."""

    preset_key: str
    preset_name: str
    unit_kind: UnitKind
    unit_columns: int
    unit_rows: int
    preset_width_cm: float | None = None
    preset_height_cm: float | None = None
    preset_depth_cm: float | None = None

    def as_dict(self) -> dict:
        preset_data = asdict(self)
        preset_data["unit_kind"] = self.unit_kind.value
        return preset_data


DEFAULT_PRESETS: tuple[UnitPreset, ...] = (
    UnitPreset("small_parts_4x10", "Kleinteilemagazin 4x10", UnitKind.drawer_unit, 4, 10),
    UnitPreset("kallax_1x4", "IKEA Kallax 1x4", UnitKind.shelf, 1, 4, 42, 147, 39),
    UnitPreset("kallax_2x2", "IKEA Kallax 2x2", UnitKind.shelf, 2, 2, 77, 77, 39),
    UnitPreset("kallax_2x4", "IKEA Kallax 2x4", UnitKind.shelf, 2, 4, 77, 147, 39),
    UnitPreset("kallax_4x4", "IKEA Kallax 4x4", UnitKind.shelf, 4, 4, 147, 147, 39),
    UnitPreset("alex_5", "IKEA Alex (5 Schubladen)", UnitKind.drawer_unit, 1, 5, 36, 70, 58),
    UnitPreset("alex_9", "IKEA Alex (9 Schubladen)", UnitKind.drawer_unit, 1, 9, 36, 116, 58),
    UnitPreset("box", "Kiste / Box", UnitKind.box, 1, 1),
)


class PresetCatalog:
    def __init__(self, catalog_presets: tuple[UnitPreset, ...] = DEFAULT_PRESETS):
        self.catalog_presets = {preset.preset_key: preset for preset in catalog_presets}

    def list_presets(self) -> list[dict]:
        return [preset.as_dict() for preset in self.catalog_presets.values()]

    def get(self, preset_key: str) -> UnitPreset | None:
        return self.catalog_presets.get(preset_key)
