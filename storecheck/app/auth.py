from __future__ import annotations

import hmac
import secrets
from typing import Any

from . import config


SESSIONS: dict[str, dict[str, Any]] = {}


def login(username: str, password: str) -> dict[str, Any] | None:
    valid_user = hmac.compare_digest(username, config.manager_username())
    valid_password = hmac.compare_digest(password, config.manager_password())
    if not (valid_user and valid_password):
        return None
    token = secrets.token_urlsafe(24)
    manager = {
        "username": config.manager_username(),
        "name": config.manager_name(),
        "store_id": config.manager_store(),
        "role": "店长",
    }
    SESSIONS[token] = manager
    return {"token": token, "manager": manager}


def manager_for(token: str) -> dict[str, Any] | None:
    return SESSIONS.get(token)
