from fastapi import APIRouter, Request, Response

from app.core import constants
from app.core.config import settings
from app.core.database import DB
from app.core.dependencies import CurrentUser, SessionCookie
from app.core.security import csrf_token, validate_origin
from app.schemas.auth import AuthResponse, LoginRequest
from app.schemas.common import Success
from app.schemas.user import UserResponse
from app.services.auth.authentication import login
from app.services.auth.session import logout

router = APIRouter(prefix="/auth", tags=["Authentication"])


def auth_response(user, token):
    return AuthResponse(**UserResponse.model_validate(user).model_dump(), csrf_token=csrf_token(token))


@router.post("/login", response_model=AuthResponse)
async def login_user(payload: LoginRequest, request: Request, response: Response, db: DB):
    """Start a browser session."""
    validate_origin(request.headers.get("origin"))
    user, token = await login(db, payload, request.client.host if request.client else "unknown")
    response.set_cookie(
        constants.SESSION_COOKIE, token, httponly=True, secure=settings.cookie_secure,
        samesite=constants.COOKIE_SAMESITE, path=constants.COOKIE_PATH, max_age=settings.session_expiry_hours * 3600,
    )
    response.headers["Cache-Control"] = "no-store"
    return auth_response(user, token)


@router.get("/me", response_model=AuthResponse)
async def me(user: CurrentUser, response: Response, token: SessionCookie = None):
    """Return the active user and session CSRF token."""
    response.headers["Cache-Control"] = "no-store"
    return auth_response(user, token)


@router.post("/logout", response_model=Success)
async def logout_user(user: CurrentUser, db: DB, response: Response, token: SessionCookie = None):
    """Revoke the current session."""
    await logout(db, token)
    response.delete_cookie(constants.SESSION_COOKIE, path=constants.COOKIE_PATH, secure=settings.cookie_secure, httponly=True, samesite=constants.COOKIE_SAMESITE)
    return Success()
