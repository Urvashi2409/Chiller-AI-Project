import logging

from app.core import constants
from app.core.exceptions import APIError

logger = logging.getLogger(__name__)


def require_role(user, *roles):
    if user.role not in roles:
        logger.info("role_denied")
        raise APIError(403, constants.ERROR_FORBIDDEN, "Your role does not permit this operation.")
    return user
