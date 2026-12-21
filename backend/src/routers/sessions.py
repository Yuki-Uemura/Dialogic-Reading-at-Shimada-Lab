import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile

from src.dependencies import get_data_analytics_service, get_session_processing_service
from src.schemas.response_data import ResponseRead, SessionCreate, SessionRead
from src.services.data_analytics_service import DataAnalyticsService
from src.services.session_processing_service import SessionProcessingService

router = APIRouter(prefix="/sessions")

@router.get("/{session_id}", response_model=SessionRead)
def get_session(
    session_id: uuid.UUID,
    service: Annotated[SessionProcessingService ,Depends(get_session_processing_service)],
):
    return service.get_session(session_id)

@router.post("/start-session", response_model=SessionRead)
def start_session(
    session_create: SessionCreate,
    service: Annotated[SessionProcessingService, Depends(get_session_processing_service)]
):
    return service.start_session(session_create)


@router.post("/{session_id}/end", response_model=SessionRead)
def end_session(
    session_id: uuid.UUID,
    service: Annotated[SessionProcessingService, Depends(get_session_processing_service)]
):
    return service.end_session(session_id)


@router.delete("/{session_id}", status_code=204)
def delete_session(
    session_id: uuid.UUID,
    service: Annotated[
        SessionProcessingService, Depends(get_session_processing_service)
    ],
) -> None:
    service.delete_session(session_id)


@router.get("/{session_id}/responses/{response_id}", response_model=ResponseRead)
def get_response(
    session_id: uuid.UUID,
    response_id: uuid.UUID,
    service: Annotated[DataAnalyticsService, Depends(get_data_analytics_service)]
):
    return service.get_response_by_session_and_response_id(
        session_id, response_id
    )


@router.post(
    "/{session_id}/responses",
    response_model=ResponseRead,
    status_code=201,
)
def add_response(
    session_id: uuid.UUID,
    audio_file: Annotated[UploadFile, File()],
    service: Annotated[
        SessionProcessingService, Depends(get_session_processing_service)
    ],
    transcription: str = ""
):
    response = service.process_speech(
        session_id,
        audio_file.file,
        transcription
    )
    return response


@router.delete(
    "/{session_id}/responses/{response_id}",
    status_code=204,
)
def delete_response(
    session_id: uuid.UUID,
    response_id: uuid.UUID,
    service: Annotated[
        SessionProcessingService, Depends(get_session_processing_service)
    ],
) -> None:
    service.delete_response(session_id, response_id)