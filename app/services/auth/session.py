import secrets
from datetime import timedelta

from app.core import constants
from app.core.config import settings
from app.core.database import utcnow
from app.core.security import token_hash
from app.repositories import sessions


def create_session(db, user_id):
    token = secrets.token_urlsafe(constants.SESSION_TOKEN_BYTES)
    now = utcnow()
    sessions.add_session(
        db, user_id=user_id, token_hash=token_hash(token), created_at=now,
        expires_at=now + timedelta(hours=settings.session_expiry_hours),
    )
    return token


async def logout(db, token):
    await sessions.revoke(db, digest=token_hash(token))
    await db.commit()
