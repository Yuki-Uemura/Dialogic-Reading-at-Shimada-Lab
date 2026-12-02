from typing import List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from src.models.session import Session


class SessionRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    def get_by_id(self, session_id: UUID) -> Session | None:
        return self.db.get(Session, session_id)

    def get_by_ids(self, session_ids: list[UUID]) -> list[Session]:
        if not session_ids:
            return []

        statement = select(Session).where(Session.id.in_(session_ids))
        return list(self.db.scalars(statement).all())

    def get_by_user_id(self, user_id: UUID) -> List[Session]:
        statement = select(Session).where(Session.user_id == user_id)
        return list(self.db.scalars(statement).all())

    def update(
        self, session_id: UUID, updates: dict[str, object]
    ) -> Session | None:
        updateable_fields = {"user_id", "language_id", "started_at", "ended_at"}
        invalid_fields = updates.keys() - updateable_fields
        if invalid_fields:
            raise ValueError(f"Unsupported session fields: {sorted(invalid_fields)}")

        session = self.get_by_id(session_id)
        if session is None:
            return None

        for field, value in updates.items():
            setattr(session, field, value)

        self.db.flush()
        self.db.refresh(session)
        return session

    def delete(self, session_id: UUID) -> bool:
        session = self.get_by_id(session_id)
        if session is None:
            return False

        self.db.delete(session)
        self.db.flush()
        return True

    def create(self, session: Session) -> Session:
        self.db.add(session)
        self.db.flush()
        self.db.refresh(session)
        return session
