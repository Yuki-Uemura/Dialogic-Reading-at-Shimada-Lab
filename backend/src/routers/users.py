import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from src.dependencies import get_user_service
from src.services.user_service import UserService

router = APIRouter(prefix="/users")

@router.post("", status_code=201)
def create_user(
    service: Annotated[UserService, Depends(get_user_service)],
) -> dict[str, uuid.UUID]:
    user = service.create_user()
    return {"id": user.id}

@router.get("/{user_id}")
def get_user(
    user_id: uuid.UUID,
    service: Annotated[UserService, Depends(get_user_service)],
) -> dict[str, uuid.UUID]:
    user = service.get_user(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user.id}


@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: uuid.UUID,
    service: Annotated[UserService, Depends(get_user_service)],
) -> None:
    if not service.delete_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")
