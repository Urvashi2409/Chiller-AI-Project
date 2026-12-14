from app.core import constants
from app.core.exceptions import APIError
from app.core.security import hash_password
from app.repositories import sessions, users


async def get_user(db, user_id, *, lock=False):
    user = await users.by_id(db, user_id, lock=lock)
    if user is None:
        raise APIError(404, constants.ERROR_USER_NOT_FOUND, "The requested user does not exist.")
    return user


async def create_user(db, payload):
    password_hash = await hash_password(payload.password.get_secret_value())
    user = users.add_user(db, {
        **payload.model_dump(exclude={"password", "email"}),
        "email": payload.email.casefold(),
        "password_hash": password_hash,
    })
    await db.commit()
    return user


async def update_user(db, user_id, payload):
    values = payload.model_dump(exclude_unset=True, exclude={"password"})
    if any(value is None for value in values.values()) or (
        "password" in payload.model_fields_set and payload.password is None
    ):
        raise APIError(422, constants.ERROR_NULL_FIELD, "User fields cannot be set to null.")
    if "email" in values:
        values["email"] = values["email"].casefold()
    if payload.password is not None:
        values["password_hash"] = await hash_password(payload.password.get_secret_value())
    user = await get_user(db, user_id, lock=True)
    for field, value in values.items():
        setattr(user, field, value)
    if values.get("status") == constants.INACTIVE or "password_hash" in values:
        await sessions.revoke(db, user_id=user_id)
    await db.commit()
    await db.refresh(user)
    return user
