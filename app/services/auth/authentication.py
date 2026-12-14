import logging
from collections import OrderedDict
from time import monotonic

from app.core import constants
from app.core.exceptions import APIError
from app.core.security import verify_password
from app.repositories import users
from app.services.auth.session import create_session

logger = logging.getLogger(__name__)
_attempts: OrderedDict[str, tuple[float, int]] = OrderedDict()


def limit_login(client_ip: str):
    now = monotonic()
    while _attempts and next(iter(_attempts.values()))[0] <= now:
        _attempts.popitem(last=False)
    expiry, attempts = _attempts.get(client_ip, (now + constants.LOGIN_WINDOW_SECONDS, 0))
    if attempts >= constants.LOGIN_ATTEMPT_LIMIT or (client_ip not in _attempts and len(_attempts) >= constants.LOGIN_TRACKED_CLIENT_LIMIT):
        logger.info("login_throttled")
        raise APIError(429, constants.ERROR_LOGIN_THROTTLED, "Too many attempts. Try again later.")
    _attempts[client_ip] = (expiry, attempts + 1)


async def login(db, credentials, client_ip):
    limit_login(client_ip)
    user = await users.by_email(db, credentials.email.casefold())
    user_id, password_hash = (user.user_id, user.password_hash) if user else (None, None)
    await db.rollback()
    if await verify_password(password_hash, credentials.password.get_secret_value()):
        user = await users.by_id(db, user_id, lock=True)
        if user and user.status == constants.ACTIVE and user.password_hash == password_hash:
            token = create_session(db, user.user_id)
            await db.commit()
            logger.info("login_succeeded")
            return user, token
    logger.info("login_rejected")
    raise APIError(401, constants.ERROR_INVALID_CREDENTIALS, "Invalid email or password.")
