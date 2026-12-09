"""LBSocial Core2 Desktop Companion (CadQuery parametric CAD), V2 product form.

A simple, cute, functional, support-free two-part 3D-printable desktop enclosure
for the M5Stack Core2 for AWS (K010-AWS), designed for the Bambu Lab A1 mini in
two rigid PLA colors with zero extra hardware and zero flexible snap-fits.

V2 product-form revision (PR #19 Product Design & Simplicity Review):
- Head silhouette: a 68 x 68 mm robot helmet with large R18 top corners, compact
  R8 jaw corners, a soft rounded front edge (R6 arc ending in a 45 deg print-safe
  bevel), and a rounded rear edge, replacing the 66 mm square R7 bezel.
- Side profile: the side openings are enclosed rounded windows (R5 rear / R6.5
  front corners) with a continuous rear rail, so the head reads as a single
  helmet instead of separate upper and lower corner brackets.
- Body: a fuller, rear-closed white body with a gentle flared foot. The visible
  body is ~51-54 mm wide under a 68 mm head, while the 62 x 46 mm desk footprint
  (and therefore stability) is unchanged. The under-chin service area is a
  front-open rounded pocket instead of a see-through arch.

Unchanged, previously validated functional baseline:
- Core2 pocket (0.30 mm per side), 51.80 mm zero-pressure front bezel window,
  0.25 / 0.10 mm depth clearances, open rear for Core2 slide-in.
- Paired 45 deg sliding dovetail (0.20 mm flank clearance), rear end-stop,
  Core2 corner backstop tabs, 15 deg upward screen tilt, and all interface
  keep-outs (USB-C plug, Port A/B/C, Power, Reset, microSD pull-out, microphone,
  speaker, LED bars, LEGO/Technic/M3/Pogo rear features).

Official M5Stack Core2 for AWS (K010-AWS) mechanical reference:
- Nominal body: 54.0 x 54.0 x 23.5 mm (23.75 mm including 0.25 mm back pads),
  R = 5.0 mm outer XY corners, R = 1.0 mm front perimeter fillet, 51.02 x 51.02 mm
  front glass (R = 3.5 mm).

Target printer: Bambu Lab A1 mini (180 x 180 x 180 mm build volume)
Nozzle: 0.4 mm | Materials: PLA Basic Blue (10601) & Jade White (10100)
Supports: None required | Hardware: None required
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Callable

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

# Slicer-style PLA mass estimate: solid perimeter shell + sparse infill core
PLA_DENSITY_G_PER_MM3 = 0.00124
SHELL_THICKNESS_MM = 1.4  # ~4 walls (1.6 mm) / top-bottom skins averaged
INFILL_FRACTION = 0.20

# Bambu Lab A1 mini build volume (millimeters)
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# ---------------------------------------------------------------------------
# Design & Assembly Tolerance Parameters (millimeters / degrees)
# ---------------------------------------------------------------------------
TILT_ANGLE_DEG = 15.0  # Upward screen viewing tilt from vertical

# Core2 seating clearances inside Blue Head (rigid PLA slip fit, zero flex) - unchanged from V1
CORE2_XY_CLEARANCE_MM = 0.30  # Per side -> 54.60 x 54.60 mm inner pocket
CORE2_FRONT_CLEARANCE_MM = 0.25  # Inner front stop sits at Z_dev = +23.75 mm
CORE2_REAR_CLEARANCE_MM = 0.35  # Blue Head rear plane at Z_dev = -0.35 mm (clears 0.25 mm pads)

HEAD_POCKET_SIZE_MM = CORE2_WIDTH_MM + 2.0 * CORE2_XY_CLEARANCE_MM  # 54.60 mm
HEAD_POCKET_HALF_MM = HEAD_POCKET_SIZE_MM / 2.0  # 27.30 mm
HEAD_POCKET_CORNER_RADIUS_MM = CORE2_CORNER_RADIUS_MM + CORE2_XY_CLEARANCE_MM  # 5.30 mm

# Part 1 - Blue Helmet Head outer form (device frame). V2 helmet silhouette.
HEAD_SEAT_Y_MM = 33.0  # Bottom seating plane at Y_dev = -33.0 mm (dovetail datum, unchanged)
HEAD_HALF_X_MM = 34.0  # 68.0 mm wide helmet (6.7 mm side walls)
HEAD_TOP_Y_MM = 35.0  # 7.7 mm forehead; total head height 68.0 mm
HEAD_TOP_CORNER_RADIUS_MM = 18.0  # Large rounded helmet dome corners
HEAD_BOTTOM_CORNER_RADIUS_MM = 8.0  # Compact jaw corners that keep the dovetail walls solid
HEAD_FRONT_ROUND_RADIUS_MM = 6.0  # Soft rounded front edge
HEAD_FRONT_INSET_MM = 2.0  # Front-face inset; the arc ends in a 45 deg print-safe bevel
HEAD_REAR_ROUND_RADIUS_MM = 2.0  # Rounded rear edge (top of print, no overhang)
HEAD_WIDTH_MM = 2.0 * HEAD_HALF_X_MM
HEAD_HEIGHT_MM = HEAD_TOP_Y_MM + HEAD_SEAT_Y_MM
HEAD_WALL_THICKNESS_MM = HEAD_HALF_X_MM - HEAD_POCKET_HALF_MM  # 6.70 mm side wall

HEAD_FRONT_BEZEL_THICKNESS_MM = 2.50
HEAD_Z_FRONT_STOP_MM = CORE2_BODY_DEPTH_MM + CORE2_FRONT_CLEARANCE_MM  # +23.75 mm
HEAD_Z_FRONT_MM = HEAD_Z_FRONT_STOP_MM + HEAD_FRONT_BEZEL_THICKNESS_MM  # +26.25 mm
HEAD_Z_REAR_MM = -CORE2_REAR_CLEARANCE_MM  # -0.35 mm
HEAD_TOTAL_DEPTH_MM = HEAD_Z_FRONT_MM - HEAD_Z_REAR_MM  # 26.60 mm

# Front bezel window: 51.80 x 51.80 mm, R3.3 clears the R3.5 51.02 mm glass at worst-case shift
BEZEL_WINDOW_SIZE_MM = 51.80
BEZEL_WINDOW_CORNER_RADIUS_MM = 3.30
BEZEL_FRONT_CHAMFER_MM = 0.60  # 45 deg touch comfort bevel on front window edge

# V2 enclosed side windows (Port A, USB-C, Power, Speaker, RGB LED bars). Rounded front
# corners (R6.5, zero overhang when printed face-down) + 45 deg rear corner chamfers leading
# cleanly into a straight horizontal bridge so no curved 50-88 deg overhangs sag during printing.
SIDE_WINDOW_Y_HALF_MM = 23.3  # 46.6 mm long
SIDE_WINDOW_Z_REAR_MM = 2.80  # Rear rail Z_dev = -0.35 .. 2.80 (3.15 mm deep)
SIDE_WINDOW_Z_FRONT_MM = 21.50  # Leaves the 4.75 mm front cheek band
SIDE_WINDOW_REAR_CHAMFER_MM = 3.5  # 45 deg print-safe chamfer at rear (top-of-print) corners
SIDE_WINDOW_FRONT_RADIUS_MM = 6.5
SIDE_WINDOW_EDGE_CHAMFER_MM = 0.8  # 45 deg softened outer window edge

# Top-rear cutout for Port B & Port C (open to rear), now with rounded front corners
TOP_CUTOUT_X_HALF_MM = 18.5
TOP_CUTOUT_Z_FRONT_MM = 11.00
TOP_CUTOUT_FRONT_RADIUS_MM = 4.0

# Bottom service bay cutout through the head jaw (microSD, Mic, Reset) - unchanged
BOTTOM_BAY_X_HALF_MM = 20.5
BOTTOM_CUTOUT_Z_FRONT_MM = 21.50

# Sliding 45-degree paired dovetail joint (unchanged from V1)
DOVETAIL_FLANK_CLEARANCE_MM = 0.20
DOVETAIL_HORIZ_CLEARANCE_MM = round(DOVETAIL_FLANK_CLEARANCE_MM * math.sqrt(2.0), 2)  # 0.28 mm
DOVETAIL_TOP_CLEARANCE_MM = 0.25

RAIL_INNER_X_MM = BOTTOM_BAY_X_HALF_MM  # 20.50 mm
RAIL_NECK_OUTER_X_MM = 25.40  # 50.80 mm neck width
RAIL_FLARE_MM = 2.00
RAIL_TOP_OUTER_X_MM = RAIL_NECK_OUTER_X_MM + RAIL_FLARE_MM  # 27.40 mm
RAIL_VERTICAL_CAP_MM = 0.60
RAIL_HEIGHT_MM = RAIL_FLARE_MM + RAIL_VERTICAL_CAP_MM  # 2.60 mm
RAIL_Z_START_MM = HEAD_Z_REAR_MM  # -0.35 mm
RAIL_Z_END_MM = 19.00  # Strictly inside BASE_NECK_Z_FRONT_MM - R2.0 = 19.20 mm (zero tip overhang)
RAIL_FRONT_LEAD_IN_MM = 0.50

GROOVE_NECK_OUTER_X_MM = RAIL_NECK_OUTER_X_MM + DOVETAIL_HORIZ_CLEARANCE_MM  # 25.68 mm
GROOVE_TOP_OUTER_X_MM = RAIL_TOP_OUTER_X_MM + DOVETAIL_HORIZ_CLEARANCE_MM  # 27.68 mm
GROOVE_HEIGHT_MM = RAIL_HEIGHT_MM + DOVETAIL_TOP_CLEARANCE_MM  # 2.85 mm

# Integrated rear end-stop & Core2 corner backstop tabs on White Base (unchanged)
REAR_STOP_AXIAL_CLEARANCE_MM = 0.15
REAR_STOP_FRONT_Z_MM = HEAD_Z_REAR_MM - REAR_STOP_AXIAL_CLEARANCE_MM  # -0.50 mm
REAR_STOP_THICKNESS_MM = 3.20
REAR_STOP_BACK_Z_MM = REAR_STOP_FRONT_Z_MM - REAR_STOP_THICKNESS_MM  # -3.70 mm
CORE2_BACKSTOP_INNER_X_MM = 23.50
CORE2_BACKSTOP_TOP_Y_MM = -21.00

# Part 2 - White Body (world / print frame, desk = Z = 0)
BASE_REAR_SEAT_Z_MM = 16.50  # World Z of Blue Head bottom-rear seat point (-33.0, -0.35)
BASE_DESK_WIDTH_MM = 62.0  # Desk footprint unchanged from V1 (stability preserved)
BASE_DESK_Y_FRONT_MM = -24.0
BASE_DESK_Y_REAR_MM = 22.0
BASE_DESK_DEPTH_MM = BASE_DESK_Y_REAR_MM - BASE_DESK_Y_FRONT_MM  # 46.0 mm
BASE_DESK_Y_CENTER_MM = 0.5 * (BASE_DESK_Y_FRONT_MM + BASE_DESK_Y_REAR_MM)
BASE_DESK_CORNER_RADIUS_MM = 7.5
BASE_BOTTOM_CHAMFER_MM = 0.80

# V2 body sections above the foot: (world Z, X half-width, Y front, Y rear, corner radius).
# The flared foot narrows quickly so the visible body is ~51-54 mm wide, and the rear
# curves up as a rounded back instead of a straight ramp.
BASE_BODY_SECTIONS: tuple[tuple[float, float, float, float, float], ...] = (
    (2.5, 29.4, -23.6, 21.0, 7.5),
    (5.0, 27.8, -23.1, 19.2, 7.5),
    (8.5, 26.9, -22.6, 16.2, 7.5),
    (12.0, 26.3, -22.2, 12.0, 7.0),
    (14.8, 25.9, -21.8, 7.6, 6.0),
)

BASE_NECK_HALF_WIDTH_MM = RAIL_NECK_OUTER_X_MM  # 25.40 mm -> 50.80 mm neck, flush under head jaw
BASE_NECK_Z_FRONT_MM = 21.20
BASE_NECK_Z_REAR_MM = REAR_STOP_BACK_Z_MM  # -3.70 mm
BASE_NECK_CORNER_RADIUS_MM = 2.0

# V2 front-open service pocket (closed at the rear so the body reads as one full form)
BASE_DECK_THICKNESS_MM = 6.50  # Pocket floor height (unchanged)
BASE_BAY_FLOOR_FILLET_MM = 4.00
BASE_POCKET_REAR_Y_MM = -7.0  # World Y of the pocket rear wall
BASE_POCKET_REAR_RADIUS_MM = 6.0  # Concave scoop between floor and rear wall

# STL tessellation settings
DEFAULT_STL_TOLERANCE_MM = 0.04
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.1

MODEL_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"
BLUE_HEAD_STL_NAME = "core2_companion_blue_head.stl"
WHITE_BASE_STL_NAME = "core2_companion_white_base.stl"
ASSEMBLY_STL_NAME = "core2_companion_assembly.stl"

Point3 = tuple[float, float, float]


def validate_parameters() -> None:
    """Ensure geometric and printability invariants hold before building solids."""
    if not (5.0 <= TILT_ANGLE_DEG <= 30.0):
        raise ValueError("TILT_ANGLE_DEG must be between 5 and 30 degrees.")
    if CORE2_XY_CLEARANCE_MM < 0.15:
        raise ValueError("CORE2_XY_CLEARANCE_MM must be >= 0.15 mm for rigid PLA slip fit.")
    if BEZEL_WINDOW_SIZE_MM / 2.0 <= CORE2_GLASS_SIZE_MM / 2.0 + CORE2_XY_CLEARANCE_MM:
        raise ValueError("Front bezel window must clear Core2 front glass even at worst-case shift.")
    if HEAD_HALF_X_MM - HEAD_POCKET_HALF_MM < 3.5:
        raise ValueError("Blue Head side wall thickness must be >= 3.5 mm.")
    if (HEAD_SEAT_Y_MM - GROOVE_HEIGHT_MM) - HEAD_POCKET_HALF_MM < 2.0:
        raise ValueError("Wall above Blue Head dovetail groove must be >= 2.0 mm.")
    if HEAD_BOTTOM_CORNER_RADIUS_MM > HEAD_HALF_X_MM - GROOVE_NECK_OUTER_X_MM + 0.5:
        raise ValueError("Jaw corner radius would break through the dovetail groove walls.")
    if HEAD_FRONT_INSET_MM >= HEAD_BOTTOM_CORNER_RADIUS_MM:
        raise ValueError("Front inset must be smaller than the jaw corner radius.")
    if SIDE_WINDOW_Z_REAR_MM - HEAD_Z_REAR_MM < 3.0:
        raise ValueError("Side-window rear rail must be >= 3.0 mm deep.")
    if DOVETAIL_FLANK_CLEARANCE_MM < 0.12:
        raise ValueError("DOVETAIL_FLANK_CLEARANCE_MM must be >= 0.12 mm for rigid PLA sliding fit.")
    if BASE_DECK_THICKNESS_MM < 3.0:
        raise ValueError("BASE_DECK_THICKNESS_MM must be >= 3.0 mm for base stiffness.")


# ---------------------------------------------------------------------------
# Coordinate transforms
# ---------------------------------------------------------------------------
def device_point_to_world(
    x: float,
    y_dev: float,
    z_dev: float,
    tilt_deg: float = TILT_ANGLE_DEG,
) -> Point3:
    """Map a point `(x, y_dev, z_dev)` from Core2 device frame to assembled world frame."""
    rad = math.radians(tilt_deg)
    dy = y_dev - (-HEAD_SEAT_Y_MM)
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
        wp.translate((0.0, HEAD_SEAT_Y_MM, -HEAD_Z_REAR_MM))
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0 - tilt_deg)
        .translate((0.0, 0.0, BASE_REAR_SEAT_Z_MM))
    )


def device_wp_to_blue_head_print(wp: cq.Workplane) -> cq.Workplane:
    """Rigidly orient a device-frame solid onto the Blue Head print bed (front face Z = 0)."""
    return wp.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0).translate(
        (0.0, 0.0, HEAD_Z_FRONT_MM)
    )


# ---------------------------------------------------------------------------
# Generic wire / solid helpers
# ---------------------------------------------------------------------------
def _rrect_wire(
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    radii: tuple[float, float, float, float],
    to3d: Callable[[float, float], Point3],
) -> cq.Wire:
    """Closed rounded-rectangle wire in a local (u, v) frame mapped into 3D by `to3d`.

    `radii` = (bottom-left, bottom-right, top-right, top-left); a radius of 0 gives a
    sharp corner. The wire always starts on the bottom edge and runs counter-clockwise
    in (u, v), so wires built with this helper are loft-compatible with each other.
    """
    r_bl, r_br, r_tr, r_tl = radii
    edges: list[cq.Edge] = []

    def pt(u: float, v: float) -> cq.Vector:
        return cq.Vector(*to3d(u, v))

    def line(a: tuple[float, float], b: tuple[float, float]) -> None:
        if math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-6:
            edges.append(cq.Edge.makeLine(pt(*a), pt(*b)))

    def arc(cu: float, cv: float, r: float, a0_deg: float) -> None:
        if r <= 1e-6:
            return
        a0 = math.radians(a0_deg)
        am = math.radians(a0_deg + 45.0)
        a1 = math.radians(a0_deg + 90.0)
        edges.append(
            cq.Edge.makeThreePointArc(
                pt(cu + r * math.cos(a0), cv + r * math.sin(a0)),
                pt(cu + r * math.cos(am), cv + r * math.sin(am)),
                pt(cu + r * math.cos(a1), cv + r * math.sin(a1)),
            )
        )

    line((u0 + r_bl, v0), (u1 - r_br, v0))
    arc(u1 - r_br, v0 + r_br, r_br, -90.0)
    line((u1, v0 + r_br), (u1, v1 - r_tr))
    arc(u1 - r_tr, v1 - r_tr, r_tr, 0.0)
    line((u1 - r_tr, v1), (u0 + r_tl, v1))
    arc(u0 + r_tl, v1 - r_tl, r_tl, 90.0)
    line((u0, v1 - r_tl), (u0, v0 + r_bl))
    arc(u0 + r_bl, v0 + r_bl, r_bl, 180.0)
    return cq.Wire.assembleEdges(edges)


def _prism(wire: cq.Wire, vec: tuple[float, float, float]) -> cq.Workplane:
    """Extrude any planar wire along an arbitrary vector (ruled loft to its translated copy)."""
    w2 = wire.translate(cq.Vector(*vec))
    return cq.Workplane(obj=cq.Solid.makeLoft([wire, w2], True))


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
    z: float = 0.0,
) -> cq.Wire:
    """Return a closed CCW rounded-rectangle wire in the plane Z = `z`."""
    cx, cy = center
    return _rrect_wire(
        cx - width / 2.0,
        cx + width / 2.0,
        cy - height / 2.0,
        cy + height / 2.0,
        (radius, radius, radius, radius),
        lambda u, v: (u, v, z),
    )


# ---------------------------------------------------------------------------
# Core2 reference solid
# ---------------------------------------------------------------------------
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

    pad_centers = [(-16.0, 19.0), (16.0, 19.0), (-16.0, -19.0), (16.0, -19.0)]
    pads = (
        cq.Workplane("XY")
        .workplane(offset=-CORE2_PADS_PROTRUSION_MM)
        .pushPoints(pad_centers)
        .circle(4.2)
        .extrude(CORE2_PADS_PROTRUSION_MM + 0.2)
    )
    return body.union(pads)


# ---------------------------------------------------------------------------
# Part 1 - Blue Helmet Head
# ---------------------------------------------------------------------------
def head_outer_inset_profile() -> list[tuple[float, float]]:
    """Return `(z_dev, inset_mm)` samples describing the helmet's front/rear edge rounding.

    Rear: quarter-round of HEAD_REAR_ROUND_RADIUS_MM (top of the print, no overhang).
    Front: R6 arc that ends tangentially in a 45 deg bevel on the front face, so the
    print-bed edge never overhangs more than 45 deg.
    """
    samples: list[tuple[float, float]] = []

    # Rear quarter-round (inset R at the rear face -> 0 at z_rear + R)
    r_r = HEAD_REAR_ROUND_RADIUS_MM
    for k in range(7):
        a = math.radians(90.0 * k / 6.0)  # 0 deg at rear face
        z = HEAD_Z_REAR_MM + r_r * (1.0 - math.cos(a))
        d = r_r * (1.0 - math.sin(a))
        samples.append((z, d))

    # Front: arc from vertical (d=0) to 45 deg, then 45 deg line to the front face
    r_f = HEAD_FRONT_ROUND_RADIUS_MM
    d0 = HEAD_FRONT_INSET_MM
    u1 = d0 + (math.sqrt(2.0) - 1.0) * r_f  # print height where the rounding ends
    arc_samples: list[tuple[float, float]] = []
    for k in range(7):
        phi = math.radians(45.0 * k / 6.0)  # 0 = vertical side, 45 = bevel tangent
        u = u1 - r_f * math.sin(phi)
        d = r_f * (1.0 - math.cos(phi))
        arc_samples.append((HEAD_Z_FRONT_MM - u, d))
    samples.extend(arc_samples)
    samples.append((HEAD_Z_FRONT_MM, d0))
    return samples


def _head_section_wire(z: float, inset: float) -> cq.Wire:
    """Helmet outer cross-section (offset inward by `inset`) at depth Z_dev = `z`."""
    r_b = HEAD_BOTTOM_CORNER_RADIUS_MM - inset
    r_t = HEAD_TOP_CORNER_RADIUS_MM - inset
    return _rrect_wire(
        -HEAD_HALF_X_MM + inset,
        HEAD_HALF_X_MM - inset,
        -HEAD_SEAT_Y_MM + inset,
        HEAD_TOP_Y_MM - inset,
        (r_b, r_b, r_t, r_t),
        lambda u, v: (u, v, z),
    )


def build_head_outer_device() -> cq.Workplane:
    """Build the solid helmet outer form (before any cut) in device coordinates."""
    wires = [_head_section_wire(z, d) for z, d in head_outer_inset_profile()]
    return cq.Workplane(obj=cq.Solid.makeLoft(wires, True))


def _side_window_wire(x: float, grow: float = 0.0) -> cq.Wire:
    """Enclosed side window outline in (Y_dev, Z_dev) at X = `x`.

    Front corners (Z_dev = SIDE_WINDOW_Z_FRONT_MM) use smooth R6.5 arcs (0 deg overhang
    when printed face-down). Rear corners (Z_dev = SIDE_WINDOW_Z_REAR_MM) use 45 deg
    chamfers leading cleanly into the straight horizontal rear bridge.
    """
    u0 = -SIDE_WINDOW_Y_HALF_MM - grow
    u1 = SIDE_WINDOW_Y_HALF_MM + grow
    v0 = SIDE_WINDOW_Z_REAR_MM - grow
    v1 = SIDE_WINDOW_Z_FRONT_MM + grow
    ch = SIDE_WINDOW_REAR_CHAMFER_MM + grow * (math.sqrt(2.0) - 1.0)
    rf = SIDE_WINDOW_FRONT_RADIUS_MM + grow

    def pt(u: float, v: float) -> cq.Vector:
        return cq.Vector(x, u, v)

    def arc(cu: float, cv: float, r: float, a0_deg: float) -> cq.Edge:
        a0 = math.radians(a0_deg)
        am = math.radians(a0_deg + 45.0)
        a1 = math.radians(a0_deg + 90.0)
        return cq.Edge.makeThreePointArc(
            pt(cu + r * math.cos(a0), cv + r * math.sin(a0)),
            pt(cu + r * math.cos(am), cv + r * math.sin(am)),
            pt(cu + r * math.cos(a1), cv + r * math.sin(a1)),
        )

    edges = [
        cq.Edge.makeLine(pt(u0 + ch, v0), pt(u1 - ch, v0)),
        cq.Edge.makeLine(pt(u1 - ch, v0), pt(u1, v0 + ch)),
        cq.Edge.makeLine(pt(u1, v0 + ch), pt(u1, v1 - rf)),
        arc(u1 - rf, v1 - rf, rf, 0.0),
        cq.Edge.makeLine(pt(u1 - rf, v1), pt(u0 + rf, v1)),
        arc(u0 + rf, v1 - rf, rf, 90.0),
        cq.Edge.makeLine(pt(u0, v1 - rf), pt(u0, v0 + ch)),
        cq.Edge.makeLine(pt(u0, v0 + ch), pt(u0 + ch, v0)),
    ]
    return cq.Wire.assembleEdges(edges)


def build_blue_head_device() -> cq.Workplane:
    """Build Part 1 (Blue Helmet Head) in Core2 device coordinates."""
    validate_parameters()
    head = build_head_outer_device()

    # 1. Core2 seating cavity (open at rear, front stop at +23.75 mm) - unchanged
    cavity = _rounded_rect_xy(
        HEAD_POCKET_SIZE_MM,
        HEAD_POCKET_SIZE_MM,
        HEAD_POCKET_CORNER_RADIUS_MM,
        HEAD_Z_REAR_MM - 1.0,
        HEAD_Z_FRONT_STOP_MM - (HEAD_Z_REAR_MM - 1.0),
    )
    head = head.cut(cavity)

    # 2. Front bezel window + 45 deg touch bevel - unchanged
    bezel_cut = _rounded_rect_xy(
        BEZEL_WINDOW_SIZE_MM,
        BEZEL_WINDOW_SIZE_MM,
        BEZEL_WINDOW_CORNER_RADIUS_MM,
        HEAD_Z_FRONT_STOP_MM - 1.0,
        HEAD_FRONT_BEZEL_THICKNESS_MM + 2.0,
    )
    bezel_outer_w = BEZEL_WINDOW_SIZE_MM + 2.0 * BEZEL_FRONT_CHAMFER_MM
    bezel_outer_r = BEZEL_WINDOW_CORNER_RADIUS_MM + BEZEL_FRONT_CHAMFER_MM
    w_in = _rounded_rect_wire_xy(
        BEZEL_WINDOW_SIZE_MM,
        BEZEL_WINDOW_SIZE_MM,
        BEZEL_WINDOW_CORNER_RADIUS_MM,
        z=HEAD_Z_FRONT_MM - BEZEL_FRONT_CHAMFER_MM,
    )
    w_out = _rounded_rect_wire_xy(bezel_outer_w, bezel_outer_w, bezel_outer_r, z=HEAD_Z_FRONT_MM)
    w_top = _rounded_rect_wire_xy(
        bezel_outer_w, bezel_outer_w, bezel_outer_r, z=HEAD_Z_FRONT_MM + 1.0
    )
    bezel_chamfer = cq.Workplane(obj=cq.Solid.makeLoft([w_in, w_out, w_top], True))
    head = head.cut(bezel_cut).cut(bezel_chamfer)

    # 3. Enclosed rounded side windows through both side walls + 45 deg outer edge softening
    x_far = HEAD_HALF_X_MM + 6.0
    head = head.cut(_prism(_side_window_wire(-x_far), (2.0 * x_far, 0.0, 0.0)))
    c = SIDE_WINDOW_EDGE_CHAMFER_MM
    for sign in (-1.0, 1.0):
        x_in = sign * (HEAD_HALF_X_MM - c)
        x_out = sign * (HEAD_HALF_X_MM + 0.2)
        chamfer_tool = cq.Solid.makeLoft(
            [_side_window_wire(x_in, 0.0), _side_window_wire(x_out, c + 0.2)], True
        )
        head = head.cut(cq.Workplane(obj=chamfer_tool))

    # 4. Top-rear Port B / Port C cutout (open to rear) with rounded front corners
    r_tc = TOP_CUTOUT_FRONT_RADIUS_MM
    top_wire = _rrect_wire(
        -TOP_CUTOUT_X_HALF_MM,
        TOP_CUTOUT_X_HALF_MM,
        HEAD_Z_REAR_MM - 2.0,
        TOP_CUTOUT_Z_FRONT_MM,
        (0.0, 0.0, r_tc, r_tc),
        lambda u, v: (u, HEAD_POCKET_HALF_MM - 3.0, v),
    )
    head = head.cut(_prism(top_wire, (0.0, 20.0, 0.0)))

    # 5. Bottom service bay through the jaw (microSD, Microphone, Reset) - unchanged
    bottom_cut = (
        cq.Workplane("XY")
        .workplane(offset=HEAD_Z_REAR_MM - 1.0)
        .center(0.0, -HEAD_SEAT_Y_MM + 4.0)
        .rect(2.0 * BOTTOM_BAY_X_HALF_MM, 16.0)
        .extrude(BOTTOM_CUTOUT_Z_FRONT_MM - (HEAD_Z_REAR_MM - 1.0))
    )
    head = head.cut(bottom_cut)

    # 6. Paired 45-degree female dovetail pockets - unchanged
    groove_len = BOTTOM_CUTOUT_Z_FRONT_MM - (HEAD_Z_REAR_MM - 1.0)
    for sign in (-1.0, 1.0):
        y_bot = -HEAD_SEAT_Y_MM
        y_flare = y_bot + (GROOVE_TOP_OUTER_X_MM - GROOVE_NECK_OUTER_X_MM)
        y_top = y_bot + GROOVE_HEIGHT_MM
        pts = [
            (sign * (RAIL_INNER_X_MM - 1.0), y_bot - 3.0),
            (sign * GROOVE_NECK_OUTER_X_MM, y_bot - 3.0),
            (sign * GROOVE_NECK_OUTER_X_MM, y_bot),
            (sign * GROOVE_TOP_OUTER_X_MM, y_flare),
            (sign * GROOVE_TOP_OUTER_X_MM, y_top),
            (sign * (RAIL_INNER_X_MM - 1.0), y_top),
        ]
        if sign < 0:
            pts = list(reversed(pts))
        groove = (
            cq.Workplane("XY")
            .workplane(offset=HEAD_Z_REAR_MM - 1.0)
            .polyline(pts)
            .close()
            .extrude(groove_len)
        )
        head = head.cut(groove)

    return head


def build_blue_head() -> cq.Workplane:
    """Build Part 1 (Blue Helmet Head) in print orientation (front face on Z = 0)."""
    return device_wp_to_blue_head_print(build_blue_head_device())


# ---------------------------------------------------------------------------
# Part 2 - White Body
# ---------------------------------------------------------------------------
def _neck_wire_world() -> cq.Wire:
    """Neck cap wire lying on the tilted head seating plane (Y_dev = -HEAD_SEAT_Y_MM)."""
    r = BASE_NECK_CORNER_RADIUS_MM
    return _rrect_wire(
        -BASE_NECK_HALF_WIDTH_MM,
        BASE_NECK_HALF_WIDTH_MM,
        -BASE_NECK_Z_FRONT_MM,
        -BASE_NECK_Z_REAR_MM,
        (r, r, r, r),
        lambda u, v: device_point_to_world(u, -HEAD_SEAT_Y_MM, -v),
    )


def _body_section_wire(z: float, x_half: float, y_front: float, y_rear: float, r: float) -> cq.Wire:
    return _rrect_wire(-x_half, x_half, y_front, y_rear, (r, r, r, r), lambda u, v: (u, v, z))


def build_body_shell() -> cq.Workplane:
    """Solid flared-foot white body from the desk footprint up to the tilted neck cap."""
    c = BASE_BOTTOM_CHAMFER_MM
    hw = BASE_DESK_WIDTH_MM / 2.0
    r = BASE_DESK_CORNER_RADIUS_MM
    w_bed = _body_section_wire(0.0, hw - c, BASE_DESK_Y_FRONT_MM + c, BASE_DESK_Y_REAR_MM - c, r - c)
    w_foot = _body_section_wire(c, hw, BASE_DESK_Y_FRONT_MM, BASE_DESK_Y_REAR_MM, r)
    chamfer = cq.Solid.makeLoft([w_bed, w_foot], True)

    body_wires = [w_foot]
    body_wires += [_body_section_wire(*s) for s in BASE_BODY_SECTIONS]
    body_wires.append(_neck_wire_world())
    body = cq.Solid.makeLoft(body_wires, True)
    return cq.Workplane(obj=chamfer).union(cq.Workplane(obj=body))


def _build_dovetail_features_device() -> cq.Workplane:
    """Male dovetail rails, rear end-stop, and Core2 corner backstops (unchanged from V1)."""
    y_seat = -HEAD_SEAT_Y_MM
    rail_len = RAIL_Z_END_MM - RAIL_Z_START_MM
    rail_core_len = rail_len - RAIL_FRONT_LEAD_IN_MM

    def poly(pts: list[tuple[float, float]], sign: float, z0: float, length: float) -> cq.Workplane:
        if sign < 0:
            pts = list(reversed(pts))
        return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(length)

    features: cq.Workplane | None = None
    for sign in (-1.0, 1.0):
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
        rail_main = poly(rail_pts, sign, RAIL_Z_START_MM, rail_core_len)

        lead_pts = [
            (sign * RAIL_INNER_X_MM, y_sink),
            (sign * (RAIL_NECK_OUTER_X_MM - 0.3), y_sink),
            (sign * (RAIL_NECK_OUTER_X_MM - 0.3), y_seat),
            (sign * (RAIL_TOP_OUTER_X_MM - RAIL_FRONT_LEAD_IN_MM), y_flare_top - 0.2),
            (sign * (RAIL_TOP_OUTER_X_MM - RAIL_FRONT_LEAD_IN_MM), y_top - 0.3),
            (sign * RAIL_INNER_X_MM, y_top - 0.3),
        ]
        rp = rail_pts if sign > 0 else list(reversed(rail_pts))
        lp = lead_pts if sign > 0 else list(reversed(lead_pts))
        w_r0 = (
            cq.Workplane("XY")
            .workplane(offset=RAIL_Z_START_MM + rail_core_len)
            .polyline(rp)
            .close()
            .val()
        )
        w_r1 = cq.Workplane("XY").workplane(offset=RAIL_Z_END_MM).polyline(lp).close().val()
        rail_tip = cq.Workplane(obj=cq.Solid.makeLoft([w_r0, w_r1], True))

        stop_lower_pts = [
            (sign * RAIL_INNER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_seat),
            (sign * RAIL_TOP_OUTER_X_MM, y_flare_top),
            (sign * RAIL_TOP_OUTER_X_MM, -HEAD_POCKET_HALF_MM),
            (sign * RAIL_INNER_X_MM, -HEAD_POCKET_HALF_MM),
        ]
        rear_stop_lower = poly(stop_lower_pts, sign, REAR_STOP_BACK_Z_MM, REAR_STOP_THICKNESS_MM)

        backstop_pts = [
            (sign * CORE2_BACKSTOP_INNER_X_MM, -HEAD_POCKET_HALF_MM - 1.0),
            (sign * RAIL_TOP_OUTER_X_MM, -HEAD_POCKET_HALF_MM - 1.0),
            (sign * RAIL_TOP_OUTER_X_MM, CORE2_BACKSTOP_TOP_Y_MM),
            (sign * CORE2_BACKSTOP_INNER_X_MM, CORE2_BACKSTOP_TOP_Y_MM),
        ]
        rear_stop_upper = poly(backstop_pts, sign, REAR_STOP_BACK_Z_MM, REAR_STOP_THICKNESS_MM)

        bridge_pts = [
            (sign * RAIL_INNER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_seat),
            (sign * RAIL_INNER_X_MM, y_seat),
        ]
        stop_bridge = poly(
            bridge_pts,
            sign,
            REAR_STOP_FRONT_Z_MM - 0.2,
            RAIL_Z_START_MM - (REAR_STOP_FRONT_Z_MM - 0.2) + 0.5,
        )

        side = (
            rail_main.union(rail_tip)
            .union(rear_stop_lower)
            .union(rear_stop_upper)
            .union(stop_bridge)
        )
        features = side if features is None else features.union(side)

    assert features is not None
    return features


def build_service_pocket_tool() -> cq.Workplane:
    """Front-open, rear-closed under-chin pocket (microSD, Microphone, Reset access).

    Intersection of a front U-profile (41 mm wide, R4 floor fillets, floor at Z = 6.5)
    extruded front-to-back, and a side profile whose rear wall rises from the floor
    through a concave R6 scoop at world Y = -7 mm.
    """
    hx = BOTTOM_BAY_X_HALF_MM
    zf = BASE_DECK_THICKNESS_MM
    zt = 60.0
    r = BASE_BAY_FLOOR_FILLET_MM
    s = math.sqrt(0.5)
    y_front_far = -50.0

    def pxz(x: float, z: float) -> cq.Vector:
        return cq.Vector(x, y_front_far, z)

    front_edges = [
        cq.Edge.makeLine(pxz(-hx, zt), pxz(-hx, zf + r)),
        cq.Edge.makeThreePointArc(
            pxz(-hx, zf + r), pxz(-hx + r * (1 - s), zf + r * (1 - s)), pxz(-hx + r, zf)
        ),
        cq.Edge.makeLine(pxz(-hx + r, zf), pxz(hx - r, zf)),
        cq.Edge.makeThreePointArc(
            pxz(hx - r, zf), pxz(hx - r * (1 - s), zf + r * (1 - s)), pxz(hx, zf + r)
        ),
        cq.Edge.makeLine(pxz(hx, zf + r), pxz(hx, zt)),
        cq.Edge.makeLine(pxz(hx, zt), pxz(-hx, zt)),
    ]
    front_tool = _prism(cq.Wire.assembleEdges(front_edges), (0.0, 60.0, 0.0))

    yr = BASE_POCKET_REAR_Y_MM
    rs = BASE_POCKET_REAR_RADIUS_MM
    x_far = -30.0

    def pyz(y: float, z: float) -> cq.Vector:
        return cq.Vector(x_far, y, z)

    side_edges = [
        cq.Edge.makeLine(pyz(y_front_far, zf - 1.0), pyz(yr - rs, zf - 1.0)),
        cq.Edge.makeLine(pyz(yr - rs, zf - 1.0), pyz(yr - rs, zf)),
        cq.Edge.makeThreePointArc(
            pyz(yr - rs, zf), pyz(yr - rs + rs * s, zf + rs - rs * s), pyz(yr, zf + rs)
        ),
        cq.Edge.makeLine(pyz(yr, zf + rs), pyz(yr, zt)),
        cq.Edge.makeLine(pyz(yr, zt), pyz(y_front_far, zt)),
        cq.Edge.makeLine(pyz(y_front_far, zt), pyz(y_front_far, zf - 1.0)),
    ]
    side_tool = _prism(cq.Wire.assembleEdges(side_edges), (60.0, 0.0, 0.0))
    return front_tool.intersect(side_tool)


def build_white_base() -> cq.Workplane:
    """Build Part 2 (White Body) in print / assembled world frame (desk on Z = 0)."""
    validate_parameters()
    base = build_body_shell()
    base = base.union(device_wp_to_world(_build_dovetail_features_device()))
    base = base.cut(build_service_pocket_tool())

    z_min = base.val().BoundingBox().zmin
    if abs(z_min) > 1e-6:
        base = base.translate((0.0, 0.0, -z_min))
    return base


# ---------------------------------------------------------------------------
# Assembly, metrics, stability, export
# ---------------------------------------------------------------------------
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
    parts: dict[str, cq.Workplane] = {
        "white_base": white_base,
        "blue_head": device_wp_to_world(blue_head_dev),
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


def estimate_pla_grams(volume_mm3: float, area_mm2: float) -> float:
    """Slicer-style CAD estimate: dense perimeter shell plus 20% sparse infill core."""
    shell = min(volume_mm3, area_mm2 * SHELL_THICKNESS_MM)
    core = max(volume_mm3 - shell, 0.0)
    return (shell + INFILL_FRACTION * core) * PLA_DENSITY_G_PER_MM3


def inspect_part(part: cq.Workplane, name: str) -> dict[str, object]:
    """Return deterministic validity, bounding-box, volume, area, and mass metrics for a part."""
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


def evaluate_stability() -> dict[str, float]:
    """Compute assembled center of gravity, static tip angles, and touch-tap safety margins."""
    parts = build_assembled_parts(include_core2=True)
    wb = parts["white_base"].val()
    bh = parts["blue_head"].val()
    c2 = parts["core2"].val()

    m_wb = estimate_pla_grams(float(wb.Volume()), float(wb.Area()))
    m_bh = estimate_pla_grams(float(bh.Volume()), float(bh.Area()))
    m_c2 = CORE2_MASS_G
    m_total = m_wb + m_bh + m_c2

    com_wb = cq.Shape.centerOfMass(wb)
    com_bh = cq.Shape.centerOfMass(bh)
    com_c2 = cq.Shape.centerOfMass(c2)

    cg_x = (m_wb * com_wb.x + m_bh * com_bh.x + m_c2 * com_c2.x) / m_total
    cg_y = (m_wb * com_wb.y + m_bh * com_bh.y + m_c2 * com_c2.y) / m_total
    cg_z = (m_wb * com_wb.z + m_bh * com_bh.z + m_c2 * com_c2.z) / m_total

    y_front = BASE_DESK_Y_FRONT_MM + BASE_BOTTOM_CHAMFER_MM
    y_rear = BASE_DESK_Y_REAR_MM - BASE_BOTTOM_CHAMFER_MM
    x_half = BASE_DESK_WIDTH_MM / 2.0 - BASE_BOTTOM_CHAMFER_MM

    fwd_margin = cg_y - y_front
    rear_margin = y_rear - cg_y
    lat_margin = x_half - abs(cg_x)

    weight_n = (m_total / 1000.0) * 9.81
    restoring_nmm = weight_n * rear_margin

    def tap_tip_force_n(y_dev: float, tap_down_deg: float) -> float:
        _, py, pz = device_point_to_world(0.0, y_dev, CORE2_BODY_DEPTH_MM)
        rad = math.radians(tap_down_deg)
        net_lever = math.cos(rad) * pz - math.sin(rad) * (y_rear - py)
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
        "forward_tip_deg": math.degrees(math.atan2(fwd_margin, cg_z)),
        "backward_tip_deg": math.degrees(math.atan2(rear_margin, cg_z)),
        "lateral_tip_deg": math.degrees(math.atan2(lat_margin, cg_z)),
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
        description="Build and export the LBSocial Core2 Desktop Companion (V2 form)."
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

    print("LBSocial Core2 Desktop Companion (V2 form)")
    for m in (bh_m, wb_m, asm_m):
        print(
            f"  {m['name']:10s}: {m['x_len_mm']:5.2f} x {m['y_len_mm']:5.2f} x {m['z_len_mm']:5.2f} mm | "
            f"solids={m['solid_count']} valid={m['all_valid']} z_min={m['z_min_mm']:.3f} mm | "
            f"vol={m['volume_mm3']:.1f} mm^3 area={m['area_mm2']:.0f} mm^2 "
            f"(~{m['estimated_pla_g']:.1f} g PLA est.)"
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
