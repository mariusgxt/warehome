import json
from pathlib import Path

from warehome.db import Database
from warehome.domain.models import CompartmentIn, ItemIn, RoomIn, ShoppingEntryIn, StorageUnitIn
from warehome.repositories.items import ItemRepository
from warehome.repositories.rooms import RoomRepository
from warehome.repositories.shopping import ShoppingRepository
from warehome.repositories.storage_units import CompartmentRepository, StorageUnitRepository

BACKUP_FORMAT = "warehome-backup"
BACKUP_VERSION = 1
EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "data" / "examples"


class BackupService:
    """Exports and imports the inventory as one nested JSON document.

    The nested shape (unit > compartments > items) is easy to write by hand,
    which is why bundled examples use the very same format. Database ids are
    replaced by *_ref keys so a file can be merged into any existing database.
    Attachment files are not part of the JSON; back up the attachments folder separately.
    """

    def __init__(
        self,
        database: Database,
        unit_repository: StorageUnitRepository,
        compartment_repository: CompartmentRepository,
        item_repository: ItemRepository,
        shopping_repository: ShoppingRepository,
        room_repository: RoomRepository,
    ):
        self.database = database
        self.unit_repository = unit_repository
        self.compartment_repository = compartment_repository
        self.item_repository = item_repository
        self.shopping_repository = shopping_repository
        self.room_repository = room_repository

    def export_data(self) -> dict:
        all_items = self.item_repository.list()
        items_by_compartment: dict[int | None, list] = {}
        for item in all_items:
            items_by_compartment.setdefault(item.compartment_id, []).append(
                item.model_dump(mode="json", exclude={"item_id", "compartment_id", "item_attachments"})
            )
        exported_units = []
        for storage_unit in self.unit_repository.list_all():
            unit_data = storage_unit.model_dump(mode="json", exclude={"unit_id", "compartments", "parent_compartment_id"})
            unit_data["unit_ref"] = storage_unit.unit_id
            unit_data["parent_compartment_ref"] = storage_unit.parent_compartment_id
            if unit_data.get("unit_placement"):
                unit_data["unit_placement"]["placement_room_ref"] = unit_data["unit_placement"].pop("placement_room_id")
            unit_data["compartments"] = [
                {
                    **compartment.model_dump(mode="json", exclude={"compartment_id", "unit_id", "compartment_item_count"}),
                    "compartment_ref": compartment.compartment_id,
                    "items": items_by_compartment.get(compartment.compartment_id, []),
                }
                for compartment in storage_unit.compartments
            ]
            exported_units.append(unit_data)
        return {
            "format": BACKUP_FORMAT,
            "version": BACKUP_VERSION,
            "rooms": [
                {**room.model_dump(mode="json", exclude={"room_id"}), "room_ref": room.room_id}
                for room in self.room_repository.list_all()
            ],
            "units": exported_units,
            "loose_items": items_by_compartment.get(None, []),
            "shopping_entries": [
                entry.model_dump(mode="json", exclude={"entry_id", "entry_created_at", "item_id"})
                for entry in self.shopping_repository.list_all()
            ],
        }

    def clear_all(self) -> None:
        with self.database.transaction() as db_connection:
            for table_name in ("shopping_entries", "item_attachments", "items", "storage_units", "compartments", "rooms"):
                db_connection.execute(f"DELETE FROM {table_name}")

    def import_data(self, backup_data: dict, import_replace: bool = False) -> dict:
        if backup_data.get("format") != BACKUP_FORMAT:
            raise ValueError("not a warehome backup file")
        if import_replace:
            self.clear_all()
        compartment_ids_by_ref: dict = {}
        units_with_parent: list[tuple[int, StorageUnitIn, object]] = []
        import_counts = {"rooms": 0, "units": 0, "compartments": 0, "items": 0, "shopping_entries": 0}
        room_ids_by_ref: dict = {}
        for room_data in backup_data.get("rooms", []):
            room = self.room_repository.create(RoomIn(**{key: value for key, value in room_data.items() if key in RoomIn.model_fields}))
            room_ids_by_ref[room_data.get("room_ref")] = room.room_id
            import_counts["rooms"] += 1
        for unit_data in backup_data.get("units", []):
            unit_fields = {key: value for key, value in unit_data.items() if key in StorageUnitIn.model_fields and key != "parent_compartment_id"}
            if unit_fields.get("unit_placement"):
                placement_data = dict(unit_fields["unit_placement"])
                placement_data["placement_room_id"] = room_ids_by_ref.get(placement_data.pop("placement_room_ref", None))
                unit_fields["unit_placement"] = placement_data
            unit_in = StorageUnitIn(**unit_fields)
            storage_unit = self.unit_repository.create(unit_in)
            import_counts["units"] += 1
            if unit_data.get("parent_compartment_ref") is not None:
                units_with_parent.append((storage_unit.unit_id, unit_in, unit_data["parent_compartment_ref"]))
            for compartment_data in unit_data.get("compartments", []):
                compartment = self.compartment_repository.create(
                    storage_unit.unit_id,
                    CompartmentIn(**{key: value for key, value in compartment_data.items() if key in CompartmentIn.model_fields}),
                )
                import_counts["compartments"] += 1
                if compartment_data.get("compartment_ref") is not None:
                    compartment_ids_by_ref[compartment_data["compartment_ref"]] = compartment.compartment_id
                for item_data in compartment_data.get("items", []):
                    self.item_repository.create(ItemIn(**{**item_data, "compartment_id": compartment.compartment_id}))
                    import_counts["items"] += 1
        # Parents are linked last because a box may be listed before the shelf it stands in.
        for unit_id, unit_in, parent_ref in units_with_parent:
            if parent_ref in compartment_ids_by_ref:
                self.unit_repository.update(unit_id, unit_in.model_copy(update={"parent_compartment_id": compartment_ids_by_ref[parent_ref]}))
        for item_data in backup_data.get("loose_items", []):
            self.item_repository.create(ItemIn(**{**item_data, "compartment_id": None}))
            import_counts["items"] += 1
        for entry_data in backup_data.get("shopping_entries", []):
            self.shopping_repository.create(ShoppingEntryIn(**entry_data))
            import_counts["shopping_entries"] += 1
        return import_counts

    @staticmethod
    def list_examples() -> list[dict]:
        example_list = []
        for example_path in sorted(EXAMPLES_DIR.glob("*.json")):
            example_data = json.loads(example_path.read_text(encoding="utf-8"))
            example_list.append({"example_key": example_path.stem, "example_title": example_data.get("title", example_path.stem)})
        return example_list

    def load_example(self, example_key: str) -> dict:
        example_path = EXAMPLES_DIR / f"{Path(example_key).name}.json"
        if not example_path.exists():
            raise LookupError(f"example {example_key}")
        return self.import_data(json.loads(example_path.read_text(encoding="utf-8")))
