from uuid import UUID

from sqlalchemy.orm import Session as DbSession

from src.models.response_word import ResponseWord


class ResponseWordRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    def get_by_primary_key(
        self, response_id: UUID, word: str
    ) -> ResponseWord | None:
        return self.db.get(ResponseWord, (response_id, word))

    def create(self, response_word: ResponseWord) -> ResponseWord:
        self.db.add(response_word)
        self.db.commit()
        self.db.refresh(response_word)
        return response_word
