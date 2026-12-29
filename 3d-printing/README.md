# 3D Printing Projects

Parametric 3D models written in Python with [CadQuery](https://cadquery.readthedocs.io/) and tested on a **Bambu Lab A1 mini** (0.4 mm nozzle, PLA).

## Folder Layout

- [`index.html`](./index.html): 3D Printing portfolio directory page.
- [`requirements.txt`](./requirements.txt): Pinned Python dependencies (`cadquery`, `trimesh`, `numpy`, `scipy`) for reproducible local and CI validation.
- [`stl-viewer.js`](./stl-viewer.js): Simple, reusable zero-dependency 3D STL viewer (WebGL with Canvas 2D fallback) supporting drag rotation, scroll/pinch/button zoom, and reset.
- [`utils/stl_validation.py`](./utils/stl_validation.py): Shared non-repairing binary STL validator and mesh probe library (integrity, finite vertices, watertightness, manifold edges, winding, degenerate faces, component splitting, dimensions, CAD-to-STL volume match, build-volume/bed checks, Z-slice loops, multi-angle helical thread phase probing, and full SHA-256 / PR head SHA / tested checkout SHA summaries).
- [`utils/model_checks.py`](./utils/model_checks.py): Reusable model-specific and single-part STL feature check profiles (`storage-bin`, `merry-christmas`, `phone-stand`, `phone-stand-bolt`, `phone-stand-nut`, `phone-stand-leg`, `phone-stand-cradle`, `core2-companion-blue-head`, `core2-companion-white-base`, `core2-companion-assembly`, `nest-ball-black-plate`, `nest-ball-white-plate`, `nest-ball-green-plate`, `nest-ball-yellow-plate`, `nest-ball-green-upgrade-reprint`, `nest-ball-assembly`, `esp32-case-bottom`, `esp32-case-top`, `esp32-case-plate`, `esp32-case-assembly`) auto-selected or explicitly invoked via `--profile`.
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
  - `phone_stand.py`: Parametric CadQuery script for the compact folding thumbscrew phone stand (nested inner cradle, outer folding leg, and 3D-printed M8 × 2.0 mm thumbscrew + knurled nut, ~43 g PLA, support-free on one 132 × 97 × 81 mm A1 mini plate).
  - `phone_stand.stl`: Verified binary STL mesh actually printed and assembled on the Bambu Lab A1 mini.
  - `index.html`: Interactive 3D STL viewer, download link, verified print log, and CadQuery source showcase.
- [`examples/core2-companion/`](./examples/core2-companion/):
  - `core2_companion.py`: Parametric CadQuery script for the LBSocial Core2 Desktop Companion V1 (symmetric rounded Blue Helmet + unbroken tapered White Body for M5Stack Core2 for AWS, 31.29 g total PLA Basic, zero extra hardware, 13° upward tilt).
  - `core2_companion_blue_head.stl`, `core2_companion_white_base.stl`, `core2_companion_assembly.stl`: Verified binary STL meshes for both printable parts and the assembled 3D pose (`Printed ✓` on the Bambu Lab A1 mini, no supports, no AMS).
  - `render_cad.py` & `renders/`: Deterministic Z-buffered multi-angle renders generated directly from the exported STLs.
  - `README.md` & `index.html`: Engineering tolerance & clearance documentation, verified Bambu Studio print log, Known Limitations, interactive 3D STL viewer, and STL download links.
- [`examples/nest-ball/`](./examples/nest-ball/):
  - `nest_ball.py`: Parametric CadQuery script for the 3.0-inch (76.2 mm) openable 4-color Pokémon Nest Ball treasure container (~95 g PLA across 4 single-color plates, no AMS, no supports, zero glue, 60° helical-wedge twist-open bayonet).
  - `nest_ball_black_plate.stl`, `nest_ball_white_plate.stl`, `nest_ball_green_plate.stl`, `nest_ball_yellow_plate.stl`, `nest_ball_assembly.stl`: Verified binary STL meshes for all four single-color plates (Black 2, White 2, Green 4 including the high-contrast Green Dual-Wedge Opener Coupler, Yellow 2) and the 10-part assembled reference pose (`Printed ✓` on the Bambu Lab A1 mini).
  - `render_cad.py` & `renders/`: Deterministic Z-buffered multi-angle, open-container, 4-step assembly guide, exploded-stack, and 4-plate bed renders.
  - `README.md` & `index.html`: Zero-glue 4-step visual assembly guide, tolerance table, verified Bambu Studio print log, interactive 3D STL viewer, and STL download links (`Printed ✓`).
- [`examples/esp32-case/`](./examples/esp32-case/):
  - `esp32_case.py`: Parametric CadQuery script for the two-piece snap-fit protective enclosure for the 38-pin Inland ESP32-WROOM-32E (~19.8 g PLA, zero supports, wide-beveled EN & Boot button gaps, red power LED peek window, cooling vents, 15.4 × 8.6 mm Micro-USB opening with upper plug relief, and full 38-pin lower protection chamber).
  - `esp32_case_bottom.stl`, `esp32_case_top.stl`, `esp32_case_plate.stl`, `esp32_case_assembly.stl`: Verified binary STL meshes for standalone two-color printing, single-plate printing, and closed assembly reference (`Printed ✓` on the Bambu Lab A1 mini, no supports, no AMS).
  - `render_cad.py` & `renders/`: Deterministic Z-buffered multi-angle, exploded internal, and support-free print-bed renders generated directly from the exported STLs.
  - `README.md` & `index.html`: Engineering dimensions, snap-fit strain analysis, verified Bambu Studio print log, interactive 3D STL viewer, and STL download links (`Printed ✓`).
- [`tests/`](./tests/): Automated CadQuery geometry, stability, exported STL mesh, and negative regression unit tests (`test_stl_validation.py`, `test_storage_bin.py`, `test_merry_christmas.py`, `test_phone_stand.py`, `test_core2_companion.py`, `test_nest_ball.py`, `test_esp32_case.py`).

## Four-Stage Validation Workflow

Every new or updated 3D printing model follows four distinct validation stages:

1. **Stage 1 — CadQuery Geometry Validation**: Implement the parametric CadQuery model under `3d-printing/examples/<model>/` with unit tests in `3d-printing/tests/` verifying solid validity, dimensions, build-volume fit, bed contact, clearances, and model-specific kinematics or stability.
2. **Stage 2 — Automated Exported STL Validation**: Export the binary `.stl` under `3d-printing/examples/<model>/` and validate the exact exported file with [`utils/stl_validation.py`](./utils/stl_validation.py), [`utils/model_checks.py`](./utils/model_checks.py), and model-specific STL tests (non-repairing checks for binary integrity, finite coordinates, watertightness, manifold edges, consistent winding, zero degenerate faces, expected connected components, overall and per-component dimensions, CAD-to-STL volume match, bed placement, build-volume limits, full 64-char SHA-256 identity, and direct mesh feature probes such as walls, cavities, and multi-angle helical thread phase verification).
   - GitHub Actions (`.github/workflows/3d-printing-validation.yml`) triggers on every pull request so `validate-3d-printing` works cleanly as a GitHub Rulesets required status check: it skips expensive CAD/STL tests with a fast green status when no `3d-printing/**` or workflow files changed, and otherwise runs the full test suite and records full STL SHA-256 digests, PR head SHA, and tested checkout SHA in `$GITHUB_STEP_SUMMARY`.
   - Temporary single-part reprints exported to `3d-printing/output/` (gitignored) must also pass model-specific CLI validation (e.g., `stl_validation.py 3d-printing/output/phone_stand_bolt.stl --profile phone-stand-bolt`) before physical printing.
3. **Stage 3 — Independent Codex Review**: Open or update a feature-branch PR containing the Python source, tests, exported `.stl`, and automated validation results (recording full STL SHA-256, PR head SHA, and tested checkout SHA). Codex primarily reviews source code, design requirements, test coverage, and automated validation results; direct binary mesh inspection is optional when additional investigation is necessary. Keep the model webpage status as Ready to Print until physically verified.
4. **Stage 4 — Physical Print & Functional Verification**: Slice and print the validated `.stl` safely on the printer and test physical fit and function. Only after physical verification succeeds:
   - Showcase the verified `.stl` directly using [`stl-viewer.js`](./stl-viewer.js) with rotation, zoom, and an STL download button.
   - Mark the model `Printed ✓` and document the verified physical print and slicer settings on the model page and in this README.
   - Keep temporary local outputs (`3d-printing/output/`), `.3mf`, and `.gcode` files out of Git (`.gitignore` allows `3d-printing/examples/**/*.stl` while ignoring temporary/slicer files).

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

Install [`uv`](https://docs.astral.sh/uv/) (recommended) or Python 3.11 with the pinned dependencies in [`requirements.txt`](./requirements.txt):

```bash
# Stage 1 — Verify CadQuery geometry without writing an STL file:
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python 3d-printing/examples/storage-bin/storage_bin.py --check
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python 3d-printing/examples/merry-christmas/merry_christmas.py --check
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python 3d-printing/examples/phone-stand/phone_stand.py --check
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python 3d-printing/examples/core2-companion/core2_companion.py --check
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python 3d-printing/examples/nest-ball/nest_ball.py --check
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python 3d-printing/examples/esp32-case/esp32_case.py --check

# Stage 1 & 2 — Run all automated CadQuery, exported STL, and negative regression tests:
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python -m unittest discover -s 3d-printing/tests -v

# Stage 2 — Validate published binary STL files directly (mesh + model-specific feature profiles + full SHA-256):
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python 3d-printing/utils/stl_validation.py \
  3d-printing/examples/storage-bin/storage_bin.stl \
  3d-printing/examples/merry-christmas/merry_christmas.stl \
  3d-printing/examples/phone-stand/phone_stand.stl \
  3d-printing/examples/core2-companion/core2_companion_blue_head.stl \
  3d-printing/examples/core2-companion/core2_companion_white_base.stl \
  3d-printing/examples/core2-companion/core2_companion_assembly.stl \
  3d-printing/examples/nest-ball/nest_ball_black_plate.stl \
  3d-printing/examples/nest-ball/nest_ball_white_plate.stl \
  3d-printing/examples/nest-ball/nest_ball_green_plate.stl \
  3d-printing/examples/nest-ball/nest_ball_yellow_plate.stl \
  3d-printing/examples/nest-ball/nest_ball_assembly.stl \
  3d-printing/examples/esp32-case/esp32_case_bottom.stl \
  3d-printing/examples/esp32-case/esp32_case_top.stl \
  3d-printing/examples/esp32-case/esp32_case_plate.stl \
  3d-printing/examples/esp32-case/esp32_case_assembly.stl \
  --profile auto

# Export and validate a temporary local single-part reprint with model-specific feature checks (ignored by Git):
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python 3d-printing/examples/phone-stand/phone_stand.py \
  --bolt-only --output 3d-printing/output/phone_stand_bolt.stl
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt python 3d-printing/utils/stl_validation.py \
  3d-printing/output/phone_stand_bolt.stl --profile phone-stand-bolt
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

Successfully printed and physically assembled using the exact 4-part geometry committed in [`examples/phone-stand/phone_stand.stl`](./examples/phone-stand/phone_stand.stl):

- **Printer**: Bambu Lab A1 mini (180 × 180 × 180 mm build volume)
- **Build plate**: Textured PEI plate
- **Nozzle**: 0.4 mm
- **Filament**: White PLA (~43 g full 4-part plate; ~4.4 g standalone bolt)
- **Slicer**: Bambu Studio
- **Layer height**: 0.16 mm (0.20 mm initial layer) for crisp M8 × 2.0 mm helical threads
- **Wall loops & infill**: 4 wall loops · 20% Gyroid infill
- **Bed adhesion & supports**: Supports disabled; 5 mm outer brim recommended for the vertical 80.5 mm bolt
- **Model dimensions**: 131.6 × 96.5 × 80.5 mm 4-part plate (nested inner cradle, outer U-frame leg, M8 × 2.0 mm thumbscrew bolt, knurled nut)
- **Outcome**: Successfully printed support-free and physically assembled on the Bambu Lab A1 mini with smooth M8 × 2.0 mm thread engagement and stepless angle locking.

### Model 4: LBSocial Core2 Desktop Companion — V1 (`examples/core2-companion/`)

Successfully printed in two colors (two separate plates, no AMS) and physically assembled using the exact binary STLs committed in [`examples/core2-companion/core2_companion_blue_head.stl`](./examples/core2-companion/core2_companion_blue_head.stl) and [`examples/core2-companion/core2_companion_white_base.stl`](./examples/core2-companion/core2_companion_white_base.stl):

- **Printer**: Bambu Lab A1 mini (180 × 180 × 180 mm build volume)
- **Nozzle**: 0.4 mm
- **Filament**: Bambu PLA Basic — Blue (`10601`) and Jade White (`10100`), no AMS
- **Slicer**: Bambu Studio
  - **White Base** (`core2_companion_white_base.stl`): **12.44 g**, **31m 53s**
  - **Blue Helmet** (`core2_companion_blue_head.stl`): **18.85 g**, **43m 52s**
  - **Total**: **31.29 g** filament, **1h 15m 45s** combined print time, estimated material cost **$0.50**
- **Layer height, walls & infill**: 0.20 mm layer height · 4 wall loops · 20% Gyroid infill (both parts)
- **Supports**: Disabled (both parts printed support-free)
- **Model dimensions**: Blue Helmet `68.00 × 67.96 × 26.80 mm` · White Base `58.00 × 44.30 × 26.53 mm` · Assembled `68.0 × 44.3 × 87.9 mm` (13° upward tilt)
- **Outcome & Known Limitations**: Both parts printed cleanly without supports or AMS and assembled with the M5Stack Core2 for AWS; accepted by the Owner as official V1. Known limitation: Core2 has some front-to-back play inside the enclosure and the rear retention geometry has room for optimization in a future revision (accepted as-is for V1). Individual port, button, acoustic, and touch ergonomics remain CAD/STL-verified only (not separately logged as physically tested).

### Model 5: 3-Inch Openable 4-Color Pokémon Nest Ball (`examples/nest-ball/`)

Successfully printed across four single-color PLA plates (no AMS, no supports, zero glue) and physically assembled on the Bambu Lab A1 mini:

- **Printer**: Bambu Lab A1 mini (180 × 180 × 180 mm build volume) · Textured PEI plate
- **Nozzle**: 0.4 mm Standard
- **Filament**: Generic PLA in White, Black, Green, and Yellow (one color per plate; no AMS)
- **Slicer**: Bambu Studio (`0.20mm Standard @BBL A1M`, 4 wall loops, 20% Gyroid infill, Supports disabled, Auto brim)
  - **White Plate** (`nest_ball_white_plate.stl`, 2 parts): **34.16 g** (11.27 m), **57m 3s** print (`1h 5m` total)
  - **Yellow Plate** (`nest_ball_yellow_plate.stl`, 2 parts): **6.99 g** (2.34 m), **13m 40s** print (`20m 5s` total)
  - **Green Upgrade Reprint** (Thick-Sealed Green-3 Crown Cap + Green Dual-Wedge Opener Coupler): **16.32 g** (5.47 m), **31m 43s** print (`38m 30s` total)
  - **Black Core + Bezel & Green-1/2 Rings**: Printed at the same settings (initial 3-part black plate sliced at 26.88 g, 46m 11s; published STLs move the Dual-Wedge Coupler onto the 4-part Green plate for high visual contrast during assembly while staying 100% hidden when closed).
- **Model dimensions**: Exact 3.00 in (76.20 mm) sphere diameter, 73.2 mm closed height with a 29.6 mm flat desk resting pad (10 rigid interlocking parts across 4 plates: Black 2, White 2, Green 4, Yellow 2).
- **Outcome & Refinements**: Physically verified flush helical-wedge clamping, completely sealed thick Green-3 crown top, button-keyed coupler retention, and smooth 60° twist-open/close container action. Published STLs incorporate the high-contrast Green Dual-Wedge Opener Coupler placement and a widened 45° front keyhole V-flare (`0.44 mm` clearance through the full `0° → 90°` button quarter-turn).

### Model 6: Inland ESP32-WROOM-32E Snap-Fit Case (`examples/esp32-case/`)

Successfully printed in two colors (two separate plates, no AMS, zero supports) using the exact binary STLs committed in [`examples/esp32-case/esp32_case_top.stl`](./examples/esp32-case/esp32_case_top.stl) and [`examples/esp32-case/esp32_case_bottom.stl`](./examples/esp32-case/esp32_case_bottom.stl):

- **Printer**: Bambu Lab A1 mini (180 × 180 × 180 mm build volume) · Textured PEI plate
- **Nozzle**: 0.4 mm Standard
- **Filament**: Generic PLA in White (Top Lid) and Blue (Bottom Tray), two single-color plates, no AMS
- **Slicer**: Bambu Studio (`0.20mm Standard @BBL A1M`, 4 wall loops, 20% Gyroid infill, Supports disabled, Auto brim with none generated)
  - **White Top Lid** (`esp32_case_top.stl`): **6.21 g** (2.08 m), **18m 59s** print (**25m 54s** total, 72 layers)
  - **Blue Bottom Tray** (`esp32_case_bottom.stl`): **13.31 g** (4.46 m), **29m 13s** print (**36m 12s** total, 77 layers)
  - **Total**: **19.52 g** (6.54 m), **48m 12s** print (**1h 02m 06s** total), estimated material cost **$0.39**
- **Model dimensions**: Bottom Tray `62.0 × 37.4 × 15.4 mm` · Top Lid `62.0 × 37.4 × 14.4 mm` · Assembled `62.0 × 37.4 × 19.8 mm` (4 × 11.2 mm cantilever snap arms, dual beveled `8.4 × 7.0 mm` / `10.4 × 9.0 mm` EN & Boot gaps, `15.4 × 8.6 mm` Micro-USB relief opening, `9.6 mm` lower 38-pin chamber)
- **Outcome & Known Limitations**: Both parts printed cleanly without supports and assembled with the board; accepted by the Owner as official V1. Known limitation: the snap-fit lid closes slightly loosely rather than tightly clamping (accepted as-is for V1; snap retention can be tightened in a future revision if desired).

## Print Safety Checklist

- Check that the build plate is clean and clear before starting a print.
- Confirm the correct filament and 0.4 mm nozzle profile in Bambu Studio.
- Preview the sliced layers before sending any job to the physical printer.
- Supervise the first layer and never touch the hot nozzle or heated bed during printing.
