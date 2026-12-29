from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Category, Inspection, Region, Store


def overview(session: Session, store_id: str | None = None) -> dict:
    where = [Inspection.store_id == store_id] if store_id else []

    total = int(
        session.scalar(select(func.count()).select_from(Inspection).where(*where)) or 0
    )
    store_count = int(
        session.scalar(
            select(func.count(func.distinct(Inspection.store_id))).where(*where)
        )
        or 0
    )
    region_rows = session.execute(
        select(Region.name, func.count(Inspection.id))
        .join(Store, Store.region_id == Region.id)
        .join(Inspection, Inspection.store_id == Store.id)
        .where(*where)
        .group_by(Region.id, Region.name)
        .order_by(Region.id)
    ).all()
    category_rows = session.execute(
        select(Category.name, func.count(Inspection.id))
        .join(Inspection, Inspection.category_id == Category.id)
        .where(*where)
        .group_by(Category.id, Category.name)
        .order_by(Category.id)
    ).all()
    status_rows = session.execute(
        select(Inspection.status, func.count(Inspection.id))
        .where(*where)
        .group_by(Inspection.status)
        .order_by(Inspection.status)
    ).all()
    return {
        "total": total,
        "store_count": store_count,
        "by_region": [{"name": name, "count": int(count)} for name, count in region_rows],
        "by_category": [{"name": name, "count": int(count)} for name, count in category_rows],
        "by_status": [{"status": status, "count": int(count)} for status, count in status_rows],
    }
