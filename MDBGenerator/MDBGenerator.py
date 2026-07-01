"""Fusion 360 add-in entry point for Modular Disassembly Benchmark Generator."""

from __future__ import annotations

import importlib
import sys
import traceback
from pathlib import Path
from typing import Any


_ADDIN_DIR = Path(__file__).resolve().parent
_ADDIN_PARENT = _ADDIN_DIR.parent
for search_path in (str(_ADDIN_PARENT), str(_ADDIN_DIR)):
    if search_path not in sys.path:
        sys.path.insert(0, search_path)

if __name__ == "MDBGenerator":
    __package__ = "MDBGenerator"
    __path__ = [str(_ADDIN_DIR)]

try:
    import adsk.core
except ImportError:  # Allows local syntax checks outside Fusion 360.
    adsk = None  # type: ignore[assignment]

try:
    from MDBGenerator.utils.logging import configure_logger, get_logger
except ImportError:
    try:
        from .utils.logging import configure_logger, get_logger
    except ImportError:
        from utils.logging import configure_logger, get_logger


_command: Any | None = None


def run(context: object) -> None:
    """Register the add-in command with Fusion 360."""
    global _command
    configure_logger()
    logger = get_logger(__name__)

    if adsk is None:
        logger.warning("Fusion 360 API is unavailable; add-in was not registered.")
        return

    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        benchmark_command_class = _load_benchmark_command_class()
        _command = benchmark_command_class(app, ui)
        _command.start()
        logger.info("MDBG add-in started")
    except Exception:
        logger.exception("Failed to start MDBG add-in")
        app = adsk.core.Application.get()
        if app and app.userInterface:
            app.userInterface.messageBox(f"MDBG failed to start:\n{traceback.format_exc()}")


def stop(context: object) -> None:
    """Remove command controls when Fusion stops the add-in."""
    global _command
    logger = get_logger(__name__)

    try:
        if _command:
            _command.stop()
        logger.info("MDBG add-in stopped")
    except Exception:
        logger.exception("Failed to stop MDBG add-in cleanly")
    finally:
        _command = None


def _load_benchmark_command_class() -> Any:
    """Reload package modules so Fusion stop/start picks up source edits."""
    package_name = "MDBGenerator"
    package_module = sys.modules.get(package_name)
    if package_module and not hasattr(package_module, "__path__"):
        package_module.__path__ = [str(_ADDIN_DIR)]
        package_module.__package__ = package_name

    for module_name in sorted(list(sys.modules), reverse=True):
        if module_name == package_name or module_name.startswith(f"{package_name}."):
            if module_name in {package_name, f"{package_name}.MDBGenerator"}:
                continue
            module = sys.modules.get(module_name)
            if module:
                importlib.reload(module)

    module = importlib.import_module(f"{package_name}.commands.benchmark_command")
    return module.BenchmarkCommand
