from sqlalchemy import create_engine, TIMESTAMP
from sqlalchemy.orm import sessionmaker, DeclarativeBase

import datetime

from src.core.config import DATABASE_URL

engine = create_engine(DATABASE_URL) # SQLAlchemy engine
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine) # database session class

# Please subclass this when creating ORM models.
class Base(DeclarativeBase):
    """
    Subclass for ORM models
    """

    type_annotation_map = {
        datetime.datetime: TIMESTAMP(timezone=True)
    }