from fastapi import APIRouter, Response

from app.core.database import DB
from app.core.dependencies import Machine
from app.schemas.common import EventResponse
from app.schemas.controller_event import ControllerEventRequest
from app.services.ingestion.controller_ingestion import ingest_controller

router = APIRouter(prefix="/ingestion/controller-events", tags=["Controller Ingestion"], dependencies=[Machine])


@router.post("", response_model=EventResponse, status_code=201)
async def ingest(payload: ControllerEventRequest, db: DB, response: Response):
    """Record an event reported by the upstream gateway."""
    result = await ingest_controller(db, payload)
    if result.duplicate:
        response.status_code = 200
    return result
