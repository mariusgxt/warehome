import json
import sqlite3
from typing import Any

from warehome.db import Database


class NotFoundError(LookupError):
    pass


class Repository:
    """Shared plumbing for the table repositories.

    Repositories return pydantic models and never leak sqlite rows, so the API
    layer does not care which storage engine sits underneath.
    """

    json_columns: tuple[str, ...] = ()

    def __init__(self, database: Database):
        self.database = database

    def row_to_dict(self, row: sqlite3.Row) -> dict[str, Any]:
        row_data = dict(row)
        for column_name in self.json_columns:
            if column_name in row_data and row_data[column_name] is not None:
                row_data[column_name] = json.loads(row_data[column_name])
        return row_data

    @staticmethod
    def dump_json(value: Any) -> str | None:
        return None if value is None else json.dumps(value, ensure_ascii=False)
