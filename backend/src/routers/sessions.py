import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from src.dependencies import get_data_analytics_service, get_session_processing_service
from src.schemas.response_data import (
    SessionCreate,
    SessionRead,
)
from src.services.session_processing_service import SessionProcessingService

router = APIRouter(prefix="/sessions")

@router.post("/start-session", response_model=SessionRead)
def start_session(
    session_create: SessionCreate,
    service: Annotated[SessionProcessingService, Depends(get_session_processing_service())]
):
    return service.start_session(session_create)