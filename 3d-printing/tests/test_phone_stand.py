"""Geometry, fit, clearance, stability, and printability tests for the ribbon phone stand."""

from __future__ import annotations

import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

import cadquery as cq

MODEL_DIR = Path(__file__).resolve().parents[1] / "examples" / "phone-stand"
MODEL_PATH = MODEL_DIR / "phone_stand.py"

_SPEC = importlib.util.spec_from_file_location("phone_stand", MODEL_PATH)
assert _SPEC is not None and _SPEC.loader is not None
phone_stand = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(phone_stand)


def _solid_overlap_volume(wp_a: cq.Workplane, wp_b: cq.Workplane) -> float:
    """Return boolean intersection volume (mm^3) between two solids."""
    inter = wp_a.val().intersect(wp_b.val())
    return sum(float(s.Volume()) for s in inter.Solids())


class PhoneStandGeometryTests(unittest.TestCase):
    """Verify lightweight ribbon validity, portrait/landscape fit, stability, and STL export."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = phone_stand.build_phone_stand()
        cls.metrics = phone_stand.inspect_model(cls.model)

    def test_default_dimensions_validity_and_build_volume(self) -> None:
        metrics = self.metrics

        self.assertEqual(metrics["solid_count"], 1)
        self.assertTrue(metrics["is_valid"])
        self.assertTrue(metrics["fits_a1_mini"])
        self.assertLessEqual(metrics["x_len_mm"], 95.0)
        self.assertLessEqual(metrics["y_len_mm"], 88.0)
        self.assertAlmostEqual(metrics["z_len_mm"], phone_stand.STAND_WIDTH_MM, places=3)
        self.assertAlmostEqual(metrics["z_min_mm"], 0.0, places=4)
        self.assertAlmostEqual(metrics["z_max_mm"], phone_stand.STAND_WIDTH_MM, places=4)
        # Lightweight ribbon stays compact and economical (< 55,000 mm^3)
        self.assertGreater(metrics["volume_mm3"], 30000.0)
        self.assertLess(metrics["volume_mm3"], 55000.0)

    def test_support_free_side_print_and_hollow_truss_profile(self) -> None:
        """Verify flat Z = 0 print bed contact, flat Y = 0 desk base, and hollow center."""
        bed_faces = self.model.faces("<Z").vals()
        self.assertEqual(len(bed_faces), 1)
        self.assertAlmostEqual(bed_faces[0].Center().z, 0.0, places=4)

        top_faces = self.model.faces(">Z").vals()
        self.assertEqual(len(top_faces), 1)
        self.assertAlmostEqual(top_faces[0].Center().z, phone_stand.STAND_WIDTH_MM, places=4)

        # Mid-width horizontal slice must have 2 loops: outer ribbon + hollow triangular core
        mid_slice = self.model.section(height=phone_stand.STAND_WIDTH_MM / 2.0)
        self.assertEqual(len(mid_slice.wires().vals()), 2)

        # Standing base at Y = 0 must rest cleanly flat on the tabletop
        desk_faces = self.model.faces("<Y").vals()
        self.assertGreaterEqual(len(desk_faces), 1)
        for face in desk_faces:
            self.assertAlmostEqual(face.Center().y, 0.0, places=4)

    def test_portrait_and_landscape_phone_fit_and_retaining_lip(self) -> None:
        """Verify 165 x 83 x 12 mm cased phone clears the stand and stays retained by the lip."""
        for orient in ("portrait", "landscape"):
            with self.subTest(orientation=orient):
                phone = phone_stand.build_phone_solid(
                    orientation=orient, clearance_mm=0.25
                )
                overlap = _solid_overlap_volume(self.model, phone)
                self.assertLess(
                    overlap,
                    1e-3,
                    f"{orient} phone interfered with ribbon stand: {overlap:.3f} mm^3",
                )
                self.assertGreater(phone.val().BoundingBox().ymin, 4.0)

                # Shifting phone forward (-X by 4 mm) must collide with the front retaining lip
                phone_forward = phone.translate((-4.0, 0.0, 0.0))
                lip_overlap = _solid_overlap_volume(self.model, phone_forward)
                self.assertGreater(
                    lip_overlap,
                    50.0,
                    f"{orient} phone was not caught by front retaining lip.",
                )

    def test_standing_stability_for_portrait_and_landscape(self) -> None:
        """Verify rock-solid anti-tip margins with a heavy 270 g cased phone."""
        for orient in ("portrait", "landscape"):
            with self.subTest(orientation=orient):
                stab = phone_stand.evaluate_stability(self.model, orientation=orient)
                self.assertGreater(stab["forward_margin_mm"], 28.0)
                self.assertGreater(stab["backward_margin_mm"], 28.0)
                self.assertGreaterEqual(stab["forward_tip_deg"], 30.0)
                self.assertGreaterEqual(stab["backward_tip_deg"], 20.0)

    def test_invalid_parameters_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(stand_width=0.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(ribbon_thickness=1.5)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(phone_pocket_depth=10.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(viewing_angle_deg=85.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(base_length=55.0)
        with self.assertRaises(ValueError):
            phone_stand.build_phone_solid(orientation="diagonal")

    def test_stl_export_writes_valid_binary_mesh(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = Path(tmpdir) / "phone_stand.stl"
            exported = phone_stand.export_stl(self.model, stl_path)
            self.assertEqual(exported, stl_path)
            self.assertTrue(stl_path.is_file())

            data = stl_path.read_bytes()
            self.assertGreater(len(data), 84)
            tri_count = struct.unpack("<I", data[80:84])[0]
            self.assertGreater(tri_count, 500)
            self.assertEqual(len(data), 84 + tri_count * 50)

            xs, ys, zs = [], [], []
            offset = 84
            for _ in range(tri_count):
                vals = struct.unpack_from("<12fH", data, offset)
                offset += 50
                for idx in (3, 6, 9):
                    xs.append(vals[idx])
                    ys.append(vals[idx + 1])
                    zs.append(vals[idx + 2])

            self.assertAlmostEqual(
                max(xs) - min(xs), self.metrics["x_len_mm"], places=2
            )
            self.assertAlmostEqual(
                max(ys) - min(ys), self.metrics["y_len_mm"], places=2
            )
            self.assertAlmostEqual(
                max(zs) - min(zs), self.metrics["z_len_mm"], places=2
            )
            self.assertAlmostEqual(min(zs), 0.0, places=3)


if __name__ == "__main__":
    unittest.main()
