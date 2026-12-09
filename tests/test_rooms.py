def test_room_crud_and_unit_placement(client):
    room = client.post("/api/rooms", json={"room_name": "Zimmer", "room_width_cm": 400, "room_depth_cm": 350, "room_height_cm": 250}).json()
    unit = client.post("/api/units", json={
        "unit_name": "Alex", "unit_columns": 1, "unit_rows": 9,
        "unit_placement": {"placement_room_id": room["room_id"], "placement_x_cm": 10, "placement_width_cm": 36},
    }).json()
    assert unit["unit_placement"]["placement_room_id"] == room["room_id"]

    assert client.delete(f"/api/rooms/{room['room_id']}").status_code == 204
    unit = client.get(f"/api/units/{unit['unit_id']}").json()
    assert unit["unit_placement"]["placement_room_id"] is None
    assert unit["unit_placement"]["placement_x_cm"] == 10


def test_example_places_shelf_in_room(example_client):
    room = example_client.get("/api/rooms").json()[0]
    unit = example_client.get("/api/units").json()[0]
    assert unit["unit_placement"]["placement_room_id"] == room["room_id"]
