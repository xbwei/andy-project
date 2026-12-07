"""Geometry, fit, clearance, stability, and printability tests for the phone stand."""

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
    """Verify single-solid validity, 3-angle fit, stability, printability, and STL export."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.model = phone_stand.build_phone_stand()
        cls.metrics = phone_stand.inspect_model(cls.model)

    def test_default_dimensions_validity_and_build_volume(self) -> None:
        metrics = self.metrics

        self.assertEqual(metrics["solid_count"], 1)
        self.assertTrue(metrics["is_valid"])
        self.assertTrue(metrics["fits_a1_mini"])
        self.assertAlmostEqual(metrics["x_len_mm"], phone_stand.STAND_WIDTH_MM, places=3)
        self.assertAlmostEqual(metrics["y_len_mm"], phone_stand.STAND_LENGTH_MM, places=3)
        self.assertGreater(metrics["z_len_mm"], 88.0)
        self.assertLess(metrics["z_len_mm"], 98.0)
        self.assertAlmostEqual(metrics["z_min_mm"], 0.0, places=4)
        self.assertGreater(metrics["volume_mm3"], 120000.0)

    def test_flat_base_contact_and_swipe_notch_geometry(self) -> None:
        """Verify flat Z = 0 base contact and centered open swipe-up recess."""
        bottom_faces = self.model.faces("<Z").vals()
        self.assertGreaterEqual(len(bottom_faces), 1)
        for face in bottom_faces:
            self.assertAlmostEqual(face.Center().z, 0.0, places=4)

        # Solid base slab at Z = 5 mm must form a single continuous footprint
        base_slice = self.model.section(height=5.0)
        self.assertEqual(len(base_slice.wires().vals()), 1)
        base_bb = base_slice.val().BoundingBox()
        self.assertAlmostEqual(base_bb.xlen, phone_stand.STAND_WIDTH_MM, places=2)
        self.assertAlmostEqual(base_bb.ylen, phone_stand.STAND_LENGTH_MM, places=2)

        # Verify centered 24 mm swipe recess above deck floor (Z = 10..20 mm) is clear
        notch_probe = (
            cq.Workplane("XY")
            .center(0.0, 35.0)
            .rect(phone_stand.SWIPE_NOTCH_WIDTH_MM - 1.0, 66.0)
            .extrude(12.0)
            .translate((0.0, 0.0, phone_stand.DECK_FLOOR_Z_MM + 0.5))
        )
        self.assertAlmostEqual(_solid_overlap_volume(self.model, notch_probe), 0.0, places=3)

        # Mid-backrest slice (Z = 50 mm) must be a single clean slab section
        back_slice = self.model.section(height=50.0)
        self.assertEqual(len(back_slice.wires().vals()), 1)

    def test_all_three_grooves_fit_and_lock_portrait_and_landscape(self) -> None:
        """Verify zero nominal overlap AND positive retaining-ridge contact in all 3 grooves."""
        specs = phone_stand.compute_groove_specs()
        self.assertEqual(len(specs), 3)

        for spec in specs:
            idx = int(spec["groove_index"])
            # Portrait contact point stays above phone COM (82.5 mm) and below camera bump (~120 mm)
            self.assertGreaterEqual(spec["portrait_contact_len_mm"], 80.0)
            self.assertLessEqual(spec["portrait_contact_len_mm"], 115.0)

            # Retaining ridge must rise above the phone's bottom-front corner B
            self.assertGreater(spec["ridge_top_z_mm"], spec["z_front_corner_mm"] + 2.0)

            for orient in ("portrait", "landscape"):
                with self.subTest(groove=idx, orientation=orient):
                    phone_nominal = phone_stand.build_phone_solid(
                        groove_index=idx,
                        orientation=orient,
                        clearance_mm=0.25,
                        forward_shift_mm=0.0,
                    )
                    nominal_overlap = _solid_overlap_volume(self.model, phone_nominal)
                    self.assertLess(
                        nominal_overlap,
                        1e-3,
                        f"Groove {idx} ({orient}) interfered with stand: {nominal_overlap:.3f} mm^3",
                    )
                    self.assertGreaterEqual(
                        phone_nominal.val().BoundingBox().zmin,
                        phone_stand.DECK_FLOOR_Z_MM,
                    )

                    # Nudging the phone 1.0 mm forward (-Y) must immediately hit the retaining ridge
                    phone_nudged = phone_stand.build_phone_solid(
                        groove_index=idx,
                        orientation=orient,
                        clearance_mm=0.25,
                        forward_shift_mm=1.0,
                    )
                    lock_overlap = _solid_overlap_volume(self.model, phone_nudged)
                    self.assertGreater(
                        lock_overlap,
                        25.0,
                        f"Groove {idx} ({orient}) did not engage retaining ridge on -1 mm shift "
                        f"(overlap={lock_overlap:.2f} mm^3).",
                    )

    def test_standing_stability_across_all_grooves_and_orientations(self) -> None:
        """Verify anti-tip stability margins with a heavy 270 g cased phone."""
        for idx in (1, 2, 3):
            for orient in ("portrait", "landscape"):
                with self.subTest(groove=idx, orientation=orient):
                    stab = phone_stand.evaluate_stability(
                        self.model, groove_index=idx, orientation=orient
                    )
                    self.assertGreater(stab["forward_margin_mm"], 40.0)
                    self.assertGreater(stab["backward_margin_mm"], 24.0)
                    self.assertGreaterEqual(stab["forward_tip_deg"], 45.0)
                    self.assertGreaterEqual(stab["backward_tip_deg"], 20.0)

    def test_invalid_parameters_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(stand_width=0.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(backrest_angle_deg=40.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(backrest_rise_z=40.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(swipe_notch_width=60.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(stand_length=95.0)
        with self.assertRaises(ValueError):
            phone_stand.build_phone_solid(groove_index=4)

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
