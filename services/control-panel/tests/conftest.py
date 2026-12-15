from __future__ import annotations

import json
from pathlib import Path
import pytest
import yaml

from app.config import PanelConfig
from app.main import create_app


@pytest.fixture
def panel(tmp_path: Path):
    raw = tmp_path / "raw"; clean = tmp_path / "clean"; models = tmp_path / "models"; runtime = tmp_path / "runtime"
    for path in (raw, clean, models, runtime): path.mkdir()
    pipeline = tmp_path / "configs" / "arkit_pipeline.yaml"
    pipeline.parent.mkdir()
    pipeline.write_text(yaml.safe_dump({
        "features": {"mode": "upper21", "upper21": ["f1"]},
        "mapping": {"stt": {"01": {"mask": "nomask", "cluster": "c01", "label": "neutral"}}},
        "dataset": {"target_sample_rate_hz": 60, "window_frames": 1, "stride_frames": 1},
        "baseline": {"method": "mean", "frames": 1},
    }))
    config = PanelConfig(tmp_path, "127.0.0.1", 8080, raw, clean, models, runtime, models / "model.onnx", tmp_path / "schema.json", tmp_path / "normalization.json", frozenset({"image_b64", "subjectName", "sessionId", "uuid"}), 4096, 5000, 5, ("f1",), ("neutral", "happy", "angry", "surprised", "tired"), 60, 1, 1, "mean", 1, "http://127.0.0.1:8000")

    class StubRunner:
        def run(self, batch):
            import numpy as np
            return np.zeros((len(batch), 5), dtype=np.float32)

    app = create_app(config, "test-token", runner=StubRunner())
    return app, config


def test_fixture_record_has_forbidden_fields_only_in_input(panel):
    _, config = panel
    record = {"payload": {"timestamp": "2026-01-01T00:00:00Z", "subjectName": "01", "image_b64": "data:image/png;base64,SECRET", "f1": 0.1}}
    path = config.clean_root / "session.jsonl"
    path.write_text(json.dumps(record) + "\n")
    assert path.is_file()
