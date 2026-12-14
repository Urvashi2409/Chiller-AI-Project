from sqlalchemy import select

from app.models.regular.user import User


async def by_email(db, email):
    return await db.scalar(select(User).where(User.email == email))


async def by_id(db, user_id, *, lock=False):
    query = select(User).where(User.user_id == user_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return await db.scalar(query)


async def list_users(db, limit, offset):
    return list(await db.scalars(select(User).order_by(User.user_id).limit(limit).offset(offset)))


def add_user(db, values):
    user = User(**values)
    db.add(user)
    return user
