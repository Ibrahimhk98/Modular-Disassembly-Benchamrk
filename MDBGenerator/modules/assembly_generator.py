"""Top-level benchmark assembly orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..fasteners.fastener_generator import FastenerGenerator
from ..generators.config_models import BenchmarkConfig, FastenerConfig
from ..generators.randomization import RandomizationEngine, make_default_parts
from ..geometry.feature_generator import MechanicalFeatureGenerator
from ..geometry.part_generator import PartGenerator
from ..metadata.bom import BOMExporter
from ..metadata.disassembly import DisassemblyPlanner
from ..metadata.metadata_generator import MetadataGenerator
from ..modules.collision import CollisionManager
from ..modules.layout import LayoutManager
from ..utils.constants import CORNER_INSET_FRACTION, EXPORT_FOLDER_NAME, MIN_CORNER_INSET_MM
from ..utils.fusion import set_parametric_design
from ..utils.logging import get_logger
from ..utils.parameters import ParameterManager, ensure_design


class AssemblyGenerator:
    """Coordinates CAD generation, metadata, and exports."""

    def __init__(self, app: Any) -> None:
        self._app = app
        self._logger = get_logger(__name__)

    def generate(self, config: BenchmarkConfig) -> dict[str, Any]:
        """Generate the assembly and optional benchmark artifacts."""
        design = ensure_design(self._app)
        set_parametric_design(design)
        root = design.rootComponent
        self._rename_assembly(design, config.assembly_name)

        if not config.parts:
            config.parts = make_default_parts(config)
        if not config.fasteners:
            config.fasteners = self._default_fasteners(config)

        RandomizationEngine(config.random_seed).apply(config)
        LayoutManager().apply_layout(config)
        self._resolve_fastener_locations(config)
        if config.layout_mode not in {"Stacked", "Nested"}:
            CollisionManager().validate(config.parts)

        parameter_manager = ParameterManager(design)
        self._register_assembly_parameters(parameter_manager, config)
        part_generator = PartGenerator(parameter_manager)
        feature_generator = MechanicalFeatureGenerator(parameter_manager)
        fastener_generator = FastenerGenerator(parameter_manager)

        part_bodies: dict[str, list[Any]] = {}
        for part in config.parts:
            bodies = part_generator.create_part(root, part)
            feature_generator.apply_features(root, part, config.mechanical_features, bodies)
            part_bodies[part.name] = bodies

        parts_by_name = {part.name: part for part in config.parts}
        for fastener in config.fasteners:
            parent_part = parts_by_name.get(fastener.parent_part)
            receiver_part = self._receiver_for_fastener(config.parts, parent_part)
            fastener_generator.create_fastener(
                root,
                fastener,
                parent_part,
                receiver_part,
                part_bodies.get(parent_part.name, []) if parent_part else [],
                part_bodies.get(receiver_part.name, []) if receiver_part else [],
            )

        metadata = MetadataGenerator().build(config)
        export_dir = self._export_dir(config.assembly_name)
        if config.generate_metadata:
            MetadataGenerator().export(metadata, export_dir / f"{config.assembly_name}_metadata.json")
        if config.generate_disassembly_graph:
            graph = DisassemblyPlanner().build_graph(config)
            DisassemblyPlanner().export(graph, export_dir / f"{config.assembly_name}_disassembly_graph.json")
            metadata["disassembly_graph_path"] = str(export_dir / f"{config.assembly_name}_disassembly_graph.json")
        if config.generate_bom:
            BOMExporter().export(config, export_dir / f"{config.assembly_name}_bom.json")

        self._logger.info("Generated benchmark %s with %s parts", config.assembly_name, len(config.parts))
        return metadata

    def _register_assembly_parameters(self, parameters: ParameterManager, config: BenchmarkConfig) -> None:
        parameters.set("assembly_width", f"{config.width_mm} mm", "mm", "Overall assembly width")
        parameters.set("assembly_length", f"{config.length_mm} mm", "mm", "Overall assembly length")
        parameters.set("assembly_height", f"{config.height_mm} mm", "mm", "Overall assembly height")
        parameters.set("assembly_grid_size", f"{config.grid_size_mm} mm", "mm", "Assembly layout grid size")

    def _rename_assembly(self, design: Any, assembly_name: str) -> None:
        """Rename the assembly via the document, since the root component name is read-only."""
        try:
            document = design.parentDocument
            if document and getattr(document, "isSaved", False):
                return
            if document:
                document.name = assembly_name
        except (RuntimeError, AttributeError):
            self._logger.warning("Could not set assembly name to %s", assembly_name)

    def _default_fasteners(self, config: BenchmarkConfig) -> list[FastenerConfig]:
        fasteners: list[FastenerConfig] = []
        for part_index, part in enumerate(config.parts[1:], start=2):
            hidden = config.vision_challenges.get("Hidden screws", False) and part_index > 2
            for corner_index, (x_mm, y_mm) in enumerate(self._corner_centers(part), start=1):
                fasteners.append(
                    FastenerConfig(
                        id=f"F{part_index:02d}_{corner_index}_{part.name.replace(' ', '_')}",
                        parent_part=part.name,
                        fastener_type="M3",
                        location_mm=(x_mm, y_mm, part.position_mm[2] + part.height_mm),
                        hidden=hidden,
                        accessible_after=config.parts[part_index - 3].name if hidden and part_index > 2 else None,
                        occluded=config.vision_challenges.get("Occlusions", False),
                        visible=not hidden,
                    )
                )
        return fasteners

    def _resolve_fastener_locations(self, config: BenchmarkConfig) -> None:
        parts_by_name = {part.name: part for part in config.parts}
        part_fastener_counts: dict[str, int] = {}
        for fastener in config.fasteners:
            if fastener.location_mode != "Automatic":
                continue
            part = parts_by_name.get(fastener.parent_part)
            if not part:
                continue
            index = part_fastener_counts.get(part.name, 0)
            part_fastener_counts[part.name] = index + 1
            centers = self._corner_centers(part)
            x_mm, y_mm = centers[index % len(centers)]
            fastener.location_mm = (
                x_mm,
                y_mm,
                part.position_mm[2] + part.height_mm,
            )

    def _receiver_for_fastener(self, parts: list[Any], parent_part: Any | None) -> Any | None:
        if parent_part is None:
            return None
        ordered = sorted(parts, key=lambda item: item.position_mm[2])
        for index, part in enumerate(ordered):
            if part.name != parent_part.name:
                continue
            if index == 0:
                return None
            return ordered[index - 1]
        return None

    def _corner_centers(self, part: Any) -> tuple[tuple[float, float], ...]:
        boss_diameter = max(7.0, min(part.width_mm, part.length_mm) * 0.12)
        boss_radius = boss_diameter / 2.0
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

    def _export_dir(self, assembly_name: str) -> Path:
        document_folder = Path.home() / "Documents" / EXPORT_FOLDER_NAME / assembly_name
        document_folder.mkdir(parents=True, exist_ok=True)
        return document_folder
