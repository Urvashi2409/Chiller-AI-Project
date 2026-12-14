from uuid import UUID

from fastapi import APIRouter

from app.core import constants
from app.core.database import DB
from app.core.dependencies import Admin
from app.repositories.users import list_users
from app.schemas.common import Limit, Offset
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from app.services.user_management import create_user, get_user, update_user

router = APIRouter(prefix="/users", tags=["User Management"])


@router.post("", response_model=UserResponse, status_code=201)
async def create(payload: UserCreate, admin: Admin, db: DB):
    return await create_user(db, payload)


@router.get("", response_model=list[UserResponse])
async def list_all(admin: Admin, db: DB, limit: Limit = constants.DEFAULT_PAGE_SIZE, offset: Offset = 0):
    return await list_users(db, limit, offset)


@router.get("/{user_id}", response_model=UserResponse)
async def get(user_id: UUID, admin: Admin, db: DB):
    return await get_user(db, user_id)


@router.patch("/{user_id}", response_model=UserResponse)
async def update(user_id: UUID, payload: UserUpdate, admin: Admin, db: DB):
    return await update_user(db, user_id, payload)
