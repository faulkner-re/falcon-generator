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


def test_build_flags_reach_the_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "other.toml").write_text(
        '[site]\nbaseurl = "/old"\napi_note = "private-value"\n', encoding="utf-8"
    )
    flags = ["--config", "other.toml", "--destination", "out", "--baseurl", "/new"]
    exit_code = cli.main(["build", *flags, "--drafts", "--future"])
    assert exit_code == cli.EXIT_NOT_IMPLEMENTED
    log_text = (tmp_path / "latest.log").read_text(encoding="utf-8")
    assert f"destination={tmp_path.resolve() / 'out'}" in log_text
    assert "site.baseurl='/new'" in log_text
    assert "build.show_drafts=True" in log_text
    assert "build.future=True" in log_text
    assert "api_note" in log_text
    assert "private-value" not in log_text


def test_build_invalid_config_is_error(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "falcon.toml").write_text("[site]\ntitle = 5\n", encoding="utf-8")
    assert cli.main(["build"]) == cli.EXIT_ERROR
    assert "site.title must be a string" in capsys.readouterr().err
