from uuid import UUID

from sqlalchemy.orm import Session as DbSession

from src.models.user import User
from src.repositories.user import UserRepository


class UserService:
    def __init__(self, repository: UserRepository, db: DbSession) -> None:
        self.repository = repository
        self.db = db

    def create_user(self) -> User:
        user = self.repository.create(User())
        self.db.commit()
        return user

    def get_user(self, user_id: UUID) -> User | None:
        return self.repository.get_by_id(user_id)

    def delete_user(self, user_id: UUID) -> bool:
        if not self.repository.delete(user_id):
            return False
        self.db.commit()
        return True
