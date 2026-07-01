"""Fastener and hole generation."""

from __future__ import annotations

import math
from typing import Any

from ..fasteners.catalog import FastenerSpec, get_fastener_spec
from ..generators.config_models import FastenerConfig, PartConfig
from ..utils.fusion import feature_operation, offset_plane, point3d, value_input
from ..utils.parameters import ParameterManager, ParameterSpec


class FastenerGenerator:
    """Creates visible fasteners plus counterbores, clearance holes, and pilot holes."""

    def __init__(self, parameter_manager: ParameterManager) -> None:
        self._parameters = parameter_manager

    def register_parameters(self, fastener: FastenerConfig) -> None:
        """Register named parameters for one fastener."""
        prefix = ParameterManager.sanitize_name(fastener.id)
        spec = get_fastener_spec(fastener.fastener_type)
        counterbore = max(fastener.counterbore_mm, spec.head_diameter_mm + fastener.clearance_mm)
        pilot = max(0.5, spec.shank_diameter_mm - fastener.tolerance_mm)
        self._parameters.set_many(
            [
                ParameterSpec(f"{prefix}_diameter", f"{spec.shank_diameter_mm + fastener.clearance_mm} mm", "mm", "Fastener clearance diameter"),
                ParameterSpec(f"{prefix}_shank_diameter", f"{spec.shank_diameter_mm} mm", "mm", "Fastener shank diameter"),
                ParameterSpec(f"{prefix}_pilot_diameter", f"{pilot} mm", "mm", "Receiving pilot diameter"),
                ParameterSpec(f"{prefix}_head_diameter", f"{spec.head_diameter_mm} mm", "mm", "Fastener head diameter"),
                ParameterSpec(f"{prefix}_head_height", f"{spec.head_height_mm} mm", "mm", "Fastener head height"),
                ParameterSpec(f"{prefix}_depth", f"{fastener.insertion_depth_mm} mm", "mm", "Fastener insertion depth"),
                ParameterSpec(f"{prefix}_counterbore", f"{counterbore} mm", "mm", "Counterbore diameter"),
                ParameterSpec(f"{prefix}_tolerance", f"{fastener.tolerance_mm} mm", "mm", "Manufacturing tolerance"),
            ]
        )

    def create_fastener(
        self,
        root_component: Any,
        fastener: FastenerConfig,
        parent_part: PartConfig | None,
        receiver_part: PartConfig | None,
        parent_bodies: list[Any],
        receiver_bodies: list[Any],
    ) -> list[Any]:
        """Cut receiving features and create visible fastener bodies."""
        self.register_parameters(fastener)
        spec = get_fastener_spec(fastener.fastener_type)
        x_mm, y_mm, z_mm = fastener.location_mm

        if parent_part and parent_bodies:
            self._cut_parent_holes(root_component, fastener, spec, parent_part, parent_bodies)
        if receiver_part and receiver_bodies:
            self._cut_receiver_pilot(root_component, fastener, spec, receiver_part, receiver_bodies)

        fastener_bodies = self._build_fastener_bodies(root_component, fastener, spec, x_mm, y_mm, z_mm)
        if fastener.hidden or not fastener.visible:
            for body in fastener_bodies:
                try:
                    body.isLightBulbOn = False
                except (RuntimeError, AttributeError):
                    continue
        return fastener_bodies

    def create_fastener_marker(self, root_component: Any, fastener: FastenerConfig) -> Any:
        """Backward-compatible marker creation without cutting holes."""
        self.register_parameters(fastener)
        self._build_fastener_bodies(root_component, fastener, get_fastener_spec(fastener.fastener_type), *fastener.location_mm)
        return root_component

    def _cut_parent_holes(self, component: Any, fastener: FastenerConfig, spec: FastenerSpec, parent: PartConfig, bodies: list[Any]) -> None:
        x_mm, y_mm, z_mm = fastener.location_mm
        clearance_depth = max(1.0, parent.height_mm - 0.2)
        counterbore = max(fastener.counterbore_mm, spec.head_diameter_mm + fastener.clearance_mm)
        if spec.head_style == "countersunk":
            self._cut_circular_depth(component, f"{fastener.id}_countersink", x_mm, y_mm, z_mm, counterbore, spec.head_height_mm, bodies)
        elif spec.head_style not in {"pin", "magnet"}:
            self._cut_circular_depth(component, f"{fastener.id}_counterbore", x_mm, y_mm, z_mm, counterbore, spec.head_height_mm, bodies)
        self._cut_circular_depth(component, f"{fastener.id}_clearance", x_mm, y_mm, z_mm, spec.shank_diameter_mm + fastener.clearance_mm, clearance_depth, bodies)

    def _cut_receiver_pilot(self, component: Any, fastener: FastenerConfig, spec: FastenerSpec, receiver: PartConfig, bodies: list[Any]) -> None:
        x_mm, y_mm, _z_mm = fastener.location_mm
        pilot_diameter = max(0.5, spec.shank_diameter_mm - fastener.tolerance_mm)
        pilot_depth = min(max(fastener.thread_depth_mm, spec.default_depth_mm * 0.65), max(receiver.height_mm - 1.0, 1.0))
        z_mm = receiver.position_mm[2] + receiver.height_mm
        self._cut_circular_depth(component, f"{fastener.id}_pilot", x_mm, y_mm, z_mm, pilot_diameter, pilot_depth, bodies)

    def _cut_circular_depth(self, component: Any, name: str, x_mm: float, y_mm: float, z_mm: float, diameter_mm: float, depth_mm: float, bodies: list[Any]) -> None:
        if not bodies or diameter_mm <= 0 or depth_mm <= 0:
            return
        try:
            sketch = component.sketches.add(offset_plane(component, z_mm / 10.0))
            sketch.name = name
            sketch.sketchCurves.sketchCircles.addByCenterRadius(point3d(x_mm / 10.0, y_mm / 10.0, 0), diameter_mm / 20.0)
            if sketch.profiles.count == 0:
                return
            cut_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(0), feature_operation("cut"))
            cut_input.setDistanceExtent(False, value_input(f"-{depth_mm} mm"))
            component.features.extrudeFeatures.add(cut_input)
        except (RuntimeError, AttributeError):
            return

    def _build_fastener_bodies(self, component: Any, fastener: FastenerConfig, spec: FastenerSpec, x_mm: float, y_mm: float, z_mm: float) -> list[Any]:
        if spec.head_style == "magnet":
            return [self._create_cylinder(component, f"{fastener.id}_magnet", x_mm, y_mm, z_mm, spec.head_diameter_mm, -spec.head_height_mm, "new_body")]
        if spec.head_style == "pin":
            return [self._create_cylinder(component, f"{fastener.id}_pin", x_mm, y_mm, z_mm, spec.shank_diameter_mm, -fastener.insertion_depth_mm, "new_body")]

        shank = self._create_cylinder(component, f"{fastener.id}_shank", x_mm, y_mm, z_mm, spec.shank_diameter_mm, -fastener.insertion_depth_mm, "new_body")
        try:
            if spec.head_style == "hex":
                head = self._create_hex_head(component, fastener, spec, shank, x_mm, y_mm, z_mm)
            elif spec.head_style == "countersunk":
                head = self._create_countersunk_head(component, fastener, spec, shank, x_mm, y_mm, z_mm)
            else:
                head = self._create_cylinder(component, f"{fastener.id}_head", x_mm, y_mm, z_mm, spec.head_diameter_mm, spec.head_height_mm, "join", [shank])
        except (RuntimeError, AttributeError):
            head = self._create_cylinder(component, f"{fastener.id}_head", x_mm, y_mm, z_mm, spec.head_diameter_mm, spec.head_height_mm, "new_body")
        return [shank, head]

    def _create_cylinder(
        self,
        component: Any,
        name: str,
        x_mm: float,
        y_mm: float,
        z_mm: float,
        diameter_mm: float,
        height_mm: float,
        operation: str,
        participants: list[Any] | None = None,
    ) -> Any:
        sketch = component.sketches.add(offset_plane(component, z_mm / 10.0))
        sketch.name = f"{name}_profile"
        sketch.sketchCurves.sketchCircles.addByCenterRadius(point3d(x_mm / 10.0, y_mm / 10.0, 0), diameter_mm / 20.0)
        if sketch.profiles.count == 0:
            raise RuntimeError(f"Fastener profile '{name}' did not close.")
        extrude_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(0), feature_operation(operation))
        extrude_input.setDistanceExtent(False, value_input(f"{height_mm} mm"))
        feature = component.features.extrudeFeatures.add(extrude_input)
        body = feature.bodies.item(0) if feature.bodies.count else participants[0]
        body.name = name
        return body

    def _create_hex_head(self, component: Any, fastener: FastenerConfig, spec: FastenerSpec, shank: Any, x_mm: float, y_mm: float, z_mm: float) -> Any:
        sketch = component.sketches.add(offset_plane(component, z_mm / 10.0))
        sketch.name = f"{fastener.id}_hex_head_profile"
        lines = sketch.sketchCurves.sketchLines
        radius_cm = spec.head_diameter_mm / 20.0
        points = [
            point3d(x_mm / 10.0 + radius_cm * math.cos(math.pi / 6.0 + step * math.pi / 3.0), y_mm / 10.0 + radius_cm * math.sin(math.pi / 6.0 + step * math.pi / 3.0), 0)
            for step in range(6)
        ]
        first = lines.addByTwoPoints(points[0], points[1])
        previous = first
        for index in range(1, 5):
            previous = lines.addByTwoPoints(previous.endSketchPoint, points[index + 1])
        lines.addByTwoPoints(previous.endSketchPoint, first.startSketchPoint)
        if sketch.profiles.count == 0:
            raise RuntimeError("Hex head profile did not close.")
        extrude_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(0), feature_operation("join"))
        extrude_input.setDistanceExtent(False, value_input(f"{spec.head_height_mm} mm"))
        feature = component.features.extrudeFeatures.add(extrude_input)
        body = feature.bodies.item(0) if feature.bodies.count else shank
        body.name = f"{fastener.id}_hex_head"
        return body

    def _create_countersunk_head(self, component: Any, fastener: FastenerConfig, spec: FastenerSpec, shank: Any, x_mm: float, y_mm: float, z_mm: float) -> Any:
        try:
            bottom = component.sketches.add(offset_plane(component, z_mm / 10.0))
            bottom.name = f"{fastener.id}_countersunk_bottom"
            bottom.sketchCurves.sketchCircles.addByCenterRadius(point3d(x_mm / 10.0, y_mm / 10.0, 0), spec.shank_diameter_mm / 20.0)
            top = component.sketches.add(offset_plane(component, (z_mm + spec.head_height_mm) / 10.0))
            top.name = f"{fastener.id}_countersunk_top"
            top.sketchCurves.sketchCircles.addByCenterRadius(point3d(x_mm / 10.0, y_mm / 10.0, 0), spec.head_diameter_mm / 20.0)
            loft_input = component.features.loftFeatures.createInput(feature_operation("join"))
            loft_input.loftSections.add(bottom.profiles.item(0))
            loft_input.loftSections.add(top.profiles.item(0))
            feature = component.features.loftFeatures.add(loft_input)
            body = feature.bodies.item(0) if feature.bodies.count else shank
            body.name = f"{fastener.id}_countersunk_head"
            return body
        except (RuntimeError, AttributeError):
            return self._create_cylinder(component, f"{fastener.id}_countersunk_head", x_mm, y_mm, z_mm, spec.head_diameter_mm, spec.head_height_mm, "join", [shank])
