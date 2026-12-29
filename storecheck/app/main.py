from __future__ import annotations

import re
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import auth, config
from .db import make_engine, make_session_factory
from .device import DeviceProfile, DeviceProfileMiddleware, VARY_HEADER
from .deps import get_current_manager, get_session
from .schemas import InspectionCreate, LoginRequest
from .seed import seed_if_empty
from .serializers import serialize_detail, serialize_page
from .services import inspections as inspection_service
from .services import media as media_service
from .services import push as push_service
from .services import stats as stats_service


MEDIA_PATTERN = re.compile(r"^(?P<width>[0-9]+)\.(?P<fmt>webp|jpeg)$")
WIDTH_BY_TEXT = {str(width): width for width in media_service.WIDTHS}


def create_app(
    database_url: str | None = None,
    media_dir: str | Path | None = None,
) -> FastAPI:
    engine = make_engine(database_url or config.database_url())
    session_factory = make_session_factory(engine)
    with session_factory() as session:
        seed_if_empty(session)

    app = FastAPI(title="StoreCheck 门店巡检看板", version="1.0.0")
    app.add_middleware(DeviceProfileMiddleware)
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.media_dir = Path(media_dir) if media_dir is not None else config.media_dir()

    @app.get("/api/health")
    def health() -> dict[str, object]:
        return {"status": "ok", "service": "storecheck", "schema": "storecheck/1"}

    @app.post("/api/auth/login")
    def login(body: LoginRequest) -> dict:
        result = auth.login(body.username, body.password)
        if result is None:
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        return result

    @app.get("/api/auth/me")
    def me(manager: dict = Depends(get_current_manager)) -> dict:
        return {"manager": manager}

    @app.get("/api/inspections")
    def inspections(
        request: Request,
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=20, ge=1, le=50),
        store_id: str | None = Query(default=None, max_length=8),
        category_id: str | None = Query(default=None, max_length=8),
        status: str | None = Query(default=None, pattern="^(pending|in_progress|done)$"),
        session: Session = Depends(get_session),
    ) -> JSONResponse:
        rows, total, pages = inspection_service.list_inspections(
            session, page, page_size, store_id, category_id, status
        )
        profile: DeviceProfile = request.state.device
        payload = serialize_page(
            rows,
            page,
            page_size,
            total,
            profile=profile,
            filters={
                "store_id": store_id,
                "category_id": category_id,
                "status": status,
            },
        )
        payload["pagination"]["pages"] = pages
        return JSONResponse(payload, headers={"Vary": VARY_HEADER})

    @app.get("/api/inspections/{inspection_id}")
    def inspection_detail(
        inspection_id: int,
        request: Request,
        session: Session = Depends(get_session),
    ) -> JSONResponse:
        inspection = inspection_service.get_inspection(session, inspection_id)
        if inspection is None:
            raise HTTPException(status_code=404, detail="巡检记录不存在")
        profile: DeviceProfile = request.state.device
        return JSONResponse(
            serialize_detail(inspection, profile), headers={"Vary": VARY_HEADER}
        )

    @app.post("/api/inspections", status_code=201)
    def create_inspection(
        body: InspectionCreate,
        manager: dict = Depends(get_current_manager),
        session: Session = Depends(get_session),
    ) -> JSONResponse:
        try:
            inspection = inspection_service.create_inspection(session, body)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error))
        push_service.notify_inspection_created(inspection.id)
        payload = serialize_detail(inspection)
        payload["created_by"] = manager["name"]
        return JSONResponse(payload, status_code=201)

    @app.get("/api/stores")
    def stores(session: Session = Depends(get_session)) -> dict:
        rows = inspection_service.list_stores(session)
        return {
            "items": [
                {
                    "id": store.id,
                    "name": store.name,
                    "address": store.address,
                    "region": store.region.name,
                }
                for store in rows
            ]
        }

    @app.get("/api/stats")
    def stats(
        store_id: str | None = Query(default=None, max_length=8),
        session: Session = Depends(get_session),
    ) -> dict:
        return stats_service.overview(session, store_id)

    @app.get("/api/media/{asset_id}/{variant}")
    def media(asset_id: str, variant: str, request: Request):
        matched = MEDIA_PATTERN.match(variant)
        if not matched or matched.group("width") not in WIDTH_BY_TEXT:
            raise HTTPException(status_code=404, detail="图片变体不存在")
        width = WIDTH_BY_TEXT[matched.group("width")]
        fmt = matched.group("fmt")
        try:
            content, content_type, headers = media_service.render_media(
                request.app.state.media_dir, asset_id, width, fmt
            )
        except KeyError:
            raise HTTPException(status_code=404, detail="图片变体不存在")
        if request.headers.get("if-none-match") == headers.get("ETag"):
            return Response(status_code=304, headers=headers)
        return Response(content=content, media_type=content_type, headers=headers)

    if config.WEB_DIST_DIR.is_dir():
        app.mount("/", StaticFiles(directory=str(config.WEB_DIST_DIR), html=True), name="web")
    else:
        @app.get("/")
        def root() -> dict[str, str]:
            return {"service": "StoreCheck", "frontend": "run npm --prefix web run build"}

    return app


app = create_app()
