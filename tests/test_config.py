"""Portable configuration tests (evidence level: unit tested on Linux/Python 3.13).

Windows drive-letter behaviour is NOT verified here; these tests prove the code
does not depend on the working directory or on any hardcoded drive.
"""
import pathlib
import re

import pytest

from core import config

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def restore_config_state(monkeypatch):
    original = config.get_project_root()
    monkeypatch.delenv("PROJECT_ROOT", raising=False)
    monkeypatch.delenv("NOC_DB_PATH", raising=False)
    yield
    config.set_project_root(original)


def test_root_detection_ignores_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # e.g. a Windows service starting in System32
    assert config.resolve_project_root() == ROOT


def test_project_root_env_override(tmp_path, monkeypatch):
    monkeypatch.setenv("PROJECT_ROOT", str(tmp_path))
    assert config.resolve_project_root() == tmp_path.resolve()


def test_missing_project_root_raises_and_does_not_fall_back(tmp_path, monkeypatch):
    gone = tmp_path / "disconnected_ssd"
    monkeypatch.setenv("PROJECT_ROOT", str(gone))
    with pytest.raises(config.ProjectRootNotFound):
        config.resolve_project_root()
    assert not gone.exists()


def test_paths_follow_root_change(tmp_path):
    config.set_project_root(tmp_path)
    assert config.get_data_dir() == tmp_path.resolve() / "data"
    assert config.get_logs_dir() == tmp_path.resolve() / "logs"
    assert config.get_backups_dir() == tmp_path.resolve() / "backups"
    other = tmp_path / "moved"
    other.mkdir()
    config.set_project_root(other)  # simulates the SSD getting a new drive letter
    assert config.get_data_dir() == other.resolve() / "data"


def test_all_configured_dirs_are_relative_names():
    for name, rel in config.BASE_DIR_NAMES.items():
        assert not pathlib.PurePosixPath(rel).is_absolute(), name
        assert not pathlib.PureWindowsPath(rel).drive, name


def test_no_hardcoded_drive_letters_in_core_sources():
    pattern = re.compile(r"""["'][A-Za-z]:[\\/]""")
    offenders = []
    for path in (ROOT / "core").glob("*.py"):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if pattern.search(line):
                offenders.append(f"{path.name}:{n}")
    assert offenders == []


def test_db_path_default_and_override(tmp_path, monkeypatch):
    config.set_project_root(tmp_path)
    assert config.get_db_path() == tmp_path.resolve() / "data" / "noc.db"
    monkeypatch.setenv("NOC_DB_PATH", str(tmp_path / "elsewhere" / "x.db"))
    assert config.get_db_path() == tmp_path / "elsewhere" / "x.db"


def test_parse_env_handles_quotes_comments_and_inline_comments(tmp_path):
    env = tmp_path / ".env"
    env.write_text(
        "# full line comment\n"
        "\n"
        'PROJECT_NAME="Network NOC Platform"\n'
        "ACCESS_TOKEN_EXPIRE_MINUTES=1440  # 24 hours\n"
        "HOST='127.0.0.1'\n"
        'HASHED="abc#def"\n'
        "NOEQUALSIGN\n",
        encoding="utf-8",
    )
    data = config.parse_env_file(env)
    assert data["PROJECT_NAME"] == "Network NOC Platform"
    assert data["ACCESS_TOKEN_EXPIRE_MINUTES"] == "1440"
    assert data["HOST"] == "127.0.0.1"
    assert data["HASHED"] == "abc#def"  # '#' inside quotes is data, not a comment
    assert "NOEQUALSIGN" not in data


def test_load_env_prefers_existing_environment(tmp_path, monkeypatch):
    config.set_project_root(tmp_path)
    (tmp_path / ".env").write_text("NOC_TEST_A=file\nNOC_TEST_B=file\n", encoding="utf-8")
    monkeypatch.setenv("NOC_TEST_A", "process")
    monkeypatch.delenv("NOC_TEST_B", raising=False)
    config.load_env()
    import os

    assert os.environ["NOC_TEST_A"] == "process"
    assert os.environ["NOC_TEST_B"] == "file"
    monkeypatch.delenv("NOC_TEST_B", raising=False)


def test_config_dir_env_wins_over_root_env(tmp_path):
    config.set_project_root(tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / ".env").write_text("X=1\n", encoding="utf-8")
    (tmp_path / ".env").write_text("X=2\n", encoding="utf-8")
    assert config.get_env_path() == tmp_path.resolve() / "config" / ".env"


def test_storage_accessible_reflects_disk_state(tmp_path):
    config.set_project_root(tmp_path)
    assert config.is_storage_accessible() is False  # no data dir yet
    (tmp_path / "data").mkdir()
    assert config.is_storage_accessible() is True


def test_validate_startup_warns_without_leaking_secrets(tmp_path):
    config.set_project_root(tmp_path)
    (tmp_path / ".env").write_text("SECRET_KEY=super-secret-value-123\n", encoding="utf-8")
    warnings = config.validate_startup()
    assert any("DATA directory not found" in w for w in warnings)
    assert not any("super-secret-value-123" in w for w in warnings)


def test_validate_startup_flags_placeholder_secret(tmp_path):
    config.set_project_root(tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / ".env").write_text(
        "SECRET_KEY=CHANGE_THIS_TO_A_SECURE_ARGON2ID_COMPATIBLE_KEY\n", encoding="utf-8"
    )
    assert any("SECRET_KEY not configured" in w for w in config.validate_startup())
