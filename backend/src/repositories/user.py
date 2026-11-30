from uuid import UUID

from sqlalchemy.orm import Session as DbSession

from src.models.user import User


class UserRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    def get_by_id(self, user_id: UUID) -> User | None:
        return self.db.get(User, user_id)

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
