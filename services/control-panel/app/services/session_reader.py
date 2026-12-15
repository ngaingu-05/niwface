"""Stream JSONL sessions into privacy-preserving summaries."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Callable


def summarize(path: Path, session_id: str, source: str, label_for: Callable[[dict], str]) -> dict:
    count = malformed = 0
    first = last = None
    labels = Counter()
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            count += 1
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                malformed += 1
                continue
            if not isinstance(row, dict):
                malformed += 1
                continue
            payload = row.get("payload", {})
            timestamp = payload.get("timestamp") if isinstance(payload, dict) else None
            if first is None:
                first = timestamp
            last = timestamp
            labels[label_for(row)] += 1
    return {
        "session_id": session_id,
        "source": source,
        "file_bytes": path.stat().st_size,
        "line_count": count,
        "malformed_lines": malformed,
        "first_timestamp": first,
        "last_timestamp": last,
        "labels": dict(sorted(labels.items())),
    }
