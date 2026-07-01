"""Bill of materials export."""

from __future__ import annotations

import json
from pathlib import Path

from ..generators.config_models import BenchmarkConfig


class BOMExporter:
    """Exports a simple machine-readable bill of materials."""

    def export(self, config: BenchmarkConfig, path: Path) -> None:
        """Write BOM JSON."""
        materials: dict[str, int] = {}
        for part in config.parts:
            materials[part.material] = materials.get(part.material, 0) + 1
        payload = {
            "assembly_name": config.assembly_name,
            "parts": [
                {
                    "name": part.name,
                    "material": part.material,
                    "color": part.color,
                    "dimensions_mm": [part.width_mm, part.length_mm, part.height_mm],
                }
                for part in config.parts
            ],
            "fasteners": [{"id": fastener.id, "type": fastener.fastener_type, "quantity": 1} for fastener in config.fasteners],
            "material_counts": materials,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
