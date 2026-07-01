"""Lightweight placement validation."""

from __future__ import annotations

from ..generators.config_models import PartConfig
from ..utils.exceptions import CollisionError


class CollisionManager:
    """Detects axis-aligned part overlap before committing geometry."""

    def validate(self, parts: list[PartConfig]) -> None:
        """Raise CollisionError when two configured part envelopes overlap."""
        for left_index, left in enumerate(parts):
            for right in parts[left_index + 1 :]:
                if self._overlaps(left, right):
                    raise CollisionError(f"Placement collision between {left.name} and {right.name}")

    def _overlaps(self, left: PartConfig, right: PartConfig) -> bool:
        left_min = left.position_mm
        right_min = right.position_mm
        left_max = tuple(left_min[axis] + (left.width_mm, left.length_mm, left.height_mm)[axis] for axis in range(3))
        right_max = tuple(right_min[axis] + (right.width_mm, right.length_mm, right.height_mm)[axis] for axis in range(3))
        return all(left_min[axis] < right_max[axis] and left_max[axis] > right_min[axis] for axis in range(3))
