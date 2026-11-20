from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import ForeignKey
from sqlalchemy import func

import datetime
import uuid
from typing import Optional

from src.db.database import Base


class Session(Base):
    """セッション O/Rマッピング"""
    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    language_id: Mapped[str] = mapped_column(ForeignKey("languages.code"), nullable=False)
    started_at: Mapped[datetime.datetime] = mapped_column(nullable=False, server_default=func.current_timestamp())
    ended_at: Mapped[Optional[datetime.datetime]] = mapped_column()
    created_at: Mapped[datetime.datetime] = mapped_column(nullable=False, server_default=func.current_timestamp())
    updated_at: Mapped[datetime.datetime] = mapped_column(nullable=False, server_default=func.current_timestamp())