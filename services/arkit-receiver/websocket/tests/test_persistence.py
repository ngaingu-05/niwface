from __future__ import annotations

import tempfile
from pathlib import Path
import sys
import uuid

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.main as receiver_main
from app.live import LiveInferenceEngine
for _module_name in list(sys.modules):
    if _module_name == "app" or _module_name.startswith("app."):
        del sys.modules[_module_name]
sys.path.pop(0)


def test_recording_socket_persists_but_preview_does_not(tmp_path: Path):
    engine = LiveInferenceEngine(Path.cwd(), model_runner=None)
    previous_engine = receiver_main.LIVE_ENGINE
    previous_data_dir = receiver_main.DATA_DIR
    receiver_main.LIVE_ENGINE = engine
    receiver_main.DATA_DIR = tmp_path
    try:
        record = {
            "uuid": str(uuid.uuid4()),
            "browDownLeft": 0.0,
        }
        preview = {"type": "live_preview", "blendShapes": {name: 0.0 for name in engine.features}}
        with TestClient(receiver_main.app) as client:
            with client.websocket_connect("/ws/arkit/live-preview") as socket:
                socket.send_json(preview)
            with client.websocket_connect("/ws/arkit/test-session") as socket:
                socket.send_json(record)
                acknowledgement = socket.receive_json()
                assert acknowledgement["success"] is True
        assert not (tmp_path / "live-preview.jsonl").exists()
        assert (tmp_path / "test-session.jsonl").is_file()
    finally:
        receiver_main.LIVE_ENGINE = previous_engine
        receiver_main.DATA_DIR = previous_data_dir
        engine.close()
