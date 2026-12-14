import asyncio
import hashlib
import hmac
import secrets
from concurrent.futures import ThreadPoolExecutor

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core import constants
from app.core.config import settings
from app.core.exceptions import APIError

_hasher = PasswordHasher()
_pool = ThreadPoolExecutor(max_workers=constants.PASSWORD_WORKERS, thread_name_prefix="argon2")
_slots = asyncio.Semaphore(constants.PASSWORD_WORKERS)
_dummy_hash = _hasher.hash(secrets.token_urlsafe(constants.SESSION_TOKEN_BYTES))


async def run_password_operation(operation, *args):
    await _slots.acquire()
    loop = asyncio.get_running_loop()
    try:
        task = loop.run_in_executor(_pool, operation, *args)
    except BaseException:
        _slots.release()
        raise
    task.add_done_callback(lambda _: _slots.release())
    return await asyncio.shield(task)


async def hash_password(password: str) -> str:
    return await run_password_operation(_hasher.hash, password)


async def verify_password(stored: str | None, password: str) -> bool:
    try:
        verified = await run_password_operation(_hasher.verify, stored or _dummy_hash, password)
        return verified and stored is not None
    except (InvalidHashError, VerificationError):
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def csrf_token(token: str) -> str:
    return hmac.new(token.encode(), constants.CSRF_CONTEXT, hashlib.sha256).hexdigest()


def validate_origin(origin: str | None):
    allowed = {value.strip() for value in settings.allowed_origins.split(",") if value.strip()}
    if origin not in allowed:
        raise APIError(403, constants.ERROR_INVALID_ORIGIN, "The request origin is not allowed.")
