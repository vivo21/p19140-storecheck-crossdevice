from __future__ import annotations

from datetime import datetime, timezone
from math import ceil
from typing import Any

from .device import DeviceProfile, FULL_FIELDS
from .models import Inspection


def iso_z(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _photo_payload(inspection: Inspection, profile: DeviceProfile) -> dict[str, Any]:
    asset = inspection.category.asset
    width = profile.image_width
    if profile.tier == "full":
        widths = (320, 640, 1080)
        sizes = "(min-width: 1200px) 25vw, (min-width: 768px) 50vw, 100vw"
    elif profile.tier == "standard":
        widths = (320, 640)
        sizes = "(min-width: 768px) 50vw, 100vw"
    else:
        widths = (320,)
        sizes = "100vw"
    return {
        "asset": asset,
        "alt": f"{inspection.category.name}巡检示意图",
        "width": width,
        "url": f"/api/media/{asset}/{width}.webp",
        "jpeg": f"/api/media/{asset}/{width}.jpeg",
        "srcset": ", ".join(f"/api/media/{asset}/{item}.webp {item}w" for item in widths),
        "sizes": sizes,
    }


def serialize_inspection(
    inspection: Inspection,
    profile: DeviceProfile,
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
        "photo": _photo_payload(inspection, profile),
    }
    return {field: values[field] for field in FULL_FIELDS}


def serialize_page(
    inspections: list[Inspection],
    page: int,
    page_size: int,
    total: int,
    profile: DeviceProfile,
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "items": [serialize_inspection(item, profile) for item in inspections],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": ceil(total / page_size) if total else 0,
        },
        "device": {
            "tier": profile.tier,
            "field_count": len(FULL_FIELDS),
            "field_names": list(FULL_FIELDS),
        },
        "filters": filters or {},
    }


def serialize_detail(
    inspection: Inspection, profile: DeviceProfile | None = None
) -> dict[str, Any]:
    payload = serialize_inspection(inspection, profile or DeviceProfile.for_tier("full"))
    payload["title"] = inspection.title
    payload["assignee"] = inspection.assignee
    payload["region"] = inspection.store.region.name
    payload["priority"] = inspection.priority
    payload["notes"] = inspection.notes
    payload["store_address"] = inspection.store.address
    return payload
