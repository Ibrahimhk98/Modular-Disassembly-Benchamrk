"""Reproducible randomization for benchmark variants."""

from __future__ import annotations

import random

from .config_models import BenchmarkConfig, FastenerConfig, PartConfig


class RandomizationEngine:
    """Applies seed-driven variation while preserving manufacturable bounds."""

    def __init__(self, seed: int) -> None:
        self._rng = random.Random(seed)

    def apply(self, config: BenchmarkConfig) -> BenchmarkConfig:
        """Mutate configurable geometry and fastener properties deterministically."""
        if config.randomize_geometry:
            scale = config.randomization.geometry
            if config.layout_mode in {"Stacked", "Nested"} and config.parts:
                width_factor = self._factor(scale)
                length_factor = self._factor(scale)
                for part in config.parts:
                    part.width_mm = round(max(35.0, part.width_mm * width_factor), 3)
                    part.length_mm = round(max(35.0, part.length_mm * length_factor), 3)
                    part.height_mm = self._jitter(part.height_mm, scale * 0.5)
                    part.fillet_radius_mm = max(0.5, self._jitter(part.fillet_radius_mm, scale))
                    part.corner_chamfer_mm = max(0.25, self._jitter(part.corner_chamfer_mm, scale))
            else:
                for part in config.parts:
                    part.width_mm = self._jitter(part.width_mm, scale)
                    part.length_mm = self._jitter(part.length_mm, scale)
                    part.height_mm = self._jitter(part.height_mm, scale * 0.5)
                    part.fillet_radius_mm = max(0.5, self._jitter(part.fillet_radius_mm, scale))
                    part.corner_chamfer_mm = max(0.25, self._jitter(part.corner_chamfer_mm, scale))

        for fastener in config.fasteners:
            self._randomize_fastener(fastener, config.randomization.fasteners)

        return config

    def _factor(self, amount: float) -> float:
        bounded_amount = max(0.0, min(amount, 1.0))
        return 1.0 + self._rng.uniform(-0.18, 0.18) * bounded_amount

    def _jitter(self, value: float, amount: float) -> float:
        return round(value * self._factor(amount), 3)

    def _randomize_fastener(self, fastener: FastenerConfig, amount: float) -> None:
        if amount <= 0:
            return
        fastener.clearance_mm = round(max(0.05, self._jitter(fastener.clearance_mm, amount)), 3)
        fastener.tolerance_mm = round(max(0.05, self._jitter(fastener.tolerance_mm, amount)), 3)
        if self._rng.random() < amount * 0.2:
            fastener.occluded = True
        if self._rng.random() < amount * 0.15:
            fastener.hidden = True


def make_default_parts(config: BenchmarkConfig) -> list[PartConfig]:
    """Create a reasonable initial part set when the UI supplies only a count."""
    parts: list[PartConfig] = []
    width = max(60.0, config.width_mm * 0.62)
    length = max(50.0, config.length_mm * 0.62)
    for index in range(1, config.number_of_parts + 1):
        height_fraction = 0.20 if index == 1 else 0.12 if index < config.number_of_parts else 0.08
        height = max(6.0, config.height_mm * height_fraction)
        parts.append(
            PartConfig(
                index=index,
                name=f"Part {index}",
                width_mm=round(width, 3),
                length_mm=round(length, 3),
                height_mm=round(height, 3),
            )
        )
    return parts
