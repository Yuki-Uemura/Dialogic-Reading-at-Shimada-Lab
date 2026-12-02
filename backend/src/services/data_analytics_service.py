from uuid import UUID

from src.models.response import Response
from src.models.session import Session
from src.repositories.response import ResponseRepository
from src.repositories.response_word import ResponseWordRepository
from src.repositories.session import SessionRepository
from src.schemas.response_data import (
    ResponseRead,
    SessionAggregate,
    SpeechTempo,
    VoiceActivityAggregate,
    VoiceActivityStat,
    VoiceLevel,
    VoiceLevelAggregate,
    WordCount,
)


class DataAnalyticsService:
    def __init__(
        self,
        session_repo: SessionRepository,
        response_repo: ResponseRepository,
        response_word_repo: ResponseWordRepository,
    ) -> None:
        self.session_repo = session_repo
        self.response_repo = response_repo
        self.response_word_repo = response_word_repo

    def get_word_counts(self, response_ids: list[UUID]) -> list[WordCount]:
        return self.response_word_repo.get_word_counts_by_response_ids(response_ids)

    def get_response(self, response_id: UUID) -> ResponseRead | None:
        responses = self.get_responses([response_id])
        return responses[0] if responses else None

    def get_responses(self, response_ids: list[UUID]) -> list[ResponseRead]:
        responses = self.response_repo.get_by_ids(response_ids)
        word_counts_by_response_id = (
            self.response_word_repo.get_word_counts_grouped_by_response_ids(
                [response.id for response in responses]
            )
        )
        return [
            self.to_response_read(
                response,
                word_counts_by_response_id.get(response.id, []),
            )
            for response in responses
        ]

    @staticmethod
    def to_response_read(
        response: Response, word_counts: list[WordCount]
    ) -> ResponseRead:
        voice_activity = VoiceActivityStat(
            response_duration=float(response.response_duration or 0),
            va_duration=float(response.va_duration or 0),
            time_to_response=float(response.time_to_response or 0),
        )
        return ResponseRead(
            id=response.id,
            session_id=response.session_id,
            voice_activity_stat=voice_activity,
            voice_level=VoiceLevel(
                avg_dbfs=response.avg_dbfs,
                max_dbfs=response.max_dbfs,
            ),
            speech_tempo=SpeechTempo.from_voice_activity(
                voice_activity, response.units_spoken or 0
            ),
            units_spoken=response.units_spoken or 0,
            word_counts=word_counts,
            created_at=response.created_at,
            updated_at=response.updated_at,
        )

    def get_voice_activity_aggregate(
        self, session_ids: UUID | list[UUID]
    ) -> VoiceActivityAggregate:
        if isinstance(session_ids, UUID):
            session_ids = [session_ids]

        responses = self.response_repo.get_by_session_ids(session_ids)
        return self.calculate_voice_activity_aggregate(responses)


    def get_voice_level_aggregate(
        self, session_ids: UUID | list[UUID]
    ) -> VoiceLevelAggregate:
        if isinstance(session_ids, UUID):
            session_ids = [session_ids]

        responses = self.response_repo.get_by_session_ids(session_ids)
        return self.calculate_voice_level_aggregate(responses)

    def get_speech_tempo(self, session_id: UUID) -> SpeechTempo:
        responses = self.response_repo.get_by_session_id(session_id)
        return self.calculate_speech_tempo(responses)


    def get_session_aggregate(
        self, session_id: UUID
    ) -> SessionAggregate | None:
        aggregates = self.get_session_aggregates([session_id])
        return aggregates[0] if aggregates else None

    def get_session_aggregates(
        self, session_ids: list[UUID]
    ) -> list[SessionAggregate]:
        session_ids = list(dict.fromkeys(session_ids))
        if not session_ids:
            return []

        sessions = self.session_repo.get_by_ids(session_ids)
        if not sessions:
            return []

        session_data = {
            session.id: {
                "session": session,
                "responses": [],
                "word_counts": [],
            }
            for session in sessions
        }
        existing_session_ids = list(filter(lambda x: x in session_data, session_ids))

        responses = self.response_repo.get_by_session_ids(existing_session_ids)
        for response in responses:
            session_data[response.session_id]["responses"].append(response)

        word_counts_by_session = self.response_word_repo.get_word_counts_by_session_ids(existing_session_ids)
        for session_id, data in session_data.items():
            data["word_counts"] = word_counts_by_session.get(session_id, [])

        return [
            self.calculate_session_aggregate(
                session_data[session_id]["session"],
                session_data[session_id]["responses"],
                session_data[session_id]["word_counts"],
            )
            for session_id in session_ids
            if session_id in session_data
        ]

    @classmethod
    def calculate_session_aggregate(
        cls,
        session: Session,
        responses: list[Response],
        word_counts: list[WordCount],
    ) -> SessionAggregate:
        return SessionAggregate(
            id=session.id,
            user_id=session.user_id,
            voice_activity=cls.calculate_voice_activity_aggregate(responses),
            voice_level=cls.calculate_voice_level_aggregate(responses),
            speech_tempo=cls.calculate_speech_tempo(responses),
            units_spoken=sum(response.units_spoken or 0 for response in responses),
            word_counts=word_counts,
            language_code=session.language_id,
            started_at=session.started_at,
            ended_at=session.ended_at,
        )


    @staticmethod
    def calculate_voice_activity_aggregate(
        responses: list[Response],
    ) -> VoiceActivityAggregate:
        voice_activity_stats = [
            VoiceActivityStat(
                response_duration=float(response.response_duration or 0),
                va_duration=float(response.va_duration or 0),
                time_to_response=float(response.time_to_response or 0),
            )
            for response in responses
        ]
        return VoiceActivityAggregate.from_voice_activity_stats(voice_activity_stats)

    @staticmethod
    def calculate_voice_level_aggregate(
        responses: list[Response],
    ) -> VoiceLevelAggregate:
        voice_levels = [
            VoiceLevel(
                avg_dbfs=response.avg_dbfs,
                max_dbfs=response.max_dbfs,
            )
            for response in responses
        ]
        durations = [response.va_duration for response in responses]
        return VoiceLevelAggregate.from_voice_levels(voice_levels, durations)

    @staticmethod
    def calculate_speech_tempo(responses: list[Response]) -> SpeechTempo:
        voice_activity_stats = [
            VoiceActivityStat(
                response_duration=float(response.response_duration or 0),
                va_duration=float(response.va_duration or 0),
                time_to_response=float(response.time_to_response or 0),
            )
            for response in responses
        ]
        unit_counts = [response.units_spoken or 0 for response in responses]
        return SpeechTempo.from_voice_activity(voice_activity_stats, unit_counts)