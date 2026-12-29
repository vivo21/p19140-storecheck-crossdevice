from __future__ import annotations

from typing import Iterator

from fastapi import Header, HTTPException, Request
from sqlalchemy.orm import Session

from .auth import manager_for
from .device import DeviceProfile, detect_device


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


def get_device_profile(request: Request) -> DeviceProfile:
    """Alternative to middleware: resolve the device through FastAPI DI."""
    return detect_device(request.headers)
