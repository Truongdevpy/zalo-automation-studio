from __future__ import annotations

import logging
from logging import Logger
from logging.handlers import RotatingFileHandler
from pathlib import Path

from core.utils import ensure_directory


LOGGER_NAME = "zalo_desktop_app"


def build_application_logger(log_dir: Path, *, level: int = logging.DEBUG) -> Logger:
    """Configure a process-wide rotating file logger."""

    ensure_directory(log_dir)
    log_path = log_dir / "desktop_app.log"

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    logger.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    existing_handler = next(
        (
            handler
            for handler in logger.handlers
            if isinstance(handler, RotatingFileHandler) and Path(handler.baseFilename) == log_path
        ),
        None,
    )
    if existing_handler is None:
        logger.handlers.clear()
        handler = RotatingFileHandler(
            log_path,
            maxBytes=1_500_000,
            backupCount=5,
            encoding="utf-8",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger
