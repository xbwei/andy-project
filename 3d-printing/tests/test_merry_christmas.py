"""Geometry, stability, printability, and STL tests for the Merry Christmas 3D sign."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

PRINTING_DIR = Path(__file__).resolve().parents[1]
if str(PRINTING_DIR) not in sys.path:
    sys.path.insert(0, str(PRINTING_DIR))

from utils import stl_validation as sv  # noqa: E402

MODEL_DIR = PRINTING_DIR / "examples" / "merry-christmas"
MODEL_PATH = MODEL_DIR / "merry_christmas.py"
PUBLISHED_STL_PATH = MODEL_DIR / "merry_christmas.stl"

_SPEC = importlib.util.spec_from_file_location("merry_christmas", MODEL_PATH)
assert _SPEC is not None and _SPEC.loader is not None
merry_christmas = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(merry_christmas)


class MerryChristmasGeometryTests(unittest.TestCase):
    """Verify dimensions, structural joints, printability, stability, and exported STL."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.parts = merry_christmas.build_components()
        cls.model = merry_christmas.build_merry_christmas()
        cls.metrics = merry_christmas.inspect_model(cls.model)

    def test_default_dimensions_validity_and_build_volume(self) -> None:
        metrics = self.metrics

        self.assertEqual(metrics["solid_count"], 1)
        self.assertTrue(metrics["is_valid"])
        self.assertAlmostEqual(metrics["x_len_mm"], 122.0, places=3)
        self.assertGreater(metrics["y_len_mm"], 45.0)
        self.assertLess(metrics["y_len_mm"], 55.0)
        self.assertAlmostEqual(metrics["z_len_mm"], 22.0, places=3)
        self.assertAlmostEqual(metrics["y_min_mm"], 0.0, places=4)
        self.assertAlmostEqual(metrics["z_min_mm"], 0.0, places=4)
        self.assertAlmostEqual(metrics["z_max_mm"], 22.0, places=4)
        self.assertGreater(metrics["volume_mm3"], 35000.0)
        self.assertTrue(metrics["fits_a1_mini"])

    def test_standing_stability_tipping_angles(self) -> None:
        """Verify center of mass sits safely inside the pedestal base footprint."""
        metrics = self.metrics
        self.assertGreater(metrics["com_z_mm"], 6.0)
        self.assertLess(metrics["com_z_mm"], merry_christmas.BASE_DEPTH_MM - 6.0)
        self.assertGreaterEqual(metrics["backward_tip_deg"], 25.0)
        self.assertGreaterEqual(metrics["forward_tip_deg"], 35.0)

    def test_flat_back_and_support_free_z_slices(self) -> None:
        """Verify flat print-bed contact on Z = 0 and stepped support-free layers."""
        back_faces = self.model.faces("<Z").vals()
        self.assertGreaterEqual(len(back_faces), 1)
        for face in back_faces:
            self.assertAlmostEqual(face.Center().z, 0.0, places=4)

        # Base bottom face rests flat at Y = 0 for upright tabletop display
        standing_faces = self.model.faces("<Y").vals()
        self.assertGreaterEqual(len(standing_faces), 1)
        for face in standing_faces:
            self.assertAlmostEqual(face.Center().y, 0.0, places=4)

        # Mid-letter slice (Z = 7 mm) spans the full sign height and base width
        letter_slice = self.model.section(height=7.0).val().BoundingBox()
        self.assertAlmostEqual(letter_slice.xlen, 122.0, places=3)
        self.assertAlmostEqual(letter_slice.ylen, self.metrics["y_len_mm"], places=3)

        # Forward base ledge slice (Z = 18 mm) is only the pedestal base
        ledge_slice = self.model.section(height=18.0)
        self.assertEqual(len(ledge_slice.wires().vals()), 1)
        ledge_bb = ledge_slice.val().BoundingBox()
        self.assertAlmostEqual(ledge_bb.xlen, 122.0, places=3)
        self.assertAlmostEqual(ledge_bb.ylen, merry_christmas.BASE_HEIGHT_MM, places=3)

        # Front chamfered lip slice (Z = 21.5 mm) shrinks inward (no overhang)
        chamfer_bb = self.model.section(height=21.5).val().BoundingBox()
        self.assertLess(chamfer_bb.xlen, ledge_bb.xlen)
        self.assertLess(chamfer_bb.ylen, ledge_bb.ylen)

    def test_structural_joint_overlaps_are_sturdy(self) -> None:
        """Verify every word and decorative accent is firmly fused."""
        def overlap_volume(name_a: str, name_b: str) -> float:
            inter = self.parts[name_a].intersect(self.parts[name_b])
            return sum(s.Volume() for s in inter.Solids())

        self.assertGreater(overlap_volume("christmas", "base"), 500.0)
        self.assertGreater(overlap_volume("merry", "christmas"), 100.0)
        self.assertGreater(overlap_volume("i_star", "christmas"), 25.0)
        self.assertGreater(overlap_volume("tree", "christmas"), 100.0)
        self.assertGreater(overlap_volume("tree_star", "tree"), 25.0)
        self.assertGreater(overlap_volume("right_star", "christmas"), 20.0)
        self.assertGreater(overlap_volume("right_star_small", "merry"), 50.0)
        self.assertGreater(overlap_volume("right_star_small", "right_star"), 10.0)

    def test_plain_variant_without_decorations_is_single_valid_solid(self) -> None:
        plain = merry_christmas.build_merry_christmas(include_decorations=False)
        metrics = merry_christmas.inspect_model(plain)

        self.assertEqual(metrics["solid_count"], 1)
        self.assertTrue(metrics["is_valid"])
        self.assertAlmostEqual(metrics["x_len_mm"], 122.0, places=3)
        self.assertAlmostEqual(metrics["z_len_mm"], 22.0, places=3)
        self.assertTrue(metrics["fits_a1_mini"])

    def test_invalid_parameters_raise_errors(self) -> None:
        with self.assertRaises(ValueError):
            merry_christmas.validate_parameters(font_size=0.0)
        with self.assertRaises(ValueError):
            merry_christmas.validate_parameters(accent_depth=12.0, text_depth=14.0)
        with self.assertRaises(ValueError):
            merry_christmas.validate_parameters(base_depth=14.0, accent_depth=15.2)
        with self.assertRaises(ValueError):
            merry_christmas.validate_parameters(base_corner_radius=4.0, base_height=7.0)
        with self.assertRaises(ValueError):
            merry_christmas.validate_parameters(base_front_chamfer=4.0, base_height=7.0)
        with self.assertRaises(ValueError):
            merry_christmas.build_merry_christmas(base_width=80.0)
        with self.assertRaises(FileNotFoundError):
            merry_christmas.validate_parameters(font_path=MODEL_DIR / "missing.ttf")

    def test_stl_export_writes_valid_single_solid_mesh(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = Path(tmpdir) / "merry_christmas.stl"
            exported = merry_christmas.export_stl(self.model, stl_path)
            self.assertEqual(exported, stl_path)
            report = sv.validate_stl(
                stl_path,
                expected_components=1,
                expected_extents_mm=(
                    self.metrics["x_len_mm"],
                    self.metrics["y_len_mm"],
                    self.metrics["z_len_mm"],
                ),
                cad_volume_mm3=self.metrics["volume_mm3"],
            )
            self.assertTrue(report.passed, report.errors)

    def test_published_binary_stl_integrity_single_component_and_stepped_relief(self) -> None:
        """Verify published merry_christmas.stl remains 1 connected solid with stepped Z relief."""
        report = sv.validate_stl(
            PUBLISHED_STL_PATH,
            expected_components=1,
            expected_extents_mm=(
                self.metrics["x_len_mm"],
                self.metrics["y_len_mm"],
                self.metrics["z_len_mm"],
            ),
            cad_volume_mm3=self.metrics["volume_mm3"],
        )
        self.assertTrue(report.passed, report.errors)
        self.assertAlmostEqual(report.bounds_min_mm[1], 0.0, delta=0.05)
        self.assertAlmostEqual(report.bounds_min_mm[2], 0.0, delta=0.05)
        self.assertAlmostEqual(report.bounds_max_mm[2], 22.0, delta=0.05)

        mesh, _, _ = sv.load_stl_unrepaired(PUBLISHED_STL_PATH)

        # Mid-letter slice (Z = 7.0 mm) preserves full sign width and height
        letter_pts = sv.slice_mesh_z_segments(mesh, 7.0).reshape(-1, 2)
        self.assertGreater(len(letter_pts), 0)
        self.assertAlmostEqual(float(letter_pts[:, 0].max() - letter_pts[:, 0].min()), 122.0, delta=0.15)
        self.assertAlmostEqual(
            float(letter_pts[:, 1].max() - letter_pts[:, 1].min()),
            self.metrics["y_len_mm"],
            delta=0.15,
        )

        # Raised accent slice (Z = 14.6 mm, above 14.0 mm letters) still retains tree & star accents
        accent_pts = sv.slice_mesh_z_segments(mesh, 14.6).reshape(-1, 2)
        self.assertGreater(len(accent_pts), 0)
        self.assertGreater(float(accent_pts[:, 1].max() - accent_pts[:, 1].min()), 40.0)

        # Pedestal forward ledge (Z = 18.0 mm) narrows to pedestal height (7.0 mm)
        ledge_pts = sv.slice_mesh_z_segments(mesh, 18.0).reshape(-1, 2)
        ledge_x = float(ledge_pts[:, 0].max() - ledge_pts[:, 0].min())
        ledge_y = float(ledge_pts[:, 1].max() - ledge_pts[:, 1].min())
        self.assertAlmostEqual(ledge_x, 122.0, delta=0.15)
        self.assertAlmostEqual(ledge_y, merry_christmas.BASE_HEIGHT_MM, delta=0.15)

        # Front chamfered lip (Z = 21.5 mm) shrinks inward relative to Z = 18.0 mm
        chamfer_pts = sv.slice_mesh_z_segments(mesh, 21.5).reshape(-1, 2)
        self.assertLess(float(chamfer_pts[:, 0].max() - chamfer_pts[:, 0].min()), ledge_x)
        self.assertLess(float(chamfer_pts[:, 1].max() - chamfer_pts[:, 1].min()), ledge_y)


if __name__ == "__main__":
    unittest.main()
