from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Mapping

from starlette.middleware.base import BaseHTTPMiddleware


Tier = Literal["lite", "standard", "full"]

LITE_FIELDS = ("id", "store_name", "category", "status", "scheduled_at", "photo")
STANDARD_FIELDS = (
    "id",
    "store_name",
    "region",
    "category",
    "status",
    "priority",
    "assignee",
    "scheduled_at",
    "photo",
)
FULL_FIELDS = (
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
)
TIER_FIELDS: dict[str, tuple[str, ...]] = {
    "lite": LITE_FIELDS,
    "standard": STANDARD_FIELDS,
    "full": FULL_FIELDS,
}
TIER_WIDTHS = {"lite": 320, "standard": 640, "full": 1080}
VARY_HEADER = "User-Agent, Sec-CH-UA, Sec-CH-UA-Mobile, Sec-CH-UA-Platform, Save-Data"


@dataclass(frozen=True)
class DeviceProfile:
    tier: Tier
    fields: tuple[str, ...]
    image_width: int

    @classmethod
    def for_tier(cls, tier: Tier) -> "DeviceProfile":
        return cls(tier=tier, fields=TIER_FIELDS[tier], image_width=TIER_WIDTHS[tier])

    @property
    def field_count(self) -> int:
        return len(self.fields)


def _ua_is_tablet(user_agent: str) -> bool:
    lowered = user_agent.lower()
    if "ipad" in lowered or "tablet" in lowered:
        return True
    return "android" in lowered and "mobile" not in lowered


def _ua_is_phone(user_agent: str) -> bool:
    lowered = user_agent.lower()
    return any(token in lowered for token in ("iphone", "windows phone")) or (
        "mobile" in lowered and not _ua_is_tablet(user_agent)
    )


def detect_device(headers: Mapping[str, str]) -> DeviceProfile:
    """Client Hints win over User-Agent. Save-Data always forces lite."""
    user_agent = headers.get("user-agent", "")
    save_data = headers.get("save-data", "").strip().lower() == "on"
    if save_data:
        return DeviceProfile.for_tier("lite")

    ch_mobile = headers.get("sec-ch-ua-mobile")
    platform = headers.get("sec-ch-ua-platform", "").strip().strip('"').lower()
    if ch_mobile is not None:
        if ch_mobile.strip() == "?1":
            return DeviceProfile.for_tier("lite")
        if platform in {"android", "ipados", "ios", "chrome os"}:
            return DeviceProfile.for_tier("standard")
        if platform in {"windows", "macos", "linux"}:
            return DeviceProfile.for_tier("full")
        return DeviceProfile.for_tier("standard" if _ua_is_tablet(user_agent) else "full")

    if _ua_is_tablet(user_agent):
        return DeviceProfile.for_tier("standard")
    if _ua_is_phone(user_agent):
        return DeviceProfile.for_tier("lite")
    return DeviceProfile.for_tier("full")


class DeviceProfileMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request.state.device = detect_device(request.headers)
        return await call_next(request)
