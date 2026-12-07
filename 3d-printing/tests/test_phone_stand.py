"""Geometry, thread engagement, folding kinematics, stability, and export tests."""

from __future__ import annotations

import importlib.util
from itertools import combinations
import math
import struct
import tempfile
import unittest
from pathlib import Path

import cadquery as cq

MODEL_DIR = Path(__file__).resolve().parents[1] / "examples" / "phone-stand"
MODEL_PATH = MODEL_DIR / "phone_stand.py"
COMMITTED_STL_PATH = MODEL_DIR / "phone_stand.stl"

_SPEC = importlib.util.spec_from_file_location("phone_stand", MODEL_PATH)
assert _SPEC is not None and _SPEC.loader is not None
phone_stand = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(phone_stand)


def _solid_overlap_volume(wp_a: cq.Workplane, wp_b: cq.Workplane) -> float:
    """Return boolean intersection volume (mm^3) between two solids."""
    inter = wp_a.val().intersect(wp_b.val())
    return sum(float(s.Volume()) for s in inter.Solids())


class PhoneStandGeometryTests(unittest.TestCase):
    """Verify 4-part print plate, M8 threads, folding/open poses, stability, and STL export."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.plate_parts = phone_stand.build_print_plate_parts()
        cls.plate_model = phone_stand.build_print_plate()
        cls.plate_metrics = phone_stand.inspect_print_plate(cls.plate_parts)

    def test_print_plate_validity_bed_contact_and_build_volume(self) -> None:
        metrics = self.plate_metrics
        expected_bolt_len = (
            phone_stand.KNOB_THICKNESS_MM
            + phone_stand.BOLT_UNTHREADED_LEN_MM
            + phone_stand.BOLT_THREADED_LEN_MM
        )

        self.assertEqual(metrics["part_count"], 4)
        self.assertTrue(metrics["all_valid"])
        self.assertTrue(metrics["fits_a1_mini"])
        self.assertAlmostEqual(metrics["z_min_mm"], 0.0, places=4)
        self.assertAlmostEqual(metrics["z_len_mm"], expected_bolt_len, places=2)
        self.assertLessEqual(metrics["x_len_mm"], 145.0)
        self.assertLessEqual(metrics["y_len_mm"], 115.0)
        self.assertGreater(metrics["total_volume_mm3"], 40000.0)
        self.assertLess(metrics["total_volume_mm3"], 70000.0)

        for name, wp in self.plate_parts.items():
            with self.subTest(part=name):
                bb = wp.val().BoundingBox()
                self.assertAlmostEqual(bb.zmin, 0.0, places=4)
                bottom_faces = wp.faces("<Z").vals()
                self.assertGreaterEqual(len(bottom_faces), 1)
                for face in bottom_faces:
                    self.assertAlmostEqual(face.Center().z, 0.0, places=4)

    def test_bolt_and_nut_have_real_mating_helical_threads(self) -> None:
        """Verify bolt reaches full threaded length and physically engages the nut threads."""
        bolt = phone_stand.build_bolt()
        nut = phone_stand.build_nut()
        bolt_bb = bolt.val().BoundingBox()
        expected_len = (
            phone_stand.KNOB_THICKNESS_MM
            + phone_stand.BOLT_UNTHREADED_LEN_MM
            + phone_stand.BOLT_THREADED_LEN_MM
        )
        self.assertAlmostEqual(bolt_bb.zmin, 0.0, places=4)
        self.assertAlmostEqual(bolt_bb.zmax, expected_len, places=2)

        # Probe bolt outer radius along +X (Y=0) across 1 pitch to confirm real thread ridges
        radii_bolt = []
        for i in range(10):
            z = phone_stand.KNOB_THICKNESS_MM + phone_stand.BOLT_UNTHREADED_LEN_MM + 1.0 + i * 0.2
            bar = (
                cq.Workplane("XY")
                .center(3.0, 0.0)
                .rect(6.0, 0.1)
                .extrude(0.1)
                .translate((0.0, 0.0, z - 0.05))
            )
            radii_bolt.append(bolt.val().intersect(bar.val()).BoundingBox().xmax)
        self.assertGreater(max(radii_bolt) - min(radii_bolt), 0.65)

        # Probe nut inner bore radius along +X (Y=0) across 1 pitch to confirm real internal threads
        radii_nut = []
        for i in range(10):
            z = 1.0 + i * 0.2
            bar = (
                cq.Workplane("XY")
                .center(4.0, 0.0)
                .rect(4.0, 0.1)
                .extrude(0.1)
                .translate((0.0, 0.0, z - 0.05))
            )
            radii_nut.append(nut.val().intersect(bar.val()).BoundingBox().xmin)
        self.assertGreater(max(radii_nut) - min(radii_nut), 0.65)

        # In-phase seating at z = 70.0 mm must clear with 0.000 mm^3 overlap;
        # shifting nut by half-pitch (1.0 mm) must engage threads solidly (> 15 mm^3).
        nut_mated = nut.translate(
            (0.0, 0.0, phone_stand.KNOB_THICKNESS_MM + phone_stand.LEG_OUTER_WIDTH_MM + 1.0)
        )
        self.assertLess(_solid_overlap_volume(bolt, nut_mated), 1e-3)
        nut_shifted = nut_mated.translate((0.0, 0.0, phone_stand.THREAD_PITCH_MM / 2.0))
        self.assertGreater(_solid_overlap_volume(bolt, nut_shifted), 15.0)

    def test_print_plate_parts_have_safe_xy_spacing(self) -> None:
        """Verify all 4 printed parts sit cleanly separated on the build plate."""
        for name_a, name_b in combinations(self.plate_parts.keys(), 2):
            with self.subTest(pair=(name_a, name_b)):
                bb_a = self.plate_parts[name_a].val().BoundingBox()
                bb_b = self.plate_parts[name_b].val().BoundingBox()
                dx = max(bb_a.xmin - bb_b.xmax, bb_b.xmin - bb_a.xmax, 0.0)
                dy = max(bb_a.ymin - bb_b.ymax, bb_b.ymin - bb_a.ymax, 0.0)
                gap = math.hypot(dx, dy)
                self.assertGreaterEqual(
                    gap,
                    phone_stand.PLATE_GAP_MM - 0.1,
                    f"{name_a} and {name_b} are too close on the print plate ({gap:.2f} mm).",
                )

    def test_folded_and_open_poses_assemble_collision_free_including_threads(self) -> None:
        """Verify zero solid interference across folded + open angles and helical threads."""
        folded = phone_stand.build_assembled_parts(folded=True)
        # Confirm bolt threaded tip extends completely past the outer face of the nut
        self.assertGreater(
            folded["bolt"].val().BoundingBox().xmax,
            folded["nut"].val().BoundingBox().xmax,
        )
        for name_a, name_b in combinations(folded.keys(), 2):
            with self.subTest(pose="folded", pair=(name_a, name_b)):
                overlap = _solid_overlap_volume(folded[name_a], folded[name_b])
                self.assertLess(
                    overlap,
                    1e-3,
                    f"Folded collision between {name_a} and {name_b}: {overlap:.3f} mm^3",
                )

        for angle_deg in phone_stand.PRESET_ANGLES_DEG:
            assembled = phone_stand.build_assembled_parts(angle_deg=angle_deg)
            self.assertAlmostEqual(
                assembled["cradle"].val().BoundingBox().zmin, 0.0, delta=0.05
            )
            self.assertAlmostEqual(
                assembled["leg"].val().BoundingBox().zmin, 0.0, delta=0.05
            )
            for name_a, name_b in combinations(assembled.keys(), 2):
                with self.subTest(angle_deg=angle_deg, pair=(name_a, name_b)):
                    overlap = _solid_overlap_volume(assembled[name_a], assembled[name_b])
                    self.assertLess(
                        overlap,
                        1e-3,
                        f"Collision at {angle_deg} deg between {name_a} and {name_b}: "
                        f"{overlap:.3f} mm^3",
                    )

            for orient in ("portrait", "landscape"):
                with self.subTest(angle_deg=angle_deg, orientation=orient):
                    phone = phone_stand.build_phone_solid(
                        angle_deg=angle_deg, orientation=orient, clearance_mm=0.25
                    )
                    self.assertGreater(phone.val().BoundingBox().zmin, 2.0)
                    for part_name, part_wp in assembled.items():
                        overlap = _solid_overlap_volume(phone, part_wp)
                        self.assertLess(
                            overlap,
                            1e-3,
                            f"{orient} phone collided with {part_name} at {angle_deg} deg.",
                        )

    def test_standing_stability_across_angles_and_orientations(self) -> None:
        """Verify anti-tip stability with a 270 g cased phone across 42-68 deg."""
        for angle_deg in phone_stand.PRESET_ANGLES_DEG:
            for orient in ("portrait", "landscape"):
                with self.subTest(angle_deg=angle_deg, orientation=orient):
                    stab = phone_stand.evaluate_stability(angle_deg, orientation=orient)
                    self.assertGreater(stab["forward_margin_mm"], 8.0)
                    self.assertGreater(stab["backward_margin_mm"], 45.0)
                    self.assertGreaterEqual(stab["forward_tip_deg"], 9.0)
                    self.assertGreaterEqual(stab["backward_tip_deg"], 35.0)

    def test_invalid_parameters_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(cradle_width=0.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(phone_pocket_depth=10.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(leg_length=70.0, cradle_pivot_height=78.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(angles_deg=(85.0,))
        with self.assertRaises(ValueError):
            phone_stand.build_phone_solid(orientation="diagonal")

    def test_stl_export_writes_valid_binary_mesh(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            stl_path = Path(tmpdir) / "phone_stand.stl"
            exported = phone_stand.export_stl(self.plate_model, stl_path)
            self.assertEqual(exported, stl_path)
            self.assertTrue(stl_path.is_file())

            data = stl_path.read_bytes()
            self.assertGreater(len(data), 84)
            tri_count = struct.unpack("<I", data[80:84])[0]
            self.assertGreater(tri_count, 1000)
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
                max(xs) - min(xs), self.plate_metrics["x_len_mm"], places=2
            )
            self.assertAlmostEqual(
                max(ys) - min(ys), self.plate_metrics["y_len_mm"], places=2
            )
            self.assertAlmostEqual(
                max(zs) - min(zs), self.plate_metrics["z_len_mm"], places=2
            )
            self.assertAlmostEqual(min(zs), 0.0, places=3)

    def test_committed_binary_stl_matches_verified_dimensions_and_bolt_height(self) -> None:
        """Verify the committed STL mesh includes the full 80.5 mm threaded bolt."""
        self.assertTrue(COMMITTED_STL_PATH.is_file())
        data = COMMITTED_STL_PATH.read_bytes()
        self.assertGreater(len(data), 84)

        tri_count = struct.unpack("<I", data[80:84])[0]
        self.assertGreater(tri_count, 5000)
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
            max(xs) - min(xs), self.plate_metrics["x_len_mm"], places=2
        )
        self.assertAlmostEqual(
            max(ys) - min(ys), self.plate_metrics["y_len_mm"], places=2
        )
        self.assertAlmostEqual(
            max(zs) - min(zs), self.plate_metrics["z_len_mm"], places=2
        )
        self.assertAlmostEqual(min(zs), 0.0, places=3)
        self.assertAlmostEqual(max(zs), 80.5, places=2)


if __name__ == "__main__":
    unittest.main()
