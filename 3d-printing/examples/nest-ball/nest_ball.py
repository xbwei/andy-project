"""Openable 3-Inch (76.2 mm) 4-Color Pokemon Nest Ball (CadQuery parametric CAD).

A kid-friendly, glue-free, support-free, no-AMS 4-color 3D-printable Pokemon Nest Ball
container designed for the Bambu Lab A1 mini (0.4 mm nozzle, PLA):

- Exact 3.000 in (76.20 mm) outer sphere diameter with a subtle flat bottom resting pad
  so the ball sits stably on a desk without rolling away.
- Prints across 4 single-color plates (zero AMS, zero filament swaps per plate):
  1. Black plate (`nest_ball_black_plate.stl`, 2 parts):
     - Black Equator Core (recessed equator band + 44 deg hollow inner clamp dome + top bayonet)
     - Black Button Bezel (crisp circular front button ring printed flat on the bed)
  2. White plate (`nest_ball_white_plate.stl`, 2 parts):
     - White Bottom Dome (unbroken hollow treasure container with twist-open bayonet & flat desk pad)
     - White Center Button (concentric ring detail + rigid 90 deg quarter-turn T-key lock)
  3. Green plate (`nest_ball_green_plate.stl`, 4 parts):
     - Green-1 Lower Rim, Green-2 Middle Band, Thick-Sealed Helical-Wedge Green-3 Top Crown Cap
       (twists onto the Black Core Dome bayonet to clamp all top stripe rings tightly with zero glue)
     - Green Dual-Wedge Opener Coupler (double-ended helical bayonet skirt locked inside the Black
       Equator Core — printed in green for high visual contrast during assembly, 100% hidden when closed)
  4. Yellow plate (`nest_ball_yellow_plate.stl`, 2 parts):
     - Yellow-1 Lower Nest Stripe, Yellow-2 Upper Nest Stripe (iconic Pokemon Nest Ball
       yellow bands captured concentrically between the green tiers)
- Zero glue & zero fragile flex-snaps: every joint uses rigid mechanical bayonet twist-locks
  with generous 0.25-0.35 mm PLA clearances.
- Openable container ("opener"): twist the top assembly 60 deg counterclockwise against the
  White Bottom Dome to lift it open and store small treasures inside.

Target printer: Bambu Lab A1 mini (180 x 180 x 180 mm build volume)
Nozzle: 0.4 mm | Materials: PLA (Black, White, Green, Yellow), no AMS, no supports, no glue
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

# ---------------------------------------------------------------------------
# Global Dimensions & Printer Constants (mm)
# ---------------------------------------------------------------------------
BALL_DIAMETER_IN = 3.0
BALL_DIAMETER_MM = BALL_DIAMETER_IN * 25.4  # 76.20 mm exact
BALL_RADIUS_MM = BALL_DIAMETER_MM / 2.0  # 38.10 mm

# Subtle flat resting pad at bottom of White Dome so ball sits cleanly on a desk
BOTTOM_FLAT_Z_MM = -35.10  # Pad diameter = 2 * sqrt(38.1^2 - 35.1^2) = 29.64 mm
BOTTOM_CHAMFER_MM = 0.50
ASSEMBLED_HEIGHT_MM = BALL_RADIUS_MM - BOTTOM_FLAT_Z_MM  # 73.20 mm

# Black recessed equator band (iconic Poke Ball shadow line)
EQUATOR_HALF_H_MM = 4.00  # Z_ball in [-4.00, +4.00] -> 8.00 mm band
EQUATOR_RADIUS_MM = 36.80  # Recessed ~1.09 mm inside 37.89 mm sphere rim

# Top dome ring seams (Z_ball heights) — 2 crisp yellow Nest Ball stripes on green dome
Z_S0 = EQUATOR_HALF_H_MM  # +4.00 mm (Black Equator -> Green-1)
Z_S1 = 10.00  # Green-1 (6.0 mm) -> Yellow-1
Z_S2 = 15.50  # Yellow-1 (5.5 mm) -> Green-2
Z_S3 = 20.80  # Green-2 (5.3 mm) -> Yellow-2
Z_S4 = 26.30  # Yellow-2 (5.5 mm) -> Green-3 Crown Cap (11.8 mm)
Z_TOP = BALL_RADIUS_MM  # +38.10 mm

# Self-centering alignment spigot lips between stacked top rings
RING_LIP_HEIGHT_MM = 0.70
RING_POCKET_DEPTH_MM = 0.90
RING_LIP_RADIAL_CLEARANCE_MM = 0.25
RING_LIP_CHAMFER_MM = 0.30

# Bayonet twist-lock geometry (3-fold symmetry; front -Y = 270 deg stays wide open!)
BAYONET_ANGLES_DEG = (90.0, 210.0, 330.0)
BAYONET_MALE_ARC_DEG = 24.0
BAYONET_FEMALE_LUG_ARC_DEG = 46.0
BAYONET_STOP_ARC_DEG = 10.0
BAYONET_UNLOCK_ROT_DEG = 60.0  # Counterclockwise 60 deg (+Z) from above to unlock/open!

# Lower opener & equator coupler bayonets (White Bottom <-> Black Coupler <-> Black Equator)
LOWER_CHAN_R_MM = 32.80
LOWER_FLUG_IN_R_MM = 30.20
LOWER_SKIRT_OUT_R_MM = 29.85  # Base reference skirt radius (legacy constant kept for docs)
COUPLER_SKIRT_OUT_R_MM = 30.00  # Snug 0.20 mm radial clearance inside 30.20 mm female lugs!
LOWER_SKIRT_IN_R_MM = 27.20  # 2.80 mm sturdy wall
LOWER_MLUG_OUT_R_MM = 31.95  # dr = 1.95 mm; 0.85 mm channel clearance; 1.75 mm lock overlap; clears front pad at -32.35!
LOWER_FLUG_H_MM = 2.20
LOWER_AXIAL_CLEARANCE_MM = 0.35

# Bottom opener helical wedge lug (flat on Z_print = 0; top face ramps -6.58 -> -6.22 mm!)
LOWER_BOT_MLUG_H_MM = 2.80
COUPLER_Z_BOT_MM = -EQUATOR_HALF_H_MM - LOWER_FLUG_H_MM - LOWER_AXIAL_CLEARANCE_MM - LOWER_BOT_MLUG_H_MM  # -9.35 mm
WHITE_CHAN_BOT_Z_MM = COUPLER_Z_BOT_MM - 0.50  # -9.85 mm (0.50 mm bottom clearance)
COUPLER_BOT_WEDGE_Z_LEAD_MM = -6.58  # 0.38 mm easy entry below White Dome -6.20 mm catch ledge
COUPLER_BOT_WEDGE_Z_CLAMP_MM = -6.22  # 0.02 mm nominal -> dead-tight zero-rattle clamp on real PLA!

# Top coupler helical wedge lug (43.5 deg print-safe ramp; clamps tightly against Black Core -1.80 mm catch!)
LOWER_TOP_RAMP_Z0_MM = -EQUATOR_HALF_H_MM + LOWER_FLUG_H_MM + LOWER_AXIAL_CLEARANCE_MM  # -1.45 mm
LOWER_TOP_MLUG_Z0_MM = LOWER_TOP_RAMP_Z0_MM + (LOWER_MLUG_OUT_R_MM - LOWER_SKIRT_OUT_R_MM)  # +0.65 mm
LOWER_TOP_MLUG_Z1_MM = LOWER_TOP_MLUG_Z0_MM + 1.80  # +2.45 mm
COUPLER_Z_TOP_MM = LOWER_TOP_MLUG_Z1_MM + 0.20  # +2.65 mm
EQUATOR_POCKET_TOP_Z_MM = COUPLER_Z_TOP_MM + 0.35  # +3.00 mm (matches already-printed Black Equator Core!)
COUPLER_TOP_WEDGE_Z3020_LEAD_MM = -1.45  # 0.35 mm easy entry above Black Core -1.80 mm catch ledge
COUPLER_TOP_WEDGE_Z3020_CLAMP_MM = -1.78  # 0.02 mm nominal -> dead-tight zero-rattle clamp on real PLA!

# Black Core Dome hollow conical clamp column & top crown bayonet (locks Green-3!)
CORE_NECK_IN_R_MM = 10.20
CORE_NECK_OUT_R_MM = 12.60  # 2.40 mm sturdy neck wall
CORE_MLUG_OUT_R_MM = 14.35  # dr = 1.75 mm radial lug
CORE_CONE_Z0_MM = EQUATOR_POCKET_TOP_Z_MM  # +3.00 mm (unchanged for already-printed Black Core!)
CORE_CONE_IN_R0_MM = LOWER_CHAN_R_MM  # 32.80 mm
CORE_CONE_WALL_MM = 2.40  # Outer cone = inner cone + 2.40 mm

CROWN_FLUG_H_MM = 2.00  # Base entry catch height (Z_ball = 26.30 .. 28.30 mm)
CROWN_CHAN_R_MM = 14.70  # 0.35 mm radial clearance to 14.35 mm male lugs
CROWN_FLUG_IN_R_MM = 12.85  # Snug 0.25 mm clearance to 12.60 mm neck; 1.50 mm lock overlap!
CROWN_WEDGE_Z_LEAD_MM = Z_S4 + CROWN_FLUG_H_MM  # +28.30 mm (0.60 mm easy entry below 28.90 mm Black Core ramp)
CROWN_WEDGE_Z_CLAMP_MM = 28.88  # 0.02 mm nominal below 28.90 mm Black Core ramp -> clamps all 4 stripes tight!
CORE_TOP_RAMP_Z0_MM = Z_S4 + CROWN_FLUG_H_MM + 0.35  # +28.65 mm (unchanged on already-printed Black Core!)
CORE_TOP_MLUG_Z0_MM = CORE_TOP_RAMP_Z0_MM + (CORE_MLUG_OUT_R_MM - CORE_NECK_OUT_R_MM)  # +30.40 mm
CORE_TOP_MLUG_Z1_MM = CORE_TOP_MLUG_Z0_MM + 1.60  # +32.00 mm
CORE_NECK_TOP_Z_MM = CORE_TOP_MLUG_Z1_MM + 0.20  # +32.20 mm
CROWN_CHAN_TOP_Z_MM = CORE_NECK_TOP_Z_MM + 0.35  # +32.55 mm (internal ceiling -> 2.60..5.55 mm thick crown!)
CROWN_MIN_VERTICAL_WALL_MM = 2.20  # Enforced minimum solid+infill crown thickness above internal bridge!

# Front Button System (centered at X = 0, Z = 0 on front -Y face)
# Outer circular bezel sits cleanly proud of R = 38.10 mm sphere (back of outer ring at Y = -38.50)
# so twisting the top assembly 60 deg open clears both unbroken White Bottom Dome and Green-1!
BEZEL_OUTER_R_MM = 10.00  # 20.0 mm diameter iconic black button ring
BEZEL_Y_FRONT_MM = -40.20  # Crisp circular front face
BEZEL_RING_Y_BACK_MM = -38.50  # 1.70 mm thick proud circular rim (0.40 mm clear of 38.10 mm sphere!)
BEZEL_Y_SEAT_MM = -35.60  # Center equator neck seats flat against Black Equator Core
BEZEL_NECK_W_MM = 18.00  # Fits cleanly inside 8.0 mm equator band
BEZEL_NECK_H_MM = 7.40  # Z in [-3.70, +3.70] -> 0.30 mm clear of Green-1 & White Bottom Dome!
BEZEL_CHAMFER_MM = 0.50
BEZEL_BOSS_W_MM = 14.40  # Keyed anti-rotation rear boss
BEZEL_BOSS_H_MM = 6.00
BEZEL_BOSS_DEPTH_MM = 1.50  # Extends to Y = -34.10 mm
BEZEL_BOSS_CLEARANCE_MM = 0.25

EQUATOR_BTN_WALL_BACK_Y_MM = -32.35  # 1.75 mm solid retaining wall (-34.10 .. -32.35); 0.40 mm clear of 31.95 mm coupler lug!

BUTTON_CAP_R_MM = 6.30  # 12.6 mm white center button cap
BUTTON_RECESS_R_MM = 6.65  # 0.35 mm radial clearance in black bezel
BUTTON_CAP_Y_FRONT_MM = -40.60  # Proud 0.40 mm of black bezel
BUTTON_CAP_THICKNESS_MM = 2.40  # Back of cap at Y = -38.20 mm
BUTTON_GROOVE_R_OUT_MM = 4.20
BUTTON_GROOVE_R_IN_MM = 3.40
BUTTON_GROOVE_DEPTH_MM = 0.50

# Rigid 90 deg quarter-turn T-key lock on White Center Button (zero flexing PLA!)
BUTTON_STEM_R_MM = 2.60  # 5.20 mm solid cylindrical stem
BUTTON_BORE_R_MM = 2.90  # 0.30 mm radial clearance in keyhole center
BUTTON_EAR_SPAN_MM = 7.60  # +-3.80 mm -> stays strictly inside [-4.00, +4.00] equator!
BUTTON_EAR_WIDTH_MM = 3.20
BUTTON_KEYHOLE_SPAN_MM = BUTTON_EAR_SPAN_MM + 0.60  # 8.20 mm slot
BUTTON_KEYHOLE_WIDTH_MM = BUTTON_EAR_WIDTH_MM + 0.60  # 3.80 mm slot
BUTTON_RAMP_Y_START_MM = EQUATOR_BTN_WALL_BACK_Y_MM + 0.30  # -31.50 mm (strictly behind wall!)
BUTTON_EAR_OVERHANG_MM = 0.5 * BUTTON_EAR_SPAN_MM - BUTTON_STEM_R_MM  # 1.20 mm
BUTTON_RAMP_HEIGHT_MM = BUTTON_EAR_OVERHANG_MM + 0.15  # 1.35 mm -> 41.6 deg ramp (< 45 deg!)
BUTTON_EAR_Y_FULL_MM = BUTTON_RAMP_Y_START_MM + BUTTON_RAMP_HEIGHT_MM  # -30.15 mm
BUTTON_EAR_THICKNESS_MM = 1.80  # Extends to Y = -28.35 mm

# Material & printer constants
PLA_DENSITY_G_PER_MM3 = 0.00124
SHELL_THICKNESS_MM = 1.6
INFILL_FRACTION = 0.20
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

DEFAULT_STL_TOLERANCE_MM = 0.03
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.08

MODEL_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"

BLACK_PLATE_STL_NAME = "nest_ball_black_plate.stl"
WHITE_PLATE_STL_NAME = "nest_ball_white_plate.stl"
GREEN_PLATE_STL_NAME = "nest_ball_green_plate.stl"
YELLOW_PLATE_STL_NAME = "nest_ball_yellow_plate.stl"
ASSEMBLY_STL_NAME = "nest_ball_assembly.stl"
GREEN_UPGRADE_REPRINT_STL_NAME = "nest_ball_green_upgrade_reprint.stl"


def sphere_r(z: float, radius: float = BALL_RADIUS_MM) -> float:
    """Return horizontal circle radius of the outer sphere at height `z`."""
    val = radius * radius - z * z
    if val < 0.0:
        raise ValueError(f"z={z} exceeds sphere radius {radius}.")
    return math.sqrt(val)


def core_cone_in_r(z: float) -> float:
    """Inner radius of the Black Core Dome hollow cone at `z` in [CORE_CONE_Z0_MM, Z_S4]."""
    t = (z - CORE_CONE_Z0_MM) / (Z_S4 - CORE_CONE_Z0_MM)
    t = max(0.0, min(1.0, t))
    return CORE_CONE_IN_R0_MM + t * (CORE_NECK_IN_R_MM - CORE_CONE_IN_R0_MM)


def core_cone_out_r(z: float) -> float:
    """Outer radius of the Black Core Dome hollow cone at `z`."""
    return core_cone_in_r(z) + CORE_CONE_WALL_MM


# Top stacking ring definitions (inner wall slopes verified <= 44.5 deg!)
RING_SPECS: dict[str, dict[str, float]] = {
    "green_1": {
        "z_bot": Z_S0,
        "z_top": Z_S1,
        "r_in_bot": core_cone_out_r(Z_S0) + 0.30,  # Centers cleanly on Black Core base
        "lip_out_r": sphere_r(Z_S1) - 2.60,
        "lip_in_r": sphere_r(Z_S1) - 4.00,
        "r_in_top": sphere_r(Z_S1) - 4.00,
    },
    "yellow_1": {
        "z_bot": Z_S1,
        "z_top": Z_S2,
        "pocket_r": sphere_r(Z_S1) - 2.60 + RING_LIP_RADIAL_CLEARANCE_MM,
        "lip_out_r": sphere_r(Z_S2) - 2.75,
        "lip_in_r": sphere_r(Z_S2) - 4.05,
        "r_in_top": sphere_r(Z_S2) - 4.05,
    },
    "green_2": {
        "z_bot": Z_S2,
        "z_top": Z_S3,
        "pocket_r": sphere_r(Z_S2) - 2.75 + RING_LIP_RADIAL_CLEARANCE_MM,
        "lip_out_r": sphere_r(Z_S3) - 2.35,
        "lip_in_r": sphere_r(Z_S3) - 3.55,
        "r_in_top": sphere_r(Z_S3) - 3.55,
    },
    "yellow_2": {
        "z_bot": Z_S3,
        "z_top": Z_S4,
        "pocket_r": sphere_r(Z_S3) - 2.35 + RING_LIP_RADIAL_CLEARANCE_MM,
        "lip_out_r": sphere_r(Z_S4) - 1.15,
        "lip_in_r": sphere_r(Z_S4) - 2.20,
        "r_in_top": sphere_r(Z_S4) - 2.20,
    },
}

CROWN_POCKET_R_MM = RING_SPECS["yellow_2"]["lip_out_r"] + RING_LIP_RADIAL_CLEARANCE_MM


def validate_parameters() -> None:
    """Ensure exact 3-inch diameter, clearances, crown thickness, and <= 45 deg printability invariants."""
    if abs(BALL_DIAMETER_MM - 76.20) > 1e-6:
        raise ValueError("Ball diameter must be exactly 3.0 in (76.20 mm).")
    if LOWER_FLUG_IN_R_MM - COUPLER_SKIRT_OUT_R_MM < 0.18:
        raise ValueError("Lower bayonet radial clearance must be >= 0.18 mm.")
    if LOWER_MLUG_OUT_R_MM - LOWER_FLUG_IN_R_MM < 1.50:
        raise ValueError("Lower bayonet radial lock overlap must be >= 1.50 mm.")
    if CROWN_FLUG_IN_R_MM - CORE_NECK_OUT_R_MM < 0.20:
        raise ValueError("Crown bayonet radial clearance must be >= 0.20 mm.")
    if CORE_MLUG_OUT_R_MM - CROWN_FLUG_IN_R_MM < 1.30:
        raise ValueError("Crown bayonet radial lock overlap must be >= 1.30 mm.")
    # Enforce minimum vertical crown thickness above internal bridge so top dome always seals solid!
    min_crown_wall = math.sqrt(BALL_RADIUS_MM**2 - CROWN_CHAN_R_MM**2) - CROWN_CHAN_TOP_Z_MM
    if min_crown_wall < CROWN_MIN_VERTICAL_WALL_MM:
        raise ValueError(
            f"Green-3 crown vertical thickness {min_crown_wall:.2f} mm < {CROWN_MIN_VERTICAL_WALL_MM} mm."
        )
    cone_slope_deg = math.degrees(
        math.atan2(CORE_CONE_IN_R0_MM - CORE_NECK_IN_R_MM, Z_S4 - CORE_CONE_Z0_MM)
    )
    if cone_slope_deg > 45.0:
        raise ValueError(f"Black core cone slope {cone_slope_deg:.2f} deg exceeds 45 deg.")
    for name in ("yellow_1", "green_2", "yellow_2"):
        spec = RING_SPECS[name]
        dz = (spec["z_top"] - spec["z_bot"]) - RING_POCKET_DEPTH_MM
        dr = spec["pocket_r"] - spec["r_in_top"]
        slope_deg = math.degrees(math.atan2(dr, dz))
        if slope_deg > 45.0:
            raise ValueError(f"Ring {name} inner slope {slope_deg:.2f} deg exceeds 45 deg.")


# ---------------------------------------------------------------------------
# Geometry Primitives
# ---------------------------------------------------------------------------
def _revolve_sector(
    pts_rz: list[tuple[float, float]],
    arc_deg: float,
    center_angle_deg: float,
) -> cq.Workplane:
    """Revolve a closed `(r, z)` polyline in `XZ` by `arc_deg` centered on `center_angle_deg`.

    In CadQuery `Workplane("XZ")`, `revolve(+arc_deg, (0,0,0), (0,1,0))` sweeps CCW in XY
    (from `+X` toward `+Y`), so rotating by `center_angle_deg - 0.5 * arc_deg` centers the
    sector cleanly on `center_angle_deg`.
    """
    solid = (
        cq.Workplane("XZ")
        .polyline(pts_rz)
        .close()
        .revolve(arc_deg, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    )
    rot_z = center_angle_deg - 0.5 * arc_deg
    return solid.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), rot_z)


def _add_bayonet_lugs(
    base: cq.Workplane,
    *,
    r_anchor: float,
    r_tip: float,
    z0: float,
    z1: float,
    arc_deg: float,
    angles_deg: tuple[float, ...] = BAYONET_ANGLES_DEG,
    bevel_bottom_45: bool = False,
) -> cq.Workplane:
    """Union radial bayonet lugs onto `base` with optional 45 deg underside ramp."""
    dr = abs(r_tip - r_anchor)
    pts: list[tuple[float, float]]
    if bevel_bottom_45 and r_tip > r_anchor:
        # Ramp starts at z0 - dr (must be strictly above female catch lug!) and reaches r_tip at z0
        pts = [
            (r_anchor - 0.8, z0 - dr),
            (r_anchor, z0 - dr),
            (r_tip, z0),
            (r_tip, z1),
            (r_anchor - 0.8, z1),
        ]
    elif r_tip < r_anchor:
        # Inward female catch lug anchored into outer wall at r_anchor + 0.8
        pts = [
            (r_tip, z0),
            (r_anchor + 0.8, z0),
            (r_anchor + 0.8, z1),
            (r_tip, z1),
        ]
    else:
        pts = [
            (r_anchor - 0.8, z0),
            (r_tip, z0),
            (r_tip, z1),
            (r_anchor - 0.8, z1),
        ]

    res = base
    for ang in angles_deg:
        res = res.union(_revolve_sector(pts, arc_deg, ang))
    return res


def _make_helical_wedge_sector(
    profile_fn,
    arc_deg: float,
    center_angle_deg: float,
    *,
    segments: int = 6,
) -> cq.Workplane:
    """Build a smooth ruled-loft helical wedge sector by sweeping `(r, z)` cross-sections along `arc_deg`.

    `profile_fn(t)` receives `t in [0.0, 1.0]` as angle advances CCW from
    `center_angle_deg - arc_deg / 2` to `center_angle_deg + arc_deg / 2` and returns a closed
    list of `(r, z)` radial vertices (at least 4 points, consistent vertex count for all `t`).
    """
    wires: list[cq.Wire] = []
    a0 = center_angle_deg - 0.5 * arc_deg
    for k in range(segments + 1):
        t = k / float(segments)
        ang_rad = math.radians(a0 + t * arc_deg)
        ca, sa = math.cos(ang_rad), math.sin(ang_rad)
        rz = profile_fn(t)
        pts3 = [cq.Vector(r * ca, r * sa, z) for r, z in rz]
        edges = [
            cq.Edge.makeLine(pts3[i], pts3[(i + 1) % len(pts3)])
            for i in range(len(pts3))
        ]
        wires.append(cq.Wire.assembleEdges(edges))
    return cq.Workplane(obj=cq.Solid.makeLoft(wires, ruled=True))


def _add_bayonet_stop_ribs(
    base: cq.Workplane,
    *,
    r_chan: float,
    r_stop_in: float,
    z0: float,
    z1: float,
    angles_deg: tuple[float, ...] = BAYONET_ANGLES_DEG,
    stop_side: int = 1,
) -> cq.Workplane:
    """Add hard rotational stop ribs inside a female bayonet channel right at the locked end.

    `stop_side=-1` places the stop at `[ang - 23, ang - 13]` (blocks clockwise -Z rotation of a
    moving male part, e.g., top lid closing CW into fixed White Bottom Dome).
    `stop_side=+1` places the stop at `[ang + 13, ang + 23]` (blocks clockwise -Z rotation of a
    moving female part over a fixed male core, e.g., Green-3 closing CW onto Black Equator Core,
    or blocks +Z rotation of the upside-down Coupler closing CW into Black Equator Core).
    """
    stop_center_offset = stop_side * (
        0.5 * BAYONET_MALE_ARC_DEG + 1.0 + 0.5 * BAYONET_STOP_ARC_DEG
    )
    pts = [
        (r_stop_in, z0),
        (r_chan + 0.8, z0),
        (r_chan + 0.8, z1),
        (r_stop_in, z1),
    ]
    res = base
    for ang in angles_deg:
        res = res.union(_revolve_sector(pts, BAYONET_STOP_ARC_DEG, ang + stop_center_offset))
    return res


def _keyhole_cutout_tool(y_front: float, y_back: float) -> cq.Workplane:
    """Print-safe horizontal keyhole slot (45 deg teardrop bore + horizontal ear slot along X)."""
    length = y_back - y_front
    # 45 deg roofed octagon/teardrop around BUTTON_BORE_R_MM -> 0 curved overhangs on Black Equator Core!
    r = BUTTON_BORE_R_MM
    k = r * (math.sqrt(2.0) - 1.0)
    oct_pts = [
        (-k, -r),
        (k, -r),
        (r, -k),
        (r, k),
        (k, r),
        (-k, r),
        (-r, k),
        (-r, -k),
    ]
    bore = (
        cq.Workplane("XZ")
        .workplane(offset=-y_back)
        .polyline(oct_pts)
        .close()
        .extrude(length)
    )
    slot = (
        cq.Workplane("XZ")
        .workplane(offset=-y_back)
        .rect(BUTTON_KEYHOLE_SPAN_MM, BUTTON_KEYHOLE_WIDTH_MM)
        .extrude(length)
    )
    return bore.union(slot)


def _chamfered_rect_pts(width: float, height: float, chamfer: float) -> list[tuple[float, float]]:
    """Return 8-point 45 deg chamfered rectangle centered at (0, 0) (zero curved overhangs!)."""
    hw = 0.5 * width
    hh = 0.5 * height
    c = chamfer
    return [
        (-hw + c, -hh),
        (hw - c, -hh),
        (hw, -hh + c),
        (hw, hh - c),
        (hw - c, hh),
        (-hw + c, hh),
        (-hw, hh - c),
        (-hw, -hh + c),
    ]


# ---------------------------------------------------------------------------
# Part Builders (All built in Ball Frame first, then oriented onto Print Bed!)
# ---------------------------------------------------------------------------
def build_white_bottom_dome_ball() -> cq.Workplane:
    """Build unbroken White Bottom Dome in assembled ball frame (Z_ball in [-35.10, -4.00])."""
    validate_parameters()
    z_top = -EQUATOR_HALF_H_MM  # -4.00 mm (equator rim)
    z_bot = BOTTOM_FLAT_Z_MM  # -35.10 mm (flat resting pad)
    r_pad = sphere_r(z_bot)  # 14.82 mm
    ch = BOTTOM_CHAMFER_MM

    z_arc0 = z_bot + ch
    r_arc0 = sphere_r(z_arc0)
    a0 = math.asin(z_arc0 / BALL_RADIUS_MM)
    a1 = math.asin(z_top / BALL_RADIUS_MM)
    am = 0.5 * (a0 + a1)
    r_mid = BALL_RADIUS_MM * math.cos(am)
    z_mid = BALL_RADIUS_MM * math.sin(am)

    # Inner hollow cavity with 45 deg self-supporting conical vault (when printed upside-down!)
    z_chan_bot = WHITE_CHAN_BOT_Z_MM  # -9.85 mm
    z_floor_in = z_bot + 2.20  # -32.90 mm (2.20 mm solid bottom floor)
    dz_cone = z_chan_bot - z_floor_in  # 23.05 mm
    r_floor_in = LOWER_CHAN_R_MM - dz_cone  # 9.75 mm (exact 45 deg vault!)

    shell = (
        cq.Workplane("XZ")
        .moveTo(0.0, z_bot)
        .lineTo(r_pad - ch, z_bot)
        .lineTo(r_arc0, z_arc0)
        .threePointArc((r_mid, z_mid), (sphere_r(z_top), z_top))
        .lineTo(LOWER_CHAN_R_MM, z_top)
        .lineTo(LOWER_CHAN_R_MM, z_chan_bot)
        .lineTo(r_floor_in, z_floor_in)
        .lineTo(0.0, z_floor_in)
        .close()
        .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    )

    # 3 inward female bayonet catch lugs right on equator face (Z_print = 0 -> 0 deg overhang!)
    shell = _add_bayonet_lugs(
        shell,
        r_anchor=LOWER_CHAN_R_MM,
        r_tip=LOWER_FLUG_IN_R_MM,
        z0=z_top - LOWER_FLUG_H_MM,
        z1=z_top,
        arc_deg=BAYONET_FEMALE_LUG_ARC_DEG,
    )
    # Hard rotational stops on the -angle side so twisting the top lid 60 deg CW (-Z) closes
    # cleanly against the stop, and twisting 60 deg CCW (+Z) opens the Nest Ball!
    shell = _add_bayonet_stop_ribs(
        shell,
        r_chan=LOWER_CHAN_R_MM,
        r_stop_in=LOWER_FLUG_IN_R_MM,
        z0=z_chan_bot,
        z1=z_top - LOWER_FLUG_H_MM,
        stop_side=-1,
    )
    return shell


def build_white_button_ball(*, unlocked_orientation: bool = False) -> cq.Workplane:
    """Build White Center Button in assembled ball frame (centered at X=0, Z=0, front -Y).

    - `unlocked_orientation=False` (default): T-key ears rotated vertically (locked behind wall).
    - `unlocked_orientation=True`: T-key ears aligned horizontally for tool-free insertion.
    """
    validate_parameters()
    cap = cq.Workplane("XY").circle(BUTTON_CAP_R_MM).extrude(BUTTON_CAP_THICKNESS_MM)
    groove = (
        cq.Workplane("XY")
        .circle(BUTTON_GROOVE_R_OUT_MM)
        .circle(BUTTON_GROOVE_R_IN_MM)
        .extrude(BUTTON_GROOVE_DEPTH_MM)
    )
    cap = cap.cut(groove)

    z_ramp0 = BUTTON_RAMP_Y_START_MM - BUTTON_CAP_Y_FRONT_MM  # 9.10 mm
    z_ear0 = BUTTON_EAR_Y_FULL_MM - BUTTON_CAP_Y_FRONT_MM  # 10.20 mm
    stem_len = z_ear0 + BUTTON_EAR_THICKNESS_MM  # 12.00 mm

    stem = (
        cq.Workplane("XY")
        .workplane(offset=BUTTON_CAP_THICKNESS_MM - 0.5)
        .circle(BUTTON_STEM_R_MM)
        .extrude(stem_len - (BUTTON_CAP_THICKNESS_MM - 0.5))
    )
    btn = cap.union(stem)

    # Rigid T-key ears with <= 42 deg underside ramp strictly behind retaining wall!
    w_bot = (
        cq.Workplane("XY")
        .workplane(offset=z_ramp0)
        .rect(2.0 * BUTTON_STEM_R_MM, BUTTON_EAR_WIDTH_MM)
        .val()
    )
    w_mid = (
        cq.Workplane("XY")
        .workplane(offset=z_ear0)
        .rect(BUTTON_EAR_SPAN_MM, BUTTON_EAR_WIDTH_MM)
        .val()
    )
    ramp = cq.Workplane(obj=cq.Solid.makeLoft([w_bot, w_mid], True))
    ears = (
        cq.Workplane("XY")
        .workplane(offset=z_ear0)
        .rect(BUTTON_EAR_SPAN_MM, BUTTON_EAR_WIDTH_MM)
        .extrude(BUTTON_EAR_THICKNESS_MM)
    )
    t_key = ramp.union(ears)
    if not unlocked_orientation:
        t_key = t_key.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 90.0)
    btn = btn.union(t_key)

    return btn.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), -90.0).translate(
        (0.0, BUTTON_CAP_Y_FRONT_MM, 0.0)
    )


def build_black_button_bezel_ball() -> cq.Workplane:
    """Build Black Button Bezel in assembled ball frame (centered at X=0, Z=0, front -Y).

    Prints front-face-down on Z = 0 with 0 deg overhang: full circular outer ring (1.7 mm thick)
    sits cleanly proud of R = 38.10 mm so twisting the ball open never hits White Bottom Dome.
    """
    validate_parameters()
    ring_h = BEZEL_RING_Y_BACK_MM - BEZEL_Y_FRONT_MM  # 1.70 mm (proud circular bezel)
    neck_h = BEZEL_Y_SEAT_MM - BEZEL_RING_Y_BACK_MM  # 2.90 mm (fits inside 8.0 mm equator gap)
    ch = BEZEL_CHAMFER_MM

    # 1. Full circular outer bezel ring (Z_local = 0 .. 1.70 mm)
    ring = (
        cq.Workplane("XZ")
        .moveTo(0.0, 0.0)
        .lineTo(BEZEL_OUTER_R_MM - ch, 0.0)
        .lineTo(BEZEL_OUTER_R_MM, ch)
        .lineTo(BEZEL_OUTER_R_MM, ring_h)
        .lineTo(0.0, ring_h)
        .close()
        .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    )

    # 2. Equator mounting neck (fits strictly within Z_ball in [-3.70, +3.70] and R <= 10.0 mm!)
    neck_box = (
        cq.Workplane("XY")
        .workplane(offset=ring_h - 0.5)
        .rect(BEZEL_NECK_W_MM, BEZEL_NECK_H_MM)
        .extrude(neck_h + 0.5)
    )
    neck_cyl = (
        cq.Workplane("XY")
        .workplane(offset=ring_h - 0.5)
        .circle(BEZEL_OUTER_R_MM)
        .extrude(neck_h + 0.5)
    )
    bezel = ring.union(neck_box.intersect(neck_cyl))

    # 3. Rear keyed anti-rotation mounting boss (45 deg chamfered rect -> zero curved overhangs!)
    z_seat = ring_h + neck_h  # 4.60 mm
    boss = (
        cq.Workplane("XY")
        .workplane(offset=z_seat - 0.5)
        .polyline(_chamfered_rect_pts(BEZEL_BOSS_W_MM, BEZEL_BOSS_H_MM, 1.8))
        .close()
        .extrude(BEZEL_BOSS_DEPTH_MM + 0.5)
    )
    bezel = bezel.union(boss)

    # 4. Front circular button recess (depth 2.20 mm from front face -> stops cleanly at Y = -38.00)
    recess_depth = (BUTTON_CAP_Y_FRONT_MM + BUTTON_CAP_THICKNESS_MM) - BEZEL_Y_FRONT_MM + 0.20  # 2.20 mm
    recess = (
        cq.Workplane("XY")
        .workplane(offset=-0.5)
        .circle(BUTTON_RECESS_R_MM)
        .extrude(recess_depth + 0.5)
    )
    bezel = bezel.cut(recess)

    # 5. Horizontal keyhole through-slot
    total_d = z_seat + BEZEL_BOSS_DEPTH_MM + 1.0
    bore = cq.Workplane("XY").workplane(offset=-0.5).circle(BUTTON_BORE_R_MM).extrude(total_d)
    slot = (
        cq.Workplane("XY")
        .workplane(offset=-0.5)
        .rect(BUTTON_KEYHOLE_SPAN_MM, BUTTON_KEYHOLE_WIDTH_MM)
        .extrude(total_d)
    )
    bezel = bezel.cut(bore.union(slot))

    return bezel.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), -90.0).translate(
        (0.0, BEZEL_Y_FRONT_MM, 0.0)
    )


def build_green_opener_coupler_ball() -> cq.Workplane:
    """Build Green Dual-Wedge Opener Coupler in assembled ball frame (Z_ball in [-9.35, +2.65]).

    Printed on the Green plate for high visual contrast inside the Black Equator Core during
    assembly (100% hidden when the Nest Ball is closed). Features helical wedge ramps on both
    top and bottom bayonet lugs so twisting 60 deg CW actively clamps the White Bottom Dome
    and Black Equator Core flush together, plus a print-safe 45 deg V-flare keyhole front notch
    that provides >= 0.43 mm clearance through the entire 0 -> 90 deg button rotation sweep while
    tightly keying the locked vertical button ear against coupler rotation.
    """
    validate_parameters()
    z0 = COUPLER_Z_BOT_MM  # -9.35 mm
    z1 = COUPLER_Z_TOP_MM  # +2.65 mm
    r_out = COUPLER_SKIRT_OUT_R_MM  # 30.00 mm (snug 0.20 mm clearance inside 30.20 mm female lugs)
    tube = (
        cq.Workplane("XZ")
        .moveTo(LOWER_SKIRT_IN_R_MM, z0)
        .lineTo(r_out, z0)
        .lineTo(r_out, z1)
        .lineTo(LOWER_SKIRT_IN_R_MM, z1)
        .close()
        .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    )

    # 1. Bottom opener helical wedge lugs (flat on Z_print = 0; top face ramps up from leading
    #    edge ang-12 (t=0, -6.58 mm easy entry) to trailing edge ang+12 (t=1, -6.22 mm tight clamp)!)
    def bot_wedge_profile(t: float) -> list[tuple[float, float]]:
        z_top = COUPLER_BOT_WEDGE_Z_LEAD_MM + t * (
            COUPLER_BOT_WEDGE_Z_CLAMP_MM - COUPLER_BOT_WEDGE_Z_LEAD_MM
        )
        return [
            (r_out - 0.8, z0),
            (LOWER_MLUG_OUT_R_MM, z0),
            (LOWER_MLUG_OUT_R_MM, z_top),
            (r_out - 0.8, z_top),
        ]

    for ang in BAYONET_ANGLES_DEG:
        tube = tube.union(
            _make_helical_wedge_sector(bot_wedge_profile, BAYONET_MALE_ARC_DEG, ang, segments=6)
        )

    # 2. Top equator-lock helical wedge lugs (43.5 deg print-safe underside ramp; leading edge
    #    ang+12 (t=1) enters at -1.45 mm and trailing edge ang-12 (t=0) clamps tightly at -1.78 mm!)
    dr = LOWER_MLUG_OUT_R_MM - r_out  # 1.95 mm
    ramp_slope = 1.05  # dz / dr = 1.05 -> 43.6 deg radial overhang (strictly < 45 deg!)
    dz_to_3020 = ramp_slope * (LOWER_FLUG_IN_R_MM - r_out)  # 0.21 mm below z_at_3020
    dz_ramp_full = ramp_slope * dr  # 2.0475 mm

    def top_wedge_profile(t: float) -> list[tuple[float, float]]:
        # t=0 is ang-12 (clamping end -> -1.78 mm); t=1 is ang+12 (leading entry end -> -1.45 mm)
        z_at_3020 = COUPLER_TOP_WEDGE_Z3020_CLAMP_MM + t * (
            COUPLER_TOP_WEDGE_Z3020_LEAD_MM - COUPLER_TOP_WEDGE_Z3020_CLAMP_MM
        )
        z_root = z_at_3020 - dz_to_3020
        z_full = z_root + dz_ramp_full
        return [
            (r_out - 0.8, z_root),
            (r_out, z_root),
            (LOWER_MLUG_OUT_R_MM, z_full),
            (LOWER_MLUG_OUT_R_MM, LOWER_TOP_MLUG_Z1_MM),
            (r_out - 0.8, LOWER_TOP_MLUG_Z1_MM),
        ]

    for ang in BAYONET_ANGLES_DEG:
        tube = tube.union(
            _make_helical_wedge_sector(top_wedge_profile, BAYONET_MALE_ARC_DEG, ang, segments=6)
        )

    # 3. Print-safe front keyhole anti-rotation notch on -Y face (exact 45 deg V-flare, 0 deg bad overhang!):
    #    - Lower Z in [-4.55, -4.35]: 4.20 mm floor pocket (4.80 mm solid wall remains below to Z=-9.35)
    #    - Z in [-4.35, -1.85]: exact 45 deg V-flare widening from 4.20 -> 9.20 mm (|X|-Z = 6.45 mm,
    #      giving 0.438 mm radial clearance for the 4.123 mm T-key corner across the full 0..90 deg twist,
    #      while still keying the locked vertical button ear within +-2 deg against coupler rotation!)
    #    - Upper Z in [-1.85, +3.20]: 9.20 mm open window clearing horizontal 7.60 mm button insertion!
    notch_pts = [
        (-2.10, -4.55),
        (2.10, -4.55),
        (2.10, -4.35),
        (4.60, -1.85),
        (4.60, z1 + 1.0),
        (-4.60, z1 + 1.0),
        (-4.60, -1.85),
        (-2.10, -4.35),
    ]
    # Workplane("XZ") normal points -Y -> offset=+24.0 places plane at Y=-24.0, extrude(+12.0) goes to Y=-36.0
    notch = (
        cq.Workplane("XZ")
        .workplane(offset=24.0)
        .polyline(notch_pts)
        .close()
        .extrude(12.0)
    )
    return tube.cut(notch)


# Backward-compatible alias for earlier callers/tests
build_black_opener_coupler_ball = build_green_opener_coupler_ball


def build_black_equator_core_ball() -> cq.Workplane:
    """Build Black Equator Core (equator band + hollow 44 deg clamp dome + crown bayonet)."""
    validate_parameters()
    z_bot = -EQUATOR_HALF_H_MM  # -4.00 mm
    z_eq_top = EQUATOR_HALF_H_MM  # +4.00 mm
    z_cone0 = CORE_CONE_Z0_MM  # +3.10 mm
    r_cone_out_eq = core_cone_out_r(z_eq_top)

    core = (
        cq.Workplane("XZ")
        .moveTo(LOWER_CHAN_R_MM, z_bot)
        .lineTo(EQUATOR_RADIUS_MM, z_bot)
        .lineTo(EQUATOR_RADIUS_MM, z_eq_top)
        .lineTo(r_cone_out_eq, z_eq_top)
        .lineTo(CORE_NECK_OUT_R_MM, Z_S4)
        .lineTo(CORE_NECK_OUT_R_MM, CORE_NECK_TOP_Z_MM)
        .lineTo(CORE_NECK_IN_R_MM, CORE_NECK_TOP_Z_MM)
        .lineTo(CORE_NECK_IN_R_MM, Z_S4)
        .lineTo(LOWER_CHAN_R_MM, z_cone0)
        .close()
        .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    )

    # Bottom female bayonet catch lugs right on Z_print = 0 (receives Black Opener Coupler)
    core = _add_bayonet_lugs(
        core,
        r_anchor=LOWER_CHAN_R_MM,
        r_tip=LOWER_FLUG_IN_R_MM,
        z0=z_bot,
        z1=z_bot + LOWER_FLUG_H_MM,
        arc_deg=BAYONET_FEMALE_LUG_ARC_DEG,
    )
    core = _add_bayonet_stop_ribs(
        core,
        r_chan=LOWER_CHAN_R_MM,
        r_stop_in=LOWER_FLUG_IN_R_MM,
        z0=z_bot + LOWER_FLUG_H_MM,
        z1=z_cone0,
    )

    # Top outward male bayonet lugs (45 deg ramp starts strictly above Green-3 female lug!)
    core = _add_bayonet_lugs(
        core,
        r_anchor=CORE_NECK_OUT_R_MM,
        r_tip=CORE_MLUG_OUT_R_MM,
        z0=CORE_TOP_MLUG_Z0_MM,
        z1=CORE_TOP_MLUG_Z1_MM,
        arc_deg=BAYONET_MALE_ARC_DEG,
        bevel_bottom_45=True,
    )

    # Front retaining bridge pad on -Y face (back face exactly at EQUATOR_BTN_WALL_BACK_Y_MM = -32.35)
    pad_depth = EQUATOR_BTN_WALL_BACK_Y_MM - BEZEL_Y_SEAT_MM  # 3.25 mm (-35.60 .. -32.35)
    pad_y_center = 0.5 * (BEZEL_Y_SEAT_MM + EQUATOR_BTN_WALL_BACK_Y_MM)
    front_pad = (
        cq.Workplane("XY")
        .workplane(offset=z_bot)
        .center(0.0, pad_y_center)
        .rect(16.8, pad_depth)
        .extrude(2.0 * EQUATOR_HALF_H_MM)
    )
    outer_cyl = (
        cq.Workplane("XY")
        .workplane(offset=z_bot - 0.5)
        .circle(EQUATOR_RADIUS_MM)
        .extrude(2.0 * EQUATOR_HALF_H_MM + 1.0)
    )
    core = core.union(front_pad.intersect(outer_cyl))

    # Flat front seat for Black Button Bezel neck (Y <= BEZEL_Y_SEAT_MM = -35.60)
    bezel_flat_cut = (
        cq.Workplane("XY")
        .workplane(offset=z_bot - 0.5)
        .center(0.0, BEZEL_Y_SEAT_MM - 5.0)
        .rect(24.0, 10.0)
        .extrude(2.0 * EQUATOR_HALF_H_MM + 1.0)
    )
    core = core.cut(bezel_flat_cut)

    # Keyed anti-rotation pocket for Black Button Bezel rear boss (45 deg chamfers -> zero overhangs!)
    boss_pocket_w = BEZEL_BOSS_W_MM + 2.0 * BEZEL_BOSS_CLEARANCE_MM
    boss_pocket_h = BEZEL_BOSS_H_MM + 2.0 * BEZEL_BOSS_CLEARANCE_MM
    y_boss_back = BEZEL_Y_SEAT_MM + BEZEL_BOSS_DEPTH_MM
    boss_pocket = (
        cq.Workplane("XZ")
        .workplane(offset=-y_boss_back)
        .polyline(_chamfered_rect_pts(boss_pocket_w, boss_pocket_h, 1.8))
        .close()
        .extrude(5.0)
    )
    core = core.cut(boss_pocket)

    # Keyhole through-slot in retaining wall for White Button 90 deg T-key
    core = core.cut(_keyhole_cutout_tool(BEZEL_Y_SEAT_MM - 1.0, EQUATOR_BTN_WALL_BACK_Y_MM + 1.2))
    return core


def build_stacking_ring_ball(name: str) -> cq.Workplane:
    """Build one of the 4 unbroken top stacking rings (`green_1`, `yellow_1`, `green_2`, `yellow_2`)."""
    validate_parameters()
    spec = RING_SPECS[name]
    z_bot = spec["z_bot"]
    z_top = spec["z_top"]
    r_bot = sphere_r(z_bot)
    r_top = sphere_r(z_top)

    a0 = math.asin(z_bot / BALL_RADIUS_MM)
    a1 = math.asin(z_top / BALL_RADIUS_MM)
    am = 0.5 * (a0 + a1)
    r_mid = BALL_RADIUS_MM * math.cos(am)
    z_mid = BALL_RADIUS_MM * math.sin(am)

    lip_out_r = spec["lip_out_r"]
    lip_in_r = spec["lip_in_r"]
    r_in_top = spec["r_in_top"]
    lip_h = RING_LIP_HEIGHT_MM
    lip_ch = RING_LIP_CHAMFER_MM

    wp = cq.Workplane("XZ")
    if name == "green_1":
        r_in_bot = spec["r_in_bot"]
        return (
            wp.moveTo(r_in_bot, z_bot)
            .lineTo(r_bot, z_bot)
            .threePointArc((r_mid, z_mid), (r_top, z_top))
            .lineTo(lip_out_r, z_top)
            .lineTo(lip_out_r, z_top + lip_h - lip_ch)
            .lineTo(lip_out_r - lip_ch, z_top + lip_h)
            .lineTo(lip_in_r, z_top + lip_h)
            .lineTo(r_in_top, z_top)
            .close()
            .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
        )

    pocket_r = spec["pocket_r"]
    z_pkt_top = z_bot + RING_POCKET_DEPTH_MM
    return (
        wp.moveTo(pocket_r, z_bot)
        .lineTo(r_bot, z_bot)
        .threePointArc((r_mid, z_mid), (r_top, z_top))
        .lineTo(lip_out_r, z_top)
        .lineTo(lip_out_r, z_top + lip_h - lip_ch)
        .lineTo(lip_out_r - lip_ch, z_top + lip_h)
        .lineTo(lip_in_r, z_top + lip_h)
        .lineTo(r_in_top, z_top)
        .lineTo(pocket_r, z_pkt_top)
        .close()
        .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    )


def build_green_crown_cap_ball() -> cq.Workplane:
    """Build Thick-Sealed Helical Wedge Green-3 Top Crown Cap.

    - Internal flat ceiling sits at CROWN_CHAN_TOP_Z_MM (+32.55 mm, 0.35 mm above Black Core neck),
      leaving 2.60..5.55 mm (13..27 layers!) of solid+infill dome above the bridge so the top
      always prints 100% sealed and smooth with zero supports and zero holes.
    - Helical wedge female catch lugs ramp from +28.30 mm (entry edge) to +28.88 mm (clamping zone)
      so twisting 60 deg CW actively clamps all 4 green/yellow stripe rings tightly with zero glue.
    """
    validate_parameters()
    z_bot = Z_S4  # +26.30 mm
    r_bot = sphere_r(z_bot)  # 27.57 mm
    z_chan_top = CROWN_CHAN_TOP_Z_MM  # +32.55 mm (ceiling right here -> 2.60..5.55 mm thick crown!)

    # Stop spherical arc 0.30 mm from the Z revolution axis (0.001 mm below pole) to prevent
    # OCCT's north-pole STL tessellation singularity (zero degenerate triangles, 100% manifold!)
    r_pole_cap = 0.30
    z_pole_cap = math.sqrt(BALL_RADIUS_MM * BALL_RADIUS_MM - r_pole_cap * r_pole_cap)
    a0 = math.asin(z_bot / BALL_RADIUS_MM)
    a1 = math.asin(z_pole_cap / BALL_RADIUS_MM)
    am = 0.5 * (a0 + a1)
    r_mid = BALL_RADIUS_MM * math.cos(am)
    z_mid = BALL_RADIUS_MM * math.sin(am)

    groove_r_in = RING_SPECS["yellow_2"]["lip_in_r"] - RING_LIP_RADIAL_CLEARANCE_MM
    groove_r_out = CROWN_POCKET_R_MM
    groove_r_mid = 0.5 * (groove_r_in + groove_r_out)
    z_grv_top = z_bot + RING_POCKET_DEPTH_MM
    z_grv_peak = z_grv_top + 0.5 * (groove_r_out - groove_r_in)

    cap = (
        cq.Workplane("XZ")
        .moveTo(CROWN_CHAN_R_MM, z_bot)
        .lineTo(groove_r_in, z_bot)
        .lineTo(groove_r_in, z_grv_top)
        .lineTo(groove_r_mid, z_grv_peak)
        .lineTo(groove_r_out, z_grv_top)
        .lineTo(groove_r_out, z_bot)
        .lineTo(r_bot, z_bot)
        .threePointArc((r_mid, z_mid), (r_pole_cap, z_pole_cap))
        .lineTo(0.0, z_pole_cap)
        .lineTo(0.0, z_chan_top)
        .lineTo(CROWN_CHAN_R_MM, z_chan_top)
        .close()
        .revolve(360.0, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    )

    # Helical wedge female catch lugs flat on Z_print = 0:
    # Leading edge (ang - 23 deg, t=0) starts at +28.30 mm (easy entry); ramps up to +28.88 mm
    # across the clamping zone (t >= 0.55) to pull all 4 stripes tight against Black Core!
    def crown_wedge_profile(t: float) -> list[tuple[float, float]]:
        u = min(1.0, t / 0.65)
        z_top = CROWN_WEDGE_Z_LEAD_MM + u * (CROWN_WEDGE_Z_CLAMP_MM - CROWN_WEDGE_Z_LEAD_MM)
        return [
            (CROWN_FLUG_IN_R_MM, z_bot),
            (CROWN_CHAN_R_MM + 0.8, z_bot),
            (CROWN_CHAN_R_MM + 0.8, z_top),
            (CROWN_FLUG_IN_R_MM, z_top),
        ]

    for ang in BAYONET_ANGLES_DEG:
        cap = cap.union(
            _make_helical_wedge_sector(
                crown_wedge_profile, BAYONET_FEMALE_LUG_ARC_DEG, ang, segments=8
            )
        )
    cap = _add_bayonet_stop_ribs(
        cap,
        r_chan=CROWN_CHAN_R_MM,
        r_stop_in=CROWN_FLUG_IN_R_MM,
        z0=z_bot + CROWN_FLUG_H_MM,
        z1=z_chan_top,
    )
    return cap


# ---------------------------------------------------------------------------
# Print-Bed Orientation Helpers (Every Part Rests Flat on Z = 0, Zero Supports!)
# ---------------------------------------------------------------------------
def _place_on_bed(part: cq.Workplane, dx: float = 0.0, dy: float = 0.0) -> cq.Workplane:
    bb = part.val().BoundingBox()
    cx = 0.5 * (bb.xmin + bb.xmax)
    cy = 0.5 * (bb.ymin + bb.ymax)
    return part.translate((dx - cx, dy - cy, -bb.zmin))


def build_white_bottom_dome_print() -> cq.Workplane:
    """White Bottom Dome oriented equator-down on Z = 0 (0 deg outer overhang!)."""
    part = build_white_bottom_dome_ball().rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0)
    return _place_on_bed(part)


def build_white_button_print() -> cq.Workplane:
    """White Center Button oriented front-face-down on Z = 0 (45 deg ear ramps!)."""
    part = build_white_button_ball(unlocked_orientation=False).rotate(
        (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0
    )
    return _place_on_bed(part)


def build_black_button_bezel_print() -> cq.Workplane:
    """Black Button Bezel oriented front-face-down on Z = 0 (crisp circular ring!)."""
    part = build_black_button_bezel_ball().rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0)
    return _place_on_bed(part)


def build_black_equator_core_print() -> cq.Workplane:
    return _place_on_bed(build_black_equator_core_ball())


def build_green_opener_coupler_print() -> cq.Workplane:
    return _place_on_bed(build_green_opener_coupler_ball())


build_black_opener_coupler_print = build_green_opener_coupler_print


def build_green_1_print() -> cq.Workplane:
    return _place_on_bed(build_stacking_ring_ball("green_1"))


def build_green_2_print() -> cq.Workplane:
    return _place_on_bed(build_stacking_ring_ball("green_2"))


def build_green_3_print() -> cq.Workplane:
    return _place_on_bed(build_green_crown_cap_ball())


def build_yellow_1_print() -> cq.Workplane:
    return _place_on_bed(build_stacking_ring_ball("yellow_1"))


def build_yellow_2_print() -> cq.Workplane:
    return _place_on_bed(build_stacking_ring_ball("yellow_2"))


# ---------------------------------------------------------------------------
# 4 Single-Color Print Plates (Bambu Lab A1 mini, No AMS, No Supports, No Glue!)
# ---------------------------------------------------------------------------
def _combine_plate(parts: list[cq.Workplane]) -> cq.Workplane:
    solids: list[cq.Shape] = []
    for p in parts:
        solids.extend(p.val().Solids())
    return cq.Workplane(obj=cq.Compound.makeCompound(solids))


def build_black_plate() -> cq.Workplane:
    """Plate 1 (Black PLA): Equator Core + Front Button Bezel (2 parts)."""
    core = _place_on_bed(build_black_equator_core_print(), dx=-14.0, dy=0.0)
    bezel = _place_on_bed(build_black_button_bezel_print(), dx=44.0, dy=0.0)
    return _combine_plate([core, bezel])


def build_white_plate() -> cq.Workplane:
    """Plate 2 (White PLA): Hollow Bottom Dome + Quarter-Turn Center Button (2 parts)."""
    dome = _place_on_bed(build_white_bottom_dome_print(), dx=-12.0, dy=0.0)
    btn = _place_on_bed(build_white_button_print(), dx=42.0, dy=0.0)
    return _combine_plate([dome, btn])


def build_green_plate() -> cq.Workplane:
    """Plate 3 (Green PLA): Lower Rim + Middle Band + Top Crown Cap + Dual-Wedge Opener Coupler (4 parts)."""
    g1 = _place_on_bed(build_green_1_print(), dx=-42.0, dy=-40.0)
    g2 = _place_on_bed(build_green_2_print(), dx=42.0, dy=-40.0)
    g3 = _place_on_bed(build_green_3_print(), dx=-42.0, dy=38.0)
    coupler = _place_on_bed(build_green_opener_coupler_print(), dx=42.0, dy=38.0)
    return _combine_plate([g1, g2, g3, coupler])


def build_yellow_plate() -> cq.Workplane:
    """Plate 4 (Yellow PLA): Lower Nest Stripe + Upper Nest Stripe (2 parts)."""
    y1 = _place_on_bed(build_yellow_1_print(), dx=-40.0, dy=0.0)
    y2 = _place_on_bed(build_yellow_2_print(), dx=40.0, dy=0.0)
    return _combine_plate([y1, y2])


def build_green_upgrade_reprint_plate() -> cq.Workplane:
    """Combined 2-part upgrade reprint plate (Thick-Sealed Green-3 Crown Cap + Dual-Wedge Coupler).

    Designed for printing both upgraded parts together on one Green PLA plate without swapping spools
    (the Opener Coupler is completely hidden inside the closed Nest Ball).
    """
    crown = _place_on_bed(build_green_3_print(), dx=-35.0, dy=0.0)
    coupler = _place_on_bed(build_black_opener_coupler_print(), dx=35.0, dy=0.0)
    return _combine_plate([crown, coupler])


def build_assembled_parts(*, open_lift_mm: float = 0.0, open_twist_deg: float = 0.0) -> dict[str, cq.Workplane]:
    """Return all 10 Nest Ball parts in assembled world coordinates (resting on Z = 0)."""
    z_shift = -BOTTOM_FLAT_Z_MM  # +35.10 mm so flat bottom pad sits on Z = 0

    def shift_top(wp: cq.Workplane) -> cq.Workplane:
        res = wp
        if abs(open_twist_deg) > 1e-9:
            res = res.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), open_twist_deg)
        return res.translate((0.0, 0.0, z_shift + open_lift_mm))

    return {
        "white_bottom_dome": build_white_bottom_dome_ball().translate((0.0, 0.0, z_shift)),
        "green_opener_coupler": shift_top(build_green_opener_coupler_ball()),
        "black_equator_core": shift_top(build_black_equator_core_ball()),
        "black_button_bezel": shift_top(build_black_button_bezel_ball()),
        "white_button": shift_top(build_white_button_ball()),
        "green_1": shift_top(build_stacking_ring_ball("green_1")),
        "yellow_1": shift_top(build_stacking_ring_ball("yellow_1")),
        "green_2": shift_top(build_stacking_ring_ball("green_2")),
        "yellow_2": shift_top(build_stacking_ring_ball("yellow_2")),
        "green_3": shift_top(build_green_crown_cap_ball()),
    }


def build_assembly_model() -> cq.Workplane:
    """Build combined 10-part assembled Nest Ball reference model resting on Z = 0."""
    parts = build_assembled_parts()
    # Micro 0.05 mm visual separation on mating seams keeps all 10 components cleanly distinct
    # in non-repairing STL connected-component validation (matching Core2 Companion convention).
    nudge: dict[str, tuple[float, float, float]] = {
        "white_bottom_dome": (0.0, 0.0, 0.0),
        "green_opener_coupler": (0.0, 0.0, 0.0),
        "black_equator_core": (0.0, 0.0, 0.05),
        "black_button_bezel": (0.0, -0.05, 0.05),
        "white_button": (0.0, -0.10, 0.05),
        "green_1": (0.0, 0.0, 0.10),
        "yellow_1": (0.0, 0.0, 0.15),
        "green_2": (0.0, 0.0, 0.20),
        "yellow_2": (0.0, 0.0, 0.25),
        "green_3": (0.0, 0.0, 0.30),
    }
    solids: list[cq.Shape] = []
    for key, wp in parts.items():
        dx, dy, dz = nudge[key]
        p = wp.translate((dx, dy, dz)) if (dx or dy or dz) else wp
        solids.extend(p.val().Solids())
    return cq.Workplane(obj=cq.Compound.makeCompound(solids))


# ---------------------------------------------------------------------------
# Inspection, Estimation & Export
# ---------------------------------------------------------------------------
def fits_build_volume(
    x_len: float,
    y_len: float,
    z_len: float,
    build_volume: tuple[float, float, float] = A1_MINI_BUILD_VOLUME_MM,
) -> bool:
    bx, by, bz = build_volume
    return z_len <= bz + 0.05 and (
        (x_len <= bx + 0.05 and y_len <= by + 0.05)
        or (y_len <= bx + 0.05 and x_len <= by + 0.05)
    )


def estimate_pla_grams(volume_mm3: float, area_mm2: float) -> float:
    shell = min(volume_mm3, area_mm2 * SHELL_THICKNESS_MM)
    core = max(volume_mm3 - shell, 0.0)
    return (shell + INFILL_FRACTION * core) * PLA_DENSITY_G_PER_MM3


def inspect_part(part: cq.Workplane, name: str) -> dict[str, object]:
    val = part.val()
    solids = val.Solids()
    bb = val.BoundingBox()
    vol = sum(float(s.Volume()) for s in solids)
    area = sum(float(s.Area()) for s in solids)
    all_valid = len(solids) >= 1 and all(s.isValid() for s in solids)
    return {
        "name": name,
        "solid_count": len(solids),
        "all_valid": all_valid,
        "x_min_mm": float(bb.xmin),
        "x_max_mm": float(bb.xmax),
        "y_min_mm": float(bb.ymin),
        "y_max_mm": float(bb.ymax),
        "z_min_mm": float(bb.zmin),
        "z_max_mm": float(bb.zmax),
        "x_len_mm": float(bb.xlen),
        "y_len_mm": float(bb.ylen),
        "z_len_mm": float(bb.zlen),
        "volume_mm3": vol,
        "area_mm2": area,
        "estimated_pla_g": estimate_pla_grams(vol, area),
        "fits_a1_mini": fits_build_volume(float(bb.xlen), float(bb.ylen), float(bb.zlen)),
    }


def export_stl(
    part: cq.Workplane,
    output_path: Path,
    *,
    tolerance: float = DEFAULT_STL_TOLERANCE_MM,
    angular_tolerance: float = DEFAULT_STL_ANGULAR_TOLERANCE_RAD,
) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(
        part,
        str(output_path),
        exportType="STL",
        tolerance=tolerance,
        angularTolerance=angular_tolerance,
    )
    return output_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and export the 3-inch 4-color openable Pokemon Nest Ball STLs."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate CadQuery geometry and print plate metrics without exporting STLs.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=MODEL_DIR,
        help="Directory for exported binary STL files (default: examples/nest-ball/).",
    )
    parser.add_argument(
        "--green-upgrade-reprint",
        action="store_true",
        help="Export only the 2-part combined upgrade reprint plate (Green-3 Crown + Wedge Coupler) to 3d-printing/output/.",
    )
    args = parser.parse_args(argv)

    validate_parameters()
    if args.green_upgrade_reprint:
        wp = build_green_upgrade_reprint_plate()
        m = inspect_part(wp, "green_upgrade")
        print(
            f"{'green_upgrade':14s} | solids={m['solid_count']:2d} | valid={m['all_valid']} | "
            f"{m['x_len_mm']:.2f} x {m['y_len_mm']:.2f} x {m['z_len_mm']:.2f} mm | "
            f"z_min={m['z_min_mm']:.3f} | ~{m['estimated_pla_g']:.1f} g | A1={m['fits_a1_mini']}"
        )
        if not m["all_valid"] or not m["fits_a1_mini"]:
            raise RuntimeError(f"Validation failed for green_upgrade_reprint: {m}")
        if not args.check:
            out = export_stl(wp, OUTPUT_DIR / GREEN_UPGRADE_REPRINT_STL_NAME)
            print(f"  -> exported {out}")
        return 0
    plates = [
        ("black_plate", BLACK_PLATE_STL_NAME, build_black_plate()),
        ("white_plate", WHITE_PLATE_STL_NAME, build_white_plate()),
        ("green_plate", GREEN_PLATE_STL_NAME, build_green_plate()),
        ("yellow_plate", YELLOW_PLATE_STL_NAME, build_yellow_plate()),
        ("assembly", ASSEMBLY_STL_NAME, build_assembly_model()),
    ]

    total_g = 0.0
    for name, filename, wp in plates:
        m = inspect_part(wp, name)
        if name != "assembly":
            total_g += float(m["estimated_pla_g"])
        print(
            f"{name:14s} | solids={m['solid_count']:2d} | valid={m['all_valid']} | "
            f"{m['x_len_mm']:.2f} x {m['y_len_mm']:.2f} x {m['z_len_mm']:.2f} mm | "
            f"z_min={m['z_min_mm']:.3f} | ~{m['estimated_pla_g']:.1f} g | A1={m['fits_a1_mini']}"
        )
        if not m["all_valid"] or not m["fits_a1_mini"]:
            raise RuntimeError(f"Validation failed for {name}: {m}")
        if not args.check:
            out = export_stl(wp, args.output_dir / filename)
            print(f"  -> exported {out}")

    print(f"Total estimated PLA (all 4 color plates): ~{total_g:.1f} g")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
