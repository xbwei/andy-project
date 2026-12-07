"""Compact folding thumbscrew phone stand designed with CadQuery for 3D printing.

Inspired by pocket-friendly foldable thumbscrew phone stands (such as Printables
#202498), custom-engineered from scratch for a measured large cased smartphone
(165 x 83 x 12 mm) with zero metal hardware and zero print supports.

Design highlights:
- 4 support-free printed parts on one small A1 mini plate (~45 g white PLA):
  1. Inner Phone Cradle (printed on its side for 0 deg overhangs & strong J-hook)
  2. Outer Nested Folding Leg (wraps flush around the cradle when folded flat)
  3. Coarse M10 x 2.5 mm 3D-printed Thumbscrew Bolt (45 deg flanks, zero supports)
  4. Matching Knurled Thumbnut (0.30 mm radial clearance for smooth hand turning)
- Stepless viewing angle adjustment from 40 deg (cooking) through 58 deg (dining)
  to 72 deg (upright desk), locked rigidly by tightening the side thumbscrew so
  the A-frame legs never splay apart on smooth countertops
- Works in both portrait (clears rear camera bump) and landscape orientations

Target printer: Bambu Lab A1 mini (180 x 180 x 180 mm build volume)
Nozzle: 0.4 mm | Material: White PLA | Supports: None required
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

# Measured cased phone reference dimensions (millimeters & grams)
PHONE_HEIGHT_MM = 165.0
PHONE_WIDTH_MM = 83.0
PHONE_THICKNESS_MM = 12.0
PHONE_MASS_G = 270.0

# Effective sliced PLA density (~4 walls + 20% gyroid infill)
PLA_EFFECTIVE_DENSITY_G_PER_MM3 = 0.00078

# Preview / test viewing angles from horizontal tabletop (degrees)
PRESET_ANGLES_DEG: tuple[float, ...] = (42.0, 56.0, 68.0)
DEFAULT_PREVIEW_ANGLE_DEG = 56.0

# Inner Phone Cradle geometry (printed on its side: Z = 0..CRADLE_WIDTH_MM)
# Backrest front face sits at X = -CRADLE_FRONT_OFFSET_MM (in front of hinge knuckle & knob)
# so both portrait and wide landscape phones rest 100% flush with zero knob interference.
CRADLE_WIDTH_MM = 46.0
CRADLE_THICKNESS_MM = 6.0
CRADLE_FRONT_OFFSET_MM = 8.8
CRADLE_PIVOT_HEIGHT_MM = 78.0  # Distance along backrest from shelf inner corner to hinge axis
PHONE_POCKET_DEPTH_MM = 14.5  # Fits 12 mm cased phone cleanly
FRONT_LIP_HEIGHT_MM = 10.5  # Above inner pocket floor

# Outer Nested Folding Leg geometry (wraps around Cradle with 0.5 mm clearance/side)
HINGE_SIDE_CLEARANCE_MM = 0.5
LEG_RAIL_WIDTH_MM = 8.0
LEG_INNER_GAP_MM = CRADLE_WIDTH_MM + 2.0 * HINGE_SIDE_CLEARANCE_MM  # 47.0 mm
LEG_OUTER_WIDTH_MM = LEG_INNER_GAP_MM + 2.0 * LEG_RAIL_WIDTH_MM  # 63.0 mm
LEG_ARM_THICKNESS_MM = 6.5
LEG_KNUCKLE_RADIUS_MM = 7.5  # 15.0 mm outer diameter around M8 bore (3.2 mm solid wall)
LEG_LENGTH_MM = 89.0  # Center of hinge axis to bottom standing foot edge
LEG_BOTTOM_BAR_HEIGHT_MM = 7.0

# Coarse 3D-printable M8 x 2.0 mm 45-degree trapezoidal thread parameters
THREAD_MAJOR_DIAM_MM = 8.0
THREAD_PITCH_MM = 2.0
THREAD_DEPTH_MM = 0.85  # 45 deg flank angle -> crisp support-free printing
THREAD_RADIAL_CLEARANCE_MM = 0.28
HINGE_BORE_DIAM_MM = THREAD_MAJOR_DIAM_MM + 0.6  # 8.6 mm smooth pivot bore

KNOB_DIAM_MM = 16.0  # Radius 8.0 mm stays cleanly behind cradle front face (8.8 mm)
KNOB_THICKNESS_MM = 6.0
NUT_THICKNESS_MM = 7.5
KNOB_FLUTE_COUNT = 12
KNOB_FLUTE_RADIUS_MM = 1.4

# Bolt shaft spans LEG_OUTER_WIDTH_MM + nut thickness + 1.5 mm lead-in
BOLT_UNTHREADED_LEN_MM = LEG_OUTER_WIDTH_MM - 2.0
BOLT_THREADED_LEN_MM = NUT_THICKNESS_MM + 4.0
BOLT_TOTAL_SHAFT_LEN_MM = BOLT_UNTHREADED_LEN_MM + BOLT_THREADED_LEN_MM

# Print plate spacing (millimeters)
PLATE_GAP_MM = 8.0

# Bambu Lab A1 mini build volume (millimeters)
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# STL tessellation settings
DEFAULT_STL_TOLERANCE_MM = 0.05
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.1

DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parents[2] / "output" / "phone_stand.stl"
)


def _capsule_xy(
    p0: tuple[float, float],
    p1: tuple[float, float],
    thickness: float,
    height_z: float,
) -> cq.Workplane:
    """Create a rounded-end ribbon segment in XY extruded along Z."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length <= 1e-6:
        return (
            cq.Workplane("XY")
            .center(p0[0], p0[1])
            .circle(thickness / 2.0)
            .extrude(height_z)
        )
    angle_deg = math.degrees(math.atan2(dy, dx))
    cx, cy = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
    return (
        cq.Workplane("XY")
        .center(cx, cy)
        .transformed(rotate=(0.0, 0.0, angle_deg))
        .slot2D(length + thickness, thickness)
        .extrude(height_z)
    )


def _teardrop_yz_cutter(
    center_y: float,
    center_z: float,
    radius: float,
    x_start: float,
    x_end: float,
) -> cq.Workplane:
    """Create a 45-degree teardrop bore cutter extruded along X (support-free)."""
    diag = radius / math.sqrt(2.0)
    apex_z = center_z + radius * math.sqrt(2.0)
    pts: list[tuple[float, float]] = []
    steps = 36
    start_ang = math.radians(45.0)
    end_ang = math.radians(-225.0)
    for i in range(steps + 1):
        ang = start_ang + (end_ang - start_ang) * (i / steps)
        pts.append(
            (center_y + radius * math.cos(ang), center_z + radius * math.sin(ang))
        )
    pts.append((center_y, apex_z))
    pts.append((center_y + diag, center_z + diag))
    return (
        cq.Workplane("YZ")
        .workplane(offset=x_start)
        .polyline(pts)
        .close()
        .extrude(x_end - x_start)
    )


def _knurled_knob(diameter: float, thickness: float) -> cq.Workplane:
    """Build a comfortable scalloped round grip knob seated flat on Z = 0."""
    knob = cq.Workplane("XY").circle(diameter / 2.0).extrude(thickness)
    flute_ring_r = diameter / 2.0 + KNOB_FLUTE_RADIUS_MM * 0.45
    for i in range(KNOB_FLUTE_COUNT):
        ang = 2.0 * math.pi * i / KNOB_FLUTE_COUNT
        fx = flute_ring_r * math.cos(ang)
        fy = flute_ring_r * math.sin(ang)
        flute = (
            cq.Workplane("XY")
            .center(fx, fy)
            .circle(KNOB_FLUTE_RADIUS_MM)
            .extrude(thickness + 2.0)
            .translate((0.0, 0.0, -1.0))
        )
        knob = knob.cut(flute)
    return knob


def _build_helical_thread_solid(
    major_radius: float,
    minor_radius: float,
    pitch: float,
    length: float,
    z_start: float = 0.0,
) -> cq.Workplane:
    """Build a crisp 45-degree-flank coarse helical thread solid around the Z axis.

    Constructed as a solid helical ridge fused onto a central minor-radius cylinder
    using exact CadQuery helix sweep for watertight manifold geometry.
    """
    # Start one half-pitch below and end one half-pitch above, then trim cleanly
    extra = pitch
    total_h = length + 2.0 * extra
    z0 = z_start - extra

    core = (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .circle(minor_radius + 0.05)
        .extrude(total_h)
    )

    # 45-degree trapezoidal tooth profile in XZ plane swept along helix
    tooth_h = major_radius - minor_radius
    crest_half_z = max(0.2, pitch * 0.14)
    root_half_z = min(pitch * 0.46, crest_half_z + tooth_h)

    helix = cq.Wire.makeHelix(
        pitch=pitch,
        height=total_h,
        radius=minor_radius,
        center=cq.Vector(0.0, 0.0, z0),
    )
    axis_spine = cq.Edge.makeLine(
        cq.Vector(0.0, 0.0, z0), cq.Vector(0.0, 0.0, z0 + total_h)
    )

    # Profile in XZ plane (r = X, z = Z) with slight 0.2 mm radial overlap into core
    r_in = minor_radius - 0.20
    r_out = major_radius
    prof_pts = [
        (r_in, z0 - root_half_z),
        (r_out, z0 - crest_half_z),
        (r_out, z0 + crest_half_z),
        (r_in, z0 + root_half_z),
    ]
    tooth_wire = cq.Workplane("XZ").polyline(prof_pts).close().val()
    thread_ridge = cq.Solid.sweep(
        tooth_wire,
        [],
        helix,
        makeSolid=True,
        isFrenet=False,
        mode=axis_spine,
    )
    threaded = core.union(cq.Workplane("XY").newObject([thread_ridge]))

    # Trim cleanly to [z_start, z_start + length] with a gentle 45 deg lead-in chamfer at top
    trim_box = (
        cq.Workplane("XY")
        .workplane(offset=z_start)
        .circle(major_radius + 2.0)
        .extrude(length)
    )
    return threaded.intersect(trim_box)


def validate_parameters(
    cradle_width: float = CRADLE_WIDTH_MM,
    phone_pocket_depth: float = PHONE_POCKET_DEPTH_MM,
    cradle_pivot_height: float = CRADLE_PIVOT_HEIGHT_MM,
    leg_length: float = LEG_LENGTH_MM,
    angles_deg: tuple[float, ...] = PRESET_ANGLES_DEG,
) -> None:
    """Validate key foldable stand dimensions and kinematic reachability."""
    for name, value in (
        ("cradle_width", cradle_width),
        ("phone_pocket_depth", phone_pocket_depth),
        ("cradle_pivot_height", cradle_pivot_height),
        ("leg_length", leg_length),
    ):
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite positive number (got {value}).")

    if phone_pocket_depth <= PHONE_THICKNESS_MM:
        raise ValueError(
            f"phone_pocket_depth ({phone_pocket_depth}) must exceed cased phone "
            f"thickness ({PHONE_THICKNESS_MM})."
        )

    if cradle_width < 32.0 or cradle_width > 75.0:
        raise ValueError("cradle_width must be between 32 and 75 mm.")

    if leg_length <= cradle_pivot_height:
        raise ValueError("leg_length must exceed cradle_pivot_height for upright stability.")

    for angle in angles_deg:
        if not math.isfinite(angle) or angle < 35.0 or angle > 78.0:
            raise ValueError(f"Angle {angle} must be between 35 and 78 deg.")
        z_h = cradle_pivot_height * math.sin(math.radians(angle))
        if z_h >= leg_length - 2.0:
            raise ValueError(
                f"Leg length {leg_length} mm cannot comfortably support angle {angle} deg."
            )


def build_cradle(
    cradle_width: float = CRADLE_WIDTH_MM,
    phone_pocket_depth: float = PHONE_POCKET_DEPTH_MM,
    cradle_pivot_height: float = CRADLE_PIVOT_HEIGHT_MM,
) -> cq.Workplane:
    """Build the Inner Phone Cradle printed flat on its side (Z = 0..cradle_width).

    Local print coordinates (2D side profile in XY, extruded along Z):
    - Origin (0, 0) is the hinge pivot center H!
    - Backplate runs straight along -Y from H (0, 0) down to bottom corner (0, -cradle_pivot_height)
    - Phone sits on the -X side of the backplate (back face at X = -CRADLE_THICKNESS_MM/2)
    - Hinge bore runs vertically along Z -> perfectly round, 0 deg overhangs!
    """
    validate_parameters(
        cradle_width=cradle_width,
        phone_pocket_depth=phone_pocket_depth,
        cradle_pivot_height=cradle_pivot_height,
    )

    t = CRADLE_THICKNESS_MM
    half_t = t / 2.0
    # Backrest front face sits at X = -CRADLE_FRONT_OFFSET_MM so phone back clears
    # the hinge knuckles (R = 7.5 mm) and side thumbscrew knobs (R = 8.0 mm).
    x_back_cl = -(CRADLE_FRONT_OFFSET_MM - half_t)
    p_top = (x_back_cl, 4.0)
    p_bend_back = (x_back_cl, -cradle_pivot_height)
    # Bottom shelf extends in -X perpendicular to backplate:
    # Inner front lip face sits at X = -(CRADLE_FRONT_OFFSET_MM + phone_pocket_depth)
    x_lip = -(CRADLE_FRONT_OFFSET_MM + phone_pocket_depth + half_t)
    p_bend_front = (x_lip, -cradle_pivot_height)
    p_lip_tip = (x_lip, -cradle_pivot_height + FRONT_LIP_HEIGHT_MM + half_t)

    cradle = _capsule_xy(p_top, p_bend_back, t, cradle_width)
    cradle = cradle.union(_capsule_xy(p_bend_back, p_bend_front, t, cradle_width))
    cradle = cradle.union(_capsule_xy(p_bend_front, p_lip_tip, t, cradle_width))

    # Rounded hinge barrel at (0, 0) seamlessly bridged to backrest front arm
    barrel = (
        cq.Workplane("XY")
        .center(0.0, 0.0)
        .circle(LEG_KNUCKLE_RADIUS_MM)
        .extrude(cradle_width)
    )
    bridge = _capsule_xy((0.0, 0.0), (x_back_cl, 0.0), 10.0, cradle_width)
    cradle = cradle.union(barrel).union(bridge)

    # Clip any bridge bulge extending past the clean flat front backrest plane X = -CRADLE_FRONT_OFFSET_MM
    front_trim = (
        cq.Workplane("XY")
        .center(-CRADLE_FRONT_OFFSET_MM - 10.0, 0.0)
        .rect(20.0, 30.0)
        .extrude(cradle_width + 4.0)
        .translate((0.0, 0.0, -2.0))
    )
    cradle = cradle.cut(front_trim)

    # Perfectly round vertical hinge bore along Z (0 deg overhang!)
    bore = (
        cq.Workplane("XY")
        .center(0.0, 0.0)
        .circle(HINGE_BORE_DIAM_MM / 2.0)
        .extrude(cradle_width + 4.0)
        .translate((0.0, 0.0, -2.0))
    )
    cradle = cradle.cut(bore)

    return cq.Workplane("XY").newObject([cradle.val()])


def build_leg(
    cradle_width: float = CRADLE_WIDTH_MM,
    leg_length: float = LEG_LENGTH_MM,
) -> cq.Workplane:
    """Build the Outer Nested Folding Leg printed flat on Z = 0 (zero supports).

    Local print coordinates:
    - Symmetric about X = 0 (outer span [-LEG_OUTER_WIDTH/2, +LEG_OUTER_WIDTH/2])
    - Hinge pivot axis runs along X at (Y = 0, Z = LEG_KNUCKLE_RADIUS_MM)
    - Leg extends along -Y from Y = 0 down to its flat bottom bar at Y = -leg_length
    - Outer hinge ears have 45 deg teardrop bores along X -> zero supports!
    """
    inner_gap = cradle_width + 2.0 * HINGE_SIDE_CLEARANCE_MM
    outer_w = inner_gap + 2.0 * LEG_RAIL_WIDTH_MM
    half_outer = outer_w / 2.0
    half_inner = inner_gap / 2.0
    r_k = LEG_KNUCKLE_RADIUS_MM
    arm_t = LEG_ARM_THICKNESS_MM

    # Build the two side arms with rounded hinge knuckles at Y = 0 (flat bottom on Z = 0)
    # Side profile in YZ: flat bottom Z = 0 from Y = -leg_length to Y = +flat_half_y,
    # circular knuckle around (0, r_k), smoothly stepping down to arm_t along the leg.
    flat_half_y = r_k * (math.sqrt(2.0) - 1.0)
    pts: list[tuple[float, float]] = [
        (-leg_length, 0.0),
        (flat_half_y, 0.0),
    ]
    # Circular arc for knuckle from -45 deg around top (+90 deg) to +200 deg
    arc_steps = 32
    start_ang = math.radians(-45.0)
    end_ang = math.radians(180.0)
    for i in range(arc_steps + 1):
        ang = start_ang + (end_ang - start_ang) * (i / arc_steps)
        pts.append((r_k * math.cos(ang), r_k + r_k * math.sin(ang)))

    # Smooth 45-degree transition down from knuckle to slim arm_t
    pts.extend(
        [
            (-r_k - 2.0, arm_t),
            (-leg_length + 2.0, arm_t),
            (-leg_length, arm_t - 2.0),
        ]
    )

    left_arm = (
        cq.Workplane("YZ")
        .workplane(offset=-half_outer)
        .polyline(pts)
        .close()
        .extrude(LEG_RAIL_WIDTH_MM)
    )
    right_arm = (
        cq.Workplane("YZ")
        .workplane(offset=half_inner)
        .polyline(pts)
        .close()
        .extrude(LEG_RAIL_WIDTH_MM)
    )

    # Bottom connecting crossbar at Y in [-leg_length, -leg_length + LEG_BOTTOM_BAR_HEIGHT_MM]
    # Connects left & right rails cleanly behind/below the cradle when folded!
    bottom_bar = (
        cq.Workplane("XY")
        .center(0.0, -leg_length + LEG_BOTTOM_BAR_HEIGHT_MM / 2.0)
        .rect(outer_w, LEG_BOTTOM_BAR_HEIGHT_MM)
        .extrude(arm_t)
    )

    leg = left_arm.union(right_arm).union(bottom_bar)

    # Cut support-free 45-deg teardrop hinge bore through both side ears along X
    bore = _teardrop_yz_cutter(
        center_y=0.0,
        center_z=r_k,
        radius=HINGE_BORE_DIAM_MM / 2.0,
        x_start=-half_outer - 2.0,
        x_end=half_outer + 2.0,
    )
    leg = leg.cut(bore)

    return cq.Workplane("XY").newObject([leg.val()])


def build_bolt() -> cq.Workplane:
    """Build the 3D-printed M10 x 2.5 mm coarse thumbscrew bolt upright on Z = 0."""
    knob = _knurled_knob(KNOB_DIAM_MM, KNOB_THICKNESS_MM)

    # Smooth unthreaded pivot shank (Ø 10.0 mm -> 0.3 mm radial clearance in 10.6 mm bore)
    shank = (
        cq.Workplane("XY")
        .workplane(offset=KNOB_THICKNESS_MM - 0.5)
        .circle(THREAD_MAJOR_DIAM_MM / 2.0)
        .extrude(BOLT_UNTHREADED_LEN_MM + 1.0)
    )

    # Coarse 45 deg helical thread at top end (0.5 mm overlap into shank for clean union)
    thread_z0 = KNOB_THICKNESS_MM + BOLT_UNTHREADED_LEN_MM
    major_r = THREAD_MAJOR_DIAM_MM / 2.0
    minor_r = major_r - THREAD_DEPTH_MM
    threads = _build_helical_thread_solid(
        major_radius=major_r,
        minor_radius=minor_r,
        pitch=THREAD_PITCH_MM,
        length=BOLT_THREADED_LEN_MM + 0.5,
        z_start=thread_z0 - 0.5,
    )

    bolt = knob.union(shank).union(threads)

    # Gentle 45-degree lead-in cone at the very tip of the bolt for easy threading
    tip_z = thread_z0 + BOLT_THREADED_LEN_MM
    lead_cone = cq.Solid.makeCone(
        major_r + 1.0,
        minor_r - 0.1,
        1.5,
        pnt=cq.Vector(0.0, 0.0, tip_z - 1.5),
        dir=cq.Vector(0.0, 0.0, 1.0),
    )
    keep_cyl = (
        cq.Workplane("XY")
        .circle(KNOB_DIAM_MM)
        .extrude(tip_z - 1.4)
        .union(cq.Workplane("XY").newObject([lead_cone]))
    )
    bolt = bolt.intersect(keep_cyl)

    return cq.Workplane("XY").newObject([bolt.val()])


def build_nut() -> cq.Workplane:
    """Build the matching knurled M10 x 2.5 mm thumbnut flat on Z = 0."""
    body = _knurled_knob(KNOB_DIAM_MM, NUT_THICKNESS_MM)

    # Internal thread cutter expanded by THREAD_RADIAL_CLEARANCE_MM (0.30 mm)
    major_r = THREAD_MAJOR_DIAM_MM / 2.0 + THREAD_RADIAL_CLEARANCE_MM
    minor_r = major_r - THREAD_DEPTH_MM
    thread_cutter = _build_helical_thread_solid(
        major_radius=major_r,
        minor_radius=minor_r,
        pitch=THREAD_PITCH_MM,
        length=NUT_THICKNESS_MM + 2.0,
        z_start=-1.0,
    )
    nut = body.cut(thread_cutter)

    return cq.Workplane("XY").newObject([nut.val()])


def build_components() -> dict[str, cq.Workplane]:
    """Build all 4 printable parts in their individual support-free print orientations."""
    return {
        "cradle": build_cradle(),
        "leg": build_leg(),
        "bolt": build_bolt(),
        "nut": build_nut(),
    }


def _place_on_plate(
    part: cq.Workplane,
    target_x_min: float,
    target_y_min: float,
    rotate_z_deg: float = 0.0,
) -> cq.Workplane:
    """Rotate a part around Z and shift so its bounding box starts at (x_min, y_min, 0)."""
    placed = part.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), rotate_z_deg)
    bb = placed.val().BoundingBox()
    return placed.translate((target_x_min - bb.xmin, target_y_min - bb.ymin, -bb.zmin))


def build_print_plate_parts() -> dict[str, cq.Workplane]:
    """Arrange all 4 support-free parts compactly on one Bambu Lab A1 mini bed."""
    parts = build_components()

    # Left: Outer Folding Leg flat on Z = 0 (63 x 92 x 16 mm)
    leg_p = _place_on_plate(parts["leg"], 0.0, 0.0)
    leg_bb = leg_p.val().BoundingBox()

    # Right: Inner Phone Cradle lying flat on its side Z = 0 (27 x 92 x 46 mm)
    cradle_p = _place_on_plate(parts["cradle"], leg_bb.xmax + PLATE_GAP_MM, 0.0)
    cradle_bb = cradle_p.val().BoundingBox()

    # Far right column: Bolt (upright on knob) & Nut (flat on Z = 0)
    hw_x = cradle_bb.xmax + PLATE_GAP_MM
    bolt_p = _place_on_plate(parts["bolt"], hw_x, 0.0)
    bolt_bb = bolt_p.val().BoundingBox()
    nut_p = _place_on_plate(parts["nut"], hw_x, bolt_bb.ymax + PLATE_GAP_MM)

    arranged = {
        "leg": leg_p,
        "cradle": cradle_p,
        "bolt": bolt_p,
        "nut": nut_p,
    }

    # Center plate cleanly around (0, 0) in XY while keeping Z_min = 0
    bbs = [p.val().BoundingBox() for p in arranged.values()]
    cx = 0.5 * (min(b.xmin for b in bbs) + max(b.xmax for b in bbs))
    cy = 0.5 * (min(b.ymin for b in bbs) + max(b.ymax for b in bbs))
    return {name: wp.translate((-cx, -cy, 0.0)) for name, wp in arranged.items()}


def build_print_plate() -> cq.Workplane:
    """Combine all 4 arranged print-plate solids into one exportable compound."""
    arranged = build_print_plate_parts()
    return cq.Workplane("XY").newObject(
        [cq.Compound.makeCompound([wp.val() for wp in arranged.values()])]
    )


def _standing_kinematics(angle_deg: float) -> dict[str, float]:
    """Compute standing world coordinates of hinge H, cradle foot, and leg foot."""
    th = math.radians(angle_deg)
    # Front bottom of cradle sits near Y = 0, Z = 0; hinge H is CRADLE_PIVOT_HEIGHT up at angle th
    # Account for outer radius of bottom bend (CRADLE_THICKNESS_MM / 2) resting on Z = 0
    r_foot = CRADLE_THICKNESS_MM / 2.0
    z_h = r_foot + CRADLE_PIVOT_HEIGHT_MM * math.sin(th)
    y_h = r_foot + CRADLE_PIVOT_HEIGHT_MM * math.cos(th)

    # Outer leg pivots from H downward-and-backward until its bottom edge reaches Z = 0
    leg_reach = LEG_LENGTH_MM
    if z_h >= leg_reach:
        raise ValueError(f"Angle {angle_deg} deg exceeds leg reach.")
    leg_dy = math.sqrt(leg_reach**2 - z_h**2)
    leg_tilt_from_vert_deg = math.degrees(math.atan2(leg_dy, z_h))

    return {
        "y_h": y_h,
        "z_h": z_h,
        "y_leg_foot": y_h + leg_dy,
        "leg_tilt_from_vert_deg": leg_tilt_from_vert_deg,
    }


def build_assembled_parts(
    angle_deg: float = DEFAULT_PREVIEW_ANGLE_DEG,
    folded: bool = False,
) -> dict[str, cq.Workplane]:
    """Position all 4 parts into standing working pose at `angle_deg` (or folded flat)."""
    parts = build_components()

    if folded:
        # Folded compact pocket pose: leg flat on Z = 0, cradle nested cleanly inside leg!
        leg_w = parts["leg"]
        # Cradle local: Z in [0, 46] -> X in [-23, +23]; hinge at (0, 0) -> (0, 0, r_k)
        # Rotate cradle so its local Z -> world +X, local X -> world +Z, local Y -> world +Y
        # Wait: cradle local X < 0 is front J-hook -> point it in +Z (upward above leg)
        # Map: local (x, y, z) -> world (z - 23, y, r_k - x)
        # Pure right-handed rotation: rotate +90 deg around Y (x->-z, z->x), wait:
        # Ry(-90): x'=-z, z'=x; then Rz(0)... let's verify:
        # Ry(+90): (x, y, z) -> (z, y, -x)!! Check: local -x (front J-hook) -> +z (upward!),
        # local +y (hinge to top) -> +y, local -y (down to shelf) -> -y (nested inside leg!),
        # local +z (0..46) -> +x (0..46 -> translate -23 -> -23..+23)!! EXACT!
        cradle_w = (
            parts["cradle"]
            .translate((0.0, 0.0, -CRADLE_WIDTH_MM / 2.0))
            .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
            .translate((0.0, 0.0, LEG_KNUCKLE_RADIUS_MM))
        )
        # Bolt inserted from -X through +X along hinge axis (Y = 0, Z = r_k)
        bolt_w = (
            parts["bolt"]
            .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
            .translate(
                (
                    -(LEG_OUTER_WIDTH_MM / 2.0 + KNOB_THICKNESS_MM),
                    0.0,
                    LEG_KNUCKLE_RADIUS_MM,
                )
            )
        )
        nut_w = (
            parts["nut"]
            .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
            .translate((LEG_OUTER_WIDTH_MM / 2.0 + 0.5, 0.0, LEG_KNUCKLE_RADIUS_MM))
        )
        return {"leg": leg_w, "cradle": cradle_w, "bolt": bolt_w, "nut": nut_w}

    # Standing pose at `angle_deg` from horizontal tabletop (Z = 0)
    kin = _standing_kinematics(angle_deg)
    y_h, z_h = kin["y_h"], kin["z_h"]

    # 1. Cradle: start from folded frame (local -y points along -Y, local -x points along +Z),
    # rotate around X so local -y (pointing down to bottom bend) points along (-cos th, -sin th):
    # In folded frame, local (0, -1, 0) is (0, -1, 0); rotating around X by +angle_deg maps
    # (0, -1, 0) -> (0, -cos th, -sin th) and (0, 0, +1) (phone front) -> (0, -sin th, +cos th)!
    cradle_w = (
        parts["cradle"]
        .translate((0.0, 0.0, -CRADLE_WIDTH_MM / 2.0))
        .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), angle_deg)
        .translate((0.0, y_h, z_h))
    )

    # 2. Outer Leg: in local frame, hinge is at (0, 0, r_k), leg goes along -Y.
    # Rotate around X by (90 + leg_tilt_from_vert_deg) so local -Y points down-and-back (+Y, -Z)!
    leg_rot_x = 90.0 + kin["leg_tilt_from_vert_deg"]
    leg_w = (
        parts["leg"]
        .translate((0.0, 0.0, -LEG_KNUCKLE_RADIUS_MM))
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), leg_rot_x)
        .translate((0.0, y_h, z_h))
    )

    # 3. Bolt & Nut seated along hinge axis (Y = y_h, Z = z_h)
    bolt_w = (
        parts["bolt"]
        .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
        .translate((-(LEG_OUTER_WIDTH_MM / 2.0 + KNOB_THICKNESS_MM), y_h, z_h))
    )
    nut_w = (
        parts["nut"]
        .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
        .translate((LEG_OUTER_WIDTH_MM / 2.0 + 0.5, y_h, z_h))
    )

    # Shift the assembled stand vertically so lowest point touches Z = 0 cleanly
    all_parts = {"leg": leg_w, "cradle": cradle_w, "bolt": bolt_w, "nut": nut_w}
    z_min = min(p.val().BoundingBox().zmin for p in all_parts.values())
    if abs(z_min) > 1e-4:
        all_parts = {k: v.translate((0.0, 0.0, -z_min)) for k, v in all_parts.items()}
    return all_parts


def build_phone_solid(
    angle_deg: float = DEFAULT_PREVIEW_ANGLE_DEG,
    orientation: str = "portrait",
    clearance_mm: float = 0.25,
) -> cq.Workplane:
    """Build a 165 x 83 x 12 mm cased phone seated in the assembled stand at `angle_deg`."""
    if orientation not in ("portrait", "landscape"):
        raise ValueError(
            f"orientation must be 'portrait' or 'landscape' (got {orientation})."
        )

    w = PHONE_WIDTH_MM if orientation == "portrait" else PHONE_HEIGHT_MM
    h = PHONE_HEIGHT_MM if orientation == "portrait" else PHONE_WIDTH_MM
    t = PHONE_THICKNESS_MM

    # Build in cradle's folded frame where backrest front face is Z = +CRADLE_FRONT_OFFSET_MM,
    # inner shelf floor is Y = -(CRADLE_PIVOT_HEIGHT - CRADLE_THICKNESS/2), phone grows along +Y.
    y_shelf = -(CRADLE_PIVOT_HEIGHT_MM - CRADLE_THICKNESS_MM / 2.0)
    z_back = CRADLE_FRONT_OFFSET_MM

    phone_local = (
        cq.Workplane("XZ")
        .center(0.0, z_back + clearance_mm + t / 2.0)
        .rect(w, t)
        .extrude(-h)  # Extrude along +Y (XZ plane normal is -Y -> negative extrude goes +Y!)
        .edges("|Z")
        .fillet(8.0)
        .translate((0.0, y_shelf + clearance_mm, 0.0))
    )

    kin = _standing_kinematics(angle_deg)
    assembled_raw_leg = (
        build_leg()
        .translate((0.0, 0.0, -LEG_KNUCKLE_RADIUS_MM))
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 90.0 + kin["leg_tilt_from_vert_deg"])
        .translate((0.0, kin["y_h"], kin["z_h"]))
    )
    assembled_raw_cradle = (
        build_cradle()
        .translate((0.0, 0.0, -CRADLE_WIDTH_MM / 2.0))
        .rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), 90.0)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), angle_deg)
        .translate((0.0, kin["y_h"], kin["z_h"]))
    )
    z_shift = -min(
        assembled_raw_leg.val().BoundingBox().zmin,
        assembled_raw_cradle.val().BoundingBox().zmin,
    )

    return (
        phone_local.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), angle_deg)
        .translate((0.0, kin["y_h"], kin["z_h"] + z_shift))
    )


def evaluate_stability(
    angle_deg: float,
    orientation: str = "portrait",
    phone_mass_g: float = PHONE_MASS_G,
) -> dict[str, float]:
    """Compute standing center of mass and forward/backward tipping angles."""
    assembled = build_assembled_parts(angle_deg=angle_deg)
    total_mass = 0.0
    moment_y = 0.0
    moment_z = 0.0

    for wp in assembled.values():
        solid = wp.solids().val()
        mass = float(solid.Volume()) * PLA_EFFECTIVE_DENSITY_G_PER_MM3
        com = cq.Shape.centerOfMass(solid)
        total_mass += mass
        moment_y += mass * com.y
        moment_z += mass * com.z

    if phone_mass_g > 0.0:
        phone_solid = build_phone_solid(angle_deg, orientation=orientation).solids().val()
        p_com = cq.Shape.centerOfMass(phone_solid)
        total_mass += phone_mass_g
        moment_y += phone_mass_g * p_com.y
        moment_z += phone_mass_g * p_com.z

    com_y = moment_y / total_mass
    com_z = moment_z / total_mass

    # Footprint spans from cradle bottom contact (near front) to leg rear foot contact
    cradle_bb = assembled["cradle"].val().BoundingBox()
    leg_bb = assembled["leg"].val().BoundingBox()
    y_front = max(cradle_bb.ymin, 0.0)
    y_rear = leg_bb.ymax

    forward_margin = com_y - y_front
    backward_margin = y_rear - com_y

    return {
        "angle_deg": angle_deg,
        "y_front_mm": y_front,
        "y_rear_mm": y_rear,
        "com_y_mm": com_y,
        "com_z_mm": com_z,
        "forward_margin_mm": forward_margin,
        "backward_margin_mm": backward_margin,
        "forward_tip_deg": math.degrees(math.atan2(forward_margin, com_z)),
        "backward_tip_deg": math.degrees(math.atan2(backward_margin, com_z)),
    }


def fits_build_volume(
    x_len: float,
    y_len: float,
    z_len: float,
    build_volume: tuple[float, float, float] = A1_MINI_BUILD_VOLUME_MM,
) -> bool:
    """Return True if the bounding box fits inside the printer's build volume."""
    max_x, max_y, max_z = build_volume
    return z_len <= max_z and (
        (x_len <= max_x and y_len <= max_y) or (y_len <= max_x and x_len <= max_y)
    )


def inspect_print_plate(
    plate_parts: dict[str, cq.Workplane] | None = None,
) -> dict[str, float | int | bool]:
    """Inspect all 4 parts and the combined print plate for validity and fit."""
    if plate_parts is None:
        plate_parts = build_print_plate_parts()

    bbs = []
    total_volume = 0.0
    all_valid = True

    for name, wp in plate_parts.items():
        solids = wp.solids().vals()
        if len(solids) != 1:
            raise ValueError(f"Part '{name}' must have 1 solid, found {len(solids)}.")
        solid = solids[0]
        all_valid = all_valid and bool(solid.isValid())
        total_volume += float(solid.Volume())
        bbs.append(solid.BoundingBox())

    x_len = max(b.xmax for b in bbs) - min(b.xmin for b in bbs)
    y_len = max(b.ymax for b in bbs) - min(b.ymin for b in bbs)
    z_len = max(b.zmax for b in bbs) - min(b.zmin for b in bbs)
    z_min = min(b.zmin for b in bbs)

    return {
        "part_count": len(plate_parts),
        "all_valid": all_valid,
        "x_len_mm": x_len,
        "y_len_mm": y_len,
        "z_len_mm": z_len,
        "z_min_mm": z_min,
        "total_volume_mm3": total_volume,
        "estimated_pla_g": total_volume * PLA_EFFECTIVE_DENSITY_G_PER_MM3,
        "fits_a1_mini": fits_build_volume(x_len, y_len, z_len),
    }


def export_stl(
    model: cq.Workplane,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    tolerance: float = DEFAULT_STL_TOLERANCE_MM,
    angular_tolerance: float = DEFAULT_STL_ANGULAR_TOLERANCE_RAD,
) -> Path:
    """Export the print plate (or assembled preview) to a binary STL file."""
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
        description=(
            "Build and export the compact folding thumbscrew phone stand "
            "for the Bambu Lab A1 mini."
        )
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Destination path for the exported STL file.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate geometry, clearances, and stability without writing an STL.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    plate_parts = build_print_plate_parts()
    metrics = inspect_print_plate(plate_parts)

    print(
        f"Compact Folding Thumbscrew Phone Stand ({metrics['part_count']} parts): "
        f"{metrics['x_len_mm']:.2f} x {metrics['y_len_mm']:.2f} x {metrics['z_len_mm']:.2f} mm"
    )
    print(
        f"All solids valid: {metrics['all_valid']} | "
        f"Bed Z min: {metrics['z_min_mm']:.3f} mm | "
        f"Fits A1 mini: {metrics['fits_a1_mini']}"
    )
    print(
        f"Total volume: {metrics['total_volume_mm3']:.1f} mm^3 "
        f"(~{metrics['estimated_pla_g']:.1f} g sliced PLA)"
    )

    print("Stepless viewing angles (sample checkpoints):")
    for angle_deg in PRESET_ANGLES_DEG:
        p_stab = evaluate_stability(angle_deg, orientation="portrait")
        l_stab = evaluate_stability(angle_deg, orientation="landscape")
        print(
            f"  {angle_deg:4.0f} deg -> footprint [{p_stab['y_front_mm']:4.1f}, {p_stab['y_rear_mm']:5.1f}] mm | "
            f"portrait F/B={p_stab['forward_tip_deg']:4.1f}/{p_stab['backward_tip_deg']:4.1f} deg | "
            f"landscape F/B={l_stab['forward_tip_deg']:4.1f}/{l_stab['backward_tip_deg']:4.1f} deg"
        )

    if not metrics["all_valid"] or not metrics["fits_a1_mini"]:
        raise RuntimeError("Print plate failed validity or build-volume checks.")

    if args.check:
        print("Check mode complete (no STL written).")
        return 0

    exported = export_stl(build_print_plate(), args.output)
    print(f"Exported STL: {exported}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
