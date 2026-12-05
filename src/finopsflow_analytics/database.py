"""Configuration, connection lifecycle, and explicit DuckDB initialization."""

import re
import tomllib
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import duckdb

SCHEMAS = ("meta", "raw", "stg", "int", "mart")


class AnalyticsError(Exception):
    """A configuration or database operation could not be completed."""


@dataclass(frozen=True)
class DatabaseConfig:
    path: Path
    temp_directory: Path
    threads: int
    memory_limit: str
    max_temp_directory_size: str


def load_config(config_path: Path, *, project_root: Path) -> DatabaseConfig:
    """Read a complete analytics config with paths relative to the project root."""
    if config_path.anchor and not config_path.is_absolute():
        raise AnalyticsError("Use an absolute config path or a project-relative path.")
    config_path = project_root / config_path
    try:
        with config_path.open("rb") as stream:
            document = tomllib.load(stream)
    except (OSError, ValueError) as exc:
        raise AnalyticsError(f"Cannot read analytics config {config_path}: {exc}") from exc

    settings = document.get("database")
    if document.keys() != {"database"} or not isinstance(settings, dict):
        raise AnalyticsError("Analytics config must contain only a [database] table.")

    required = {"path", "temp_directory", "threads", "memory_limit", "max_temp_directory_size"}
    missing = required - settings.keys()
    unexpected = settings.keys() - required
    if missing:
        raise AnalyticsError(f"Missing database settings: {', '.join(sorted(missing))}.")
    if unexpected:
        raise AnalyticsError(f"Unknown database settings: {', '.join(sorted(unexpected))}.")

    paths = {}
    for key in ("path", "temp_directory"):
        value = settings[key]
        if not isinstance(value, str) or not value.strip() or "\0" in value:
            raise AnalyticsError(f"database.{key} must be a nonempty filesystem path.")
        path = Path(value)
        if path.anchor and not path.is_absolute():
            raise AnalyticsError(f"database.{key} must be absolute or relative to the project root.")
        try:
            paths[key] = (project_root / path).resolve()
        except (OSError, ValueError) as exc:
            raise AnalyticsError(f"Cannot resolve database.{key}: {exc}") from exc

    if paths["path"] == paths["temp_directory"] or paths["path"] in paths["temp_directory"].parents:
        raise AnalyticsError("database.temp_directory cannot be at or under the database file.")

    threads = settings["threads"]
    if type(threads) is not int or threads < 1:
        raise AnalyticsError("database.threads must be a positive integer.")

    limits = {}
    for key in ("memory_limit", "max_temp_directory_size"):
        value = settings[key]
        match = (
            re.fullmatch(r"(\d+(?:\.\d+)?)\s*([KMGT]i?B)", value.strip(), re.ASCII | re.IGNORECASE)
            if isinstance(value, str)
            else None
        )
        if match is None or Decimal(match[1]) <= 0:
            raise AnalyticsError(f"database.{key} must be a positive size with units, such as 256MB.")
        limits[key] = value.strip()

    return DatabaseConfig(
        path=paths["path"],
        temp_directory=paths["temp_directory"],
        threads=threads,
        memory_limit=limits["memory_limit"],
        max_temp_directory_size=limits["max_temp_directory_size"],
    )


@contextmanager
def connect_database(
    config: DatabaseConfig, *, read_only: bool = False, create: bool = False
) -> Iterator[duckdb.DuckDBPyConnection]:
    """Open one configured connection and close it on exit. Serialize writers."""
    if create and read_only:
        raise AnalyticsError("A read-only connection cannot create a database.")
    try:
        if create:
            config.path.parent.mkdir(parents=True, exist_ok=True)
        elif not config.path.is_file():
            raise AnalyticsError(f"Database file does not exist: {config.path}. Run init first.")
        config.temp_directory.mkdir(parents=True, exist_ok=True)
        with closing(
            duckdb.connect(
                str(config.path),
                read_only=read_only,
                config={
                    "threads": config.threads,
                    "memory_limit": config.memory_limit,
                    "max_temp_directory_size": config.max_temp_directory_size,
                    "temp_directory": str(config.temp_directory),
                    "autoinstall_known_extensions": False,
                    "autoload_known_extensions": False,
                },
            )
        ) as connection:
            yield connection
    except (OSError, duckdb.Error) as exc:
        raise AnalyticsError(f"DuckDB operation failed for {config.path}: {exc}") from exc


def initialize_database(config: DatabaseConfig) -> None:
    """Create only the foundation schemas in a single transaction."""
    with connect_database(config, create=True) as connection:
        connection.execute("BEGIN TRANSACTION")
        # Closing this dedicated connection rolls back if any statement fails.
        for schema in SCHEMAS:
            connection.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
        connection.execute("COMMIT")
