from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Enum as SQLEnum

from src.core.constants import Direction, RateUnit
from src.db.database import Base


class Language(Base):
    """言語 O/Rマッピング"""
    __tablename__ = "languages"

    code: Mapped[str] = mapped_column(String(2), primary_key=True) #ISO 639-1
    local_name: Mapped[str] = mapped_column(nullable=False) # Language in local language
    latin_name: Mapped[str] = mapped_column(nullable=False) # Language in latin
    direction: Mapped[Direction] = mapped_column(
        SQLEnum(Direction, name="language_direction_enum")
    )
    rate_unit: Mapped[RateUnit] = mapped_column(
        SQLEnum(RateUnit, name="language_rate_unit_enum")
    )