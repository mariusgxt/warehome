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


def test_room_keeps_slopes_and_fixtures(client):
    room_payload = {
        "room_name": "Dachzimmer", "room_width_cm": 460, "room_depth_cm": 440, "room_height_cm": 240,
        "room_slopes": [{"slope_wall": "back", "slope_knee_cm": 100, "slope_run_cm": 150}],
        "room_fixtures": [
            {"fixture_kind": "door", "fixture_label": "Tür", "fixture_x_cm": 180, "fixture_y_cm": 430,
             "fixture_width_cm": 88.5, "fixture_depth_cm": 10, "fixture_height_cm": 200.5},
            {"fixture_kind": "hovercraft", "fixture_width_cm": 10, "fixture_depth_cm": 10, "fixture_height_cm": 10},
        ],
    }
    room = client.post("/api/rooms", json=room_payload).json()
    assert room["room_slopes"][0]["slope_knee_cm"] == 100
    assert [fixture["fixture_kind"] for fixture in room["room_fixtures"]] == ["door", "other"]

    room_payload["room_slopes"] = []
    updated_room = client.put(f"/api/rooms/{room['room_id']}", json=room_payload).json()
    assert updated_room["room_slopes"] == []
    assert len(client.get(f"/api/rooms/{room['room_id']}").json()["room_fixtures"]) == 2

    assert client.post("/api/rooms", json={**room_payload, "room_slopes": [{"slope_wall": "up", "slope_knee_cm": 1, "slope_run_cm": 1}]}).status_code in (400, 422)


def test_backup_round_trip_keeps_fixtures(client):
    client.post("/api/rooms", json={
        "room_name": "R", "room_width_cm": 300, "room_depth_cm": 300, "room_height_cm": 240,
        "room_slopes": [{"slope_wall": "left", "slope_knee_cm": 80, "slope_run_cm": 120}],
        "room_fixtures": [{"fixture_kind": "bed", "fixture_width_cm": 160, "fixture_depth_cm": 200, "fixture_height_cm": 45}],
    })
    backup_data = client.get("/api/backup").json()
    assert client.post("/api/backup?replace=true", json=backup_data).status_code == 200
    restored_room = client.get("/api/rooms").json()[0]
    assert restored_room["room_fixtures"][0]["fixture_kind"] == "bed"
    assert restored_room["room_slopes"][0]["slope_wall"] == "left"
