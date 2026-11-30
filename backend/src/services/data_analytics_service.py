from uuid import UUID

from src.repositories.response import ResponseRepository
from src.repositories.response_word import ResponseWordRepository
from src.repositories.session import SessionRepository
from src.schemas.response_data import WordCount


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
