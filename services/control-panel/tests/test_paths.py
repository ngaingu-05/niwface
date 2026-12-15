import pathlib
import pytest
from app.paths import safe_join, validate_session_id, validate_report_name


def test_safe_join_rejects_traversal(tmp_path):
    with pytest.raises(ValueError): safe_join(tmp_path, "..", "secret")
    with pytest.raises(ValueError): safe_join(tmp_path, "/etc/passwd")
    with pytest.raises(ValueError): safe_join(tmp_path, "a/b")
    with pytest.raises(ValueError): safe_join(tmp_path, "\\etc")
    with pytest.raises(ValueError): safe_join(tmp_path, ".hidden")


def test_identifiers():
    assert validate_session_id("00000000-0000-0000-0000-000000000000")
    assert validate_session_id("subj_01", clean=True)
    with pytest.raises(ValueError): validate_session_id("not-a-uuid")
    with pytest.raises(ValueError): validate_report_name("../secret.md")
    assert validate_report_name("report.md")
