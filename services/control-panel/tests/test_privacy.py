import json


def test_panel_response_excludes_sensitive_fields(panel):
    app, config = panel
    path = config.clean_root / "session.jsonl"
    path.write_text(json.dumps({"payload": {"timestamp": "2026-01-01T00:00:00Z", "subjectName": "01", "image_b64": "data:image/png;base64,SECRET", "f1": 0.2}}) + "\n")
    # The reader response is deliberately metadata-only.
    from app.services.session_reader import summarize
    response = summarize(path, "session", "clean", lambda row: "neutral")
    encoded = json.dumps(response)
    for marker in ("image_b64", "data:image/", "subjectName", "SECRET"):
        assert marker not in encoded
