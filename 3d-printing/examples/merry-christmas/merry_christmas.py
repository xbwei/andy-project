"""Parametric mini "Merry Christmas" tabletop gift sign designed with CadQuery.

Target printer: Bambu Lab A1 mini (180 x 180 x 180 mm build volume)
Nozzle: 0.4 mm | Material: PLA (red or white) | Supports: None required

Design notes:
- Print flat on the back face (Z = 0) so every layer extrudes upward along +Z
  with zero downward overhangs and no support material.
- Stand upright on the bottom of the pedestal base (Y = 0) after printing.
  The forward-extending chamfered base lowers and centers the mass well inside
  the support footprint for sturdy desk display.
- Uses the bundled SIL OFL 1.1 Pacifico script font for deterministic,
  cross-platform connected cursive lettering.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

# Default mini gift sign dimensions (millimeters)
FONT_SIZE_MM = 24.5
TEXT_DEPTH_MM = 14.0
ACCENT_DEPTH_MM = 15.2
BASE_WIDTH_MM = 122.0
BASE_HEIGHT_MM = 7.0
BASE_DEPTH_MM = 22.0
BASE_CORNER_RADIUS_MM = 2.5
BASE_FRONT_CHAMFER_MM = 1.2

# Bambu Lab A1 mini build volume (millimeters)
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# STL tessellation settings for smooth cursive curves and star points
DEFAULT_STL_TOLERANCE_MM = 0.05
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.1

MODEL_DIR = Path(__file__).resolve().parent
FONT_PATH = MODEL_DIR / "fonts" / "Pacifico-Regular.ttf"
DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parents[2] / "output" / "merry_christmas.stl"
)


def _make_star_points(
    cx: float,
    cy: float,
    outer_radius: float,
    inner_radius: float,
    points: int = 5,
    start_angle_deg: float = 90.0,
) -> list[tuple[float, float]]:
    """Return 2D vertices for a symmetric multi-point star."""
    vertices: list[tuple[float, float]] = []
    step_deg = 180.0 / points
    for idx in range(2 * points):
        radius = outer_radius if idx % 2 == 0 else inner_radius
        angle_rad = math.radians(start_angle_deg + idx * step_deg)
        vertices.append((cx + radius * math.cos(angle_rad), cy + radius * math.sin(angle_rad)))
    return vertices


def _make_tree_points(
    cx: float,
    base_y: float,
    width: float,
    height: float,
) -> list[tuple[float, float]]:
    """Return 2D vertices for a sturdy 3-tier stylized Christmas tree."""
    trunk_half_w = width * 0.14
    y0 = base_y
    y1 = base_y + height * 0.20
    y2 = base_y + height * 0.46
    y3 = base_y + height * 0.73
    y4 = base_y + height
    return [
        (cx - trunk_half_w, y0),
        (cx - trunk_half_w, y1),
        (cx - width * 0.50, y1),
        (cx - width * 0.23, y2),
        (cx - width * 0.40, y2),
        (cx - width * 0.16, y3),
        (cx - width * 0.28, y3),
        (cx, y4),
        (cx + width * 0.28, y3),
        (cx + width * 0.16, y3),
        (cx + width * 0.40, y2),
        (cx + width * 0.23, y2),
        (cx + width * 0.50, y1),
        (cx + trunk_half_w, y1),
        (cx + trunk_half_w, y0),
    ]


def validate_parameters(
    font_size: float = FONT_SIZE_MM,
    text_depth: float = TEXT_DEPTH_MM,
    accent_depth: float = ACCENT_DEPTH_MM,
    base_width: float = BASE_WIDTH_MM,
    base_height: float = BASE_HEIGHT_MM,
    base_depth: float = BASE_DEPTH_MM,
    base_corner_radius: float = BASE_CORNER_RADIUS_MM,
    base_front_chamfer: float = BASE_FRONT_CHAMFER_MM,
    font_path: Path = FONT_PATH,
) -> None:
    """Validate model dimensions and bundled font availability."""
    for name, value in (
        ("font_size", font_size),
        ("text_depth", text_depth),
        ("accent_depth", accent_depth),
        ("base_width", base_width),
        ("base_height", base_height),
        ("base_depth", base_depth),
    ):
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a finite positive number (got {value}).")

    for name, value in (
        ("base_corner_radius", base_corner_radius),
        ("base_front_chamfer", base_front_chamfer),
    ):
        if not math.isfinite(value) or value < 0:
            raise ValueError(
                f"{name} must be a finite non-negative number (got {value})."
            )

    if accent_depth < text_depth:
        raise ValueError("accent_depth must be greater than or equal to text_depth.")

    if base_depth < accent_depth:
        raise ValueError("base_depth must be greater than or equal to accent_depth.")

    if base_corner_radius >= min(base_width, base_height) / 2.0:
        raise ValueError(
            "base_corner_radius must be smaller than half of the shorter base side."
        )

    if base_front_chamfer > 0:
        max_chamfer = min(base_height / 2.0, base_depth / 2.0)
        if base_front_chamfer >= max_chamfer:
            raise ValueError(
                "base_front_chamfer must be smaller than half of base_height and base_depth."
            )
        if base_depth > accent_depth and base_front_chamfer >= (base_depth - accent_depth):
            raise ValueError(
                "base_front_chamfer must be smaller than the front ledge (base_depth - accent_depth)."
            )

    if not Path(font_path).is_file():
        raise FileNotFoundError(f"Bundled script font not found: {font_path}")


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


def build_components(
    font_size: float = FONT_SIZE_MM,
    text_depth: float = TEXT_DEPTH_MM,
    accent_depth: float = ACCENT_DEPTH_MM,
    base_width: float = BASE_WIDTH_MM,
    base_height: float = BASE_HEIGHT_MM,
    base_depth: float = BASE_DEPTH_MM,
    base_corner_radius: float = BASE_CORNER_RADIUS_MM,
    base_front_chamfer: float = BASE_FRONT_CHAMFER_MM,
    include_decorations: bool = True,
    font_path: Path = FONT_PATH,
) -> dict[str, cq.Shape]:
    """Build individual solid components before fusing into one printable body."""
    validate_parameters(
        font_size=font_size,
        text_depth=text_depth,
        accent_depth=accent_depth,
        base_width=base_width,
        base_height=base_height,
        base_depth=base_depth,
        base_corner_radius=base_corner_radius,
        base_front_chamfer=base_front_chamfer,
        font_path=font_path,
    )

    scale = font_size / FONT_SIZE_MM
    font_str = str(Path(font_path).resolve())

    # 1. Build "Christmas" (Pacifico produces 2 solids: the connected word and the i-dot)
    christmas_raw = cq.Workplane("XY").text(
        "Christmas",
        font_size,
        text_depth,
        fontPath=font_str,
        halign="center",
        valign="baseline",
        combine=True,
    )
    c_solids = christmas_raw.solids().vals()
    if len(c_solids) != 2:
        raise RuntimeError(
            f"Expected 2 solids for 'Christmas' in Pacifico font, found {len(c_solids)}."
        )
    c_main = max(c_solids, key=lambda s: s.Volume())
    c_dot = min(c_solids, key=lambda s: s.Volume())

    c_bb = c_main.BoundingBox()
    if base_width < c_bb.xlen:
        raise ValueError(
            f"base_width ({base_width:.2f} mm) must be at least as wide as "
            f"'Christmas' ({c_bb.xlen:.2f} mm)."
        )

    c_sink = min(1.8 * scale, base_height * 0.45)
    c_dx = -(c_bb.xmin + c_bb.xmax) / 2.0
    c_dy = (base_height - c_sink) - c_bb.ymin
    christmas = c_main.translate((c_dx, c_dy, 0.0))
    c_ymin = christmas.BoundingBox().ymin

    dot_bb = c_dot.BoundingBox()
    dot_cx = (dot_bb.xmin + dot_bb.xmax) / 2.0 + c_dx
    dot_cy = (dot_bb.ymin + dot_bb.ymax) / 2.0 + c_dy

    # 2. Build "Merry" (single connected solid) nestled solidly onto "Christmas"
    merry_raw = cq.Workplane("XY").text(
        "Merry",
        font_size,
        text_depth,
        fontPath=font_str,
        halign="center",
        valign="baseline",
        combine=True,
    )
    m_solids = merry_raw.solids().vals()
    if len(m_solids) != 1:
        raise RuntimeError(
            f"Expected 1 solid for 'Merry' in Pacifico font, found {len(m_solids)}."
        )
    m_main = m_solids[0]
    m_bb = m_main.BoundingBox()
    m_dx = -(m_bb.xmin + m_bb.xmax) / 2.0 + 3.0 * scale
    m_dy = (c_ymin + 9.6 * scale) - m_bb.ymin
    merry = m_main.translate((m_dx, m_dy, 0.0))

    # 3. Build pedestal base seated flat on Z = 0 (print bed) and Y = 0 (tabletop)
    base_wp = (
        cq.Workplane("XY")
        .center(0.0, base_height / 2.0)
        .rect(base_width, base_height)
        .extrude(base_depth)
    )
    if base_corner_radius > 0:
        base_wp = base_wp.edges("|Z").fillet(base_corner_radius)
    if base_front_chamfer > 0:
        base_wp = base_wp.faces(">Z").edges().chamfer(base_front_chamfer)
    base = base_wp.val()

    parts: dict[str, cq.Shape] = {
        "base": base,
        "christmas": christmas,
        "merry": merry,
    }

    if include_decorations:
        # Star replacing the dot of the 'i', firmly anchored onto the top of 'i'
        i_star = (
            cq.Workplane("XY")
            .polyline(
                _make_star_points(
                    cx=dot_cx - 0.8 * scale,
                    cy=dot_cy - 1.5 * scale,
                    outer_radius=5.6 * scale,
                    inner_radius=2.8 * scale,
                    points=5,
                    start_angle_deg=90.0,
                )
            )
            .close()
            .extrude(accent_depth)
            .val()
        )

        # Mini 3-tier Christmas tree rooted on the top arch of 'C' + topper star
        tree_cx = -46.0 * scale
        tree_base_y = c_ymin + 18.0 * scale
        tree = (
            cq.Workplane("XY")
            .polyline(
                _make_tree_points(
                    cx=tree_cx,
                    base_y=tree_base_y,
                    width=16.5 * scale,
                    height=20.5 * scale,
                )
            )
            .close()
            .extrude(accent_depth)
            .val()
        )
        tree_star = (
            cq.Workplane("XY")
            .polyline(
                _make_star_points(
                    cx=tree_cx,
                    cy=tree_base_y + 21.0 * scale,
                    outer_radius=3.8 * scale,
                    inner_radius=1.8 * scale,
                    points=5,
                    start_angle_deg=90.0,
                )
            )
            .close()
            .extrude(accent_depth)
            .val()
        )

        # Twin sparkling stars balancing the right side above 'a'/'s' and beside 'y'
        right_star = (
            cq.Workplane("XY")
            .polyline(
                _make_star_points(
                    cx=42.2 * scale,
                    cy=c_ymin + 15.8 * scale,
                    outer_radius=7.5 * scale,
                    inner_radius=3.75 * scale,
                    points=5,
                    start_angle_deg=76.0,
                )
            )
            .close()
            .extrude(accent_depth)
            .val()
        )
        right_star_small = (
            cq.Workplane("XY")
            .polyline(
                _make_star_points(
                    cx=41.6 * scale,
                    cy=c_ymin + 24.4 * scale,
                    outer_radius=4.6 * scale,
                    inner_radius=2.3 * scale,
                    points=5,
                    start_angle_deg=102.0,
                )
            )
            .close()
            .extrude(accent_depth)
            .val()
        )

        parts["i_star"] = i_star
        parts["tree"] = tree
        parts["tree_star"] = tree_star
        parts["right_star"] = right_star
        parts["right_star_small"] = right_star_small
    else:
        # Keep the classic i-dot connected via a sturdy bridge to the top of 'i'
        dot_shifted = c_dot.translate((c_dx, c_dy, 0.0))
        dot_bridge = (
            cq.Workplane("XY")
            .center(dot_cx - 0.6 * scale, dot_cy - 2.6 * scale)
            .rect(2.8 * scale, 5.2 * scale)
            .extrude(text_depth)
            .val()
        )
        parts["i_dot"] = dot_shifted
        parts["i_dot_bridge"] = dot_bridge

    return parts


def build_merry_christmas(
    font_size: float = FONT_SIZE_MM,
    text_depth: float = TEXT_DEPTH_MM,
    accent_depth: float = ACCENT_DEPTH_MM,
    base_width: float = BASE_WIDTH_MM,
    base_height: float = BASE_HEIGHT_MM,
    base_depth: float = BASE_DEPTH_MM,
    base_corner_radius: float = BASE_CORNER_RADIUS_MM,
    base_front_chamfer: float = BASE_FRONT_CHAMFER_MM,
    include_decorations: bool = True,
    font_path: Path = FONT_PATH,
) -> cq.Workplane:
    """Build the complete single-piece Merry Christmas gift sign on Z = 0."""
    parts = build_components(
        font_size=font_size,
        text_depth=text_depth,
        accent_depth=accent_depth,
        base_width=base_width,
        base_height=base_height,
        base_depth=base_depth,
        base_corner_radius=base_corner_radius,
        base_front_chamfer=base_front_chamfer,
        include_decorations=include_decorations,
        font_path=font_path,
    )

    fused = cq.Workplane("XY").add(parts["base"])
    for name, shape in parts.items():
        if name == "base":
            continue
        fused = fused.union(cq.Workplane("XY").add(shape))

    return fused


def inspect_model(
    model: cq.Workplane,
    base_depth: float = BASE_DEPTH_MM,
) -> dict[str, float | int | bool]:
    """Extract geometry, printability, and standing stability metrics."""
    solids = model.solids().vals()
    if len(solids) != 1:
        raise ValueError(f"Expected exactly 1 solid, found {len(solids)}.")

    solid = solids[0]
    bb = solid.BoundingBox()
    com = cq.Shape.centerOfMass(solid)

    backward_tip_deg = math.degrees(math.atan2(com.z - bb.zmin, com.y - bb.ymin))
    forward_tip_deg = math.degrees(
        math.atan2((bb.zmin + base_depth) - com.z, com.y - bb.ymin)
    )

    return {
        "solid_count": len(solids),
        "is_valid": bool(solid.isValid()),
        "x_len_mm": bb.xlen,
        "y_len_mm": bb.ylen,
        "z_len_mm": bb.zlen,
        "y_min_mm": bb.ymin,
        "z_min_mm": bb.zmin,
        "z_max_mm": bb.zmax,
        "volume_mm3": float(solid.Volume()),
        "com_x_mm": float(com.x),
        "com_y_mm": float(com.y),
        "com_z_mm": float(com.z),
        "backward_tip_deg": backward_tip_deg,
        "forward_tip_deg": forward_tip_deg,
        "fits_a1_mini": fits_build_volume(bb.xlen, bb.ylen, bb.zlen),
    }


def export_stl(
    model: cq.Workplane,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    tolerance: float = DEFAULT_STL_TOLERANCE_MM,
    angular_tolerance: float = DEFAULT_STL_ANGULAR_TOLERANCE_RAD,
) -> Path:
    """Export the Merry Christmas model to a binary STL mesh file."""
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
            "Build and export the mini Merry Christmas 3D tabletop gift sign "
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
    parser.add_argument(
        "--no-decorations",
        action="store_true",
        help="Build the sign with classic lettering and pedestal base only.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    model = build_merry_christmas(include_decorations=not args.no_decorations)
    metrics = inspect_model(model)

    print(
        f"Merry Christmas Sign geometry: "
        f"{metrics['x_len_mm']:.2f} x {metrics['y_len_mm']:.2f} x {metrics['z_len_mm']:.2f} mm"
    )
    print(
        f"Print bed Z range: {metrics['z_min_mm']:.2f} to {metrics['z_max_mm']:.2f} mm "
        f"| Standing base Y min: {metrics['y_min_mm']:.2f} mm "
        f"(valid solid: {metrics['is_valid']})"
    )
    print(
        f"Volume: {metrics['volume_mm3']:.2f} mm^3 "
        f"(~{metrics['volume_mm3'] / 1000.0 * 1.24:.1f} g at 100% solid PLA)"
    )
    print(
        f"Standing stability tipping angles: "
        f"backward {metrics['backward_tip_deg']:.1f} deg, "
        f"forward {metrics['forward_tip_deg']:.1f} deg"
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
