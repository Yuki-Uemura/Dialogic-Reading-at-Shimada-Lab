from datetime import datetime
from pathlib import Path
from typing import BinaryIO
from uuid import UUID

from sqlalchemy.orm import Session as DbSession

from src.models.response import Response
from src.models.response_word import ResponseWord
from src.models.session import Session
from src.repositories.response import ResponseRepository
from src.repositories.session import SessionRepository
from src.schemas.response_data import ResponseRead, SessionCreate, SessionRead
from src.services.speech_analysis_service import (
    SileroVadParams,
    calculate_voice_activity_stats,
    get_speech_volume,
    get_voice_activity,
)
from src.services.text_analysis_service import get_unit_count, get_vocab_count


class SessionProcessingService:
    def __init__(
        self,
        response_repo: ResponseRepository,
        session_repo: SessionRepository,
        db: DbSession,
    ) -> None:
        self.response_repo = response_repo
        self.session_repo = session_repo
        self.db = db

    def get_session(self, session_id: UUID) -> SessionRead:
        session = self.session_repo.get_by_id(session_id=session_id)
        return SessionRead.model_validate(session)

    def start_session(self, session_create: SessionCreate) -> SessionRead:
        session = Session(user_id=session_create.user_id, language_code=session_create.language_code)
        created_session = self.session_repo.create(session)
        self.db.commit()
        return SessionRead.model_validate(created_session)

    def end_session(self, session_id: UUID) -> SessionRead:
        session = self.session_repo.update(
            session_id,
            {"ended_at": datetime.now()},
        )
        if session is None:
            raise ValueError(f"Session not found: {session_id}")
        self.db.commit()
        return SessionRead.model_validate(session)

    def delete_session(self, session_id: UUID) -> None:
        self.session_repo.delete(session_id)
        self.db.commit()

    def delete_response(
        self, session_id: UUID, response_id: UUID
    ) -> None:
        self.response_repo.delete_by_session_id(session_id, response_id)
        self.db.commit()

    def process_speech(
        self,
        session_id: UUID,
        speech_file: BinaryIO,
        transcription: str = ""
    ) -> ResponseRead:
        session = self.session_repo.get_by_id(session_id)
        if session is None:
            raise ValueError(f"Session not found: {session_id}")

        response = Response(session_id=session_id)

        # TODO：ここにSTTを追加して文字起こし(transcription)を取得する
        # add STT here to retrieve transcription

        self.populate_response_fields(
            response,
            speech_file,
            transcription,
            session.language_code,
        )
        created_response = self.response_repo.create(response)
        self.db.commit()
        return ResponseRead.model_validate(created_response)

    def populate_response_fields(
        self,
        response: Response,
        audio_path: Path | BinaryIO,
        transcription: str,
        language_id: str,
    ) -> Response:
        self._populate_speech_fields(response, audio_path)
        response.units_spoken = get_unit_count(transcription, language_id)
        vocabulary_counts = get_vocab_count(transcription, language_id)
        response.response_words = [
            ResponseWord(word=word, count=count)
            for word, count in vocabulary_counts.items()
        ]
        return response

    @staticmethod
    def _populate_speech_fields(
        response: Response, audio_data: Path | BinaryIO
    ) -> None:
        timestamps = get_voice_activity(
            audio_data,
            SileroVadParams(),
        )
        voice_activity = calculate_voice_activity_stats(timestamps)
        voice_level = get_speech_volume(audio_data, timestamps)

        response.response_duration = voice_activity.response_duration
        response.va_duration = voice_activity.va_duration
        response.time_to_response = voice_activity.time_to_response
        response.avg_dbfs = voice_level.avg_dbfs
        response.max_dbfs = voice_level.max_dbfs
