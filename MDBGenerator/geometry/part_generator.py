"""Parametric mechanical part generation."""

from __future__ import annotations

from typing import Any

from ..generators.config_models import PartConfig
from ..utils.constants import CORNER_INSET_FRACTION, MIN_CORNER_INSET_MM
from ..utils.fusion import create_object_collection, feature_operation, offset_plane, point3d, value_input
from ..utils.parameters import ParameterManager, ParameterSpec


class PartGenerator:
    """Builds useful stackable enclosure parts as named root bodies."""

    def __init__(self, parameter_manager: ParameterManager) -> None:
        self._parameters = parameter_manager

    def create_part(self, root_component: Any, part: PartConfig) -> list[Any]:
        """Create one stackable part and return the bodies representing it."""
        self.register_parameters(part)
        shell = self._create_outer_body(root_component, part)
        generated_bodies = [shell]

        for operation in (self._cut_tray_pocket, self._add_corner_bosses, self._add_embossed_id):
            try:
                result = operation(root_component, part, shell)
                if isinstance(result, list):
                    generated_bodies.extend(result)
            except (RuntimeError, AttributeError):
                continue

        try:
            self._add_edge_treatment(shell, part)
        except (RuntimeError, AttributeError):
            pass

        return generated_bodies

    def register_parameters(self, part: PartConfig) -> None:
        """Register all dimensions for a part as named user parameters."""
        prefix = self._prefix(part)
        floor = self._floor_thickness_mm(part)
        self._parameters.set_many(
            [
                ParameterSpec(f"{prefix}_width", f"{part.width_mm} mm", "mm", "Part width"),
                ParameterSpec(f"{prefix}_length", f"{part.length_mm} mm", "mm", "Part length"),
                ParameterSpec(f"{prefix}_height", f"{part.height_mm} mm", "mm", "Part height"),
                ParameterSpec(f"{prefix}_fillet_radius", f"{part.fillet_radius_mm} mm", "mm", "External fillet radius"),
                ParameterSpec(f"{prefix}_corner_chamfer", f"{part.corner_chamfer_mm} mm", "mm", "Corner chamfer"),
                ParameterSpec(f"{prefix}_wall_thickness", f"{self._wall_thickness_mm(part)} mm", "mm", "Tray wall thickness"),
                ParameterSpec(f"{prefix}_floor_thickness", f"{floor} mm", "mm", "Tray floor thickness"),
                ParameterSpec(f"{prefix}_pocket_depth", f"{max(0.0, part.height_mm - floor)} mm", "mm", "Tray pocket depth"),
                ParameterSpec(f"{prefix}_boss_diameter", f"{self._boss_diameter_mm(part)} mm", "mm", "Corner boss diameter"),
                ParameterSpec(f"{prefix}_boss_height", f"{max(1.5, part.height_mm - floor)} mm", "mm", "Corner boss height"),
            ]
        )

    def _create_outer_body(self, component: Any, part: PartConfig) -> Any:
        prefix = self._prefix(part)
        sketch = component.sketches.add(self._plane(component, part.position_mm[2]))
        sketch.name = f"{part.name}_outer_footprint"
        self._add_rectangle(sketch, part.position_mm[0], part.position_mm[1], part.width_mm, part.length_mm)
        if sketch.profiles.count == 0:
            raise RuntimeError(f"Outer profile for part '{part.name}' did not close.")
        extrude_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(0), feature_operation("new_body"))
        extrude_input.setDistanceExtent(False, value_input(f"{prefix}_height"))
        body = component.features.extrudeFeatures.add(extrude_input).bodies.item(0)
        body.name = f"{part.name}_enclosure_body"
        return body

    def _cut_tray_pocket(self, component: Any, part: PartConfig, body: Any) -> None:
        if part.height_mm < 8.0:
            return
        prefix = self._prefix(part)
        wall = self._wall_thickness_mm(part)
        if part.width_mm <= wall * 2.5 or part.length_mm <= wall * 2.5:
            return
        sketch = component.sketches.add(self._plane(component, part.position_mm[2] + part.height_mm))
        sketch.name = f"{part.name}_tray_pocket"
        self._add_rectangle(
            sketch,
            part.position_mm[0] + wall,
            part.position_mm[1] + wall,
            part.width_mm - wall * 2.0,
            part.length_mm - wall * 2.0,
        )
        if sketch.profiles.count == 0:
            return
        cut_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(0), feature_operation("cut"))
        cut_input.setDistanceExtent(False, value_input(f"-{prefix}_pocket_depth"))
        component.features.extrudeFeatures.add(cut_input)

    def _add_corner_bosses(self, component: Any, part: PartConfig, body: Any) -> list[Any]:
        if part.height_mm < 8.0:
            return []
        prefix = self._prefix(part)
        sketch = component.sketches.add(self._plane(component, part.position_mm[2] + self._floor_thickness_mm(part)))
        sketch.name = f"{part.name}_corner_bosses"
        circles = sketch.sketchCurves.sketchCircles
        for x_mm, y_mm in self.corner_centers(part):
            circles.addByCenterRadius(point3d(x_mm / 10.0, y_mm / 10.0, 0), self._boss_diameter_mm(part) / 20.0)
        if sketch.profiles.count == 0:
            return []

        fallback_bodies: list[Any] = []
        for index in range(sketch.profiles.count):
            try:
                boss_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(index), feature_operation("join"))
                boss_input.setDistanceExtent(False, value_input(f"{prefix}_boss_height"))
                component.features.extrudeFeatures.add(boss_input)
            except (RuntimeError, AttributeError):
                boss_input = component.features.extrudeFeatures.createInput(sketch.profiles.item(index), feature_operation("new_body"))
                boss_input.setDistanceExtent(False, value_input(f"{prefix}_boss_height"))
                boss_body = component.features.extrudeFeatures.add(boss_input).bodies.item(0)
                boss_body.name = f"{part.name}_corner_boss_{index + 1}"
                fallback_bodies.append(boss_body)
        return fallback_bodies

    def _add_embossed_id(self, component: Any, part: PartConfig, _body: Any) -> None:
        sketch = component.sketches.add(self._plane(component, part.position_mm[2] + part.height_mm + 0.05))
        sketch.name = f"{part.name}_reference_id"
        text_input = sketch.sketchTexts.createInput2(f"P{part.index}", max(3.0, part.width_mm / 18.0) / 10.0)
        text_input.setAsMultiLine(
            point3d((part.position_mm[0] + part.width_mm * 0.08) / 10.0, (part.position_mm[1] + part.length_mm * 0.45) / 10.0, 0),
            point3d((part.position_mm[0] + part.width_mm * 0.28) / 10.0, (part.position_mm[1] + part.length_mm * 0.58) / 10.0, 0),
            0,
            0,
            0,
        )
        sketch.sketchTexts.add(text_input)

    def _add_edge_treatment(self, body: Any, part: PartConfig) -> None:
        if body.edges.count == 0 or part.fillet_radius_mm <= 0:
            return
        edge_count = min(body.edges.count, 24)
        edge_collection = create_object_collection([body.edges.item(index) for index in range(edge_count)])
        fillets = body.parentComponent.features.filletFeatures
        fillet_input = fillets.createInput()
        fillet_input.addConstantRadiusEdgeSet(edge_collection, value_input(f"{self._prefix(part)}_fillet_radius"), True)
        fillets.add(fillet_input)

    def _add_rectangle(self, sketch: Any, x_mm: float, y_mm: float, width_mm: float, length_mm: float) -> None:
        lines = sketch.sketchCurves.sketchLines
        p0 = point3d(x_mm / 10.0, y_mm / 10.0, 0)
        p1 = point3d((x_mm + width_mm) / 10.0, y_mm / 10.0, 0)
        p2 = point3d((x_mm + width_mm) / 10.0, (y_mm + length_mm) / 10.0, 0)
        p3 = point3d(x_mm / 10.0, (y_mm + length_mm) / 10.0, 0)
        bottom = lines.addByTwoPoints(p0, p1)
        right = lines.addByTwoPoints(bottom.endSketchPoint, p2)
        top = lines.addByTwoPoints(right.endSketchPoint, p3)
        lines.addByTwoPoints(top.endSketchPoint, bottom.startSketchPoint)

    def _plane(self, component: Any, z_mm: float) -> Any:
        return offset_plane(component, z_mm / 10.0)

    def _wall_thickness_mm(self, part: PartConfig) -> float:
        return round(max(2.0, min(part.width_mm, part.length_mm) * 0.055), 3)

    def _floor_thickness_mm(self, part: PartConfig) -> float:
        return round(max(2.0, min(part.height_mm * 0.28, part.height_mm - 1.0)), 3)

    def _boss_diameter_mm(self, part: PartConfig) -> float:
        return round(max(7.0, min(part.width_mm, part.length_mm) * 0.12), 3)

    def corner_centers(self, part: PartConfig) -> tuple[tuple[float, float], ...]:
        boss_radius = self._boss_diameter_mm(part) / 2.0
        requested = max(MIN_CORNER_INSET_MM, min(part.width_mm, part.length_mm) * CORNER_INSET_FRACTION)
        inset = min(requested, part.width_mm / 2.0 - boss_radius - 1.0, part.length_mm / 2.0 - boss_radius - 1.0)
        inset = max(boss_radius + 1.0, inset)
        x0, y0 = part.position_mm[0], part.position_mm[1]
        return (
            (x0 + inset, y0 + inset),
            (x0 + part.width_mm - inset, y0 + inset),
            (x0 + inset, y0 + part.length_mm - inset),
            (x0 + part.width_mm - inset, y0 + part.length_mm - inset),
        )

    def _prefix(self, part: PartConfig) -> str:
        return ParameterManager.sanitize_name(f"part_{part.index}_{part.name}")
