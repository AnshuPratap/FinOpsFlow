import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

from finopsflow_analytics import database
from finopsflow_analytics.database import AnalyticsError, connect_database, initialize_database, load_config

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "analytics.toml"
EXPECTED_SCHEMAS = {"meta", "raw", "stg", "int", "mart"}


@pytest.fixture
def config(tmp_path):
    return load_config(DEFAULT_CONFIG, project_root=tmp_path)


def run_python(root, *args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_ROOT / "src")
    return subprocess.run(
        [sys.executable, "-B", *args],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def schema_names(connection):
    return {row[0] for row in connection.execute("SELECT schema_name FROM information_schema.schemata").fetchall()}


def test_load_default_config_without_writes(config, tmp_path):
    assert config.path == tmp_path / ".local" / "analytics" / "finopsflow.duckdb"
    assert config.temp_directory == config.path.parent / "tmp"
    assert (config.threads, config.memory_limit, config.max_temp_directory_size) == (1, "256MB", "2GB")
    assert not list(tmp_path.iterdir())


def test_config_overrides_resolve_relative_to_project_root(tmp_path):
    local_config = tmp_path / "nested" / "local.toml"
    local_config.parent.mkdir()
    local_config.write_text(
        DEFAULT_CONFIG.read_text(encoding="utf-8")
        .replace(".local/analytics/finopsflow.duckdb", "sandbox/db.duckdb")
        .replace(".local/analytics/tmp", (tmp_path / "scratch").as_posix())
        .replace('"256MB"', '"128MB"')
        .replace('"2GB"', '"32MB"'),
        encoding="utf-8",
    )
    config = load_config(Path("nested/local.toml"), project_root=tmp_path)
    assert config.path == tmp_path / "sandbox" / "db.duckdb"
    assert config.temp_directory == tmp_path / "scratch"
    initialize_database(config)
    with connect_database(config, read_only=True) as connection:
        actual = connection.execute(
            "SELECT current_setting('memory_limit'), current_setting('max_temp_directory_size'), "
            "current_setting('temp_directory')"
        ).fetchone()
        assert actual[:2] == ("122.0 MiB", "30.5 MiB")
        assert Path(actual[2]).resolve() == config.temp_directory


@pytest.mark.parametrize(
    ("original", "replacement", "message"),
    [
        ("[database]", "[database", "Cannot read analytics config"),
        ('path = ".local/analytics/finopsflow.duckdb"', 'path = ""', "nonempty filesystem path"),
        ("threads = 1", "threads = true", "positive integer"),
        ('"256MB"', '"0MB"', "positive size with units"),
        ('max_temp_directory_size = "2GB"', "", "Missing database settings"),
        ("threads = 1", "threads = 1\nunknown = true", "Unknown database settings"),
    ],
)
def test_invalid_config(original, replacement, message, tmp_path):
    path = tmp_path / "invalid.toml"
    path.write_text(DEFAULT_CONFIG.read_text(encoding="utf-8").replace(original, replacement), encoding="utf-8")
    with pytest.raises(AnalyticsError, match=message):
        load_config(path, project_root=tmp_path)


def test_connection_applies_settings_and_closes(config):
    with connect_database(config, create=True) as connection:
        assert connection.execute("SELECT 1").fetchone() == (1,)
        settings = connection.execute(
            "SELECT current_setting('threads'), current_setting('memory_limit'), "
            "current_setting('max_temp_directory_size'), current_setting('temp_directory')"
        ).fetchone()
        assert settings[:3] == (1, "244.1 MiB", "1.8 GiB")
        assert Path(settings[3]).resolve() == config.temp_directory
        assert config.temp_directory.is_dir()
    assert config.path.is_file()
    with pytest.raises(duckdb.ConnectionException):
        connection.execute("SELECT 1")


def test_read_only_missing_database_leaves_no_artifacts(config):
    with pytest.raises(AnalyticsError, match="Run init first"):
        with connect_database(config, read_only=True):
            pytest.fail("Connection should not open")
    assert not config.path.parent.exists()


def test_initialization_is_idempotent_and_preserves_data(config):
    initialize_database(config)
    with connect_database(config) as connection:
        assert schema_names(connection) >= EXPECTED_SCHEMAS
        assert connection.execute("SELECT count(*) FROM information_schema.tables").fetchone() == (0,)
        connection.execute("CREATE TABLE raw.fixture (value INTEGER)")
        connection.execute("INSERT INTO raw.fixture VALUES (42)")
    initialize_database(config)
    with connect_database(config, read_only=True) as connection:
        assert schema_names(connection) >= EXPECTED_SCHEMAS
        assert connection.execute("SELECT value FROM raw.fixture").fetchall() == [(42,)]


def test_initialization_rolls_back_if_a_schema_statement_fails(config, monkeypatch):
    with connect_database(config, create=True) as connection:
        connection.execute("CREATE TABLE keep_me (value INTEGER)")
        connection.execute("INSERT INTO keep_me VALUES (42)")

    monkeypatch.setattr(database, "SCHEMAS", ("meta", ""))
    with pytest.raises(AnalyticsError, match="DuckDB operation failed"):
        initialize_database(config)

    with connect_database(config, read_only=True) as connection:
        assert "meta" not in schema_names(connection)
        assert connection.execute("SELECT value FROM keep_me").fetchall() == [(42,)]


def test_cli_initializes_only_overridden_database(config, tmp_path):
    path = tmp_path / "local.toml"
    path.write_text(
        DEFAULT_CONFIG.read_text(encoding="utf-8")
        .replace(".local/analytics/finopsflow.duckdb", "disposable/cli.duckdb")
        .replace(".local/analytics/tmp", "disposable/spill"),
        encoding="utf-8",
    )
    result = run_python(tmp_path, "-m", "finopsflow_analytics", "init", "--config", path.name)
    assert result.returncode == 0, result.stderr
    assert "Analytics schemas ready" in result.stdout
    configured = load_config(path, project_root=tmp_path)
    assert not config.path.exists()
    with connect_database(configured, read_only=True) as connection:
        assert schema_names(connection) >= EXPECTED_SCHEMAS


def test_cli_reports_failure_for_invalid_database_target(config, tmp_path):
    config.temp_directory.parent.mkdir(parents=True)
    config.temp_directory.write_text("blocks directory creation", encoding="utf-8")
    result = run_python(tmp_path, "-m", "finopsflow_analytics", "init", "--config", str(DEFAULT_CONFIG))
    assert result.returncode == 1
    assert "Analytics initialization failed: DuckDB operation failed" in result.stderr
    assert not config.path.exists()


def test_cli_rejects_unknown_command(tmp_path):
    result = run_python(tmp_path, "-m", "finopsflow_analytics", "reset")
    assert result.returncode == 2
    assert "invalid choice" in result.stderr
    assert not list(tmp_path.iterdir())


def test_import_does_not_create_database_or_directories(tmp_path):
    result = run_python(
        tmp_path, "-c", "import finopsflow_analytics; import finopsflow_analytics.database"
    )
    assert result.returncode == 0, result.stderr
    assert not list(tmp_path.iterdir())
