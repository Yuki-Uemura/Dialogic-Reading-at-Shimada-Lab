from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import ForeignKey
from sqlalchemy import func, DECIMAL

from typing import Optional
import datetime
import uuid

from src.db.database import Base

class Response(Base):
    """回答 O/Rマッピング"""
    __tablename__ = "responses"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sessions.id"), nullable=False)
    response_duration: Mapped[Optional[float]] = mapped_column(DECIMAL(4,1))
    va_duration: Mapped[Optional[float]] = mapped_column(DECIMAL(4,1))
    time_to_response: Mapped[Optional[float]] = mapped_column(DECIMAL(4,1))
    avg_dbfs: Mapped[Optional[float]] = mapped_column()
    max_dbfs: Mapped[Optional[float]] = mapped_column()
    rms_dbfs: Mapped[Optional[int]] = mapped_column()
    created_at: Mapped[datetime.datetime] = mapped_column(nullable=False, server_default=func.current_timestamp())
    updated_at: Mapped[datetime.datetime] = mapped_column(nullable=False, server_default=func.current_timestamp())