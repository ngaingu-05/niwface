"""Panel configuration loading and repository-root discovery."""
from __future__ import annotations

from dataclasses import dataclass
import pathlib
import yaml


@dataclass(frozen=True)
class PanelConfig:
    repo_root: pathlib.Path
    host: str
    port: int
    raw_root: pathlib.Path
    clean_root: pathlib.Path
    models_root: pathlib.Path
    runtime_root: pathlib.Path
    model_path: pathlib.Path
    schema_path: pathlib.Path
    normalization_path: pathlib.Path
    excluded_fields: frozenset[str]
    body_bytes: int
    max_windows: int
    vote_window: int
    feature_names: tuple[str, ...]
    class_names: tuple[str, ...]
    target_sample_rate_hz: float
    window_frames: int
    stride_frames: int
    baseline_method: str
    baseline_frames: int
    receiver_base_url: str


def discover_repo_root(start: pathlib.Path) -> pathlib.Path:
    for candidate in (start, *start.parents):
        if (candidate / "Makefile").is_file() and (candidate / "configs").is_dir():
            return candidate
    raise RuntimeError("repository root not found")


def _path(root: pathlib.Path, value: str) -> pathlib.Path:
    return (root / value).resolve()


def load_panel_config(repo_root: pathlib.Path | None = None) -> PanelConfig:
    root = (repo_root or discover_repo_root(pathlib.Path(__file__).resolve())).resolve()
    config_path = pathlib.Path(__file__).resolve().parents[1] / "config" / "control_panel.yaml"
    with config_path.open(encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)
    pipeline_path = _path(root, raw["pipeline_config"])
    with pipeline_path.open(encoding="utf-8") as handle:
        pipeline = yaml.safe_load(handle)
    features = tuple(pipeline["features"][pipeline["features"]["mode"]])
    classes = ("neutral", "happy", "angry", "surprised", "tired")
    inference = raw["inference"]
    dataset = pipeline["dataset"]
    baseline = pipeline["baseline"]
    return PanelConfig(
        repo_root=root,
        host="127.0.0.1",
        port=8080,
        raw_root=_path(root, raw["allowed_roots"]["raw"]),
        clean_root=_path(root, raw["allowed_roots"]["clean"]),
        models_root=_path(root, raw["allowed_roots"]["models"]),
        runtime_root=_path(root, raw["allowed_roots"]["runtime"]),
        model_path=_path(root, raw["model"]["onnx"]),
        schema_path=_path(root, raw["model"]["schema"]),
        normalization_path=_path(root, raw["model"]["normalization"]),
        excluded_fields=frozenset(raw["excluded_fields"]),
        body_bytes=int(raw["limits"]["body_bytes"]),
        max_windows=int(raw["limits"]["max_windows"]),
        vote_window=int(inference["vote_window"]),
        feature_names=features,
        class_names=classes,
        target_sample_rate_hz=float(dataset["target_sample_rate_hz"]),
        window_frames=int(dataset["window_frames"]),
        stride_frames=int(dataset["stride_frames"]),
        baseline_method=str(baseline["method"]),
        baseline_frames=int(baseline["frames"]),
        receiver_base_url="http://127.0.0.1:8000",
    )
