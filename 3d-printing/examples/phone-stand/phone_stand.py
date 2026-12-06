"""Minimalist single-piece 3-angle adjustable phone stand designed with CadQuery.

Sized from real measurements of a cased large-format smartphone
(165 x 83 x 12 mm with protective case) for effortless one-hand use while
cooking, eating at the dining table, or watching videos in portrait/landscape.

Design highlights:
- Single solid piece (zero assembly, zero hinges, zero pins, zero supports)
- Sleek sculpted 14 mm tilted backrest + flat stabilizing base (max overhang
  only 20 deg from vertical, 100% support-free on the Bambu Lab A1 mini)
- Three smooth front positioning grooves (46 deg cooking, 58 deg dining,
  70 deg upright) working in both portrait and landscape orientations
- Centered 24 mm swipe-up recess for unobstructed bottom gesture access
- Rounded wipe-clean white PLA silhouette for kitchen counters and tables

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

# Effective sliced PLA density (~3 walls + 15% gyroid infill) for mass & stability
PLA_EFFECTIVE_DENSITY_G_PER_MM3 = 0.00040

# Overall minimalist body dimensions (millimeters)
STAND_WIDTH_MM = 76.0
STAND_LENGTH_MM = 124.0
DECK_FLOOR_Z_MM = 10.0
BACKREST_ANGLE_DEG = 70.0
BACKREST_RISE_Z_MM = 78.0  # Top contact ~88 mm (above 82.5 mm portrait COM, below ~120 mm camera bump)
BACKREST_FOOT_Y_MM = 76.0
BACKREST_THICKNESS_MM = 14.0
CORNER_RADIUS_MM = 8.0

# Three preset portrait viewing angles from horizontal tabletop (degrees)
# 46 deg: standing at kitchen counter (cooking)
# 58 deg: seated dining table viewing (eating)
# 70 deg: upright desk viewing / video calls
PRESET_ANGLES_DEG: tuple[float, ...] = (46.0, 58.0, 70.0)

# Front lip and intermediate wave-ridge geometry (millimeters)
FRONT_LIP_CREST_Y_MM = 11.0
FRONT_LIP_TOP_Z_MM = 18.0
RIDGE2_CREST_Y_MM = 41.0
RIDGE2_TOP_Z_MM = 16.5
RIDGE3_CREST_Y_MM = 61.0
RIDGE3_TOP_Z_MM = 16.0
RIDGE_HALF_WIDTH_MM = 4.0

# Centered front swipe-up / Home-bar recess (cuts ridges smoothly down to deck floor)
SWIPE_NOTCH_WIDTH_MM = 24.0
SWIPE_NOTCH_CHAMFER_MM = 4.0

# Bambu Lab A1 mini build volume (millimeters)
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# STL tessellation settings
DEFAULT_STL_TOLERANCE_MM = 0.05
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.1

DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parents[2] / "output" / "phone_stand.stl"
)


def backrest_top_cap_geometry(
    backrest_foot_y: float = BACKREST_FOOT_Y_MM,
    deck_floor_z: float = DECK_FLOOR_Z_MM,
    backrest_rise_z: float = BACKREST_RISE_Z_MM,
    backrest_angle_deg: float = BACKREST_ANGLE_DEG,
    backrest_thickness: float = BACKREST_THICKNESS_MM,
) -> tuple[float, float, float, float, float]:
    """Return (y_top, z_top, cap_cy, cap_cz, r_top) for the rounded backrest top."""
    th = math.radians(backrest_angle_deg)
    y_top = backrest_foot_y + backrest_rise_z / math.tan(th)
    z_top = deck_floor_z + backrest_rise_z
    r_top = backrest_thickness / 2.0
    # Center of the circular top cap tangent to both front and rear 70 deg faces
    cap_cy = y_top + r_top * math.sin(th)
    cap_cz = z_top - r_top * math.cos(th)
    return (y_top, z_top, cap_cy, cap_cz, r_top)


def compute_groove_specs(
    angles_deg: tuple[float, ...] = PRESET_ANGLES_DEG,
    backrest_foot_y: float = BACKREST_FOOT_Y_MM,
    deck_floor_z: float = DECK_FLOOR_Z_MM,
    backrest_rise_z: float = BACKREST_RISE_Z_MM,
    backrest_angle_deg: float = BACKREST_ANGLE_DEG,
    backrest_thickness: float = BACKREST_THICKNESS_MM,
) -> list[dict[str, float]]:
    """Compute exact portrait & landscape resting geometry for each of the 3 grooves."""
    _, _, cap_cy, cap_cz, r_top = backrest_top_cap_geometry(
        backrest_foot_y=backrest_foot_y,
        deck_floor_z=deck_floor_z,
        backrest_rise_z=backrest_rise_z,
        backrest_angle_deg=backrest_angle_deg,
        backrest_thickness=backrest_thickness,
    )
    back_rad = math.radians(backrest_angle_deg)
    specs: list[dict[str, float]] = []

    for idx, port_deg in enumerate(angles_deg, start=1):
        th = math.radians(port_deg)
        # Exact tangent line from (y_a, deck_floor_z) to rounded backrest top cap
        y_a = cap_cy - (cap_cz - deck_floor_z) / math.tan(th) - r_top / math.sin(th)
        y_b = y_a - PHONE_THICKNESS_MM * math.sin(th)
        # Distance from bottom-back corner to tangency point along phone back
        contact_len = (cap_cy - y_a) * math.cos(th) + (cap_cz - deck_floor_z) * math.sin(th)

        # Exact landscape resting angle (83 mm tall phone leaning against 70 deg backrest)
        sin_delta = (backrest_foot_y - y_a) * math.sin(back_rad) / PHONE_WIDTH_MM
        sin_delta = max(0.0, min(1.0, sin_delta))
        land_deg = backrest_angle_deg - math.degrees(math.asin(sin_delta))

        specs.append(
            {
                "groove_index": float(idx),
                "portrait_angle_deg": port_deg,
                "landscape_angle_deg": land_deg,
                "y_back_corner_mm": y_a,
                "y_front_corner_mm": y_b,
                "portrait_contact_len_mm": contact_len,
            }
        )
    return specs


def validate_parameters(
    stand_width: float = STAND_WIDTH_MM,
    stand_length: float = STAND_LENGTH_MM,
    deck_floor_z: float = DECK_FLOOR_Z_MM,
    backrest_rise_z: float = BACKREST_RISE_Z_MM,
    backrest_angle_deg: float = BACKREST_ANGLE_DEG,
    backrest_thickness: float = BACKREST_THICKNESS_MM,
    corner_radius: float = CORNER_RADIUS_MM,
    swipe_notch_width: float = SWIPE_NOTCH_WIDTH_MM,
) -> None:
    """Validate key minimalist stand dimensions before building geometry."""
    for name, value in (
        ("stand_width", stand_width),
        ("stand_length", stand_length),
        ("deck_floor_z", deck_floor_z),
        ("backrest_rise_z", backrest_rise_z),
        ("backrest_angle_deg", backrest_angle_deg),
        ("backrest_thickness", backrest_thickness),
    ):
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite positive number (got {value}).")

    if not math.isfinite(corner_radius) or corner_radius < 0:
        raise ValueError(
            f"corner_radius must be finite and non-negative (got {corner_radius})."
        )

    if corner_radius >= min(stand_width, stand_length) / 3.0:
        raise ValueError("corner_radius is too large for the stand footprint.")

    if not (55.0 <= backrest_angle_deg <= 82.0):
        raise ValueError(
            "backrest_angle_deg must stay between 55 and 82 deg for support-free stability."
        )

    if backrest_rise_z < 60.0 or backrest_rise_z > 100.0:
        raise ValueError("backrest_rise_z must be between 60 and 100 mm.")

    if backrest_thickness < 8.0 or backrest_thickness > 30.0:
        raise ValueError("backrest_thickness must be between 8 and 30 mm.")

    if swipe_notch_width < 0.0 or swipe_notch_width >= stand_width - 24.0:
        raise ValueError(
            "swipe_notch_width must leave at least 12 mm lip support on each side."
        )

    _, _, cap_cy, _, r_top = backrest_top_cap_geometry(
        deck_floor_z=deck_floor_z,
        backrest_rise_z=backrest_rise_z,
        backrest_angle_deg=backrest_angle_deg,
        backrest_thickness=backrest_thickness,
    )
    if cap_cy + r_top > stand_length:
        raise ValueError(
            f"Backrest rear top ({cap_cy + r_top:.1f} mm) exceeds "
            f"stand_length ({stand_length:.1f} mm)."
        )


def _side_profile_points(
    stand_length: float = STAND_LENGTH_MM,
    deck_floor_z: float = DECK_FLOOR_Z_MM,
    backrest_foot_y: float = BACKREST_FOOT_Y_MM,
    backrest_rise_z: float = BACKREST_RISE_Z_MM,
    backrest_angle_deg: float = BACKREST_ANGLE_DEG,
    backrest_thickness: float = BACKREST_THICKNESS_MM,
) -> list[tuple[float, float]]:
    """Build the sleek minimalist side profile (Y, Z) with 3 rounded wave grooves."""
    y_top, z_top, cap_cy, cap_cz, r_top = backrest_top_cap_geometry(
        backrest_foot_y=backrest_foot_y,
        deck_floor_z=deck_floor_z,
        backrest_rise_z=backrest_rise_z,
        backrest_angle_deg=backrest_angle_deg,
        backrest_thickness=backrest_thickness,
    )
    th = math.radians(backrest_angle_deg)
    # Rear face of the tilted backrest runs parallel to front face (only 20 deg overhang!)
    # and blends cleanly into the 10 mm thick rear stabilizing base tail.
    rear_foot_y = backrest_foot_y + backrest_thickness / math.sin(th)

    pts: list[tuple[float, float]] = [
        # Flat base on Z = 0 from rear tail (stand_length) to front nose (0)
        (stand_length, 0.0),
        (0.0, 0.0),
        # Front curved nose rising smoothly into Front Lip 1
        (0.0, 12.0),
        (2.5, 16.0),
        (6.0, FRONT_LIP_TOP_Z_MM),
        (FRONT_LIP_CREST_Y_MM, FRONT_LIP_TOP_Z_MM),
        (14.5, 16.5),
        (17.5, deck_floor_z),
        # Groove 1 flat floor (46 deg cooking)
        (RIDGE2_CREST_Y_MM - RIDGE_HALF_WIDTH_MM, deck_floor_z),
        # Wave Ridge 2 (rounded catch crest for 58 deg dining)
        (RIDGE2_CREST_Y_MM - 2.0, RIDGE2_TOP_Z_MM - 1.0),
        (RIDGE2_CREST_Y_MM - 0.8, RIDGE2_TOP_Z_MM),
        (RIDGE2_CREST_Y_MM + 0.8, RIDGE2_TOP_Z_MM),
        (RIDGE2_CREST_Y_MM + 2.0, RIDGE2_TOP_Z_MM - 1.0),
        (RIDGE2_CREST_Y_MM + RIDGE_HALF_WIDTH_MM, deck_floor_z),
        # Groove 2 flat floor (58 deg dining)
        (RIDGE3_CREST_Y_MM - RIDGE_HALF_WIDTH_MM, deck_floor_z),
        # Wave Ridge 3 (rounded catch crest for 70 deg upright)
        (RIDGE3_CREST_Y_MM - 2.0, RIDGE3_TOP_Z_MM - 1.0),
        (RIDGE3_CREST_Y_MM - 0.8, RIDGE3_TOP_Z_MM),
        (RIDGE3_CREST_Y_MM + 0.8, RIDGE3_TOP_Z_MM),
        (RIDGE3_CREST_Y_MM + 2.0, RIDGE3_TOP_Z_MM - 1.0),
        (RIDGE3_CREST_Y_MM + RIDGE_HALF_WIDTH_MM, deck_floor_z),
        # Groove 3 flat floor leading straight up the 70 deg backrest front face
        (backrest_foot_y, deck_floor_z),
        (y_top, z_top),
    ]

    # Full semicircular rounded top cap (180 deg from front slope tangent to rear slope tangent)
    start_ang = math.radians(backrest_angle_deg + 90.0)
    end_ang = math.radians(backrest_angle_deg - 90.0)
    arc_steps = 28
    for i in range(1, arc_steps + 1):
        ang = start_ang + (end_ang - start_ang) * (i / arc_steps)
        pts.append((cap_cy + r_top * math.cos(ang), cap_cz + r_top * math.sin(ang)))

    # Smooth rear gusset transition into the sleek flat rear stabilizer tail
    gusset_z = deck_floor_z + 8.0
    gusset_y = rear_foot_y + 8.0 / math.tan(th)
    pts.extend(
        [
            (gusset_y, gusset_z),
            (rear_foot_y + 6.0, deck_floor_z),
            (stand_length - 4.0, deck_floor_z),
            (stand_length - 1.2, deck_floor_z - 1.2),
            (stand_length, deck_floor_z - 4.0),
        ]
    )

    return pts


def build_phone_stand(
    stand_width: float = STAND_WIDTH_MM,
    stand_length: float = STAND_LENGTH_MM,
    deck_floor_z: float = DECK_FLOOR_Z_MM,
    backrest_rise_z: float = BACKREST_RISE_Z_MM,
    backrest_angle_deg: float = BACKREST_ANGLE_DEG,
    backrest_thickness: float = BACKREST_THICKNESS_MM,
    corner_radius: float = CORNER_RADIUS_MM,
    swipe_notch_width: float = SWIPE_NOTCH_WIDTH_MM,
) -> cq.Workplane:
    """Build the single-piece minimalist 3-angle phone stand seated flat on Z = 0."""
    validate_parameters(
        stand_width=stand_width,
        stand_length=stand_length,
        deck_floor_z=deck_floor_z,
        backrest_rise_z=backrest_rise_z,
        backrest_angle_deg=backrest_angle_deg,
        backrest_thickness=backrest_thickness,
        corner_radius=corner_radius,
        swipe_notch_width=swipe_notch_width,
    )

    profile = _side_profile_points(
        stand_length=stand_length,
        deck_floor_z=deck_floor_z,
        backrest_rise_z=backrest_rise_z,
        backrest_angle_deg=backrest_angle_deg,
        backrest_thickness=backrest_thickness,
    )

    # 1. Extrude the sculptural side profile symmetrically across X
    raw_body = (
        cq.Workplane("YZ")
        .workplane(offset=-stand_width / 2.0)
        .polyline(profile)
        .close()
        .extrude(stand_width)
    )

    # 2. Intersect with a rounded-corner vertical prism for a sleek pill-rounded footprint
    if corner_radius > 0.0:
        footprint = (
            cq.Workplane("XY")
            .center(0.0, stand_length / 2.0)
            .rect(stand_width, stand_length)
            .extrude(deck_floor_z + backrest_rise_z + backrest_thickness + 10.0)
            .edges("|Z")
            .fillet(corner_radius)
        )
        stand = raw_body.intersect(footprint)
    else:
        stand = raw_body

    # 3. Cut the centered smooth trapezoid finger/Home-swipe notch across the front ridges
    if swipe_notch_width > 0.0:
        half_n = swipe_notch_width / 2.0
        ch = SWIPE_NOTCH_CHAMFER_MM
        notch_top_z = FRONT_LIP_TOP_Z_MM + 4.0
        notch_pts = [
            (-half_n, deck_floor_z),
            (half_n, deck_floor_z),
            (half_n + ch, notch_top_z),
            (-(half_n + ch), notch_top_z),
        ]
        notch_y_len = BACKREST_FOOT_Y_MM + 1.0
        swipe_cut = (
            cq.Workplane("XZ")
            .workplane(offset=2.0)
            .polyline(notch_pts)
            .close()
            .extrude(-notch_y_len)
        )
        stand = stand.cut(swipe_cut)

    return cq.Workplane("XY").newObject([stand.val()])


def build_phone_solid(
    groove_index: int = 2, orientation: str = "portrait", clearance_mm: float = 0.25
) -> cq.Workplane:
    """Build a 165 x 83 x 12 mm cased phone resting in Groove 1, 2, or 3."""
    if groove_index not in (1, 2, 3):
        raise ValueError(f"groove_index must be 1, 2, or 3 (got {groove_index}).")
    if orientation not in ("portrait", "landscape"):
        raise ValueError(
            f"orientation must be 'portrait' or 'landscape' (got {orientation})."
        )

    spec = compute_groove_specs()[groove_index - 1]
    theta_deg = (
        spec["portrait_angle_deg"]
        if orientation == "portrait"
        else spec["landscape_angle_deg"]
    )
    y_a = spec["y_back_corner_mm"]
    w = PHONE_WIDTH_MM if orientation == "portrait" else PHONE_HEIGHT_MM
    h = PHONE_HEIGHT_MM if orientation == "portrait" else PHONE_WIDTH_MM
    t = PHONE_THICKNESS_MM

    # Local phone frame: back face at Y = 0, front face at Y = -t, bottom at Z = 0, top at Z = h
    phone_local = (
        cq.Workplane("XY")
        .center(0.0, -(t / 2.0 + clearance_mm))
        .rect(w, t)
        .extrude(h)
        .edges("|Y")
        .fillet(8.0)
    )
    return (
        phone_local.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), theta_deg - 90.0)
        .translate((0.0, y_a, DECK_FLOOR_Z_MM + clearance_mm))
    )


def evaluate_stability(
    model: cq.Workplane,
    groove_index: int,
    orientation: str = "portrait",
    phone_mass_g: float = PHONE_MASS_G,
) -> dict[str, float]:
    """Compute combined center of mass and forward/backward tipping angles."""
    spec = compute_groove_specs()[groove_index - 1]
    theta_deg = (
        spec["portrait_angle_deg"]
        if orientation == "portrait"
        else spec["landscape_angle_deg"]
    )
    th = math.radians(theta_deg)
    y_a = spec["y_back_corner_mm"]

    solid = model.solids().val()
    stand_mass = float(solid.Volume()) * PLA_EFFECTIVE_DENSITY_G_PER_MM3
    stand_com = cq.Shape.centerOfMass(solid)
    bb = solid.BoundingBox()

    total_mass = stand_mass
    moment_y = stand_mass * stand_com.y
    moment_z = stand_mass * stand_com.z

    if phone_mass_g > 0.0:
        phone_h = PHONE_HEIGHT_MM if orientation == "portrait" else PHONE_WIDTH_MM
        phone_y = (
            y_a
            + (phone_h / 2.0) * math.cos(th)
            - (PHONE_THICKNESS_MM / 2.0) * math.sin(th)
        )
        phone_z = (
            DECK_FLOOR_Z_MM
            + (phone_h / 2.0) * math.sin(th)
            + (PHONE_THICKNESS_MM / 2.0) * math.cos(th)
        )
        total_mass += phone_mass_g
        moment_y += phone_mass_g * phone_y
        moment_z += phone_mass_g * phone_z

    com_y = moment_y / total_mass
    com_z = moment_z / total_mass
    forward_margin = com_y - bb.ymin
    backward_margin = bb.ymax - com_y

    return {
        "groove_index": float(groove_index),
        "angle_deg": theta_deg,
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
    """Return True if the part fits inside the printer's build volume."""
    max_x, max_y, max_z = build_volume
    return z_len <= max_z and (
        (x_len <= max_x and y_len <= max_y) or (y_len <= max_x and x_len <= max_y)
    )


def inspect_model(model: cq.Workplane) -> dict[str, float | int | bool]:
    """Extract key geometry metrics from the built single-solid phone stand."""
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
    """Export the minimalist phone stand model to a binary STL file."""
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
            "Build and export the minimalist single-piece 3-angle phone stand "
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
        f"Minimalist Phone Stand (1 solid): "
        f"{metrics['x_len_mm']:.2f} x {metrics['y_len_mm']:.2f} x {metrics['z_len_mm']:.2f} mm"
    )
    print(
        f"Base Z range: {metrics['z_min_mm']:.3f} to {metrics['z_max_mm']:.2f} mm "
        f"(valid solid: {metrics['is_valid']}, fits A1 mini: {metrics['fits_a1_mini']})"
    )
    print(
        f"Volume: {metrics['volume_mm3']:.1f} mm^3 "
        f"(~{metrics['estimated_pla_g']:.1f} g sliced PLA at 15% gyroid infill)"
    )

    print("Three preset viewing grooves:")
    for spec in compute_groove_specs():
        idx = int(spec["groove_index"])
        p_stab = evaluate_stability(model, idx, orientation="portrait")
        l_stab = evaluate_stability(model, idx, orientation="landscape")
        print(
            f"  Groove {idx}: portrait {spec['portrait_angle_deg']:4.1f} deg "
            f"(F/B tip {p_stab['forward_tip_deg']:4.1f}/{p_stab['backward_tip_deg']:4.1f} deg) | "
            f"landscape {spec['landscape_angle_deg']:4.1f} deg "
            f"(F/B tip {l_stab['forward_tip_deg']:4.1f}/{l_stab['backward_tip_deg']:4.1f} deg)"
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
