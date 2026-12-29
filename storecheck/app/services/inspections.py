from __future__ import annotations

from datetime import datetime, timezone
from math import ceil

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..models import Category, Inspection, Store
from ..schemas import InspectionCreate


def _base_query():
    return select(Inspection).options(
        joinedload(Inspection.store).joinedload(Store.region),
        joinedload(Inspection.category),
    )


def list_inspections(
    session: Session,
    page: int,
    page_size: int,
    store_id: str | None = None,
    category_id: str | None = None,
    status: str | None = None,
) -> tuple[list[Inspection], int, int]:
    conditions = []
    if store_id:
        conditions.append(Inspection.store_id == store_id)
    if category_id:
        conditions.append(Inspection.category_id == category_id)
    if status:
        conditions.append(Inspection.status == status)

    count_statement = select(func.count()).select_from(Inspection)
    statement = _base_query()
    for condition in conditions:
        count_statement = count_statement.where(condition)
        statement = statement.where(condition)
    total = int(session.scalar(count_statement) or 0)
    statement = (
        statement.order_by(Inspection.scheduled_at.desc(), Inspection.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = list(session.scalars(statement).all())
    return rows, total, ceil(total / page_size) if total else 0


def get_inspection(session: Session, inspection_id: int) -> Inspection | None:
    return session.scalar(_base_query().where(Inspection.id == inspection_id))


def list_stores(session: Session) -> list[Store]:
    return list(
        session.scalars(
            select(Store).options(joinedload(Store.region)).order_by(Store.id.asc())
        ).all()
    )


def list_categories(session: Session) -> list[Category]:
    return list(session.scalars(select(Category).order_by(Category.id.asc())).all())


def create_inspection(session: Session, payload: InspectionCreate) -> Inspection:
    store = session.get(Store, payload.store_id)
    if store is None:
        raise ValueError("store_not_found")
    category = session.get(Category, payload.category_id)
    if category is None:
        raise ValueError("category_not_found")
    next_id = int(session.scalar(select(func.coalesce(func.max(Inspection.id), 0))) or 0) + 1
    scheduled_at = payload.scheduled_at
    if scheduled_at.tzinfo is None:
        scheduled_at = scheduled_at.replace(tzinfo=timezone.utc)
    inspection = Inspection(
        id=next_id,
        code=f"SC-{next_id:04d}",
        store_id=payload.store_id,
        category_id=payload.category_id,
        title=payload.title.strip(),
        status="pending",
        priority=payload.priority,
        assignee=payload.assignee.strip(),
        scheduled_at=scheduled_at.astimezone(timezone.utc),
        score=0,
        notes=payload.notes.strip(),
    )
    session.add(inspection)
    session.commit()
    created = get_inspection(session, next_id)
    assert created is not None
    return created
