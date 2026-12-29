from __future__ import annotations

import shutil
from io import BytesIO

from PIL import Image


DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
)
MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
)


def test_three_width_variants_are_real_images(client):
    for fmt in ("webp", "jpeg"):
        for width in (320, 640, 1080):
            response = client.get(f"/api/media/fire/{width}.{fmt}")
            assert response.status_code == 200, (fmt, width, response.text)
            decoded = Image.open(BytesIO(response.content))
            assert decoded.size == (width, width * 3 // 4)
            assert decoded.format == ("WEBP" if fmt == "webp" else "JPEG")


def test_photo_metadata_has_srcset_and_sizes(client):
    desktop = client.get(
        "/api/inspections?page=1&page_size=1", headers={"User-Agent": DESKTOP_UA}
    ).json()["items"][0]
    desktop_photo = desktop["photo"]
    assert isinstance(desktop_photo, dict)
    asset = desktop_photo["asset"]
    assert asset in {"fire", "cold", "shelf", "checkout", "warehouse"}
    assert desktop_photo["width"] == 1080
    assert desktop_photo["url"] == f"/api/media/{asset}/1080.webp"
    assert desktop_photo["srcset"] == (
        f"/api/media/{asset}/320.webp 320w, "
        f"/api/media/{asset}/640.webp 640w, "
        f"/api/media/{asset}/1080.webp 1080w"
    )
    assert desktop_photo["sizes"] == "(min-width: 1200px) 25vw, (min-width: 768px) 50vw, 100vw"

    mobile = client.get(
        "/api/inspections?page=1&page_size=1", headers={"User-Agent": MOBILE_UA}
    ).json()["items"][0]
    mobile_photo = mobile["photo"]
    assert isinstance(mobile_photo, dict)
    assert mobile_photo["width"] == 320
    assert mobile_photo["asset"] == asset
    assert mobile_photo["url"] == f"/api/media/{asset}/320.webp"
    assert mobile_photo["srcset"] == f"/api/media/{asset}/320.webp 320w"
    assert mobile_photo["sizes"] == "100vw"


def test_media_content_type_cache_control_and_etag(client):
    response = client.get("/api/media/cold/640.webp")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"
    assert response.headers["cache-control"] == "public, max-age=31536000, immutable"
    etag = response.headers["etag"]
    assert etag.startswith('"') and etag.endswith('"') and len(etag) > 10
    cached = client.get("/api/media/cold/640.webp", headers={"If-None-Match": etag})
    assert cached.status_code == 304


def test_all_variants_are_at_most_120kb(client):
    assets = ("fire", "cold", "shelf", "checkout", "warehouse")
    for asset in assets:
        for width in (320, 640, 1080):
            for fmt in ("webp", "jpeg"):
                response = client.get(f"/api/media/{asset}/{width}.{fmt}")
                assert response.status_code == 200, (asset, width, fmt)
                assert 0 < len(response.content) <= 120 * 1024, (
                    asset,
                    width,
                    fmt,
                    len(response.content),
                )


def test_missing_width_falls_back_to_640(client, app, tmp_path):
    target = tmp_path / "media"
    shutil.copytree(app.state.media_dir, target)
    missing = target / "variants" / "cold" / "1080.webp"
    missing.unlink()
    original_media_dir = app.state.media_dir
    app.state.media_dir = target
    try:
        response = client.get("/api/media/cold/1080.webp")
        assert response.status_code == 200, response.text
        assert response.headers.get("X-Media-Fallback") == "640"
        assert Image.open(BytesIO(response.content)).size == (640, 480)
        expected = (target / "variants" / "cold" / "640.webp").read_bytes()
        assert response.content == expected
    finally:
        app.state.media_dir = original_media_dir
