"""Fastener dimensions and defaults."""

from __future__ import annotations

from dataclasses import dataclass



@dataclass(frozen=True)
class FastenerSpec:
    """Nominal dimensions for generated fasteners and receiving features."""

    name: str
    shank_diameter_mm: float
    head_diameter_mm: float
    head_height_mm: float
    drive_diameter_mm: float
    default_depth_mm: float
    head_style: str = "cylindrical"


FASTENER_CATALOG: dict[str, FastenerSpec] = {
    "M2": FastenerSpec("M2", 2.0, 4.0, 1.6, 1.5, 6.0),
    "M2.5": FastenerSpec("M2.5", 2.5, 5.0, 2.0, 1.9, 7.0),
    "M3": FastenerSpec("M3", 3.0, 6.0, 2.4, 2.5, 8.0),
    "M4": FastenerSpec("M4", 4.0, 8.0, 3.2, 3.0, 10.0),
    "M5": FastenerSpec("M5", 5.0, 10.0, 4.0, 4.0, 12.0),
    "Allen": FastenerSpec("Allen", 3.0, 6.0, 2.4, 2.5, 8.0),
    "Phillips": FastenerSpec("Phillips", 3.0, 6.2, 2.2, 3.0, 8.0),
    "Slotted": FastenerSpec("Slotted", 3.0, 6.2, 2.2, 3.0, 8.0),
    "Torx": FastenerSpec("Torx", 3.0, 6.2, 2.2, 2.8, 8.0),
    "Hex Bolt": FastenerSpec("Hex Bolt", 4.0, 8.5, 3.2, 4.0, 10.0, "hex"),
    "Socket Head": FastenerSpec("Socket Head", 3.0, 5.8, 3.0, 2.5, 8.0),
    "Countersunk": FastenerSpec("Countersunk", 3.0, 6.4, 2.2, 2.5, 8.0, "countersunk"),
    "Captive Screw": FastenerSpec("Captive Screw", 3.0, 7.0, 3.0, 2.5, 9.0),
    "Nut + Bolt": FastenerSpec("Nut + Bolt", 4.0, 8.0, 3.2, 4.0, 14.0, "hex"),
    "Press Fit Pin": FastenerSpec("Press Fit Pin", 3.0, 3.0, 0.5, 0.0, 8.0, "pin"),
    "Dowel Pin": FastenerSpec("Dowel Pin", 4.0, 4.0, 0.5, 0.0, 10.0, "pin"),
    "Magnet": FastenerSpec("Magnet", 6.0, 6.0, 2.0, 0.0, 2.0, "magnet"),
    "Snap Fit": FastenerSpec("Snap Fit", 2.5, 5.0, 1.0, 0.0, 8.0),
    "Bayonet": FastenerSpec("Bayonet", 4.0, 8.0, 2.0, 0.0, 8.0),
}


def get_fastener_spec(fastener_type: str) -> FastenerSpec:
    """Return the matching fastener spec or a conservative M3 default."""
    return FASTENER_CATALOG.get(fastener_type, FASTENER_CATALOG["M3"])
