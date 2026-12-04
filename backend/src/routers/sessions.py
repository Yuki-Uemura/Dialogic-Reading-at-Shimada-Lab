from typing import Annotated
import uuid

from fastapi import APIRouter, Depends

from src.dependencies import get_session_processing_service
from src.schemas.response_data import (
    SessionCreate,
    SessionRead,
)
from src.services.session_processing_service import SessionProcessingService

router = APIRouter(prefix="/sessions")

@router.post("/start-session", response_model=SessionRead)
def start_session(
    session_create: SessionCreate,
    service: Annotated[SessionProcessingService, Depends(get_session_processing_service)]
):
    return service.start_session(session_create)


@router.post("/{session_id}/end")
def end_session(
    session_id: uuid.UUID,
    service: Annotated[SessionProcessingService, Depends(get_session_processing_service)]
):
    return service.end_session(session_id)