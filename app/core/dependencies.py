import secrets
from typing import Annotated

from fastapi import Cookie, Depends, Header, Request

from app.core import constants
from app.core.config import settings
from app.core.database import DB
from app.core.exceptions import APIError
from app.core.security import csrf_token, token_hash, validate_origin
from app.models.regular.user import User
from app.repositories.sessions import active_user
from app.services.auth.authorization import require_role

SessionCookie = Annotated[str | None, Cookie(alias=constants.SESSION_COOKIE, max_length=128)]


async def get_current_user(
    request: Request, db: DB, token: SessionCookie = None,
    csrf: Annotated[str | None, Header(alias=constants.CSRF_HEADER)] = None,
):
    user = await active_user(db, token_hash(token)) if token else None
    if user is None:
        raise APIError(401, constants.ERROR_UNAUTHENTICATED, "Sign in to continue.")
    if request.method not in constants.SAFE_HTTP_METHODS:
        validate_origin(request.headers.get("origin"))
        if not csrf or not secrets.compare_digest(csrf.encode(), csrf_token(token).encode()):
            raise APIError(403, constants.ERROR_INVALID_CSRF, "A valid CSRF token is required.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_admin(user: CurrentUser):
    return require_role(user, constants.ADMIN)


async def require_technician_or_admin(user: CurrentUser):
    return require_role(user, constants.ADMIN, constants.TECHNICIAN)


Admin = Annotated[User, Depends(require_admin)]
Technician = Annotated[User, Depends(require_technician_or_admin)]


async def require_machine(secret: Annotated[str | None, Header(alias=constants.INGESTION_SECRET_HEADER)] = None):
    expected = settings.ingestion_secret.get_secret_value()
    if not expected or not secret or not secrets.compare_digest(secret.encode(), expected.encode()):
        raise APIError(401, constants.ERROR_INVALID_INGESTION_SECRET, "Valid machine credentials are required.")


Machine = Depends(require_machine)
