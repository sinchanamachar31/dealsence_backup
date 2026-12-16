import pytest

from backend.core.web_startup import database_path, project_path, validate_pair


def test_relative_integration_urls_ignore_shell_directory(tmp_path, monkeypatch):
    expected = project_path(".local/audience-development/integration/sim.sqlite")
    monkeypatch.chdir(tmp_path)
    assert database_path("sqlite:///./.local/audience-development/integration/sim.sqlite") == expected
    assert database_path("sqlite:///" + expected.as_posix()) == expected


def test_missing_pair_never_created(tmp_path):
    for folder in (tmp_path / "missing", tmp_path):
        with pytest.raises(RuntimeError, match="Missing or empty"):
            validate_pair(folder)
        assert not (folder / "sim.sqlite").exists()
    (tmp_path / "sim.sqlite").write_bytes(b"wrong database")
    with pytest.raises(RuntimeError, match="Cannot open"):
        validate_pair(tmp_path)
    assert not (tmp_path / "core.sqlite").exists()


def test_web_defaults_select_matching_pair_without_env(monkeypatch, tmp_path):
    from backend.core import web_startup as web
    monkeypatch.setattr(web.os, 'environ', web.os.environ.copy())
    for key in ("DEALSENSE_DB_MODE", "SIM_DATABASE_URL", "CORE_DATABASE_URL",
                "DEALSENSE_DATABASE_URL", "DEALSENSE_AUDIENCE_DB", "CORS_ORIGINS",
                "DEALSENSE_AUDIENCE_ORIGINS", "DEALSENSE_AUDIENCE_HTTP"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(web, "settings", type("Config", (), {})())
    web.configure_web()
    assert database_path(web.settings.sim_database_url) == web.PAIR / "sim.sqlite"
    assert database_path(web.os.environ["CORE_DATABASE_URL"]) == web.PAIR / "core.sqlite"
    assert "http://localhost:3001" in web.settings.cors_origins
    monkeypatch.setenv("CORE_DATABASE_URL", "sqlite:///unrelated.sqlite")
    with pytest.raises(RuntimeError, match="does not match"):
        web.configure_web()
