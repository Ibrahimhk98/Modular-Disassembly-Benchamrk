"""Small Fusion API compatibility helpers."""

from __future__ import annotations

from typing import Any

try:
    import adsk.core
    import adsk.fusion
except ImportError:
    adsk = None  # type: ignore[assignment]


def require_fusion() -> Any:
    """Return the adsk module or raise when running outside Fusion."""
    if adsk is None:
        raise RuntimeError("The Autodesk Fusion 360 API is required for CAD generation.")
    return adsk


def create_object_collection(items: list[Any] | None = None) -> Any:
    """Create an ObjectCollection and optionally populate it."""
    api = require_fusion()
    collection = api.core.ObjectCollection.create()
    for item in items or []:
        collection.add(item)
    return collection


def value_input(expression_or_value: str | float) -> Any:
    """Create a Fusion ValueInput from an expression or numeric value."""
    api = require_fusion()
    if isinstance(expression_or_value, str):
        return api.core.ValueInput.createByString(expression_or_value)
    return api.core.ValueInput.createByReal(expression_or_value)


def feature_operation(name: str) -> Any:
    """Return a Fusion FeatureOperations enum by semantic name."""
    api = require_fusion()
    operations = {
        "new_body": api.fusion.FeatureOperations.NewBodyFeatureOperation,
        "join": api.fusion.FeatureOperations.JoinFeatureOperation,
        "cut": api.fusion.FeatureOperations.CutFeatureOperation,
        "intersect": api.fusion.FeatureOperations.IntersectFeatureOperation,
    }
    return operations[name]


def set_parametric_design(design: Any) -> None:
    """Ensure the active design records parametric timeline features."""
    api = require_fusion()
    design.designType = api.fusion.DesignTypes.ParametricDesignType


def offset_plane(component: Any, z_cm: float) -> Any:
    """Create a construction plane offset from the root XY plane by ``z_cm``."""
    planes = component.constructionPlanes
    plane_input = planes.createInput()
    plane_input.setByOffset(component.xYConstructionPlane, value_input(z_cm))
    return planes.add(plane_input)


def point3d(x: float, y: float, z: float) -> Any:
    """Create a Fusion Point3D."""
    api = require_fusion()
    return api.core.Point3D.create(x, y, z)


def vector3d(x: float, y: float, z: float) -> Any:
    """Create a Fusion Vector3D."""
    api = require_fusion()
    return api.core.Vector3D.create(x, y, z)


def matrix_with_translation(x: float, y: float, z: float) -> Any:
    """Create a Matrix3D with translation in centimeters."""
    api = require_fusion()
    matrix = api.core.Matrix3D.create()
    matrix.translation = api.core.Vector3D.create(x, y, z)
    return matrix
