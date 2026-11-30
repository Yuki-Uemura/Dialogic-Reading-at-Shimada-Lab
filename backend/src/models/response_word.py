import uuid
from typing import TYPE_CHECKING

from sqlalchemy import SmallInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.schema import CheckConstraint, ForeignKey

from src.db.database import Base

if TYPE_CHECKING:
    from src.models.response import Response


class ResponseWord(Base):
    """回答_単語 O/Rマッピング"""
    __tablename__ = "response_words"

    response_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("responses.id", ondelete="CASCADE"),
        primary_key=True,
    )
    word: Mapped[str] = mapped_column(primary_key=True)
    count: Mapped[int] = mapped_column(SmallInteger)
    
    response: Mapped["Response"] = relationship(back_populates="response_words")

    __table_args__ = (
        CheckConstraint("count > 0", name="count_gt_0"),
    )