from sqlalchemy import select

from app.models.regular.chiller import Chiller
from app.models.regular.site import Site


async def site_by_id(db, site_id):
    return await db.get(Site, site_id)


async def chiller_by_id(db, chiller_id, *, lock=False):
    query = select(Chiller).where(Chiller.chiller_id == chiller_id)
    if lock:
        query = query.with_for_update()
    return await db.scalar(query)


async def list_sites(db, limit, offset):
    return list(await db.scalars(select(Site).order_by(Site.site_id).limit(limit).offset(offset)))


async def list_chillers(db, limit, offset):
    return list(await db.scalars(select(Chiller).order_by(Chiller.chiller_id).limit(limit).offset(offset)))


async def reading_assets(db, ids):
    rows = await db.execute(
        select(Chiller.chiller_id, Chiller.site_id, Chiller.status)
        .where(Chiller.chiller_id.in_(ids)).order_by(Chiller.chiller_id)
        .with_for_update(read=True)
    )
    return {row.chiller_id: row for row in rows}


def add_site(db, values):
    site = Site(**values)
    db.add(site)
    return site


def add_chiller(db, values):
    chiller = Chiller(**values)
    db.add(chiller)
    return chiller
