from warehome.domain.models import Room, RoomIn
from warehome.repositories.base import NotFoundError, Repository


class RoomRepository(Repository):
    json_columns = ("room_slopes", "room_fixtures")

    def list_all(self) -> list[Room]:
        return [Room(**self.row_to_dict(row)) for row in self.database.query_all("SELECT * FROM rooms ORDER BY room_name COLLATE NOCASE")]

    def get(self, room_id: int) -> Room:
        room_row = self.database.query_one("SELECT * FROM rooms WHERE room_id = ?", (room_id,))
        if room_row is None:
            raise NotFoundError(f"room {room_id}")
        return Room(**self.row_to_dict(room_row))

    def _values(self, room_in: RoomIn) -> tuple:
        return (
            room_in.room_name, room_in.room_width_cm, room_in.room_depth_cm, room_in.room_height_cm, room_in.room_notes,
            self.dump_json([room_slope.model_dump() for room_slope in room_in.room_slopes]),
            self.dump_json([room_fixture.model_dump() for room_fixture in room_in.room_fixtures]),
        )

    def create(self, room_in: RoomIn) -> Room:
        with self.database.transaction() as db_connection:
            db_cursor = db_connection.execute(
                """INSERT INTO rooms (room_name, room_width_cm, room_depth_cm, room_height_cm, room_notes, room_slopes, room_fixtures)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (*self._values(room_in),),
            )
        return self.get(db_cursor.lastrowid)

    def update(self, room_id: int, room_in: RoomIn) -> Room:
        self.get(room_id)
        with self.database.transaction() as db_connection:
            db_connection.execute(
                """UPDATE rooms SET room_name = ?, room_width_cm = ?, room_depth_cm = ?, room_height_cm = ?, room_notes = ?,
                   room_slopes = ?, room_fixtures = ? WHERE room_id = ?""",
                (*self._values(room_in), room_id),
            )
        return self.get(room_id)

    def delete(self, room_id: int) -> None:
        self.get(room_id)
        with self.database.transaction() as db_connection:
            # Units keep their size and position, they just stop pointing at a room that is gone.
            db_connection.execute(
                """UPDATE storage_units SET unit_placement = json_set(unit_placement, '$.placement_room_id', NULL)
                   WHERE json_extract(unit_placement, '$.placement_room_id') = ?""",
                (room_id,),
            )
            db_connection.execute("DELETE FROM rooms WHERE room_id = ?", (room_id,))
