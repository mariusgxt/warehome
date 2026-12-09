import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from warehome.db.migrations import MIGRATIONS


class Database:
    """Single shared SQLite connection guarded by a lock.

    One connection instead of a pool: SQLite serialises writes anyway, and the
    app is used by a handful of devices on a home network.
    """

    def __init__(self, db_path: Path | str):
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._db_lock = threading.RLock()
        self._db_connection = sqlite3.connect(self.db_path, check_same_thread=False)
        self._db_connection.row_factory = sqlite3.Row
        self._db_connection.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    def _migrate(self) -> None:
        with self._db_lock:
            db_version = self._db_connection.execute("PRAGMA user_version").fetchone()[0]
            for migration_index, migration_sql in enumerate(MIGRATIONS[db_version:], start=db_version + 1):
                self._db_connection.executescript(migration_sql)
                self._db_connection.execute(f"PRAGMA user_version = {migration_index}")
            self._db_connection.commit()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._db_lock:
            try:
                yield self._db_connection
                self._db_connection.commit()
            except Exception:
                self._db_connection.rollback()
                raise

    def query_all(self, sql: str, params: tuple | dict = ()) -> list[sqlite3.Row]:
        with self._db_lock:
            return self._db_connection.execute(sql, params).fetchall()

    def query_one(self, sql: str, params: tuple | dict = ()) -> sqlite3.Row | None:
        with self._db_lock:
            return self._db_connection.execute(sql, params).fetchone()

    def close(self) -> None:
        self._db_connection.close()
