import io


def test_item_dimensions_and_quantity_adjust(client):
    item = client.post("/api/items", json={
        "item_name": "LCD 1602", "item_quantity": 2, "item_min_quantity": 1,
        "item_length_mm": 80, "item_width_mm": 36, "item_height_mm": 12,
    }).json()
    assert (item["item_length_mm"], item["item_width_mm"], item["item_height_mm"]) == (80, 36, 12)
    item = client.post(f"/api/items/{item['item_id']}/adjust", json={"adjust_delta": -5}).json()
    assert item["item_quantity"] == 0
    assert item["item_low_stock"] is True


def test_attachment_roundtrip(client, tmp_path):
    item = client.post("/api/items", json={"item_name": "LCD 1602"}).json()
    upload_response = client.post(
        f"/api/items/{item['item_id']}/attachments",
        files={"upload_file": ("../../lcd 1602.step", io.BytesIO(b"ISO-10303-21;"), "model/step")},
    )
    assert upload_response.status_code == 201
    attachment = upload_response.json()
    assert attachment["attachment_filename"] == "lcd 1602.step"

    download_response = client.get(f"/api/attachments/{attachment['attachment_id']}")
    assert download_response.content == b"ISO-10303-21;"
    assert "lcd%201602.step" in download_response.headers["content-disposition"]

    stored_files = list((tmp_path / "attachments").iterdir())
    assert len(stored_files) == 1
    client.delete(f"/api/items/{item['item_id']}")
    assert list((tmp_path / "attachments").iterdir()) == []


def test_shopping_suggests_low_stock_items(client):
    item = client.post("/api/items", json={"item_name": "Kabelbinder 100mm", "item_quantity": 10, "item_min_quantity": 50}).json()
    overview = client.get("/api/shopping").json()
    assert overview["shopping_suggestions"][0]["suggestion_quantity"] == 40
    client.post("/api/shopping", json={"entry_name": "Kabelbinder 100mm", "entry_quantity": 40, "item_id": item["item_id"]})
    overview = client.get("/api/shopping").json()
    assert overview["shopping_suggestions"][0]["suggestion_on_list"] is True
    assert client.get("/api/shopping.txt").text == "40x Kabelbinder 100mm"


def test_clear_done_entries(client):
    entry = client.post("/api/shopping", json={"entry_name": "Lötzinn"}).json()
    client.put(f"/api/shopping/{entry['entry_id']}", json={**entry, "entry_done": True})
    assert client.delete("/api/shopping/done").status_code == 204
    assert client.get("/api/shopping").json()["shopping_entries"] == []


def test_attach_standard_model(client):
    item = client.post("/api/items", json={"item_name": "CR2032"}).json()
    model_keys = {model["model_key"] for model in client.get("/api/models").json()}
    assert "coin_cell_cr2032" in model_keys
    attachment = client.post(f"/api/items/{item['item_id']}/attachments/model/coin_cell_cr2032").json()
    stl_bytes = client.get(f"/api/attachments/{attachment['attachment_id']}").content
    triangle_count = int.from_bytes(stl_bytes[80:84], "little")
    assert len(stl_bytes) == 84 + 50 * triangle_count
    assert client.post(f"/api/items/{item['item_id']}/attachments/model/nope").status_code == 404
