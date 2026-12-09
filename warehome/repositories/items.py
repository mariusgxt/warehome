from warehome.domain.models import Attachment, Item, ItemIn, ItemKind
from warehome.repositories.base import NotFoundError, Repository

_ITEM_COLUMNS = (
    "item_kind",
    "item_name",
    "item_keywords",
    "item_quantity",
    "item_min_quantity",
    "item_unit",
    "compartment_id",
    "item_location_note",
    "item_notes",
    "item_url",
    "item_length_mm",
    "item_width_mm",
    "item_height_mm",
)


class AttachmentRepository(Repository):
    def list_for_item(self, item_id: int) -> list[Attachment]:
        attachment_rows = self.database.query_all(
            "SELECT * FROM item_attachments WHERE item_id = ? ORDER BY attachment_id", (item_id,)
        )
        return [Attachment(**dict(row)) for row in attachment_rows]

    def get_with_stored_name(self, attachment_id: int) -> tuple[Attachment, str]:
        attachment_row = self.database.query_one("SELECT * FROM item_attachments WHERE attachment_id = ?", (attachment_id,))
        if attachment_row is None:
            raise NotFoundError(f"attachment {attachment_id}")
        return Attachment(**dict(attachment_row)), attachment_row["attachment_stored_name"]

    def create(
        self, item_id: int, attachment_filename: str, attachment_stored_name: str, attachment_content_type: str, attachment_size_bytes: int
    ) -> Attachment:
        with self.database.transaction() as db_connection:
            db_cursor = db_connection.execute(
                """INSERT INTO item_attachments (item_id, attachment_filename, attachment_stored_name,
                       attachment_content_type, attachment_size_bytes) VALUES (?, ?, ?, ?, ?)""",
                (item_id, attachment_filename, attachment_stored_name, attachment_content_type, attachment_size_bytes),
            )
        return self.get_with_stored_name(db_cursor.lastrowid)[0]

    def stored_names_for_item(self, item_id: int) -> list[str]:
        return [
            row["attachment_stored_name"]
            for row in self.database.query_all("SELECT attachment_stored_name FROM item_attachments WHERE item_id = ?", (item_id,))
        ]

    def delete(self, attachment_id: int) -> None:
        with self.database.transaction() as db_connection:
            db_connection.execute("DELETE FROM item_attachments WHERE attachment_id = ?", (attachment_id,))


class ItemRepository(Repository):
    json_columns = ("item_keywords",)

    def __init__(self, database, attachment_repository: AttachmentRepository):
        super().__init__(database)
        self.attachment_repository = attachment_repository

    def _hydrate(self, item_row) -> Item:
        item_data = self.row_to_dict(item_row)
        item_data["item_attachments"] = self.attachment_repository.list_for_item(item_data["item_id"])
        return Item(**item_data)

    def list(self, item_kind: ItemKind | None = None, compartment_id: int | None = None) -> list[Item]:
        filter_clauses: list[str] = []
        filter_params: list = []
        if item_kind is not None:
            filter_clauses.append("item_kind = ?")
            filter_params.append(item_kind.value)
        if compartment_id is not None:
            filter_clauses.append("compartment_id = ?")
            filter_params.append(compartment_id)
        where_sql = f"WHERE {' AND '.join(filter_clauses)}" if filter_clauses else ""
        item_rows = self.database.query_all(f"SELECT * FROM items {where_sql} ORDER BY item_name COLLATE NOCASE", tuple(filter_params))
        return [self._hydrate(row) for row in item_rows]

    def get(self, item_id: int) -> Item:
        item_row = self.database.query_one("SELECT * FROM items WHERE item_id = ?", (item_id,))
        if item_row is None:
            raise NotFoundError(f"item {item_id}")
        return self._hydrate(item_row)

    def _item_values(self, item_in: ItemIn) -> tuple:
        item_data = item_in.model_dump()
        item_data["item_kind"] = item_in.item_kind.value
        item_data["item_keywords"] = self.dump_json(item_in.item_keywords)
        return tuple(item_data[column_name] for column_name in _ITEM_COLUMNS)

    def create(self, item_in: ItemIn) -> Item:
        with self.database.transaction() as db_connection:
            db_cursor = db_connection.execute(
                f"INSERT INTO items ({', '.join(_ITEM_COLUMNS)}) VALUES ({', '.join('?' for _ in _ITEM_COLUMNS)})",
                self._item_values(item_in),
            )
        return self.get(db_cursor.lastrowid)

    def update(self, item_id: int, item_in: ItemIn) -> Item:
        self.get(item_id)
        with self.database.transaction() as db_connection:
            db_connection.execute(
                f"UPDATE items SET {', '.join(f'{column_name} = ?' for column_name in _ITEM_COLUMNS)} WHERE item_id = ?",
                (*self._item_values(item_in), item_id),
            )
        return self.get(item_id)

    def adjust_quantity(self, item_id: int, adjust_delta: int) -> Item:
        item_existing = self.get(item_id)
        item_new_quantity = max(0, (item_existing.item_quantity or 0) + adjust_delta)
        with self.database.transaction() as db_connection:
            db_connection.execute("UPDATE items SET item_quantity = ? WHERE item_id = ?", (item_new_quantity, item_id))
        return self.get(item_id)

    def delete(self, item_id: int) -> None:
        self.get(item_id)
        with self.database.transaction() as db_connection:
            db_connection.execute("DELETE FROM items WHERE item_id = ?", (item_id,))
