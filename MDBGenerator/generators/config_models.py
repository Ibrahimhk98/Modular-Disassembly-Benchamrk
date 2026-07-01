"""Typed benchmark configuration models."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from ..utils.constants import DEFAULT_PART_COUNT


@dataclass
class RandomizationConfig:
    """Randomization controls normalized from 0 to 1."""

    geometry: float = 0.35
    fasteners: float = 0.25
    features: float = 0.35
    occlusion: float = 0.2
    tolerances: float = 0.15
    wear: float = 0.0
    stripped_screws: float = 0.0
    missing_screws: float = 0.0


@dataclass
class PartConfig:
    """Parametric definition for one generated part."""

    index: int
    name: str
    width_mm: float
    length_mm: float
    height_mm: float
    material: str = "PLA"
    color: str = "Cool Gray"
    mass_density_g_cm3: float = 1.24
    fillet_radius_mm: float = 2.0
    corner_chamfer_mm: float = 1.0
    feature_complexity: str = "Medium"
    position_mm: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)
    flip: bool = False
    mirror: bool = False
    offset_mm: tuple[float, float, float] = (0.0, 0.0, 0.0)


@dataclass
class FastenerConfig:
    """Definition for a part-to-part connector or fastening challenge."""

    id: str
    parent_part: str
    fastener_type: str = "M3"
    location_mode: str = "Automatic"
    location_mm: tuple[float, float, float] = (0.0, 0.0, 0.0)
    direction: str = "+Z"
    insertion_depth_mm: float = 8.0
    counterbore_mm: float = 6.0
    countersink_deg: float = 82.0
    blind_hole: bool = False
    through_hole: bool = True
    thread_depth_mm: float = 6.0
    clearance_mm: float = 0.25
    tolerance_mm: float = 0.15
    washer: bool = False
    nut_pocket: bool = False
    hidden: bool = False
    accessible_after: str | None = None
    occluded: bool = False
    visible: bool = True


@dataclass
class MechanicalFeatureConfig:
    """Optional generated mechanical feature."""

    name: str
    enabled: bool = False
    quantity: int = 1
    size_mm: float = 6.0
    location: str = "Automatic"
    difficulty: str = "Medium"


@dataclass
class BenchmarkConfig:
    """Complete benchmark configuration consumed by the assembly generator."""

    assembly_name: str = "Benchmark_001"
    width_mm: float = 160.0
    length_mm: float = 120.0
    height_mm: float = 70.0
    grid_size_mm: float = 10.0
    random_seed: int = 42
    difficulty: str = "Medium"
    generate_metadata: bool = True
    generate_bom: bool = True
    generate_disassembly_graph: bool = True
    randomize_geometry: bool = True
    number_of_parts: int = DEFAULT_PART_COUNT
    layout_mode: str = "Stacked"
    parts: list[PartConfig] = field(default_factory=list)
    fasteners: list[FastenerConfig] = field(default_factory=list)
    mechanical_features: list[MechanicalFeatureConfig] = field(default_factory=list)
    vision_challenges: dict[str, bool] = field(default_factory=dict)
    randomization: RandomizationConfig = field(default_factory=RandomizationConfig)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the dataclass tree to plain dictionaries."""
        return asdict(self)
