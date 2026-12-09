import pytest

from tests.conftest import compartment_id_by_label


def top_titles(client, query_text, hit_count=1):
    search_hits = client.get("/api/search", params={"q": query_text}).json()["search_hits"]
    return [search_hit["hit_title"] for search_hit in search_hits[:hit_count]]


@pytest.mark.parametrize(
    ("query_text", "expected_title"),
    [
        ("9V", "Strom"),
        ("Batterie", "Strom"),
        ("9 Volt Batterie", "Strom"),
        ("Akkus", "Strom"),
        ("220 Ohm", "10Ω bis 470Ω"),
        ("4k7", "1kΩ bis 10kΩ"),
        ("470k", "100kΩ bis 1MΩ"),
        ("Loetzinn", "Lötzinn"),
        ("Arduino", "Boards"),
        ("Servo", "Motoren und Aktoren"),
        ("OLED", "Displays und Module"),
        ("NE555", "Timer und OpAmps"),
    ],
)
def test_example_shelf_queries(example_client, query_text, expected_title):
    assert top_titles(example_client, query_text) == [expected_title]


def test_item_hits_point_to_their_compartment(example_client):
    strom_id = compartment_id_by_label(example_client, "Strom")
    example_client.post("/api/items", json={"item_name": "9V Blockbatterie", "compartment_id": strom_id, "item_quantity": 3})
    search_hits = example_client.get("/api/search", params={"q": "Blockbatterie"}).json()["search_hits"]
    assert search_hits[0]["hit_type"] == "item"
    assert search_hits[0]["compartment_id"] == strom_id
    assert search_hits[0]["hit_location_path"] == ["Elektronik-Regal", "Strom"]


def test_empty_query_returns_nothing(example_client):
    assert example_client.get("/api/search", params={"q": "  "}).json()["search_hits"] == []
