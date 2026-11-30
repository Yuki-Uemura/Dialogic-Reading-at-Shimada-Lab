import datetime
import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DECIMAL, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.schema import ForeignKey

from src.db.database import Base

if TYPE_CHECKING:
    from src.models.response_word import ResponseWord
    from src.models.session import Session


class Response(Base):
    """回答 O/Rマッピング"""
    __tablename__ = "responses"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    response_duration: Mapped[Optional[float]] = mapped_column(DECIMAL(4,1))
    va_duration: Mapped[Optional[float]] = mapped_column(DECIMAL(4,1))
    time_to_response: Mapped[Optional[float]] = mapped_column(DECIMAL(4,1))
    avg_dbfs: Mapped[Optional[float]] = mapped_column()
    max_dbfs: Mapped[Optional[float]] = mapped_column()
    rms_dbfs: Mapped[Optional[int]] = mapped_column()
    units_spoken: Mapped[Optional[int]] = mapped_column()
    created_at: Mapped[datetime.datetime] = mapped_column(nullable=False, server_default=func.current_timestamp())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        nullable=False, 
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp()
    )
    
    session: Mapped["Session"] = relationship(back_populates="responses")
    response_words: Mapped[list["ResponseWord"]] = relationship(
        back_populates="response",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )