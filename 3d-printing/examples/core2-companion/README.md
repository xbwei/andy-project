# LBSocial Core2 Desktop Companion — V1

A simple, cute, functional two-part desktop enclosure for the **M5Stack Core2 for AWS (`K010-AWS`)**, engineered in parametric Python CadQuery for the **Bambu Lab A1 mini** using rigid PLA in two colors with zero extra hardware, zero flexible snap-fits, no supports, and no AMS required.

> **Status**: `Printed ✓` (Official V1 — V3 concept-faithful form). Both parts were sliced in Bambu Studio, printed support-free in two colors on the Bambu Lab A1 mini (no AMS), and physically assembled with the M5Stack Core2. Accepted by the Owner as official V1 with no further CAD/STL changes. See [Verified Physical Print & Bambu Studio Slicer Data](#verified-physical-print--bambu-studio-slicer-data) and [Known Limitations & Verification Scope](#known-limitations--verification-scope) below.

---

## Multi-Angle CAD / STL Reference Renders

All images below are rendered deterministically from the exact exported binary STL files (`core2_companion_blue_head.stl`, `core2_companion_white_base.stl`) paired with a reproducible procedural M5Stack Core2 for AWS reference model (interactive 3D STL inspection and downloads are available on [`index.html`](./index.html)):

![Front 3/4 Views with USB-C Clearance](renders/render_hero_3quarter.png)
![Front, Open Back, and Rear-Top Port B/C Access](renders/render_front_back.png)
![Side Interface Windows and Discreet Underside Cavity](renders/render_sides_bottom.png)
![Exploded Assembly and Print Orientations](renders/render_exploded_print.png)

---

## Design Highlights (Official V1 / V3 Form)

1. **Symmetric Pillowy Blue Robot Helmet (`68.00 × 67.96 × 26.80 mm`, `18.85 g` Bambu Studio PLA Basic Blue 10601)**:
   - Generous symmetric **`R = 12.5 mm` corners** on all four corners + plush **`R = 7.0 mm` rounded front edge** terminating tangentially into a 45° print-bed bevel + soft **`R = 3.2 mm` rounded rear perimeter**.
   - **Stepped non-contacting front bezel**: inner `51.80 mm` (`R = 3.3 mm`) relief maintains a `0.65 mm` air gap in front of Core2's `51.02 mm` glass (CAD-verified zero contact even at worst-case `±0.30 mm` XY shift), while the outer visual lip softly frames `50.80 mm` (`R = 3.5 mm`) to hide Core2's orange front rim and keep the entire LCD and A/B/C touch circles exposed.
   - **Cohesive enclosed side windows**: `46.6 mm` pill openings (`R = 6.5 mm` front arcs, `3.5 mm` 45° print-safe rear corner chamfers, `0.8 mm` softened outer edge) backed by continuous `3.15 mm` rear rails.
2. **Complete Unbroken White Trapezoid Body (`58.00 × 44.30 × 26.53 mm`, `12.44 g` Bambu Studio PLA Basic Jade White 10100)**:
   - **Zero front cutout**: smooth, continuous, softly tapered white body (`47.6 mm` neck tucked `0.9 mm` into the helmet bottom curve → `58.0 × 44.3 mm` desk footprint, `13°` upward viewing tilt, `31.29 g` total sliced PLA).
   - **Discreet bottom/rear service access**:
     - **Microphone**: `2.64 × 39.6 mm` (`~104 mm²`) direct forward acoustic throat hidden cleanly inside the overhanging blue chin shadow (`Z = 18.90..21.54 mm`).
     - **microSD & Reset**: spacious `39.6 × 25.7 mm` open underside cavity + discreet `30 × 9 mm` 45° low rear service arch (keeping a continuous solid `8.5 mm` upper rear white body wall and low-profile `3.5 mm` integrated rear collar stops with zero tall protruding claws).

---

## Deliverables in This Folder

| File | Description |
|---|---|
| [`core2_companion.py`](./core2_companion.py) | Editable parametric CadQuery CAD source for both printable parts and the assembled 3D pose |
| [`core2_companion_blue_head.stl`](./core2_companion_blue_head.stl) | Part 1 — Blue Rounded Helmet (Bambu PLA Basic Blue 10601), print orientation flat on `Z = 0` (`Printed ✓`) |
| [`core2_companion_white_base.stl`](./core2_companion_white_base.stl) | Part 2 — White Complete Body (Bambu PLA Basic Jade White 10100), print orientation flat on `Z = 0` (`Printed ✓`) |
| [`core2_companion_assembly.stl`](./core2_companion_assembly.stl) | Complete 2-part 3D assembled model (13° upward tilt pose, desk at `Z = 0`) |
| [`render_cad.py`](./render_cad.py) | Deterministic Z-buffered STL renderer reproducing all 4 render plates under [`renders/`](./renders/) |
| [`index.html`](./index.html) | Interactive 3D STL showcase (`stl-viewer.js`), STL download links, verified print log, and CAD renders (`Printed ✓`) |

---

## Hardware Reference & Verification

Modeled against the official M5Stack `K010-AWS` documentation (`https://docs.m5stack.com/en/core/Core2_For_AWS`), official M5Stack `Core2_For_AWS.stl` mechanical CAD (`m5stack/M5_Hardware`), official dimension diagram (`K010-AWS-V13_Core2_For_AWS_v1.3_Dimension_Diagram.pdf`), and physical device measurements:

- **Outer body**: `54.0 × 54.0 × 23.5 mm` (`23.75 mm` including four `0.25 mm` rear rubber feet), `R = 5.0 mm` outer XY corners, `R = 1.0 mm` front edge fillet.
- **Front glass bezel**: `51.02 × 51.02 mm` (`R = 3.5 mm`) black capacitive touch glass inside a `1.49 mm` orange plastic rim.
- **Mass**: ~70 g (including internal AWS bottom battery).

---

## Assembly Tolerances & Interface Clearances

### Mechanical Fits & Tolerances (Rigid PLA, Zero Flex)

| Interface | Nominal Dimension | Clearance | Design Rationale |
|---|---|---|---|
| Core2 XY pocket (`Blue Helmet`) | `54.60 × 54.60 mm` (`R = 5.30 mm`) | `0.30 mm` / side | Tool-free slide-in from open back; prevents binding across PLA shrinkage |
| Stepped front bezel (`inner / outer`) | `51.80 mm` relief / `50.80 mm` visual lip | `0.65 mm` air gap in front of glass; `≥ 0.09 mm` worst-case XY shift | Prevents front bezel pressure on the `51.02 mm` capacitive glass while concealing Core2's orange front rim |
| Core2 depth clearance | `Z_dev ∈ [-0.35, +23.75]` (`24.10 mm`) | `0.25 mm` front, `0.10 mm` past back pads | Accommodates `23.75 mm` pad-to-glass thickness (see Known Limitations for observed front-to-back play) |
| Paired 45° dovetail (`Helmet ↔ Body`) | `47.60 mm` neck, `2.0 mm` flare/side | `0.20 mm` perp. flank (`0.28 mm` horiz.), `0.25 mm` top | Downhill 13° sliding lock; seats under gravity |
| Low-profile rear collar stops | `Z_dev = -0.50 mm`, `|X| ∈ [17.5, 25.8]`, `Y_dev ∈ [-27.3, -23.8]` | `0.15 mm` to Helmet, `0.50 mm` to Core2 backplate | Limits rearward travel while clearing Pogo pins, LEGO, Technic, M3 nut, and screws |

### Interface Access Matrix (CAD / STL Keep-Out Verification: `0.000 mm³` Collision)

> **Verification note**: All rows below reflect automated **CAD / STL geometric keep-out verification** (`0.000 mm³` collision in `test_core2_companion.py`). Individual port, button, acoustic, and touch ergonomics have not been separately logged as physically tested.

| Region / Port | Core2 Exact Location (Device Coords) | Enclosure Opening | CAD / STL Keep-Out Coverage |
|---|---|---|---|
| **Front screen & A/B/C buttons** | `±25.51 mm` glass (`Z = 23.5`) | Stepped `51.80 / 50.80 mm` bezel + `0.7 mm` front bevel | Full screen and A/B/C capacitive circles unobstructed in CAD; zero glass contact |
| **USB-C (Left `-X`)** | `Y ∈ [-4.5, +4.5]`, `Z ∈ [13.7, 17.0]` | Enclosed left window `Y ∈ [-23.3, +23.3]`, `Z ∈ [2.8, 21.5]` | Clears modeled `15 × 8.5 mm` plug housing, finger pinch, and cable bend (`> 8 mm` clear of rear rail) |
| **Port A (Red Grove, Left `-X`)** | `Y ∈ [-19.1, -8.9]`, `Z ∈ [11.8, 17.0]` | Same `46.6 mm` left window | Clears modeled HY2.0-4P Grove plug and release-latch keep-out |
| **Power button & LED (Left `-X`)** | `Y ∈ [+9.4, +16.6]`, `Z ∈ [10.4, 20.0]` | Same `46.6 mm` left window | Clears modeled fingertip press corridor |
| **Speaker grille (Right `+X`)** | `Y ∈ [-7.6, +17.4]`, `Z ∈ [13.0, 18.0]` | Symmetric `46.6 mm` right window | Clears all 22 grille holes in CAD |
| **RGB LED bars (Left & Right)** | `Y ∈ [-19.73, +19.73]`, `Z ∈ [3.55, 8.0]` | Both `46.6 mm` side windows | Clears all 10 SK6812 side LED positions |
| **Port B & C (Top `+Y`)** | `X ∈ [-14.1, -3.9]` & `[+3.9, +14.1]`, `Z ∈ [1.5, 6.5]` | Top-rear cutout `X ∈ [-18.5, +18.5]`, `Z ∈ [-0.35, +11.0]` | Clears modeled Grove plugs + latch keep-out while keeping the rounded blue helmet crown clean |
| **microSD slot (Bottom `-Y`)** | `X ∈ [-12.9, -0.3]`, `Z ∈ [13.5, 17.6]` | `39.6 × 25.7 mm` open underside service cavity | Clears modeled `16 mm` microSD pull-out sweep with `> 12 mm` clearance above desk |
| **PDM Microphone (Bottom `-Y`)** | `X ∈ [+5.0, +8.0]`, `Z ∈ [10.0, 16.7]` | `2.64 × 39.6 mm` (`~104 mm²`) shadow-line front throat + open underside cavity | Clears direct forward acoustic corridor beneath the blue chin |
| **Reset button (Bottom `-Y`)** | `X ∈ [+10.9, +18.9]`, `Z ∈ [12.9, 19.5]` | Open underside cavity (`9.0 × 9.6 mm` vertical finger corridor) + `30 × 9 mm` low rear arch | Clears modeled fingertip corridor from underside and rear arch |
| **Open Back (`-Z`)** | Full `54 × 54 mm` backplate | >92% open (`X ∈ [-23.2, +23.2]` clear above `Y = -23.0`) | Clears 2×2 LEGO studs, 6 Technic holes, brass M3 nut, 4 Pogo pins, and all 4 corner screws |

---

## CAD-Derived Stability Analysis (Analytical Prediction, Not Physically Measured)

- **Assembled footprint**: `58.0 × 44.3 mm` desk base (`68.0 × 44.3 × 87.9 mm` overall assembled size).
- **Predicted center of gravity** (70 g Core2 + CAD-derived PLA mass): `(0.0, -5.2, 48.0) mm` — centered inside the `58.0 × 44.3 mm` base.
- **Predicted static anti-tip angles**: Forward **22.5°**, Backward **25.5°**, Left/Right **30.5°**.
- **Predicted touch-tap resistance** (at 35° downward tap angle): **2.83 N** (~289 gf) at touch buttons A/B/C and **0.91 N** (~93 gf) at screen center.

---

## Verified Physical Print & Bambu Studio Slicer Data

Both parts were sliced in **Bambu Studio** and printed on a **Bambu Lab A1 mini** on **two separate single-color plates** (no AMS, no supports):

| Setting / Verified Metric | Part 1: Blue Rounded Helmet (`core2_companion_blue_head.stl`) | Part 2: White Complete Body (`core2_companion_white_base.stl`) |
|---|---|---|
| **Filament** | Bambu PLA Basic Blue (`10601`) | Bambu PLA Basic Jade White (`10100`) |
| **Print orientation** | Flat on front face (`Z = 0`, already oriented) | Flat on desk bottom (`Z = 0`, already oriented) |
| **Bounding box** | `68.00 × 67.96 × 26.80 mm` | `58.00 × 44.30 × 26.53 mm` |
| **Nozzle & layer height** | 0.4 mm nozzle · `0.20 mm` layer height | 0.4 mm nozzle · `0.20 mm` layer height |
| **Wall loops & infill** | `4` wall loops · `20%` Gyroid infill | `4` wall loops · `20%` Gyroid infill |
| **Supports / AMS** | **Disabled** (zero supports) · **No AMS** | **Disabled** (zero supports) · **No AMS** |
| **Actual Bambu Studio filament** | **18.85 g** | **12.44 g** |
| **Actual Bambu Studio print time** | **43m 52s** | **31m 53s** |

- **Total actual filament**: **31.29 g** PLA Basic across both plates.
- **Total sliced print time**: **1h 15m 45s** (`43m 52s` + `31m 53s`).
- **Estimated material cost**: **$0.50** (Bambu Studio estimate).
- **Verified print & assembly outcome**: Both parts printed cleanly without supports or AMS and assembled together with the M5Stack Core2 for AWS; accepted by the Owner as official V1.

---

## Tool-Free Assembly & Disassembly

1. **Insert Core2 into Blue Helmet**: Holding the Blue Helmet off the base (with USB-C unplugged), slide the M5Stack Core2 for AWS straight forward through the open back until its orange front rim seats gently against the inner front stop.
2. **Seat Blue Helmet onto White Body**: Align the Blue Helmet's bottom dovetail grooves with the front lead-in tips of the White Body's sloped rails and slide **downhill (front → back)** until both the Blue Helmet and Core2 seat against the low-profile white rear collar stops.
3. **Connect USB-C & Operate**: Plug USB-C into the left enclosed side window for desktop operation.
4. **Remove Core2**: Unplug USB-C, slide the Blue Helmet uphill (back → front) off the White Body rails, and slide Core2 straight out the open back.

---

## Known Limitations & Verification Scope

### Known Physical Limitations (Accepted for Official V1)

- **Core2 front-to-back play & rear retention**: During physical assembly, the M5Stack Core2 exhibits some front-to-back play/looseness inside the enclosure, and the rear retention geometry still has room for optimization in a future revision (e.g., tighter depth seating or an improved rear retention feature). The Owner has reviewed and accepted this behavior for official V1; no CAD/STL modification or reprint is requested.

### Verification Boundary (What Was vs. Was Not Physically Tested)

- **Physically verified**: Dual-color support-free printing on the Bambu Lab A1 mini using the exact committed binary STLs (`core2_companion_blue_head.stl` and `core2_companion_white_base.stl`) with the Bambu Studio settings recorded above, two-part assembly with the M5Stack Core2 for AWS, and acceptance as official V1 (including the noted front-to-back play).
- **CAD / STL-verified only (not separately logged as physically tested)**: Long-term USB-C plug/cable bend clearance, Port A/B/C Grove plug insertion, Power/Reset button tactile feel, microSD ejection comfort, PDM microphone voice pickup quality, speaker acoustic output, capacitive touch feel, desk traction on smooth surfaces, and physical anti-tip force measurements.
