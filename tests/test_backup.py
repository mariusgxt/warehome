from tests.conftest import compartment_id_by_label


def test_export_import_roundtrip(example_client):
    strom_id = compartment_id_by_label(example_client, "Strom")
    example_client.post("/api/items", json={"item_name": "9V Block", "compartment_id": strom_id, "item_quantity": 2})
    example_client.post("/api/items", json={"item_name": "Lötkolben", "item_kind": "tool", "item_location_note": "Werkbank"})
    backup_data = example_client.get("/api/backup").json()

    import_counts = example_client.post("/api/backup?replace=true", json=backup_data).json()
    assert import_counts == {"rooms": 1, "units": 1, "compartments": 36, "items": 2, "shopping_entries": 0}
    items = example_client.get("/api/items").json()
    assert {item["item_name"] for item in items} == {"9V Block", "Lötkolben"}
    block_item = next(item for item in items if item["item_name"] == "9V Block")
    assert block_item["item_location_path"] == ["Elektronik-Regal", "Strom"]


def test_example_layout_matches_shelf(example_client):
    storage_unit = example_client.get("/api/units").json()[0]
    assert (storage_unit["unit_columns"], storage_unit["unit_rows"]) == (4, 10)
    wide_drawers = [c["compartment_label"] for c in storage_unit["compartments"] if c["compartment_column_span"] == 2]
    assert wide_drawers == ["Schiebepotis und Potis", "Aktoren: Steuerung und Spezialmodule", "Boards", "Sensoren und Eingabe"]


def test_rejects_foreign_json(client):
    assert client.post("/api/backup", json={"hello": "world"}).status_code == 400
