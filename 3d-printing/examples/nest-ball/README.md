# 3-Inch (76.2 mm) Openable 4-Color Pokémon Nest Ball

A kid-friendly, glue-free, support-free, no-AMS 4-color 3D-printable **Pokémon Nest Ball** treasure container engineered in parametric Python CadQuery for the **Bambu Lab A1 mini** (0.4 mm nozzle, PLA).

> **Status**: `Ready to Print` (Stages 1 & 2 CAD/STL automated validation passed; awaiting physical print and fit verification before enabling `stl-viewer.js` and `Printed ✓` status).

---

## Multi-Angle CAD / STL Reference Renders

All images below are rendered deterministically from the exact parametric CAD solids and exported binary STL plates using [`render_cad.py`](./render_cad.py):

![Assembled 3/4, Front, and 60° Twist-Open Container Views](renders/render_hero_open.png)
![Exploded 4-Color Zero-Glue Assembly and Four Single-Color Print Plates](renders/render_exploded_plates.png)

---

## Design Highlights

1. **Exact 3.00-Inch (76.20 mm) Nest Ball Proportions**:
   - True `R = 38.10 mm` (`3.000 in` / `76.20 mm` sphere diameter) with an `8.0 mm` recessed black equator groove (`Ø 73.60 mm`), proud `Ø 20.0 mm` circular black button bezel, and `Ø 12.6 mm` concentric-grooved white center button.
   - Subtle `Ø 29.6 mm` flat bottom resting pad on the White Bottom Dome (`73.2 mm` closed height) so the ball sits steadily on a desk or shelf without rolling away.
2. **4 Single-Color Plates — Zero AMS, Zero Supports, Zero Glue**:
   - **Plate 1 — Black PLA** (`nest_ball_black_plate.stl`, 3 parts, `147.2 × 93.0 × 36.2 mm`, ~28.5 g): Black Equator Core (recessed equator + `44.3°` hollow inner clamping dome + top bayonet neck), Dual-Wedge Opener Coupler (helical cam lugs + keyhole anti-rotation notch), and Black Button Bezel (printed face-down for a crisp circular profile).
   - **Plate 2 — White PLA** (`nest_ball_white_plate.stl`, 2 parts, `98.2 × 75.8 × 31.1 mm`, ~36.0 g): Unbroken hollow White Bottom Dome (printed equator-down for `0°` outer overhang and `45°` internal conical vault) and rigid 90° quarter-turn White Center Button.
   - **Plate 3 — Green PLA** (`nest_ball_green_plate.stl`, 3 parts, `156.7 × 128.4 × 11.8 mm`, ~23.4 g): Green-1 Lower Rim, Green-2 Middle Band, and Thick-Sealed Helical-Wedge Green-3 Top Crown Cap (`2.60–5.55 mm` solid+infill crown above the internal bridge, twisting onto the Black Core Dome bayonet to clamp all top stripes tightly in axial compression).
   - **Plate 4 — Yellow PLA** (`nest_ball_yellow_plate.stl`, 2 parts, `148.7 × 73.5 × 6.2 mm`, ~7.1 g): Yellow-1 Lower Nest Stripe and Yellow-2 Upper Nest Stripe with self-centering `0.7 mm` alignment lips.
3. **Rigid Mechanical Twist-Locks & Everyday Opener**:
   - Zero flexible snap tabs that could delaminate across Z layer lines — every joint uses sturdy rigid PLA bayonet locks (`0.25–0.35 mm` radial and axial clearances) with positive internal rotation stops.
   - Twist the assembled top dome **60° counterclockwise** against the unbroken White Bottom Dome to open the hollow treasure container (`~54 mm` wide × `~55 mm` tall interior).

---

## Deliverables in This Folder

| File | Description |
|---|---|
| [`nest_ball.py`](./nest_ball.py) | Editable parametric CadQuery source for all 4 single-color print plates and the 10-part assembly |
| [`nest_ball_black_plate.stl`](./nest_ball_black_plate.stl) | Plate 1 — Black PLA (Equator Core, Opener Coupler, Front Button Bezel), flat on `Z = 0` |
| [`nest_ball_white_plate.stl`](./nest_ball_white_plate.stl) | Plate 2 — White PLA (Hollow Bottom Dome & Quarter-Turn Center Button), flat on `Z = 0` |
| [`nest_ball_green_plate.stl`](./nest_ball_green_plate.stl) | Plate 3 — Green PLA (Lower Rim, Middle Band, Top Crown Cap), flat on `Z = 0` |
| [`nest_ball_yellow_plate.stl`](./nest_ball_yellow_plate.stl) | Plate 4 — Yellow PLA (Lower & Upper Nest Stripes), flat on `Z = 0` |
| [`nest_ball_assembly.stl`](./nest_ball_assembly.stl) | 10-part assembled reference mesh resting on `Z = 0` |
| [`render_cad.py`](./render_cad.py) | Deterministic Z-buffered STL renderer reproducing the verification renders under [`renders/`](./renders/) |
| [`index.html`](./index.html) | Portfolio showcase page (`Ready to Print` status) |

---

## Mechanical Tolerances & Clearances (0.4 mm Nozzle PLA)

| Joint / Interface | Nominal Geometry | Clearance | Lock Mechanism |
|---|---|---|---|
| **Opener Bayonet** (`White Dome ↔ Opener Coupler`) | 3 helical wedge lugs × `24°`, `R = 30.00 → 31.95 mm` | `0.20 mm` radial / `0.38 → 0.02 mm` cam ramp | `1.75 mm` radial catch + helical wedge clamp + hard stop |
| **Equator Coupler Lock** (`Black Equator ↔ Opener Coupler`) | 3 helical wedge lugs × `24°`, `43.6°` ramp | `0.20 mm` radial / `0.35 → 0.02 mm` cam ramp | `1.75 mm` radial catch + helical clamp + `4.2 mm` button-keyed slot |
| **Top Crown Clamp** (`Black Core Dome ↔ Green-3 Crown`) | 3 helical wedge lugs × `46°`, `R = 12.85 mm`, `2.60–5.55 mm` crown | `0.25 mm` radial / `0.60 → 0.02 mm` cam ramp | `1.50 mm` radial catch + helical clamp pulls all 4 stripes tight |
| **Stripe Stacking Lips** (`Green-1 / Yellow-1 / Green-2 / Yellow-2 / Green-3`) | `0.70 mm` chamfered concentric spigot lips | `0.25 mm` radial / `0.20 mm` axial | Self-centered & clamped tight by Green-3 Crown Cap |
| **Front Button T-Key** (`White Button ↔ Black Bezel & Equator Core`) | `Ø 5.20 mm` stem, `7.60 × 3.20 mm` ears (`41.6°` ramp) | `0.30 mm` radial / `0.30 mm` axial | Rigid 90° quarter-turn lock captures Bezel + Button |
| **Bezel Twist Clearance** (`Black Bezel ↔ White Dome & Green-1`) | Proud `Ø 20.0 mm` circular rim at `Y ≤ -38.50 mm` | `0.40 mm` outside `R = 38.10 mm` sphere | Unbroken domes; `0.000 mm³` collision through full `60°` twist |

---

## Recommended Bambu Studio Print Settings (A1 mini, No AMS)

- **Printer**: Bambu Lab A1 mini (`180 × 180 × 180 mm`) · Textured PEI plate
- **Nozzle**: `0.4 mm`
- **Filament**: Standard PLA in **Black**, **White**, **Green**, and **Yellow** (~92 g total across 4 plates)
- **Layer height**: `0.16 mm` Optimal (recommended for super-smooth spherical curves) or `0.20 mm` Standard
- **Wall loops & infill**: `3–4` wall loops · `15–20%` Gyroid infill
- **Supports**: **Disabled** on all 4 plates (every outer spherical wall prints at `0°` overhang; internal vaults and ramps are `≤ 45°`)
- **Brim**: Not required for rings/domes; optional small outer brim if desired for the small White Center Button

---

## Zero-Glue Assembly Instructions

1. **Lock the Opener Coupler First**: Hold the **Black Equator Core** upside-down, insert the **Black Opener Coupler** (shorter flat-lug end pointing out), and twist the coupler **60° clockwise** (as seen looking into the bottom pocket) until it hits the internal stop and its front clearance notch lines up behind the button slot.
2. **Install & Lock the Front Button**: Place the **Black Button Bezel** into the keyed front pocket on the **Black Equator Core**, push the **White Center Button** horizontally through the keyhole slot, and rotate the button **90°** so its rear ears lock vertically behind the retaining wall. The locked button stem also sits inside the coupler's front notch so the coupler stays keyed in place.
3. **Stack & Clamp the Top Dome**: Slide **Green-1**, **Yellow-1**, **Green-2**, and **Yellow-2** straight down over the Black Equator Core cone (each ring self-centers on the one below). Place **Green-3 (Top Crown Cap)** on top and twist **60° clockwise** (viewed from above) until it hits the stop, clamping all four stripe rings securely with zero glue.
4. **Open & Close**: Align the assembled top lid onto the **White Bottom Dome** (rotated 60° counterclockwise from center) and twist **60° clockwise** (viewed from above) until the stop aligns the front button dead center. Twist **60° counterclockwise** and lift to open the hollow treasure container!
