import asyncio
import sys
from getpass import getpass

from pydantic import ValidationError

from app.core import constants
from app.core.database import Session, engine, try_job_lock
from app.core.security import hash_password
from app.repositories import users
from app.schemas.user import UserCreate


async def bootstrap(payload):
    password_hash = await hash_password(payload.password.get_secret_value())
    async with Session.begin() as db:
        if not await try_job_lock(db, constants.BOOTSTRAP_LOCK):
            raise SystemExit("Administrator bootstrap is already in progress.")
        if await users.list_users(db, limit=1, offset=0):
            raise SystemExit("This database already has users. Use administrator user management.")
        user = users.add_user(db, {
            "name": payload.name, "email": payload.email.casefold(),
            "role": constants.ADMIN, "password_hash": password_hash,
        })
        await db.flush()
        return user.user_id


async def main():
    if not sys.stdin.isatty():
        raise SystemExit("Run administrator bootstrap from an interactive terminal.")
    name = input("Administrator name: ")
    email = input("Administrator email: ")
    password = getpass("Password: ")
    if password != getpass("Repeat password: "):
        raise SystemExit("Passwords do not match.")
    try:
        payload = UserCreate(name=name, email=email, password=password, role=constants.ADMIN)
    except ValidationError:
        raise SystemExit("Provide a valid name, email, and a password of 12 to 1024 characters.") from None
    try:
        print("Created administrator", await bootstrap(payload))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
