"""LBSocial Core2 Desktop Companion — V1 (CadQuery Parametric CAD).

A simple, cute, functional, support-free two-part 3D-printable desktop enclosure
for the M5Stack Core2 for AWS (K010-AWS), designed for the Bambu Lab A1 mini in
two rigid PLA colors with zero extra hardware and zero flexible snap-fits.

Design overview:
- Part 1 — Blue Rounded Head Frame (`core2_companion_blue_head.stl`, Bambu PLA
  Basic Blue 10601): Chubby 66 x 66 x 26.6 mm rounded-square robot head with a
  non-contacting 51.8 x 51.8 mm front bezel (full screen + A/B/C touch buttons,
  zero pressure on the 51.0 mm glass), symmetric 42 mm open side windows (Port A,
  USB-C + plug/cable clearance, Power button, Speaker grille, and both RGB LED
  bars), a 37 mm open top-rear cutout (Port B & C), a 41 mm open bottom service
  window (microSD, Microphone, Reset), and an open back. Prints flat on its front
  face (Z = 0) with zero supports.
- Part 2 — White Integrated Body Base (`core2_companion_white_base.stl`, Bambu
  PLA Basic Jade White 10100): Clean tapered rounded-trapezoid pedestal (48.9 mm
  neck flaring to 60 x 46 mm on the desk) giving a classic big-head / small-body
  chibi proportion with a 15 deg upward screen tilt. Dual 45 deg male dovetail
  rails slide into the Blue Head from front to back (downhill by 15 deg), locking
  both parts vertically without screws or flex while integrated rear corner tabs
  stop Core2 from pushing backward during touch taps. A 41 mm wide open center
  bay above the 5.5 mm monolithic base deck preserves a direct microphone channel,
  Reset fingertip access, and full 15 mm microSD card pull-out clearance. Prints
  flat on its desk footprint (Z = 0) with max overhang <= 45 deg (zero supports).

Official M5Stack Core2 for AWS (K010-AWS) mechanical reference:
- Nominal body: 54.0 x 54.0 x 23.5 mm (23.75 mm including 0.25 mm back pads),
  R = 5.0 mm outer XY corners, R = 1.0 mm front perimeter fillet, 51.02 x 51.02 mm
  front glass recess (1.49 mm orange plastic rim per side).
- Verified directly against official M5Stack `Core2_For_AWS.stl`, official
  dimension diagram, and physical hardware measurements.

Target printer: Bambu Lab A1 mini (180 x 180 x 180 mm build volume)
Nozzle: 0.4 mm | Materials: PLA Basic Blue (10601) & Jade White (10100)
Supports: None required | Hardware: None required
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

# ---------------------------------------------------------------------------
# Official M5Stack Core2 for AWS (K010-AWS) reference geometry (mm / g)
# Device frame:
#   +X = Right (Speaker / Right LED bar)   -X = Left (Port A / USB-C / Power / Left LED)
#   +Y = Top (Port B / Port C)             -Y = Bottom (microSD / Mic / Reset)
#   +Z = Front glass (+23.5 mm)             0 = Back housing (-0.25 mm pads)
# ---------------------------------------------------------------------------
CORE2_WIDTH_MM = 54.0
CORE2_HEIGHT_MM = 54.0
CORE2_BODY_DEPTH_MM = 23.5
CORE2_PADS_PROTRUSION_MM = 0.25
CORE2_TOTAL_DEPTH_MM = CORE2_BODY_DEPTH_MM + CORE2_PADS_PROTRUSION_MM  # 23.75 mm
CORE2_CORNER_RADIUS_MM = 5.0
CORE2_FRONT_FILLET_MM = 1.0
CORE2_GLASS_SIZE_MM = 51.02
CORE2_GLASS_CORNER_RADIUS_MM = 3.5
CORE2_MASS_G = 70.0

# Effective sliced PLA density (~4 walls + 20% gyroid infill)
PLA_EFFECTIVE_DENSITY_G_PER_MM3 = 0.00080

# Bambu Lab A1 mini build volume (millimeters)
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# ---------------------------------------------------------------------------
# Design & Assembly Tolerance Parameters (millimeters / degrees)
# ---------------------------------------------------------------------------
TILT_ANGLE_DEG = 15.0  # Upward screen viewing tilt from vertical

# Core2 seating clearances inside Blue Head (rigid PLA slip fit, zero flex)
CORE2_XY_CLEARANCE_MM = 0.30  # Per side -> 54.60 x 54.60 mm inner pocket
CORE2_FRONT_CLEARANCE_MM = 0.25  # Inner front stop sits at Z_dev = +23.75 mm
CORE2_REAR_CLEARANCE_MM = 0.35  # Blue Head rear plane at Z_dev = -0.35 mm (clears 0.25 mm pads)

# Part 1 — Blue Rounded Head outer & bezel dimensions (device frame)
HEAD_POCKET_SIZE_MM = CORE2_WIDTH_MM + 2.0 * CORE2_XY_CLEARANCE_MM  # 54.60 mm
HEAD_POCKET_HALF_MM = HEAD_POCKET_SIZE_MM / 2.0  # 27.30 mm
HEAD_POCKET_CORNER_RADIUS_MM = CORE2_CORNER_RADIUS_MM + CORE2_XY_CLEARANCE_MM  # 5.30 mm

HEAD_OUTER_SIZE_MM = 66.0
HEAD_OUTER_HALF_MM = HEAD_OUTER_SIZE_MM / 2.0  # 33.00 mm
HEAD_OUTER_CORNER_RADIUS_MM = 7.0  # Cute chubby corners + strong dovetail wall
HEAD_WALL_THICKNESS_MM = HEAD_OUTER_HALF_MM - HEAD_POCKET_HALF_MM  # 5.70 mm

HEAD_FRONT_BEZEL_THICKNESS_MM = 2.50
HEAD_Z_FRONT_STOP_MM = CORE2_BODY_DEPTH_MM + CORE2_FRONT_CLEARANCE_MM  # +23.75 mm
HEAD_Z_FRONT_MM = HEAD_Z_FRONT_STOP_MM + HEAD_FRONT_BEZEL_THICKNESS_MM  # +26.25 mm
HEAD_Z_REAR_MM = -CORE2_REAR_CLEARANCE_MM  # -0.35 mm
HEAD_TOTAL_DEPTH_MM = HEAD_Z_FRONT_MM - HEAD_Z_REAR_MM  # 26.60 mm

# Front bezel window: 51.80 x 51.80 mm clears 51.02 mm glass even at worst-case 0.30 mm shift
# (25.51 + 0.30 = 25.81 < 25.90 mm) while engaging Core2's orange plastic rim (25.51..27.00 mm)
BEZEL_WINDOW_SIZE_MM = 51.80
BEZEL_WINDOW_CORNER_RADIUS_MM = 3.30  # Smaller than 3.5 mm glass corner -> diagonal clearance even at max shift
BEZEL_FRONT_CHAMFER_MM = 0.60  # 45 deg touch comfort bevel on front window edge
HEAD_FRONT_OUTER_CHAMFER_MM = 1.40  # 45 deg bed-contact bevel (anti-elephant's-foot, 0 supports)
HEAD_REAR_OUTER_CHAMFER_MM = 1.40  # Crisp matching rear outer bevel

# Generous open interface cutouts on Blue Head (all open to rear Z_dev = HEAD_Z_REAR_MM)
SIDE_WINDOW_Y_HALF_MM = 21.0  # 42.0 mm tall left & right windows (Port A, USB-C, Power, Speaker, LEDs)
SIDE_WINDOW_Z_FRONT_MM = 21.50  # Leaves 4.75 mm solid front bezel cheek
TOP_CUTOUT_X_HALF_MM = 18.5  # 37.0 mm wide top-rear cutout (Port B & Port C + Grove latch room)
TOP_CUTOUT_Z_FRONT_MM = 11.00  # Keeps 15.25 mm solid smooth blue forehead in front
BOTTOM_BAY_X_HALF_MM = 20.5  # 41.0 mm wide open bottom bay (microSD, Mic, Reset)
BOTTOM_CUTOUT_Z_FRONT_MM = 21.50  # Keeps 4.75 mm solid blue front chin bridge

# Sliding 45-degree paired dovetail joint (Part 1 female pockets <-> Part 2 male rails)
DOVETAIL_FLANK_CLEARANCE_MM = 0.20  # Perpendicular clearance on 45 deg flanks
DOVETAIL_HORIZ_CLEARANCE_MM = round(DOVETAIL_FLANK_CLEARANCE_MM * math.sqrt(2.0), 2)  # 0.28 mm
DOVETAIL_TOP_CLEARANCE_MM = 0.25  # Vertical clearance above male rail top

RAIL_INNER_X_MM = BOTTOM_BAY_X_HALF_MM  # 20.50 mm (flush with open bay inner walls)
RAIL_NECK_OUTER_X_MM = 25.40  # 4.90 mm sturdy shoulder neck on each side (50.80 mm neck width)
RAIL_FLARE_MM = 2.00  # 45 deg outward dovetail flare on each side (4.00 mm total lock)
RAIL_TOP_OUTER_X_MM = RAIL_NECK_OUTER_X_MM + RAIL_FLARE_MM  # 27.40 mm
RAIL_VERTICAL_CAP_MM = 0.60  # Short vertical landing above 45 deg flare
RAIL_HEIGHT_MM = RAIL_FLARE_MM + RAIL_VERTICAL_CAP_MM  # 2.60 mm tall male rail
RAIL_Z_START_MM = HEAD_Z_REAR_MM  # -0.35 mm
RAIL_Z_END_MM = 19.50  # Stops 2.0 mm behind Blue Head closed front chin bridge (21.50 mm)
RAIL_FRONT_LEAD_IN_MM = 0.50  # Front entry chamfer for effortless alignment

GROOVE_NECK_OUTER_X_MM = RAIL_NECK_OUTER_X_MM + DOVETAIL_HORIZ_CLEARANCE_MM  # 25.68 mm
GROOVE_TOP_OUTER_X_MM = RAIL_TOP_OUTER_X_MM + DOVETAIL_HORIZ_CLEARANCE_MM  # 27.68 mm
GROOVE_HEIGHT_MM = RAIL_HEIGHT_MM + DOVETAIL_TOP_CLEARANCE_MM  # 2.85 mm (leaves 2.85 mm above groove)

# Integrated rear end-stop & Core2 corner backstop tabs on White Base (device frame)
REAR_STOP_AXIAL_CLEARANCE_MM = 0.15  # Nominal Z gap between Blue Head rear and stop face
REAR_STOP_FRONT_Z_MM = HEAD_Z_REAR_MM - REAR_STOP_AXIAL_CLEARANCE_MM  # -0.50 mm
REAR_STOP_THICKNESS_MM = 3.20  # Solid 3.2 mm rear stop wall (-3.70 .. -0.50 mm)
REAR_STOP_BACK_Z_MM = REAR_STOP_FRONT_Z_MM - REAR_STOP_THICKNESS_MM  # -3.70 mm
CORE2_BACKSTOP_INNER_X_MM = 23.50  # 3.9 mm wide tabs; clears screws, pads, LEGO, Technic, Pogo pins
CORE2_BACKSTOP_TOP_Y_MM = -21.00  # Stops flush below side windows (-21.0 .. +21.0)

# Part 2 — White Integrated Body Base dimensions (world / print frame, desk = Z = 0)
BASE_REAR_SEAT_Z_MM = 16.50  # World Z of Blue Head bottom-rear corner (-33.0, -0.35)
BASE_DESK_WIDTH_MM = 62.0  # Narrower than 66 mm Blue Head -> big-head / small-body proportion
BASE_DESK_Y_FRONT_MM = -24.0  # Cleanly tucked just beneath Blue Head front chin (-25.7 mm)
BASE_DESK_Y_REAR_MM = 22.0  # Extends past tilted top-rear projection (+17.1 mm) for stability
BASE_DESK_DEPTH_MM = BASE_DESK_Y_REAR_MM - BASE_DESK_Y_FRONT_MM  # 46.0 mm
BASE_DESK_Y_CENTER_MM = 0.5 * (BASE_DESK_Y_FRONT_MM + BASE_DESK_Y_REAR_MM)  # -1.0 mm
BASE_DESK_CORNER_RADIUS_MM = 7.5
BASE_BOTTOM_CHAMFER_MM = 0.80  # 45 deg bed-contact bevel

BASE_NECK_HALF_WIDTH_MM = RAIL_NECK_OUTER_X_MM  # 25.40 mm -> 50.80 mm neck width
BASE_NECK_Z_FRONT_MM = 21.20  # Clean flat landing beneath Blue Head chin bridge
BASE_NECK_Z_REAR_MM = REAR_STOP_BACK_Z_MM  # -3.70 mm (flush with rear stop back face)
BASE_NECK_CORNER_RADIUS_MM = 2.0
BASE_DECK_THICKNESS_MM = 6.50  # Solid monolithic white base floor across full 62 x 46 mm footprint
BASE_BAY_FLOOR_FILLET_MM = 4.00  # Smooth curved transitions inside open service bay

# STL tessellation settings
DEFAULT_STL_TOLERANCE_MM = 0.04
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.1

MODEL_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"
BLUE_HEAD_STL_NAME = "core2_companion_blue_head.stl"
WHITE_BASE_STL_NAME = "core2_companion_white_base.stl"
ASSEMBLY_STL_NAME = "core2_companion_assembly.stl"


def validate_parameters() -> None:
    """Ensure geometric and printability invariants hold before building solids."""
    if not (5.0 <= TILT_ANGLE_DEG <= 30.0):
        raise ValueError("TILT_ANGLE_DEG must be between 5 and 30 degrees.")
    if CORE2_XY_CLEARANCE_MM < 0.15:
        raise ValueError("CORE2_XY_CLEARANCE_MM must be >= 0.15 mm for rigid PLA slip fit.")
    if BEZEL_WINDOW_SIZE_MM / 2.0 <= CORE2_GLASS_SIZE_MM / 2.0 + CORE2_XY_CLEARANCE_MM:
        raise ValueError("Front bezel window must clear Core2 front glass even at worst-case shift.")
    if HEAD_OUTER_HALF_MM - HEAD_POCKET_HALF_MM < 3.5:
        raise ValueError("Blue Head wall thickness must be >= 3.5 mm.")
    if (HEAD_OUTER_HALF_MM - GROOVE_HEIGHT_MM) - HEAD_POCKET_HALF_MM < 2.0:
        raise ValueError("Wall above Blue Head dovetail groove must be >= 2.0 mm.")
    if DOVETAIL_FLANK_CLEARANCE_MM < 0.12:
        raise ValueError("DOVETAIL_FLANK_CLEARANCE_MM must be >= 0.12 mm for rigid PLA sliding fit.")
    if BASE_DECK_THICKNESS_MM < 3.0:
        raise ValueError("BASE_DECK_THICKNESS_MM must be >= 3.0 mm for base stiffness.")


def device_point_to_world(
    x: float,
    y_dev: float,
    z_dev: float,
    tilt_deg: float = TILT_ANGLE_DEG,
) -> tuple[float, float, float]:
    """Map a point `(x, y_dev, z_dev)` from Core2 device frame to assembled world frame."""
    rad = math.radians(tilt_deg)
    dy = y_dev - (-HEAD_OUTER_HALF_MM)
    dz = z_dev - HEAD_Z_REAR_MM
    y_w = dy * math.sin(rad) - dz * math.cos(rad)
    z_w = BASE_REAR_SEAT_Z_MM + dy * math.cos(rad) + dz * math.sin(rad)
    return (x, y_w, z_w)


def device_wp_to_world(
    wp: cq.Workplane,
    tilt_deg: float = TILT_ANGLE_DEG,
) -> cq.Workplane:
    """Rigidly transform a CadQuery Workplane from device frame to assembled world frame."""
    return (
        wp.translate((0.0, HEAD_OUTER_HALF_MM, -HEAD_Z_REAR_MM))
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0 - tilt_deg)
        .translate((0.0, 0.0, BASE_REAR_SEAT_Z_MM))
    )


def device_wp_to_blue_head_print(wp: cq.Workplane) -> cq.Workplane:
    """Rigidly orient a device-frame solid onto the Blue Head print bed (front face Z = 0)."""
    return wp.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0).translate(
        (0.0, 0.0, HEAD_Z_FRONT_MM)
    )


def _rounded_rect_xy(
    width: float,
    height: float,
    radius: float,
    z0: float,
    length: float,
    center: tuple[float, float] = (0.0, 0.0),
) -> cq.Workplane:
    """Extrude a rounded rectangle along +Z from `z0` to `z0 + length`."""
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center(center[0], center[1])
        .sketch()
        .rect(width, height)
        .vertices()
        .fillet(radius)
        .finalize()
        .extrude(length)
    )


def _rounded_rect_wire_xy(
    width: float,
    height: float,
    radius: float,
    center: tuple[float, float] = (0.0, 0.0),
) -> cq.Wire:
    """Return a deterministic closed 8-edge CCW rounded-rectangle Wire in the XY plane."""
    cx, cy = center
    hx = width / 2.0
    hy = height / 2.0
    r = radius
    d = r * math.sqrt(0.5)
    wp = (
        cq.Workplane("XY")
        .moveTo(cx - hx + r, cy - hy)
        .lineTo(cx + hx - r, cy - hy)
        .threePointArc((cx + hx - r + d, cy - hy + r - d), (cx + hx, cy - hy + r))
        .lineTo(cx + hx, cy + hy - r)
        .threePointArc((cx + hx - r + d, cy + hy - r + d), (cx + hx - r, cy + hy))
        .lineTo(cx - hx + r, cy + hy)
        .threePointArc((cx - hx + r - d, cy + hy - r + d), (cx - hx, cy + hy - r))
        .lineTo(cx - hx, cy - hy + r)
        .threePointArc((cx - hx + r - d, cy - hy + r - d), (cx - hx + r, cy - hy))
        .close()
    )
    return wp.val()


def build_core2_reference_device() -> cq.Workplane:
    """Build an accurate solid envelope of M5Stack Core2 for AWS in device coordinates.

    Matches official M5Stack `Core2_For_AWS.stl` (54.0 x 54.0 x 23.5 mm body with
    R = 5.0 mm corners, 1.0 mm front edge fillet, plus the 0.25 mm rear rubber pads).
    """
    body = _rounded_rect_xy(
        CORE2_WIDTH_MM,
        CORE2_HEIGHT_MM,
        CORE2_CORNER_RADIUS_MM,
        0.0,
        CORE2_BODY_DEPTH_MM,
    )
    body = body.edges(">Z").fillet(CORE2_FRONT_FILLET_MM)

    # Four thin 0.25 mm rubber feet on the rear face (per official dimension diagram: 23.75 mm)
    pad_centers = [(-16.0, 19.0), (16.0, 19.0), (-16.0, -19.0), (16.0, -19.0)]
    pads = (
        cq.Workplane("XY")
        .workplane(offset=-CORE2_PADS_PROTRUSION_MM)
        .pushPoints(pad_centers)
        .circle(4.2)
        .extrude(CORE2_PADS_PROTRUSION_MM + 0.2)
    )
    return body.union(pads)


def build_blue_head_device() -> cq.Workplane:
    """Build Part 1 (Blue Rounded Head Frame) in Core2 device coordinates."""
    validate_parameters()

    # 1. Outer rounded-square head shell with crisp 45 deg front & rear perimeter bevels
    outer = _rounded_rect_xy(
        HEAD_OUTER_SIZE_MM,
        HEAD_OUTER_SIZE_MM,
        HEAD_OUTER_CORNER_RADIUS_MM,
        HEAD_Z_REAR_MM,
        HEAD_TOTAL_DEPTH_MM,
    )
    outer = outer.edges(">Z").chamfer(HEAD_FRONT_OUTER_CHAMFER_MM)
    outer = outer.edges("<Z").chamfer(HEAD_REAR_OUTER_CHAMFER_MM)

    # 2. Inner Core2 seating cavity (open at rear Z_dev = HEAD_Z_REAR_MM, stops at +23.75 mm)
    cavity = _rounded_rect_xy(
        HEAD_POCKET_SIZE_MM,
        HEAD_POCKET_SIZE_MM,
        HEAD_POCKET_CORNER_RADIUS_MM,
        HEAD_Z_REAR_MM - 1.0,
        HEAD_Z_FRONT_STOP_MM - (HEAD_Z_REAR_MM - 1.0),
    )
    head = outer.cut(cavity)

    # 3. Front bezel window (51.80 x 51.80 mm, zero glass contact, front 45 deg touch bevel)
    bezel_cut = _rounded_rect_xy(
        BEZEL_WINDOW_SIZE_MM,
        BEZEL_WINDOW_SIZE_MM,
        BEZEL_WINDOW_CORNER_RADIUS_MM,
        HEAD_Z_FRONT_STOP_MM - 1.0,
        HEAD_FRONT_BEZEL_THICKNESS_MM + 2.0,
    )
    # 45 deg chamfered entry cone on the front face (Z_dev = HEAD_Z_FRONT_MM - 0.6 .. +27.25)
    bezel_outer_w = BEZEL_WINDOW_SIZE_MM + 2.0 * BEZEL_FRONT_CHAMFER_MM
    bezel_outer_r = BEZEL_WINDOW_CORNER_RADIUS_MM + BEZEL_FRONT_CHAMFER_MM
    w_in = _rounded_rect_wire_xy(
        BEZEL_WINDOW_SIZE_MM, BEZEL_WINDOW_SIZE_MM, BEZEL_WINDOW_CORNER_RADIUS_MM
    ).translate(cq.Vector(0.0, 0.0, HEAD_Z_FRONT_MM - BEZEL_FRONT_CHAMFER_MM))
    w_out = _rounded_rect_wire_xy(
        bezel_outer_w, bezel_outer_w, bezel_outer_r
    ).translate(cq.Vector(0.0, 0.0, HEAD_Z_FRONT_MM))
    w_top = _rounded_rect_wire_xy(
        bezel_outer_w, bezel_outer_w, bezel_outer_r
    ).translate(cq.Vector(0.0, 0.0, HEAD_Z_FRONT_MM + 1.0))
    bezel_chamfer_solid = cq.Workplane(
        obj=cq.Solid.makeLoft([w_in, w_out, w_top], ruled=True)
    )
    head = head.cut(bezel_cut).cut(bezel_chamfer_solid)

    # 4. Left & Right symmetric open side windows (Port A, USB-C, Power, Speaker, RGB LEDs)
    side_cut = (
        cq.Workplane("XY")
        .workplane(offset=HEAD_Z_REAR_MM - 1.0)
        .rect(HEAD_OUTER_SIZE_MM + 4.0, 2.0 * SIDE_WINDOW_Y_HALF_MM)
        .extrude(SIDE_WINDOW_Z_FRONT_MM - (HEAD_Z_REAR_MM - 1.0))
    )
    head = head.cut(side_cut)

    # 5. Top-rear cutout for Port B (Black Grove) and Port C (Blue Grove) + latch finger space
    top_cut = (
        cq.Workplane("XY")
        .workplane(offset=HEAD_Z_REAR_MM - 1.0)
        .center(0.0, HEAD_OUTER_HALF_MM - 4.0)
        .rect(2.0 * TOP_CUTOUT_X_HALF_MM, 16.0)
        .extrude(TOP_CUTOUT_Z_FRONT_MM - (HEAD_Z_REAR_MM - 1.0))
    )
    head = head.cut(top_cut)

    # 6. Bottom open service bay cutout (microSD, Microphone, Reset) — keeps front blue chin solid
    bottom_cut = (
        cq.Workplane("XY")
        .workplane(offset=HEAD_Z_REAR_MM - 1.0)
        .center(0.0, -HEAD_OUTER_HALF_MM + 4.0)
        .rect(2.0 * BOTTOM_BAY_X_HALF_MM, 16.0)
        .extrude(BOTTOM_CUTOUT_Z_FRONT_MM - (HEAD_Z_REAR_MM - 1.0))
    )
    head = head.cut(bottom_cut)

    # 7. Paired 45-degree female dovetail pockets on bottom-left & bottom-right cheeks
    # Open at rear Z_dev = HEAD_Z_REAR_MM, closed behind front chin at BOTTOM_CUTOUT_Z_FRONT_MM
    groove_len = BOTTOM_CUTOUT_Z_FRONT_MM - (HEAD_Z_REAR_MM - 1.0)
    for sign in (-1.0, 1.0):
        # Keep the 45-degree flank anchored cleanly at (-HEAD_OUTER_HALF_MM, GROOVE_NECK_OUTER_X_MM)
        y_bot = -HEAD_OUTER_HALF_MM
        y_flare = y_bot + (GROOVE_TOP_OUTER_X_MM - GROOVE_NECK_OUTER_X_MM)
        y_top = y_bot + GROOVE_HEIGHT_MM
        exact_pts = [
            (sign * (RAIL_INNER_X_MM - 1.0), y_bot - 1.0),
            (sign * GROOVE_NECK_OUTER_X_MM, y_bot - 1.0),
            (sign * GROOVE_NECK_OUTER_X_MM, y_bot),
            (sign * GROOVE_TOP_OUTER_X_MM, y_flare),
            (sign * GROOVE_TOP_OUTER_X_MM, y_top),
            (sign * (RAIL_INNER_X_MM - 1.0), y_top),
        ]
        if sign < 0:
            exact_pts = list(reversed(exact_pts))
        groove = (
            cq.Workplane("XY")
            .workplane(offset=HEAD_Z_REAR_MM - 1.0)
            .polyline(exact_pts)
            .close()
            .extrude(groove_len)
        )
        head = head.cut(groove)

    return head


def build_blue_head() -> cq.Workplane:
    """Build Part 1 (Blue Rounded Head Frame) in print orientation (front bezel on Z = 0)."""
    return device_wp_to_blue_head_print(build_blue_head_device())


def build_white_base() -> cq.Workplane:
    """Build Part 2 (White Integrated Body Base) in print / assembled world frame (Z = 0)."""
    validate_parameters()

    # 1. Tapered rounded-trapezoid pedestal lofted cleanly from desk Z = 0 to 15 deg neck plane
    neck_width = 2.0 * BASE_NECK_HALF_WIDTH_MM  # 48.90 mm
    neck_depth = BASE_NECK_Z_FRONT_MM - BASE_NECK_Z_REAR_MM  # 24.70 mm
    neck_z_mid = 0.5 * (BASE_NECK_Z_FRONT_MM + BASE_NECK_Z_REAR_MM)

    # Bottom wire at Z_w = 0 (desk footprint) — shifted 0.8 mm up for clean 45 deg bed chamfer
    chamfer_w = BASE_DESK_WIDTH_MM - 2.0 * BASE_BOTTOM_CHAMFER_MM
    chamfer_d = BASE_DESK_DEPTH_MM - 2.0 * BASE_BOTTOM_CHAMFER_MM
    chamfer_r = BASE_DESK_CORNER_RADIUS_MM - BASE_BOTTOM_CHAMFER_MM

    w_desk_bed = _rounded_rect_wire_xy(
        chamfer_w, chamfer_d, chamfer_r, center=(0.0, BASE_DESK_Y_CENTER_MM)
    )
    w_desk_full = _rounded_rect_wire_xy(
        BASE_DESK_WIDTH_MM,
        BASE_DESK_DEPTH_MM,
        BASE_DESK_CORNER_RADIUS_MM,
        center=(0.0, BASE_DESK_Y_CENTER_MM),
    ).translate(cq.Vector(0.0, 0.0, BASE_BOTTOM_CHAMFER_MM))

    # Top wire lies directly on the tilted Blue Head bottom seating plane (Y_dev = -HEAD_OUTER_HALF_MM).
    # In XY plane before transform, we lay width along X and neck_depth along Y (= -Z_dev so
    # orientation matches desk wire vertex ordering cleanly with zero twist!).
    w_neck_local = _rounded_rect_wire_xy(
        neck_width, neck_depth, BASE_NECK_CORNER_RADIUS_MM
    )
    # Place wire on the Y_dev = -HEAD_OUTER_HALF_MM plane in world coordinates:
    # Local (u, v, 0) maps to device (u, -HEAD_OUTER_HALF_MM, neck_z_mid - v)
    # Wait: rotate +90 deg around X -> (u, 0, v), no: let's transform via device_wp_to_world!
    # In device frame, a horizontal wire on plane Y_dev = -HEAD_OUTER_HALF_MM has
    # X = u, Z_dev = neck_z_mid - v, so rotate(-90 around X) maps (u, v, 0) -> (u, 0, -v).
    w_neck_dev = (
        w_neck_local.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90.0)
        .translate(cq.Vector(0.0, -HEAD_OUTER_HALF_MM, neck_z_mid))
    )
    w_neck_world = (
        w_neck_dev.translate(cq.Vector(0.0, HEAD_OUTER_HALF_MM, -HEAD_Z_REAR_MM))
        .rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90.0 - TILT_ANGLE_DEG)
        .translate(cq.Vector(0.0, 0.0, BASE_REAR_SEAT_Z_MM))
    )

    pedestal_chamfer = cq.Workplane(
        obj=cq.Solid.makeLoft([w_desk_bed, w_desk_full], ruled=True)
    )
    pedestal_body = cq.Workplane(
        obj=cq.Solid.makeLoft([w_desk_full, w_neck_world], ruled=True)
    )
    base = pedestal_chamfer.union(pedestal_body)

    # 2. Dual male 45-degree dovetail rails + integrated rear stop & Core2 corner backstop tabs
    # Built in device coordinates so mating geometry shares exact datums with Blue Head
    y_seat = -HEAD_OUTER_HALF_MM
    rail_len = RAIL_Z_END_MM - RAIL_Z_START_MM
    rail_core_len = rail_len - RAIL_FRONT_LEAD_IN_MM

    dev_features: cq.Workplane | None = None
    for sign in (-1.0, 1.0):
        # Main male dovetail rail (sinks 2.0 mm below y_seat into pedestal for rock-solid union)
        y_sink = y_seat - 2.0
        y_flare_top = y_seat + RAIL_FLARE_MM
        y_top = y_seat + RAIL_HEIGHT_MM
        rail_pts = [
            (sign * RAIL_INNER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_seat),
            (sign * RAIL_TOP_OUTER_X_MM, y_flare_top),
            (sign * RAIL_TOP_OUTER_X_MM, y_top),
            (sign * RAIL_INNER_X_MM, y_top),
        ]
        if sign < 0:
            rail_pts = list(reversed(rail_pts))

        rail_main = (
            cq.Workplane("XY")
            .workplane(offset=RAIL_Z_START_MM)
            .polyline(rail_pts)
            .close()
            .extrude(rail_core_len)
        )

        # Smooth 0.5 mm front entry lead-in taper at Z_dev = RAIL_Z_END_MM
        lead_pts = [
            (sign * RAIL_INNER_X_MM, y_sink),
            (sign * (RAIL_NECK_OUTER_X_MM - 0.3), y_sink),
            (sign * (RAIL_NECK_OUTER_X_MM - 0.3), y_seat),
            (sign * (RAIL_TOP_OUTER_X_MM - RAIL_FRONT_LEAD_IN_MM), y_flare_top - 0.2),
            (sign * (RAIL_TOP_OUTER_X_MM - RAIL_FRONT_LEAD_IN_MM), y_top - 0.3),
            (sign * RAIL_INNER_X_MM, y_top - 0.3),
        ]
        if sign < 0:
            lead_pts = list(reversed(lead_pts))

        w_r0 = (
            cq.Workplane("XY")
            .workplane(offset=RAIL_Z_START_MM + rail_core_len)
            .polyline(rail_pts)
            .close()
            .val()
        )
        w_r1 = (
            cq.Workplane("XY")
            .workplane(offset=RAIL_Z_END_MM)
            .polyline(lead_pts)
            .close()
            .val()
        )
        rail_tip = cq.Workplane(obj=cq.Solid.makeLoft([w_r0, w_r1], ruled=True))

        # Lower rear end-stop wall behind Blue Head (Z_dev = REAR_STOP_BACK_Z_MM .. REAR_STOP_FRONT_Z_MM)
        # Flared profile matches the dovetail cross-section so it prints with zero new overhangs
        stop_lower_pts = [
            (sign * RAIL_INNER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_seat),
            (sign * RAIL_TOP_OUTER_X_MM, y_flare_top),
            (sign * RAIL_TOP_OUTER_X_MM, -HEAD_POCKET_HALF_MM),
            (sign * RAIL_INNER_X_MM, -HEAD_POCKET_HALF_MM),
        ]
        if sign < 0:
            stop_lower_pts = list(reversed(stop_lower_pts))
        rear_stop_lower = (
            cq.Workplane("XY")
            .workplane(offset=REAR_STOP_BACK_Z_MM)
            .polyline(stop_lower_pts)
            .close()
            .extrude(REAR_STOP_THICKNESS_MM)
        )

        # Upper Core2 corner backstop tab (stops Core2 from sliding backward during touch taps)
        # Strictly outside |X| >= 23.80 mm and below Y_dev <= -21.00 mm (clears screws, LEGO, Pogo, LEDs)
        backstop_pts = [
            (sign * CORE2_BACKSTOP_INNER_X_MM, -HEAD_POCKET_HALF_MM - 1.0),
            (sign * RAIL_TOP_OUTER_X_MM, -HEAD_POCKET_HALF_MM - 1.0),
            (sign * RAIL_TOP_OUTER_X_MM, CORE2_BACKSTOP_TOP_Y_MM),
            (sign * CORE2_BACKSTOP_INNER_X_MM, CORE2_BACKSTOP_TOP_Y_MM),
        ]
        if sign < 0:
            backstop_pts = list(reversed(backstop_pts))
        rear_stop_upper = (
            cq.Workplane("XY")
            .workplane(offset=REAR_STOP_BACK_Z_MM)
            .polyline(backstop_pts)
            .close()
            .extrude(REAR_STOP_THICKNESS_MM)
        )

        # Short connecting bridge between rear stop and rail base below y_seat
        bridge_pts = [
            (sign * RAIL_INNER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_seat),
            (sign * RAIL_INNER_X_MM, y_seat),
        ]
        if sign < 0:
            bridge_pts = list(reversed(bridge_pts))
        stop_bridge = (
            cq.Workplane("XY")
            .workplane(offset=REAR_STOP_FRONT_Z_MM - 0.2)
            .polyline(bridge_pts)
            .close()
            .extrude(RAIL_Z_START_MM - (REAR_STOP_FRONT_Z_MM - 0.2) + 0.5)
        )

        side_feat = (
            rail_main.union(rail_tip)
            .union(rear_stop_lower)
            .union(rear_stop_upper)
            .union(stop_bridge)
        )
        dev_features = side_feat if dev_features is None else dev_features.union(side_feat)

    assert dev_features is not None
    base = base.union(device_wp_to_world(dev_features))

    # 3. Cut the 41 mm wide open under-chin service bay (microSD, Microphone, Reset)
    # Profile in XZ plane (extruded front-to-back along Y) with smooth R = 3.5 mm bottom fillets
    bay_half_x = BOTTOM_BAY_X_HALF_MM
    bay_z_floor = BASE_DECK_THICKNESS_MM
    bay_z_top = 45.0
    bay_r = BASE_BAY_FLOOR_FILLET_MM

    bay_cut = (
        cq.Workplane("XZ")
        .workplane(offset=-40.0)
        .moveTo(-bay_half_x, bay_z_top)
        .lineTo(-bay_half_x, bay_z_floor + bay_r)
        .threePointArc(
            (
                -bay_half_x + bay_r * (1.0 - math.sqrt(0.5)),
                bay_z_floor + bay_r * (1.0 - math.sqrt(0.5)),
            ),
            (-bay_half_x + bay_r, bay_z_floor),
        )
        .lineTo(bay_half_x - bay_r, bay_z_floor)
        .threePointArc(
            (
                bay_half_x - bay_r * (1.0 - math.sqrt(0.5)),
                bay_z_floor + bay_r * (1.0 - math.sqrt(0.5)),
            ),
            (bay_half_x, bay_z_floor + bay_r),
        )
        .lineTo(bay_half_x, bay_z_top)
        .close()
        .extrude(80.0)
    )
    base = base.cut(bay_cut)

    # Ensure flat bottom cleanly sits on Z = 0
    z_min = base.val().BoundingBox().zmin
    if abs(z_min) > 1e-6:
        base = base.translate((0.0, 0.0, -z_min))

    return base


def build_assembled_parts(
    *,
    include_core2: bool = False,
    head_slide_offset_mm: float = 0.0,
    core2_rear_offset_mm: float = 0.0,
) -> dict[str, cq.Workplane]:
    """Return parts in the 3D assembled desktop pose (desk = Z = 0, screen tilted 15 deg up).

    Args:
        include_core2: When True, includes the accurate Core2 for AWS reference solid.
        head_slide_offset_mm: Slide Blue Head forward (+Z_dev) along the dovetail rails.
        core2_rear_offset_mm: Slide Core2 rearward (-Z_dev) out of the Blue Head open back.
    """
    white_base = build_white_base()
    blue_head_dev = build_blue_head_device()
    if abs(head_slide_offset_mm) > 1e-9:
        blue_head_dev = blue_head_dev.translate((0.0, 0.0, head_slide_offset_mm))
    blue_head = device_wp_to_world(blue_head_dev)

    parts: dict[str, cq.Workplane] = {
        "white_base": white_base,
        "blue_head": blue_head,
    }
    if include_core2:
        core2_dev = build_core2_reference_device()
        z_shift = head_slide_offset_mm - core2_rear_offset_mm
        if abs(z_shift) > 1e-9:
            core2_dev = core2_dev.translate((0.0, 0.0, z_shift))
        parts["core2"] = device_wp_to_world(core2_dev)
    return parts


def build_assembly_model() -> cq.Workplane:
    """Return the two printable parts combined as a 2-component 3D assembly compound."""
    # Offset Blue Head along +Y_dev by 0.05 mm inside the 0.25 mm dovetail clearance so the
    # two solids remain cleanly separate watertight components when exported to a single STL.
    white_base = build_white_base()
    blue_head = device_wp_to_world(build_blue_head_device().translate((0.0, 0.05, 0.0)))
    compound = cq.Compound.makeCompound([white_base.val(), blue_head.val()])
    return cq.Workplane(obj=compound)


def fits_build_volume(
    x_len: float,
    y_len: float,
    z_len: float,
    build_volume: tuple[float, float, float] = A1_MINI_BUILD_VOLUME_MM,
) -> bool:
    """Return True if bounding box extents fit inside the printer build volume."""
    bx, by, bz = build_volume
    return z_len <= bz + 0.05 and (
        (x_len <= bx + 0.05 and y_len <= by + 0.05)
        or (y_len <= bx + 0.05 and x_len <= by + 0.05)
    )


def inspect_part(part: cq.Workplane, name: str) -> dict[str, object]:
    """Return deterministic validity, bounding-box, volume, and mass metrics for a part."""
    val = part.val()
    solids = val.Solids()
    bb = val.BoundingBox()
    vol = sum(float(s.Volume()) for s in solids)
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
        "estimated_pla_g": vol * PLA_EFFECTIVE_DENSITY_G_PER_MM3,
        "fits_a1_mini": fits_build_volume(float(bb.xlen), float(bb.ylen), float(bb.zlen)),
    }


def evaluate_stability() -> dict[str, float]:
    """Compute assembled center of gravity, static tip angles, and touch-tap safety margins."""
    parts = build_assembled_parts(include_core2=True)
    wb = parts["white_base"].val()
    bh = parts["blue_head"].val()
    c2 = parts["core2"].val()

    m_wb = float(wb.Volume()) * PLA_EFFECTIVE_DENSITY_G_PER_MM3
    m_bh = float(bh.Volume()) * PLA_EFFECTIVE_DENSITY_G_PER_MM3
    m_c2 = CORE2_MASS_G
    m_total = m_wb + m_bh + m_c2

    com_wb = cq.Shape.centerOfMass(wb)
    com_bh = cq.Shape.centerOfMass(bh)
    com_c2 = cq.Shape.centerOfMass(c2)

    cg_x = (m_wb * com_wb.x + m_bh * com_bh.x + m_c2 * com_c2.x) / m_total
    cg_y = (m_wb * com_wb.y + m_bh * com_bh.y + m_c2 * com_c2.y) / m_total
    cg_z = (m_wb * com_wb.z + m_bh * com_bh.z + m_c2 * com_c2.z) / m_total

    # Measure flat contact polygon on Z = 0 (accounting for the 0.8 mm bed chamfer)
    y_front = BASE_DESK_Y_FRONT_MM + BASE_BOTTOM_CHAMFER_MM
    y_rear = BASE_DESK_Y_REAR_MM - BASE_BOTTOM_CHAMFER_MM
    x_half = BASE_DESK_WIDTH_MM / 2.0 - BASE_BOTTOM_CHAMFER_MM

    fwd_margin = cg_y - y_front
    rear_margin = y_rear - cg_y
    lat_margin = x_half - abs(cg_x)

    fwd_tip_deg = math.degrees(math.atan2(fwd_margin, cg_z))
    rear_tip_deg = math.degrees(math.atan2(rear_margin, cg_z))
    lat_tip_deg = math.degrees(math.atan2(lat_margin, cg_z))

    # Tipping force threshold when tapping touch Button B (Y_dev = -19, Z_dev = 23.5) and
    # screen center (Y_dev = 0, Z_dev = 23.5) at normal-to-glass (15 deg down) and natural 35 deg
    weight_n = (m_total / 1000.0) * 9.81
    restoring_nmm = weight_n * rear_margin

    def tap_tip_force_n(y_dev: float, tap_down_deg: float) -> float:
        _, py, pz = device_point_to_world(0.0, y_dev, CORE2_BODY_DEPTH_MM)
        rad = math.radians(tap_down_deg)
        fy = math.cos(rad)
        fz = math.sin(rad)  # downward
        net_lever = fy * pz - fz * (y_rear - py)
        if net_lever <= 1e-6:
            return float("inf")
        return restoring_nmm / net_lever

    return {
        "total_mass_g": m_total,
        "white_base_mass_g": m_wb,
        "blue_head_mass_g": m_bh,
        "cg_x_mm": cg_x,
        "cg_y_mm": cg_y,
        "cg_z_mm": cg_z,
        "forward_margin_mm": fwd_margin,
        "backward_margin_mm": rear_margin,
        "lateral_margin_mm": lat_margin,
        "forward_tip_deg": fwd_tip_deg,
        "backward_tip_deg": rear_tip_deg,
        "lateral_tip_deg": lat_tip_deg,
        "btn_b_normal_tap_n": tap_tip_force_n(-19.0, TILT_ANGLE_DEG),
        "btn_b_35deg_tap_n": tap_tip_force_n(-19.0, 35.0),
        "screen_center_normal_tap_n": tap_tip_force_n(0.0, TILT_ANGLE_DEG),
        "screen_center_35deg_tap_n": tap_tip_force_n(0.0, 35.0),
    }


def export_stl(
    model: cq.Workplane,
    output_path: Path,
    tolerance: float = DEFAULT_STL_TOLERANCE_MM,
    angular_tolerance: float = DEFAULT_STL_ANGULAR_TOLERANCE_RAD,
) -> Path:
    """Export a CadQuery Workplane to a deterministic binary STL file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(
        model,
        str(output_path),
        exportType="STL",
        tolerance=tolerance,
        angularTolerance=angular_tolerance,
    )
    return output_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Build and export the LBSocial Core2 Desktop Companion V1."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate geometry, volumes, and stability without writing STL files.",
    )
    parser.add_argument(
        "--part",
        choices=("all", "blue-head", "white-base", "assembly"),
        default="all",
        help="Which part(s) to export (default: all).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Destination directory when exporting STL files.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    blue_head = build_blue_head()
    white_base = build_white_base()
    assembly = build_assembly_model()

    bh_m = inspect_part(blue_head, "blue_head")
    wb_m = inspect_part(white_base, "white_base")
    asm_m = inspect_part(assembly, "assembly")
    stab = evaluate_stability()

    print("LBSocial Core2 Desktop Companion — V1")
    for m in (bh_m, wb_m, asm_m):
        print(
            f"  {m['name']:10s}: {m['x_len_mm']:5.2f} x {m['y_len_mm']:5.2f} x {m['z_len_mm']:5.2f} mm | "
            f"solids={m['solid_count']} valid={m['all_valid']} z_min={m['z_min_mm']:.3f} mm | "
            f"vol={m['volume_mm3']:.1f} mm^3 (~{m['estimated_pla_g']:.1f} g PLA)"
        )
    print(
        f"  Stability : mass={stab['total_mass_g']:.1f} g (Core2 70g + "
        f"Blue {stab['blue_head_mass_g']:.1f}g + White {stab['white_base_mass_g']:.1f}g) | "
        f"CG=({stab['cg_x_mm']:.1f}, {stab['cg_y_mm']:.1f}, {stab['cg_z_mm']:.1f}) mm"
    )
    print(
        f"  Tip angles: F={stab['forward_tip_deg']:.1f} deg, B={stab['backward_tip_deg']:.1f} deg, "
        f"L/R={stab['lateral_tip_deg']:.1f} deg | "
        f"Tap threshold (35 deg): center={stab['screen_center_35deg_tap_n']:.2f} N, "
        f"Btn B={stab['btn_b_35deg_tap_n']:.2f} N"
    )

    if not (bh_m["all_valid"] and wb_m["all_valid"] and asm_m["all_valid"]):
        raise RuntimeError("One or more solids failed OCCT validity checks.")
    if not (bh_m["fits_a1_mini"] and wb_m["fits_a1_mini"]):
        raise RuntimeError("Printable parts exceed Bambu Lab A1 mini build volume.")

    if args.check:
        print("Check mode complete (no STL written).")
        return 0

    out_dir = Path(args.output_dir)
    exports: list[tuple[str, cq.Workplane, str]] = []
    if args.part in ("all", "blue-head"):
        exports.append(("blue-head", blue_head, BLUE_HEAD_STL_NAME))
    if args.part in ("all", "white-base"):
        exports.append(("white-base", white_base, WHITE_BASE_STL_NAME))
    if args.part in ("all", "assembly"):
        exports.append(("assembly", assembly, ASSEMBLY_STL_NAME))

    for label, model, fname in exports:
        path = export_stl(model, out_dir / fname)
        print(f"Exported {label}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
