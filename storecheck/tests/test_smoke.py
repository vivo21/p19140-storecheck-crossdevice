from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    if not os.environ.get("DATABASE_URL"):
        pytest.skip("DATABASE_URL is required for the smoke test")
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_seeded_pagination(client):
    response = client.get("/api/inspections?page=1&page_size=20")
    assert response.status_code == 200
    payload = response.json()
    assert payload["pagination"]["total"] == 600
    assert len(payload["items"]) == 20


def test_stats_are_balanced(client):
    response = client.get("/api/stats")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 600
    assert [row["count"] for row in payload["by_region"]] == [200, 200, 200]
    assert [row["count"] for row in payload["by_category"]] == [120] * 5


def test_manager_login_and_me(client):
    response = client.post(
        "/api/auth/login",
        json={"username": "duty_manager", "password": "storecheck-demo"},
    )
    assert response.status_code == 200
    token = response.json()["token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["manager"]["role"] == "店长"
