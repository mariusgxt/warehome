from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, PlainTextResponse

from warehome.api.deps import get_container
from warehome.container import ServiceContainer
from warehome.domain.models import SearchResult, ShoppingEntry, ShoppingEntryIn, ShoppingOverview

router = APIRouter(prefix="/api", tags=["misc"])


@router.get("/search", response_model=SearchResult)
def search(q: str = "", container: ServiceContainer = Depends(get_container)):
    return container.search_service.search(q)


@router.get("/shopping", response_model=ShoppingOverview)
def shopping_overview(container: ServiceContainer = Depends(get_container)):
    return container.shopping_service.overview()


@router.get("/shopping.txt", response_class=PlainTextResponse)
def shopping_text(container: ServiceContainer = Depends(get_container)):
    return container.shopping_service.as_text()


@router.post("/shopping", response_model=ShoppingEntry, status_code=201)
def create_shopping_entry(entry_in: ShoppingEntryIn, container: ServiceContainer = Depends(get_container)):
    return container.shopping_repository.create(entry_in)


@router.put("/shopping/{entry_id}", response_model=ShoppingEntry)
def update_shopping_entry(entry_id: int, entry_in: ShoppingEntryIn, container: ServiceContainer = Depends(get_container)):
    return container.shopping_repository.update(entry_id, entry_in)


@router.delete("/shopping/done", status_code=204)
def delete_done_entries(container: ServiceContainer = Depends(get_container)):
    container.shopping_repository.delete_done()


@router.delete("/shopping/{entry_id}", status_code=204)
def delete_shopping_entry(entry_id: int, container: ServiceContainer = Depends(get_container)):
    container.shopping_repository.delete(entry_id)


@router.get("/backup")
def export_backup(container: ServiceContainer = Depends(get_container)):
    return JSONResponse(
        container.backup_service.export_data(),
        headers={"Content-Disposition": 'attachment; filename="warehome-backup.json"'},
    )


@router.post("/backup")
def import_backup(backup_data: dict, replace: bool = False, container: ServiceContainer = Depends(get_container)):
    return container.backup_service.import_data(backup_data, import_replace=replace)


@router.get("/examples")
def list_examples(container: ServiceContainer = Depends(get_container)):
    return container.backup_service.list_examples()


@router.post("/examples/{example_key}")
def load_example(example_key: str, container: ServiceContainer = Depends(get_container)):
    return container.backup_service.load_example(example_key)
