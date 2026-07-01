"""Assembly layout algorithms."""

from __future__ import annotations

import math

from ..generators.config_models import BenchmarkConfig, PartConfig


class LayoutManager:
    """Computes repeatable part placements for supported layout modes."""

    def apply_layout(self, config: BenchmarkConfig) -> None:
        """Update part positions according to the requested layout mode."""
        mode = config.layout_mode
        if mode == "Linear":
            self._linear(config.parts, config.grid_size_mm)
        elif mode == "Grid":
            self._grid(config.parts, config.grid_size_mm)
        elif mode == "Radial":
            self._radial(config.parts, config.width_mm)
        elif mode == "Nested":
            self._nested(config.parts)
        elif mode == "Random":
            self._grid(config.parts, config.grid_size_mm * 1.5)
        elif mode == "Manual":
            return
        else:
            self._stacked(config.parts)

    def _linear(self, parts: list[PartConfig], grid_size_mm: float) -> None:
        cursor = 0.0
        for part in parts:
            part.position_mm = (cursor, 0.0, 0.0)
            cursor += part.width_mm + grid_size_mm

    def _stacked(self, parts: list[PartConfig]) -> None:
        z = 0.0
        for part in parts:
            part.position_mm = (0.0, 0.0, z)
            z += part.height_mm

    def _grid(self, parts: list[PartConfig], grid_size_mm: float) -> None:
        columns = max(1, math.ceil(math.sqrt(len(parts))))
        for index, part in enumerate(parts):
            row = index // columns
            column = index % columns
            part.position_mm = (column * (part.width_mm + grid_size_mm), row * (part.length_mm + grid_size_mm), 0.0)

    def _radial(self, parts: list[PartConfig], width_mm: float) -> None:
        radius = max(width_mm * 0.25, 30.0)
        for index, part in enumerate(parts):
            angle = 2.0 * math.pi * index / max(len(parts), 1)
            part.position_mm = (radius * math.cos(angle), radius * math.sin(angle), 0.0)
            part.rotation_deg = (0.0, 0.0, math.degrees(angle))

    def _nested(self, parts: list[PartConfig]) -> None:
        z = 0.0
        for index, part in enumerate(parts):
            inset = index * 4.0
            part.position_mm = (inset, inset, z)
            z += max(part.height_mm * 0.45, 3.0)
