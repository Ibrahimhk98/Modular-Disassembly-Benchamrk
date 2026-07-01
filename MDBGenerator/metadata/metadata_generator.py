"""Benchmark metadata generation and export."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..generators.config_models import BenchmarkConfig


class MetadataGenerator:
    """Builds machine-readable ground truth for generated benchmarks."""

    def build(self, config: BenchmarkConfig) -> dict[str, Any]:
        """Return benchmark metadata suitable for graph derivation."""
        parts = [
            {
                "id": f"P{part.index:02d}",
                "name": part.name,
                "dimensions_mm": {"width": part.width_mm, "length": part.length_mm, "height": part.height_mm},
                "material": part.material,
                "color": part.color,
                "mass_density_g_cm3": part.mass_density_g_cm3,
                "transform_matrix": self._transform_matrix(part.position_mm),
                "feature_complexity": part.feature_complexity,
            }
            for part in config.parts
        ]
        fasteners = [
            {
                "id": fastener.id,
                "parent_part": fastener.parent_part,
                "type": fastener.fastener_type,
                "location_mm": fastener.location_mm,
                "direction": fastener.direction,
                "hidden": fastener.hidden,
                "visible": fastener.visible,
                "occluded": fastener.occluded,
                "accessible_after": fastener.accessible_after,
                "through_hole": fastener.through_hole,
                "blind_hole": fastener.blind_hole,
                "nut_pocket": fastener.nut_pocket,
            }
            for fastener in config.fasteners
        ]
        return {
            "schema_version": "0.1.0",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "assembly_name": config.assembly_name,
            "difficulty": config.difficulty,
            "random_seed": config.random_seed,
            "layout_mode": config.layout_mode,
            "parts": parts,
            "fasteners": fasteners,
            "hidden_fasteners": sum(1 for fastener in config.fasteners if fastener.hidden),
            "assembly_hierarchy": self._hierarchy(config),
            "connection_graph": self._connection_graph(config),
            "visibility_graph": self._visibility_graph(config),
            "estimated_disassembly_order": self._estimated_order(config),
            "ground_truth": [],
        }

    def export(self, metadata: dict[str, Any], path: Path) -> None:
        """Write metadata JSON."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    def _transform_matrix(self, position_mm: tuple[float, float, float]) -> list[list[float]]:
        return [
            [1.0, 0.0, 0.0, position_mm[0]],
            [0.0, 1.0, 0.0, position_mm[1]],
            [0.0, 0.0, 1.0, position_mm[2]],
            [0.0, 0.0, 0.0, 1.0],
        ]

    def _hierarchy(self, config: BenchmarkConfig) -> dict[str, list[str]]:
        if not config.parts:
            return {config.assembly_name: []}
        return {config.assembly_name: [part.name for part in config.parts]}

    def _connection_graph(self, config: BenchmarkConfig) -> list[dict[str, str]]:
        edges: list[dict[str, str]] = []
        for fastener in config.fasteners:
            edges.append({"from": fastener.parent_part, "to": "base_frame", "via": fastener.id})
        return edges

    def _visibility_graph(self, config: BenchmarkConfig) -> list[dict[str, Any]]:
        return [
            {
                "fastener": fastener.id,
                "visible": fastener.visible,
                "occluded": fastener.occluded,
                "requires_removed_part": fastener.accessible_after,
            }
            for fastener in config.fasteners
        ]

    def _estimated_order(self, config: BenchmarkConfig) -> list[str]:
        order: list[str] = []
        for part in reversed(config.parts):
            for fastener in [item for item in config.fasteners if item.parent_part == part.name]:
                if fastener.accessible_after:
                    order.append(f"Expose {fastener.id} after removing {fastener.accessible_after}")
                order.append(f"Remove {fastener.id}")
            order.append(f"Remove {part.name}")
        return order
