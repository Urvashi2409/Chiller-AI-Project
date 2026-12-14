from uuid import UUID

from fastapi import APIRouter

from app.core import constants
from app.core.database import DB
from app.core.dependencies import Admin, CurrentUser
from app.repositories.chillers import list_chillers
from app.schemas.common import Limit, Offset
from app.schemas.chiller import ChillerCreate, ChillerResponse, ChillerUpdate
from app.services.configuration import create_chiller, get_chiller, update_chiller

router = APIRouter(prefix="/chillers", tags=["Chillers"])


@router.post("", response_model=ChillerResponse, status_code=201)
async def create(payload: ChillerCreate, admin: Admin, db: DB):
    return await create_chiller(db, payload)


@router.get("", response_model=list[ChillerResponse])
async def list_all(user: CurrentUser, db: DB, limit: Limit = constants.DEFAULT_PAGE_SIZE, offset: Offset = 0):
    return await list_chillers(db, limit, offset)


@router.get("/{chiller_id}", response_model=ChillerResponse)
async def get(chiller_id: UUID, user: CurrentUser, db: DB):
    return await get_chiller(db, chiller_id)


@router.patch("/{chiller_id}", response_model=ChillerResponse)
async def update(chiller_id: UUID, payload: ChillerUpdate, admin: Admin, db: DB):
    return await update_chiller(db, chiller_id, payload, admin.user_id)
