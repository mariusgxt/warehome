def create_unit(client, **unit_overrides):
    unit_data = {"unit_name": "Kallax", "unit_columns": 2, "unit_rows": 2, **unit_overrides}
    response = client.post("/api/units", json=unit_data)
    assert response.status_code == 201, response.text
    return response.json()


def test_fill_compartments_uses_grid_labels(client):
    storage_unit = create_unit(client, unit_fill_compartments=True)
    assert [compartment["compartment_label"] for compartment in storage_unit["compartments"]] == ["A1", "B1", "A2", "B2"]


def test_overlapping_compartment_is_rejected(client):
    storage_unit = create_unit(client)
    compartment_url = f"/api/units/{storage_unit['unit_id']}/compartments"
    wide_drawer = {"compartment_label": "Wide", "compartment_row": 1, "compartment_column": 1, "compartment_column_span": 2}
    assert client.post(compartment_url, json=wide_drawer).status_code == 201
    clashing = {"compartment_label": "Clash", "compartment_row": 1, "compartment_column": 2}
    assert client.post(compartment_url, json=clashing).status_code == 409


def test_compartment_outside_grid_is_rejected(client):
    storage_unit = create_unit(client)
    outside = {"compartment_label": "Out", "compartment_row": 3, "compartment_column": 1}
    assert client.post(f"/api/units/{storage_unit['unit_id']}/compartments", json=outside).status_code == 409


def test_shrinking_unit_below_compartments_is_rejected(client):
    storage_unit = create_unit(client, unit_fill_compartments=True)
    shrunk = {**storage_unit, "unit_columns": 1}
    assert client.put(f"/api/units/{storage_unit['unit_id']}", json=shrunk).status_code == 409


def test_nested_box_shows_full_path(client):
    kallax = create_unit(client, unit_fill_compartments=True)
    kallax_cell = kallax["compartments"][0]
    box = create_unit(client, unit_name="Box blau", unit_columns=1, unit_rows=1, unit_fill_compartments=True,
                      parent_compartment_id=kallax_cell["compartment_id"])
    item = client.post("/api/items", json={"item_name": "M3 Schrauben", "compartment_id": box["compartments"][0]["compartment_id"]}).json()
    assert item["item_location_path"] == ["Kallax", "A1", "Box blau", "1"]


def test_deleting_unit_keeps_items_unassigned(client):
    storage_unit = create_unit(client, unit_fill_compartments=True)
    item = client.post("/api/items", json={"item_name": "Multimeter", "item_kind": "tool",
                                            "compartment_id": storage_unit["compartments"][0]["compartment_id"]}).json()
    assert client.delete(f"/api/units/{storage_unit['unit_id']}").status_code == 204
    assert client.get(f"/api/items/{item['item_id']}").json()["compartment_id"] is None


def test_presets_listed(client):
    preset_keys = {preset["preset_key"] for preset in client.get("/api/presets").json()}
    assert {"kallax_2x4", "alex_9"} <= preset_keys
