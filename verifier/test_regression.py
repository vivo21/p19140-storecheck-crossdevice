from __future__ import annotations

from sqlalchemy import text


DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
)


def _login(client):
    response = client.post(
        "/api/auth/login",
        json={"username": "duty_manager", "password": "storecheck-demo"},
    )
    assert response.status_code == 200, response.text
    return response.json()["token"]


def test_regression_login_preserves_manager_session(client):
    wrong = client.post(
        "/api/auth/login",
        json={"username": "duty_manager", "password": "wrong-password"},
    )
    assert wrong.status_code == 401
    token = _login(client)
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    manager = me.json()["manager"]
    assert manager["username"] == "duty_manager"
    assert manager["role"] == "店长"
    anonymous = client.get("/api/auth/me")
    assert anonymous.status_code == 401


def test_regression_filter_by_store_returns_only_that_store(client):
    response = client.get(
        "/api/inspections?store_id=ST-007&page=1&page_size=50",
        headers={"User-Agent": DESKTOP_UA},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["pagination"]["total"] == 34
    assert len(payload["items"]) == 34
    assert {item["store_id"] for item in payload["items"]} == {"ST-007"}


def test_regression_pagination_has_no_overlap_and_stable_totals(client):
    headers = {"User-Agent": DESKTOP_UA}
    first = client.get("/api/inspections?page=1&page_size=20", headers=headers).json()
    second = client.get("/api/inspections?page=2&page_size=20", headers=headers).json()
    assert first["pagination"] == {"page": 1, "page_size": 20, "total": 600, "pages": 30}
    assert second["pagination"] == {"page": 2, "page_size": 20, "total": 600, "pages": 30}
    first_ids = [item["id"] for item in first["items"]]
    second_ids = [item["id"] for item in second["items"]]
    assert len(first_ids) == 20 and len(second_ids) == 20
    assert set(first_ids).isdisjoint(second_ids)
    assert first_ids == list(range(600, 580, -1))
    assert second_ids == list(range(580, 560, -1))


def test_regression_statistics_match_seed_balances(client):
    response = client.get("/api/stats")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 600
    assert payload["store_count"] == 18
    assert [row["count"] for row in payload["by_region"]] == [200, 200, 200]
    assert [row["count"] for row in payload["by_category"]] == [120, 120, 120, 120, 120]
    assert {row["status"]: row["count"] for row in payload["by_status"]} == {
        "pending": 200,
        "in_progress": 200,
        "done": 200,
    }


def test_regression_submit_inspection_persists_and_cleans_up(client, app):
    token = _login(client)
    marker = "验收器回归提交"
    with app.state.engine.begin() as connection:
        connection.execute(text("DELETE FROM inspections WHERE notes = :marker"), {"marker": marker})
    created_id = None
    try:
        response = client.post(
            "/api/inspections",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "store_id": "ST-007",
                "category_id": "CT-04",
                "title": "收银通道回归巡检",
                "priority": "high",
                "assignee": "林澄",
                "scheduled_at": "2026-12-30T02:00:00Z",
                "notes": marker,
            },
        )
        assert response.status_code == 201, response.text
        created = response.json()
        created_id = created["id"]
        assert created_id == 601
        assert created["code"] == "SC-0601"
        assert created["store_id"] == "ST-007"
        assert created["status"] == "pending"
        assert created["notes"] == marker
        assert created["created_by"] == client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
        ).json()["manager"]["name"]
        detail = client.get(f"/api/inspections/{created_id}")
        assert detail.status_code == 200
        assert detail.json()["title"] == "收银通道回归巡检"
    finally:
        if created_id is not None:
            with app.state.engine.begin() as connection:
                connection.execute(
                    text("DELETE FROM inspections WHERE id = :created_id"), {"created_id": created_id}
                )
