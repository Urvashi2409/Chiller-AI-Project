from sqlalchemy import delete, select, update

from app.core import constants
from app.core.database import utcnow
from app.models.regular.user import User
from app.models.regular.user_session import UserSession


def add_session(db, **values):
    db.add(UserSession(**values))


async def active_user(db, digest):
    return await db.scalar(
        select(User).join(UserSession).where(
            UserSession.token_hash == digest,
            UserSession.expires_at > utcnow(),
            UserSession.revoked_at.is_(None),
            User.status == constants.ACTIVE,
        )
    )


async def revoke(db, *, digest=None, user_id=None):
    match = UserSession.token_hash == digest if digest is not None else UserSession.user_id == user_id
    await db.execute(
        update(UserSession).where(match, UserSession.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


async def purge_expired(db):
    await db.execute(delete(UserSession).where(UserSession.expires_at <= utcnow()))
