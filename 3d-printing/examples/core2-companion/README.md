# LBSocial Core2 Desktop Companion — V1 (V3 Concept-Faithful Form)

A simple, cute, functional two-part desktop enclosure for the **M5Stack Core2 for AWS (`K010-AWS`)**, engineered in parametric Python CadQuery for the **Bambu Lab A1 mini** using rigid PLA in two colors with zero extra hardware, zero flexible snap-fits, and zero AMS required.

> **Status**: Ready to Print (Stage 3 — awaiting final Product Design & Simplicity review, independent Codex review, and Owner approval prior to physical printing). All dimensions, clearances, stability margins, and mass estimates below are **CAD / exported-STL mesh-derived predictions**; real slicer output and physical fit checks remain deferred to Stage 4.

---

## Multi-Angle CAD / STL Renders (V3 Concept-Faithful Form)

All images below are rendered deterministically from the actual exported binary STL files (`core2_companion_blue_head.stl`, `core2_companion_white_base.stl`) paired with a reproducible procedural M5Stack Core2 for AWS reference model:

![Front 3/4 Views with USB-C Clearance](renders/render_hero_3quarter.png)
![Front, Open Back, and Rear-Top Port B/C Access](renders/render_front_back.png)
![Side Interface Windows and Discreet Underside Cavity](renders/render_sides_bottom.png)
![Exploded Assembly and Print Orientations](renders/render_exploded_print.png)

---

## V3 Form Highlights (Concept-Faithful Alignment)

1. **Symmetric Pillowy Blue Robot Helmet (`68.0 × 68.0 × 26.8 mm`, ~20.7 g CAD PLA est.)**:
   - Generous symmetric **`R = 12.5 mm` corners** on all four corners + plush **`R = 7.0 mm` rounded front edge** terminating tangentially into a 45° print-bed bevel + soft **`R = 3.2 mm` rounded rear perimeter**.
   - **Stepped non-contacting front bezel**: inner `51.80 mm` (`R = 3.3 mm`) relief maintains a `0.65 mm` air gap in front of Core2's `51.02 mm` glass (zero pressure even at worst-case `±0.30 mm` shift), while the outer visual lip softly frames `50.80 mm` (`R = 3.5 mm`) to hide Core2's orange front rim and keep the entire LCD and A/B/C touch circles unobstructed.
   - **Cohesive enclosed side windows**: `46.6 mm` pill openings (`R = 6.5 mm` front arcs, `3.5 mm` 45° print-safe rear corner chamfers, `0.8 mm` softened outer edge) backed by continuous `3.15 mm` rear rails.
2. **Complete Unbroken White Trapezoid Body (`58.0 × 44.3 × 26.5 mm`, ~14.2 g CAD PLA est.)**:
   - **Zero front cutout**: smooth, continuous, softly tapered white body (`47.6 mm` neck tucked `0.9 mm` into the helmet bottom curve → `58.0 × 44.3 mm` desk footprint, `13°` upward viewing tilt, ~34.9 g total CAD PLA estimate).
   - **Discreet bottom/rear service access**:
     - **Microphone**: `2.64 × 39.6 mm` (`~104 mm²`) direct forward acoustic throat hidden cleanly inside the overhanging blue chin shadow (`Z = 18.90..21.54 mm`).
     - **microSD & Reset**: spacious `39.6 × 25.7 mm` open underside cavity + discreet `30 × 9 mm` 45° low rear service arch (keeping a continuous solid `8.5 mm` upper rear white body wall and low-profile `3.5 mm` integrated rear collar stops with zero tall protruding claws).

---

## Deliverables in This Folder

| File | Description |
|---|---|
| [`core2_companion.py`](./core2_companion.py) | Editable parametric CadQuery CAD source for both printable parts and the assembled 3D pose |
| [`core2_companion_blue_head.stl`](./core2_companion_blue_head.stl) | Part 1 — Blue Rounded Helmet (Bambu PLA Basic Blue 10601), print orientation flat on `Z = 0` |
| [`core2_companion_white_base.stl`](./core2_companion_white_base.stl) | Part 2 — White Complete Body (Bambu PLA Basic Jade White 10100), print orientation flat on `Z = 0` |
| [`core2_companion_assembly.stl`](./core2_companion_assembly.stl) | Complete 2-part 3D assembled model (13° upward tilt pose, desk at `Z = 0`) |
| [`render_cad.py`](./render_cad.py) | Deterministic Z-buffered STL renderer reproducing all 4 render plates under [`renders/`](./renders/) |
| [`index.html`](./index.html) | Portfolio showcase page (Stage 3 Ready-to-Print status) |

---

## Hardware Reference & Verification

Verified against the official M5Stack `K010-AWS` documentation (`https://docs.m5stack.com/en/core/Core2_For_AWS`), official M5Stack `Core2_For_AWS.stl` mechanical CAD (`m5stack/M5_Hardware`), official dimension diagram (`K010-AWS-V13_Core2_For_AWS_v1.3_Dimension_Diagram.pdf`), and physical device measurements:

- **Outer body**: `54.0 × 54.0 × 23.5 mm` (`23.75 mm` including four `0.25 mm` rear rubber feet), `R = 5.0 mm` outer XY corners, `R = 1.0 mm` front edge fillet.
- **Front glass bezel**: `51.02 × 51.02 mm` (`R = 3.5 mm`) black capacitive touch glass inside a `1.49 mm` orange plastic rim.
- **Mass**: ~70 g (including internal AWS bottom battery).

---

## Assembly Tolerances & Interface Clearances

### Mechanical Fits & Tolerances (Rigid PLA, Zero Flex)

| Interface | Nominal Dimension | Clearance | Design Rationale |
|---|---|---|---|
| Core2 XY pocket (`Blue Helmet`) | `54.60 × 54.60 mm` (`R = 5.30 mm`) | `0.30 mm` / side | Effortless zero-force slide-in from open back; prevents binding across PLA shrinkage |
| Stepped front bezel (`inner / outer`) | `51.80 mm` relief / `50.80 mm` visual lip | `0.65 mm` air gap in front of glass; `≥ 0.09 mm` worst-case XY shift | Zero pressure on the `51.02 mm` capacitive glass while cleanly concealing Core2's orange front rim |
| Core2 depth clearance | `Z_dev ∈ [-0.35, +23.75]` (`24.10 mm`) | `0.25 mm` front, `0.10 mm` past back pads | Cleanly accommodates `23.75 mm` pad-to-glass thickness |
| Paired 45° dovetail (`Helmet ↔ Body`) | `47.60 mm` neck, `2.0 mm` flare/side | `0.20 mm` perp. flank (`0.28 mm` horiz.), `0.25 mm` top | Crisp wobble-free downhill 13° sliding lock; tightens under gravity & screen taps |
| Low-profile rear collar stops | `Z_dev = -0.50 mm`, `|X| ∈ [17.5, 25.8]`, `Y_dev ∈ [-27.3, -23.8]` | `0.15 mm` to Helmet, `0.50 mm` to Core2 backplate | Stops Core2 rearward push during touch taps while clearing Pogo pins, LEGO, Technic, M3 nut, and screws |

### Interface Access Matrix (All Verified with `0.000 mm³` Keep-Out Collision)

| Region / Port | Core2 Exact Location (Device Coords) | Enclosure Opening | Verified Real-World Access |
|---|---|---|---|
| **Front screen & A/B/C buttons** | `±25.51 mm` glass (`Z = 23.5`) | Stepped `51.80 / 50.80 mm` bezel + `0.7 mm` front bevel | Full screen and A/B/C capacitive circles exposed; zero glass pressure |
| **USB-C (Left `-X`)** | `Y ∈ [-4.5, +4.5]`, `Z ∈ [13.7, 17.0]` | Enclosed left window `Y ∈ [-23.3, +23.3]`, `Z ∈ [2.8, 21.5]` | Clears chunky `15 × 8.5 mm` plug housings, finger pinch, and cable bend (`> 8 mm` clear of rear rail) |
| **Port A (Red Grove, Left `-X`)** | `Y ∈ [-19.1, -8.9]`, `Z ∈ [11.8, 17.0]` | Same `46.6 mm` left window | Full HY2.0-4P Grove plug and release-latch finger space |
| **Power button & LED (Left `-X`)** | `Y ∈ [+9.4, +16.6]`, `Z ∈ [10.4, 20.0]` | Same `46.6 mm` left window | Direct fingertip access for click and 6 s long-press |
| **Speaker grille (Right `+X`)** | `Y ∈ [-7.6, +17.4]`, `Z ∈ [13.0, 18.0]` | Symmetric `46.6 mm` right window | 100% unobstructed acoustic radiation across all 22 grille holes |
| **RGB LED bars (Left & Right)** | `Y ∈ [-19.73, +19.73]`, `Z ∈ [3.55, 8.0]` | Both `46.6 mm` side windows | All 10 SK6812 side LEDs shine unobstructed |
| **Port B & C (Top `+Y`)** | `X ∈ [-14.1, -3.9]` & `[+3.9, +14.1]`, `Z ∈ [1.5, 6.5]` | Top-rear cutout `X ∈ [-18.5, +18.5]`, `Z ∈ [-0.35, +11.0]` | Full Grove plug + latch access while keeping the rounded blue helmet crown clean |
| **microSD slot (Bottom `-Y`)** | `X ∈ [-12.9, -0.3]`, `Z ∈ [13.5, 17.6]` | `39.6 × 25.7 mm` open underside service cavity | Full `16 mm` microSD pull-out sweep with `> 12 mm` clearance above desk |
| **PDM Microphone (Bottom `-Y`)** | `X ∈ [+5.0, +8.0]`, `Z ∈ [10.0, 16.7]` | `2.64 × 39.6 mm` (`~104 mm²`) shadow-line front throat + open underside cavity | Direct unobstructed forward acoustic path tucked invisibly beneath blue chin |
| **Reset button (Bottom `-Y`)** | `X ∈ [+10.9, +18.9]`, `Z ∈ [12.9, 19.5]` | Open underside cavity (`9.0 × 9.6 mm` vertical finger corridor) + `30 × 9 mm` low rear arch | Direct fingertip press from underside or rear arch without disassembly |
| **Open Back (`-Z`)** | Full `54 × 54 mm` backplate | >92% open (`X ∈ [-23.2, +23.2]` clear above `Y = -23.0`) | Preserves 2×2 LEGO studs, 6 Technic holes, brass M3 nut, 4 Pogo pins, all 4 corner screws, and cooling |

---

## CAD-Derived Stability Analysis (70 g Core2 + ~34.9 g PLA Est.)

- **Assembled footprint**: `58.0 × 44.3 mm` desk base (`68.0 × 44.3 × 87.9 mm` overall assembled size).
- **Center of gravity**: `(0.0, -5.2, 48.0) mm` — centered cleanly inside the `58.0 × 44.3 mm` base.
- **Static anti-tip angles**: Forward **22.5°**, Backward **25.5°**, Left/Right **30.5°**.
- **Touch-tap resistance** (at natural 35° downward tap angle): **2.83 N** (~289 gf) at touch buttons A/B/C and **0.91 N** (~93 gf) at screen center (3×–6× above typical 0.15–0.30 N capacitive touch force).

---

## Recommended Print Settings (Bambu Lab A1 mini — CAD Estimates, Un-Sliced)

Print the two colors on **two separate build plates** (no AMS required):

| Setting | Part 1: Blue Rounded Helmet (`core2_companion_blue_head.stl`) | Part 2: White Complete Body (`core2_companion_white_base.stl`) |
|---|---|---|
| **Filament** | Bambu PLA Basic Blue (`10601`) | Bambu PLA Basic Jade White (`10100`) |
| **Print orientation** | Flat on front face (`Z = 0`, already oriented) | Flat on desk bottom (`Z = 0`, already oriented) |
| **Bounding box** | `68.00 × 67.96 × 26.80 mm` | `58.00 × 44.30 × 26.53 mm` |
| **Nozzle & layer height** | 0.4 mm nozzle · 0.20 mm Standard | 0.4 mm nozzle · 0.20 mm Standard |
| **Wall loops & infill** | 4 wall loops · 20% Gyroid | 4 wall loops · 20% Gyroid |
| **Supports / Overhangs** | **Zero curved overhangs > 45°**; two straight `39.6 mm` horizontal rear-rail bridges at `Z = 23.65 mm` (45° corner chamfers for clean PLA bridging; optional build-plate-only support under bridge if desired) | **Zero curved overhangs > 45°** (functional dovetail `43.5°`, internal rear roof `45.0°`, collar stops `13.0°`); one small straight `22.0 mm` horizontal bridge at `Z = 9.0 mm` over the low rear service arch |
| **Brim** | Not required (flat front bezel with 45° bed bevel) | Not required (continuous flat `58 × 44.3 mm` perimeter foot with 0.8 mm chamfer) |
| **CAD mass estimate** | ~20.7 g (un-sliced CAD model; confirm in Bambu Studio) | ~14.2 g (un-sliced CAD model; confirm in Bambu Studio) |
| **Rough print time estimate** | ~45–55 min (un-sliced estimate; confirm in Bambu Studio) | ~35–45 min (un-sliced estimate; confirm in Bambu Studio) |

**Total CAD-estimated filament**: **~34.9 g PLA** across both single-color plates (exact sliced gram/time figures to be confirmed in Bambu Studio during Stage 4).

---

## Tool-Free Assembly & Disassembly

1. **Insert Core2 into Blue Helmet**: Holding the Blue Helmet off the base (with USB-C unplugged), slide the M5Stack Core2 for AWS straight forward through the open back until its orange front rim seats gently against the inner front stop.
2. **Seat Blue Helmet onto White Body**: Align the Blue Helmet's bottom dovetail grooves with the front lead-in tips of the White Body's sloped rails and slide **downhill (front → back)** until both the Blue Helmet and Core2 seat cleanly against the low-profile white rear collar stops.
3. **Connect USB-C & Operate**: Plug USB-C into the left enclosed side window for continuous desktop operation.
4. **Remove Core2**: Unplug USB-C, slide the Blue Helmet uphill (back → front) off the White Body rails, and slide Core2 straight out the open back.

---

## Known Limitations & Items Requiring Physical Verification (Stage 4)

- **Straight horizontal bridges (`39.6 mm` Blue Helmet side rails, `22.0 mm` White Body low rear arch)**: Preview bridging in Bambu Studio and verify underside finish on the A1 mini (optional build-plate-only support under the Blue Helmet bridge if slight droop appears).
- **Dovetail slip friction**: Nominal perpendicular flank clearance is `0.20 mm` (`DOVETAIL_FLANK_CLEARANCE_MM`). Verify smooth hand sliding and zero wobble on the actual A1 mini print in Bambu PLA Basic Blue & Jade White.
- **Core2 shell fit & stepped bezel**: Verify smooth insertion of the physical Core2 (`54.0 × 54.0 × 23.75 mm` with pads) into the `54.60 × 54.60 mm` pocket and confirm zero contact on the `51.02 mm` front glass.
- **Underside Reset / microSD comfort & shadow-line microphone pickup**: Verify comfortable fingertip Reset press and microSD ejection via the open underside cavity, voice pickup through the `2.64 × 39.6 mm` chin throat, and desk traction on smooth surfaces.
