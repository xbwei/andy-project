# Inland ESP32-WROOM-32E (38-Pin) Two-Piece Snap-Fit Case

A sleek, support-free, two-piece snap-fit protective enclosure for the **Inland ESP32-WROOM-32E (38-pin DevKit)** with downward-pointing male pin headers, written parametrically in Python with CadQuery for the **Bambu Lab A1 mini** (0.4 mm nozzle, PLA).

> **Status:** `Ready to Print` — CAD geometry, interference/clearance checks, snap retention, and non-repairing exported STL validations pass. Physical print and hardware fit verification will move this model to `Printed ✓` and enable the interactive 3D web viewer.

## Key Features

- **Two-Piece Tool-Free Snap-Fit:** Clicks shut cleanly using four 11.0 mm low-strain (`0.82%` peak bending strain) cantilever snap arms with 45° outward-ramped barbs engaging four side catch windows — zero screws, zero glue, zero supports, and easy to unclip later.
- **Precision Button Gaps (`EN` & `Boot`):** Dual beveled `7.6 × 6.4 mm` rounded top-lid openings positioned directly above the `EN` and `Boot` tactile switches for comfortable fingertip or stylus presses.
- **Full 38-Pin Protection:** Recessed `9.4 mm` lower pin chamber protects all 38 sharp downward header pins from bending or shorting while the PCB rests securely on two pin-free central longitudinal rails (`> 3.1 mm` clear of both header rows).
- **Micro-USB & Antenna Protection:** Generous `15.0 × 7.6 mm` front split U-notch accommodates chunky Micro-USB plug housings, while rear corner backstops absorb plug-in force on the blue carrier PCB corners without touching the overhanging black WROOM-32E Wi-Fi antenna.
- **Status LED & Airflow:** Dedicated red power LED peek window (`5.2 × 3.2 mm`) plus four cooling vent slots (`2.4 × 18.0 mm`) over the CP2102 bridge, AMS1117 voltage regulator, and RF shield.
- **Single-Plate or Two-Color Printing:** Print both parts together on one plate (`esp32_case_plate.stl`, ~20 g PLA) or print the Bottom Tray (`esp32_case_bottom.stl`) and Top Lid (`esp32_case_top.stl`) separately in two PLA colors with no AMS.

## Engineering Dimensions & Clearances

| Feature | Dimension / Clearance | Notes |
| --- | --- | --- |
| Assembled Exterior | `62.0 × 37.2 × 19.6 mm` | `R3.6 mm` corners, `0.8 mm` 45° top & bottom bevels |
| Bottom Tray (`esp32_case_bottom.stl`) | `62.0 × 37.2 × 15.2 mm` | Prints flat on `Z = 0`, `~13.4 g` PLA |
| Top Lid (`esp32_case_top.stl`) | `62.0 × 37.2 × 14.2 mm` | Prints upside-down on `Z = 0`, `~6.3 g` PLA |
| Combined Print Plate (`esp32_case_plate.stl`) | `62.0 × 84.4 × 15.2 mm` | Both parts flat on `Z = 0`, `~19.7 g` PLA total |
| Wall / Floor / Roof Thickness | `2.0 mm` | `5 × 0.4 mm` nozzle passes / `10 × 0.20 mm` layers |
| PCB Pocket & Side Guide Ribs | `54.5 × 28.0 mm` nominal | `0.45 mm` side clearance, `0.85 mm` axial play |
| Lower Pin Chamber Clearance | `9.40 mm` internal height | `0.80 mm` air gap below `8.60 mm` downward headers |
| EN & Boot Button Gaps | `7.6 × 6.4 mm` (`R2.2 mm`) | Centered `5.0 mm` behind USB PCB edge, `Y = ±8.8 mm`, `0.5 mm` top bevel |
| Micro-USB Port Opening | `15.0 × 7.6 mm` | Open-top split U-notches on both parts (zero bridges) |
| Snap-Fit Latch Mechanism | `4 × (8.0 × 1.2 × 11.0 mm)` | `0.55 mm` hook overlap, `0.82%` peak PLA strain, 45° ramps |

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
