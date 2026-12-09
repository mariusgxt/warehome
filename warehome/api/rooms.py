from fastapi import APIRouter, Depends

from warehome.api.deps import get_container
from warehome.container import ServiceContainer
from warehome.domain.models import Room, RoomIn

router = APIRouter(prefix="/api", tags=["rooms"])


@router.get("/rooms", response_model=list[Room])
def list_rooms(container: ServiceContainer = Depends(get_container)):
    return container.room_repository.list_all()


@router.post("/rooms", response_model=Room, status_code=201)
def create_room(room_in: RoomIn, container: ServiceContainer = Depends(get_container)):
    return container.room_repository.create(room_in)


@router.get("/rooms/{room_id}", response_model=Room)
def get_room(room_id: int, container: ServiceContainer = Depends(get_container)):
    return container.room_repository.get(room_id)


@router.put("/rooms/{room_id}", response_model=Room)
def update_room(room_id: int, room_in: RoomIn, container: ServiceContainer = Depends(get_container)):
    return container.room_repository.update(room_id, room_in)


@router.delete("/rooms/{room_id}", status_code=204)
def delete_room(room_id: int, container: ServiceContainer = Depends(get_container)):
    container.room_repository.delete(room_id)
