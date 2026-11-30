from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from src.models.response import Response


class ResponseRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    def get_by_id(self, response_id: UUID) -> Response | None:
        return self.db.get(Response, response_id)

    def get_by_session_id(self, session_id: UUID) -> list[Response]:
        statement = select(Response).where(Response.session_id == session_id).order_by(Response.created_at.asc())
        return list(self.db.scalars(statement).all())

    def create(self, response: Response) -> Response:
        self.db.add(response)
        self.db.commit()
        self.db.refresh(response)
        return response
    