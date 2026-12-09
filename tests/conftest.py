from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from warehome.app import create_app
from warehome.config import AppSettings


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(AppSettings(settings_data_dir=tmp_path)))


@pytest.fixture
def example_client(client: TestClient) -> TestClient:
    client.post("/api/examples/electronics_shelf_de").raise_for_status()
    return client


def compartment_id_by_label(client: TestClient, compartment_label: str) -> int:
    for storage_unit in client.get("/api/units").json():
        for compartment in storage_unit["compartments"]:
            if compartment["compartment_label"] == compartment_label:
                return compartment["compartment_id"]
    raise AssertionError(compartment_label)
