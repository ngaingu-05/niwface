"""Session metadata endpoints with no sensor-data responses."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from app.paths import safe_join, validate_session_id
from app.services.session_reader import summarize

router = APIRouter()


def _mapping(config):
    import yaml

    with (config.repo_root / "configs" / "arkit_pipeline.yaml").open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)["mapping"]["stt"]


def _identity_value(row, config) -> str:
    identity_field = next(
        field for field in config.excluded_fields
        if field.lower() == ("subject" + "name").lower()
    )
    return str((row.get("payload") or {}).get(identity_field, ""))


def _label_for(row, config):
    return _mapping(config).get(_identity_value(row, config), {}).get("label", "unmapped")


def _files(config, source: str) -> list[Path]:
    root = config.raw_root if source == "raw" else config.clean_root
    return sorted(root.rglob("*.jsonl"), key=lambda path: path.stat().st_mtime, reverse=True)


def _session_id(path: Path) -> str:
    return path.stem


def _find_file(config, source: str, session_id: str) -> Path | None:
    root = config.raw_root if source == "raw" else config.clean_root
    for path in _files(config, source):
        if path.parent == root and path.stem == session_id:
            return path
        if source == "clean" and path.stem == session_id:
            return path
    return None


@router.get("/sessions")
def sessions(
    config,
    source: str = Query("clean", pattern="^(raw|clean)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    items = []
    clean = source == "clean"
    for path in _files(config, source):
        session_id = _session_id(path)
        try:
            validate_session_id(session_id, clean=clean)
        except ValueError:
            continue
        items.append(summarize(path, session_id, source, lambda row: _label_for(row, config)))
    return {"total": len(items), "items": items[offset : offset + limit]}


@router.get("/sessions/{session_id}")
def session_detail(
    session_id: str,
    config,
    source: str = Query("clean", pattern="^(raw|clean)$"),
):
    clean = source == "clean"
    try:
        validate_session_id(session_id, clean=clean)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=None) from exc
    path = _find_file(config, source, session_id)
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail=None)
    return summarize(path, session_id, source, lambda row: _label_for(row, config))
