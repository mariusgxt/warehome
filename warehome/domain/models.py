"""API and domain models.

Field names carry their entity as prefix (unit_name, item_name, ...) so a field
means the same thing in SQL, Python and the browser without renaming layers.
"""

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class UnitKind(str, Enum):
    shelf = "shelf"
    cabinet = "cabinet"
    drawer_unit = "drawer_unit"
    box = "box"
    other = "other"


class ItemKind(str, Enum):
    part = "part"
    tool = "tool"


def _clean_keywords(raw_keywords: list[str]) -> list[str]:
    keyword_seen: set[str] = set()
    keyword_result: list[str] = []
    for keyword_raw in raw_keywords:
        keyword_text = keyword_raw.strip()
        if keyword_text and keyword_text.lower() not in keyword_seen:
            keyword_seen.add(keyword_text.lower())
            keyword_result.append(keyword_text)
    return keyword_result


class UnitPlacement(BaseModel):
    """Where a unit stands in a room.

    x/y are the distances of the unit's footprint from the left and the back wall,
    measured after rotation, because that is what you get with a tape measure.
    Rotation turns the front: 0 faces into the room, 90 faces right, 180 the back wall, 270 left.
    """

    placement_room_id: int | None = None
    placement_x_cm: float = 0
    placement_y_cm: float = 0
    placement_z_cm: float = 0
    placement_rotation_deg: float = 0
    placement_width_cm: float | None = None
    placement_depth_cm: float | None = None
    placement_height_cm: float | None = None


class RoomIn(BaseModel):
    room_name: str = Field(min_length=1, max_length=200)
    room_width_cm: float = Field(gt=0)
    room_depth_cm: float = Field(gt=0)
    room_height_cm: float = Field(gt=0)
    room_notes: str = ""


class Room(RoomIn):
    room_id: int


class CompartmentIn(BaseModel):
    compartment_label: str = Field(min_length=1, max_length=200)
    compartment_row: int = Field(ge=1)
    compartment_column: int = Field(ge=1)
    compartment_row_span: int = Field(default=1, ge=1)
    compartment_column_span: int = Field(default=1, ge=1)
    compartment_keywords: list[str] = Field(default_factory=list)
    compartment_notes: str = ""
    # Optional value range for sorted stock like resistors: lets "220 Ohm" find "10Ω bis 470Ω".
    compartment_value_min: float | None = None
    compartment_value_max: float | None = None
    compartment_value_unit: str | None = None

    _normalize_keywords = field_validator("compartment_keywords")(_clean_keywords)


class Compartment(CompartmentIn):
    compartment_id: int
    unit_id: int
    compartment_item_count: int = 0


class StorageUnitIn(BaseModel):
    unit_name: str = Field(min_length=1, max_length=200)
    unit_kind: UnitKind = UnitKind.shelf
    unit_preset: str | None = None
    unit_columns: int = Field(ge=1, le=50)
    unit_rows: int = Field(ge=1, le=100)
    unit_description: str = ""
    unit_sort_order: int = 0
    unit_placement: UnitPlacement | None = None
    parent_compartment_id: int | None = None


class StorageUnitCreate(StorageUnitIn):
    # Fill every grid cell with a compartment right away; handy for uniform furniture like Kallax.
    unit_fill_compartments: bool = False


class StorageUnit(StorageUnitIn):
    unit_id: int
    compartments: list[Compartment] = Field(default_factory=list)


class ItemIn(BaseModel):
    item_name: str = Field(min_length=1, max_length=300)
    item_kind: ItemKind = ItemKind.part
    item_keywords: list[str] = Field(default_factory=list)
    item_quantity: int | None = Field(default=None, ge=0)
    item_min_quantity: int | None = Field(default=None, ge=0)
    item_unit: str = ""
    compartment_id: int | None = None
    item_location_note: str = ""
    item_notes: str = ""
    item_url: str = ""
    item_length_mm: float | None = Field(default=None, ge=0)
    item_width_mm: float | None = Field(default=None, ge=0)
    item_height_mm: float | None = Field(default=None, ge=0)

    _normalize_keywords = field_validator("item_keywords")(_clean_keywords)


class Attachment(BaseModel):
    attachment_id: int
    item_id: int
    attachment_filename: str
    attachment_content_type: str
    attachment_size_bytes: int
    attachment_created_at: str


class Item(ItemIn):
    item_id: int
    item_attachments: list[Attachment] = Field(default_factory=list)

    @property
    def item_is_low(self) -> bool:
        if self.item_min_quantity is None or self.item_quantity is None:
            return False
        return self.item_quantity < self.item_min_quantity


class ItemOut(Item):
    """Item plus derived fields the UI needs, kept out of Item so writes never accept them."""

    item_low_stock: bool = False
    item_location_path: list[str] = Field(default_factory=list)
    unit_id: int | None = None


class QuantityAdjust(BaseModel):
    adjust_delta: int


class ShoppingEntryIn(BaseModel):
    entry_name: str = Field(min_length=1, max_length=300)
    entry_quantity: int = Field(default=1, ge=1)
    entry_note: str = ""
    entry_done: bool = False
    item_id: int | None = None


class ShoppingEntry(ShoppingEntryIn):
    entry_id: int
    entry_created_at: str


class LowStockSuggestion(BaseModel):
    item_id: int
    item_name: str
    item_quantity: int
    item_min_quantity: int
    suggestion_quantity: int
    suggestion_on_list: bool


class ShoppingOverview(BaseModel):
    shopping_entries: list[ShoppingEntry]
    shopping_suggestions: list[LowStockSuggestion]


class SearchHit(BaseModel):
    hit_type: str  # "compartment" or "item"
    hit_score: float
    hit_matched_terms: list[str]
    hit_title: str
    hit_location_path: list[str]
    unit_id: int | None = None
    compartment_id: int | None = None
    item_id: int | None = None


class SearchResult(BaseModel):
    search_query: str
    search_hits: list[SearchHit]
