"""Smoke tests for the falcon CLI and logging."""

from falcon_generator import cli


def test_build_writes_latest_log(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    exit_code = cli.main(["build", "--source", str(tmp_path)])
    assert exit_code == cli.EXIT_NOT_IMPLEMENTED
    log_text = (tmp_path / "latest.log").read_text(encoding="utf-8")
    assert "Building site from" in log_text


def test_build_missing_source_is_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    exit_code = cli.main(["build", "--source", str(tmp_path / "missing")])
    assert exit_code == cli.EXIT_ERROR
