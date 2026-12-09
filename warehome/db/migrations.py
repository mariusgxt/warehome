"""Schema migrations, applied in order and tracked through SQLite's user_version.

Plain SQL steps instead of an ORM migration tool: the schema is small and the app
has to start on a fresh machine with nothing but the standard library sqlite3.
"""

MIGRATIONS: list[str] = [
    # 1: initial schema
    """
    CREATE TABLE storage_units (
        unit_id INTEGER PRIMARY KEY,
        unit_name TEXT NOT NULL,
        unit_kind TEXT NOT NULL DEFAULT 'shelf',
        unit_preset TEXT,
        unit_columns INTEGER NOT NULL,
        unit_rows INTEGER NOT NULL,
        unit_description TEXT NOT NULL DEFAULT '',
        unit_sort_order INTEGER NOT NULL DEFAULT 0,
        -- reserved for the room / 3D view: position and size as JSON, so the
        -- shape can still change without another migration
        unit_placement TEXT,
        -- lets a box stand inside a compartment of another unit (e.g. a box in a Kallax cell)
        parent_compartment_id INTEGER REFERENCES compartments(compartment_id) ON DELETE SET NULL
    );

    CREATE TABLE compartments (
        compartment_id INTEGER PRIMARY KEY,
        unit_id INTEGER NOT NULL REFERENCES storage_units(unit_id) ON DELETE CASCADE,
        compartment_label TEXT NOT NULL,
        compartment_row INTEGER NOT NULL,
        compartment_column INTEGER NOT NULL,
        compartment_row_span INTEGER NOT NULL DEFAULT 1,
        compartment_column_span INTEGER NOT NULL DEFAULT 1,
        compartment_keywords TEXT NOT NULL DEFAULT '[]',
        compartment_notes TEXT NOT NULL DEFAULT '',
        compartment_value_min REAL,
        compartment_value_max REAL,
        compartment_value_unit TEXT
    );
    CREATE INDEX idx_compartments_unit ON compartments(unit_id);

    CREATE TABLE items (
        item_id INTEGER PRIMARY KEY,
        item_kind TEXT NOT NULL DEFAULT 'part',
        item_name TEXT NOT NULL,
        item_keywords TEXT NOT NULL DEFAULT '[]',
        item_quantity INTEGER,
        item_min_quantity INTEGER,
        item_unit TEXT NOT NULL DEFAULT '',
        compartment_id INTEGER REFERENCES compartments(compartment_id) ON DELETE SET NULL,
        item_location_note TEXT NOT NULL DEFAULT '',
        item_notes TEXT NOT NULL DEFAULT '',
        item_url TEXT NOT NULL DEFAULT '',
        item_length_mm REAL,
        item_width_mm REAL,
        item_height_mm REAL
    );
    CREATE INDEX idx_items_compartment ON items(compartment_id);

    CREATE TABLE item_attachments (
        attachment_id INTEGER PRIMARY KEY,
        item_id INTEGER NOT NULL REFERENCES items(item_id) ON DELETE CASCADE,
        attachment_filename TEXT NOT NULL,
        attachment_stored_name TEXT NOT NULL,
        attachment_content_type TEXT NOT NULL DEFAULT 'application/octet-stream',
        attachment_size_bytes INTEGER NOT NULL DEFAULT 0,
        attachment_created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );

    CREATE TABLE shopping_entries (
        entry_id INTEGER PRIMARY KEY,
        entry_name TEXT NOT NULL,
        entry_quantity INTEGER NOT NULL DEFAULT 1,
        entry_note TEXT NOT NULL DEFAULT '',
        entry_done INTEGER NOT NULL DEFAULT 0,
        item_id INTEGER REFERENCES items(item_id) ON DELETE SET NULL,
        entry_created_at TEXT NOT NULL DEFAULT (datetime('now'))
    );
    """,
    # 2: rooms for the 3D view; units point at a room through unit_placement.placement_room_id
    """
    CREATE TABLE rooms (
        room_id INTEGER PRIMARY KEY,
        room_name TEXT NOT NULL,
        room_width_cm REAL NOT NULL,
        room_depth_cm REAL NOT NULL,
        room_height_cm REAL NOT NULL,
        room_notes TEXT NOT NULL DEFAULT ''
    );
    """,
    # 3: attic slopes and non-storage furniture, both small lists that are only ever read with their room
    """
    ALTER TABLE rooms ADD COLUMN room_slopes TEXT NOT NULL DEFAULT '[]';
    ALTER TABLE rooms ADD COLUMN room_fixtures TEXT NOT NULL DEFAULT '[]';
    """,
]
