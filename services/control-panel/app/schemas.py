"""Pydantic API request and response models."""
from __future__ import annotations
from pydantic import BaseModel, ConfigDict, Field


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_session_id: str
    neutral_session_id: str


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class SessionSummary(BaseModel):
    session_id: str
    source: str
    file_bytes: int
    line_count: int
    malformed_lines: int
    first_timestamp: str | None
    last_timestamp: str | None
    labels: dict[str, int]


class PredictionWindow(BaseModel):
    index: int
    time_offset_ms: float
    raw_label: str
    smoothed_label: str


class PredictionResponse(BaseModel):
    baseline: dict[str, object]
    windows: list[PredictionWindow]
    label_counts: dict[str, dict[str, int]]
    truncated: bool
    warnings: list[str]
