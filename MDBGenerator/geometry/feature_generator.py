"""Mechanical feature generation hooks."""

from __future__ import annotations

from typing import Any

from ..generators.config_models import MechanicalFeatureConfig, PartConfig
from ..utils.fusion import feature_operation, offset_plane, point3d, value_input
from ..utils.parameters import ParameterManager, ParameterSpec


class MechanicalFeatureGenerator:
    """Adds optional benchmark mechanisms such as channels, pockets, clips, and pins."""

    def __init__(self, parameter_manager: ParameterManager) -> None:
        self._parameters = parameter_manager

    def apply_features(self, component: Any, part: PartConfig, features: list[MechanicalFeatureConfig], bodies: list[Any] | None = None) -> None:
        """Apply enabled features to a component."""
        for feature in features:
            if not feature.enabled:
                continue
            self._register_feature_parameter(part, feature)
            try:
                if feature.name == "Cable channels":
                    self._add_cable_channel(component, part, feature, bodies or [])
                elif feature.name in {"Alignment pins", "Bosses"}:
                    self._add_alignment_pin(component, part, feature)
                elif feature.name in {"Magnet pockets", "Bearing pockets", "Spring pockets"}:
                    self._add_round_pocket(component, part, feature, bodies or [])
            except (RuntimeError, AttributeError):
                continue

    def _register_feature_parameter(self, part: PartConfig, feature: MechanicalFeatureConfig) -> None:
        prefix = ParameterManager.sanitize_name(f"part_{part.index}_{feature.name}")
        self._parameters.set_many(
            [
                ParameterSpec(f"{prefix}_size", f"{feature.size_mm} mm", "mm", f"{feature.name} nominal size"),
                ParameterSpec(f"{prefix}_quantity", str(max(1, feature.quantity)), "", f"{feature.name} quantity"),
            ]
        )

    def _add_cable_channel(self, component: Any, part: PartConfig, feature: MechanicalFeatureConfig, bodies: list[Any]) -> None:
        prefix = ParameterManager.sanitize_name(f"part_{part.index}_{feature.name}")
        sketch = component.sketches.add(offset_plane(component, (part.position_mm[2] + part.height_mm) / 10.0))
        sketch.name = f"{part.name}_cable_channel"
        sketch.sketchCurves.sketchLines.addCenterPointRectangle(
            point3d((part.position_mm[0] + part.width_mm * 0.5) / 10.0, (part.position_mm[1] + part.length_mm * 0.2) / 10.0, 0),
            point3d((part.position_mm[0] + part.width_mm * 0.5) / 10.0 + feature.size_mm / 20.0, (part.position_mm[1] + part.length_mm * 0.45) / 10.0, 0),
        )
        if sketch.profiles.count:
            extrude_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(0), feature_operation("cut"))
            extrude_input.setDistanceExtent(False, value_input(f"-{prefix}_size / 2"))
            component.features.extrudeFeatures.add(extrude_input)

    def _add_alignment_pin(self, component: Any, part: PartConfig, feature: MechanicalFeatureConfig) -> None:
        prefix = ParameterManager.sanitize_name(f"part_{part.index}_{feature.name}")
        sketch = component.sketches.add(offset_plane(component, (part.position_mm[2] + part.height_mm) / 10.0))
        sketch.name = f"{part.name}_{ParameterManager.sanitize_name(feature.name)}"
        circles = sketch.sketchCurves.sketchCircles
        for index in range(max(1, feature.quantity)):
            x = (part.position_mm[0] + part.width_mm * (0.25 + 0.5 * (index % 2))) / 10.0
            y = (part.position_mm[1] + part.length_mm * 0.5) / 10.0
            circles.addByCenterRadius(point3d(x, y, 0), feature.size_mm / 20.0)
        for index in range(sketch.profiles.count):
            extrude_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(index), feature_operation("join"))
            extrude_input.setDistanceExtent(False, value_input(f"{prefix}_size"))
            component.features.extrudeFeatures.add(extrude_input)

    def _add_round_pocket(self, component: Any, part: PartConfig, feature: MechanicalFeatureConfig, bodies: list[Any]) -> None:
        prefix = ParameterManager.sanitize_name(f"part_{part.index}_{feature.name}")
        sketch = component.sketches.add(offset_plane(component, (part.position_mm[2] + part.height_mm) / 10.0))
        sketch.name = f"{part.name}_{ParameterManager.sanitize_name(feature.name)}"
        sketch.sketchCurves.sketchCircles.addByCenterRadius(
            point3d((part.position_mm[0] + part.width_mm * 0.5) / 10.0, (part.position_mm[1] + part.length_mm * 0.72) / 10.0, 0),
            feature.size_mm / 20.0,
        )
        if sketch.profiles.count:
            extrude_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(0), feature_operation("cut"))
            extrude_input.setDistanceExtent(False, value_input(f"-{prefix}_size / 2"))
            component.features.extrudeFeatures.add(extrude_input)
