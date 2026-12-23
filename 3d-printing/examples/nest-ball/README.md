# 3-Inch (76.2 mm) Openable 4-Color Pokémon Nest Ball

A kid-friendly, glue-free, support-free, no-AMS 4-color 3D-printable **Pokémon Nest Ball** treasure container engineered in parametric Python CadQuery and physically printed & verified on a **Bambu Lab A1 mini** (0.4 mm nozzle, PLA).

> **Status**: `Printed ✓` — physically printed across all four PLA colors on a Bambu Lab A1 mini and verified for flush zero-glue helical-wedge locking, solid crown sealing, and smooth 60° twist-open/close operation.

---

## Multi-Angle CAD / STL Reference & Assembly Renders

All images below are rendered deterministically from the exact parametric CAD solids and exported binary STL plates using [`render_cad.py`](./render_cad.py):

![Assembled 3/4, Front, and 60° Twist-Open Container Views](renders/render_hero_open.png)
![4-Step Zero-Glue Assembly Guide with High-Contrast Green Inner Coupler](renders/render_assembly_steps.png)
![Exploded 4-Color Zero-Glue Assembly and Four Single-Color Print Plates](renders/render_exploded_plates.png)

---

## Design Highlights

1. **Exact 3.00-Inch (76.20 mm) Nest Ball Proportions**:
   - True `R = 38.10 mm` (`3.000 in` / `76.20 mm` sphere diameter) with an `8.0 mm` recessed black equator groove (`Ø 73.60 mm`), proud `Ø 20.0 mm` circular black button bezel, and `Ø 12.6 mm` concentric-grooved white center button.
   - Subtle `Ø 29.6 mm` flat bottom resting pad on the White Bottom Dome (`73.2 mm` closed height) so the ball sits steadily on a desk or shelf without rolling away.
2. **4 Single-Color Plates — Zero AMS, Zero Supports, Zero Glue**:
   - **Plate 1 — Black PLA** (`nest_ball_black_plate.stl`, 2 parts, `104.8 × 72.4 × 36.2 mm`, ~20.6 g est.): Black Equator Core (recessed equator + `44.3°` hollow inner clamping dome + top bayonet neck) and Black Button Bezel (printed face-down for a crisp circular profile).
   - **Plate 2 — White PLA** (`nest_ball_white_plate.stl`, 2 parts, `98.2 × 75.8 × 31.1 mm`, **34.16 g** verified): Unbroken hollow White Bottom Dome (printed equator-down for `0°` outer overhang and `45°` internal conical vault) and rigid 90° quarter-turn White Center Button.
   - **Plate 3 — Green PLA** (`nest_ball_green_plate.stl`, 4 parts, `156.7 × 146.9 × 12.0 mm`, ~31.3 g est.): Green-1 Lower Rim, Green-2 Middle Band, Thick-Sealed Helical-Wedge Green-3 Top Crown Cap (`2.60–5.55 mm` solid+infill crown above the internal bridge), and **Green Dual-Wedge Opener Coupler** (printed in green for unmistakable visual contrast inside the Black Equator Core during assembly, 100% hidden when closed).
   - **Plate 4 — Yellow PLA** (`nest_ball_yellow_plate.stl`, 2 parts, `148.7 × 73.5 × 6.2 mm`, **6.99 g** verified): Yellow-1 Lower Nest Stripe and Yellow-2 Upper Nest Stripe with self-centering `0.7 mm` alignment lips.
3. **Rigid Mechanical Helical-Wedge Twist-Locks & Everyday Opener**:
   - Zero flexible snap tabs that could delaminate across Z layer lines — every joint uses sturdy rigid PLA bayonet locks (`0.20–0.35 mm` radial clearances) with helical wedge ramps that pull mating faces flush together against hard rotational stops.
   - Twist the assembled top dome **60° counterclockwise** (viewed from above) against the unbroken White Bottom Dome to open the hollow treasure container (`~54 mm` wide × `~55 mm` tall interior).

---

## Deliverables in This Folder

| File | Description |
|---|---|
| [`nest_ball.py`](./nest_ball.py) | Editable parametric CadQuery source for all 4 single-color print plates and the 10-part assembly |
| [`nest_ball_black_plate.stl`](./nest_ball_black_plate.stl) | Plate 1 — Black PLA (2 parts: Equator Core & Front Button Bezel), flat on `Z = 0` |
| [`nest_ball_white_plate.stl`](./nest_ball_white_plate.stl) | Plate 2 — White PLA (2 parts: Hollow Bottom Dome & Quarter-Turn Center Button), flat on `Z = 0` |
| [`nest_ball_green_plate.stl`](./nest_ball_green_plate.stl) | Plate 3 — Green PLA (4 parts: Lower Rim, Middle Band, Thick-Sealed Crown Cap, Dual-Wedge Coupler), flat on `Z = 0` |
| [`nest_ball_yellow_plate.stl`](./nest_ball_yellow_plate.stl) | Plate 4 — Yellow PLA (2 parts: Lower & Upper Nest Stripes), flat on `Z = 0` |
| [`nest_ball_assembly.stl`](./nest_ball_assembly.stl) | 10-part assembled reference mesh resting on `Z = 0` |
| [`render_cad.py`](./render_cad.py) | Deterministic Z-buffered STL renderer reproducing the verification & assembly renders under [`renders/`](./renders/) |
| [`index.html`](./index.html) | Portfolio showcase page with interactive `stl-viewer.js` preview & downloads (`Printed ✓`) |

---

## Mechanical Tolerances & Clearances (0.4 mm Nozzle PLA)

| Joint / Interface | Nominal Geometry | Clearance | Lock Mechanism |
|---|---|---|---|
| **Opener Bayonet** (`White Dome ↔ Green Coupler`) | 3 helical wedge lugs × `24°`, `R = 30.00 → 31.95 mm` | `0.20 mm` radial / `0.38 → 0.02 mm` cam ramp | `1.75 mm` radial catch + helical wedge clamp + hard stop |
| **Equator Coupler Lock** (`Black Equator ↔ Green Coupler`) | 3 helical wedge lugs × `24°`, `43.6°` ramp | `0.20 mm` radial / `0.35 → 0.02 mm` cam ramp | `1.75 mm` radial catch + helical clamp + 45° V-flare button key slot |
| **Top Crown Clamp** (`Black Core Dome ↔ Green-3 Crown`) | 3 helical wedge lugs × `46°`, `R = 12.85 mm`, `2.60–5.55 mm` crown | `0.25 mm` radial / `0.60 → 0.02 mm` cam ramp | `1.50 mm` radial catch + helical clamp pulls all 4 stripes tight |
| **Stripe Stacking Lips** (`Green-1 / Yellow-1 / Green-2 / Yellow-2 / Green-3`) | `0.70 mm` chamfered concentric spigot lips | `0.25 mm` radial / `0.20 mm` axial | Self-centered & clamped tight by Green-3 Crown Cap |
| **Front Button T-Key** (`White Button ↔ Black Bezel, Core & Green Coupler`) | `Ø 5.20 mm` stem, `7.60 × 3.20 mm` ears (`41.6°` ramp) | `0.30 mm` radial / `0.44 mm` twist sweep | Rigid 90° quarter-turn lock captures Bezel, Button & Green Coupler |
| **Bezel Twist Clearance** (`Black Bezel ↔ White Dome & Green-1`) | Proud `Ø 20.0 mm` circular rim at `Y ≤ -38.50 mm` | `0.40 mm` outside `R = 38.10 mm` sphere | Unbroken domes; `0.000 mm³` collision through full `60°` twist |

---

## Verified Physical Print & Bambu Studio Settings (A1 mini, No AMS)

- **Printer & Plate**: Bambu Lab A1 mini (`180 × 180 × 180 mm`) · Textured PEI plate
- **Nozzle**: `0.4 mm` Standard
- **Filament**: Generic PLA in **White**, **Black**, **Green**, and **Yellow** (one single-color plate per spool; zero AMS)
- **Process Profile**: `0.20mm Standard @BBL A1M` · `4` wall loops · `20% Gyroid` infill · `5` top shell layers · `3` bottom shell layers
- **Supports & Brim**: **Supports disabled** on all plates · `Brim type: Auto`
- **Verified Bambu Studio Slicer Data**:
  - **White Plate** (`nest_ball_white_plate.stl`, 2 parts): **`34.16 g`** (`11.27 m`), **`57m 3s`** print (`1h 5m` total)
  - **Yellow Plate** (`nest_ball_yellow_plate.stl`, 2 parts): **`6.99 g`** (`2.34 m`), **`13m 40s`** print (`20m 5s` total)
  - **Green Upgrade Reprint** (Thick-Sealed Green-3 Crown Cap + Green Dual-Wedge Opener Coupler printed together): **`16.32 g`** (`5.47 m`), **`31m 43s`** print (`38m 30s` total)
  - **Black Core + Bezel & Green-1/2 Rings**: Printed at the same `0.20 mm / 4 walls / 20% Gyroid` settings (initial 3-part black plate sliced at `26.88 g`, `46m 11s`; updated 2-part black plate ~`20.6 g` est. and 4-part green plate ~`31.3 g` est. after officially migrating the Dual-Wedge Coupler to the Green plate).
- **Physical Verification Outcome & Final Polish**:
  - Confirmed zero-glue mechanical assembly, completely sealed Green-3 dome top, flush zero-wobble helical-wedge clamping between the upper assembly and White Bottom Dome, and smooth 60° twist-open/close operation.
  - Based on hands-on assembly feedback, the published STLs officially include the **Dual-Wedge Opener Coupler on the Green plate** (for crisp green-vs-black alignment visibility during assembly, invisible when closed) and widen the coupler's 45° front keyhole V-flare to give `0.44 mm` clearance throughout the full `0° → 90°` button quarter-turn (verified by automated CAD rotation sweep tests).

---

## 4-Step Zero-Glue Assembly Instructions

1. **Lock the Green Dual-Wedge Coupler First**: Flip the **Black Equator Core** upside-down, drop the **Green Opener Coupler** in with its notched/sloped end facing down (flat lugs facing up), and twist the coupler **60° clockwise** (looking into the bottom pocket) until it clamps tight against the internal stop with its front notch lined up behind the button slot.
2. **Install & Lock the Front Button**: Place the **Black Button Bezel** into the keyed front pocket on the **Black Equator Core**, push the **White Center Button** horizontally all the way through, and rotate the button's rear T-tail **90°** from inside the core so its ears lock vertically behind the retaining wall and drop into the green coupler's front slot (preventing the coupler from slipping during opening/closing).
3. **Stack & Clamp the Top Dome**: Turn the **Black Equator Core** right-side up and slide **Green-1 → Yellow-1 → Green-2 → Yellow-2** straight down over the cone (each ring self-centers on the one below). Place the **Thick-Sealed Green-3 Crown Cap** on top and twist **60° clockwise** (viewed from above) until it stops, clamping all four stripe rings securely with zero glue.
4. **Open & Close Anytime**: Drop the assembled top lid straight into the **White Bottom Dome**'s three open slots (~5 mm seating drop) and twist **60° clockwise** (viewed from above) until the helical wedges clamp flush against the stops with the button centered. Twist **60° counterclockwise** and lift anytime to open your hollow treasure container!
