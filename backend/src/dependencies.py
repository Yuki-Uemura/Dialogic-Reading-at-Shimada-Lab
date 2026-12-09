from fastapi import Depends
from sqlalchemy.orm import Session as DbSession

from src.db.database import SessionLocal
from src.repositories.response import ResponseRepository
from src.repositories.response_word import ResponseWordRepository
from src.repositories.session import SessionRepository
from src.repositories.user import UserRepository
from src.services.data_analytics_service import DataAnalyticsService
from src.services.session_processing_service import SessionProcessingService
from src.services.user_service import UserService


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_data_analytics_service(
        db: DbSession = Depends(get_db)
        ) -> DataAnalyticsService:
    session_repo = SessionRepository(db)
    response_repo = ResponseRepository(db)
    response_word_repo = ResponseWordRepository(db)
    return DataAnalyticsService(
        session_repo=session_repo,
        response_repo=response_repo,
        response_word_repo=response_word_repo,
        )


def get_session_processing_service(
        db: DbSession = Depends(get_db)
        ) -> SessionProcessingService:
    session_repo = SessionRepository(db)
    response_repo = ResponseRepository(db)
    return SessionProcessingService(
        session_repo=session_repo,
        response_repo=response_repo,
        db=db,
        )


def get_user_service(
    db: DbSession = Depends(get_db),
) -> UserService:
    return UserService(UserRepository(db), db)