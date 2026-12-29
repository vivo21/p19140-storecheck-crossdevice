from __future__ import annotations


DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
)
MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
)
TABLET_UA = (
    "Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
)

FULL_FIELDS = [
    "id", "code", "store_id", "store_name", "region", "category",
    "status", "priority", "assignee", "scheduled_at", "score", "photo",
]
STANDARD_FIELDS = [
    "id", "store_name", "region", "category", "status", "priority",
    "assignee", "scheduled_at", "photo",
]
LITE_FIELDS = ["id", "store_name", "category", "status", "scheduled_at", "photo"]


def _page(client, user_agent: str, extra_headers: dict[str, str] | None = None):
    headers = {"User-Agent": user_agent}
    headers.update(extra_headers or {})
    response = client.get("/api/inspections?page=1&page_size=1", headers=headers)
    assert response.status_code == 200, response.text
    return response, response.json()


def test_mobile_user_agent_returns_lite_six_fields(client):
    _, payload = _page(client, MOBILE_UA)
    assert payload["device"]["tier"] == "lite"
    assert payload["device"]["field_count"] == 6
    assert payload["device"]["field_names"] == LITE_FIELDS
    assert list(payload["items"][0].keys()) == LITE_FIELDS
    assert payload["items"][0]["photo"]["width"] == 320


def test_tablet_user_agent_returns_standard_nine_fields(client):
    _, payload = _page(client, TABLET_UA)
    assert payload["device"]["tier"] == "standard"
    assert payload["device"]["field_count"] == 9
    assert payload["device"]["field_names"] == STANDARD_FIELDS
    assert list(payload["items"][0].keys()) == STANDARD_FIELDS
    assert payload["items"][0]["photo"]["width"] == 640


def test_desktop_user_agent_returns_full_twelve_fields(client):
    _, payload = _page(client, DESKTOP_UA)
    assert payload["device"]["tier"] == "full"
    assert payload["device"]["field_count"] == 12
    assert payload["device"]["field_names"] == FULL_FIELDS
    assert list(payload["items"][0].keys()) == FULL_FIELDS


def test_client_hint_takes_priority_over_user_agent(client):
    _, payload = _page(
        client,
        DESKTOP_UA,
        {"Sec-CH-UA-Mobile": "?1", "Sec-CH-UA-Platform": '"Windows"'},
    )
    assert payload["device"]["tier"] == "lite"
    assert payload["device"]["field_count"] == 6
    assert payload["device"]["field_names"] == LITE_FIELDS


def test_save_data_downgrades_desktop_to_lite(client):
    _, payload = _page(client, DESKTOP_UA, {"Save-Data": "on"})
    assert payload["device"]["tier"] == "lite"
    assert payload["device"]["field_count"] == 6
    assert payload["device"]["field_names"] == LITE_FIELDS
    assert payload["items"][0]["photo"]["width"] == 320


def test_unknown_user_agent_defaults_to_desktop(client):
    response, payload = _page(client, "curl/8.7.1")
    assert response.status_code == 200
    assert payload["device"]["tier"] == "full"
    assert payload["device"]["field_count"] == 12
    assert payload["device"]["field_names"] == FULL_FIELDS


def test_response_varies_on_user_agent_and_client_hints(client):
    response, _ = _page(client, DESKTOP_UA)
    vary = {part.strip().lower() for part in response.headers.get("Vary", "").split(",")}
    assert {"user-agent", "sec-ch-ua"} <= vary
    assert "save-data" in vary
