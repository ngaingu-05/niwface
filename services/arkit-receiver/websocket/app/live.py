"""In-memory live ARKit calibration and inference worker."""
from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
import threading
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np


@dataclass(frozen=True)
class LiveStatus:
    state: str
    calibration_frames: int
    calibration_target: int
    window_frames: int
    connected_clients: int
    received_frames: int
    raw_label: str | None
    smoothed_label: str | None
    label_counts: dict[str, int]
    last_update: float | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "calibration_frames": self.calibration_frames,
            "calibration_target": self.calibration_target,
            "window_frames": self.window_frames,
            "connected_clients": self.connected_clients,
            "received_frames": self.received_frames,
            "raw_label": self.raw_label,
            "smoothed_label": self.smoothed_label,
            "label_counts": dict(sorted(self.label_counts.items())),
            "last_update": self.last_update,
        }


class LiveInferenceEngine:
    """Process preview frames off the WebSocket event loop.

    Calibration, rolling windows, and predictions are in-memory only. The
    bounded input deque prevents a slow model from growing memory without
    limit. A persistence callback is called only for explicitly active
    recording frames.
    """

    def __init__(
        self,
        repo_root: Path,
        model_runner: Any | None = None,
        persist_callback: Callable[[dict[str, Any], str], None] | None = None,
    ) -> None:
        self.repo_root = repo_root
        self.features = self._load_features()
        self.class_names = ("neutral", "happy", "angry", "surprised", "tired")
        self.calibration_target = 180
        self.window_frames = 60
        self.stride_frames = 15
        self.vote_window = 5
        self.input_queue: deque[tuple[dict[str, Any], bool, str]] = deque(maxlen=30)
        self.window: deque[np.ndarray] = deque(maxlen=self.window_frames)
        self.calibration: list[np.ndarray] = []
        self.baseline: np.ndarray | None = None
        self.vote_history: deque[int] = deque(maxlen=self.vote_window)
        self.frames_since_inference = 0
        self.label_counts: Counter[str] = Counter()
        self.raw_label: str | None = None
        self.smoothed_label: str | None = None
        self.state = "idle"
        self.received_frames = 0
        self.connected_clients = 0
        self.last_update: float | None = None
        self._runner = model_runner
        self._persist_callback = persist_callback
        self._lock = threading.RLock()
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._worker = threading.Thread(target=self._run, name="arkit-live-inference", daemon=True)
        self._worker.start()

    def _load_features(self) -> tuple[str, ...]:
        import yaml

        path = self.repo_root / "configs" / "arkit_pipeline.yaml"
        with path.open(encoding="utf-8") as handle:
            config = yaml.safe_load(handle)
        feature_config = config["features"]
        features = tuple(feature_config[feature_config["mode"]])
        if len(features) != 21:
            raise ValueError("live inference requires the configured 21 upper-face features")
        return features

    def set_runner(self, runner: Any) -> None:
        with self._lock:
            self._runner = runner

    def start_calibration(self) -> dict[str, Any]:
        with self._lock:
            self.calibration.clear()
            self.baseline = None
            self.window.clear()
            self.vote_history.clear()
            self.frames_since_inference = 0
            self.label_counts.clear()
            self.raw_label = None
            self.smoothed_label = None
            self.state = "calibrating"
            self.last_update = time.time()
            return self.status().as_dict()

    def enqueue(self, payload: dict[str, Any], persist: bool, session_id: str) -> None:
        with self._lock:
            self.received_frames += 1
            self.last_update = time.time()
            self.input_queue.append((payload, persist, session_id))
        self._wake.set()

    def set_connected_clients(self, count: int) -> None:
        with self._lock:
            self.connected_clients = max(0, count)

    def status(self) -> LiveStatus:
        with self._lock:
            return LiveStatus(
                state=self.state,
                calibration_frames=len(self.calibration),
                calibration_target=self.calibration_target,
                window_frames=len(self.window),
                connected_clients=self.connected_clients,
                received_frames=self.received_frames,
                raw_label=self.raw_label,
                smoothed_label=self.smoothed_label,
                label_counts=dict(self.label_counts),
                last_update=self.last_update,
            )

    def close(self) -> None:
        self._stop.set()
        self._wake.set()
        self._worker.join(timeout=2)

    def _run(self) -> None:
        while not self._stop.is_set():
            self._wake.wait(timeout=0.5)
            self._wake.clear()
            while True:
                with self._lock:
                    if not self.input_queue:
                        break
                    payload, persist, session_id = self.input_queue.popleft()
                if persist and self._persist_callback is not None:
                    self._persist_callback(payload, session_id)
                self._process_frame(payload)

    def process_direct(self, payload: dict[str, Any]) -> None:
        """Synchronous hook used by tests; production uses the worker queue."""
        self._process_frame(payload)

    def _vector(self, payload: dict[str, Any]) -> np.ndarray | None:
        source = payload.get("blendShapes")
        source = source if isinstance(source, dict) else payload
        values: list[float] = []
        for name in self.features:
            try:
                value = float(source.get(name, 0.0))
            except (TypeError, ValueError):
                return None
            if not np.isfinite(value):
                return None
            values.append(value)
        return np.asarray(values, dtype=np.float32)

    def _process(self, payload: dict[str, Any]) -> None:
        vector = self._vector(payload)
        if vector is None:
            return
        with self._lock:
            if self.state != "calibrating":
                return
            self.calibration.append(vector)
            if len(self.calibration) < self.calibration_target:
                return
            self.baseline = np.mean(np.asarray(self.calibration), axis=0)
            self.calibration.clear()
            self.state = "active"
            self.window.clear()
            self.frames_since_inference = 0
            return

    def process_active(self, payload: dict[str, Any]) -> None:
        """Process an active frame; separated to make the state transition explicit."""
        vector = self._vector(payload)
        if vector is None:
            return
        with self._lock:
            if self.state != "active" or self.baseline is None:
                return
            self.window.append(vector - self.baseline)
            self.frames_since_inference += 1
            if len(self.window) < self.window_frames or self.frames_since_inference < self.stride_frames:
                return
            self.frames_since_inference = 0
            batch = np.asarray([list(self.window)], dtype=np.float32)
        logits = self._run_model(batch)
        if logits is None:
            return
        raw_index = int(np.asarray(logits).argmax(axis=1)[0])
        with self._lock:
            if raw_index < 0 or raw_index >= len(self.class_names):
                return
            self.raw_label = self.class_names[raw_index]
            self.vote_history.append(raw_index)
            counts = Counter(self.vote_history)
            smooth_index = min(counts, key=lambda item: (-counts[item], item))
            self.smoothed_label = self.class_names[smooth_index]
            self.label_counts[self.smoothed_label] += 1
            self.last_update = time.time()

    def _process_frame(self, payload: dict[str, Any]) -> None:
        with self._lock:
            state = self.state
        if state == "calibrating":
            self._process(payload)
        elif state == "active":
            self.process_active(payload)

    def _run_model(self, batch: np.ndarray) -> np.ndarray | None:
        runner = self._runner
        if runner is None:
            try:
                import onnxruntime as ort

                model_path = self.repo_root / "artifacts/models/arkit/onnx/upper_face_temporal_attn.onnx"
                runner = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
                with self._lock:
                    self._runner = runner
            except Exception:
                return None
        try:
            if hasattr(runner, "get_outputs"):
                return runner.run(["logits"], {"input": batch})[0]
            return runner.run(batch)
        except Exception:
            return None
