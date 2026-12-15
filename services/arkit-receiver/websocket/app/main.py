"""FastAPI WebSocket receiver with in-memory live preview inference."""
from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from app.live import LiveInferenceEngine

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DATA_DIR = PROJECT_ROOT / "data" / "arkit-sessions" / "raw"
WRITE_LOCK = Lock()
SEEN_RECORD_IDS: dict[str, set[str]] = {}


def _load_seen_record_ids(filepath: Path) -> set[str]:
    seen: set[str] = set()
    if not filepath.is_file():
        return seen
    with filepath.open("r", encoding="utf-8") as records_file:
        for line in records_file:
            try:
                entry = json.loads(line)
                record_id = entry.get("payload", {}).get("uuid")
                if record_id:
                    seen.add(str(uuid.UUID(str(record_id))))
            except (json.JSONDecodeError, AttributeError, ValueError, TypeError):
                continue
    return seen


def _persist_record(session_id: str, payload: dict) -> None:
    record_id = str(uuid.UUID(str(payload["uuid"])))
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    filepath = DATA_DIR / f"{session_id}.jsonl"
    if session_id not in SEEN_RECORD_IDS:
        SEEN_RECORD_IDS[session_id] = _load_seen_record_ids(filepath)
    if record_id in SEEN_RECORD_IDS[session_id]:
        return
    record = {
        "received_at": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "source": "arkit",
        "payload": payload,
    }
    with WRITE_LOCK, filepath.open("a", encoding="utf-8") as records_file:
        records_file.write(json.dumps(record, ensure_ascii=False) + "\n")
        records_file.flush()
        os.fsync(records_file.fileno())
    SEEN_RECORD_IDS[session_id].add(record_id)


app = FastAPI(title="niwface WebSocket Receiver")
LIVE_ENGINE = LiveInferenceEngine(PROJECT_ROOT, persist_callback=_persist_record)


@app.get("/health")
async def health():
    return {"status": "online", "service": "niwface-websocket"}


@app.get("/live/status")
async def live_status():
    return LIVE_ENGINE.status().as_dict()


@app.post("/live/calibrate")
async def live_calibrate():
    return LIVE_ENGINE.start_calibration()


@app.websocket("/ws/arkit/live-preview")
async def live_preview_receiver(websocket: WebSocket):
    await websocket.accept()
    LIVE_ENGINE.set_connected_clients(LIVE_ENGINE.status().connected_clients + 1)
    try:
        while True:
            payload = await websocket.receive_json()
            if not isinstance(payload, dict) or payload.get("type") != "live_preview":
                await websocket.close(code=1003, reason="Expected live preview frame")
                return
            LIVE_ENGINE.enqueue(payload, persist=False, session_id="live-preview")
    except WebSocketDisconnect:
        pass
    finally:
        LIVE_ENGINE.set_connected_clients(LIVE_ENGINE.status().connected_clients - 1)


@app.websocket("/ws/arkit/{session_id}")
async def arkit_receiver(websocket: WebSocket, session_id: str):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", session_id):
        await websocket.close(code=1008)
        return

    await websocket.accept()
    LIVE_ENGINE.set_connected_clients(LIVE_ENGINE.status().connected_clients + 1)
    try:
        while True:
            payload = await websocket.receive_json()
            if not isinstance(payload, dict):
                await websocket.close(code=1003, reason="Expected a JSON object")
                return
            if payload.get("type") == "ping":
                await websocket.send_json({"success": True, "type": "pong"})
                continue
            try:
                record_id = str(uuid.UUID(str(payload.get("uuid", ""))))
            except (ValueError, AttributeError, TypeError):
                await websocket.close(code=1008, reason="Recording must contain a valid uuid")
                return
            _persist_record(session_id, payload)
            LIVE_ENGINE.enqueue(payload, persist=False, session_id=session_id)
            await websocket.send_json({"success": True, "uuid": record_id})
    except WebSocketDisconnect:
        pass
    finally:
        LIVE_ENGINE.set_connected_clients(LIVE_ENGINE.status().connected_clients - 1)
