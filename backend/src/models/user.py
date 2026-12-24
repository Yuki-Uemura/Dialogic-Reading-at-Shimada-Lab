import uuid

from sqlalchemy import func
from sqlalchemy.orm import Mapped, mapped_column

from src.db.database import Base

class User(Base):
    """ユーザー O/Rマッピング"""
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    # Please add other columns as needed
    