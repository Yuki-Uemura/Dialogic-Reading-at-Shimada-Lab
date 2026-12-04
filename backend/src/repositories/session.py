from uuid import UUID

from sqlalchemy import Date, and_, cast, or_, select, true
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.sql.elements import ColumnElement
from src.models.session import Session
from src.schemas.response_data import MultiSessionFilter, MultiSessionPageFilter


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

    def get_by_user_id(self, user_id: UUID) -> list[Session]:
        statement = select(Session).where(Session.user_id == user_id)
        return list(self.db.scalars(statement).all())

    def get_by_multi_session_filter(
        self, filter: MultiSessionFilter
    ) -> list[Session]:
        statement = (
            select(Session)
            .where(self._build_multi_session_conditions(filter))
        )
        if isinstance(filter, MultiSessionPageFilter):
            sort_columns = {
                "started_at": Session.started_at,
                "ended_at": Session.ended_at,
            }
            sort_column = sort_columns[filter.sort_by]
            sort_expression = (
                sort_column.asc()
                if filter.sort_order == "ascending"
                else sort_column.desc()
            )
            statement = (
                statement.order_by(sort_expression, Session.id.desc())
                .offset(filter.offset)
                .limit(filter.limit)
            )

        return list(self.db.scalars(statement).all())

    def _build_multi_session_conditions(
        self, filter: MultiSessionFilter
    ) -> ColumnElement[bool]:
        scope_conditions: list[ColumnElement[bool]] = []
        if filter.user_id is not None:
            scope_conditions.append(Session.user_id == filter.user_id)
        if filter.language_code is not None:
            scope_conditions.append(
                Session.language_code == filter.language_code
            )

        filter_conditions = scope_conditions.copy()
        if filter.include_session_ids is not None:
            filter_conditions.append(Session.id.in_(filter.include_session_ids))
        if filter.is_completed is not None:
            completion_condition = (
                Session.ended_at.is_not(None)
                if filter.is_completed
                else Session.ended_at.is_(None)
            )
            filter_conditions.append(completion_condition)
        if filter.start_date is not None:
            filter_conditions.append(
                cast(Session.started_at, Date) >= filter.start_date
            )
        if filter.end_date is not None:
            filter_conditions.append(
                cast(Session.started_at, Date) <= filter.end_date
            )

        session_condition = and_(true(), *filter_conditions)
        if filter.extra_session_ids:
            extra_session_condition = and_(
                true(),
                *scope_conditions,
                Session.id.in_(filter.extra_session_ids),
            )
            session_condition = or_(
                session_condition, extra_session_condition
            )

        conditions = [session_condition]
        if filter.exclude_session_ids:
            conditions.append(Session.id.not_in(filter.exclude_session_ids))
        return and_(true(), *conditions)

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
