"""FastAPI application factory for the read-only local panel."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from app.config import PanelConfig
from app.schemas import PredictRequest
from app.security import check_host, require_token, security_headers
from app.services.model_runner import ModelRunner
from app.services.live_receiver import LiveReceiverClient, LiveReceiverUnavailable
from app.api import health, model, sessions, predict


STATIC_ROOT = Path(__file__).resolve().parents[1] / "static"


def create_app(config: PanelConfig, token: str, runner=None) -> FastAPI:
    app = FastAPI(title="ARKit Inference Panel", docs_url=None, redoc_url=None)
    runner = runner or ModelRunner(config.model_path)
    app.state.panel_config = config
    app.state.token = token
    app.state.model_runner = runner
    app.state.live_receiver = LiveReceiverClient(config.receiver_base_url)
    app.mount("/static", StaticFiles(directory=str(STATIC_ROOT)), name="static")

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, exc: HTTPException):
        code = {400: "bad_request", 401: "unauthorized", 404: "not_found", 413: "body_too_large"}.get(exc.status_code, "error")
        return security_headers(JSONResponse(status_code=exc.status_code, content={"error": {"code": code, "message": "request rejected"}}), api=True)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, _exc: RequestValidationError):
        return security_headers(JSONResponse(status_code=422, content={"error": {"code": "validation_error", "message": "request rejected"}}), api=True)

    @app.middleware("http")
    async def hardening(request: Request, call_next):
        if request.url.path.startswith("/api/"):
            try:
                check_host(request, config.port)
                if request.method in {"POST", "PUT", "PATCH"}:
                    body = await request.body()
                    if len(body) > config.body_bytes:
                        return security_headers(JSONResponse(status_code=413, content={"error": {"code": "body_too_large", "message": "request too large"}}), api=True)
                if request.url.path != "/api/health":
                    require_token(request, token)
            except HTTPException as exc:
                code = {400: "bad_request", 401: "unauthorized", 404: "not_found", 413: "body_too_large"}.get(exc.status_code, "error")
                return security_headers(JSONResponse(status_code=exc.status_code, content={"error": {"code": code, "message": "request rejected"}}), api=True)
        response = await call_next(request)
        return security_headers(response, api=request.url.path.startswith("/api/"))

    @app.get("/")
    async def index():
        return FileResponse(STATIC_ROOT / "index.html")

    @app.get("/api/model")
    async def get_model():
        return model.model_info(config)

    @app.get("/api/live/status")
    async def get_live_status():
        try:
            return app.state.live_receiver.status()
        except LiveReceiverUnavailable:
            return {"state": "disconnected", "calibration_frames": 0, "calibration_target": 180, "window_frames": 0, "connected_clients": 0, "received_frames": 0, "raw_label": None, "smoothed_label": None, "label_counts": {}, "last_update": None}

    @app.post("/api/live/calibrate")
    async def start_live_calibration():
        try:
            return app.state.live_receiver.calibrate()
        except Exception:
            raise HTTPException(status_code=503, detail=None)

    @app.get("/api/sessions")
    async def get_sessions(source: str = "clean", limit: int = 50, offset: int = 0):
        if limit < 1 or limit > 200 or offset < 0 or source not in {"raw", "clean"}:
            raise HTTPException(status_code=400, detail=None)
        return sessions.sessions(config, source, limit, offset)

    @app.get("/api/sessions/{session_id}")
    async def get_session(session_id: str, source: str = "clean"):
        return sessions.session_detail(session_id, config, source)

    @app.post("/api/predict")
    async def post_predict(request: PredictRequest):
        return predict.run_prediction(request, config, runner)

    app.include_router(health.router, prefix="/api")
    return app
