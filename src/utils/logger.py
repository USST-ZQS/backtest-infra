from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger


def setup_logger(log_file: str | Path | None = None, level: str = "INFO"):
    logger.remove()
    logger.add(sys.stderr, level=level, colorize=True)
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        logger.add(log_file, level=level, rotation="10 MB", retention=5)
    return logger
