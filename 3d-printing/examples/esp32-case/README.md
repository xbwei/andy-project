# Inland ESP32-WROOM-32E (38-Pin) Two-Piece Snap-Fit Case

A sleek, support-free, two-piece snap-fit protective enclosure for the **Inland ESP32-WROOM-32E (38-pin DevKit)** with downward-pointing male pin headers, written parametrically in Python with CadQuery for the **Bambu Lab A1 mini** (0.4 mm nozzle, PLA).

> **Status:** `Ready to Print` — CAD geometry, interference/clearance checks, snap retention, and non-repairing exported STL validations pass. Physical print and hardware fit verification will move this model to `Printed ✓` and enable the interactive 3D web viewer.

## Key Features

- **Two-Piece Tool-Free Snap-Fit:** Clicks shut cleanly using four 11.2 mm low-strain (`0.79%` peak bending strain) cantilever snap arms with 45° outward-ramped barbs engaging four side catch windows — zero screws, zero glue, zero supports, and easy to unclip later.
- **Generous Beveled Button Gaps (`EN` & `Boot`):** Dual `8.4 × 7.0 mm` rounded through-openings with wide `1.0 mm` 45° finger-funnel bevels (`10.4 × 9.0 mm` outer opening) positioned directly above the `EN` and `Boot` tactile switches for comfortable bare-finger or stylus presses.
- **Full 38-Pin Protection:** Recessed `9.6 mm` lower pin chamber (`1.0 mm` safety gap under `8.6 mm` downward pins) shields all 38 sharp header pins while the PCB rests securely on two pin-free central longitudinal rails (`> 3.1 mm` clear of both header rows) with generous `0.60 mm/side` lateral clearance for slightly splayed pins.
- **Micro-USB & Antenna Protection:** Generous `15.4 × 8.6 mm` split front opening (including a `1.0 mm` upper lid relief bay giving `4.1 mm` clearance above the USB centerline) accommodates chunky white Micro-USB plug housings, while rear corner backstops absorb plug-in force on the blue carrier PCB corners without touching the overhanging black WROOM-32E Wi-Fi antenna.
- **Status LED & Airflow:** Dedicated red power LED peek window (`4.6 × 3.2 mm`) plus four cooling vent slots (`2.4 × 18.0 mm`) over the CP2102 bridge, AMS1117 voltage regulator, and RF shield.
- **Single-Plate or Two-Color Printing:** Print both parts together on one plate (`esp32_case_plate.stl`, ~19.8 g PLA) or print the Bottom Tray (`esp32_case_bottom.stl`) and Top Lid (`esp32_case_top.stl`) separately in two PLA colors with no AMS.

## Engineering Dimensions & Clearances

| Feature | Dimension / Clearance | Notes |
| --- | --- | --- |
| Assembled Exterior | `62.0 × 37.4 × 19.8 mm` | `R3.6 mm` corners, `0.8 mm` 45° top & bottom bevels |
| Bottom Tray (`esp32_case_bottom.stl`) | `62.0 × 37.4 × 15.4 mm` | Prints flat on `Z = 0`, `~13.5 g` PLA |
| Top Lid (`esp32_case_top.stl`) | `62.0 × 37.4 × 14.4 mm` | Prints upside-down on `Z = 0`, `~6.3 g` PLA |
| Combined Print Plate (`esp32_case_plate.stl`) | `62.0 × 84.8 × 15.4 mm` | Both parts flat on `Z = 0`, `~19.8 g` PLA total |
| Wall / Floor / Roof Thickness | `2.0 mm` | `5 × 0.4 mm` nozzle passes / `10 × 0.20 mm` layers |
| PCB Pocket & Side Guide Ribs | `54.5 × 28.0 mm` nominal | `0.60 mm/side` lateral clearance (`29.2 mm` slot), `0.90 mm` axial play |
| Lower Pin Chamber Clearance | `9.60 mm` internal height | `1.00 mm` air gap below `8.60 mm` downward headers |
| EN & Boot Button Gaps | `8.4 × 7.0 mm` (`10.4 × 9.0 mm` beveled) | Centered `4.8 mm` behind USB PCB edge, `Y = ±8.8 mm`, `1.0 mm` 45° finger funnel |
| Micro-USB Port Opening | `15.4 × 8.6 mm` | Split U-notches + `1.0 mm` upper lid relief bay (`4.1 mm` above USB center, zero bridges) |
| Snap-Fit Latch Mechanism | `4 × (8.0 × 1.2 × 11.2 mm)` | `0.55 mm` hook overlap, `0.25 mm` sliding clearance, `0.79%` peak PLA strain |

## Recommended Bambu Studio Settings (Target: Bambu Lab A1 mini)

- **Nozzle:** 0.4 mm
- **Material:** PLA (1 color via `esp32_case_plate.stl`, or 2 colors via `esp32_case_bottom.stl` + `esp32_case_top.stl`)
- **Layer height:** `0.20 mm` Standard
- **Wall loops:** `4`–`5` (renders the 2.0 mm walls and 1.2 mm snap arms completely solid)
- **Infill:** `20%` Gyroid
- **Supports:** **Disabled** (all overhangs are ≤ 45°; side snap catch windows bridge `8.8 mm` cleanly)
- **Brim:** None required (large flat `Z = 0` footprints with `0.8 mm` anti-elephant's-foot bevels)

## Verification Commands

```bash
# Stage 1 — Verify CadQuery geometry
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt \
  python 3d-printing/examples/esp32-case/esp32_case.py --check

# Stage 1 & 2 — Run ESP32 case unit tests
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt \
  python -m unittest 3d-printing/tests/test_esp32_case.py -v

# Stage 2 — Validate all 4 binary STL files with model-specific profiles
uv run --python 3.11 --with-requirements 3d-printing/requirements.txt \
  python 3d-printing/utils/stl_validation.py \
  3d-printing/examples/esp32-case/esp32_case_bottom.stl \
  3d-printing/examples/esp32-case/esp32_case_top.stl \
  3d-printing/examples/esp32-case/esp32_case_plate.stl \
  3d-printing/examples/esp32-case/esp32_case_assembly.stl \
  --profile auto
```
