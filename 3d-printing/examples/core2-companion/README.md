# LBSocial Core2 Desktop Companion — V1 (V2 Product Form)

A simple, cute, functional, two-part desktop enclosure for the **M5Stack Core2 for AWS (`K010-AWS`)**, engineered in parametric Python CadQuery for the **Bambu Lab A1 mini** using rigid PLA in two colors with zero extra hardware and zero flexible snap-fits.

> **Status**: Ready to Print (Stage 3 — awaiting Product Design & Simplicity re-review, independent Codex review, and Owner approval prior to physical printing). All dimensions, clearances, stability margins, and mass estimates below are **CAD / STL mesh-derived predictions**; real slicer output and physical fit checks remain pending Stage 4.

---

## Multi-Angle CAD / STL Renders (V2 Product Form)

All images below are rendered deterministically from the actual exported binary STL files (`core2_companion_blue_head.stl`, `core2_companion_white_base.stl`) paired with a reproducible procedural M5Stack Core2 for AWS reference model:

![Front 3/4 Views with USB-C Clearance](renders/render_hero_3quarter.png)
![Front, Open Back, and Rear-Top Port B/C Access](renders/render_front_back.png)
![Side Interface Windows and Under-Chin Bottom Access](renders/render_sides_bottom.png)
![Exploded Assembly and Print Orientations](renders/render_exploded_print.png)

---

## V2 Form Refinements (Addressing PR #19 Product Design Review)

1. **Coherent Robot-Helmet Head Silhouette**: Upgraded from the V1 `66 mm` square `R = 7 mm` bezel to a **`68.0 × 68.0 × 26.6 mm` helmet profile** with large **`R = 18.0 mm` dome top corners**, compact **`R = 8.0 mm` jaw corners**, soft **`R = 6.0 mm` rounded front perimeter** terminating tangentially into a 45° print-bed bevel, and **`R = 2.0 mm` rounded rear perimeter**.
2. **Enclosed Side Windows (Cohesive Side Profile)**: Replaced V1's open C-brackets with **enclosed side windows** (`46.6 mm` tall, `R = 6.5 mm` front corners, `3.5 mm` 45° print-safe rear corner chamfers, `0.8 mm` softened outer edge) backed by continuous `3.15 mm` rear rails so the helmet reads as one unified piece from front, 3/4, and side angles while preserving full USB-C, Port A, Power, Speaker, and RGB LED access.
3. **Fuller, Narrower-Waist Integrated White Body**: Sculpted a **rear-closed flared-foot body** tapering quickly from the unchanged **`62.0 × 46.0 mm` stability footprint** to a **`50.8–52.6 mm` visible waist** under the `68.0 mm` helmet head (clear big-head / small-body hierarchy). Replaced V1's see-through arch with a **front-open scooped under-chin pocket** (`41.0 mm` wide, `R = 6.0 mm` rear concave scoop) that retains full `15 mm` microSD pull-out, direct Microphone pickup, and Reset fingertip access.

---

## Deliverables in This Folder

| File | Description |
|---|---|
| [`core2_companion.py`](./core2_companion.py) | Editable parametric CadQuery CAD source for both printable parts and the assembled 3D pose |
| [`core2_companion_blue_head.stl`](./core2_companion_blue_head.stl) | Part 1 — Blue Helmet Head (Bambu PLA Basic Blue 10601), print orientation flat on `Z = 0` |
| [`core2_companion_white_base.stl`](./core2_companion_white_base.stl) | Part 2 — White Integrated Body (Bambu PLA Basic Jade White 10100), print orientation flat on `Z = 0` |
| [`core2_companion_assembly.stl`](./core2_companion_assembly.stl) | Complete 2-part 3D assembled model (15° upward tilt pose, desk at `Z = 0`) |
| [`render_cad.py`](./render_cad.py) | Deterministic Z-buffered STL renderer reproducing all 4 render plates under [`renders/`](./renders/) |
| [`index.html`](./index.html) | Portfolio showcase page (Stage 3 Ready-to-Print status) |

---

## Hardware Reference & Verification

Dimensions and port positions were verified against the official M5Stack `K010-AWS` documentation (`https://docs.m5stack.com/en/core/Core2_For_AWS`), official M5Stack `Core2_For_AWS.stl` mechanical CAD (`m5stack/M5_Hardware`), official dimension diagram (`K010-AWS-V13_Core2_For_AWS_v1.3_Dimension_Diagram.pdf`), and physical device measurements:

- **Outer body**: `54.0 × 54.0 × 23.5 mm` (`23.75 mm` including four `0.25 mm` rear rubber feet), `R = 5.0 mm` outer XY corners, `R = 1.0 mm` front edge fillet.
- **Front glass bezel**: `51.02 × 51.02 mm` (`R = 3.5 mm`) black capacitive touch glass recessed inside a `1.49 mm` per-side orange plastic rim.
- **Mass**: ~70 g (including internal AWS bottom battery).

---

## Assembly Tolerances & Interface Clearances

### Mechanical Fits & Tolerances (Rigid PLA, Zero Flex — Preserved from V1 Baseline)

| Interface | Nominal Dimension | Clearance | Design Rationale |
|---|---|---|---|
| Core2 XY pocket (`Blue Head`) | `54.60 × 54.60 mm` (`R = 5.30 mm`) | `0.30 mm` / side | Effortless zero-force slide-in from the open back; prevents binding across PLA shrinkage |
| Core2 front glass opening | `51.80 × 51.80 mm` (`R = 3.30 mm`) | `0.39 mm` nom / `≥ 0.09 mm` worst-case shift | Touches only the `1.49 mm` orange plastic rim; zero pressure on the `51.02 mm` capacitive glass |
| Core2 depth clearance | `Z_dev ∈ [-0.35, +23.75]` (`24.10 mm`) | `0.25 mm` front, `0.10 mm` past back pads | Cleanly accommodates `23.75 mm` pad-to-glass thickness without stressing Core2 |
| Paired 45° dovetail (`Head ↔ Base`) | `50.80 mm` neck, `2.0 mm` flare/side | `0.20 mm` perp. flank (`0.28 mm` horiz.), `0.25 mm` top | Crisp wobble-free sliding lock on Bambu Lab A1 mini; downhill 15° slide tightens under gravity & screen taps |
| Rear end-stop & Core2 corner backstops | `Z_dev = -0.50 mm`, `|X| ∈ [23.5, 27.4]`, `Y_dev ∈ [-27.3, -21.0]` | `0.15 mm` to Head, `0.50 mm` to Core2 backplate | Stops Core2 from sliding backward during touch taps while leaving >92% of the back open |

### Interface Access Matrix (All Verified with 0.000 mm³ Keep-Out Collision)

| Region / Port | Core2 Exact Location (Device Coords) | Enclosure Opening | Verified Real-World Access |
|---|---|---|---|
| **Front screen & A/B/C buttons** | `±25.51 mm` glass (`Z = 23.5`) | `51.80 × 51.80 mm` (`R = 3.3 mm`) + `0.6 mm` front bevel | Full screen and A/B/C capacitive circles exposed; zero glass pressure |
| **USB-C (Left `-X`)** | `Y ∈ [-4.5, +4.5]`, `Z ∈ [13.7, 17.0]` | Enclosed left window `Y ∈ [-23.3, +23.3]`, `Z ∈ [2.8, 21.5]` | Clears chunky `15 × 8.5 mm` plug housings, finger pinch, and cable bend (`> 8 mm` clear of rear rail) |
| **Port A (Red Grove, Left `-X`)** | `Y ∈ [-19.1, -8.9]`, `Z ∈ [11.8, 17.0]` | Same `46.6 mm` left window | Full HY2.0-4P Grove plug and release-latch finger space |
| **Power button & LED (Left `-X`)** | `Y ∈ [+9.4, +16.6]`, `Z ∈ [10.4, 20.0]` | Same `46.6 mm` left window | Direct fingertip access for click and 6 s long-press |
| **Speaker grille (Right `+X`)** | `Y ∈ [-7.6, +17.4]`, `Z ∈ [13.0, 18.0]` | Symmetric `46.6 mm` right window | 100% unobstructed acoustic radiation across all 22 grille holes |
| **RGB LED bars (Left & Right)** | `Y ∈ [-19.73, +19.73]`, `Z ∈ [3.55, 8.0]` | Both `46.6 mm` side windows | All 10 SK6812 side LEDs shine unobstructed (`0.75 mm` clear of rear rail) |
| **Port B & C (Top `+Y`)** | `X ∈ [-14.1, -3.9]` & `[+3.9, +14.1]`, `Z ∈ [1.5, 6.5]` | Top-rear cutout `X ∈ [-18.5, +18.5]`, `Z ∈ [-0.35, +11.0]` | Full Grove plug + latch access while keeping the smooth domed blue forehead clean |
| **microSD slot (Bottom `-Y`)** | `X ∈ [-12.9, -0.3]`, `Z ∈ [13.5, 17.6]` | `41 mm` wide × `20 mm` tall front-open scooped pocket | Full `15 mm` microSD card ejects cleanly with `> 5 mm` clearance above the `6.5 mm` floor |
| **PDM Microphone (Bottom `-Y`)** | `X ∈ [+5.0, +8.0]`, `Z ∈ [10.0, 16.7]` | Same open front under-chin pocket with `R = 6 mm` rear scoop | Direct unobstructed forward acoustic path toward the user |
| **Reset button (Bottom `-Y`)** | `X ∈ [+10.9, +18.9]`, `Z ∈ [12.9, 19.5]` | Same front under-chin pocket | Direct fingertip press from front without lifting the head |
| **Open Back (`-Z`)** | Full `54 × 54 mm` backplate | >92% open (`X ∈ [-23.5, +23.5]` clear top-to-bottom) | Preserves 2×2 LEGO studs, 6 Technic holes, brass M3 nut, 4 Pogo pins, 4 corner screws, and cooling |

---

## CAD-Derived Stability Analysis (70 g Core2 + ~39.9 g PLA Est.)

- **Assembled footprint**: `62.0 × 46.0 mm` desk base (`68.0 × 47.2 × 88.2 mm` overall assembled size).
- **Center of gravity**: `(0.0, -3.2, 44.8) mm` — centered cleanly inside the `62 × 46 mm` base.
- **Static anti-tip angles**: Forward **24.1°**, Backward **28.6°**, Left/Right **34.0°**.
- **Touch-tap resistance** (at natural 35° downward tap angle): **4.14 N** (~422 gf) at touch buttons A/B/C and **1.09 N** (~111 gf) at screen center (~3.6×–7× above typical 0.15–0.30 N capacitive touch force).

---

## Recommended Print Settings (Bambu Lab A1 mini — CAD Estimates, Un-Sliced)

Print the two colors on **two separate build plates** (no AMS required):

| Setting | Part 1: Blue Helmet Head (`core2_companion_blue_head.stl`) | Part 2: White Body (`core2_companion_white_base.stl`) |
|---|---|---|
| **Filament** | Bambu PLA Basic Blue (`10601`) | Bambu PLA Basic Jade White (`10100`) |
| **Print orientation** | Flat on front face (`Z = 0`, already oriented) | Flat on desk bottom (`Z = 0`, already oriented) |
| **Bounding box** | `68.0 × 68.0 × 26.6 mm` | `62.0 × 46.0 × 28.05 mm` |
| **Nozzle & layer height** | 0.4 mm nozzle · 0.20 mm Standard | 0.4 mm nozzle · 0.20 mm Standard |
| **Wall loops & infill** | 4 wall loops · 20% Gyroid | 4 wall loops · 20% Gyroid |
| **Supports / Overhangs** | **Zero curved overhangs > 45°**; two straight `39.6 mm` horizontal rear-rail bridges at `Z = 23.45 mm` (designed for support-free PLA bridging with 100% part fan; optional build-plate-only support under bridge if desired) | **Disabled** (max overhang `46.2°` bed chamfer; functional dovetail `43.1°`, rear stop `15.0°`) |
| **Brim** | Not required (flat `64 × 64 mm` front face with 45° bed bevel) | Not required (flat `60.4 × 44.4 mm` desk base with 0.8 mm chamfer) |
| **CAD mass estimate** | ~20.4 g (slicer-style shell + 20% infill model; confirm in Bambu Studio) | ~19.6 g (slicer-style shell + 20% infill model; confirm in Bambu Studio) |
| **Rough print time estimate** | ~45–55 min (un-sliced estimate; confirm in Bambu Studio) | ~45–55 min (un-sliced estimate; confirm in Bambu Studio) |

**Total CAD-estimated filament**: **~39.9 g PLA** across both single-color plates (exact sliced gram/time figures to be recorded in Bambu Studio during Stage 4).

---

## Tool-Free Assembly & Disassembly

1. **Insert Core2 into Blue Head**: Holding the Blue Head off the base (with USB-C unplugged), slide the M5Stack Core2 for AWS straight forward through the open back until its orange front rim seats gently against the inner front bezel.
2. **Seat Blue Head onto White Base**: Align the Blue Head's bottom dovetail grooves with the front lead-in tips of the White Base's sloped rails and slide **downhill (front → back)** until both the Blue Head and Core2 seat cleanly against the white rear corner stops.
3. **Connect USB-C & Operate**: Plug USB-C into the left enclosed window for continuous desktop power/data.
4. **Remove Core2**: Unplug USB-C, slide the Blue Head uphill (back → front) off the White Base rails, and slide Core2 straight out the open back.

---

## Known Limitations & Items Requiring Physical Verification (Stage 4)

- **Side-window horizontal bridges (`39.6 mm`)**: The enclosed helmet side windows eliminate curved overhangs via 45° rear corner chamfers, leaving two straight `39.6 mm` horizontal bridges at `Z = 23.45 mm` on the Blue Head. Preview bridging in Bambu Studio and verify clean underside surface on the A1 mini (enable optional build-plate-only support under the bridge if slight droop appears).
- **Dovetail slip friction**: Nominal perpendicular flank clearance is `0.20 mm` (`DOVETAIL_FLANK_CLEARANCE_MM`). Verify smooth hand sliding and zero wobble on the actual A1 mini print in Bambu PLA Basic Blue & Jade White.
- **Core2 shell tolerance & foam pads**: Verify smooth fit on the physical Core2 unit (`54.0 × 54.0 × 23.75 mm` with pads) inside the `54.60 × 54.60 mm` pocket without rubbing the orange finish or rubber pads.
- **Bottom-pocket finger comfort**: Verify one-handed Reset pressing and microSD push-to-eject finger pinch comfort inside the `41 × 20 mm` front-open scooped pocket.
- **Desk traction**: Smooth PLA on glossy desks may slide slightly during heavy side USB-C plugging; optional thin adhesive silicone dots (not required) can be added underneath after physical testing.
