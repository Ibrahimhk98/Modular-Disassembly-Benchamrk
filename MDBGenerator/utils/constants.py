"""Application-wide constants."""

ADDIN_NAME = "Modular Disassembly Benchmark Generator"
ADDIN_ABBREVIATION = "MDBG"
COMMAND_ID = "mdbg_generate_benchmark_command"
COMMAND_NAME = "Generate Benchmark"
COMMAND_DESCRIPTION = "Create a parametric robotic disassembly benchmark assembly."
WORKSPACE_ID = "FusionSolidEnvironment"
PANEL_ID = "mdbg_benchmark_panel"
PANEL_NAME = "MDBG"

DEFAULT_PART_COUNT = 4
MAX_UI_PARTS = 8
MAX_UI_FASTENERS_PER_PART = 6
EXPORT_FOLDER_NAME = "MDBG_Exports"
CORNER_INSET_FRACTION = 0.14
MIN_CORNER_INSET_MM = 10.0

DIFFICULTIES = ("Easy", "Medium", "Hard", "Expert")
FEATURE_COMPLEXITIES = ("Simple", "Medium", "Complex")
LAYOUT_MODES = ("Linear", "Stacked", "Nested", "Radial", "Random", "Grid", "Manual")
FASTENER_LOCATION_MODES = ("Automatic", "Manual")
FASTENER_DIRECTIONS = ("+X", "-X", "+Y", "-Y", "+Z", "-Z")
MATERIALS = ("PLA", "PETG", "ABS", "Nylon", "Resin", "Aluminum Mockup")

FASTENER_TYPES = (
    "M2",
    "M2.5",
    "M3",
    "M4",
    "M5",
    "Allen",
    "Phillips",
    "Slotted",
    "Torx",
    "Hex Bolt",
    "Socket Head",
    "Countersunk",
    "Captive Screw",
    "Nut + Bolt",
    "Press Fit Pin",
    "Dowel Pin",
    "Magnet",
    "Snap Fit",
    "Bayonet",
)

MECHANICAL_FEATURES = (
    "Sliding dovetail",
    "Snap fits",
    "Wire clips",
    "Cable channels",
    "Bosses",
    "Alignment pins",
    "Bayonet joints",
    "Living hinges",
    "Elastic clips",
    "Bearing pockets",
    "Magnet pockets",
    "Spring pockets",
    "Rubber band anchors",
)

VISION_CHALLENGES = (
    "Hidden screws",
    "Deep counterbores",
    "Occlusions",
    "Fake screws",
    "Symmetric geometry",
    "Texture variation",
    "Color variation",
    "Partial occlusions",
    "Internal cavities",
    "Cable routing",
    "Self-occluding geometry",
    "Small recessed screws",
)
