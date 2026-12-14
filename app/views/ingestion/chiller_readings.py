from fastapi import APIRouter, Response

from app.core.database import DB
from app.core.dependencies import Machine
from app.schemas.chiller_reading import BatchRequest, BatchResponse, ChillerReadingRequest, ChillerReadingResponse
from app.services.ingestion.chiller_ingestion import ingest_readings

router = APIRouter(prefix="/ingestion/chiller-readings", tags=["Chiller Ingestion"], dependencies=[Machine])


@router.post("", response_model=ChillerReadingResponse, status_code=201)
async def ingest_one(payload: ChillerReadingRequest, db: DB, response: Response):
    """Store a reading received from the Physics Layer."""
    result, = await ingest_readings(db, [payload])
    if result.duplicate:
        response.status_code = 200
    return result


@router.post("/batch", response_model=BatchResponse, status_code=201)
async def ingest_batch(payload: BatchRequest, db: DB, response: Response):
    """Store a batch atomically and report exact retries."""
    results = await ingest_readings(db, payload.readings)
    if all(result.duplicate for result in results):
        response.status_code = 200
    return BatchResponse(readings=results)
