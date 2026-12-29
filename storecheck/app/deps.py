from __future__ import annotations

from typing import Iterator

from fastapi import Header, HTTPException, Request
from sqlalchemy.orm import Session

from .auth import manager_for


def get_session(request: Request) -> Iterator[Session]:
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


def get_current_manager(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="需要店长登录")
    manager = manager_for(authorization.split(" ", 1)[1].strip())
    if manager is None:
        raise HTTPException(status_code=401, detail="登录已失效，请重新登录")
    return manager


def detect_device(request: Request) -> str:
    """Desktop baseline: only a coarse Mobile substring check."""
    user_agent = request.headers.get("user-agent", "")
    return "mobile" if "Mobile" in user_agent else "full"
