from sqlalchemy.orm import Session as DbSession

from src.models.language import Language


class LanguageRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    def get_by_code(self, code: str) -> Language | None:
        return self.db.get(Language, code)
    