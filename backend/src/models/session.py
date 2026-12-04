import datetime
import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.schema import ForeignKey

from src.db.database import Base

if TYPE_CHECKING:
    from src.models.response import Response
    from src.models.user import User


class Session(Base):
    """セッション O/Rマッピング"""
    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    language_code: Mapped[str] = mapped_column(ForeignKey("languages.code"), nullable=False)
    started_at: Mapped[datetime.datetime] = mapped_column(nullable=False, server_default=func.current_timestamp())
    ended_at: Mapped[Optional[datetime.datetime]] = mapped_column()
    created_at: Mapped[datetime.datetime] = mapped_column(nullable=False, server_default=func.current_timestamp())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
    
    user: Mapped["User"] = relationship(back_populates="sessions")
    responses: Mapped[list["Response"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )