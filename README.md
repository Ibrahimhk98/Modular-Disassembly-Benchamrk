# Modular Disassembly Benchmark Generator (MDBG)

MDBG is a Fusion 360 add-in for generating reproducible, parametric robotic disassembly benchmark assemblies. It creates multi-part electromechanical-style modules with fasteners, joints, hidden features, layout variation, and machine-readable metadata for task planning and computer vision research.

## Current Implementation Stage

This repository contains an initial production-oriented add-in implementation covering:

- Fusion 360 add-in registration and toolbar integration.
- A multi-tab command UI for general settings, parts, fasteners, layout, mechanical features, vision challenges, and randomization.
- Object-oriented generator classes for assemblies, parts, features, fasteners, layouts, randomization, metadata, BOM, and disassembly graphs.
- Named user-parameter management for all generated dimensions.
- JSON metadata, BOM, and disassembly graph export.
- Sample benchmark configuration files for reproducibility.

## Fusion 360 Installation

Copy or symlink the `MDBGenerator` folder into your Fusion 360 AddIns directory, then enable **Modular Disassembly Benchmark Generator** from Fusion 360's **Utilities > Add-ins** dialog.

Typical macOS AddIns path:

```text
~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/
```

## Package Layout

```text
MDBGenerator/
  commands/      Fusion command lifecycle and handlers
  ui/            CommandInputs construction and parsing
  geometry/      CAD geometry and feature generators
  modules/       Assembly orchestration, layouts, collision checks
  fasteners/     Fastener catalog and generation
  generators/    Randomization and benchmark config models
  utils/         Fusion helpers, parameters, logging, exceptions
  metadata/      Metadata, BOM, and disassembly graph exports
  icons/         Add-in icons
  config/        Default and sample benchmark configurations
  resources/     Reserved for templates and future assets
```

## Development Notes

The code is import-safe outside Fusion 360 for syntax checks, but geometry generation requires Fusion's `adsk` runtime.

Run a local syntax check with:

```bash
python3 -m compileall MDBGenerator
```
