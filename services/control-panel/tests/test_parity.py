import json
from pathlib import Path


def test_parity_fixture_contract(panel):
    app, config = panel
    assert config.window_frames == 1
    assert config.stride_frames == 1
    assert config.vote_window == 5
    assert Path(app.state.panel_config.repo_root).is_dir()
