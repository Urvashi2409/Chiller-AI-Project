from uuid import UUID

from fastapi import APIRouter

from app.core import constants
from app.core.database import DB
from app.core.dependencies import Admin, CurrentUser
from app.repositories.chillers import list_sites
from app.schemas.common import Limit, Offset
from app.schemas.site import SiteCreate, SiteResponse, SiteUpdate
from app.services.configuration import create_site, get_site, update_site

router = APIRouter(prefix="/sites", tags=["Sites"])


@router.post("", response_model=SiteResponse, status_code=201)
async def create(payload: SiteCreate, admin: Admin, db: DB):
    return await create_site(db, payload)


@router.get("", response_model=list[SiteResponse])
async def list_all(user: CurrentUser, db: DB, limit: Limit = constants.DEFAULT_PAGE_SIZE, offset: Offset = 0):
    return await list_sites(db, limit, offset)


@router.get("/{site_id}", response_model=SiteResponse)
async def get(site_id: UUID, user: CurrentUser, db: DB):
    return await get_site(db, site_id)


@router.patch("/{site_id}", response_model=SiteResponse)
async def update(site_id: UUID, payload: SiteUpdate, admin: Admin, db: DB):
    return await update_site(db, site_id, payload)
