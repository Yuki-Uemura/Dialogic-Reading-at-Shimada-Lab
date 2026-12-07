from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession
from src.models.response import Response


class ResponseRepository:
    def __init__(self, db: DbSession) -> None:
        self.db = db

    def get_by_id(self, response_id: UUID) -> Response | None:
        return self.db.get(Response, response_id)

    def get_by_session_and_response_id(
        self, session_id: UUID, response_id: UUID
    ) -> Response | None:
        statement = select(Response).where(
            Response.session_id == session_id,
            Response.id == response_id,
        )
        return self.db.scalars(statement).first()

    def get_by_ids(self, response_ids: list[UUID]) -> list[Response]:
        if not response_ids:
            return []

        statement = select(Response).where(Response.id.in_(response_ids))
        return list(self.db.scalars(statement).all())

    def get_by_session_id(self, session_id: UUID) -> list[Response]:
        statement = select(Response).where(Response.session_id == session_id)
        return list(self.db.scalars(statement).all())

    def get_by_session_ids(self, session_ids: list[UUID]) -> list[Response]:
        if not session_ids:
            return []

        statement = select(Response).where(Response.session_id.in_(session_ids))
        return list(self.db.scalars(statement).all())

    def create(self, response: Response) -> Response:
        self.db.add(response)
        self.db.flush()
        self.db.refresh(response)
        return response

    def delete_by_session_id(
        self, session_id: UUID, response_id: UUID
    ) -> bool:
        statement = select(Response).where(
            Response.session_id == session_id,
            Response.id == response_id,
        )
        response = self.db.scalars(statement).first()
        if response is None:
            return False

        self.db.delete(response)
        self.db.flush()
        return True
    