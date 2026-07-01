"""Named user-parameter management."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .fusion import require_fusion, value_input


@dataclass(frozen=True)
class ParameterSpec:
    """Definition of a Fusion user parameter."""

    name: str
    expression: str
    unit: str
    comment: str


class ParameterManager:
    """Creates and updates Fusion user parameters by name."""

    def __init__(self, design: Any) -> None:
        self._design = design
        self._parameters = design.userParameters

    def set(self, name: str, expression: str, unit: str = "mm", comment: str = "") -> Any:
        """Create or update a user parameter and return it."""
        existing = self._parameters.itemByName(name)
        if existing:
            try:
                existing.expression = expression
            except RuntimeError:
                existing.expression = self._numeric_fallback(expression, unit)
            existing.comment = comment or existing.comment
            return existing
        try:
            return self._parameters.add(name, value_input(expression), unit, comment)
        except RuntimeError:
            return self._parameters.add(name, value_input(self._numeric_fallback(expression, unit)), unit, comment)

    def set_many(self, specs: list[ParameterSpec]) -> None:
        """Create or update a collection of parameters."""
        for spec in specs:
            self.set(spec.name, spec.expression, spec.unit, spec.comment)

    def _numeric_fallback(self, expression: str, unit: str) -> str:
        """Return a safe literal expression when an expression cannot be evaluated."""
        match = re.search(r"-?\d+(?:\.\d+)?", expression)
        number = match.group(0) if match else "1"
        return f"{number} {unit}".strip()

    @staticmethod
    def sanitize_name(raw_name: str) -> str:
        """Convert arbitrary labels into Fusion-safe parameter identifiers."""
        safe = "".join(character.lower() if character.isalnum() else "_" for character in raw_name)
        while "__" in safe:
            safe = safe.replace("__", "_")
        return safe.strip("_") or "parameter"


def ensure_design(app: Any) -> Any:
    """Return the active design, creating one when Fusion has no design document."""
    api = require_fusion()
    product = app.activeProduct
    design = api.fusion.Design.cast(product)
    if design:
        return design
    document = app.documents.add(api.core.DocumentTypes.FusionDesignDocumentType)
    return api.fusion.Design.cast(document.products.itemByProductType("DesignProductType"))
