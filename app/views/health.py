from fastapi import APIRouter
from sqlalchemy.exc import SQLAlchemyError

from app.core import constants
from app.core.database import DB
from app.core.exceptions import APIError
from app.repositories.health import check_database
from app.schemas.common import Success

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=Success)
async def live():
    """Check that the API process is running."""
    return Success()


@router.get("/ready", response_model=Success)
async def ready(db: DB):
    """Check database connectivity."""
    try:
        await check_database(db)
    except (SQLAlchemyError, OSError) as exc:
        raise APIError(503, constants.ERROR_DATABASE_UNAVAILABLE, "The database is unavailable.") from exc
    return Success()
