from __future__ import annotations

from pathlib import Path
import sys
import time

import numpy as np
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.main as receiver_main
from app.live import LiveInferenceEngine
for _module_name in list(sys.modules):
    if _module_name == "app" or _module_name.startswith("app."):
        del sys.modules[_module_name]
sys.path.pop(0)


class StubRunner:
    def run(self, batch):
        return np.tile(np.asarray([[0, 1, 0, 0, 0]], dtype=np.float32), (len(batch), 1))


def test_preview_calibration_and_inference_are_in_memory(tmp_path: Path):
    engine = LiveInferenceEngine(Path.cwd(), model_runner=StubRunner())
    previous = receiver_main.LIVE_ENGINE
    receiver_main.LIVE_ENGINE = engine
    try:
        features = engine.features
        frame = {
            "type": "live_preview",
            "frame_timestamp": 0.0,
            "blendShapes": {name: 0.0 for name in features},
        }
        before = sorted((Path.cwd() / "data/arkit-sessions/raw").glob("*.jsonl"))
        with TestClient(receiver_main.app) as client:
            assert client.post("/live/calibrate").json()["state"] == "calibrating"
            with client.websocket_connect("/ws/arkit/live-preview") as socket:
                for index in range(180):
                    frame["frame_timestamp"] = index / 60.0
                    socket.send_json(frame)
                for index in range(60):
                    frame["frame_timestamp"] = (180 + index) / 60.0
                    socket.send_json(frame)
            for _ in range(100):
                status = client.get("/live/status").json()
                if status["received_frames"] >= 240 and status["raw_label"] == "happy":
                    break
                time.sleep(0.01)
        after = sorted((Path.cwd() / "data/arkit-sessions/raw").glob("*.jsonl"))
        assert status["state"] == "active"
        assert status["calibration_frames"] == 0
        assert status["raw_label"] == "happy"
        assert status["smoothed_label"] == "happy"
        assert before == after
    finally:
        receiver_main.LIVE_ENGINE = previous
        engine.close()
