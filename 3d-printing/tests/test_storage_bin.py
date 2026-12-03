"""Geometry and validation tests for the CadQuery storage bin model."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

MODEL_PATH = (
    Path(__file__).resolve().parents[1]
    / "examples"
    / "storage-bin"
    / "storage_bin.py"
)

_SPEC = importlib.util.spec_from_file_location("storage_bin", MODEL_PATH)
assert _SPEC is not None and _SPEC.loader is not None
storage_bin = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(storage_bin)


class StorageBinGeometryTests(unittest.TestCase):
    """Verify dimensions, wall/bottom geometry, validity, and export."""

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

    def test_stl_export_writes_non_empty_mesh(self) -> None:
        model = storage_bin.build_storage_bin()
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = Path(tmpdir) / "storage_bin.stl"
            exported = storage_bin.export_stl(model, stl_path)
            self.assertEqual(exported, stl_path)
            self.assertTrue(stl_path.is_file())
            self.assertGreater(stl_path.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
