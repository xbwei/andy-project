"""Parametric open-top storage bin designed with CadQuery for 3D printing.

Target printer: Bambu Lab A1 mini (180 x 180 x 180 mm build volume)
Nozzle: 0.4 mm | Material: White PLA | Supports: None required
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

# Default bin dimensions (millimeters)
LENGTH_MM = 140.0
WIDTH_MM = 100.0
HEIGHT_MM = 90.0
WALL_THICKNESS_MM = 1.6
BOTTOM_THICKNESS_MM = 2.0
CORNER_RADIUS_MM = 5.0

# Bambu Lab A1 mini build volume (millimeters)
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# STL tessellation settings for smooth 5 mm rounded corners
DEFAULT_STL_TOLERANCE_MM = 0.05
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.1

DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parents[2] / "output" / "storage_bin.stl"
)


def validate_dimensions(
    length: float = LENGTH_MM,
    width: float = WIDTH_MM,
    height: float = HEIGHT_MM,
    wall_thickness: float = WALL_THICKNESS_MM,
    bottom_thickness: float = BOTTOM_THICKNESS_MM,
    corner_radius: float = CORNER_RADIUS_MM,
) -> None:
    """Validate storage bin dimensions before building geometry."""
    for name, value in (
        ("length", length),
        ("width", width),
        ("height", height),
        ("wall_thickness", wall_thickness),
        ("bottom_thickness", bottom_thickness),
    ):
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite positive number (got {value}).")

    if not math.isfinite(corner_radius) or corner_radius < 0:
        raise ValueError(
            f"corner_radius must be a finite non-negative number (got {corner_radius})."
        )

    if 2.0 * wall_thickness >= min(length, width):
        raise ValueError(
            "2 * wall_thickness must be smaller than both length and width."
        )

    if bottom_thickness >= height:
        raise ValueError("bottom_thickness must be smaller than height.")

    if corner_radius >= min(length, width) / 2.0:
        raise ValueError(
            "corner_radius must be smaller than half of the shorter horizontal side."
        )


def expected_volume_mm3(
    length: float = LENGTH_MM,
    width: float = WIDTH_MM,
    height: float = HEIGHT_MM,
    wall_thickness: float = WALL_THICKNESS_MM,
    bottom_thickness: float = BOTTOM_THICKNESS_MM,
    corner_radius: float = CORNER_RADIUS_MM,
) -> float:
    """Compute the analytical solid volume of the storage bin in mm^3."""
    validate_dimensions(
        length=length,
        width=width,
        height=height,
        wall_thickness=wall_thickness,
        bottom_thickness=bottom_thickness,
        corner_radius=corner_radius,
    )

    inner_length = length - 2.0 * wall_thickness
    inner_width = width - 2.0 * wall_thickness
    inner_height = height - bottom_thickness
    inner_radius = max(0.0, corner_radius - wall_thickness)

    corner_factor = 4.0 - math.pi
    outer_area = length * width - corner_factor * (corner_radius**2)
    inner_area = inner_length * inner_width - corner_factor * (inner_radius**2)

    return outer_area * height - inner_area * inner_height


def fits_build_volume(
    length: float = LENGTH_MM,
    width: float = WIDTH_MM,
    height: float = HEIGHT_MM,
    build_volume: tuple[float, float, float] = A1_MINI_BUILD_VOLUME_MM,
) -> bool:
    """Return True if the part fits inside the printer's build volume."""
    max_x, max_y, max_z = build_volume
    return (
        height <= max_z
        and (
            (length <= max_x and width <= max_y)
            or (width <= max_x and length <= max_y)
        )
    )


def build_storage_bin(
    length: float = LENGTH_MM,
    width: float = WIDTH_MM,
    height: float = HEIGHT_MM,
    wall_thickness: float = WALL_THICKNESS_MM,
    bottom_thickness: float = BOTTOM_THICKNESS_MM,
    corner_radius: float = CORNER_RADIUS_MM,
) -> cq.Workplane:
    """Build an open-top storage bin seated flat on Z = 0 with uniform walls.

    Constructing the outer body and subtracting a concentric inner cavity ensures
    that the bottom thickness (2.0 mm) and side wall thickness (1.6 mm) can be
    controlled independently while keeping concentric rounded corners and zero
    overhangs for support-free printing.
    """
    validate_dimensions(
        length=length,
        width=width,
        height=height,
        wall_thickness=wall_thickness,
        bottom_thickness=bottom_thickness,
        corner_radius=corner_radius,
    )

    inner_length = length - 2.0 * wall_thickness
    inner_width = width - 2.0 * wall_thickness
    inner_height = height - bottom_thickness
    inner_radius = max(0.0, corner_radius - wall_thickness)

    outer = cq.Workplane("XY").rect(length, width).extrude(height)
    if corner_radius > 0:
        outer = outer.edges("|Z").fillet(corner_radius)

    cavity = (
        cq.Workplane("XY")
        .workplane(offset=bottom_thickness)
        .rect(inner_length, inner_width)
        .extrude(inner_height)
    )
    if inner_radius > 0:
        cavity = cavity.edges("|Z").fillet(inner_radius)

    return outer.cut(cavity)


def inspect_model(model: cq.Workplane) -> dict[str, float | int | bool]:
    """Extract key geometry metrics from the built CadQuery solid."""
    solids = model.solids().vals()
    if len(solids) != 1:
        raise ValueError(f"Expected exactly 1 solid, found {len(solids)}.")

    solid = solids[0]
    bb = solid.BoundingBox()

    return {
        "solid_count": len(solids),
        "is_valid": bool(solid.isValid()),
        "x_len_mm": bb.xlen,
        "y_len_mm": bb.ylen,
        "z_len_mm": bb.zlen,
        "z_min_mm": bb.zmin,
        "z_max_mm": bb.zmax,
        "volume_mm3": float(solid.Volume()),
        "fits_a1_mini": fits_build_volume(bb.xlen, bb.ylen, bb.zlen),
    }


def export_stl(
    model: cq.Workplane,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    tolerance: float = DEFAULT_STL_TOLERANCE_MM,
    angular_tolerance: float = DEFAULT_STL_ANGULAR_TOLERANCE_RAD,
) -> Path:
    """Export the storage bin model to an STL mesh file."""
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
            "Build and export the 140 x 100 x 90 mm open-top storage bin "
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
    model = build_storage_bin()
    metrics = inspect_model(model)
    target_volume = expected_volume_mm3()

    print(
        f"Storage Bin geometry: "
        f"{metrics['x_len_mm']:.2f} x {metrics['y_len_mm']:.2f} x {metrics['z_len_mm']:.2f} mm"
    )
    print(
        f"Base Z range: {metrics['z_min_mm']:.2f} to {metrics['z_max_mm']:.2f} mm "
        f"(valid solid: {metrics['is_valid']})"
    )
    print(
        f"Volume: {metrics['volume_mm3']:.2f} mm^3 "
        f"(expected {target_volume:.2f} mm^3, "
        f"~{metrics['volume_mm3'] / 1000.0 * 1.24:.1f} g PLA)"
    )
    print(f"Fits Bambu Lab A1 mini (180 x 180 x 180 mm): {metrics['fits_a1_mini']}")

    if not metrics["is_valid"]:
        raise RuntimeError("Generated solid failed validity check.")

    if args.check:
        print("Check mode complete (no STL written).")
        return 0

    exported = export_stl(model, args.output)
    print(f"Exported STL: {exported}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
