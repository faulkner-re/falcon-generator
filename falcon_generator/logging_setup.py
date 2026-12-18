"""Logging configuration for Falcon Generator.

Every run writes a fresh log to ``latest.log`` (overwritten each run) and
mirrors warnings and errors to stderr.
"""

import logging
from pathlib import Path

from falcon_generator import DEFAULT_LOG_FILE

LOGGER_NAME = "falcon"
_LOG_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


def configure_logging(log_path: Path | None = None, verbose: bool = False) -> logging.Logger:
    """Configure and return the ``falcon`` logger.

    Args:
        log_path: File to write the run log to. Defaults to ``latest.log`` in
            the current working directory. The file is truncated on each run.
        verbose: When true, echo INFO-level messages to stderr as well.

    Returns:
        The configured ``falcon`` logger.
    """
    resolved_log_path = log_path or Path(DEFAULT_LOG_FILE)
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.DEBUG)

    # Remove handlers from a previous call so repeated runs (tests, dev server)
    # do not duplicate output or leak file handles.
    for existing_handler in list(logger.handlers):
        logger.removeHandler(existing_handler)
        existing_handler.close()

    file_handler = logging.FileHandler(resolved_log_path, mode="w", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(_LOG_FORMAT))
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO if verbose else logging.WARNING)
    console_handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    logger.addHandler(console_handler)

    logger.propagate = False
    return logger
