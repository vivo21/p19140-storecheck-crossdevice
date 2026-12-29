from __future__ import annotations

import hashlib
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
    """Serve a generated width/format variant, falling back to the 640 file."""
    validate_variant(asset_id, width, fmt)
    root = Path(media_dir) / "variants" / asset_id
    path = root / f"{width}.{fmt}"
    fallback = False
    if not path.is_file():
        path = root / f"640.{fmt}"
        fallback = True
    if not path.is_file():
        raise KeyError("media variant missing")
    content = path.read_bytes()
    etag = '"' + hashlib.sha256(content).hexdigest() + '"'
    headers = {
        "ETag": etag,
        "Cache-Control": "public, max-age=31536000, immutable",
    }
    if fallback:
        headers["X-Media-Fallback"] = "640"
    return content, CONTENT_TYPES[fmt], headers
