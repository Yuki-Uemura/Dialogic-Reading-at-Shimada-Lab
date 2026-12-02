from uuid import UUID

from src.models.response import Response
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
        session = self.session_repo.get_by_id(session_id)
        if session is None:
            return None

        responses = self.response_repo.get_by_session_id(session_id)
        response_ids = [response.id for response in responses]
        return SessionAggregate(
            voice_activity=self.calculate_voice_activity_aggregate(responses),
            voice_level=self.calculate_voice_level_aggregate(responses),
            speech_tempo=self.calculate_speech_tempo(responses),
            units_spoken=sum(response.units_spoken or 0 for response in responses),
            word_counts=self.response_word_repo.get_word_counts_by_response_ids(
                response_ids
            ),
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