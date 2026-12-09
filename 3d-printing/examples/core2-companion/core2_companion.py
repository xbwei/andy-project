"""LBSocial Core2 Desktop Companion (CadQuery parametric CAD), V3 concept-faithful form.

A simple, cute, functional two-part 3D-printable desktop enclosure for the
M5Stack Core2 for AWS (K010-AWS), designed for the Bambu Lab A1 mini in two
rigid PLA colors with zero extra hardware and zero flexible snap-fits.

V3 product-form alignment with reference concept:
- Blue Rounded Helmet (`core2_companion_blue_head.stl`, Bambu PLA Basic Blue 10601):
  Symmetric 68 x 68 mm pillowy squircle (R12.5 on all four corners) with a deep
  R7.0 front pillow rounding (terminating cleanly in a 45 deg print-bed bevel) and
  R3.5 rear pillow rounding. The front bezel frames the black glass flush (0.35 mm
  air gap in front of the glass perimeter so zero pressure touches the glass while
  hiding the orange front rim). Enclosed pill side windows (R6.5 front corners +
  45 deg print-safe rear corner chamfers) keep the side profile cohesive.
- White Complete Body (`core2_companion_white_base.stl`, Bambu PLA Basic Jade White 10100):
  100% solid, unbroken, softly tapered white trapezoid front & sides (48 mm neck
  flaring smoothly to 58 x 43 mm desk footprint, ~20 mm body height) matching the
  concept silhouette with zero front cutout. Discreet access to all bottom-edge
  Core2 interfaces is preserved via:
  1) A 3.5 mm shadow-line acoustic throat tucked invisibly beneath the overhanging
     blue chin (direct forward sound path to the PDM microphone).
  2) A spacious open underside cavity + discreet rear service arch (100% hidden
     from front, 3/4, and side views) providing full 15 mm microSD pull-out and
     Reset button fingertip access.
  3) Low-profile integrated rear collar stops (3.5 mm tall below Pogo pins & corner
     screws) that lock Core2 against screen taps without protruding rear tabs.

Target printer: Bambu Lab A1 mini (180 x 180 x 180 mm build volume)
Nozzle: 0.4 mm | Materials: PLA Basic Blue (10601) & Jade White (10100)
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Callable

import cadquery as cq

# ---------------------------------------------------------------------------
# Official M5Stack Core2 for AWS (K010-AWS) reference geometry (mm / g)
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

PLA_DENSITY_G_PER_MM3 = 0.00124
SHELL_THICKNESS_MM = 1.4
INFILL_FRACTION = 0.20

A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# ---------------------------------------------------------------------------
# Design & Tolerance Parameters (V3 concept-faithful form)
# ---------------------------------------------------------------------------
TILT_ANGLE_DEG = 13.0  # Clean ergonomic desktop tilt matching concept posture

# Core2 seating pocket inside Blue Helmet (rigid PLA slip fit, zero flex)
CORE2_XY_CLEARANCE_MM = 0.30  # 54.60 x 54.60 mm inner pocket
CORE2_FRONT_CLEARANCE_MM = 0.25  # Inner orange-rim stop at Z_dev = +23.75 mm
CORE2_REAR_CLEARANCE_MM = 0.35  # Blue Helmet rear plane at Z_dev = -0.35 mm

HEAD_POCKET_SIZE_MM = CORE2_WIDTH_MM + 2.0 * CORE2_XY_CLEARANCE_MM  # 54.60 mm
HEAD_POCKET_HALF_MM = HEAD_POCKET_SIZE_MM / 2.0  # 27.30 mm
HEAD_POCKET_CORNER_RADIUS_MM = CORE2_CORNER_RADIUS_MM + CORE2_XY_CLEARANCE_MM  # 5.30 mm

# Part 1 - Blue Rounded Helmet (symmetric pillowy squircle, 68 x 68 x 26.8 mm)
HEAD_HALF_SIZE_MM = 34.0  # 68.0 x 68.0 mm symmetric helmet
HEAD_SEAT_Y_MM = 33.1  # White body neck seats 0.9 mm tucked into helmet bottom curve
HEAD_OUTER_CORNER_RADIUS_MM = 12.5  # Symmetric generous pillowy corners (all 4 corners)
HEAD_FRONT_ROUND_RADIUS_MM = 7.0  # Deep plush front edge rounding
HEAD_FRONT_INSET_MM = 2.6  # Front face inset; tangent to 45 deg bed-contact bevel
HEAD_REAR_ROUND_RADIUS_MM = 3.2  # Soft rounded back rim (top of print, 0 deg overhang)

HEAD_FRONT_BEZEL_THICKNESS_MM = 2.70  # +23.75 .. +26.45 mm
HEAD_Z_FRONT_STOP_MM = CORE2_BODY_DEPTH_MM + CORE2_FRONT_CLEARANCE_MM  # +23.75 mm
HEAD_Z_FRONT_MM = HEAD_Z_FRONT_STOP_MM + HEAD_FRONT_BEZEL_THICKNESS_MM  # +26.45 mm
HEAD_Z_REAR_MM = -CORE2_REAR_CLEARANCE_MM  # -0.35 mm
HEAD_TOTAL_DEPTH_MM = HEAD_Z_FRONT_MM - HEAD_Z_REAR_MM  # 26.80 mm

# Stepped non-contacting front bezel:
# - Inner relief (Z_dev = 23.75 .. 24.15, 0.40 mm air gap in front of glass) stays at 51.80 mm
#   so the 51.02 mm glass NEVER contacts plastic even at +/-0.30 mm worst-case shift.
# - Outer visual bezel lip (Z_dev = 24.15 .. 26.45) narrows gently to 50.80 mm (R3.5) with a
#   soft 45 deg front bevel, cleanly hiding Core2's orange front rim while keeping 100% of the
#   LCD display (~42x34 mm) and A/B/C touch circles (~Y=-19) wide open and untouched.
BEZEL_RELIEF_SIZE_MM = 51.80
BEZEL_RELIEF_CORNER_RADIUS_MM = 3.30
BEZEL_RELIEF_DEPTH_MM = 0.40  # Z_dev = 23.75 .. 24.15 mm (0.65 mm clear of glass at Z=23.50!)
BEZEL_WINDOW_SIZE_MM = 50.80
BEZEL_WINDOW_CORNER_RADIUS_MM = 3.50
BEZEL_FRONT_CHAMFER_MM = 0.70

# Enclosed pill side windows (Port A, USB-C, Power, Speaker, RGB LED bars)
SIDE_WINDOW_Y_HALF_MM = 23.3  # 46.6 mm long
SIDE_WINDOW_Z_REAR_MM = 2.80  # Continuous 3.15 mm rear rail (-0.35 .. +2.80 mm)
SIDE_WINDOW_Z_FRONT_MM = 21.50
SIDE_WINDOW_REAR_CHAMFER_MM = 3.5  # 45 deg print-safe chamfer -> straight horizontal bridge
SIDE_WINDOW_FRONT_RADIUS_MM = 6.5
SIDE_WINDOW_EDGE_CHAMFER_MM = 0.8

# Top-rear Port B & Port C cutout (open to rear, rounded front corners, hidden from front)
TOP_CUTOUT_X_HALF_MM = 18.5
TOP_CUTOUT_Z_FRONT_MM = 11.00
TOP_CUTOUT_FRONT_RADIUS_MM = 4.0

# Bottom service bay through Blue Helmet jaw (microSD, Microphone, Reset)
BOTTOM_BAY_X_HALF_MM = 19.8  # 39.6 mm wide (clears microSD -12.9..0, Mic +5..+8, Reset +10.9..+18.9)
BOTTOM_CUTOUT_Z_FRONT_MM = 21.50

# Paired 45-degree sliding dovetail (tucked completely inside the 48 mm white neck)
DOVETAIL_FLANK_CLEARANCE_MM = 0.20
DOVETAIL_HORIZ_CLEARANCE_MM = round(DOVETAIL_FLANK_CLEARANCE_MM * math.sqrt(2.0), 2)  # 0.28 mm
DOVETAIL_TOP_CLEARANCE_MM = 0.25

RAIL_INNER_X_MM = BOTTOM_BAY_X_HALF_MM  # 19.80 mm
RAIL_NECK_OUTER_X_MM = 23.80  # 4.00 mm thick rails -> 47.60 mm cute compact neck width!
RAIL_FLARE_MM = 2.00  # 45 deg outward flare -> 25.80 mm rail top (4.0 mm total lock)
RAIL_TOP_OUTER_X_MM = RAIL_NECK_OUTER_X_MM + RAIL_FLARE_MM  # 25.80 mm
RAIL_VERTICAL_CAP_MM = 0.50
RAIL_HEIGHT_MM = RAIL_FLARE_MM + RAIL_VERTICAL_CAP_MM  # 2.50 mm tall
RAIL_Z_START_MM = HEAD_Z_REAR_MM  # -0.35 mm
RAIL_Z_END_MM = 18.80  # Strictly inside neck front corner tangent
RAIL_FRONT_LEAD_IN_MM = 0.50

GROOVE_NECK_OUTER_X_MM = RAIL_NECK_OUTER_X_MM + DOVETAIL_HORIZ_CLEARANCE_MM  # 24.08 mm
GROOVE_TOP_OUTER_X_MM = RAIL_TOP_OUTER_X_MM + DOVETAIL_HORIZ_CLEARANCE_MM  # 26.08 mm
GROOVE_HEIGHT_MM = RAIL_HEIGHT_MM + DOVETAIL_TOP_CLEARANCE_MM  # 2.75 mm

# Low-profile integrated rear collar stop on White Body (replaces tall protruding back claws!)
REAR_STOP_AXIAL_CLEARANCE_MM = 0.15
REAR_STOP_FRONT_Z_MM = HEAD_Z_REAR_MM - REAR_STOP_AXIAL_CLEARANCE_MM  # -0.50 mm
REAR_STOP_THICKNESS_MM = 3.00  # -3.50 .. -0.50 mm
REAR_STOP_BACK_Z_MM = REAR_STOP_FRONT_Z_MM - REAR_STOP_THICKNESS_MM  # -3.50 mm
CORE2_BACKSTOP_INNER_X_MM = 17.50  # Clears Pogo pins (-8..+8) and rear service arch!
CORE2_BACKSTOP_TOP_Y_MM = -23.80  # Low 3.5 mm collar lip below all screws (-22.0) & Pogo pins (-20.5)

# Part 2 - White Complete Trapezoid Body (world / print frame, desk on Z = 0)
BASE_REAR_SEAT_Z_MM = 17.50  # Clean ~21 mm visible white body height matching concept (~1/3 head)
BASE_DESK_WIDTH_MM = 58.0  # Smooth gentle taper: 47.6 mm neck -> 58.0 mm desk (10 mm narrower than 68 mm head!)
BASE_DESK_Y_FRONT_MM = -25.8  # Flush under overhanging blue chin (-25.9 mm) -> >22 deg fwd stability + full Reset room
BASE_DESK_Y_REAR_MM = 18.5  # Compact 44.3 mm depth matching concept side proportion
BASE_DESK_DEPTH_MM = BASE_DESK_Y_REAR_MM - BASE_DESK_Y_FRONT_MM  # 44.3 mm
BASE_DESK_CORNER_RADIUS_MM = 7.0
BASE_BOTTOM_CHAMFER_MM = 0.80

BASE_NECK_HALF_WIDTH_MM = RAIL_NECK_OUTER_X_MM  # 23.80 mm -> 47.60 mm neck
BASE_NECK_Z_FRONT_MM = 21.40  # Strictly behind Blue Helmet front chin (21.50 mm) -> 0.000 mm^3 overlap!
BASE_NECK_Z_REAR_MM = REAR_STOP_BACK_Z_MM  # -3.50 mm
BASE_NECK_CORNER_RADIUS_MM = 2.0

# Discreet underside + low rear arch & shadow-line front acoustic throat
BASE_FRONT_WALL_THICKNESS_MM = 2.2  # Solid unbroken front white body face (5.5 x 0.4 mm walls)
BASE_FRONT_THROAT_Z_MM = 18.90  # 2.64 mm x 39.6 mm (104 mm^2) clear mic throat tucked under blue chin (21.54 mm)
BASE_REAR_ARCH_X_HALF_MM = 15.00  # 30 mm wide discreet low rear service arch (45 deg chamfered top -> 0 supports)
BASE_REAR_ARCH_Z_TOP_MM = 9.00  # Keeps solid 8.5 mm continuous upper rear body bridge (looks 100% solid from back!)
BASE_FOOT_RIM_REAR_Y_MM = 12.50  # Inner rear limit of open underside cavity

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
        raise ValueError("CORE2_XY_CLEARANCE_MM must be >= 0.15 mm.")
    if BEZEL_RELIEF_SIZE_MM / 2.0 <= CORE2_GLASS_SIZE_MM / 2.0 + CORE2_XY_CLEARANCE_MM:
        raise ValueError("Bezel glass relief must clear Core2 front glass at worst-case shift.")
    if (HEAD_SEAT_Y_MM - GROOVE_HEIGHT_MM) - HEAD_POCKET_HALF_MM < 2.5:
        raise ValueError("Wall above Blue Head dovetail groove must be >= 2.5 mm.")
    if DOVETAIL_FLANK_CLEARANCE_MM < 0.12:
        raise ValueError("DOVETAIL_FLANK_CLEARANCE_MM must be >= 0.12 mm.")


def device_point_to_world(
    x: float,
    y_dev: float,
    z_dev: float,
    tilt_deg: float = TILT_ANGLE_DEG,
) -> Point3:
    """Map `(x, y_dev, z_dev)` from Core2 device frame to assembled world frame."""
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
    """Rigidly transform a Workplane from device frame to assembled world frame."""
    return (
        wp.translate((0.0, HEAD_SEAT_Y_MM, -HEAD_Z_REAR_MM))
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0 - tilt_deg)
        .translate((0.0, 0.0, BASE_REAR_SEAT_Z_MM))
    )


def device_wp_to_blue_head_print(wp: cq.Workplane) -> cq.Workplane:
    """Rigidly orient Blue Head onto print bed (front face Z = 0)."""
    return wp.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0).translate(
        (0.0, 0.0, HEAD_Z_FRONT_MM)
    )


def _rrect_wire(
    u0: float,
    u1: float,
    v0: float,
    v1: float,
    radii: tuple[float, float, float, float],
    to3d: Callable[[float, float], Point3],
) -> cq.Wire:
    """Closed CCW rounded-rectangle wire mapped into 3D by `to3d`."""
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
    """Extrude any planar wire along an arbitrary vector."""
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
    cx, cy = center
    return _rrect_wire(
        cx - width / 2.0,
        cx + width / 2.0,
        cy - height / 2.0,
        cy + height / 2.0,
        (radius, radius, radius, radius),
        lambda u, v: (u, v, z),
    )


def build_core2_reference_device() -> cq.Workplane:
    """Build accurate solid envelope of M5Stack Core2 for AWS in device coordinates."""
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
# Part 1 - Blue Rounded Helmet (V3 symmetric pillowy squircle)
# ---------------------------------------------------------------------------
def head_outer_inset_profile() -> list[tuple[float, float]]:
    """Return `(z_dev, inset_mm)` samples for plush front & rear helmet rounding."""
    samples: list[tuple[float, float]] = []

    # Rear quarter-round (top of print -> zero overhang)
    r_r = HEAD_REAR_ROUND_RADIUS_MM
    for k in range(7):
        a = math.radians(90.0 * k / 6.0)
        z = HEAD_Z_REAR_MM + r_r * (1.0 - math.cos(a))
        d = r_r * (1.0 - math.sin(a))
        samples.append((z, d))

    # Front plush R7.0 arc tangent to 45 deg bed-contact bevel (max overhang = 45 deg!)
    r_f = HEAD_FRONT_ROUND_RADIUS_MM
    d0 = HEAD_FRONT_INSET_MM
    u1 = d0 + (math.sqrt(2.0) - 1.0) * r_f
    for k in range(7):
        phi = math.radians(45.0 * k / 6.0)
        u = u1 - r_f * math.sin(phi)
        d = r_f * (1.0 - math.cos(phi))
        samples.append((HEAD_Z_FRONT_MM - u, d))
    samples.append((HEAD_Z_FRONT_MM, d0))
    return samples


def _head_section_wire(z: float, inset: float) -> cq.Wire:
    """Symmetric squircle cross-section offset inward by `inset` at Z_dev = `z`."""
    r = HEAD_OUTER_CORNER_RADIUS_MM - inset
    h = HEAD_HALF_SIZE_MM - inset
    return _rrect_wire(-h, h, -h, h, (r, r, r, r), lambda u, v: (u, v, z))


def _side_window_wire(x: float, grow: float = 0.0) -> cq.Wire:
    """Enclosed pill side window with R6.5 front arcs + 45 deg print-safe rear chamfers."""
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
    """Build Part 1 (Blue Rounded Helmet) in Core2 device coordinates."""
    validate_parameters()
    wires = [_head_section_wire(z, d) for z, d in head_outer_inset_profile()]
    head = cq.Workplane(obj=cq.Solid.makeLoft(wires, True))

    # 1. Core2 seating cavity (54.60 x 54.60 mm, open rear, front stop on orange rim at +23.75 mm)
    cavity = _rounded_rect_xy(
        HEAD_POCKET_SIZE_MM,
        HEAD_POCKET_SIZE_MM,
        HEAD_POCKET_CORNER_RADIUS_MM,
        HEAD_Z_REAR_MM - 1.0,
        HEAD_Z_FRONT_STOP_MM - (HEAD_Z_REAR_MM - 1.0),
    )
    head = head.cut(cavity)

    # 2. Stepped non-contacting front bezel:
    # 2a. Inner 0.40 mm glass relief recess (51.80 x 51.80 mm, R3.3) right in front of Core2 glass
    #     -> zero contact with the 51.02 mm glass even at worst-case +/-0.30 mm shift!
    #     Tapers cleanly at 45 deg into the outer 50.80 mm visual bezel lip (0 deg print overhang!).
    z_r0 = HEAD_Z_FRONT_STOP_MM - 0.5
    z_r1 = HEAD_Z_FRONT_STOP_MM + BEZEL_RELIEF_DEPTH_MM  # 24.15 mm
    z_taper_end = z_r1 + 0.5 * (BEZEL_RELIEF_SIZE_MM - BEZEL_WINDOW_SIZE_MM)  # 24.65 mm (exact 45 deg!)
    w_r0 = _rounded_rect_wire_xy(BEZEL_RELIEF_SIZE_MM, BEZEL_RELIEF_SIZE_MM, BEZEL_RELIEF_CORNER_RADIUS_MM, z=z_r0)
    w_r1 = _rounded_rect_wire_xy(BEZEL_RELIEF_SIZE_MM, BEZEL_RELIEF_SIZE_MM, BEZEL_RELIEF_CORNER_RADIUS_MM, z=z_r1)
    w_w0 = _rounded_rect_wire_xy(BEZEL_WINDOW_SIZE_MM, BEZEL_WINDOW_SIZE_MM, BEZEL_WINDOW_CORNER_RADIUS_MM, z=z_taper_end)
    w_w1 = _rounded_rect_wire_xy(BEZEL_WINDOW_SIZE_MM, BEZEL_WINDOW_SIZE_MM, BEZEL_WINDOW_CORNER_RADIUS_MM, z=HEAD_Z_FRONT_MM - BEZEL_FRONT_CHAMFER_MM)
    bezel_outer_w = BEZEL_WINDOW_SIZE_MM + 2.0 * BEZEL_FRONT_CHAMFER_MM
    bezel_outer_r = BEZEL_WINDOW_CORNER_RADIUS_MM + BEZEL_FRONT_CHAMFER_MM
    w_f0 = _rounded_rect_wire_xy(bezel_outer_w, bezel_outer_w, bezel_outer_r, z=HEAD_Z_FRONT_MM)
    w_f1 = _rounded_rect_wire_xy(bezel_outer_w, bezel_outer_w, bezel_outer_r, z=HEAD_Z_FRONT_MM + 1.0)
    bezel_tool = cq.Workplane(
        obj=cq.Solid.makeLoft([w_r0, w_r1, w_w0, w_w1, w_f0, w_f1], True)
    )
    head = head.cut(bezel_tool)

    # 3. Enclosed pill side windows + 45 deg outer edge softening
    x_far = HEAD_HALF_SIZE_MM + 6.0
    head = head.cut(_prism(_side_window_wire(-x_far), (2.0 * x_far, 0.0, 0.0)))
    c = SIDE_WINDOW_EDGE_CHAMFER_MM
    for sign in (-1.0, 1.0):
        x_in = sign * (HEAD_HALF_SIZE_MM - c)
        x_out = sign * (HEAD_HALF_SIZE_MM + 0.2)
        chamfer_tool = cq.Solid.makeLoft(
            [_side_window_wire(x_in, 0.0), _side_window_wire(x_out, c + 0.2)], True
        )
        head = head.cut(cq.Workplane(obj=chamfer_tool))

    # 4. Top-rear Port B / Port C cutout with rounded front corners (invisible from front)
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

    # 5. Bottom service opening through helmet jaw (microSD, Microphone, Reset)
    bottom_cut = (
        cq.Workplane("XY")
        .workplane(offset=HEAD_Z_REAR_MM - 1.0)
        .center(0.0, -HEAD_HALF_SIZE_MM + 3.0)
        .rect(2.0 * BOTTOM_BAY_X_HALF_MM, 16.0)
        .extrude(BOTTOM_CUTOUT_Z_FRONT_MM - (HEAD_Z_REAR_MM - 1.0))
    )
    head = head.cut(bottom_cut)

    # 6. Tucked flat neck landing behind the front chin + paired 45 deg female dovetail pockets
    #    Shaves the bottom curve behind Z_dev = 21.5 cleanly to Y_dev = -HEAD_SEAT_Y_MM (-33.1)
    #    so the White Body neck nests smoothly up inside the helmet's lower curve!
    seat_trim = (
        cq.Workplane("XY")
        .workplane(offset=HEAD_Z_REAR_MM - 1.0)
        .center(0.0, -HEAD_SEAT_Y_MM - 4.0)
        .rect(2.0 * (RAIL_NECK_OUTER_X_MM + 0.6), 8.0)
        .extrude(BOTTOM_CUTOUT_Z_FRONT_MM - (HEAD_Z_REAR_MM - 1.0))
    )
    head = head.cut(seat_trim)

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
    """Build Part 1 (Blue Rounded Helmet) in print orientation (front face on Z = 0)."""
    return device_wp_to_blue_head_print(build_blue_head_device())


# ---------------------------------------------------------------------------
# Part 2 - White Complete Trapezoid Body (Concept-Faithful, Solid Front & Sides!)
# ---------------------------------------------------------------------------
def _neck_wire_world() -> cq.Wire:
    """Neck cap wire lying on the tilted helmet seating plane (Y_dev = -HEAD_SEAT_Y_MM)."""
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
    """Smooth, continuous, solid-looking white tapered trapezoid body (matches concept!)."""
    c = BASE_BOTTOM_CHAMFER_MM
    hw = BASE_DESK_WIDTH_MM / 2.0
    r = BASE_DESK_CORNER_RADIUS_MM
    w_bed = _body_section_wire(0.0, hw - c, BASE_DESK_Y_FRONT_MM + c, BASE_DESK_Y_REAR_MM - c, r - c)
    w_foot = _body_section_wire(c, hw, BASE_DESK_Y_FRONT_MM, BASE_DESK_Y_REAR_MM, r)
    chamfer = cq.Solid.makeLoft([w_bed, w_foot], True)

    # Single clean continuous trapezoid loft from desk foot directly up to tilted neck!
    # Gives the exact smooth minimalist silhouette of the concept image (no stepped flange!)
    body = cq.Solid.makeLoft([w_foot, _neck_wire_world()], True)
    return cq.Workplane(obj=chamfer).union(cq.Workplane(obj=body))


def _build_dovetail_features_device() -> cq.Workplane:
    """Male 45 deg dovetail rails + low-profile flush rear collar stops (no tall claws!)."""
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

        # Lower rear end-stop behind Blue Helmet bottom cheek (supports upper Core2 lip with 0 deg overhang)
        stop_lower_pts = [
            (sign * CORE2_BACKSTOP_INNER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_sink),
            (sign * RAIL_NECK_OUTER_X_MM, y_seat),
            (sign * RAIL_TOP_OUTER_X_MM, y_flare_top),
            (sign * RAIL_TOP_OUTER_X_MM, -HEAD_POCKET_HALF_MM),
            (sign * CORE2_BACKSTOP_INNER_X_MM, -HEAD_POCKET_HALF_MM),
        ]
        rear_stop_lower = poly(stop_lower_pts, sign, REAR_STOP_BACK_Z_MM, REAR_STOP_THICKNESS_MM)

        # Low-profile integrated Core2 rear collar lip (only 3.5 mm above Core2 bottom edge!)
        # Stops Core2 from pushing out the back during screen taps without tall sticking-up claws!
        backstop_pts = [
            (sign * CORE2_BACKSTOP_INNER_X_MM, -HEAD_POCKET_HALF_MM - 1.5),
            (sign * RAIL_TOP_OUTER_X_MM, -HEAD_POCKET_HALF_MM - 1.5),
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


def build_white_base() -> cq.Workplane:
    """Build Part 2 (White Complete Body) with unbroken front/sides + discreet bottom/rear access."""
    validate_parameters()
    base = build_body_shell()
    base = base.union(device_wp_to_world(_build_dovetail_features_device()))

    # 1. Open underside interior service cavity (Z_world = -1 .. +45 mm, X in [-19.8, +19.8]):
    #    Stays strictly BEHIND the solid 3.0 mm white front wall (sloped cleanly parallel to front face!)
    #    so from Front, Front-Left 3/4, Front-Right 3/4, and both Sides the white body is 100% SOLID!
    #    From underneath (and rear arch), microSD (full 15 mm pull-out) and Reset are wide open!
    hx = BOTTOM_BAY_X_HALF_MM
    # Inner front wall stays parallel to outer front trapezoid (-25.8 at Z=0.8 -> -21.94 at Z=18.9)
    # offset inward by exact BASE_FRONT_WALL_THICKNESS_MM (2.2 mm):
    #   at Z = 0.0:  Y_inner = -23.77 mm
    #   at Z = 18.9: Y_inner = -19.74 mm (clears full 9.6 x 9.6 mm vertical Reset corridor & angled access!)
    # Inner rear roof slopes inward at exact 45 deg ((12.5, 4.0) -> (-2.5, 19.0)) -> 0 curved overhangs!
    y_out_0 = BASE_DESK_Y_FRONT_MM - (BASE_BOTTOM_CHAMFER_MM * 4.61 / 21.59)
    y_in_bot = y_out_0 + BASE_FRONT_WALL_THICKNESS_MM  # ~ -23.77 mm at Z = 0
    y_in_top = -21.94 + BASE_FRONT_WALL_THICKNESS_MM  # ~ -19.74 mm at Z = 18.9
    cavity_yz_pts = [
        (y_in_bot - 0.2, -1.0),
        (BASE_FOOT_RIM_REAR_Y_MM, -1.0),
        (BASE_FOOT_RIM_REAR_Y_MM, 4.0),
        (-2.5, 19.0),
        (-2.5, 50.0),
        (y_in_top, 50.0),
        (y_in_top, BASE_FRONT_THROAT_Z_MM),
    ]
    cavity_cut = (
        cq.Workplane("YZ")
        .workplane(offset=-hx)
        .polyline(cavity_yz_pts)
        .close()
        .extrude(2.0 * hx)
    )
    base = base.cut(cavity_cut)

    # 2. Discreet shadow-line front acoustic throat right under the overhanging blue chin!
    throat_cut = (
        cq.Workplane("XY")
        .workplane(offset=BASE_FRONT_THROAT_Z_MM)
        .center(0.0, -24.0)
        .rect(2.0 * hx, 20.0)
        .extrude(25.0)
    )
    base = base.cut(throat_cut)

    # 3. Discreet low rear service arch (30 mm wide x 9 mm tall with 45 deg top chamfers ->
    #    leaves an 8.5 mm continuous solid upper rear white body wall so the robot looks complete
    #    from front, 3/4, side, AND back views while keeping bottom/rear Reset & microSD open!)
    ax = BASE_REAR_ARCH_X_HALF_MM
    az = BASE_REAR_ARCH_Z_TOP_MM
    ach = 4.0  # 45 deg chamfer corners -> clean 22 mm straight bridge / zero curved overhangs
    arch_pts = [
        (-ax, -1.0),
        (ax, -1.0),
        (ax, az - ach),
        (ax - ach, az),
        (-ax + ach, az),
        (-ax, az - ach),
    ]
    rear_arch = (
        cq.Workplane("XZ")
        .workplane(offset=0.0)
        .polyline(arch_pts)
        .close()
        .extrude(-25.0)  # XZ normal points -Y, so -25.0 extrudes toward +Y (rear)!
    )
    base = base.cut(rear_arch)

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


def evaluate_stability() -> dict[str, float]:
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
    parser = argparse.ArgumentParser(
        description="Build and export the LBSocial Core2 Desktop Companion (V3 concept-faithful form)."
    )
    parser.add_argument("--check", action="store_true", help="Validate without writing STLs.")
    parser.add_argument(
        "--part",
        choices=("all", "blue-head", "white-base", "assembly"),
        default="all",
        help="Which part(s) to export.",
    )
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR, help="Output directory.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    blue_head = build_blue_head()
    white_base = build_white_base()
    assembly = build_assembly_model()

    bh_m = inspect_part(blue_head, "blue_head")
    wb_m = inspect_part(white_base, "white_base")
    asm_m = inspect_part(assembly, "assembly")
    stab = evaluate_stability()

    print("LBSocial Core2 Desktop Companion (V3 concept-faithful form)")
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
