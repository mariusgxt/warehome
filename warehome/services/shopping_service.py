from warehome.domain.models import LowStockSuggestion, ShoppingOverview
from warehome.repositories.items import ItemRepository
from warehome.repositories.shopping import ShoppingRepository


class ShoppingService:
    """Combines the manual shopping list with suggestions for items below their minimum stock."""

    def __init__(self, shopping_repository: ShoppingRepository, item_repository: ItemRepository):
        self.shopping_repository = shopping_repository
        self.item_repository = item_repository

    def overview(self) -> ShoppingOverview:
        shopping_entries = self.shopping_repository.list_all()
        open_item_ids = {entry.item_id for entry in shopping_entries if entry.item_id is not None and not entry.entry_done}
        shopping_suggestions = [
            LowStockSuggestion(
                item_id=item.item_id,
                item_name=item.item_name,
                item_quantity=item.item_quantity,
                item_min_quantity=item.item_min_quantity,
                suggestion_quantity=item.item_min_quantity - item.item_quantity,
                suggestion_on_list=item.item_id in open_item_ids,
            )
            for item in self.item_repository.list()
            if item.item_is_low
        ]
        return ShoppingOverview(shopping_entries=shopping_entries, shopping_suggestions=shopping_suggestions)

    def as_text(self) -> str:
        open_entries = [entry for entry in self.shopping_repository.list_all() if not entry.entry_done]
        return "\n".join(
            f"{entry.entry_quantity}x {entry.entry_name}" + (f" ({entry.entry_note})" if entry.entry_note else "")
            for entry in open_entries
        )
