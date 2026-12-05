"""Command line entry point for the analytics foundation."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from .database import AnalyticsError, initialize_database, load_config


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FinOpsFlow Analytics DuckDB foundation")
    subcommands = parser.add_subparsers(dest="command", required=True)
    init = subcommands.add_parser("init", help="initialize the five analytics schemas")
    init.add_argument(
        "--config",
        type=Path,
        default=Path("config/analytics.toml"),
        help="TOML config path, relative to the working directory by default",
    )
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config, project_root=Path.cwd())
        initialize_database(config)
    except AnalyticsError as exc:
        parser.exit(1, f"Analytics initialization failed: {exc}\n")

    print(f"Analytics schemas ready in {config.path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
