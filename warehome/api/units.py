from fastapi import APIRouter, Depends

from warehome.api.deps import get_container
from warehome.container import ServiceContainer
from warehome.domain.models import Compartment, CompartmentIn, StorageUnit, StorageUnitCreate, StorageUnitIn

router = APIRouter(prefix="/api", tags=["storage"])


@router.get("/units", response_model=list[StorageUnit])
def list_units(container: ServiceContainer = Depends(get_container)):
    return container.unit_repository.list_all()


@router.post("/units", response_model=StorageUnit, status_code=201)
def create_unit(unit_create: StorageUnitCreate, container: ServiceContainer = Depends(get_container)):
    return container.unit_service.create(unit_create)


@router.get("/units/{unit_id}", response_model=StorageUnit)
def get_unit(unit_id: int, container: ServiceContainer = Depends(get_container)):
    return container.unit_repository.get(unit_id)


@router.put("/units/{unit_id}", response_model=StorageUnit)
def update_unit(unit_id: int, unit_in: StorageUnitIn, container: ServiceContainer = Depends(get_container)):
    return container.unit_repository.update(unit_id, unit_in)


@router.delete("/units/{unit_id}", status_code=204)
def delete_unit(unit_id: int, container: ServiceContainer = Depends(get_container)):
    container.unit_repository.delete(unit_id)


@router.post("/units/{unit_id}/fill", response_model=StorageUnit)
def fill_unit(unit_id: int, container: ServiceContainer = Depends(get_container)):
    return container.unit_service.fill_free_cells(unit_id)


@router.post("/units/{unit_id}/compartments", response_model=Compartment, status_code=201)
def create_compartment(unit_id: int, compartment_in: CompartmentIn, container: ServiceContainer = Depends(get_container)):
    return container.compartment_repository.create(unit_id, compartment_in)


@router.get("/compartments/{compartment_id}", response_model=Compartment)
def get_compartment(compartment_id: int, container: ServiceContainer = Depends(get_container)):
    return container.compartment_repository.get(compartment_id)


@router.put("/compartments/{compartment_id}", response_model=Compartment)
def update_compartment(compartment_id: int, compartment_in: CompartmentIn, container: ServiceContainer = Depends(get_container)):
    return container.compartment_repository.update(compartment_id, compartment_in)


@router.delete("/compartments/{compartment_id}", status_code=204)
def delete_compartment(compartment_id: int, container: ServiceContainer = Depends(get_container)):
    container.compartment_repository.delete(compartment_id)


@router.get("/presets")
def list_presets(container: ServiceContainer = Depends(get_container)):
    return container.preset_catalog.list_presets()
