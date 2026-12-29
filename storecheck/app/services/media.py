from __future__ import annotations

from pathlib import Path


ASSET_IDS = ("fire", "cold", "shelf", "checkout", "warehouse")
WIDTHS = (320, 640, 1080)
FORMATS = ("webp", "jpeg")
CONTENT_TYPES = {"webp": "image/webp", "jpeg": "image/jpeg"}


def validate_variant(asset_id: str, width: int, fmt: str) -> None:
    if asset_id not in ASSET_IDS or width not in WIDTHS or fmt not in FORMATS:
        raise KeyError("unknown media variant")


def render_media(
    media_dir: Path, asset_id: str, width: int, fmt: str
) -> tuple[bytes, str, dict[str, str]]:
    """Desktop baseline serves the largest source image for every request."""
    validate_variant(asset_id, width, fmt)
    source = Path(media_dir) / "source" / f"{asset_id}.jpg"
    if not source.is_file():
        raise KeyError("media source missing")
    return source.read_bytes(), "image/jpeg", {}
