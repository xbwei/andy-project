"""Geometry and exported STL validation tests for the CadQuery storage bin model."""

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

MODEL_DIR = PRINTING_DIR / "examples" / "storage-bin"
MODEL_PATH = MODEL_DIR / "storage_bin.py"
PUBLISHED_STL_PATH = MODEL_DIR / "storage_bin.stl"

_SPEC = importlib.util.spec_from_file_location("storage_bin", MODEL_PATH)
assert _SPEC is not None and _SPEC.loader is not None
storage_bin = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(storage_bin)


class StorageBinGeometryTests(unittest.TestCase):
    """Verify dimensions, wall/bottom geometry, validity, and exported STL mesh."""

    def test_default_dimensions_and_volume(self) -> None:
        model = storage_bin.build_storage_bin()
        metrics = storage_bin.inspect_model(model)

        self.assertEqual(metrics["solid_count"], 1)
        self.assertTrue(metrics["is_valid"])
        self.assertAlmostEqual(metrics["x_len_mm"], 140.0, places=4)
        self.assertAlmostEqual(metrics["y_len_mm"], 100.0, places=4)
        self.assertAlmostEqual(metrics["z_len_mm"], 90.0, places=4)
        self.assertAlmostEqual(metrics["z_min_mm"], 0.0, places=4)
        self.assertAlmostEqual(metrics["z_max_mm"], 90.0, places=4)
        self.assertTrue(metrics["fits_a1_mini"])

        expected_vol = storage_bin.expected_volume_mm3()
        self.assertAlmostEqual(metrics["volume_mm3"], expected_vol, delta=0.5)

    def test_inner_floor_and_wall_thickness_via_horizontal_slices(self) -> None:
        """Check floor thickness (2.0 mm) and wall thickness (1.6 mm) directly."""
        model = storage_bin.build_storage_bin()
        solid = model.solids().val()

        # At Z = 1.0 mm (inside the 2.0 mm floor), the center point (0, 0, 1) must be solid.
        floor_section = model.section(height=1.0)
        self.assertEqual(len(floor_section.wires().vals()), 1)

        # At Z = 50.0 mm (mid-wall), the horizontal slice must have 2 concentric loops
        # (outer wall and inner cavity) with 136.8 x 96.8 mm inner span.
        wall_section = model.section(height=50.0)
        wires = wall_section.wires().vals()
        self.assertEqual(len(wires), 2)

        spans = sorted(
            (round(w.BoundingBox().xlen, 3), round(w.BoundingBox().ylen, 3))
            for w in wires
        )
        self.assertEqual(spans, [(136.8, 96.8), (140.0, 100.0)])

        # Verify the flat bottom face rests cleanly at Z = 0 for support-free printing.
        bottom_faces = model.faces("<Z").vals()
        self.assertEqual(len(bottom_faces), 1)
        self.assertAlmostEqual(bottom_faces[0].Center().z, 0.0, places=4)

        # Verify the open top rim has 1 planar ring face at Z = 90.0 mm.
        top_faces = model.faces(">Z").vals()
        self.assertEqual(len(top_faces), 1)
        self.assertAlmostEqual(top_faces[0].Center().z, 90.0, places=4)
        self.assertGreater(solid.Area(), 0.0)

    def test_invalid_parameters_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            storage_bin.build_storage_bin(wall_thickness=0.0)
        with self.assertRaises(ValueError):
            storage_bin.build_storage_bin(wall_thickness=50.0)
        with self.assertRaises(ValueError):
            storage_bin.build_storage_bin(bottom_thickness=90.0)
        with self.assertRaises(ValueError):
            storage_bin.build_storage_bin(corner_radius=-1.0)
        with self.assertRaises(ValueError):
            storage_bin.build_storage_bin(corner_radius=50.0)

    def test_stl_export_writes_valid_watertight_mesh(self) -> None:
        model = storage_bin.build_storage_bin()
        expected_vol = storage_bin.expected_volume_mm3()
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = Path(tmpdir) / "storage_bin.stl"
            exported = storage_bin.export_stl(model, stl_path)
            self.assertEqual(exported, stl_path)
            report = sv.validate_stl(
                stl_path,
                expected_components=1,
                expected_extents_mm=(140.0, 100.0, 90.0),
                cad_volume_mm3=expected_vol,
            )
            self.assertTrue(report.passed, report.errors)

    def test_published_binary_stl_integrity_walls_bottom_and_open_cavity(self) -> None:
        """Verify published storage_bin.stl mesh integrity, 1.6 mm walls, 2 mm bottom, and open top."""
        expected_vol = storage_bin.expected_volume_mm3()
        report = sv.validate_stl(
            PUBLISHED_STL_PATH,
            expected_components=1,
            expected_extents_mm=(140.0, 100.0, 90.0),
            cad_volume_mm3=expected_vol,
        )
        self.assertTrue(report.passed, report.errors)
        self.assertEqual(len(report.sha256), 64)

        mesh, _, _ = sv.load_stl_unrepaired(PUBLISHED_STL_PATH)

        # Bottom thickness = 2.0 mm: solid single loop at Z = 1.8 mm, hollow 2 loops at Z = 2.2 mm
        floor_loops = sv.slice_mesh_z_loops(mesh, 1.8)
        self.assertEqual(len(floor_loops), 1)
        above_floor_loops = sv.slice_mesh_z_loops(mesh, 2.2)
        self.assertEqual(len(above_floor_loops), 2)

        # Mid-height STL slice verifies 1.6 mm walls on X and Y
        mid_loops = sv.slice_mesh_z_loops(mesh, 45.0)
        self.assertEqual(len(mid_loops), 2)
        spans = sorted(
            (
                float(lp[:, 0].max() - lp[:, 0].min()),
                float(lp[:, 1].max() - lp[:, 1].min()),
            )
            for lp in mid_loops
        )
        inner_x, inner_y = spans[0]
        outer_x, outer_y = spans[1]
        self.assertAlmostEqual(outer_x, 140.0, delta=0.1)
        self.assertAlmostEqual(outer_y, 100.0, delta=0.1)
        self.assertAlmostEqual((outer_x - inner_x) / 2.0, storage_bin.WALL_THICKNESS_MM, delta=0.08)
        self.assertAlmostEqual((outer_y - inner_y) / 2.0, storage_bin.WALL_THICKNESS_MM, delta=0.08)

        # Open cavity stays unblocked all the way to the top rim (Z = 89.5 mm)
        top_loops = sv.slice_mesh_z_loops(mesh, 89.5)
        self.assertEqual(len(top_loops), 2)


if __name__ == "__main__":
    unittest.main()
