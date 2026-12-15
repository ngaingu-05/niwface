#!/usr/bin/env python3
"""Run the localhost-only ARKit inference panel."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = None
for candidate in (HERE, *HERE.parents):
    if (candidate / "Makefile").is_file() and (candidate / "configs").is_dir():
        REPO_ROOT = candidate
        break
if REPO_ROOT is None:
    raise SystemExit("Cannot locate repository root")

sys.path.insert(0, str(HERE))
from app.config import load_panel_config  # noqa: E402
from app.main import create_app  # noqa: E402
from app.security import generate_token  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--port", type=int, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args()
    config = load_panel_config(repo_root=REPO_ROOT)
    # v1 is deliberately fixed to localhost; command-line bind overrides are not exposed.
    token = generate_token()
    print(f"Control panel token: {token}", flush=True)
    app = create_app(config=config, token=token)
    import uvicorn
    uvicorn.run(app, host=config.host, port=config.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
