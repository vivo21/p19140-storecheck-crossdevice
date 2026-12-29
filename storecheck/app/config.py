from __future__ import annotations

import os
from pathlib import Path


APP_DIR = Path(__file__).resolve().parent
STORE_ROOT = APP_DIR.parent
DEFAULT_MEDIA_DIR = APP_DIR / "static" / "media"
WEB_DIST_DIR = STORE_ROOT / "web" / "dist"
SEED_FILE = APP_DIR / "seed_data.json"


def database_url() -> str:
    value = os.environ.get("DATABASE_URL") or os.environ.get("STORECHECK_DATABASE_URL")
    if not value:
        raise RuntimeError(
            "DATABASE_URL is required, for example postgresql+psycopg://postgres:<password>@127.0.0.1:5433/storecheck"
        )
    return value


def media_dir() -> Path:
    return Path(os.environ.get("STORECHECK_MEDIA_DIR", DEFAULT_MEDIA_DIR))


def manager_username() -> str:
    return os.environ.get("STORECHECK_MANAGER_USERNAME", "duty_manager")


def manager_password() -> str:
    return os.environ.get("STORECHECK_MANAGER_PASSWORD", "storecheck-demo")


def manager_name() -> str:
    return os.environ.get("STORECHECK_MANAGER_NAME", "值班店长 林澄")


def manager_store() -> str:
    return os.environ.get("STORECHECK_MANAGER_STORE", "ST-001")
