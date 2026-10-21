from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from src.core.config import DATABASE_URL

engine = create_engine(DATABASE_URL) # SQLAlchemy engine
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine) # database session class
Base = declarative_base() # base class for ORM models