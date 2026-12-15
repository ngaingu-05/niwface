import json
from app.services.session_reader import summarize


def test_reader_counts_malformed_and_maps_label(tmp_path):
    path = tmp_path / "session.jsonl"
    path.write_text(json.dumps({"payload": {"timestamp": "2026-01-01T00:00:00Z", "subjectName": "01"}}) + "\nnot-json\n")
    result = summarize(path, "session", "clean", lambda row: "neutral")
    assert result["line_count"] == 2
    assert result["malformed_lines"] == 1
    assert result["labels"] == {"neutral": 1}
    assert "image_b64" not in json.dumps(result)
    assert "subjectName" not in json.dumps(result)
