import io

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse

from warehome.api.deps import get_container
from warehome.container import ServiceContainer
from warehome.domain.models import Attachment, ItemIn, ItemKind, ItemOut, QuantityAdjust
from warehome.models3d.parts import STANDARD_MODELS

router = APIRouter(prefix="/api", tags=["items"])


@router.get("/items", response_model=list[ItemOut])
def list_items(item_kind: ItemKind | None = None, compartment_id: int | None = None, container: ServiceContainer = Depends(get_container)):
    return container.inventory_service.list_items(item_kind, compartment_id)


@router.post("/items", response_model=ItemOut, status_code=201)
def create_item(item_in: ItemIn, container: ServiceContainer = Depends(get_container)):
    item = container.item_repository.create(item_in)
    return container.inventory_service.get_item(item.item_id)


@router.get("/items/{item_id}", response_model=ItemOut)
def get_item(item_id: int, container: ServiceContainer = Depends(get_container)):
    return container.inventory_service.get_item(item_id)


@router.put("/items/{item_id}", response_model=ItemOut)
def update_item(item_id: int, item_in: ItemIn, container: ServiceContainer = Depends(get_container)):
    container.item_repository.update(item_id, item_in)
    return container.inventory_service.get_item(item_id)


@router.post("/items/{item_id}/adjust", response_model=ItemOut)
def adjust_item(item_id: int, quantity_adjust: QuantityAdjust, container: ServiceContainer = Depends(get_container)):
    container.item_repository.adjust_quantity(item_id, quantity_adjust.adjust_delta)
    return container.inventory_service.get_item(item_id)


@router.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, container: ServiceContainer = Depends(get_container)):
    container.item_repository.get(item_id)
    container.attachment_store.delete_for_item(item_id)
    container.item_repository.delete(item_id)


@router.post("/items/{item_id}/attachments", response_model=Attachment, status_code=201)
def upload_attachment(item_id: int, upload_file: UploadFile = File(...), container: ServiceContainer = Depends(get_container)):
    return container.attachment_store.save(item_id, upload_file.filename or "file", upload_file.content_type, upload_file.file)


@router.get("/attachments/{attachment_id}")
def download_attachment(attachment_id: int, container: ServiceContainer = Depends(get_container)):
    attachment, stored_path = container.attachment_store.resolve(attachment_id)
    return FileResponse(stored_path, media_type=attachment.attachment_content_type, filename=attachment.attachment_filename)


@router.delete("/attachments/{attachment_id}", status_code=204)
def delete_attachment(attachment_id: int, container: ServiceContainer = Depends(get_container)):
    container.attachment_store.delete(attachment_id)


@router.get("/models")
def list_standard_models():
    return [{"model_key": part_model.model_key, "model_title": part_model.model_title} for part_model in STANDARD_MODELS]


@router.post("/items/{item_id}/attachments/model/{model_key}", response_model=Attachment, status_code=201)
def attach_standard_model(item_id: int, model_key: str, container: ServiceContainer = Depends(get_container)):
    # Generated on demand instead of copied from disk, so a model always matches the current parameters.
    part_model = next((candidate for candidate in STANDARD_MODELS if candidate.model_key == model_key), None)
    if part_model is None:
        raise LookupError(f"model {model_key}")
    return container.attachment_store.save(item_id, f"{model_key}.stl", "model/stl", io.BytesIO(part_model.to_stl()))
