# Inland ESP32-WROOM-32E (38-Pin) Two-Piece Snap-Fit Case

A sleek, support-free, two-piece snap-fit protective enclosure for the **Inland ESP32-WROOM-32E (38-pin DevKit)** with downward-pointing male pin headers, written parametrically in Python with CadQuery for the **Bambu Lab A1 mini** (0.4 mm nozzle, PLA).

> **Status:** `Printed ✓` — Physically printed in two PLA colors (White Top Lid + Blue Bottom Tray, 19.52 g total) on a Bambu Lab A1 mini with zero supports and no AMS, and accepted by the Owner as official V1.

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

## Verified Physical Print Log (Bambu Lab A1 mini)

- **Printer & Build Plate:** Bambu Lab A1 mini (180 × 180 × 180 mm) · Textured PEI plate
- **Nozzle & Filament:** 0.4 mm Standard nozzle · Generic PLA (White Top Lid + Blue Bottom Tray, two single-color plates, no AMS)
- **Slicer:** Bambu Studio (`0.20mm Standard @BBL A1M`, 4 wall loops, 20% Gyroid infill, Supports disabled, Auto brim with none generated)
  - **White Top Lid** (`esp32_case_top.stl`): **6.21 g** (2.08 m), **18m 59s** print (**25m 54s** total, 72 layers, 14.40 mm)
  - **Blue Bottom Tray** (`esp32_case_bottom.stl`): **13.31 g** (4.46 m), **29m 13s** print (**36m 12s** total, 77 layers, 15.40 mm)
  - **Combined Total:** **19.52 g** (6.54 m), **48m 12s** print (**1h 02m 06s** total), estimated material cost **$0.39**
- **Outcome & Known Limitations (V1 Accepted):** Both parts printed cleanly without supports and assemble with the board; the snap-fit lid closes slightly loosely rather than tightly clamping. Accepted as usable V1 without geometry changes (tighter snap barb engagement can be tuned in a future revision if desired).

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
