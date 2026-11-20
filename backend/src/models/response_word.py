from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import ForeignKey, CheckConstraint
from sqlalchemy import SmallInteger

import uuid

from src.db.database import Base

class ResponseWord(Base):
    """回答_単語 O/Rマッピング"""
    __tablename__ = "response_words"

    response_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("responses.id"), primary_key=True)
    word: Mapped[str] = mapped_column(primary_key=True)
    count: Mapped[int] = mapped_column(SmallInteger)

    __table_args__ = (
        CheckConstraint("count > 0", name="count_gt_0"),
    )