"""Leakage-free session grouping, calibration, velocity, and pure windows."""
from __future__ import annotations
import json, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupShuffleSplit
from config import CLASS_NAMES, SESSION_ROOT, SYNTHETIC_ROOT, WINDOW_SIZE, BASELINE_FRAMES, features_for


def _source(record):
    payload = record.get("payload", record)
    values = payload.get("blendShapes") or payload.get("blendshapes") or payload
    return values if isinstance(values, dict) else {}


def load_records(root: Path | None = None) -> list[dict]:
    root = root or SESSION_ROOT
    files = sorted(root.rglob("*.jsonl"))
    if not files and root != SYNTHETIC_ROOT:
        warnings.warn("No real ARKit sessions found; use synthetic data or generate it.")
        files = sorted(SYNTHETIC_ROOT.rglob("*.jsonl"))
    records = []
    for path in files:
        fallback_session = path.stem
        for line in path.read_text(encoding="utf-8").splitlines():
            try: row = json.loads(line)
            except json.JSONDecodeError: continue
            payload = _source(row)
            expression = str(payload.get("expression", "")).strip()
            row.setdefault("session_id", row.get("sessionId") or payload.get("sessionId") or fallback_session)
            row.setdefault("mask_status", payload.get("mask_status") or ("withmask" if "withmask" in subject_name else "nomask"))
            row.setdefault("label", payload.get("label") or (expression if expression in CLASS_NAMES else "neutral"))
            row["_file"] = str(path)
            records.append(row)
    return records


def _vector(record, names):
    src = _source(record)
    return np.asarray([float(src.get(name, 0.0)) for name in names], dtype=np.float32)


def build_windows(records, feature_mode="upper21", use_calibration=True, use_velocity=True,
                  stride=5, window_size=WINDOW_SIZE):
    names = features_for(feature_mode); grouped = defaultdict(list)
    for r in records:
        if r.get("label") in CLASS_NAMES: grouped[str(r["session_id"])].append(r)
    sequences=[]; groups=[]; labels=[]; masks=[]
    for session, rows in grouped.items():
        rows.sort(key=lambda r: float(r.get("frame_timestamp", r.get("pc_timestamp", 0))))
        raw=np.stack([_vector(r,names) for r in rows])
        neutral=[i for i,r in enumerate(rows) if r.get("label")=="neutral"][:BASELINE_FRAMES]
        if len(neutral)<30:
            warnings.warn(f"Session {session} has fewer than 30 neutral frames; using first 60 frames.")
            baseline=raw[:min(60,len(raw))].mean(axis=0)
        else: baseline=raw[neutral].mean(axis=0)
        delta=raw-baseline if use_calibration else raw
        velocity=np.vstack([np.zeros((1,delta.shape[1]),np.float32),np.diff(delta,axis=0)]) if use_velocity else None
        values=np.concatenate([delta,velocity],axis=1) if use_velocity else delta
        for start in range(0,max(0,len(rows)-window_size+1),stride):
            chunk=rows[start:start+window_size]
            if len(chunk)<window_size: continue
            labs={r.get("label") for r in chunk}; ms={r.get("mask_status") for r in chunk}
            if len(labs)!=1 or len(ms)!=1: continue
            sequences.append(values[start:start+window_size]); labels.append(CLASS_NAMES.index(chunk[0]["label"])); groups.append(session); masks.append(chunk[0]["mask_status"])
    if not sequences: raise ValueError("No pure windows could be constructed")
    return np.asarray(sequences,np.float32), np.asarray(labels,np.int64), np.asarray(groups), np.asarray(masks)


def split_groups(groups, labels, seed=42):
    unique=np.unique(groups)
    if len(unique)<3: raise ValueError("At least 3 sessions are required for train/val/test split")
    for current in range(seed, seed+1000):
        a,b=next(GroupShuffleSplit(n_splits=1,test_size=.30,random_state=current).split(groups,labels,groups))
        train_groups=set(groups[a]); rest=groups[b]
        c,d=next(GroupShuffleSplit(n_splits=1,test_size=.50,random_state=current+1).split(rest,labels[b],rest))
        val_groups=set(rest[c]); test_groups=set(rest[d])
        if all(set(CLASS_NAMES)==set(labels[np.isin(groups,list(g))]) for g in (train_groups,val_groups,test_groups)):
            return train_groups,val_groups,test_groups,current
    raise ValueError("Could not find a seed with all classes in each split")
