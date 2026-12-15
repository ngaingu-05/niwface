"""Safe path and identifier validation for panel reads."""
from __future__ import annotations

import pathlib
import re

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
CLEAN_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
REPORT_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


def safe_join(root: pathlib.Path, *parts: str) -> pathlib.Path:
    base = root.resolve()
    for part in parts:
        if not part or pathlib.Path(part).is_absolute() or ".." in part or "/" in part or "\\" in part or "\x00" in part or part.startswith("."):
            raise ValueError("invalid path")
    candidate = (base.joinpath(*parts)).resolve()
    if candidate != base and base not in candidate.parents:
        raise ValueError("invalid path")
    return candidate


def validate_session_id(value: str, clean: bool = False) -> str:
    pattern = CLEAN_RE if clean else UUID_RE
    if not pattern.fullmatch(value):
        raise ValueError("invalid session id")
    return value


def validate_report_name(value: str) -> str:
    if not REPORT_RE.fullmatch(value) or pathlib.Path(value).suffix.lower() not in {".json", ".md", ".txt", ".csv"}:
        raise ValueError("invalid report name")
    return value
