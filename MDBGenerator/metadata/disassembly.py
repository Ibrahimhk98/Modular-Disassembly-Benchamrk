"""Disassembly graph construction."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..generators.config_models import BenchmarkConfig


class DisassemblyPlanner:
    """Derives a task-planning-oriented disassembly graph from metadata inputs."""

    def build_graph(self, config: BenchmarkConfig) -> dict[str, Any]:
        """Build a directed graph of removal actions and prerequisites."""
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, str]] = []
        previous_node_id = "start"
        nodes.append({"id": previous_node_id, "type": "state", "label": config.assembly_name})

        for part in reversed(config.parts):
            part_fasteners = [fastener for fastener in config.fasteners if fastener.parent_part == part.name]
            for fastener in part_fasteners:
                if fastener.accessible_after:
                    expose_id = f"expose_{fastener.id}"
                    nodes.append({"id": expose_id, "type": "visibility", "label": f"Expose {fastener.id}", "requires": fastener.accessible_after})
                    edges.append({"from": previous_node_id, "to": expose_id, "action": "reveal_hidden_fastener"})
                    previous_node_id = expose_id
                remove_fastener_id = f"remove_{fastener.id}"
                nodes.append({"id": remove_fastener_id, "type": "fastener_action", "label": f"Remove {fastener.id}", "fastener_type": fastener.fastener_type})
                edges.append({"from": previous_node_id, "to": remove_fastener_id, "action": "remove_fastener"})
                previous_node_id = remove_fastener_id
            remove_part_id = f"remove_{part.name.replace(' ', '_')}"
            nodes.append({"id": remove_part_id, "type": "part_action", "label": f"Remove {part.name}"})
            edges.append({"from": previous_node_id, "to": remove_part_id, "action": "detach_part"})
            previous_node_id = remove_part_id

        return {"assembly_name": config.assembly_name, "nodes": nodes, "edges": edges}

    def export(self, graph: dict[str, Any], path: Path) -> None:
        """Write graph JSON."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(graph, indent=2), encoding="utf-8")
