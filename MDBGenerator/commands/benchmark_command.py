"""Fusion command lifecycle for MDBG."""

from __future__ import annotations

import traceback
from pathlib import Path
from typing import Any

try:
    import adsk.core
except ImportError:
    adsk = None  # type: ignore[assignment]

from ..modules.assembly_generator import AssemblyGenerator
from ..ui.command_ui import CommandUIBuilder
from ..utils.constants import COMMAND_DESCRIPTION, COMMAND_ID, COMMAND_NAME, PANEL_ID, PANEL_NAME, WORKSPACE_ID
from ..utils.logging import get_logger


_handlers: list[Any] = []


class BenchmarkCommand:
    """Registers the toolbar control and owns Fusion event handlers."""

    def __init__(self, app: Any, ui: Any) -> None:
        self._app = app
        self._ui = ui
        self._command_definition = None
        self._control = None
        self._panel = None
        self._logger = get_logger(__name__)

    def start(self) -> None:
        """Create the command definition and toolbar button."""
        workspace = self._ui.workspaces.itemById(WORKSPACE_ID)
        self._panel = workspace.toolbarPanels.itemById(PANEL_ID) or workspace.toolbarPanels.add(PANEL_ID, PANEL_NAME, "SolidCreatePanel", False)
        self._command_definition = self._ui.commandDefinitions.itemById(COMMAND_ID)
        if not self._command_definition:
            icon_folder = str(Path(__file__).resolve().parents[1] / "icons")
            self._command_definition = self._ui.commandDefinitions.addButtonDefinition(COMMAND_ID, COMMAND_NAME, COMMAND_DESCRIPTION, icon_folder)
        created_handler = CommandCreatedHandler(self._app, self._ui)
        self._command_definition.commandCreated.add(created_handler)
        _handlers.append(created_handler)
        self._control = self._panel.controls.itemById(COMMAND_ID) or self._panel.controls.addCommand(self._command_definition)
        self._control.isPromoted = True

    def stop(self) -> None:
        """Remove UI controls created by the add-in."""
        if self._control:
            self._control.deleteMe()
        if self._command_definition:
            self._command_definition.deleteMe()
        _handlers.clear()


class CommandCreatedHandler(adsk.core.CommandCreatedEventHandler if adsk else object):
    """Builds command inputs when the user opens the command."""

    def __init__(self, app: Any, ui: Any) -> None:
        super().__init__()
        self._app = app
        self._ui = ui
        self._logger = get_logger(__name__)

    def notify(self, args: Any) -> None:
        try:
            command = args.command
            CommandUIBuilder().build(command)
            execute_handler = CommandExecuteHandler(self._app, self._ui)
            destroy_handler = CommandDestroyHandler()
            command.execute.add(execute_handler)
            command.destroy.add(destroy_handler)
            _handlers.extend([execute_handler, destroy_handler])
        except Exception:
            self._logger.exception("Failed to create MDBG command")
            self._ui.messageBox(f"Failed to create MDBG command:\n{traceback.format_exc()}")


class CommandExecuteHandler(adsk.core.CommandEventHandler if adsk else object):
    """Generates the benchmark when the command is executed."""

    def __init__(self, app: Any, ui: Any) -> None:
        super().__init__()
        self._app = app
        self._ui = ui
        self._logger = get_logger(__name__)

    def notify(self, args: Any) -> None:
        try:
            config = CommandUIBuilder().parse(args.command.commandInputs)
            metadata = AssemblyGenerator(self._app).generate(config)
            self._ui.messageBox(
                f"Generated {metadata['assembly_name']} with {len(metadata['parts'])} parts and {len(metadata['fasteners'])} fasteners."
            )
        except Exception:
            self._logger.exception("MDBG generation failed")
            self._ui.messageBox(f"MDBG generation failed:\n{traceback.format_exc()}")


class CommandDestroyHandler(adsk.core.CommandEventHandler if adsk else object):
    """Releases transient command handlers after execution."""

    def notify(self, args: Any) -> None:
        _handlers[:] = [handler for handler in _handlers if isinstance(handler, CommandCreatedHandler)]
