"""Authentication, host, headers, and request-size helpers."""
from __future__ import annotations

import secrets
from fastapi import HTTPException, Request


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def require_token(request: Request, expected: str) -> None:
    supplied = request.headers.get("authorization", "")
    if not supplied.startswith("Bearer ") or not secrets.compare_digest(supplied[7:], expected):
        raise HTTPException(status_code=401, detail=None)


def check_host(request: Request, port: int = 8080) -> None:
    host = request.headers.get("host", "")
    if host not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
        raise HTTPException(status_code=400, detail=None)


def security_headers(response, api: bool = False):
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if api:
        response.headers["Cache-Control"] = "no-store"
    return response
