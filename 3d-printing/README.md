# 3D Printing Projects

Parametric 3D models written in Python with [CadQuery](https://cadquery.readthedocs.io/) and tested on a **Bambu Lab A1 mini** (0.4 mm nozzle, PLA).

## Folder Layout

- [`index.html`](./index.html): 3D Printing portfolio directory page.
- [`stl-viewer.js`](./stl-viewer.js): Simple, reusable zero-dependency 3D STL viewer (WebGL with Canvas 2D fallback) supporting drag rotation, scroll/pinch/button zoom, and reset.
- [`examples/storage-bin/`](./examples/storage-bin/):
  - `storage_bin.py`: Parametric CadQuery script for the 140 × 100 × 90 mm open-top storage bin.
  - `storage_bin.stl`: Verified binary STL mesh actually printed on the Bambu Lab A1 mini.
  - `index.html`: Interactive 3D STL viewer, download link, verified print log, and CadQuery source showcase.
- [`examples/merry-christmas/`](./examples/merry-christmas/):
  - `merry_christmas.py`: Parametric CadQuery script for the mini 122 × 48 × 22 mm "Merry Christmas" tabletop gift sign with pedestal base, mini Christmas tree, and raised stars.
  - `merry_christmas.stl`: Verified binary STL mesh actually printed on the Bambu Lab A1 mini.
  - `fonts/`: Bundled SIL OFL 1.1 `Pacifico-Regular.ttf` script font and `OFL.txt` license for reproducible cross-platform lettering.
  - `index.html`: Interactive 3D STL viewer, download link, slicer settings, and CadQuery source showcase.
- [`examples/phone-stand/`](./examples/phone-stand/):
  - `phone_stand.py`: Parametric CadQuery script for the compact folding thumbscrew phone stand (nested inner cradle, outer folding leg, and 3D-printed M8 × 2.0 mm thumbscrew + knurled nut, support-free on one 131.6 × 96.5 × 67.5 mm A1 mini plate).
  - `phone_stand.stl`: Verified binary STL mesh actually printed on the Bambu Lab A1 mini.
  - `index.html`: Interactive 3D STL viewer, download link, verified print log, and CadQuery source showcase.
- [`tests/`](./tests/): Automated CadQuery geometry, stability, STL export, and published STL verification tests (`test_storage_bin.py`, `test_merry_christmas.py`, `test_phone_stand.py`).

## Standard Workflow for Future 3D Printing Projects

1. **Design & Verify in Python**: Add the new CadQuery script under `3d-printing/examples/<model>/` with automated geometry, dimension, validity, and build-volume tests under `3d-printing/tests/`.
2. **PR & Codex Review**: Open a feature branch PR and complete Codex review on the Python CAD design before printing.
3. **Export Temporary STL & Test Print**: Export a temporary local STL to `3d-printing/output/` (gitignored), slice it in Bambu Studio, and verify the physical print safely.
4. **Publish Final Verified STL**: Once the physical print succeeds:
   - Commit the exact verified binary `.stl` alongside the Python source under `3d-printing/examples/<model>/`.
   - Showcase the published `.stl` directly using [`stl-viewer.js`](./stl-viewer.js) with rotation, zoom, and an STL download button.
   - Document the verified physical print and slicer settings on the model page and in this README.
   - Keep temporary outputs (`3d-printing/output/`), `.3mf`, and `.gcode` files out of Git (`.gitignore` allows `3d-printing/examples/**/*.stl` while ignoring temporary/slicer files).

## Reusing `stl-viewer.js` on a New Model Page

Include `../../stl-viewer.js` in `3d-printing/examples/<model>/index.html` and call `StlViewer.create(...)`:

```html
<canvas id="stlCanvas" width="700" height="360"></canvas>
<script src="../../stl-viewer.js"></script>
<script>
  const viewer = window.StlViewer.create({
    canvas: "#stlCanvas",
    stlUrl: "my_model.stl",
  });
</script>
```

Because browsers restrict `fetch()` on `file://` URLs, preview pages locally over HTTP from the repository root:

```bash
python -m http.server 8000
# Open http://127.0.0.1:8000/3d-printing/
```

## Prerequisites & Verification Commands

Install [`uv`](https://docs.astral.sh/uv/) (recommended) or Python 3.11+ with `cadquery`:

```bash
# Verify geometry without writing an STL file:
uv run --python 3.11 --with cadquery python 3d-printing/examples/storage-bin/storage_bin.py --check
uv run --python 3.11 --with cadquery python 3d-printing/examples/merry-christmas/merry_christmas.py --check
uv run --python 3.11 --with cadquery python 3d-printing/examples/phone-stand/phone_stand.py --check

# Run automated geometry and published STL tests:
uv run --python 3.11 --with cadquery python -m unittest discover -s 3d-printing/tests -v

# Export a temporary local STL for test slicing (ignored by Git):
uv run --python 3.11 --with cadquery python 3d-printing/examples/storage-bin/storage_bin.py \
  --output 3d-printing/output/storage_bin.stl
uv run --python 3.11 --with cadquery python 3d-printing/examples/merry-christmas/merry_christmas.py \
  --output 3d-printing/output/merry_christmas.stl
uv run --python 3.11 --with cadquery python 3d-printing/examples/phone-stand/phone_stand.py \
  --output 3d-printing/output/phone_stand.stl
```

## Verified Physical Prints

### Model 1: Open-Top Storage Bin (`examples/storage-bin/storage_bin.stl`)

Successfully printed using the exact binary STL committed in [`examples/storage-bin/storage_bin.stl`](./examples/storage-bin/storage_bin.stl):

- **Printer**: Bambu Lab A1 mini (180 × 180 × 180 mm build volume)
- **Nozzle**: 0.4 mm (existing nozzle)
- **Filament**: White PLA
- **Slicer**: Bambu Studio
- **Layer height**: 0.20 mm Standard (2.0 mm bottom = 10 layers)
- **Wall loops**: 4 (1.6 mm walls = 4 × 0.4 mm nozzle passes for solid walls)
- **Supports**: Disabled (flat base on Z = 0, purely vertical walls, zero overhangs)
- **Model dimensions**: 140 × 100 × 90 mm outer, 5 mm outer rounded corners (3.4 mm concentric inner corners), ~116 g PLA
- **Outcome**: Clean, sturdy support-free print with crisp rounded corners and uniform walls.

### Model 2: Mini Merry Christmas Gift Sign (`examples/merry-christmas/merry_christmas.stl`)

Successfully printed using the exact binary STL committed in [`examples/merry-christmas/merry_christmas.stl`](./examples/merry-christmas/merry_christmas.stl):

- **Printer**: Bambu Lab A1 mini (180 × 180 × 180 mm build volume)
- **Build plate**: Textured PEI plate
- **Nozzle**: 0.4 mm
- **Filament**: PLA (external spool, ~42.1 g / 14.11 m sliced)
- **Slicer**: Bambu Studio (~2h 8m total, Auto Bed Leveling and Flow Dynamics Calibration enabled)
- **Layer height**: 0.20 mm (110 layers, 22.00 mm height)
- **Supports**: Disabled (printed flat on the back face `Z = 0`, zero overhangs)
- **Model dimensions**: 122.0 × 48.0 × 22.0 mm (14.0 mm script letters, 15.2 mm raised mini tree and star accents, 22.0 mm chamfered pedestal base)
- **Outcome**: Successfully printed support-free on the Bambu Lab A1 mini using the exact published STL.

### Model 3: Compact Folding Phone Stand (`examples/phone-stand/phone_stand.stl`)

Successfully printed using the exact binary STL committed in [`examples/phone-stand/phone_stand.stl`](./examples/phone-stand/phone_stand.stl):

- **Printer**: Bambu Lab A1 mini (180 × 180 × 180 mm build volume)
- **Build plate**: Textured PEI plate
- **Nozzle**: 0.4 mm
- **Filament**: White PLA (external spool, 49.66 g / 16.65 m sliced)
- **Slicer**: Bambu Studio (2h 10m total, Auto Bed Leveling and Flow Dynamics Calibration enabled)
- **Layer height**: 0.16 mm (0.20 mm initial layer, 422 layers, 67.56 mm max height)
- **Wall loops & infill**: 4 wall loops, 20% Gyroid infill, 5 mm outer brim (peeled/trimmed cleanly after printing)
- **Supports**: Disabled (inner cradle prints on its side with 0° overhangs; outer leg uses 45° teardrop hinge bores; M8 × 2.0 mm thumbscrew and knurled nut use 45° trapezoidal flanks)
- **Print plate dimensions**: 131.6 × 96.5 × 67.5 mm (4 parts on one plate; folds to 63 × 97 mm, steplessly locks ~40°–68° for a 165 × 83 × 12 mm cased phone in portrait or landscape)
- **Outcome**: Successfully printed support-free in white PLA on the Bambu Lab A1 mini using the exact published STL.

## Print Safety Checklist

- Check that the build plate is clean and clear before starting a print.
- Confirm the correct filament and 0.4 mm nozzle profile in Bambu Studio.
- Preview the sliced layers before sending any job to the physical printer.
- Supervise the first layer and never touch the hot nozzle or heated bed during printing.
