from warehome.domain.models import ShoppingEntry, ShoppingEntryIn
from warehome.repositories.base import NotFoundError, Repository


class ShoppingRepository(Repository):
    def list_all(self) -> list[ShoppingEntry]:
        entry_rows = self.database.query_all("SELECT * FROM shopping_entries ORDER BY entry_done, entry_id")
        return [ShoppingEntry(**{**dict(row), "entry_done": bool(row["entry_done"])}) for row in entry_rows]

    def get(self, entry_id: int) -> ShoppingEntry:
        entry_row = self.database.query_one("SELECT * FROM shopping_entries WHERE entry_id = ?", (entry_id,))
        if entry_row is None:
            raise NotFoundError(f"shopping entry {entry_id}")
        return ShoppingEntry(**{**dict(entry_row), "entry_done": bool(entry_row["entry_done"])})

    def create(self, entry_in: ShoppingEntryIn) -> ShoppingEntry:
        with self.database.transaction() as db_connection:
            db_cursor = db_connection.execute(
                "INSERT INTO shopping_entries (entry_name, entry_quantity, entry_note, entry_done, item_id) VALUES (?, ?, ?, ?, ?)",
                (entry_in.entry_name, entry_in.entry_quantity, entry_in.entry_note, int(entry_in.entry_done), entry_in.item_id),
            )
        return self.get(db_cursor.lastrowid)

    def update(self, entry_id: int, entry_in: ShoppingEntryIn) -> ShoppingEntry:
        self.get(entry_id)
        with self.database.transaction() as db_connection:
            db_connection.execute(
                """UPDATE shopping_entries SET entry_name = ?, entry_quantity = ?, entry_note = ?, entry_done = ?, item_id = ?
                   WHERE entry_id = ?""",
                (entry_in.entry_name, entry_in.entry_quantity, entry_in.entry_note, int(entry_in.entry_done), entry_in.item_id, entry_id),
            )
        return self.get(entry_id)

    def delete(self, entry_id: int) -> None:
        self.get(entry_id)
        with self.database.transaction() as db_connection:
            db_connection.execute("DELETE FROM shopping_entries WHERE entry_id = ?", (entry_id,))

    def delete_done(self) -> int:
        with self.database.transaction() as db_connection:
            return db_connection.execute("DELETE FROM shopping_entries WHERE entry_done = 1").rowcount
