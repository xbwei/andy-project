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
    """Verify V2 Blue Helmet Head bezel window, open side windows, rear rails, and top-rear cutout."""
    bezel_loops = sv.slice_mesh_z_loops(full_mesh, 1.5)
    if len(bezel_loops) != 2:
        report.errors.append(
            f"core2-companion-blue-head front bezel slice at Z=1.5 mm expected 2 loops "
            f"(outer helmet front + 51.8 mm window), found {len(bezel_loops)}."
        )
    else:
        spans = sorted(_loop_extents_xy(lp) for lp in bezel_loops)
        (in_x, in_y), (out_x, out_y) = spans[0], spans[1]
        if abs(in_x - 51.8) > 0.25 or abs(in_y - 51.8) > 0.25:
            report.errors.append(
                f"core2-companion-blue-head bezel window mismatch at Z=1.5 mm: "
                f"{in_x:.2f} x {in_y:.2f} mm (expected 51.80 x 51.80 +/- 0.25 mm)."
            )
        if not (65.5 <= out_x <= 68.2 and 65.5 <= out_y <= 68.2):
            report.errors.append(
                f"core2-companion-blue-head rounded front frame mismatch at Z=1.5 mm: "
                f"{out_x:.2f} x {out_y:.2f} mm (expected 65.5..68.2 mm)."
            )

    # At Z_print = 10.0 mm (Z_dev = 16.25 mm), left/right side windows & bottom bay are open while
    # the top forehead wall bridges left-to-right -> 3 loops (1 top arch + 2 bottom corner cheeks)
    mid_loops = sv.slice_mesh_z_loops(full_mesh, 10.0)
    if len(mid_loops) != 3:
        report.errors.append(
            f"core2-companion-blue-head mid-shell slice at Z=10.0 mm expected 3 loops "
            f"(top forehead arch + 2 bottom cheeks), found {len(mid_loops)}."
        )

    # At Z_print = 20.0 mm (Z_dev = 6.25 mm), top-rear Port B/C cutout, left/right windows, and bottom bay
    # are all open -> 4 isolated corner cheek loops
    rear_loops = sv.slice_mesh_z_loops(full_mesh, 20.0)
    if len(rear_loops) != 4:
        report.errors.append(
            f"core2-companion-blue-head rear slice at Z=20.0 mm expected 4 corner cheek loops "
            f"(open sides, top-rear Port B/C cutout, and open bottom bay), found {len(rear_loops)}."
        )

    # At Z_print = 24.5 mm (Z_dev = 1.75 mm), continuous enclosed side-window rear rails connect
    # top & bottom corners on both left and right sides -> 2 full-height side loops
    rail_loops = sv.slice_mesh_z_loops(full_mesh, 24.5)
    if len(rail_loops) != 2:
        report.errors.append(
            f"core2-companion-blue-head rear-rail slice at Z=24.5 mm expected 2 continuous side-rail loops, "
            f"found {len(rail_loops)}."
        )

    if not report.errors:
        report.feature_notes.append(
            "core2-companion-blue-head V2 helmet bezel (51.8 mm), enclosed side-window rails, "
            "and open top-rear/bottom cutouts verified"
        )


def _check_core2_white_base_features(
    full_mesh: trimesh.Trimesh,
    _comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify V2 White Body solid desk deck, rear-closed fuller body with 41 mm front pocket, and rear stops."""
    deck_loops = sv.slice_mesh_z_loops(full_mesh, 4.0)
    if len(deck_loops) != 1:
        report.errors.append(
            f"core2-companion-white-base desk deck slice at Z=4.0 mm expected 1 solid loop, "
            f"found {len(deck_loops)}."
        )

    # V2 body is rear-closed above the deck -> 1 continuous U-shaped loop at Z=12.0 mm
    mid_loops = sv.slice_mesh_z_loops(full_mesh, 12.0)
    if len(mid_loops) != 1:
        report.errors.append(
            f"core2-companion-white-base body slice at Z=12.0 mm expected 1 rear-closed U-loop, "
            f"found {len(mid_loops)}."
        )
    else:
        mid_w, _ = _loop_extents_xy(mid_loops[0])
        if not (50.0 <= mid_w <= 56.0):
            report.errors.append(
                f"core2-companion-white-base mid-body width at Z=12.0 mm out of range: "
                f"{mid_w:.2f} mm (expected 50.0..56.0 mm under 68 mm head)."
            )
        segs = sv.slice_mesh_z_segments(full_mesh, 12.0)
        y0 = segs[:, 0, 1] + 15.0
        y1 = segs[:, 1, 1] + 15.0
        crosses = (y0 <= 0.0) != (y1 <= 0.0)
        t = y0[crosses] / (y0[crosses] - y1[crosses])
        xs = sorted(
            float(x)
            for x in (segs[crosses, 0, 0] + t * (segs[crosses, 1, 0] - segs[crosses, 0, 0]))
        )
        if len(xs) != 4:
            report.errors.append(
                f"core2-companion-white-base front pocket probe at Z=12.0, Y=-15.0 mm expected "
                f"4 X crossings, found {len(xs)}."
            )
        else:
            bay_gap = xs[2] - xs[1]
            if abs(bay_gap - 41.0) > 0.30:
                report.errors.append(
                    f"core2-companion-white-base front pocket width mismatch at Z=12.0 mm: "
                    f"{bay_gap:.2f} mm (expected 41.00 +/- 0.30 mm)."
                )
            else:
                report.feature_notes.append(
                    f"core2-companion-white-base V2 rear-closed body (waist={mid_w:.1f} mm) + "
                    f"{bay_gap:.2f} mm front service pocket verified"
                )

    stop_loops = sv.slice_mesh_z_loops(full_mesh, 26.5)
    if len(stop_loops) != 2:
        report.errors.append(
            f"core2-companion-white-base rear corner stop slice at Z=26.5 mm expected 2 corner tabs, "
            f"found {len(stop_loops)}."
        )


def _check_core2_assembly_features(
    _full_mesh: trimesh.Trimesh,
    comps: list[trimesh.Trimesh],
    report: sv.StlValidationReport,
) -> None:
    """Verify 2-component assembled Core2 Companion pose (White Base on Z=0, Blue Head seated above)."""
    if len(comps) != 2:
        return
    by_zmin = sorted(comps, key=lambda c: float(c.bounds[0][2]))
    base_comp, head_comp = by_zmin
    if abs(float(base_comp.bounds[0][2])) > 0.05:
        report.errors.append(
            f"core2-companion-assembly base does not rest on Z=0 (z_min={base_comp.bounds[0][2]:.3f} mm)."
        )
    if not (15.5 <= float(head_comp.bounds[0][2]) <= 17.5):
        report.errors.append(
            f"core2-companion-assembly blue head z_min out of expected range: "
            f"{head_comp.bounds[0][2]:.2f} mm (expected 15.5..17.5 mm)."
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
        expected_extents_mm=(68.00, 68.00, 26.60),
        extents_tol_mm=0.25,
        check_features=_check_core2_blue_head_features,
    ),
    "core2-companion-white-base": ModelCheckProfile(
        name="core2-companion-white-base",
        expected_components=1,
        expected_extents_mm=(62.00, 46.00, 28.05),
        extents_tol_mm=0.30,
        check_features=_check_core2_white_base_features,
    ),
    "core2-companion-assembly": ModelCheckProfile(
        name="core2-companion-assembly",
        expected_components=2,
        expected_extents_mm=(68.00, 47.16, 88.16),
        extents_tol_mm=0.40,
        check_features=_check_core2_assembly_features,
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
