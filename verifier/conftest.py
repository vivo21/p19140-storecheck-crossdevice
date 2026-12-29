from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
STORE_ROOT = ROOT / "storecheck"
sys.path.insert(0, str(STORE_ROOT))


def pytest_configure(config):
    if not (os.environ.get("DATABASE_URL") or os.environ.get("STORECHECK_DATABASE_URL")):
        raise pytest.UsageError(
            "DATABASE_URL is required, for example postgresql+psycopg://postgres:<password>@127.0.0.1:5433/storecheck_verify"
        )


from app.main import app as application  # noqa: E402


@pytest.fixture(scope="session")
def app():
    return application


@pytest.fixture(scope="session")
def client(app):
    with TestClient(app) as test_client:
        yield test_client
    app.state.engine.dispose()
