"""Parametric 5-angle adjustable phone stand designed with CadQuery for 3D printing.

Sized from real measurements of a cased large-format smartphone
(165 x 83 x 12 mm with protective case) for hands-free kitchen cooking,
dining table watching, and desk video calls in both portrait and landscape.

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

# Conservative effective PLA density for 4 walls / 15-20% infill stability checks
PLA_EFFECTIVE_DENSITY_G_PER_MM3 = 0.00075
PLA_SOLID_DENSITY_G_PER_MM3 = 0.00124

# Five preset viewing angles measured from the horizontal tabletop (degrees)
# 40-50 deg: standing over kitchen counter (cooking)
# 60 deg: seated dining table viewing (eating)
# 69-77 deg: upright desk viewing / video calls
PRESET_ANGLES_DEG: tuple[float, ...] = (40.0, 50.0, 60.0, 69.0, 77.0)
DEFAULT_PREVIEW_ANGLE_DEG = 60.0

# Base geometry (millimeters)
BASE_WIDTH_MM = 84.0
BASE_LENGTH_MM = 130.0
BASE_RAIL_WIDTH_MM = 8.0
BASE_PLATE_THICKNESS_MM = 6.0
BASE_RATCHET_HEIGHT_MM = 14.0
BASE_FRONT_CROSSBEAM_Y0_MM = 28.0
BASE_FRONT_CROSSBEAM_Y1_MM = 40.0
BASE_REAR_CROSSBEAM_WIDTH_MM = 8.0
BASE_CORNER_RADIUS_MM = 4.0

# Lower hinge pivot (Base <-> Cradle) in world standing coordinates
PIVOT_Y_MM = 34.0
PIVOT_Z_MM = 38.0
TOWER_HALF_WIDTH_Y_MM = 7.0
TOWER_TOP_RADIUS_MM = 6.5

# Cradle geometry (printed upright on bottom shelf Z = 0)
CRADLE_WIDTH_MM = 67.0
CRADLE_BACKPLATE_THICKNESS_MM = 4.4
CRADLE_SHELF_THICKNESS_MM = 4.4
CRADLE_BACKREST_HEIGHT_MM = 110.0  # Stops below rear camera plateau (~120 mm)
CRADLE_TOTAL_HEIGHT_MM = CRADLE_SHELF_THICKNESS_MM + CRADLE_BACKREST_HEIGHT_MM
PHONE_POCKET_DEPTH_MM = 15.0  # Fits 12 mm cased phone with easy one-hand drop-in
FRONT_LIP_THICKNESS_MM = 3.6
FRONT_LIP_HEIGHT_MM = 11.0  # Above inner shelf floor
CABLE_SLOT_WIDTH_MM = 24.0  # Clears charging plug + iOS home indicator swipe
CRADLE_CORNER_RADIUS_MM = 5.0

# Cradle hinge lugs (shared Y offset behind backplate for clean kinematics)
HINGE_LUG_BACK_OFFSET_MM = 7.5
HINGE_LUG_THICKNESS_MM = 8.0
HINGE_LUG_RADIUS_MM = 6.2
LOWER_HINGE_LOCAL_Z_MM = 14.0
UPPER_HINGE_OFFSET_D_MM = 45.0
UPPER_HINGE_LOCAL_Z_MM = LOWER_HINGE_LOCAL_Z_MM + UPPER_HINGE_OFFSET_D_MM
UPPER_LUG_INNER_HALF_X_MM = 14.5

# Shared hinge bore & snap-pin geometry (0.3 mm radial clearance for smooth PLA pivot)
HINGE_HOLE_DIAM_MM = 6.4
PIN_SHAFT_DIAM_MM = 5.8
PIN_FLAT_BOTTOM_MM = 0.4
PIN_HEAD_DIAM_MM = 10.0
PIN_HEAD_THICKNESS_MM = 3.2
PIN_BARB_MAX_DIAM_MM = 6.8
PIN_BARB_LENGTH_MM = 4.0
PIN_FLEX_SLOT_WIDTH_MM = 1.6
PIN_FLEX_SLOT_LENGTH_MM = 13.0
PIN_AXIAL_CLEARANCE_MM = 0.6

# Prop arm & ratchet notch geometry
PROP_LENGTH_MM = 77.0  # Center-to-center: upper hinge axis to bottom engagement bar
PROP_ARM_THICKNESS_MM = 6.0
PROP_LEG_WIDTH_MM = 7.0
PROP_BARREL_WIDTH_MM = 28.0  # Fits between upper lugs (29.0 mm gap -> 0.5 mm/side)
PROP_BARREL_RADIUS_MM = 6.2  # Clears Cradle backplate (7.5 mm offset -> 1.3 mm gap)
PROP_HINGE_LOCAL_Z_MM = 6.2
PROP_ENGAGE_BAR_WIDTH_X_MM = 82.0
PROP_ENGAGE_BAR_SIZE_MM = 6.0
PROP_ENGAGE_BAR_CHAMFER_MM = 1.6
NOTCH_WIDTH_MM = 7.0
NOTCH_CENTER_Z_MM = 7.5  # Bar center height when seated in ratchet notch
NOTCH_FLOOR_Z_MM = 4.0  # Leaves 4.0 mm solid rail thickness below notch bottom

# Print plate layout spacing (millimeters)
PLATE_GAP_MM = 6.0

# Bambu Lab A1 mini build volume (millimeters)
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# STL tessellation settings
DEFAULT_STL_TOLERANCE_MM = 0.05
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.1

DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parents[2] / "output" / "phone_stand.stl"
)


def compute_notch_positions_y(
    angles_deg: tuple[float, ...] = PRESET_ANGLES_DEG,
    pivot_y: float = PIVOT_Y_MM,
    pivot_z: float = PIVOT_Z_MM,
    hinge_span_d: float = UPPER_HINGE_OFFSET_D_MM,
    prop_length: float = PROP_LENGTH_MM,
    notch_center_z: float = NOTCH_CENTER_Z_MM,
) -> list[tuple[float, float]]:
    """Return sorted (angle_deg, notch_center_y_mm) pairs for each preset angle."""
    results: list[tuple[float, float]] = []
    for angle_deg in angles_deg:
        theta = math.radians(angle_deg)
        y_h = pivot_y + hinge_span_d * math.cos(theta)
        z_h = pivot_z + hinge_span_d * math.sin(theta)
        dz = z_h - notch_center_z
        if dz <= 0 or dz >= prop_length:
            raise ValueError(
                f"Prop length {prop_length:.2f} mm cannot reach angle {angle_deg:.1f} deg "
                f"(dz={dz:.2f} mm)."
            )
        dy = math.sqrt(prop_length**2 - dz**2)
        results.append((angle_deg, y_h + dy))
    return results


def validate_parameters(
    phone_pocket_depth: float = PHONE_POCKET_DEPTH_MM,
    cradle_width: float = CRADLE_WIDTH_MM,
    cradle_backrest_height: float = CRADLE_BACKREST_HEIGHT_MM,
    cable_slot_width: float = CABLE_SLOT_WIDTH_MM,
    base_width: float = BASE_WIDTH_MM,
    base_length: float = BASE_LENGTH_MM,
    angles_deg: tuple[float, ...] = PRESET_ANGLES_DEG,
) -> None:
    """Validate key parametric dimensions and kinematic reachability."""
    for name, value in (
        ("phone_pocket_depth", phone_pocket_depth),
        ("cradle_width", cradle_width),
        ("cradle_backrest_height", cradle_backrest_height),
        ("cable_slot_width", cable_slot_width),
        ("base_width", base_width),
        ("base_length", base_length),
    ):
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite positive number (got {value}).")

    if phone_pocket_depth <= PHONE_THICKNESS_MM:
        raise ValueError(
            f"phone_pocket_depth ({phone_pocket_depth}) must exceed cased phone "
            f"thickness ({PHONE_THICKNESS_MM})."
        )

    inner_base_gap = base_width - 2.0 * BASE_RAIL_WIDTH_MM
    if cradle_width >= inner_base_gap:
        raise ValueError(
            f"cradle_width ({cradle_width}) must be smaller than base inner gap "
            f"({inner_base_gap}) for collision-free rotation."
        )

    if cable_slot_width >= cradle_width - 24.0:
        raise ValueError(
            "cable_slot_width must leave at least 12 mm shelf pad on each side."
        )

    if cradle_backrest_height < 85.0:
        raise ValueError("cradle_backrest_height must be at least 85 mm.")

    if not angles_deg:
        raise ValueError("angles_deg must contain at least one viewing angle.")

    for angle in angles_deg:
        if not math.isfinite(angle) or angle <= 15.0 or angle >= 88.0:
            raise ValueError(f"Angle {angle} must be strictly between 15 and 88 deg.")

    notches = compute_notch_positions_y(angles_deg=angles_deg)
    notch_ys = sorted(y for _, y in notches)
    min_notch_y = PIVOT_Y_MM + TOWER_HALF_WIDTH_Y_MM + NOTCH_WIDTH_MM
    max_notch_y = base_length - BASE_REAR_CROSSBEAM_WIDTH_MM - NOTCH_WIDTH_MM / 2.0
    if notch_ys[0] < min_notch_y:
        raise ValueError(
            f"Frontmost notch ({notch_ys[0]:.2f} mm) collides with front pivot towers."
        )
    if notch_ys[-1] > max_notch_y:
        raise ValueError(
            f"Rearmost notch ({notch_ys[-1]:.2f} mm) exceeds base length ({base_length} mm)."
        )
    for y_a, y_b in zip(notch_ys, notch_ys[1:]):
        tooth_wall = (y_b - y_a) - NOTCH_WIDTH_MM
        if tooth_wall < 3.5:
            raise ValueError(
                f"Ratchet tooth wall between Y={y_a:.2f} and Y={y_b:.2f} is too thin "
                f"({tooth_wall:.2f} mm < 3.5 mm)."
            )


def _teardrop_profile_points(
    center_y: float, center_z: float, radius: float
) -> list[tuple[float, float]]:
    """Build a 45-degree teardrop contour in YZ for support-free horizontal bores."""
    diag = radius / math.sqrt(2.0)
    apex_z = center_z + radius * math.sqrt(2.0)
    pts: list[tuple[float, float]] = []
    # Lower 270-degree circular arc from +45 deg around the bottom to +135 deg
    steps = 36
    start_ang = math.radians(45.0)
    end_ang = math.radians(-225.0)
    for i in range(steps + 1):
        ang = start_ang + (end_ang - start_ang) * (i / steps)
        pts.append(
            (center_y + radius * math.cos(ang), center_z + radius * math.sin(ang))
        )
    # 45-degree roof apex in +Z (print up direction)
    pts.append((center_y, apex_z))
    pts.append((center_y + diag, center_z + diag))
    return pts


def _make_x_teardrop_cutter(
    center_y: float,
    center_z: float,
    radius: float,
    x_start: float,
    x_end: float,
) -> cq.Workplane:
    """Create a solid teardrop prism extruded along X for cutting support-free bores."""
    pts = _teardrop_profile_points(center_y, center_z, radius)
    length = x_end - x_start
    return (
        cq.Workplane("YZ")
        .workplane(offset=x_start)
        .polyline(pts)
        .close()
        .extrude(length)
    )


def build_base(
    base_width: float = BASE_WIDTH_MM,
    base_length: float = BASE_LENGTH_MM,
    angles_deg: tuple[float, ...] = PRESET_ANGLES_DEG,
) -> cq.Workplane:
    """Build the H-frame base with twin front pivot towers and 5-angle ratchet rails.

    Printed flat on Z = 0 with zero overhangs and zero supports.
    Coordinate system matches world standing coordinates:
    X in [-base_width/2, +base_width/2], Y in [0, base_length], Z >= 0.
    """
    validate_parameters(
        base_width=base_width,
        base_length=base_length,
        angles_deg=angles_deg,
    )

    half_w = base_width / 2.0
    rail_w = BASE_RAIL_WIDTH_MM
    inner_half = half_w - rail_w

    # Start with outer rounded-corner base slab and carve out front/center cable channels
    base = (
        cq.Workplane("XY")
        .center(0.0, base_length / 2.0)
        .rect(base_width, base_length)
        .extrude(BASE_PLATE_THICKNESS_MM)
        .edges("|Z")
        .fillet(BASE_CORNER_RADIUS_MM)
    )

    # Open front channel (Y = 0..BASE_FRONT_CROSSBEAM_Y0) for unobstructed charging plug
    front_cut_len = BASE_FRONT_CROSSBEAM_Y0_MM + 1.0
    front_cut = (
        cq.Workplane("XY")
        .center(0.0, BASE_FRONT_CROSSBEAM_Y0_MM / 2.0 - 0.5)
        .rect(2.0 * inner_half, front_cut_len)
        .extrude(BASE_PLATE_THICKNESS_MM + 2.0)
        .translate((0.0, 0.0, -1.0))
    )
    base = base.cut(front_cut)

    # Open center channel between front crossbeam and rear crossbeam
    rear_y0 = base_length - BASE_REAR_CROSSBEAM_WIDTH_MM
    mid_len = rear_y0 - BASE_FRONT_CROSSBEAM_Y1_MM
    mid_cut = (
        cq.Workplane("XY")
        .center(0.0, (BASE_FRONT_CROSSBEAM_Y1_MM + rear_y0) / 2.0)
        .rect(2.0 * inner_half, mid_len)
        .extrude(BASE_PLATE_THICKNESS_MM + 2.0)
        .translate((0.0, 0.0, -1.0))
    )
    base = base.cut(mid_cut)

    # Raised ratchet rails on left and right sides behind the front pivot towers
    ratchet_y0 = PIVOT_Y_MM + TOWER_HALF_WIDTH_Y_MM + 10.0
    ratchet_len = base_length - ratchet_y0 - 2.0
    ratchet_y_mid = ratchet_y0 + ratchet_len / 2.0

    for sign in (-1.0, 1.0):
        rail_x = sign * (inner_half + rail_w / 2.0)
        rail = (
            cq.Workplane("XY")
            .center(rail_x, ratchet_y_mid)
            .rect(rail_w, ratchet_len)
            .extrude(BASE_RATCHET_HEIGHT_MM)
        )
        base = base.union(rail)

    # Twin tapered front pivot towers rising straight up from the left & right rails
    tower_profile = [
        (PIVOT_Y_MM - 13.0, 0.0),
        (PIVOT_Y_MM + 13.0, 0.0),
        (PIVOT_Y_MM + TOWER_HALF_WIDTH_Y_MM, PIVOT_Z_MM),
        (PIVOT_Y_MM + TOWER_HALF_WIDTH_Y_MM, PIVOT_Z_MM + TOWER_TOP_RADIUS_MM),
        (PIVOT_Y_MM - TOWER_HALF_WIDTH_Y_MM, PIVOT_Z_MM + TOWER_TOP_RADIUS_MM),
        (PIVOT_Y_MM - TOWER_HALF_WIDTH_Y_MM, PIVOT_Z_MM),
    ]
    for sign in (-1.0, 1.0):
        x_start = inner_half if sign > 0 else -half_w
        tower = (
            cq.Workplane("YZ")
            .workplane(offset=x_start)
            .polyline(tower_profile)
            .close()
            .extrude(rail_w)
        )
        base = base.union(tower)

    # Cut 5 U-shaped ratchet notches (with chamfered lead-in) across both rails
    notches = compute_notch_positions_y(angles_deg=angles_deg)
    notch_r = NOTCH_WIDTH_MM / 2.0
    u_bottom_center_z = NOTCH_FLOOR_Z_MM + notch_r
    for _, notch_y in notches:
        # Lower semicircle + upper vertical slot + 1.2 mm 45-deg lead-in at top
        pts: list[tuple[float, float]] = []
        arc_steps = 20
        for i in range(arc_steps + 1):
            ang = math.radians(180.0 + 180.0 * (i / arc_steps))
            pts.append(
                (
                    notch_y + notch_r * math.cos(ang),
                    u_bottom_center_z + notch_r * math.sin(ang),
                )
            )
        top_z = BASE_RATCHET_HEIGHT_MM + 1.0
        chamfer = 1.2
        pts.extend(
            [
                (notch_y + notch_r, BASE_RATCHET_HEIGHT_MM - chamfer),
                (notch_y + notch_r + chamfer, top_z),
                (notch_y - notch_r - chamfer, top_z),
                (notch_y - notch_r, BASE_RATCHET_HEIGHT_MM - chamfer),
            ]
        )
        notch_cutter = (
            cq.Workplane("YZ")
            .workplane(offset=-half_w - 2.0)
            .polyline(pts)
            .close()
            .extrude(base_width + 4.0)
        )
        base = base.cut(notch_cutter)

    # Cut support-free horizontal teardrop pivot bores through both towers
    bore_cutter = _make_x_teardrop_cutter(
        center_y=PIVOT_Y_MM,
        center_z=PIVOT_Z_MM,
        radius=HINGE_HOLE_DIAM_MM / 2.0,
        x_start=-half_w - 2.0,
        x_end=half_w + 2.0,
    )
    base = base.cut(bore_cutter)

    return base


def _build_cradle_hinge_lug(
    x_start: float,
    thickness_x: float,
    center_y: float,
    center_z: float,
    radius: float,
    allow_bottom_clamp: bool = True,
) -> cq.Workplane:
    """Build a single back-mounted hinge lug with a 45-degree support-free gusset."""
    y_back = center_y - radius  # Negative Y (behind backplate Y = 0)
    z_top = center_z + radius + 1.0  # Extra wall above teardrop apex
    # 45-degree gusset from back face (y_back, center_z) down to backplate (y = 0)
    z_gusset_base = center_z - abs(y_back)
    if allow_bottom_clamp and z_gusset_base < 0.5:
        z_gusset_base = 0.0
    # Slight overlap into backplate (+1.0 mm in +Y) guarantees a clean boolean union
    profile = [
        (1.0, z_gusset_base),
        (0.0, z_gusset_base),
        (y_back, center_z),
        (y_back, z_top),
        (1.0, z_top),
    ]
    lug = (
        cq.Workplane("YZ")
        .workplane(offset=x_start)
        .polyline(profile)
        .close()
        .extrude(thickness_x)
    )
    bore = _make_x_teardrop_cutter(
        center_y=center_y,
        center_z=center_z,
        radius=HINGE_HOLE_DIAM_MM / 2.0,
        x_start=x_start - 1.0,
        x_end=x_start + thickness_x + 1.0,
    )
    return lug.cut(bore)


def build_cradle(
    cradle_width: float = CRADLE_WIDTH_MM,
    phone_pocket_depth: float = PHONE_POCKET_DEPTH_MM,
    cradle_backrest_height: float = CRADLE_BACKREST_HEIGHT_MM,
    cable_slot_width: float = CABLE_SLOT_WIDTH_MM,
) -> cq.Workplane:
    """Build the phone cradle printed upright on its bottom shelf (Z = 0).

    Local print coordinates:
    - X in [-cradle_width/2, +cradle_width/2]
    - Y = 0 is the back face of the backplate; phone sits in +Y (Y = 4.4..19.4 mm)
    - Z = 0 is the flat bottom shelf resting on the build plate
    """
    validate_parameters(
        phone_pocket_depth=phone_pocket_depth,
        cradle_width=cradle_width,
        cradle_backrest_height=cradle_backrest_height,
        cable_slot_width=cable_slot_width,
    )

    total_height = CRADLE_SHELF_THICKNESS_MM + cradle_backrest_height
    shelf_depth = (
        CRADLE_BACKPLATE_THICKNESS_MM + phone_pocket_depth + FRONT_LIP_THICKNESS_MM
    )
    half_w = cradle_width / 2.0
    pad_w = (cradle_width - cable_slot_width) / 2.0

    # 1. Main backrest plate (continuous across full width for torsional strength)
    backplate = (
        cq.Workplane("XY")
        .center(0.0, CRADLE_BACKPLATE_THICKNESS_MM / 2.0)
        .rect(cradle_width, CRADLE_BACKPLATE_THICKNESS_MM)
        .extrude(total_height)
    )
    # Round the top left and right corners of the backplate (XZ plane -> edges parallel to Y)
    backplate = backplate.edges(">Z and |Y").fillet(CRADLE_CORNER_RADIUS_MM)

    # 2. Sleek upper weight-saving / finger-grip cutout with 45-deg roof (support-free!)
    cutout_half_w = min(15.0, cradle_width / 2.0 - 15.0)
    cutout_z0 = UPPER_HINGE_LOCAL_Z_MM + HINGE_LUG_RADIUS_MM + 8.0
    cutout_z_shoulder = total_height - 14.0 - cutout_half_w
    cutout_z_apex = total_height - 14.0
    if cutout_z_shoulder > cutout_z0 + 4.0 and cutout_half_w >= 8.0:
        win_pts = [
            (-cutout_half_w, cutout_z0),
            (cutout_half_w, cutout_z0),
            (cutout_half_w, cutout_z_shoulder),
            (0.0, cutout_z_apex),
            (-cutout_half_w, cutout_z_shoulder),
        ]
        window_cut = (
            cq.Workplane("XZ")
            .workplane(offset=-CRADLE_BACKPLATE_THICKNESS_MM - 1.0)
            .polyline(win_pts)
            .close()
            .extrude(CRADLE_BACKPLATE_THICKNESS_MM + 2.0)
        )
        backplate = backplate.cut(window_cut)

    # 3. Left & right bottom shelves and front retaining lips (open center cable/swipe slot)
    cradle = backplate
    lip_y0 = CRADLE_BACKPLATE_THICKNESS_MM + phone_pocket_depth
    lip_z_top = CRADLE_SHELF_THICKNESS_MM + FRONT_LIP_HEIGHT_MM

    for sign in (-1.0, 1.0):
        pad_center_x = sign * (cable_slot_width / 2.0 + pad_w / 2.0)
        # Bottom shelf pad (overlapping 1 mm into backplate for clean union)
        shelf = (
            cq.Workplane("XY")
            .center(pad_center_x, (shelf_depth + 1.0) / 2.0)
            .rect(pad_w, shelf_depth - 1.0)
            .extrude(CRADLE_SHELF_THICKNESS_MM)
        )
        # Front retaining lip rising vertically from shelf (zero overhang)
        lip = (
            cq.Workplane("XY")
            .center(pad_center_x, lip_y0 + FRONT_LIP_THICKNESS_MM / 2.0)
            .rect(pad_w, FRONT_LIP_THICKNESS_MM)
            .extrude(lip_z_top)
        )
        lip = lip.edges(">Z and |Y").fillet(2.5)
        cradle = cradle.union(shelf).union(lip)

    # 4. Lower hinge lugs (flush with outer cradle edges, connect to Base towers)
    for sign in (-1.0, 1.0):
        x_start = (
            half_w - HINGE_LUG_THICKNESS_MM if sign > 0 else -half_w
        )
        lug = _build_cradle_hinge_lug(
            x_start=x_start,
            thickness_x=HINGE_LUG_THICKNESS_MM,
            center_y=-HINGE_LUG_BACK_OFFSET_MM,
            center_z=LOWER_HINGE_LOCAL_Z_MM,
            radius=HINGE_LUG_RADIUS_MM,
        )
        cradle = cradle.union(lug)

    # 5. Upper hinge lugs (centered inward, connect to Prop Arm)
    for sign in (-1.0, 1.0):
        x_start = (
            UPPER_LUG_INNER_HALF_X_MM
            if sign > 0
            else -(UPPER_LUG_INNER_HALF_X_MM + HINGE_LUG_THICKNESS_MM)
        )
        lug = _build_cradle_hinge_lug(
            x_start=x_start,
            thickness_x=HINGE_LUG_THICKNESS_MM,
            center_y=-HINGE_LUG_BACK_OFFSET_MM,
            center_z=UPPER_HINGE_LOCAL_Z_MM,
            radius=HINGE_LUG_RADIUS_MM,
        )
        cradle = cradle.union(lug)

    return cradle


def build_prop(
    prop_length: float = PROP_LENGTH_MM,
    engage_bar_width: float = PROP_ENGAGE_BAR_WIDTH_X_MM,
) -> cq.Workplane:
    """Build the hinged prop arm printed flat on Z = 0 with zero supports.

    Local print coordinates:
    - Upper hinge axis runs along X at (Y = 0, Z = PROP_HINGE_LOCAL_Z_MM)
    - Center-to-center distance from upper hinge axis to bottom engagement bar
      center equals `prop_length` exactly.
    """
    hinge_z = PROP_HINGE_LOCAL_Z_MM
    barrel_r = PROP_BARREL_RADIUS_MM
    bar_z = PROP_ENGAGE_BAR_SIZE_MM / 2.0  # 3.0 mm
    dz_local = hinge_z - bar_z
    bar_y = math.sqrt(prop_length**2 - dz_local**2)

    # 1. Rounded/chamfered upper hinge barrel (flat on Z = 0, 45-deg lower slopes,
    # circular top radius = barrel_r so it never collides with Cradle backplate)
    barrel_pts: list[tuple[float, float]] = []
    # Flat bottom contact on Z = 0 with 45-deg tangent ramps up to (-r, hinge_z) & (+r, hinge_z)
    flat_half_y = barrel_r * (math.sqrt(2.0) - 1.0)
    barrel_pts.append((-flat_half_y, 0.0))
    barrel_pts.append((flat_half_y, 0.0))
    # Circular arc from -45 deg around the top (+90 deg) to +225 deg
    arc_steps = 36
    start_ang = math.radians(-45.0)
    end_ang = math.radians(225.0)
    for i in range(arc_steps + 1):
        ang = start_ang + (end_ang - start_ang) * (i / arc_steps)
        y_pt = barrel_r * math.cos(ang)
        z_pt = hinge_z + barrel_r * math.sin(ang)
        if z_pt >= 0.0:
            barrel_pts.append((y_pt, z_pt))

    prop = (
        cq.Workplane("YZ")
        .workplane(offset=-PROP_BARREL_WIDTH_MM / 2.0)
        .polyline(barrel_pts)
        .close()
        .extrude(PROP_BARREL_WIDTH_MM)
    )

    # 2. Twin side legs (X inside +-14 mm so they clear Cradle lower hinge lugs)
    leg_y0 = 0.0
    leg_y1 = bar_y
    leg_len = leg_y1 - leg_y0
    for sign in (-1.0, 1.0):
        leg_x = sign * (PROP_BARREL_WIDTH_MM / 2.0 - PROP_LEG_WIDTH_MM / 2.0)
        leg = (
            cq.Workplane("XY")
            .center(leg_x, (leg_y0 + leg_y1) / 2.0)
            .rect(PROP_LEG_WIDTH_MM, leg_len)
            .extrude(PROP_ARM_THICKNESS_MM)
        )
        prop = prop.union(leg)

    # Mid-span stiffening crossbar so legs stay perfectly parallel
    mid_cross = (
        cq.Workplane("XY")
        .center(0.0, bar_y * 0.55)
        .rect(PROP_BARREL_WIDTH_MM, 7.0)
        .extrude(PROP_ARM_THICKNESS_MM)
    )
    prop = prop.union(mid_cross)

    # 3. Bottom T-bar that engages both Base ratchet rails simultaneously
    # Octagonal chamfered profile in YZ (flat on Z = 0, 45-deg chamfers, zero overhang)
    s = PROP_ENGAGE_BAR_SIZE_MM
    c = PROP_ENGAGE_BAR_CHAMFER_MM
    bar_pts = [
        (bar_y - s / 2.0 + c, 0.0),
        (bar_y + s / 2.0 - c, 0.0),
        (bar_y + s / 2.0, c),
        (bar_y + s / 2.0, s - c),
        (bar_y + s / 2.0 - c, s),
        (bar_y - s / 2.0 + c, s),
        (bar_y - s / 2.0, s - c),
        (bar_y - s / 2.0, c),
    ]
    t_bar = (
        cq.Workplane("YZ")
        .workplane(offset=-engage_bar_width / 2.0)
        .polyline(bar_pts)
        .close()
        .extrude(engage_bar_width)
    )
    prop = prop.union(t_bar)

    # 4. Cut the support-free teardrop hinge bore LAST so legs never obstruct the bore
    bore = _make_x_teardrop_cutter(
        center_y=0.0,
        center_z=hinge_z,
        radius=HINGE_HOLE_DIAM_MM / 2.0,
        x_start=-PROP_BARREL_WIDTH_MM / 2.0 - 2.0,
        x_end=PROP_BARREL_WIDTH_MM / 2.0 + 2.0,
    )
    prop = prop.cut(bore)

    return prop


def build_snap_pin(barrel_span_mm: float) -> cq.Workplane:
    """Build a horizontal-printed snap-fit hinge pin with a flat bed-contact face.

    Printed lying along X on Z = 0 so filament layers run lengthwise for maximum
    shear strength. One end has a solid stop head; the other end has a split
    flexible snap barb that compresses slightly during insertion and locks open.
    """
    if not math.isfinite(barrel_span_mm) or barrel_span_mm <= 10.0:
        raise ValueError(f"barrel_span_mm must be > 10 mm (got {barrel_span_mm}).")

    shaft_r = PIN_SHAFT_DIAM_MM / 2.0
    head_r = PIN_HEAD_DIAM_MM / 2.0
    barb_r = PIN_BARB_MAX_DIAM_MM / 2.0
    shaft_len = barrel_span_mm + PIN_AXIAL_CLEARANCE_MM
    center_z = shaft_r - PIN_FLAT_BOTTOM_MM

    # Head at X in [0, PIN_HEAD_THICKNESS_MM] (flat bottom clipped at Z = 0)
    head = (
        cq.Workplane("YZ")
        .center(0.0, center_z)
        .circle(head_r)
        .extrude(PIN_HEAD_THICKNESS_MM)
    )

    # Main cylindrical shaft
    shaft = (
        cq.Workplane("YZ")
        .workplane(offset=PIN_HEAD_THICKNESS_MM)
        .center(0.0, center_z)
        .circle(shaft_r)
        .extrude(shaft_len)
    )

    # Tapered snap-fit barb at far end (ramps up gently, then tapers down to tip)
    barb_x0 = PIN_HEAD_THICKNESS_MM + shaft_len
    barb_peak_x = barb_x0 + 1.0
    barb_tip_x = barb_x0 + PIN_BARB_LENGTH_MM
    barb = (
        cq.Workplane("YZ")
        .workplane(offset=barb_x0)
        .center(0.0, center_z)
        .circle(shaft_r)
        .workplane(offset=barb_peak_x - barb_x0)
        .circle(barb_r)
        .workplane(offset=barb_tip_x - barb_peak_x)
        .circle(shaft_r * 0.72)
        .loft(ruled=True)
    )

    pin = head.union(shaft).union(barb)

    # Clip everything below Z = 0 for a wide, flat, support-free bed contact face
    bed_clip = (
        cq.Workplane("XY")
        .center((barb_tip_x) / 2.0, 0.0)
        .rect(barb_tip_x + 10.0, head_r * 3.0)
        .extrude(-head_r * 2.0)
    )
    pin = pin.cut(bed_clip)

    # Clip top of head symmetrically so it stays sleek and compact
    top_clip_z = center_z + shaft_r + 1.5
    top_clip = (
        cq.Workplane("XY")
        .workplane(offset=top_clip_z)
        .center(barb_tip_x / 2.0, 0.0)
        .rect(barb_tip_x + 10.0, head_r * 3.0)
        .extrude(head_r * 2.0)
    )
    pin = pin.cut(top_clip)

    # Cut horizontal flex slot through the barb end (along Z so zero overhang!)
    slot_len = min(PIN_FLEX_SLOT_LENGTH_MM, shaft_len * 0.55)
    slot_x0 = barb_tip_x - slot_len
    flex_slot = (
        cq.Workplane("XY")
        .center(slot_x0 + (slot_len + 2.0) / 2.0, 0.0)
        .rect(slot_len + 2.0, PIN_FLEX_SLOT_WIDTH_MM)
        .extrude(head_r * 3.0)
        .translate((0.0, 0.0, -1.0))
    )
    pin = pin.cut(flex_slot)

    return pin


def build_components() -> dict[str, cq.Workplane]:
    """Build all 5 printable solid components in their individual print orientations."""
    lower_pin_span = BASE_WIDTH_MM
    upper_pin_span = 2.0 * (UPPER_LUG_INNER_HALF_X_MM + HINGE_LUG_THICKNESS_MM)
    return {
        "base": build_base(),
        "cradle": build_cradle(),
        "prop": build_prop(),
        "lower_pin": build_snap_pin(lower_pin_span),
        "upper_pin": build_snap_pin(upper_pin_span),
    }


def _place_part_on_plate(
    part: cq.Workplane,
    target_x_min: float,
    target_y_min: float,
    rotate_z_deg: float = 0.0,
) -> cq.Workplane:
    """Rotate a part around Z and translate it so its bbox starts at (x_min, y_min, 0)."""
    placed = part.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), rotate_z_deg)
    bb = placed.val().BoundingBox()
    return placed.translate((target_x_min - bb.xmin, target_y_min - bb.ymin, -bb.zmin))


def build_print_plate_parts() -> dict[str, cq.Workplane]:
    """Arrange all 5 parts flat on Z = 0 for a single support-free A1 mini print job.

    Orientation notes for Bambu Lab A1 mini (Y-axis bed slinger):
    - Cradle backplate (67 mm wide) runs along Y for maximum bed-motion stability.
    - Every pair of parts has >= 6 mm clearance on the build plate.
    """
    parts = build_components()

    # Row 1 (back/bottom on plate): Base rotated 90 deg -> 126 mm (X) x 84 mm (Y)
    base_placed = _place_part_on_plate(parts["base"], 0.0, 0.0, rotate_z_deg=90.0)
    base_bb = base_placed.val().BoundingBox()

    # Row 2 (left): Prop arm rotated 90 deg -> ~84.5 mm (X) x 82 mm (Y)
    row2_y = base_bb.ymax + PLATE_GAP_MM
    prop_placed = _place_part_on_plate(parts["prop"], 0.0, row2_y, rotate_z_deg=90.0)
    prop_bb = prop_placed.val().BoundingBox()

    # Row 2 (right): Cradle rotated 90 deg -> ~36 mm (X) x 67 mm (Y) (aligned with Y!)
    cradle_x = prop_bb.xmax + PLATE_GAP_MM
    cradle_placed = _place_part_on_plate(
        parts["cradle"], cradle_x, row2_y, rotate_z_deg=90.0
    )

    # Right column: Lower & Upper snap pins oriented along Y beside Base & Cradle
    pin_col_x = max(base_bb.xmax, cradle_placed.val().BoundingBox().xmax) + PLATE_GAP_MM
    lower_pin_placed = _place_part_on_plate(
        parts["lower_pin"], pin_col_x, 0.0, rotate_z_deg=90.0
    )
    lp_bb = lower_pin_placed.val().BoundingBox()
    upper_pin_placed = _place_part_on_plate(
        parts["upper_pin"], pin_col_x, lp_bb.ymax + PLATE_GAP_MM, rotate_z_deg=90.0
    )

    arranged = {
        "base": base_placed,
        "cradle": cradle_placed,
        "prop": prop_placed,
        "lower_pin": lower_pin_placed,
        "upper_pin": upper_pin_placed,
    }

    # Center the entire build plate around (X = 0, Y = 0) while keeping Z_min = 0
    all_bbs = [p.val().BoundingBox() for p in arranged.values()]
    cx = (min(b.xmin for b in all_bbs) + max(b.xmax for b in all_bbs)) / 2.0
    cy = (min(b.ymin for b in all_bbs) + max(b.ymax for b in all_bbs)) / 2.0
    return {
        name: wp.translate((-cx, -cy, 0.0)) for name, wp in arranged.items()
    }


def build_print_plate() -> cq.Workplane:
    """Combine all 5 arranged print-plate solids into a single exportable compound."""
    arranged = build_print_plate_parts()
    solids = [wp.val() for wp in arranged.values()]
    return cq.Workplane("XY").newObject([cq.Compound.makeCompound(solids)])


def build_assembled_parts(
    angle_deg: float = DEFAULT_PREVIEW_ANGLE_DEG,
) -> dict[str, cq.Workplane]:
    """Position all 5 parts into their working assembled pose at `angle_deg`."""
    parts = build_components()
    theta = math.radians(angle_deg)

    # 1. Base is already in world standing coordinates
    base_w = parts["base"]

    # 2. Cradle: rotate 180 deg about Z so phone faces -Y, then tilt back by (theta - 90 deg)
    # around X, aligning its lower hinge pivot (0, -HINGE_LUG_BACK_OFFSET, LOWER_HINGE_LOCAL_Z)
    # onto Base Pivot P = (0, PIVOT_Y, PIVOT_Z).
    cradle_w = (
        parts["cradle"]
        .translate((0.0, HINGE_LUG_BACK_OFFSET_MM, -LOWER_HINGE_LOCAL_Z_MM))
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 180.0)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), angle_deg - 90.0)
        .translate((0.0, PIVOT_Y_MM, PIVOT_Z_MM))
    )

    # 3. Prop arm: align upper hinge axis (0, 0, 6.0) to Cradle Upper Pivot H,
    # then pitch downward so the bottom T-bar sits cleanly in the matching ratchet notch.
    y_h = PIVOT_Y_MM + UPPER_HINGE_OFFSET_D_MM * math.cos(theta)
    z_h = PIVOT_Z_MM + UPPER_HINGE_OFFSET_D_MM * math.sin(theta)
    dz = z_h - NOTCH_CENTER_Z_MM
    if dz <= 0 or dz >= PROP_LENGTH_MM:
        raise ValueError(f"Angle {angle_deg} deg is outside prop arm reach.")

    # Account for local Z offset between prop hinge center and bar center
    prop_hinge_z = PROP_HINGE_LOCAL_Z_MM
    prop_bar_z = PROP_ENGAGE_BAR_SIZE_MM / 2.0
    dz_local = prop_hinge_z - prop_bar_z
    bar_y_local = math.sqrt(PROP_LENGTH_MM**2 - dz_local**2)
    local_bar_angle = math.atan2(-dz_local, bar_y_local)
    world_target_angle = math.atan2(-dz, math.sqrt(PROP_LENGTH_MM**2 - dz**2))
    prop_rot_x_deg = math.degrees(world_target_angle - local_bar_angle)

    prop_w = (
        parts["prop"]
        .translate((0.0, 0.0, -prop_hinge_z))
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), prop_rot_x_deg)
        .translate((0.0, y_h, z_h))
    )

    # 4. Lower and Upper snap pins seated inside their respective hinge axes
    pin_center_z = PIN_SHAFT_DIAM_MM / 2.0 - PIN_FLAT_BOTTOM_MM
    lower_pin_w = parts["lower_pin"].translate(
        (
            -(BASE_WIDTH_MM / 2.0 + PIN_HEAD_THICKNESS_MM),
            PIVOT_Y_MM,
            PIVOT_Z_MM - pin_center_z,
        )
    )
    upper_span = 2.0 * (UPPER_LUG_INNER_HALF_X_MM + HINGE_LUG_THICKNESS_MM)
    upper_pin_w = parts["upper_pin"].translate(
        (
            -(upper_span / 2.0 + PIN_HEAD_THICKNESS_MM),
            y_h,
            z_h - pin_center_z,
        )
    )

    return {
        "base": base_w,
        "cradle": cradle_w,
        "prop": prop_w,
        "lower_pin": lower_pin_w,
        "upper_pin": upper_pin_w,
    }


def evaluate_stability(
    angle_deg: float,
    orientation: str = "portrait",
    phone_mass_g: float = PHONE_MASS_G,
) -> dict[str, float]:
    """Compute standing center of mass and forward/backward tipping angles."""
    if orientation not in ("portrait", "landscape"):
        raise ValueError(f"Unsupported phone orientation: {orientation}")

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

    # Add simulated cased phone resting against backplate and bottom shelf
    if phone_mass_g > 0.0:
        theta = math.radians(angle_deg)
        phone_h = PHONE_HEIGHT_MM if orientation == "portrait" else PHONE_WIDTH_MM
        y_local = CRADLE_BACKPLATE_THICKNESS_MM + PHONE_THICKNESS_MM / 2.0
        z_local = CRADLE_SHELF_THICKNESS_MM + phone_h / 2.0
        dy_local = y_local - (-HINGE_LUG_BACK_OFFSET_MM)
        dz_local = z_local - LOWER_HINGE_LOCAL_Z_MM
        phone_y = PIVOT_Y_MM - dy_local * math.sin(theta) + dz_local * math.cos(theta)
        phone_z = PIVOT_Z_MM + dy_local * math.cos(theta) + dz_local * math.sin(theta)
        total_mass += phone_mass_g
        moment_y += phone_mass_g * phone_y
        moment_z += phone_mass_g * phone_z

    com_y = moment_y / total_mass
    com_z = moment_z / total_mass
    forward_margin = com_y - 0.0
    backward_margin = BASE_LENGTH_MM - com_y
    forward_tip_deg = math.degrees(math.atan2(forward_margin, com_z))
    backward_tip_deg = math.degrees(math.atan2(backward_margin, com_z))

    return {
        "angle_deg": angle_deg,
        "com_y_mm": com_y,
        "com_z_mm": com_z,
        "forward_margin_mm": forward_margin,
        "backward_margin_mm": backward_margin,
        "forward_tip_deg": forward_tip_deg,
        "backward_tip_deg": backward_tip_deg,
    }


def compute_charging_cable_clearance_mm(angle_deg: float) -> float:
    """Compute straight-line clearance from phone charging port to tabletop (Z = 0)."""
    theta = math.radians(angle_deg)
    y_port_local = CRADLE_BACKPLATE_THICKNESS_MM + PHONE_THICKNESS_MM / 2.0
    z_port_local = CRADLE_SHELF_THICKNESS_MM
    dy_local = y_port_local - (-HINGE_LUG_BACK_OFFSET_MM)
    dz_local = z_port_local - LOWER_HINGE_LOCAL_Z_MM
    z_port_world = PIVOT_Z_MM + dy_local * math.cos(theta) + dz_local * math.sin(theta)
    return z_port_world / math.sin(theta)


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
) -> dict[str, float | int | bool | dict[str, dict[str, float | bool]]]:
    """Inspect every component and the combined print plate for validity and fit."""
    if plate_parts is None:
        plate_parts = build_print_plate_parts()

    part_metrics: dict[str, dict[str, float | bool]] = {}
    all_bbs = []
    total_volume = 0.0
    all_valid = True

    for name, wp in plate_parts.items():
        solids = wp.solids().vals()
        if len(solids) != 1:
            raise ValueError(f"Part '{name}' must have 1 solid, found {len(solids)}.")
        solid = solids[0]
        bb = solid.BoundingBox()
        vol = float(solid.Volume())
        valid = bool(solid.isValid())
        all_valid = all_valid and valid
        total_volume += vol
        all_bbs.append(bb)
        part_metrics[name] = {
            "is_valid": valid,
            "x_len_mm": bb.xlen,
            "y_len_mm": bb.ylen,
            "z_len_mm": bb.zlen,
            "z_min_mm": bb.zmin,
            "volume_mm3": vol,
        }

    x_len = max(b.xmax for b in all_bbs) - min(b.xmin for b in all_bbs)
    y_len = max(b.ymax for b in all_bbs) - min(b.ymin for b in all_bbs)
    z_len = max(b.zmax for b in all_bbs) - min(b.zmin for b in all_bbs)
    z_min = min(b.zmin for b in all_bbs)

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
        "parts": part_metrics,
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
            "Build and export the 5-angle adjustable phone stand print plate "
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
        help="Validate geometry, kinematics, and stability without writing an STL.",
    )
    parser.add_argument(
        "--assembled",
        type=float,
        default=None,
        help="Optional viewing angle (degrees) to export an assembled preview STL.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    plate_parts = build_print_plate_parts()
    metrics = inspect_print_plate(plate_parts)

    print(
        f"Adjustable Phone Stand Print Plate ({metrics['part_count']} parts): "
        f"{metrics['x_len_mm']:.2f} x {metrics['y_len_mm']:.2f} x {metrics['z_len_mm']:.2f} mm"
    )
    print(
        f"All solids valid: {metrics['all_valid']} | "
        f"Base Z min: {metrics['z_min_mm']:.3f} mm | "
        f"Fits A1 mini (180x180x180): {metrics['fits_a1_mini']}"
    )
    print(
        f"Total solid volume: {metrics['total_volume_mm3']:.1f} mm^3 "
        f"(~{metrics['estimated_pla_g']:.1f} g sliced PLA at 20% infill)"
    )

    print("Preset angles & ratchet notches:")
    for angle_deg, notch_y in compute_notch_positions_y():
        stab = evaluate_stability(angle_deg, orientation="portrait")
        cable_mm = compute_charging_cable_clearance_mm(angle_deg)
        print(
            f"  {angle_deg:4.0f} deg -> notch Y={notch_y:6.2f} mm | "
            f"cable clearance={cable_mm:4.1f} mm | "
            f"tip margins F/B={stab['forward_tip_deg']:4.1f}/{stab['backward_tip_deg']:4.1f} deg"
        )

    if not metrics["all_valid"] or not metrics["fits_a1_mini"]:
        raise RuntimeError("Phone stand print plate failed geometry or build-volume checks.")

    if args.check:
        print("Check mode complete (no STL written).")
        return 0

    if args.assembled is not None:
        assembled_parts = build_assembled_parts(angle_deg=args.assembled)
        model = cq.Workplane("XY").newObject(
            [cq.Compound.makeCompound([wp.val() for wp in assembled_parts.values()])]
        )
    else:
        model = build_print_plate()

    exported = export_stl(model, args.output)
    print(f"Exported STL: {exported}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
