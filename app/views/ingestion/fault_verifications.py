from uuid import UUID

from fastapi import APIRouter, Response

from app.core.database import DB
from app.core.dependencies import Technician
from app.schemas.common import EventResponse
from app.schemas.fault_verification import FaultVerificationRequest
from app.services.ingestion.fault_verification_ingestion import verify_fault

router = APIRouter(prefix="/chillers", tags=["Fault Verification"])


@router.post("/{chiller_id}/fault-verifications", response_model=EventResponse, status_code=201)
async def record(chiller_id: UUID, payload: FaultVerificationRequest, actor: Technician, db: DB, response: Response):
    """Record a technician's physical fault verification."""
    result = await verify_fault(db, chiller_id, payload, actor.user_id)
    if result.duplicate:
        response.status_code = 200
    return result
