from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import config
from .models import Category, Inspection, Region, Store


def load_seed() -> dict:
    with config.SEED_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def seed_if_empty(session: Session) -> int:
    count = session.scalar(select(func.count()).select_from(Inspection)) or 0
    if count:
        return count
    dataset = load_seed()
    for region in dataset["regions"]:
        session.add(Region(**region))
    session.flush()
    for store in dataset["stores"]:
        session.add(Store(**store))
    for category in dataset["categories"]:
        session.add(Category(**category))
    session.flush()
    rows = []
    for item in dataset["inspections"]:
        scheduled_at = datetime.fromisoformat(item["scheduled_at"].replace("Z", "+00:00"))
        rows.append(
            Inspection(
                id=item["id"],
                code=item["code"],
                store_id=item["store_id"],
                category_id=item["category_id"],
                title=item["title"],
                status=item["status"],
                priority=item["priority"],
                assignee=item["assignee"],
                scheduled_at=scheduled_at,
                score=item["score"],
                notes=item["notes"],
            )
        )
    session.add_all(rows)
    session.commit()
    return len(rows)
