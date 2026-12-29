"""Reusable model-specific STL feature checks for full plates and single-part reprints.

Each profile combines the generic non-repairing checks in `stl_validation.py` with
direct mesh feature probes (wall/floor thickness, stepped relief, helical thread
depth/pitch/phase, and mating clearances) so both CI and local temporary reprint
validation catch missing or malformed geometry before printing.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
import trimesh

try:
    from . import stl_validation as sv
except ImportError:
    import stl_validation as sv  # type: ignore[no-redef]


FeatureCheckFn = Callable[
    [trimesh.Trimesh, list[trimesh.Trimesh], sv.StlValidationReport], None
]


@dataclass(frozen=True)
class ModelCheckProfile:
    """Declarative validation profile for a published model or single-part reprint."""

    name: str
    expected_components: int
    expected_extents_mm: tuple[float, float, float]
    extents_tol_mm: float
    check_features: FeatureCheckFn
    require_all_components_on_bed: bool = True


def _loop_extents_xy(loop: np.ndarray) -> tuple[float, float]:
    """Return `(x_span, y_span)` for a 2D closed contour loop."""
    x_span = float(np.max(loop[:, 0]) - np.min(loop[:, 0]))
    y_span = float(np.max(loop[:, 1]) - np.min(loop[:, 1]))
    return (x_span, y_span)


def _segments_extents_xy(segs: np.ndarray) -> tuple[float, float]:
    """Return `(x_span, y_span)` across all 2D slice segments."""
    pts = segs.reshape(-1, 2)
    x_span = float(np.max(pts[:, 0]) - np.min(pts[:, 0]))
    y_span = float(np.max(pts[:, 1]) - np.min(pts[:, 1]))
    return (x_span, y_span)


def _check_storage_bin_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify actual STL floor thickness (2.0 mm), walls (1.6 mm), and open-top cavity."""
    floor_loops = sv.slice_mesh_z_loops(full_mesh, 1.8)
    if len(floor_loops) != 1:
        report.errors.append(
            f"storage-bin floor slice at Z=1.8 mm expected 1 loop, found {len(floor_loops)}."
        )

    above_floor_loops = sv.slice_mesh_z_loops(full_mesh, 2.2)
    if len(above_floor_loops) != 2:
        report.errors.append(
            f"storage-bin cavity slice at Z=2.2 mm expected 2 loops, found {len(above_floor_loops)}."
        )

    mid_loops = sv.slice_mesh_z_loops(full_mesh, 45.0)
    if len(mid_loops) != 2:
        report.errors.append(
            f"storage-bin mid-wall slice at Z=45.0 mm expected 2 loops, found {len(mid_loops)}."
        )
    else:
        spans = sorted(_loop_extents_xy(lp) for lp in mid_loops)
        (in_x, in_y), (out_x, out_y) = spans[0], spans[1]
        wall_x = 0.5 * (out_x - in_x)
        wall_y = 0.5 * (out_y - in_y)
        if abs(wall_x - 1.6) > 0.15 or abs(wall_y - 1.6) > 0.15:
            report.errors.append(
                f"storage-bin wall thickness mismatch at Z=45.0 mm: "
                f"wall_x={wall_x:.2f} mm, wall_y={wall_y:.2f} mm (expected 1.60 +/- 0.15 mm)."
            )
        else:
            report.feature_notes.append(
                f"storage-bin walls={wall_x:.2f}/{wall_y:.2f} mm, solid floor <=2.0 mm, open cavity verified"
            )

    top_loops = sv.slice_mesh_z_loops(full_mesh, 89.5)
    if len(top_loops) != 2:
        report.errors.append(
            f"storage-bin open top slice at Z=89.5 mm expected 2 loops, found {len(top_loops)}."
        )


def _check_merry_christmas_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify stepped relief heights and chamfered pedestal base directly on the STL."""
    segs_mid = sv.slice_mesh_z_segments(full_mesh, 7.0)
    segs_accent = sv.slice_mesh_z_segments(full_mesh, 14.6)
    segs_base = sv.slice_mesh_z_segments(full_mesh, 18.0)
    segs_top = sv.slice_mesh_z_segments(full_mesh, 21.5)

    for label, segs in (
        ("Z=7.0 mm", segs_mid),
        ("Z=14.6 mm", segs_accent),
        ("Z=18.0 mm", segs_base),
        ("Z=21.5 mm", segs_top),
    ):
        if len(segs) == 0:
            report.errors.append(f"merry-christmas slice at {label} produced no geometry.")
            return

    mid_x, mid_y = _segments_extents_xy(segs_mid)
    base_x, base_y = _segments_extents_xy(segs_base)
    top_x, top_y = _segments_extents_xy(segs_top)

    if abs(mid_x - 122.0) > 0.5 or abs(mid_y - 48.0) > 0.5:
        report.errors.append(
            f"merry-christmas Z=7.0 mm span mismatch: {mid_x:.2f} x {mid_y:.2f} mm "
            "(expected 122.0 x 48.0 +/- 0.5 mm)."
        )
    if abs(base_x - 122.0) > 0.5 or abs(base_y - 7.0) > 0.5:
        report.errors.append(
            f"merry-christmas pedestal ledge at Z=18.0 mm mismatch: {base_x:.2f} x {base_y:.2f} mm "
            "(expected 122.0 x 7.0 +/- 0.5 mm)."
        )
    if not (top_x < base_x - 0.5 and top_y < base_y - 0.5 and top_y > 3.0):
        report.errors.append(
            f"merry-christmas chamfered pedestal top at Z=21.5 mm ({top_x:.2f} x {top_y:.2f} mm) "
            f"did not taper inward from Z=18.0 mm ({base_x:.2f} x {base_y:.2f} mm)."
        )
    if not report.errors:
        report.feature_notes.append(
            f"merry-christmas stepped relief verified (Z=7: {mid_x:.1f}x{mid_y:.1f} mm, "
            f"pedestal Z=18: {base_x:.1f}x{base_y:.1f} mm, top chamfer Z=21.5: {top_x:.1f}x{top_y:.1f} mm)"
        )


def _probe_leg_u_frame_gap(leg_mesh: trimesh.Trimesh) -> tuple[float | None, list[str]]:
    """Measure the outer leg U-frame inner opening along X at Z = 2.0 mm."""
    errors: list[str] = []
    leg_loops = sv.slice_mesh_z_loops(leg_mesh, 2.0)
    if len(leg_loops) != 1:
        errors.append(
            f"phone-stand leg U-frame slice at Z=2.0 mm expected 1 loop, found {len(leg_loops)}."
        )
        return None, errors

    y_mid = 0.5 * (float(leg_mesh.bounds[0][1]) + float(leg_mesh.bounds[1][1]))
    segs = sv.slice_mesh_z_segments(leg_mesh, 2.0)
    y0 = segs[:, 0, 1] - y_mid
    y1 = segs[:, 1, 1] - y_mid
    crosses = (y0 <= 0.0) != (y1 <= 0.0)
    t = y0[crosses] / (y0[crosses] - y1[crosses])
    xs_at_mid = sorted(
        float(x) for x in (segs[crosses, 0, 0] + t * (segs[crosses, 1, 0] - segs[crosses, 0, 0]))
    )
    if len(xs_at_mid) != 4:
        errors.append(
            f"phone-stand leg U-frame expected 4 X crossings at mid-arm Y, found {len(xs_at_mid)}."
        )
        return None, errors

    inner_gap = xs_at_mid[2] - xs_at_mid[1]
    if abs(inner_gap - 47.0) > 0.15:
        errors.append(
            f"phone-stand leg inner gap mismatch: got {inner_gap:.2f} mm (expected 47.00 +/- 0.15 mm)."
        )
    return inner_gap, errors


def _check_phone_stand_bolt_mesh(
    bolt_mesh: trimesh.Trimesh,
    report: sv.StlValidationReport,
) -> sv.ThreadProbeResult | None:
    """Verify phone stand bolt full length and helical M8x2.0 external thread."""
    bolt_zmax = float(bolt_mesh.bounds[1][2])
    if abs(bolt_zmax - 80.5) > 0.15:
        report.errors.append(
            f"phone-stand bolt Z max mismatch: got {bolt_zmax:.2f} mm (expected 80.50 +/- 0.15 mm)."
        )

    probe, errs, note = sv.evaluate_thread_check(
        bolt_mesh,
        label="phone-stand bolt",
        mode="outer",
        z_min=67.5,
        z_max=79.0,
        min_depth_mm=0.70,
        expected_pitch_mm=2.0,
        pitch_tol_mm=0.15,
        min_peaks=5,
        require_helical=True,
        expected_handedness="right",
    )
    report.errors.extend(errs)
    if note:
        report.feature_notes.append(note)
    return probe


def _check_phone_stand_nut_mesh(
    nut_mesh: trimesh.Trimesh,
    report: sv.StlValidationReport,
) -> sv.ThreadProbeResult | None:
    """Verify phone stand nut thickness and helical M8x2.0 internal thread."""
    nut_h = float(nut_mesh.extents[2])
    if abs(nut_h - 7.5) > 0.15:
        report.errors.append(
            f"phone-stand nut height mismatch: got {nut_h:.2f} mm (expected 7.50 +/- 0.15 mm)."
        )

    probe, errs, note = sv.evaluate_thread_check(
        nut_mesh,
        label="phone-stand nut",
        mode="inner",
        z_min=0.5,
        z_max=7.0,
        min_depth_mm=0.70,
        expected_pitch_mm=2.0,
        pitch_tol_mm=0.15,
        min_peaks=3,
        require_helical=True,
        expected_handedness="right",
    )
    report.errors.extend(errs)
    if note:
        report.feature_notes.append(note)
    return probe


def _check_phone_stand_bolt_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    _check_phone_stand_bolt_mesh(full_mesh, report)


def _check_phone_stand_nut_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    _check_phone_stand_nut_mesh(full_mesh, report)


def _check_phone_stand_leg_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    inner_gap, errs = _probe_leg_u_frame_gap(full_mesh)
    report.errors.extend(errs)
    if inner_gap is not None and not errs:
        report.feature_notes.append(f"phone-stand leg U-frame inner gap={inner_gap:.2f} mm")


def _check_phone_stand_cradle_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    cradle_w = float(full_mesh.extents[2])
    if abs(cradle_w - 46.0) > 0.15:
        report.errors.append(
            f"phone-stand cradle width mismatch: got {cradle_w:.2f} mm (expected 46.00 +/- 0.15 mm)."
        )
    else:
        report.feature_notes.append(f"phone-stand cradle width={cradle_w:.2f} mm")


def _check_phone_stand_plate_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify all 4 phone stand components, helical bolt/nut threads, and mating clearances."""
    if len(comps) != 4:
        return

    by_z = sorted(comps, key=lambda c: float(c.extents[2]))
    nut_mesh, leg_mesh, cradle_mesh, bolt_mesh = by_z

    bolt_probe = _check_phone_stand_bolt_mesh(bolt_mesh, report)
    nut_probe = _check_phone_stand_nut_mesh(nut_mesh, report)

    if bolt_probe is not None and nut_probe is not None:
        crest_clr = nut_probe.max_radius_mm - bolt_probe.max_radius_mm
        root_clr = nut_probe.min_radius_mm - bolt_probe.min_radius_mm
        tooth_overlap = bolt_probe.max_radius_mm - nut_probe.min_radius_mm
        if not (0.20 <= crest_clr <= 0.55) or not (0.20 <= root_clr <= 0.55):
            report.errors.append(
                f"phone-stand bolt/nut radial clearance out of range: "
                f"crest={crest_clr:.3f} mm, root={root_clr:.3f} mm (expected 0.20..0.55 mm)."
            )
        if tooth_overlap < 0.40:
            report.errors.append(
                f"phone-stand bolt/nut radial tooth overlap too small: {tooth_overlap:.3f} mm "
                "(expected >= 0.40 mm)."
            )
        if (0.20 <= crest_clr <= 0.55) and (0.20 <= root_clr <= 0.55) and tooth_overlap >= 0.40:
            report.feature_notes.append(
                f"bolt/nut mating: crest_clr={crest_clr:.2f} mm, root_clr={root_clr:.2f} mm, "
                f"tooth_overlap={tooth_overlap:.2f} mm"
            )

    inner_gap, leg_errs = _probe_leg_u_frame_gap(leg_mesh)
    report.errors.extend(leg_errs)
    cradle_w = float(cradle_mesh.extents[2])
    if abs(cradle_w - 46.0) > 0.15:
        report.errors.append(
            f"phone-stand cradle width mismatch: got {cradle_w:.2f} mm (expected 46.00 +/- 0.15 mm)."
        )
    if inner_gap is not None:
        hinge_gap = inner_gap - cradle_w
        if hinge_gap < 0.8:
            report.errors.append(
                f"phone-stand cradle-to-leg hinge clearance too tight: {hinge_gap:.2f} mm "
                "(expected >= 0.80 mm)."
            )
        else:
            report.feature_notes.append(
                f"leg U-frame gap={inner_gap:.2f} mm vs cradle width={cradle_w:.2f} mm "
                f"(clearance {hinge_gap:.2f} mm)"
            )


def _check_core2_blue_head_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify V3 Blue Helmet stepped bezel window, enclosed side-window rails, and open cutouts."""
    bezel_loops = sv.slice_mesh_z_loops(full_mesh, 1.5)
    if len(bezel_loops) != 2:
        report.errors.append(
            f"core2-companion-blue-head front bezel slice at Z=1.5 mm expected 2 loops "
            f"(outer helmet front + 50.8 mm visual bezel lip), found {len(bezel_loops)}."
        )
    else:
        spans = sorted(_loop_extents_xy(lp) for lp in bezel_loops)
        (in_x, in_y), (out_x, out_y) = spans[0], spans[1]
        if abs(in_x - 50.8) > 0.30 or abs(in_y - 50.8) > 0.30:
            report.errors.append(
                f"core2-companion-blue-head bezel window mismatch at Z=1.5 mm: "
                f"{in_x:.2f} x {in_y:.2f} mm (expected 50.80 x 50.80 +/- 0.30 mm)."
            )
        if not (64.5 <= out_x <= 68.2 and 64.5 <= out_y <= 68.2):
            report.errors.append(
                f"core2-companion-blue-head rounded front frame mismatch at Z=1.5 mm: "
                f"{out_x:.2f} x {out_y:.2f} mm (expected 64.5..68.2 mm)."
            )

    # At Z_print = 10.0 mm (Z_dev = 16.45 mm), side windows & bottom bay are open while forehead bridges
    mid_loops = sv.slice_mesh_z_loops(full_mesh, 10.0)
    if len(mid_loops) != 3:
        report.errors.append(
            f"core2-companion-blue-head mid-shell slice at Z=10.0 mm expected 3 loops "
            f"(top forehead arch + 2 bottom cheeks), found {len(mid_loops)}."
        )

    # At Z_print = 20.0 mm (Z_dev = 6.45 mm), top-rear Port B/C, side windows, and bottom bay are open
    rear_loops = sv.slice_mesh_z_loops(full_mesh, 20.0)
    if len(rear_loops) != 4:
        report.errors.append(
            f"core2-companion-blue-head rear slice at Z=20.0 mm expected 4 corner cheek loops "
            f"(open sides, top-rear Port B/C cutout, and open bottom bay), found {len(rear_loops)}."
        )

    # At Z_print = 24.5 mm (Z_dev = 1.95 mm), enclosed side-window rear rails connect top & bottom corners
    rail_loops = sv.slice_mesh_z_loops(full_mesh, 24.5)
    if len(rail_loops) != 2:
        report.errors.append(
            f"core2-companion-blue-head rear-rail slice at Z=24.5 mm expected 2 continuous side-rail loops, "
            f"found {len(rail_loops)}."
        )

    if not report.errors:
        report.feature_notes.append(
            "core2-companion-blue-head V3 pillowy helmet bezel (50.8/51.8 mm stepped), "
            "enclosed side-window rails, and open top-rear/bottom cutouts verified"
        )


def _check_core2_white_base_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify V3 White Complete Body solid front/sides, open underside cavity, rear bridge, and collar stops."""
    # At Z = 3.0 mm, front/left/right perimeter + rear foot flanks form 1 C-loop opening through low rear arch
    low_loops = sv.slice_mesh_z_loops(full_mesh, 3.0)
    if len(low_loops) != 1:
        report.errors.append(
            f"core2-companion-white-base foot slice at Z=3.0 mm expected 1 loop "
            f"(solid front/sides with low rear service arch), found {len(low_loops)}."
        )

    # At Z = 12.0 mm (above the 9 mm low rear arch), the upper rear wall bridges cleanly -> 2 concentric loops
    # (outer solid trapezoid body + inner 39.6 mm wide service cavity for microSD / Reset / Mic)
    mid_loops = sv.slice_mesh_z_loops(full_mesh, 12.0)
    if len(mid_loops) != 2:
        report.errors.append(
            f"core2-companion-white-base mid-body slice at Z=12.0 mm expected 2 concentric loops "
            f"(complete outer shell + inner underside service cavity), found {len(mid_loops)}."
        )
    else:
        spans = sorted(_loop_extents_xy(lp) for lp in mid_loops)
        (in_x, in_y), (out_x, out_y) = spans[0], spans[1]
        if abs(in_x - 39.6) > 0.30 or in_y < 22.0:
            report.errors.append(
                f"core2-companion-white-base inner service cavity at Z=12.0 mm mismatch: "
                f"{in_x:.2f} x {in_y:.2f} mm (expected 39.60 +/- 0.30 mm wide, >= 22 mm deep)."
            )
        if not (50.0 <= out_x <= 55.0):
            report.errors.append(
                f"core2-companion-white-base mid-body outer width at Z=12.0 mm out of range: "
                f"{out_x:.2f} mm (expected 50.0..55.0 mm under 68 mm helmet)."
            )
        if not report.errors:
            report.feature_notes.append(
                f"core2-companion-white-base V3 solid trapezoid shell (mid-width={out_x:.1f} mm) + "
                f"{in_x:.1f} x {in_y:.1f} mm underside service cavity verified"
            )

    stop_loops = sv.slice_mesh_z_loops(full_mesh, 24.5)
    if len(stop_loops) != 2:
        report.errors.append(
            f"core2-companion-white-base rear collar stop slice at Z=24.5 mm expected 2 collar stops, "
            f"found {len(stop_loops)}."
        )


def _check_core2_assembly_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify 2-component assembled Core2 Companion pose (White Base on Z=0, Blue Helmet seated above)."""
    if len(comps) != 2:
        return
    by_zmin = sorted(comps, key=lambda c: float(c.bounds[0][2]))
    base_comp, head_comp = by_zmin
    if abs(float(base_comp.bounds[0][2])) > 0.05:
        report.errors.append(
            f"core2-companion-assembly base does not rest on Z=0 (z_min={base_comp.bounds[0][2]:.3f} mm)."
        )
    if not (16.0 <= float(head_comp.bounds[0][2]) <= 18.5):
        report.errors.append(
            f"core2-companion-assembly blue head z_min out of expected range: "
            f"{head_comp.bounds[0][2]:.2f} mm (expected 16.0..18.5 mm)."
        )
    if not (86.5 <= float(head_comp.bounds[1][2]) <= 89.5):
        report.errors.append(
            f"core2-companion-assembly overall height mismatch: "
            f"{head_comp.bounds[1][2]:.2f} mm (expected 86.5..89.5 mm)."
        )
    if not report.errors:
        report.feature_notes.append(
            f"core2-companion-assembly 2-part pose verified (base z_min={base_comp.bounds[0][2]:.2f} mm, "
            f"head Z=[{head_comp.bounds[0][2]:.2f}, {head_comp.bounds[1][2]:.2f}] mm)"
        )


def _check_nest_ball_black_plate_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify Black Plate 2 parts: Front Button Bezel and Black Equator Core."""
    if len(comps) != 2:
        return
    by_z = sorted(comps, key=lambda c: float(c.extents[2]))
    bezel, core = by_z

    if abs(float(bezel.extents[0]) - 20.0) > 0.35 or abs(float(bezel.extents[1]) - 20.0) > 0.35:
        report.errors.append(
            f"nest-ball-black-plate bezel diameter mismatch: {bezel.extents[0]:.2f} x {bezel.extents[1]:.2f} mm "
            "(expected 20.00 +/- 0.35 mm)."
        )
    if abs(float(core.extents[0]) - 73.60) > 0.35 or abs(float(core.extents[2]) - 36.20) > 0.30:
        report.errors.append(
            f"nest-ball-black-plate equator core size mismatch: {core.extents[0]:.2f} x {core.extents[2]:.2f} mm "
            "(expected width 73.60 +/- 0.35 mm, height 36.20 +/- 0.30 mm)."
        )
    # Hollow cone check on Equator Core at Z = 18.0 mm (must have 2 concentric loops)
    cone_loops = sv.slice_mesh_z_loops(core, 18.0)
    if len(cone_loops) != 2:
        report.errors.append(
            f"nest-ball-black-plate equator core cone slice at Z=18.0 mm expected 2 loops, found {len(cone_loops)}."
        )
    if not report.errors:
        report.feature_notes.append(
            f"nest-ball-black-plate 2 parts verified (bezel={bezel.extents[0]:.1f} mm, "
            f"core={core.extents[0]:.1f}x{core.extents[2]:.1f} mm)"
        )


def _check_nest_ball_white_plate_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify White Plate 2 parts: Quarter-Turn Center Button and Hollow Bottom Dome."""
    if len(comps) != 2:
        return
    by_z = sorted(comps, key=lambda c: float(c.extents[2]))
    btn, dome = by_z

    if abs(float(btn.extents[0]) - 12.60) > 0.30 or abs(float(btn.extents[2]) - 11.70) > 0.35:
        report.errors.append(
            f"nest-ball-white-plate button dimensions mismatch: {btn.extents[0]:.2f} x {btn.extents[2]:.2f} mm "
            "(expected 12.60 x 11.70 +/- 0.35 mm)."
        )
    if abs(float(dome.extents[0]) - 75.78) > 0.35 or abs(float(dome.extents[2]) - 31.10) > 0.30:
        report.errors.append(
            f"nest-ball-white-plate bottom dome size mismatch: {dome.extents[0]:.2f} x {dome.extents[2]:.2f} mm "
            "(expected 75.78 x 31.10 +/- 0.35 mm)."
        )
    mid_loops = sv.slice_mesh_z_loops(dome, 15.0)
    if len(mid_loops) != 2:
        report.errors.append(
            f"nest-ball-white-plate bottom dome cavity slice at Z=15.0 mm expected 2 loops, found {len(mid_loops)}."
        )
    floor_loops = sv.slice_mesh_z_loops(dome, 30.0)
    if len(floor_loops) != 1:
        report.errors.append(
            f"nest-ball-white-plate bottom dome solid floor slice at Z=30.0 mm expected 1 loop, found {len(floor_loops)}."
        )
    if not report.errors:
        report.feature_notes.append(
            f"nest-ball-white-plate verified (dome={dome.extents[0]:.2f}x{dome.extents[2]:.2f} mm hollow + "
            f"solid pad, button={btn.extents[0]:.2f}x{btn.extents[2]:.2f} mm)"
        )


def _check_nest_ball_green_plate_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify Green Plate 4 parts: Green-1, Green-2, Thick-Sealed Green-3 Crown, and Dual-Wedge Coupler."""
    if len(comps) != 4:
        return
    by_x = sorted(comps, key=lambda c: float(c.extents[0]))
    crown, coupler, g2, g1 = by_x

    for label, comp, exp_d, exp_h in (
        ("green_3_crown", crown, 55.14, 11.80),
        ("green_opener_coupler", coupler, 60.77, 12.00),
        ("green_2_band", g2, 69.62, 6.00),
        ("green_1_rim", g1, 75.78, 6.70),
    ):
        if abs(float(comp.extents[0]) - exp_d) > 0.70 or abs(float(comp.extents[2]) - exp_h) > 0.30:
            report.errors.append(
                f"nest-ball-green-plate {label} mismatch: {comp.extents[0]:.2f} x {comp.extents[2]:.2f} mm "
                f"(expected {exp_d:.2f} x {exp_h:.2f} mm)."
            )
    # Green-1 and Green-2 are open stacking rings (2 concentric loops at Z=3.0 mm)
    for label, comp in (("green_1", g1), ("green_2", g2)):
        loops = sv.slice_mesh_z_loops(comp, 3.0)
        if len(loops) != 2:
            report.errors.append(
                f"nest-ball-green-plate {label} slice at Z=3.0 mm expected 2 loops, found {len(loops)}."
            )
    # Bottom coupler bayonet slice at Z = 1.4 mm (2 loops: inner bore + outer lugged perimeter)
    cpl_loops = sv.slice_mesh_z_loops(coupler, 1.4)
    if len(cpl_loops) != 2:
        report.errors.append(
            f"nest-ball-green-plate opener coupler lug slice at Z=1.4 mm expected 2 loops, found {len(cpl_loops)}."
        )
    # Green-3 Crown Cap must be solid/closed above its Z=6.25 mm internal ceiling (>= 2.6 mm dome thickness!)
    for z_probe in (6.6, 8.5, 10.8):
        top_loops = sv.slice_mesh_z_loops(crown, z_probe)
        if len(top_loops) != 1:
            report.errors.append(
                f"nest-ball-green-plate crown cap slice at Z={z_probe:.1f} mm expected 1 solid loop "
                f"(sealed crown >= 2.6 mm thick), found {len(top_loops)}."
            )
    if not report.errors:
        report.feature_notes.append(
            f"nest-ball-green-plate 4 parts verified (g1={g1.extents[0]:.1f}, g2={g2.extents[0]:.1f}, "
            f"thick-sealed crown={crown.extents[0]:.1f}x{crown.extents[2]:.1f} mm, "
            f"dual-wedge coupler={coupler.extents[0]:.1f}x{coupler.extents[2]:.1f} mm)"
        )


def _check_nest_ball_green_upgrade_reprint_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify combined 2-part upgrade reprint plate (Thick-Sealed Green-3 Crown + Dual-Wedge Coupler)."""
    if len(comps) != 2:
        return
    by_x = sorted(comps, key=lambda c: float(c.extents[0]))
    crown, coupler = by_x

    if abs(float(crown.extents[0]) - 55.14) > 0.40 or abs(float(crown.extents[2]) - 11.80) > 0.30:
        report.errors.append(
            f"nest-ball-green-upgrade-reprint crown mismatch: {crown.extents[0]:.2f} x {crown.extents[2]:.2f} mm "
            "(expected 55.14 x 11.80 mm)."
        )
    if abs(float(coupler.extents[2]) - 12.00) > 0.30:
        report.errors.append(
            f"nest-ball-green-upgrade-reprint coupler height mismatch: {coupler.extents[2]:.2f} mm (expected 12.00 mm)."
        )
    for z_probe in (6.6, 8.5, 10.8):
        top_loops = sv.slice_mesh_z_loops(crown, z_probe)
        if len(top_loops) != 1:
            report.errors.append(
                f"nest-ball-green-upgrade-reprint crown slice at Z={z_probe:.1f} mm expected 1 solid loop, "
                f"found {len(top_loops)}."
            )
    cpl_loops = sv.slice_mesh_z_loops(coupler, 1.4)
    if len(cpl_loops) != 2:
        report.errors.append(
            f"nest-ball-green-upgrade-reprint coupler lug slice at Z=1.4 mm expected 2 loops, found {len(cpl_loops)}."
        )
    if not report.errors:
        report.feature_notes.append(
            f"nest-ball-green-upgrade-reprint verified (thick-sealed crown={crown.extents[0]:.1f}x{crown.extents[2]:.1f} mm, "
            f"dual-wedge coupler={coupler.extents[0]:.1f}x{coupler.extents[2]:.1f} mm)"
        )


def _check_nest_ball_yellow_plate_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify Yellow Plate 2 Nest Ball stripe rings (Yellow-1 & Yellow-2)."""
    if len(comps) != 2:
        return
    by_x = sorted(comps, key=lambda c: float(c.extents[0]))
    y2, y1 = by_x

    for label, comp, exp_d, exp_h in (
        ("yellow_2_stripe", y2, 63.84, 6.20),
        ("yellow_1_stripe", y1, 73.52, 6.20),
    ):
        if abs(float(comp.extents[0]) - exp_d) > 0.40 or abs(float(comp.extents[2]) - exp_h) > 0.30:
            report.errors.append(
                f"nest-ball-yellow-plate {label} mismatch: {comp.extents[0]:.2f} x {comp.extents[2]:.2f} mm "
                f"(expected {exp_d:.2f} x {exp_h:.2f} mm)."
            )
        loops = sv.slice_mesh_z_loops(comp, 3.0)
        if len(loops) != 2:
            report.errors.append(
                f"nest-ball-yellow-plate {label} slice at Z=3.0 mm expected 2 concentric loops, found {len(loops)}."
            )
    if not report.errors:
        report.feature_notes.append(
            f"nest-ball-yellow-plate 2 Nest stripe rings verified (y1={y1.extents[0]:.1f} mm, y2={y2.extents[0]:.1f} mm)"
        )


def _check_nest_ball_assembly_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify 10-part assembled 3-inch Nest Ball rests on Z=0 and spans full closed height."""
    if len(comps) != 10:
        return
    z_min = min(float(c.bounds[0][2]) for c in comps)
    z_max = max(float(c.bounds[1][2]) for c in comps)
    if abs(z_min) > 0.05:
        report.errors.append(
            f"nest-ball-assembly bottom dome does not rest on Z=0 (z_min={z_min:.3f} mm)."
        )
    if not (73.0 <= z_max <= 74.0):
        report.errors.append(
            f"nest-ball-assembly total height out of range: z_max={z_max:.2f} mm (expected 73.0..74.0 mm)."
        )
    if not report.errors:
        report.feature_notes.append(
            f"nest-ball-assembly 10-part 3-inch Nest Ball pose verified (Z=[{z_min:.2f}, {z_max:.2f}] mm)"
        )


def _check_esp32_case_bottom_mesh(
    bottom_mesh: trimesh.Trimesh,
    report: sv.StlValidationReport,
) -> None:
    """Verify ESP32 Bottom Tray solid floor, PCB support rails, 4 snap catch windows, and USB U-notch."""
    floor_loops = sv.slice_mesh_z_loops(bottom_mesh, 1.5)
    if len(floor_loops) != 1:
        report.errors.append(
            f"esp32-case-bottom floor slice at Z=1.5 mm expected 1 loop, found {len(floor_loops)}."
        )

    chamber_loops = sv.slice_mesh_z_loops(bottom_mesh, 4.0)
    if len(chamber_loops) != 4:
        report.errors.append(
            f"esp32-case-bottom pin-chamber slice at Z=4.0 mm expected 4 loops "
            f"(outer wall, inner cavity, and 2 central PCB support rails), found {len(chamber_loops)}."
        )

    window_loops = sv.slice_mesh_z_loops(bottom_mesh, 6.5)
    if len(window_loops) != 6:
        report.errors.append(
            f"esp32-case-bottom snap-window slice at Z=6.5 mm expected 6 loops "
            f"(4 side-wall segments split by 4 snap catch windows + 2 support rails), found {len(window_loops)}."
        )

    usb_loops = sv.slice_mesh_z_loops(bottom_mesh, 12.5)
    if len(usb_loops) != 1:
        report.errors.append(
            f"esp32-case-bottom Micro-USB U-notch slice at Z=12.5 mm expected 1 open C-loop, "
            f"found {len(usb_loops)}."
        )

    if not report.errors:
        report.feature_notes.append(
            "esp32-case-bottom verified (2.0 mm floor, 2 PCB support rails, 4 snap catch windows, USB U-notch)"
        )


def _check_esp32_case_top_mesh(
    top_mesh: trimesh.Trimesh,
    report: sv.StlValidationReport,
) -> None:
    """Verify ESP32 Top Lid button gaps, USB upper relief, LED/vent cutouts, 4 snap arms, and outward snap barbs."""
    roof_loops = sv.slice_mesh_z_loops(top_mesh, 0.5)
    if len(roof_loops) != 8:
        report.errors.append(
            f"esp32-case-top roof slice at Z=0.5 mm expected 8 loops "
            f"(outer roof + EN & Boot button gaps + red LED window + 4 vent slots), found {len(roof_loops)}."
        )

    # At Z_print = 1.5 mm (Z_world = 18.3 mm), the Micro-USB upper relief bay notches the -X front lip inward to X=-28.4
    relief_segs = sv.slice_mesh_z_segments(top_mesh, 1.5)
    if len(relief_segs) == 0:
        report.errors.append("esp32-case-top USB relief slice at Z=1.5 mm produced no geometry.")
    else:
        y_mid = 0.5 * (float(top_mesh.bounds[0][1]) + float(top_mesh.bounds[1][1]))
        y0 = relief_segs[:, 0, 1] - y_mid
        y1 = relief_segs[:, 1, 1] - y_mid
        crosses = (y0 <= 0.0) != (y1 <= 0.0)
        t = y0[crosses] / (y0[crosses] - y1[crosses])
        xs_mid = sorted(
            float(x)
            for x in (
                relief_segs[crosses, 0, 0]
                + t * (relief_segs[crosses, 1, 0] - relief_segs[crosses, 0, 0])
            )
        )
        if not xs_mid or xs_mid[0] < -29.0:
            report.errors.append(
                f"esp32-case-top Micro-USB upper relief bay missing at Z=1.5 mm "
                f"(front centerline X={xs_mid[0] if xs_mid else 'none'}, expected >= -28.6 mm)."
            )

    arm_loops = sv.slice_mesh_z_loops(top_mesh, 9.0)
    if len(arm_loops) != 4:
        report.errors.append(
            f"esp32-case-top snap-arm slice at Z=9.0 mm expected 4 cantilever loops, found {len(arm_loops)}."
        )
    else:
        arm_y_span = max(float(lp[:, 1].max()) for lp in arm_loops) - min(
            float(lp[:, 1].min()) for lp in arm_loops
        )
        if abs(arm_y_span - 32.90) > 0.30:
            report.errors.append(
                f"esp32-case-top snap-arm outer Y span at Z=9.0 mm mismatch: "
                f"{arm_y_span:.2f} mm (expected 32.90 +/- 0.30 mm)."
            )

    barb_loops = sv.slice_mesh_z_loops(top_mesh, 13.1)
    if len(barb_loops) != 4:
        report.errors.append(
            f"esp32-case-top snap-barb slice at Z=13.1 mm expected 4 barb loops, found {len(barb_loops)}."
        )
    else:
        barb_y_span = max(float(lp[:, 1].max()) for lp in barb_loops) - min(
            float(lp[:, 1].min()) for lp in barb_loops
        )
        if abs(barb_y_span - 34.50) > 0.30:
            report.errors.append(
                f"esp32-case-top snap-barb outer Y span at Z=13.1 mm mismatch: "
                f"{barb_y_span:.2f} mm (expected 34.50 +/- 0.30 mm proving 0.80 mm barbs)."
            )

    if not report.errors:
        report.feature_notes.append(
            "esp32-case-top verified (beveled EN & Boot button gaps, USB upper relief bay, LED window, 4 vent slots, 4 barbed snap arms)"
        )


def _check_esp32_case_bottom_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    _check_esp32_case_bottom_mesh(full_mesh, report)


def _check_esp32_case_top_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    _check_esp32_case_top_mesh(full_mesh, report)


def _check_esp32_case_plate_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify combined 2-part single-plate ESP32 case layout (Top Lid + Bottom Tray on Z = 0)."""
    if len(comps) != 2:
        return
    by_z = sorted(comps, key=lambda c: float(c.extents[2]))
    top_comp, bottom_comp = by_z
    _check_esp32_case_bottom_mesh(bottom_comp, report)
    _check_esp32_case_top_mesh(top_comp, report)


def _check_esp32_case_assembly_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify 2-part closed ESP32 snap-fit case pose (Bottom Tray on Z=0, Top Lid snapped at Z=5.4..19.6)."""
    if len(comps) != 2:
        return
    by_zmin = sorted(comps, key=lambda c: float(c.bounds[0][2]))
    bottom_comp, top_comp = by_zmin
    if abs(float(bottom_comp.bounds[0][2])) > 0.05:
        report.errors.append(
            f"esp32-case-assembly bottom tray does not rest on Z=0 (z_min={bottom_comp.bounds[0][2]:.3f} mm)."
        )
    if not (5.20 <= float(top_comp.bounds[0][2]) <= 5.60):
        report.errors.append(
            f"esp32-case-assembly top lid snap-arm z_min out of range: "
            f"{top_comp.bounds[0][2]:.2f} mm (expected 5.20..5.60 mm)."
        )
    if not (19.60 <= float(top_comp.bounds[1][2]) <= 20.00):
        report.errors.append(
            f"esp32-case-assembly total closed height mismatch: "
            f"{top_comp.bounds[1][2]:.2f} mm (expected 19.60..20.00 mm)."
        )
    if not report.errors:
        report.feature_notes.append(
            f"esp32-case-assembly 2-part closed snap-fit pose verified "
            f"(bottom z_min={bottom_comp.bounds[0][2]:.2f} mm, lid Z=[{top_comp.bounds[0][2]:.2f}, {top_comp.bounds[1][2]:.2f}] mm)"
        )


PROFILES: dict[str, ModelCheckProfile] = {
    "storage-bin": ModelCheckProfile(
        name="storage-bin",
        expected_components=1,
        expected_extents_mm=(140.0, 100.0, 90.0),
        extents_tol_mm=0.20,
        check_features=_check_storage_bin_features,
    ),
    "merry-christmas": ModelCheckProfile(
        name="merry-christmas",
        expected_components=1,
        expected_extents_mm=(122.0, 48.0, 22.0),
        extents_tol_mm=0.25,
        check_features=_check_merry_christmas_features,
    ),
    "phone-stand": ModelCheckProfile(
        name="phone-stand",
        expected_components=4,
        expected_extents_mm=(131.62, 96.49, 80.50),
        extents_tol_mm=0.30,
        check_features=_check_phone_stand_plate_features,
    ),
    "phone-stand-bolt": ModelCheckProfile(
        name="phone-stand-bolt",
        expected_components=1,
        expected_extents_mm=(15.82, 15.82, 80.50),
        extents_tol_mm=0.25,
        check_features=_check_phone_stand_bolt_features,
    ),
    "phone-stand-nut": ModelCheckProfile(
        name="phone-stand-nut",
        expected_components=1,
        expected_extents_mm=(15.82, 15.82, 7.50),
        extents_tol_mm=0.25,
        check_features=_check_phone_stand_nut_features,
    ),
    "phone-stand-leg": ModelCheckProfile(
        name="phone-stand-leg",
        expected_components=1,
        expected_extents_mm=(63.00, 96.49, 15.00),
        extents_tol_mm=0.25,
        check_features=_check_phone_stand_leg_features,
    ),
    "phone-stand-cradle": ModelCheckProfile(
        name="phone-stand-cradle",
        expected_components=1,
        expected_extents_mm=(36.80, 88.50, 46.00),
        extents_tol_mm=0.25,
        check_features=_check_phone_stand_cradle_features,
    ),
    "core2-companion-blue-head": ModelCheckProfile(
        name="core2-companion-blue-head",
        expected_components=1,
        expected_extents_mm=(68.00, 67.96, 26.80),
        extents_tol_mm=0.30,
        check_features=_check_core2_blue_head_features,
    ),
    "core2-companion-white-base": ModelCheckProfile(
        name="core2-companion-white-base",
        expected_components=1,
        expected_extents_mm=(58.00, 44.30, 26.53),
        extents_tol_mm=0.30,
        check_features=_check_core2_white_base_features,
    ),
    "core2-companion-assembly": ModelCheckProfile(
        name="core2-companion-assembly",
        expected_components=2,
        expected_extents_mm=(68.00, 44.30, 87.90),
        extents_tol_mm=0.40,
        check_features=_check_core2_assembly_features,
        require_all_components_on_bed=False,
    ),
    "nest-ball-black-plate": ModelCheckProfile(
        name="nest-ball-black-plate",
        expected_components=2,
        expected_extents_mm=(104.80, 72.40, 36.20),
        extents_tol_mm=0.40,
        check_features=_check_nest_ball_black_plate_features,
    ),
    "nest-ball-white-plate": ModelCheckProfile(
        name="nest-ball-white-plate",
        expected_components=2,
        expected_extents_mm=(98.19, 75.78, 31.10),
        extents_tol_mm=0.40,
        check_features=_check_nest_ball_white_plate_features,
    ),
    "nest-ball-green-plate": ModelCheckProfile(
        name="nest-ball-green-plate",
        expected_components=4,
        expected_extents_mm=(156.69, 146.86, 12.00),
        extents_tol_mm=0.50,
        check_features=_check_nest_ball_green_plate_features,
    ),
    "nest-ball-yellow-plate": ModelCheckProfile(
        name="nest-ball-yellow-plate",
        expected_components=2,
        expected_extents_mm=(148.69, 73.53, 6.20),
        extents_tol_mm=0.40,
        check_features=_check_nest_ball_yellow_plate_features,
    ),
    "nest-ball-green-upgrade-reprint": ModelCheckProfile(
        name="nest-ball-green-upgrade-reprint",
        expected_components=2,
        expected_extents_mm=(128.00, 62.00, 12.00),
        extents_tol_mm=3.00,
        check_features=_check_nest_ball_green_upgrade_reprint_features,
    ),
    "nest-ball-assembly": ModelCheckProfile(
        name="nest-ball-assembly",
        expected_components=10,
        expected_extents_mm=(75.78, 78.49, 73.50),
        extents_tol_mm=0.45,
        check_features=_check_nest_ball_assembly_features,
        require_all_components_on_bed=False,
    ),
    "esp32-case-bottom": ModelCheckProfile(
        name="esp32-case-bottom",
        expected_components=1,
        expected_extents_mm=(62.00, 37.40, 15.40),
        extents_tol_mm=0.25,
        check_features=_check_esp32_case_bottom_features,
    ),
    "esp32-case-top": ModelCheckProfile(
        name="esp32-case-top",
        expected_components=1,
        expected_extents_mm=(62.00, 37.40, 14.40),
        extents_tol_mm=0.25,
        check_features=_check_esp32_case_top_features,
    ),
    "esp32-case-plate": ModelCheckProfile(
        name="esp32-case-plate",
        expected_components=2,
        expected_extents_mm=(62.00, 84.80, 15.40),
        extents_tol_mm=0.30,
        check_features=_check_esp32_case_plate_features,
    ),
    "esp32-case-assembly": ModelCheckProfile(
        name="esp32-case-assembly",
        expected_components=2,
        expected_extents_mm=(62.00, 37.40, 19.80),
        extents_tol_mm=0.30,
        check_features=_check_esp32_case_assembly_features,
        require_all_components_on_bed=False,
    ),
}

FILENAME_TO_PROFILE: dict[str, str] = {
    "storage_bin.stl": "storage-bin",
    "merry_christmas.stl": "merry-christmas",
    "phone_stand.stl": "phone-stand",
    "phone_stand_bolt.stl": "phone-stand-bolt",
    "phone_stand_nut.stl": "phone-stand-nut",
    "phone_stand_leg.stl": "phone-stand-leg",
    "phone_stand_cradle.stl": "phone-stand-cradle",
    "core2_companion_blue_head.stl": "core2-companion-blue-head",
    "core2_companion_white_base.stl": "core2-companion-white-base",
    "core2_companion_assembly.stl": "core2-companion-assembly",
    "nest_ball_black_plate.stl": "nest-ball-black-plate",
    "nest_ball_white_plate.stl": "nest-ball-white-plate",
    "nest_ball_green_plate.stl": "nest-ball-green-plate",
    "nest_ball_yellow_plate.stl": "nest-ball-yellow-plate",
    "nest_ball_green_upgrade_reprint.stl": "nest-ball-green-upgrade-reprint",
    "nest_ball_assembly.stl": "nest-ball-assembly",
    "esp32_case_bottom.stl": "esp32-case-bottom",
    "esp32_case_top.stl": "esp32-case-top",
    "esp32_case_plate.stl": "esp32-case-plate",
    "esp32_case_assembly.stl": "esp32-case-assembly",
}


def resolve_profile_name(stl_path: Path, requested_profile: str = "auto") -> str | None:
    """Resolve `--profile` value into a registered profile name or `None`."""
    req = requested_profile.strip().lower()
    if req == "none":
        return None
    if req == "auto":
        return FILENAME_TO_PROFILE.get(Path(stl_path).name.lower())
    if req in PROFILES:
        return req
    valid = ", ".join(sorted(PROFILES.keys()))
    raise ValueError(
        f"Unknown validation profile {requested_profile!r}. "
        f"Valid profiles: auto, none, {valid}."
    )


def validate_stl_with_profile(
    stl_path: Path,
    *,
    profile_name: str,
    expected_components: int | None = None,
    expected_extents_mm: tuple[float, float, float] | None = None,
    cad_volume_mm3: float | None = None,
) -> sv.StlValidationReport:
    """Run generic non-repairing STL checks plus model-specific feature checks for `profile_name`."""
    if profile_name not in PROFILES:
        valid = ", ".join(sorted(PROFILES.keys()))
        raise ValueError(f"Unknown validation profile {profile_name!r} (valid: {valid}).")

    profile = PROFILES[profile_name]
    exp_comps = (
        expected_components if expected_components is not None else profile.expected_components
    )
    exp_extents = (
        expected_extents_mm if expected_extents_mm is not None else profile.expected_extents_mm
    )

    report = sv.validate_stl(
        stl_path,
        expected_components=exp_comps,
        expected_extents_mm=exp_extents,
        extents_tol_mm=profile.extents_tol_mm,
        cad_volume_mm3=cad_volume_mm3,
        require_all_components_on_bed=profile.require_all_components_on_bed,
    )
    report.profile_name = profile.name

    if report.all_vertices_finite and report.component_count == exp_comps:
        full_mesh, comp_meshes, _ = sv.load_stl_unrepaired(stl_path)
        profile.check_features(full_mesh, comp_meshes, report)

    return report
