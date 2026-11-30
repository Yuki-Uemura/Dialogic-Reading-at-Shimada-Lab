from uuid import UUID

from sqlalchemy.orm import Session as DbSession

from src.models.session import Session


class SessionRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    def get_by_id(self, session_id: UUID) -> Session | None:
        return self.db.get(Session, session_id)

    def create(self, session: Session) -> Session:
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session
