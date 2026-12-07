"""Ultra-lightweight minimalist ribbon phone stand designed with CadQuery.

Inspired by popular support-free minimalist ribbon stands for desktop and
kitchen use, sized specifically for a cased large-format smartphone
(165 x 83 x 12 mm) in both portrait and landscape orientations.

Design highlights:
- Single solid piece (zero assembly, zero hinges, zero screws, zero supports)
- Compact, airy 4.0 mm flowing ribbon profile (~90 x 82 x 54 mm, ~40 g PLA)
- Printed flat on its side (Z = 0 to 54 mm) for 0 deg overhangs and continuous
  perimeter strength around the J-hook cradle and backrest
- 58 deg universal ergonomic viewing angle for both seated dining and standing
  kitchen use, with a 14.5 mm pocket that fits a 12 mm cased phone cleanly
- 86 mm backrest supports portrait phones above their center of mass (82.5 mm)
  while clearing the rear camera bump (~120 mm), and holds landscape phones flat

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

# Effective PLA density for 4 mm solid-wall ribbon (conservative for stability)
PLA_EFFECTIVE_DENSITY_G_PER_MM3 = 0.00105

# Minimalist ribbon stand dimensions (millimeters & degrees)
# Print coordinates: X = stand depth (0..BASE_LENGTH_MM), Y = stand height (0..~82 mm),
# Z = stand width (0..STAND_WIDTH_MM) — printed flat on its side at Z = 0!
STAND_WIDTH_MM = 50.0
RIBBON_THICKNESS_MM = 3.2
BASE_LENGTH_MM = 88.0
VIEWING_ANGLE_DEG = 58.0
PHONE_POCKET_DEPTH_MM = 14.5  # Fits 12 mm cased phone comfortably
FRONT_LIP_HEIGHT_MM = 10.5  # Above inner pocket floor
BACKREST_LENGTH_MM = 86.0  # Above 82.5 mm portrait COM, below ~120 mm camera bump

# Inner pocket corner S in print-plane (X_depth, Y_height) coordinates
POCKET_INNER_X_MM = 18.0
POCKET_INNER_Y_MM = 6.0

# Bambu Lab A1 mini build volume (millimeters)
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# STL tessellation settings
DEFAULT_STL_TOLERANCE_MM = 0.05
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.1

DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parents[2] / "output" / "phone_stand.stl"
)


def _capsule_segment(
    p0: tuple[float, float],
    p1: tuple[float, float],
    thickness: float,
    height_z: float,
) -> cq.Workplane:
    """Create a rounded-end ribbon segment extruded along Z from 0 to `height_z`."""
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
    cx = 0.5 * (p0[0] + p1[0])
    cy = 0.5 * (p0[1] + p1[1])
    return (
        cq.Workplane("XY")
        .center(cx, cy)
        .transformed(rotate=(0.0, 0.0, angle_deg))
        .slot2D(length + thickness, thickness)
        .extrude(height_z)
    )


def compute_ribbon_keypoints(
    base_length: float = BASE_LENGTH_MM,
    ribbon_thickness: float = RIBBON_THICKNESS_MM,
    viewing_angle_deg: float = VIEWING_ANGLE_DEG,
    phone_pocket_depth: float = PHONE_POCKET_DEPTH_MM,
    front_lip_height: float = FRONT_LIP_HEIGHT_MM,
    backrest_length: float = BACKREST_LENGTH_MM,
) -> dict[str, tuple[float, float]]:
    """Compute the centerline keypoints of the flowing minimalist ribbon in XY."""
    half_t = ribbon_thickness / 2.0
    th = math.radians(viewing_angle_deg)
    ux, uy = math.cos(th), math.sin(th)  # Up along backrest
    nx, ny = -math.sin(th), math.cos(th)  # Forward from backrest toward viewer

    # Inner pocket corner S (phone bottom-back rests here)
    sx, sy = POCKET_INNER_X_MM, POCKET_INNER_Y_MM

    # Ribbon centerline offsets half_t behind the inner pocket faces so the
    # inner opening equals `phone_pocket_depth` exactly.
    # Backrest centerline runs parallel to backrest shifted by -half_t * n
    # Shelf centerline runs parallel to shelf shifted by -half_t * u
    # Their intersection is the J-hook back bend centerline:
    bend_back = (
        sx - half_t * nx - half_t * ux,
        sy - half_t * ny - half_t * uy,
    )
    # Front bend centerline (shifted forward along pocket + half_t * n):
    bend_front = (
        sx + (phone_pocket_depth + half_t) * nx - half_t * ux,
        sy + (phone_pocket_depth + half_t) * ny - half_t * uy,
    )
    # Front retaining lip rounded tip centerline:
    lip_tip = (
        bend_front[0] + (front_lip_height + half_t) * ux,
        bend_front[1] + (front_lip_height + half_t) * uy,
    )
    # Backrest rounded top centerline:
    back_top = (
        bend_back[0] + (backrest_length + half_t) * ux,
        bend_back[1] + (backrest_length + half_t) * uy,
    )
    # Flat horizontal base centerline rests at Y = half_t (bottom face at Y = 0)
    # Front foot starts right under the pocket bend; rear foot ends at base_length - half_t.
    front_foot = (max(half_t + 1.0, bend_front[0] + 1.0), half_t)
    rear_foot = (base_length - half_t, half_t)
    # Rear leg joins backrest cleanly right at the rounded top peak for a seamless folded ribbon
    rear_leg_top = back_top

    return {
        "pocket_inner": (sx, sy),
        "bend_back": bend_back,
        "bend_front": bend_front,
        "lip_tip": lip_tip,
        "back_top": back_top,
        "rear_leg_top": rear_leg_top,
        "front_foot": front_foot,
        "rear_foot": rear_foot,
    }


def validate_parameters(
    stand_width: float = STAND_WIDTH_MM,
    ribbon_thickness: float = RIBBON_THICKNESS_MM,
    base_length: float = BASE_LENGTH_MM,
    viewing_angle_deg: float = VIEWING_ANGLE_DEG,
    phone_pocket_depth: float = PHONE_POCKET_DEPTH_MM,
    front_lip_height: float = FRONT_LIP_HEIGHT_MM,
    backrest_length: float = BACKREST_LENGTH_MM,
) -> None:
    """Validate minimalist ribbon stand parameters before building geometry."""
    for name, value in (
        ("stand_width", stand_width),
        ("ribbon_thickness", ribbon_thickness),
        ("base_length", base_length),
        ("viewing_angle_deg", viewing_angle_deg),
        ("phone_pocket_depth", phone_pocket_depth),
        ("front_lip_height", front_lip_height),
        ("backrest_length", backrest_length),
    ):
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite positive number (got {value}).")

    if ribbon_thickness < 2.8 or ribbon_thickness > 10.0:
        raise ValueError("ribbon_thickness must be between 2.8 and 10.0 mm.")

    if phone_pocket_depth <= PHONE_THICKNESS_MM:
        raise ValueError(
            f"phone_pocket_depth ({phone_pocket_depth}) must exceed cased phone "
            f"thickness ({PHONE_THICKNESS_MM})."
        )

    if not (40.0 <= viewing_angle_deg <= 75.0):
        raise ValueError("viewing_angle_deg must be between 40 and 75 deg.")

    if front_lip_height < 6.0 or front_lip_height > 20.0:
        raise ValueError("front_lip_height must be between 6 and 20 mm.")

    if backrest_length < 65.0 or backrest_length > 115.0:
        raise ValueError("backrest_length must be between 65 and 115 mm.")

    pts = compute_ribbon_keypoints(
        base_length=base_length,
        ribbon_thickness=ribbon_thickness,
        viewing_angle_deg=viewing_angle_deg,
        phone_pocket_depth=phone_pocket_depth,
        front_lip_height=front_lip_height,
        backrest_length=backrest_length,
    )
    if pts["bend_front"][0] - ribbon_thickness / 2.0 < 0.0:
        raise ValueError("Front J-hook extends past X = 0.")
    if pts["rear_foot"][0] <= pts["back_top"][0] + 6.0:
        raise ValueError("base_length is too short for stable rear leg geometry.")


def build_phone_stand(
    stand_width: float = STAND_WIDTH_MM,
    ribbon_thickness: float = RIBBON_THICKNESS_MM,
    base_length: float = BASE_LENGTH_MM,
    viewing_angle_deg: float = VIEWING_ANGLE_DEG,
    phone_pocket_depth: float = PHONE_POCKET_DEPTH_MM,
    front_lip_height: float = FRONT_LIP_HEIGHT_MM,
    backrest_length: float = BACKREST_LENGTH_MM,
) -> cq.Workplane:
    """Build the single-piece minimalist ribbon stand lying flat on its side (Z = 0).

    Print orientation:
    - Side profile sits in XY, extruded cleanly along Z from 0 to `stand_width`.
    - Zero overhangs, zero supports, continuous perimeter strength around all bends.
    - After printing, stand it upright on its flat base edge (Y = 0).
    """
    validate_parameters(
        stand_width=stand_width,
        ribbon_thickness=ribbon_thickness,
        base_length=base_length,
        viewing_angle_deg=viewing_angle_deg,
        phone_pocket_depth=phone_pocket_depth,
        front_lip_height=front_lip_height,
        backrest_length=backrest_length,
    )

    pts = compute_ribbon_keypoints(
        base_length=base_length,
        ribbon_thickness=ribbon_thickness,
        viewing_angle_deg=viewing_angle_deg,
        phone_pocket_depth=phone_pocket_depth,
        front_lip_height=front_lip_height,
        backrest_length=backrest_length,
    )

    # Assemble the flowing continuous 4.0 mm ribbon from rounded capsule segments:
    # 1. Front retaining lip
    # 2. Phone pocket shelf
    # 3. Sloped backrest
    # 4. Rear diagonal support leg
    # 5. Flat tabletop base tying front foot to rear foot (closed rigid triangle!)
    # 6. Short front support bridge tying front foot smoothly into pocket back bend
    segments = [
        (pts["lip_tip"], pts["bend_front"]),
        (pts["bend_front"], pts["bend_back"]),
        (pts["bend_back"], pts["back_top"]),
        (pts["rear_leg_top"], pts["rear_foot"]),
        (pts["front_foot"], pts["rear_foot"]),
        (pts["front_foot"], pts["bend_back"]),
    ]

    stand = _capsule_segment(
        segments[0][0], segments[0][1], ribbon_thickness, stand_width
    )
    for p0, p1 in segments[1:]:
        stand = stand.union(_capsule_segment(p0, p1, ribbon_thickness, stand_width))

    # Flatten the bottom standing face cleanly at Y = 0 (clips any tiny arc dip < 0)
    bb = stand.val().BoundingBox()
    if bb.ymin < 0.0:
        clip = (
            cq.Workplane("XY")
            .center((bb.xmin + bb.xmax) / 2.0, -5.0)
            .rect(bb.xlen + 20.0, 10.0)
            .extrude(stand_width + 4.0)
            .translate((0.0, 0.0, -2.0))
        )
        stand = stand.cut(clip)

    # Shift so X_min = 0, Y_min = 0, Z_min = 0 cleanly
    bb = stand.val().BoundingBox()
    stand = stand.translate((-bb.xmin, -bb.ymin, -bb.zmin))

    return cq.Workplane("XY").newObject([stand.val()])


def build_phone_solid(
    orientation: str = "portrait",
    clearance_mm: float = 0.25,
    stand_x_offset: float | None = None,
) -> cq.Workplane:
    """Build a 165 x 83 x 12 mm cased phone seated in the ribbon stand's print frame.

    In the stand's coordinate frame:
    - X is front-to-back depth, Y is standing vertical height, Z is stand width
    - The phone is centered along Z = STAND_WIDTH_MM / 2.
    """
    if orientation not in ("portrait", "landscape"):
        raise ValueError(
            f"orientation must be 'portrait' or 'landscape' (got {orientation})."
        )

    w_z = PHONE_WIDTH_MM if orientation == "portrait" else PHONE_HEIGHT_MM
    h_back = PHONE_HEIGHT_MM if orientation == "portrait" else PHONE_WIDTH_MM
    t = PHONE_THICKNESS_MM

    # Compute exact X-shift applied by build_phone_stand() normalization
    if stand_x_offset is None:
        pts = compute_ribbon_keypoints()
        raw_x_min = min(
            p[0] - RIBBON_THICKNESS_MM / 2.0 for p in pts.values()
        )
        stand_x_offset = -raw_x_min

    sx, sy = POCKET_INNER_X_MM + stand_x_offset, POCKET_INNER_Y_MM
    th = math.radians(VIEWING_ANGLE_DEG)
    ux, uy = math.cos(th), math.sin(th)
    nx, ny = -math.sin(th), math.cos(th)

    # Build phone in local XY (length along +X = h_back, thickness along +Y = t),
    # extruded symmetrically along Z = w_z, then rotate to viewing angle & place at S.
    phone_local = (
        cq.Workplane("XY")
        .center(h_back / 2.0, t / 2.0)
        .rect(h_back, t)
        .extrude(w_z)
        .edges("|Y")
        .fillet(8.0)
        .translate((0.0, 0.0, (STAND_WIDTH_MM - w_z) / 2.0))
    )
    return (
        phone_local.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), VIEWING_ANGLE_DEG)
        .translate(
            (
                sx + clearance_mm * (ux + nx),
                sy + clearance_mm * (uy + ny),
                0.0,
            )
        )
    )


def evaluate_stability(
    model: cq.Workplane,
    orientation: str = "portrait",
    phone_mass_g: float = PHONE_MASS_G,
) -> dict[str, float]:
    """Compute standing center of mass and forward/backward tipping angles."""
    if orientation not in ("portrait", "landscape"):
        raise ValueError(
            f"orientation must be 'portrait' or 'landscape' (got {orientation})."
        )

    solid = model.solids().val()
    bb = solid.BoundingBox()
    stand_mass = float(solid.Volume()) * PLA_EFFECTIVE_DENSITY_G_PER_MM3
    stand_com = cq.Shape.centerOfMass(solid)

    # Identify actual base contact span along X on Y = 0
    bottom_faces = model.faces("<Y").vals()
    foot_xmin = min(f.BoundingBox().xmin for f in bottom_faces)
    foot_xmax = max(f.BoundingBox().xmax for f in bottom_faces)

    total_mass = stand_mass
    moment_x = stand_mass * stand_com.x
    moment_y = stand_mass * stand_com.y

    if phone_mass_g > 0.0:
        pts = compute_ribbon_keypoints()
        raw_x_min = min(p[0] - RIBBON_THICKNESS_MM / 2.0 for p in pts.values())
        sx = POCKET_INNER_X_MM - raw_x_min
        sy = POCKET_INNER_Y_MM
        th = math.radians(VIEWING_ANGLE_DEG)
        phone_h = PHONE_HEIGHT_MM if orientation == "portrait" else PHONE_WIDTH_MM
        phone_x = sx + (phone_h / 2.0) * math.cos(th) - (PHONE_THICKNESS_MM / 2.0) * math.sin(th)
        phone_y = sy + (phone_h / 2.0) * math.sin(th) + (PHONE_THICKNESS_MM / 2.0) * math.cos(th)
        total_mass += phone_mass_g
        moment_x += phone_mass_g * phone_x
        moment_y += phone_mass_g * phone_y

    com_x = moment_x / total_mass
    com_y = moment_y / total_mass
    forward_margin = com_x - foot_xmin
    backward_margin = foot_xmax - com_x

    return {
        "angle_deg": VIEWING_ANGLE_DEG,
        "foot_xmin_mm": foot_xmin,
        "foot_xmax_mm": foot_xmax,
        "com_x_mm": com_x,
        "com_y_mm": com_y,
        "forward_margin_mm": forward_margin,
        "backward_margin_mm": backward_margin,
        "forward_tip_deg": math.degrees(math.atan2(forward_margin, com_y)),
        "backward_tip_deg": math.degrees(math.atan2(backward_margin, com_y)),
    }


def fits_build_volume(
    x_len: float,
    y_len: float,
    z_len: float,
    build_volume: tuple[float, float, float] = A1_MINI_BUILD_VOLUME_MM,
) -> bool:
    """Return True if the part fits inside the printer's build volume."""
    max_x, max_y, max_z = build_volume
    return z_len <= max_z and (
        (x_len <= max_x and y_len <= max_y) or (y_len <= max_x and x_len <= max_y)
    )


def inspect_model(model: cq.Workplane) -> dict[str, float | int | bool]:
    """Extract key geometry metrics from the single-solid ribbon phone stand."""
    solids = model.solids().vals()
    if len(solids) != 1:
        raise ValueError(f"Expected exactly 1 solid, found {len(solids)}.")

    solid = solids[0]
    bb = solid.BoundingBox()
    volume = float(solid.Volume())

    return {
        "solid_count": len(solids),
        "is_valid": bool(solid.isValid()),
        "x_len_mm": bb.xlen,
        "y_len_mm": bb.ylen,
        "z_len_mm": bb.zlen,
        "z_min_mm": bb.zmin,
        "z_max_mm": bb.zmax,
        "volume_mm3": volume,
        "estimated_pla_g": volume * PLA_EFFECTIVE_DENSITY_G_PER_MM3,
        "fits_a1_mini": fits_build_volume(bb.xlen, bb.ylen, bb.zlen),
    }


def export_stl(
    model: cq.Workplane,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    tolerance: float = DEFAULT_STL_TOLERANCE_MM,
    angular_tolerance: float = DEFAULT_STL_ANGULAR_TOLERANCE_RAD,
) -> Path:
    """Export the minimalist ribbon phone stand model to a binary STL file."""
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
            "Build and export the minimalist ribbon phone stand "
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
        help="Validate geometry and print metrics without writing an STL file.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    model = build_phone_stand()
    metrics = inspect_model(model)

    print(
        f"Minimalist Ribbon Phone Stand (1 solid): "
        f"{metrics['x_len_mm']:.2f} (depth) x {metrics['y_len_mm']:.2f} (height) "
        f"x {metrics['z_len_mm']:.2f} (width) mm"
    )
    print(
        f"Print bed Z range: {metrics['z_min_mm']:.3f} to {metrics['z_max_mm']:.2f} mm "
        f"(valid solid: {metrics['is_valid']}, fits A1 mini: {metrics['fits_a1_mini']})"
    )
    print(
        f"Volume: {metrics['volume_mm3']:.1f} mm^3 "
        f"(~{metrics['estimated_pla_g']:.1f} g PLA)"
    )

    for orient in ("portrait", "landscape"):
        stab = evaluate_stability(model, orientation=orient)
        print(
            f"  {orient:9s} ({stab['angle_deg']:.0f} deg): "
            f"base X=[{stab['foot_xmin_mm']:.1f}, {stab['foot_xmax_mm']:.1f}] mm | "
            f"tip margins F/B={stab['forward_tip_deg']:.1f}/{stab['backward_tip_deg']:.1f} deg"
        )

    if not metrics["is_valid"] or not metrics["fits_a1_mini"]:
        raise RuntimeError("Generated solid failed validity or build-volume checks.")

    if args.check:
        print("Check mode complete (no STL written).")
        return 0

    exported = export_stl(model, args.output)
    print(f"Exported STL: {exported}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
