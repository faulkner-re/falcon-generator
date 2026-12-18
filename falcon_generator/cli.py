"""Command-line interface for Falcon Generator.

Usage::

    falcon build [--source DIR] [--destination DIR] [--config FILE]
                 [--baseurl PATH] [--drafts] [--future] [--verbose]
    falcon --version
"""

import argparse
import logging
import os
import sys
from pathlib import Path

from falcon_generator import DEFAULT_CONFIG_FILE, DEFAULT_LOG_FILE, DEFAULT_OUTPUT_DIR, __version__
from falcon_generator.config import ConfigError, ConfigOverrides, load_config
from falcon_generator.logging_setup import LOGGER_NAME, configure_logging

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NOT_IMPLEMENTED = 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="falcon",
        description="Falcon Generator: a Jekyll-compatible static site generator.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser("build", help="Build the site into the output directory.")
    build_parser.add_argument(
        "--source", type=Path, default=Path("."), help="Site source directory (default: .)."
    )
    build_parser.add_argument(
        "--destination",
        type=Path,
        default=None,
        help=f"Output directory (default: build.destination, or <source>/{DEFAULT_OUTPUT_DIR}).",
    )
    build_parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help=f"Config file (default: <source>/{DEFAULT_CONFIG_FILE}).",
    )
    build_parser.add_argument("--baseurl", default=None, help="Override site.baseurl.")
    build_parser.add_argument(
        "--drafts", action="store_true", default=None, help="Include posts from _drafts/."
    )
    build_parser.add_argument(
        "--future", action="store_true", default=None, help="Include posts dated in the future."
    )
    build_parser.add_argument(
        "--verbose", action="store_true", help="Echo progress to the terminal."
    )
    return parser


def _run_build(source_dir: Path, config_path: Path | None, overrides: ConfigOverrides) -> int:
    logger = logging.getLogger(LOGGER_NAME)
    if not source_dir.is_dir():
        logger.error("Source directory does not exist: %s", source_dir)
        return EXIT_ERROR
    try:
        config = load_config(source_dir, os.environ, config_path, overrides)
    except ConfigError as error:
        for problem in error.problems:
            logger.error("%s", problem)
        return EXIT_ERROR
    logger.info("Building site from %s into %s", config.source_dir, config.destination_dir)
    # Build pipeline is tracked in the roadmap issues (content, templates, output).
    logger.warning("The build pipeline is not implemented yet.")
    return EXIT_NOT_IMPLEMENTED


def main(argv: list[str] | None = None) -> int:
    """Run the ``falcon`` command and return its exit code."""
    arguments = _build_parser().parse_args(argv)
    logger = configure_logging(Path(DEFAULT_LOG_FILE), verbose=getattr(arguments, "verbose", False))
    logger.info("falcon %s started: %s", __version__, arguments.command)

    if arguments.command == "build":
        overrides = ConfigOverrides(
            destination=arguments.destination,
            baseurl=arguments.baseurl,
            future=arguments.future,
            show_drafts=arguments.drafts,
        )
        return _run_build(arguments.source.resolve(), arguments.config, overrides)

    logger.error("Unknown command: %s", arguments.command)
    return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
