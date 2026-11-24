from sqlalchemy import MetaData, create_engine, TIMESTAMP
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

    metadata = MetaData(naming_convention = {
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s"
    })

    type_annotation_map = {
        datetime.datetime: TIMESTAMP(timezone=True)
    }