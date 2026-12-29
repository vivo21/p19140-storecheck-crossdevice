from __future__ import annotations

from datetime import datetime, timezone
from math import ceil
from typing import Any

from .models import Inspection


DESKTOP_FIELDS = [
    "id",
    "code",
    "store_id",
    "store_name",
    "region",
    "category",
    "status",
    "priority",
    "assignee",
    "scheduled_at",
    "score",
    "photo",
]


def iso_z(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _photo_url(inspection: Inspection) -> str:
    return f"/api/media/{inspection.category.asset}/1080.webp"


def serialize_inspection(
    inspection: Inspection, fields: list[str] | None = None
) -> dict[str, Any]:
    values: dict[str, Any] = {
        "id": inspection.id,
        "code": inspection.code,
        "store_id": inspection.store_id,
        "store_name": inspection.store.name,
        "region": inspection.store.region.name,
        "category": inspection.category.name,
        "status": inspection.status,
        "priority": inspection.priority,
        "assignee": inspection.assignee,
        "scheduled_at": iso_z(inspection.scheduled_at),
        "score": inspection.score,
        "photo": _photo_url(inspection),
    }
    selected = fields or DESKTOP_FIELDS
    return {field: values[field] for field in selected}


def serialize_page(
    inspections: list[Inspection],
    page: int,
    page_size: int,
    total: int,
    tier: str = "full",
    field_names: list[str] | None = None,
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    selected = field_names or DESKTOP_FIELDS
    return {
        "items": [serialize_inspection(item, selected) for item in inspections],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": ceil(total / page_size) if total else 0,
        },
        "device": {
            "tier": tier,
            "field_count": len(selected),
            "field_names": selected,
        },
        "filters": filters or {},
    }


def serialize_detail(inspection: Inspection) -> dict[str, Any]:
    payload = serialize_inspection(inspection)
    payload["title"] = inspection.title
    payload["notes"] = inspection.notes
    payload["store_address"] = inspection.store.address
    return payload
