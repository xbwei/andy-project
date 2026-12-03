# 3D Printing Projects

Parametric 3D models written in Python with [CadQuery](https://cadquery.readthedocs.io/) and designed for easy, support-free printing on a **Bambu Lab A1 mini** (0.4 mm nozzle, PLA).

## Folder Layout

- [`index.html`](./index.html): 3D Printing portfolio directory page.
- [`examples/storage-bin/`](./examples/storage-bin/):
  - `storage_bin.py`: Parametric CadQuery script for the 140 × 100 × 90 mm open-top storage bin.
  - `index.html`: Interactive 3D preview, print specifications, and code viewer.
- [`tests/test_storage_bin.py`](./tests/test_storage_bin.py): Automated geometry and STL export tests.

## Prerequisites

Install [`uv`](https://docs.astral.sh/uv/) (recommended) or Python 3.11+ with `cadquery`:

```bash
# Verify geometry without writing an STL file:
uv run --python 3.11 --with cadquery python 3d-printing/examples/storage-bin/storage_bin.py --check

# Run automated geometry tests:
uv run --python 3.11 --with cadquery python -m unittest discover -s 3d-printing/tests -v
```

## Exporting STL Files

Generated `.stl`, `.3mf`, and `.gcode` files are ignored by Git (`.gitignore`) so the repository stays focused on clean, readable Python CAD source files.

To generate the local STL file after review:

```bash
uv run --python 3.11 --with cadquery python 3d-printing/examples/storage-bin/storage_bin.py \
  --output 3d-printing/output/storage_bin.stl
```

## Recommended Slicer Settings (Bambu Lab A1 mini)

Open the exported `.stl` file in **Bambu Studio** with the following settings for the Storage Bin:

- **Printer**: Bambu Lab A1 mini (180 × 180 × 180 mm build plate)
- **Nozzle**: 0.4 mm
- **Filament**: White PLA (Bambu PLA Basic / Generic PLA)
- **Layer height**: 0.20 mm Standard (`2.0 mm` bottom = 10 layers)
- **Wall loops**: 4 (`1.6 mm` walls = 4 × 0.4 mm nozzle passes for solid, gap-free walls)
- **Supports**: Disabled (flat base on Z = 0, purely vertical walls, no overhangs)
- **Brim**: Auto or Outer brim (optional, helps prevent corner lift on larger flat boxes)

## Print Safety Checklist

- Check that the build plate is clean and clear before starting a print.
- Confirm the correct filament (white PLA) and 0.4 mm nozzle profile in Bambu Studio.
- Preview the sliced layers before sending any job to the physical printer.
- Supervise the first layer and never touch the hot nozzle or heated bed during printing.
