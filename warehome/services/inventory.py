from warehome.domain.models import Item, ItemKind, ItemOut
from warehome.repositories.items import ItemRepository
from warehome.repositories.storage_units import StorageUnitRepository
from warehome.services.locations import LocationResolver


class InventoryService:
    """Read side for items: enriches raw items with location and stock state for the UI."""

    def __init__(self, item_repository: ItemRepository, unit_repository: StorageUnitRepository):
        self.item_repository = item_repository
        self.unit_repository = unit_repository

    def location_resolver(self) -> LocationResolver:
        return LocationResolver(self.unit_repository.list_all())

    def enrich(self, items: list[Item], location_resolver: LocationResolver | None = None) -> list[ItemOut]:
        location_resolver = location_resolver or self.location_resolver()
        return [
            ItemOut(
                **item.model_dump(),
                item_low_stock=item.item_is_low,
                item_location_path=location_resolver.compartment_path(item.compartment_id),
                unit_id=location_resolver.unit_of_compartment(item.compartment_id),
            )
            for item in items
        ]

    def list_items(self, item_kind: ItemKind | None = None, compartment_id: int | None = None) -> list[ItemOut]:
        return self.enrich(self.item_repository.list(item_kind, compartment_id))

    def get_item(self, item_id: int) -> ItemOut:
        return self.enrich([self.item_repository.get(item_id)])[0]
