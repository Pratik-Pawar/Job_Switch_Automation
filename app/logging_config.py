"""Application logging configuration."""

import logging
from datetime import datetime
from logging import FileHandler
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "logs"
_CONFIGURED_HANDLER_MARKER = "_job_search_app_handler"


def configure_logging() -> None:
    """Log application events to a rotating file and warnings to the console."""
    root_logger = logging.getLogger()
    if any(
        getattr(handler, _CONFIGURED_HANDLER_MARKER, False)
        for handler in root_logger.handlers
    ):
        return

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S_%f")
    log_file = LOG_DIR / f"app_{timestamp}.log"
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    setattr(file_handler, _CONFIGURED_HANDLER_MARKER, True)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)
    setattr(console_handler, _CONFIGURED_HANDLER_MARKER, True)

    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    logging.getLogger(__name__).info("Run log file: %s", log_file)
