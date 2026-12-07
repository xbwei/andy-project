"""Unit and negative regression tests for the shared STL validation utility."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import struct
import sys
import tempfile
import unittest

import cadquery as cq
import numpy as np
import trimesh

PRINTING_DIR = Path(__file__).resolve().parents[1]
if str(PRINTING_DIR) not in sys.path:
    sys.path.insert(0, str(PRINTING_DIR))

from utils import stl_validation as sv  # noqa: E402

PHONE_STAND_PATH = PRINTING_DIR / "examples" / "phone-stand" / "phone_stand.py"
_PS_SPEC = importlib.util.spec_from_file_location("phone_stand_neg", PHONE_STAND_PATH)
assert _PS_SPEC is not None and _PS_SPEC.loader is not None
phone_stand = importlib.util.module_from_spec(_PS_SPEC)
_PS_SPEC.loader.exec_module(phone_stand)


def _write_raw_binary_stl(path: Path, triangles_f32: np.ndarray) -> Path:
    """Write a raw binary STL directly from an (N, 3, 3) float32 vertex array."""
    tris = np.asarray(triangles_f32, dtype=np.float32)
    n = len(tris)
    header = b"synthetic-test-stl".ljust(80, b"\x00")
    records = np.zeros(n, dtype=sv._BINARY_STL_TRI_DTYPE)
    records["vertices"] = tris
    # Compute nominal face normals (preserving NaNs if intentionally injected)
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    normals = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        records["normal"] = np.where(norms > 0, normals / norms, 0.0)
    path.write_bytes(header + struct.pack("<I", n) + records.tobytes())
    return path


def _box_triangles(
    extents: tuple[float, float, float] = (20.0, 20.0, 20.0),
    offset: tuple[float, float, float] = (0.0, 0.0, 10.0),
) -> np.ndarray:
    """Return watertight outward-wound (12, 3, 3) float32 triangles for an axis-aligned box."""
    box = trimesh.creation.box(extents=extents)
    box.apply_translation(offset)
    return np.asarray(box.vertices[box.faces], dtype=np.float32)


class StlValidationUtilityTests(unittest.TestCase):
    """Verify non-repairing STL validation and negative defect regressions."""

    def test_valid_box_stl_passes_all_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = _write_raw_binary_stl(Path(tmpdir) / "box.stl", _box_triangles())
            report = sv.validate_stl(
                stl_path,
                expected_components=1,
                expected_extents_mm=(20.0, 20.0, 20.0),
                cad_volume_mm3=8000.0,
            )
            self.assertTrue(report.passed, report.errors)
            self.assertEqual(report.triangle_count, 12)
            self.assertEqual(report.component_count, 1)
            self.assertEqual(report.degenerate_face_count, 0)
            self.assertTrue(report.is_watertight)
            self.assertTrue(report.is_manifold)
            self.assertTrue(report.is_winding_consistent)
            self.assertTrue(report.on_build_plate)
            self.assertTrue(report.fits_build_volume)
            self.assertEqual(len(report.sha256), 64)
            self.assertAlmostEqual(report.signed_volume_mm3, 8000.0, places=2)

            summary = sv.format_validation_report(report, commit_sha="deadbeef00")
            self.assertIn("[PASS]", summary)
            self.assertIn("deadbeef00", summary)
            self.assertIn(report.sha256[:16], summary)

    def test_full_length_unthreaded_bolt_regression_fails_thread_validation(self) -> None:
        """A full-length 80.5 mm bolt without threads must fail STL thread probing."""
        knob = phone_stand._knurled_knob(
            phone_stand.KNOB_DIAM_MM, phone_stand.KNOB_THICKNESS_MM
        )
        total_h = (
            phone_stand.KNOB_THICKNESS_MM
            + phone_stand.BOLT_UNTHREADED_LEN_MM
            + phone_stand.BOLT_THREADED_LEN_MM
        )
        smooth_shaft = (
            cq.Workplane("XY")
            .workplane(offset=phone_stand.KNOB_THICKNESS_MM - 0.5)
            .circle(phone_stand.THREAD_MAJOR_DIAM_MM / 2.0)
            .extrude(total_h - phone_stand.KNOB_THICKNESS_MM + 0.5)
        )
        unthreaded_bolt = knob.union(smooth_shaft)

        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = Path(tmpdir) / "unthreaded_bolt.stl"
            phone_stand.export_stl(unthreaded_bolt, stl_path)

            # Basic mesh integrity passes (it IS a watertight 80.5 mm solid)...
            report = sv.validate_stl(stl_path, expected_components=1)
            self.assertTrue(report.passed, report.errors)
            self.assertAlmostEqual(report.bounds_max_mm[2], total_h, places=2)

            # ...but direct STL thread probing MUST catch the missing threads!
            mesh, _, _ = sv.load_stl_unrepaired(stl_path)
            probe = sv.probe_radial_thread_profile(
                mesh,
                phone_stand.KNOB_THICKNESS_MM + phone_stand.BOLT_UNTHREADED_LEN_MM + 0.5,
                total_h - 1.5,
                mode="outer",
                step_mm=0.1,
            )
            self.assertLess(probe.thread_depth_mm, 0.05)
            self.assertEqual(probe.peak_count, 0)
            self.assertIsNone(probe.measured_pitch_mm)

    def test_defective_open_hole_mesh_fails_without_silent_repair(self) -> None:
        tris = _box_triangles()[:-1]  # Remove 1 face -> open boundary edges
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = _write_raw_binary_stl(Path(tmpdir) / "hole.stl", tris)
            report = sv.validate_stl(stl_path, expected_components=1)
            self.assertFalse(report.passed)
            self.assertFalse(report.is_watertight)
            self.assertGreater(report.boundary_edge_count, 0)

    def test_defective_non_manifold_edge_fails(self) -> None:
        tris = _box_triangles()
        # Add an extra fin triangle sharing edge (v0, v1) of face 0 -> 3 incident faces
        fin = np.array(
            [[tris[0, 0], tris[0, 1], np.array([0.0, 0.0, 25.0], dtype=np.float32)]],
            dtype=np.float32,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = _write_raw_binary_stl(
                Path(tmpdir) / "non_manifold.stl", np.vstack((tris, fin))
            )
            report = sv.validate_stl(stl_path)
            self.assertFalse(report.passed)
            self.assertFalse(report.is_manifold)
            self.assertGreater(report.non_manifold_edge_count, 0)

    def test_defective_inconsistent_winding_fails(self) -> None:
        tris = _box_triangles()
        tris[0] = tris[0][[0, 2, 1]]  # Flip winding of face 0
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = _write_raw_binary_stl(Path(tmpdir) / "bad_winding.stl", tris)
            report = sv.validate_stl(stl_path, expected_components=1)
            self.assertFalse(report.passed)
            self.assertFalse(report.is_winding_consistent)
            self.assertGreater(report.inconsistent_winding_edge_count, 0)

    def test_defective_degenerate_face_fails(self) -> None:
        tris = _box_triangles()
        degen = np.array([[[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0]]], dtype=np.float32)
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = _write_raw_binary_stl(
                Path(tmpdir) / "degen.stl", np.vstack((tris, degen))
            )
            report = sv.validate_stl(stl_path)
            self.assertFalse(report.passed)
            self.assertEqual(report.degenerate_face_count, 1)

    def test_non_finite_and_truncated_binary_stls_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tris = _box_triangles()
            tris[0, 0, 0] = np.nan
            nan_path = _write_raw_binary_stl(Path(tmpdir) / "nan.stl", tris)
            nan_report = sv.validate_stl(nan_path)
            self.assertFalse(nan_report.passed)
            self.assertFalse(nan_report.all_vertices_finite)

            trunc_path = Path(tmpdir) / "truncated.stl"
            trunc_path.write_bytes(b"hdr".ljust(80, b"\x00") + struct.pack("<I", 10) + b"\x00" * 50)
            trunc_report = sv.validate_stl(trunc_path)
            self.assertFalse(trunc_report.passed)

    def test_component_count_volume_build_limit_and_bed_checks_fail_when_violated(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            # Floating box (z_min = 2.0 mm) + wrong component count + CAD volume mismatch
            float_path = _write_raw_binary_stl(
                Path(tmpdir) / "floating.stl",
                _box_triangles(extents=(20.0, 20.0, 20.0), offset=(0.0, 0.0, 12.0)),
            )
            rep = sv.validate_stl(
                float_path,
                expected_components=2,
                cad_volume_mm3=9500.0,
            )
            self.assertFalse(rep.passed)
            self.assertFalse(rep.on_build_plate)
            self.assertGreaterEqual(len(rep.errors), 3)

            # Oversized box (> 180 mm A1 mini bed)
            big_path = _write_raw_binary_stl(
                Path(tmpdir) / "oversized.stl",
                _box_triangles(extents=(190.0, 40.0, 20.0), offset=(0.0, 0.0, 10.0)),
            )
            big_rep = sv.validate_stl(big_path, expected_components=1)
            self.assertFalse(big_rep.passed)
            self.assertFalse(big_rep.fits_build_volume)

    def test_cli_validates_temporary_single_part_reprint_and_writes_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bolt_stl = Path(tmpdir) / "phone_stand_bolt.stl"
            summary_md = Path(tmpdir) / "summary.md"
            phone_stand.export_stl(phone_stand.build_bolt(), bolt_stl)

            rc = sv.main(
                [
                    str(bolt_stl),
                    "--expected-components",
                    "1",
                    "--commit",
                    "testcommit1",
                    "--markdown-summary",
                    str(summary_md),
                ]
            )
            self.assertEqual(rc, 0)
            md_text = summary_md.read_text(encoding="utf-8")
            self.assertIn("testcommit1", md_text)
            self.assertIn("PASS", md_text)


if __name__ == "__main__":
    unittest.main()
