import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from src.dependencies import get_data_analytics_service
from src.schemas.response_data import (
    MultiSessionAggregate,
    MultiSessionAggregateFilter,
    MultiSessionPageFilter,
    SessionAggregate,
    SessionAggregateList,
)
from src.services.data_analytics_service import DataAnalyticsService

session_router = APIRouter(prefix="/sessions")

@session_router.get("/{session_id}/aggregate", response_model=SessionAggregate)
def get_session_aggregate(
    session_id: uuid.UUID,
    service: Annotated[
        DataAnalyticsService, Depends(get_data_analytics_service)
    ],
):
    aggregate = service.get_session_aggregate(session_id)
    if aggregate is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return aggregate

@session_router.get(
    "/aggregates/individual", response_model=SessionAggregateList
)
def get_session_aggregates(
    filter: Annotated[
        MultiSessionPageFilter, Query()
    ],
    service: Annotated[
        DataAnalyticsService, Depends(get_data_analytics_service)
    ],
):
    return SessionAggregateList(
        aggregates=service.get_session_aggregates(filter)
    )

@session_router.get(
    "/aggregates/grouped", response_model=MultiSessionAggregate
)
def get_session_grouped_aggregate(
    filter: Annotated[
        MultiSessionAggregateFilter, Query()
    ],
    service: Annotated[
        DataAnalyticsService, Depends(get_data_analytics_service)
    ],
):
    return service.get_multi_session_aggregate(filter)

data_analysis_router = APIRouter(prefix="/data-analysis")
data_analysis_router.include_router(session_router)