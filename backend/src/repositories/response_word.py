from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from src.models.response import Response
from src.models.response_word import ResponseWord
from src.schemas.response_data import WordCount


class ResponseWordRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    def get_by_primary_key(
        self, response_id: UUID, word: str
    ) -> ResponseWord | None:
        return self.db.get(ResponseWord, (response_id, word))

    def get_word_counts_by_response_ids(
        self, response_ids: list[UUID]
    ) -> list[WordCount]:
        if not response_ids:
            return []

        statement = (
            select(ResponseWord.word, func.sum(ResponseWord.count).label("count"))
            .where(ResponseWord.response_id.in_(response_ids))
            .group_by(ResponseWord.word)
            .order_by(ResponseWord.count.desc())
        )
        return [WordCount(word=row.word, count=int(row.count)) for row in self.db.execute(statement).all()]

    def get_word_counts_by_session_ids(
        self, session_ids: list[UUID]
    ) -> dict[UUID, list[WordCount]]:
        if not session_ids:
            return {}

        word_count = func.sum(ResponseWord.count)
        statement = (
            select(Response.session_id, ResponseWord.word, word_count.label("count"))
            .join(Response, Response.id == ResponseWord.response_id)
            .where(Response.session_id.in_(session_ids))
            .group_by(Response.session_id, ResponseWord.word)
            .order_by(Response.session_id, word_count.desc())
        )

        word_counts: dict[UUID, list[WordCount]] = {}
        for row in self.db.execute(statement):
            word_counts.setdefault(row.session_id, []).append(
                WordCount(word=row.word, count=int(row.count))
            )
        return word_counts

    def get_word_counts_grouped_by_response_ids(
        self, response_ids: list[UUID]
    ) -> dict[UUID, list[WordCount]]:
        if not response_ids:
            return {}

        statement = (
            select(
                ResponseWord.response_id,
                ResponseWord.word,
                func.sum(ResponseWord.count).label("count"),
            )
            .where(ResponseWord.response_id.in_(response_ids))
            .group_by(ResponseWord.response_id, ResponseWord.word)
            .order_by(ResponseWord.response_id, func.sum(ResponseWord.count).desc())
        )

        word_counts: dict[UUID, list[WordCount]] = {}
        for row in self.db.execute(statement):
            word_counts.setdefault(row.response_id, []).append(
                WordCount(word=row.word, count=int(row.count))
            )
        return word_counts

    def create(self, response_word: ResponseWord) -> ResponseWord:
        self.db.add(response_word)
        self.db.flush()
        self.db.refresh(response_word)
        return response_word
