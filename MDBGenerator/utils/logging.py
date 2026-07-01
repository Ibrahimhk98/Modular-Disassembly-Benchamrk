"""Logging helpers for Fusion and local development."""

from __future__ import annotations

import logging
import os
from pathlib import Path


def configure_logger() -> None:
    """Configure a lightweight file logger once per Fusion session."""
    if logging.getLogger("MDBGenerator").handlers:
        return

    log_dir = Path(os.path.expanduser("~/Documents/MDBG_Logs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "mdbg.log"

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    handler = logging.FileHandler(log_file, encoding="utf-8")
    handler.setFormatter(formatter)

    logger = logging.getLogger("MDBGenerator")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced MDBG logger."""
    return logging.getLogger(f"MDBGenerator.{name}")
