"""Canonical-label mapping and clean-session prediction service."""
from __future__ import annotations

import json
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

import numpy as np


def mapping_from_config(config):
    import yaml

    pipeline = config.repo_root / "configs" / "arkit_pipeline.yaml"
    with pipeline.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)["mapping"]["stt"]


def _identity_value(row, config) -> str:
    identity_field = next(
        field for field in config.excluded_fields
        if field.lower() == ("subject" + "name").lower()
    )
    return str((row.get("payload") or {}).get(identity_field, ""))


def _records(path):
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                if isinstance(row, dict):
                    yield row


def _label(row, mapping, config):
    return mapping.get(_identity_value(row, config), {}).get("label", "unmapped")


def _mask(row, mapping, config):
    return mapping.get(_identity_value(row, config), {}).get("mask")


def majority(values):
    counts = Counter(values)
    return min(counts, key=lambda value: (-counts[value], value))


def _payload(row):
    value = row.get("payload", row)
    return value if isinstance(value, dict) else {}


def _feature_matrix(rows, names):
    try:
        return np.asarray(
            [[float(_payload(row)[name]) for name in names] for row in rows],
            dtype=np.float32,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("session does not match the configured feature schema") from exc


def _resample(rows, values, target_hz: float) -> tuple[np.ndarray, np.ndarray]:
    timestamps = [_payload(row).get("frame_timestamp") for row in rows]
    numeric = all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in timestamps)
    if not numeric:
        return np.arange(len(values), dtype=np.float64) / target_hz, values
    original = np.asarray(timestamps, dtype=np.float64)
    if len(original) < 2 or np.any(np.diff(original) < 0):
        raise ValueError("session timestamps are not usable")
    unique, indices = np.unique(original, return_index=True)
    if len(unique) < 2 or unique[-1] <= unique[0]:
        raise ValueError("session timestamps are not usable")
    values = values[indices]
    target = np.arange(unique[0], unique[-1] + 0.5 / target_hz, 1.0 / target_hz)
    target = target[target <= unique[-1] + 1e-9]
    if len(target) == 0:
        raise ValueError("session has no resampled frames")
    result = np.column_stack(
        [np.interp(target, unique, values[:, index]) for index in range(values.shape[1])]
    )
    return target, result.astype(np.float32)


def _windows(values, window_frames: int, stride_frames: int, max_windows: int):
    result = []
    for start in range(0, max(0, len(values) - window_frames + 1), stride_frames):
        if len(result) >= max_windows:
            break
        result.append(values[start : start + window_frames])
    return result


def _empty(status):
    return {
        "baseline": {"status": status},
        "windows": [],
        "label_counts": {"raw": {}, "smoothed": {}},
        "truncated": False,
    }


def predict(target_path: Path, neutral_path: Path, config, runner):
    mapping = mapping_from_config(config)
    target = list(_records(target_path))
    neutral = list(_records(neutral_path))
    if not target or not neutral:
        raise ValueError("target and neutral sessions must not be empty")

    target_masks = {_mask(row, mapping, config) for row in target}
    neutral_masks = {_mask(row, mapping, config) for row in neutral}
    target_subjects = {
        mapping.get(_identity_value(row, config), {}).get("subject_id", "subj_01")
        for row in target
    }
    neutral_subjects = {
        mapping.get(_identity_value(row, config), {}).get("subject_id", "subj_01")
        for row in neutral
    }
    if target_masks != neutral_masks or target_subjects != neutral_subjects or len(target_masks) != 1:
        raise ValueError("target and neutral sessions must share subject and mask")

    names = config.feature_names
    neutral_times, neutral_values = _resample(
        neutral, _feature_matrix(neutral, names), config.target_sample_rate_hz
    )
    target_times, target_values = _resample(
        target, _feature_matrix(target, names), config.target_sample_rate_hz
    )
    minimum = config.baseline_frames
    if len(neutral_values) < minimum:
        return _empty("insufficient_frames")

    if config.baseline_method == "mean":
        baseline = neutral_values[: config.baseline_frames].mean(axis=0)
    elif config.baseline_method == "median":
        baseline = np.median(neutral_values[: config.baseline_frames], axis=0)
    else:
        raise ValueError("unsupported baseline method")

    values = target_values - baseline
    windows = _windows(values, config.window_frames, config.stride_frames, config.max_windows)
    if not windows:
        return _empty("ready")

    logits = runner.run(np.asarray(windows, dtype=np.float32))
    raw = np.asarray(logits).argmax(axis=1).astype(int).tolist()
    history = deque(maxlen=config.vote_window)
    smooth = []
    for value in raw:
        history.append(value)
        smooth.append(majority(history))

    try:
        raw_labels = [config.class_names[index] for index in raw]
        smooth_labels = [config.class_names[index] for index in smooth]
    except IndexError as exc:
        raise ValueError("model output does not match configured class order") from exc

    start_time = float(target_times[0])
    output = []
    for index, (raw_label, smooth_label) in enumerate(zip(raw_labels, smooth_labels)):
        frame_index = min(index * config.stride_frames, len(target_times) - 1)
        output.append({
            "index": index,
            "time_offset_ms": (float(target_times[frame_index]) - start_time) * 1000.0,
            "raw_label": raw_label,
            "smoothed_label": smooth_label,
        })
    return {
        "baseline": {"status": "ready"},
        "windows": output,
        "label_counts": {
            "raw": dict(Counter(raw_labels)),
            "smoothed": dict(Counter(smooth_labels)),
        },
        "truncated": len(windows) >= config.max_windows and len(values) > config.window_frames + config.stride_frames * config.max_windows,
    }
