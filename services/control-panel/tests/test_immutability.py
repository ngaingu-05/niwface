import hashlib


def test_read_fixture_does_not_modify_file(panel):
    _, config = panel
    path = config.raw_root / "00000000-0000-0000-0000-000000000000.jsonl"
    path.write_text('{"payload":{"timestamp":"2026-01-01T00:00:00Z"}}\n')
    before = (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_mtime_ns)
    from app.services.session_reader import summarize
    summarize(path, path.stem, "raw", lambda row: "unmapped")
    after = (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_mtime_ns)
    assert before == after
