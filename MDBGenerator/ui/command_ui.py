"""Fusion CommandInputs UI construction and parsing."""

from __future__ import annotations

import math
from typing import Any

from ..generators.config_models import BenchmarkConfig, FastenerConfig, MechanicalFeatureConfig, PartConfig, RandomizationConfig
from ..utils.constants import (
    DEFAULT_PART_COUNT,
    DIFFICULTIES,
    FASTENER_DIRECTIONS,
    FASTENER_LOCATION_MODES,
    FASTENER_TYPES,
    FEATURE_COMPLEXITIES,
    LAYOUT_MODES,
    MATERIALS,
    MAX_UI_FASTENERS_PER_PART,
    MAX_UI_PARTS,
    MECHANICAL_FEATURES,
    VISION_CHALLENGES,
)
from ..utils.fusion import value_input


class CommandUIBuilder:
    """Builds the multi-tab professional command UI and parses results."""

    def build(self, command: Any) -> None:
        """Populate a Fusion command with all benchmark inputs."""
        inputs = command.commandInputs
        self._general_tab(inputs)
        self._parts_tab(inputs)
        self._fasteners_tab(inputs)
        self._layout_tab(inputs)
        self._mechanical_features_tab(inputs)
        self._vision_tab(inputs)
        self._randomization_tab(inputs)

    def parse(self, inputs: Any) -> BenchmarkConfig:
        """Parse command inputs into a BenchmarkConfig."""
        config = BenchmarkConfig(
            assembly_name=self._text(inputs, "assembly_name"),
            width_mm=self._float(inputs, "assembly_width"),
            length_mm=self._float(inputs, "assembly_length"),
            height_mm=self._float(inputs, "assembly_height"),
            grid_size_mm=self._float(inputs, "grid_size"),
            random_seed=int(self._integer(inputs, "random_seed")),
            difficulty=self._dropdown(inputs, "difficulty"),
            generate_metadata=self._bool(inputs, "generate_metadata"),
            generate_bom=self._bool(inputs, "generate_bom"),
            generate_disassembly_graph=self._bool(inputs, "generate_graph"),
            randomize_geometry=self._bool(inputs, "randomize_geometry"),
            number_of_parts=min(MAX_UI_PARTS, max(1, int(self._integer(inputs, "part_count")))),
            layout_mode=self._dropdown(inputs, "layout_mode"),
        )
        config.parts = self._parse_parts(inputs, config.number_of_parts)
        config.fasteners = self._parse_fasteners(inputs, config.parts)
        config.mechanical_features = self._parse_features(inputs)
        config.vision_challenges = {name: self._bool(inputs, self._id("vision", name)) for name in VISION_CHALLENGES}
        config.randomization = RandomizationConfig(
            geometry=self._slider(inputs, "geometry_randomness"),
            fasteners=self._slider(inputs, "fastener_randomness"),
            features=self._slider(inputs, "feature_randomness"),
            occlusion=self._slider(inputs, "occlusion_randomness"),
            tolerances=self._slider(inputs, "manufacturing_tolerances"),
            wear=self._slider(inputs, "random_wear"),
            stripped_screws=self._slider(inputs, "random_stripped_screws"),
            missing_screws=self._slider(inputs, "random_missing_screws"),
        )
        return config

    def _general_tab(self, inputs: Any) -> None:
        tab = inputs.addTabCommandInput("tab_general", "General")
        children = tab.children
        children.addStringValueInput("assembly_name", "Assembly Name", "Benchmark_001")
        children.addValueInput("assembly_width", "Assembly Width", "mm", value_input("160 mm"))
        children.addValueInput("assembly_length", "Assembly Length", "mm", value_input("120 mm"))
        children.addValueInput("assembly_height", "Assembly Height", "mm", value_input("70 mm"))
        children.addValueInput("grid_size", "Grid Size", "mm", value_input("10 mm"))
        children.addIntegerSpinnerCommandInput("random_seed", "Random Seed", 0, 999999, 1, 42)
        difficulty = children.addDropDownCommandInput("difficulty", "Difficulty", 0)
        self._populate_dropdown(difficulty, DIFFICULTIES, "Medium")
        children.addBoolValueInput("generate_metadata", "Generate Metadata", True, "", True)
        children.addBoolValueInput("generate_bom", "Generate BOM", True, "", True)
        children.addBoolValueInput("generate_graph", "Generate Disassembly Graph", True, "", True)
        children.addBoolValueInput("randomize_geometry", "Randomize Geometry", True, "", True)

    def _parts_tab(self, inputs: Any) -> None:
        tab = inputs.addTabCommandInput("tab_parts", "Parts")
        children = tab.children
        children.addIntegerSpinnerCommandInput("part_count", "Number of Parts", 1, MAX_UI_PARTS, 1, DEFAULT_PART_COUNT)
        for index in range(1, MAX_UI_PARTS + 1):
            group = children.addGroupCommandInput(f"part_{index}_group", f"Part {index}")
            self._set_expanded(group, index <= DEFAULT_PART_COUNT)
            group_children = group.children
            group_children.addStringValueInput(f"part_{index}_name", "Name", f"Part {index}")
            group_children.addValueInput(f"part_{index}_width", "Width", "mm", value_input(f"{60 if index == 1 else 42} mm"))
            group_children.addValueInput(f"part_{index}_length", "Length", "mm", value_input(f"{52 if index == 1 else 38} mm"))
            group_children.addValueInput(f"part_{index}_height", "Height", "mm", value_input(f"{14 if index == 1 else 10} mm"))
            material = group_children.addDropDownCommandInput(f"part_{index}_material", "Material", 0)
            self._populate_dropdown(material, MATERIALS, "PLA")
            group_children.addStringValueInput(f"part_{index}_color", "Color", "Cool Gray")
            group_children.addValueInput(f"part_{index}_density", "Mass Density", "", value_input("1.24"))
            group_children.addValueInput(f"part_{index}_fillet", "Fillet Radius", "mm", value_input("2 mm"))
            group_children.addValueInput(f"part_{index}_chamfer", "Corner Chamfer", "mm", value_input("1 mm"))
            complexity = group_children.addDropDownCommandInput(f"part_{index}_complexity", "Feature Complexity", 0)
            self._populate_dropdown(complexity, FEATURE_COMPLEXITIES, "Medium")

    def _fasteners_tab(self, inputs: Any) -> None:
        tab = inputs.addTabCommandInput("tab_fasteners", "Fasteners")
        children = tab.children
        for part_index in range(1, MAX_UI_PARTS + 1):
            group = children.addGroupCommandInput(f"fastener_part_{part_index}_group", f"Part {part_index} Fasteners")
            self._set_expanded(group, part_index <= DEFAULT_PART_COUNT)
            group_children = group.children
            group_children.addIntegerSpinnerCommandInput(f"part_{part_index}_fastener_count", "Number of Fasteners", 0, MAX_UI_FASTENERS_PER_PART, 1, 2 if part_index <= DEFAULT_PART_COUNT else 0)
            for fastener_index in range(1, MAX_UI_FASTENERS_PER_PART + 1):
                self._add_fastener_inputs(group_children, part_index, fastener_index)

    def _add_fastener_inputs(self, inputs: Any, part_index: int, fastener_index: int) -> None:
        inputs.addTextBoxCommandInput(
            f"part_{part_index}_fastener_{fastener_index}_heading",
            "",
            f"Fastener {fastener_index}",
            1,
            True,
        )
        fc = inputs
        fastener_type = fc.addDropDownCommandInput(f"part_{part_index}_fastener_{fastener_index}_type", "Fastener Type", 0)
        self._populate_dropdown(fastener_type, FASTENER_TYPES, "M3")
        location_mode = fc.addDropDownCommandInput(f"part_{part_index}_fastener_{fastener_index}_location_mode", "Location", 0)
        self._populate_dropdown(location_mode, FASTENER_LOCATION_MODES, "Automatic")
        fc.addValueInput(f"part_{part_index}_fastener_{fastener_index}_x", "X", "mm", value_input("0 mm"))
        fc.addValueInput(f"part_{part_index}_fastener_{fastener_index}_y", "Y", "mm", value_input("0 mm"))
        fc.addValueInput(f"part_{part_index}_fastener_{fastener_index}_z", "Z", "mm", value_input("0 mm"))
        direction = fc.addDropDownCommandInput(f"part_{part_index}_fastener_{fastener_index}_direction", "Direction", 0)
        self._populate_dropdown(direction, FASTENER_DIRECTIONS, "+Z")
        fc.addValueInput(f"part_{part_index}_fastener_{fastener_index}_depth", "Insertion Depth", "mm", value_input("8 mm"))
        fc.addValueInput(f"part_{part_index}_fastener_{fastener_index}_counterbore", "Counterbore", "mm", value_input("6 mm"))
        fc.addValueInput(f"part_{part_index}_fastener_{fastener_index}_countersink", "Countersink", "deg", value_input("82 deg"))
        fc.addValueInput(f"part_{part_index}_fastener_{fastener_index}_thread_depth", "Thread Depth", "mm", value_input("6 mm"))
        fc.addValueInput(f"part_{part_index}_fastener_{fastener_index}_clearance", "Clearance", "mm", value_input("0.25 mm"))
        fc.addValueInput(f"part_{part_index}_fastener_{fastener_index}_tolerance", "Tolerance", "mm", value_input("0.15 mm"))
        fc.addBoolValueInput(f"part_{part_index}_fastener_{fastener_index}_blind", "Blind Hole", True, "", False)
        fc.addBoolValueInput(f"part_{part_index}_fastener_{fastener_index}_through", "Through Hole", True, "", True)
        fc.addBoolValueInput(f"part_{part_index}_fastener_{fastener_index}_washer", "Washer", True, "", False)
        fc.addBoolValueInput(f"part_{part_index}_fastener_{fastener_index}_nut", "Nut Pocket", True, "", False)
        fc.addBoolValueInput(f"part_{part_index}_fastener_{fastener_index}_hidden", "Hidden", True, "", False)
        fc.addStringValueInput(f"part_{part_index}_fastener_{fastener_index}_accessible_after", "Accessible After", "")
        fc.addBoolValueInput(f"part_{part_index}_fastener_{fastener_index}_occluded", "Occluded", True, "", False)
        fc.addBoolValueInput(f"part_{part_index}_fastener_{fastener_index}_visible", "Visible", True, "", True)

    def _layout_tab(self, inputs: Any) -> None:
        tab = inputs.addTabCommandInput("tab_layout", "Assembly Layout")
        children = tab.children
        layout = children.addDropDownCommandInput("layout_mode", "Layout", 0)
        self._populate_dropdown(layout, LAYOUT_MODES, "Stacked")
        for index in range(1, MAX_UI_PARTS + 1):
            group = children.addGroupCommandInput(f"layout_part_{index}_group", f"Part {index} Placement")
            self._set_expanded(group, index <= 2)
            gc = group.children
            for axis in ("x", "y", "z"):
                gc.addValueInput(f"part_{index}_position_{axis}", f"Position {axis.upper()}", "mm", value_input("0 mm"))
            for axis in ("x", "y", "z"):
                gc.addValueInput(f"part_{index}_rotation_{axis}", f"Rotation {axis.upper()}", "deg", value_input("0 deg"))
            gc.addBoolValueInput(f"part_{index}_flip", "Flip", True, "", False)
            gc.addBoolValueInput(f"part_{index}_mirror", "Mirror", True, "", False)
            for axis in ("x", "y", "z"):
                gc.addValueInput(f"part_{index}_offset_{axis}", f"Offset {axis.upper()}", "mm", value_input("0 mm"))

    def _mechanical_features_tab(self, inputs: Any) -> None:
        tab = inputs.addTabCommandInput("tab_mechanical_features", "Mechanical Features")
        children = tab.children
        for feature in MECHANICAL_FEATURES:
            group = children.addGroupCommandInput(self._id("feature_group", feature), feature)
            self._set_expanded(group, feature in {"Cable channels", "Bosses", "Alignment pins"})
            gc = group.children
            gc.addBoolValueInput(self._id("feature_enabled", feature), "Enable", True, "", feature in {"Cable channels", "Bosses"})
            gc.addIntegerSpinnerCommandInput(self._id("feature_quantity", feature), "Quantity", 1, 12, 1, 2)
            gc.addValueInput(self._id("feature_size", feature), "Size", "mm", value_input("6 mm"))
            gc.addStringValueInput(self._id("feature_location", feature), "Location", "Automatic")
            difficulty = gc.addDropDownCommandInput(self._id("feature_difficulty", feature), "Difficulty", 0)
            self._populate_dropdown(difficulty, DIFFICULTIES, "Medium")

    def _vision_tab(self, inputs: Any) -> None:
        tab = inputs.addTabCommandInput("tab_vision", "Vision Challenges")
        children = tab.children
        defaults = {"Hidden screws", "Deep counterbores", "Occlusions", "Color variation", "Cable routing"}
        for challenge in VISION_CHALLENGES:
            children.addBoolValueInput(self._id("vision", challenge), challenge, True, "", challenge in defaults)

    def _randomization_tab(self, inputs: Any) -> None:
        tab = inputs.addTabCommandInput("tab_randomization", "Randomization")
        children = tab.children
        for input_id, label, value in (
            ("geometry_randomness", "Geometry randomness", 35),
            ("fastener_randomness", "Fastener randomness", 25),
            ("feature_randomness", "Feature randomness", 35),
            ("occlusion_randomness", "Occlusion randomness", 20),
            ("manufacturing_tolerances", "Manufacturing tolerances", 15),
            ("random_wear", "Random wear", 0),
            ("random_stripped_screws", "Random stripped screws", 0),
            ("random_missing_screws", "Random missing screws", 0),
        ):
            children.addIntegerSliderCommandInput(input_id, label, 0, 100, False).valueOne = value

    def _parse_parts(self, inputs: Any, count: int) -> list[PartConfig]:
        parts: list[PartConfig] = []
        for index in range(1, count + 1):
            parts.append(
                PartConfig(
                    index=index,
                    name=self._text(inputs, f"part_{index}_name"),
                    width_mm=self._float(inputs, f"part_{index}_width"),
                    length_mm=self._float(inputs, f"part_{index}_length"),
                    height_mm=self._float(inputs, f"part_{index}_height"),
                    material=self._dropdown(inputs, f"part_{index}_material"),
                    color=self._text(inputs, f"part_{index}_color"),
                    mass_density_g_cm3=self._float(inputs, f"part_{index}_density"),
                    fillet_radius_mm=self._float(inputs, f"part_{index}_fillet"),
                    corner_chamfer_mm=self._float(inputs, f"part_{index}_chamfer"),
                    feature_complexity=self._dropdown(inputs, f"part_{index}_complexity"),
                    position_mm=tuple(self._float(inputs, f"part_{index}_position_{axis}") for axis in ("x", "y", "z")),
                    rotation_deg=tuple(self._float(inputs, f"part_{index}_rotation_{axis}") for axis in ("x", "y", "z")),
                    flip=self._bool(inputs, f"part_{index}_flip"),
                    mirror=self._bool(inputs, f"part_{index}_mirror"),
                    offset_mm=tuple(self._float(inputs, f"part_{index}_offset_{axis}") for axis in ("x", "y", "z")),
                )
            )
        return parts

    def _parse_features(self, inputs: Any) -> list[MechanicalFeatureConfig]:
        features: list[MechanicalFeatureConfig] = []
        for feature in MECHANICAL_FEATURES:
            features.append(
                MechanicalFeatureConfig(
                    name=feature,
                    enabled=self._bool(inputs, self._id("feature_enabled", feature)),
                    quantity=int(self._integer(inputs, self._id("feature_quantity", feature))),
                    size_mm=self._float(inputs, self._id("feature_size", feature)),
                    location=self._text(inputs, self._id("feature_location", feature)),
                    difficulty=self._dropdown(inputs, self._id("feature_difficulty", feature)),
                )
            )
        return features

    def _parse_fasteners(self, inputs: Any, parts: list[PartConfig]) -> list[FastenerConfig]:
        fasteners: list[FastenerConfig] = []
        for part in parts:
            count = min(MAX_UI_FASTENERS_PER_PART, max(0, int(self._integer(inputs, f"part_{part.index}_fastener_count"))))
            for fastener_index in range(1, count + 1):
                prefix = f"part_{part.index}_fastener_{fastener_index}"
                accessible_after = self._text(inputs, f"{prefix}_accessible_after").strip() or None
                fasteners.append(
                    FastenerConfig(
                        id=f"F{part.index:02d}_{fastener_index:02d}_{part.name.replace(' ', '_')}",
                        parent_part=part.name,
                        fastener_type=self._dropdown(inputs, f"{prefix}_type"),
                        location_mode=self._dropdown(inputs, f"{prefix}_location_mode"),
                        location_mm=(self._float(inputs, f"{prefix}_x"), self._float(inputs, f"{prefix}_y"), self._float(inputs, f"{prefix}_z")),
                        direction=self._dropdown(inputs, f"{prefix}_direction"),
                        insertion_depth_mm=self._float(inputs, f"{prefix}_depth"),
                        counterbore_mm=self._float(inputs, f"{prefix}_counterbore"),
                        countersink_deg=self._float(inputs, f"{prefix}_countersink"),
                        blind_hole=self._bool(inputs, f"{prefix}_blind"),
                        through_hole=self._bool(inputs, f"{prefix}_through"),
                        thread_depth_mm=self._float(inputs, f"{prefix}_thread_depth"),
                        clearance_mm=self._float(inputs, f"{prefix}_clearance"),
                        tolerance_mm=self._float(inputs, f"{prefix}_tolerance"),
                        washer=self._bool(inputs, f"{prefix}_washer"),
                        nut_pocket=self._bool(inputs, f"{prefix}_nut"),
                        hidden=self._bool(inputs, f"{prefix}_hidden"),
                        accessible_after=accessible_after,
                        occluded=self._bool(inputs, f"{prefix}_occluded"),
                        visible=self._bool(inputs, f"{prefix}_visible"),
                    )
                )
        return fasteners

    def _populate_dropdown(self, dropdown: Any, options: tuple[str, ...], selected: str) -> None:
        for option in options:
            dropdown.listItems.add(option, option == selected)

    def _id(self, prefix: str, label: str) -> str:
        safe = "".join(character.lower() if character.isalnum() else "_" for character in label).strip("_")
        return f"{prefix}_{safe}"

    def _item(self, inputs: Any, input_id: str) -> Any:
        return inputs.itemById(input_id)

    def _text(self, inputs: Any, input_id: str) -> str:
        return str(self._item(inputs, input_id).value)

    def _bool(self, inputs: Any, input_id: str) -> bool:
        return bool(self._item(inputs, input_id).value)

    def _integer(self, inputs: Any, input_id: str) -> int:
        return int(self._item(inputs, input_id).value)

    def _float(self, inputs: Any, input_id: str) -> float:
        item = self._item(inputs, input_id)
        unit_type = getattr(item, "unitType", "")
        if unit_type == "mm":
            return float(item.value) * 10.0
        if unit_type == "deg":
            return math.degrees(float(item.value))
        return float(item.value)

    def _dropdown(self, inputs: Any, input_id: str) -> str:
        return str(self._item(inputs, input_id).selectedItem.name)

    def _slider(self, inputs: Any, input_id: str) -> float:
        return float(self._item(inputs, input_id).valueOne) / 100.0

    def _set_expanded(self, group: Any, expanded: bool) -> None:
        try:
            group.isExpanded = expanded
        except RuntimeError:
            pass
