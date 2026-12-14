from uuid import UUID

from fastapi import APIRouter, Response

from app.core.database import DB
from app.core.dependencies import Technician
from app.schemas.common import EventResponse
from app.schemas.human_action_event import HumanActionRequest
from app.services.ingestion.human_action_ingestion import ingest_action

router = APIRouter(prefix="/chillers", tags=["Human Action Ingestion"])


@router.post("/{chiller_id}/actions", response_model=EventResponse, status_code=201)
async def record(chiller_id: UUID, payload: HumanActionRequest, actor: Technician, db: DB, response: Response):
    """Append a human action to the chiller's history."""
    result = await ingest_action(db, chiller_id, payload, actor.user_id)
    if result.duplicate:
        response.status_code = 200
    return result
