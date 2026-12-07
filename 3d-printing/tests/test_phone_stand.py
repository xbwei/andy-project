"""Geometry, thread engagement, folding kinematics, stability, and STL tests."""

from __future__ import annotations

import importlib.util
from itertools import combinations
import math
from pathlib import Path
import sys
import tempfile
import unittest

import cadquery as cq

PRINTING_DIR = Path(__file__).resolve().parents[1]
if str(PRINTING_DIR) not in sys.path:
    sys.path.insert(0, str(PRINTING_DIR))

from utils import model_checks  # noqa: E402
from utils import stl_validation as sv  # noqa: E402

MODEL_DIR = PRINTING_DIR / "examples" / "phone-stand"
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
    """Verify 4-part print plate, M8 threads, folding/open poses, stability, and STL mesh."""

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

    def test_stl_export_and_temporary_bolt_reprint_validation(self) -> None:
        """Verify freshly exported full-plate STL and standalone bolt-only reprint STL."""
        expected_bolt_len = (
            phone_stand.KNOB_THICKNESS_MM
            + phone_stand.BOLT_UNTHREADED_LEN_MM
            + phone_stand.BOLT_THREADED_LEN_MM
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            plate_stl = Path(tmpdir) / "phone_stand.stl"
            phone_stand.export_stl(self.plate_model, plate_stl)
            plate_report = sv.validate_stl(
                plate_stl,
                expected_components=4,
                expected_extents_mm=(
                    self.plate_metrics["x_len_mm"],
                    self.plate_metrics["y_len_mm"],
                    self.plate_metrics["z_len_mm"],
                ),
                cad_volume_mm3=self.plate_metrics["total_volume_mm3"],
            )
            self.assertTrue(plate_report.passed, plate_report.errors)

            # Validate temporary single-part bolt reprint before physical printing (including profile)
            bolt_stl = Path(tmpdir) / "phone_stand_bolt.stl"
            bolt_cad = phone_stand.build_bolt()
            phone_stand.export_stl(bolt_cad, bolt_stl)
            bolt_report = model_checks.validate_stl_with_profile(
                bolt_stl,
                profile_name="phone-stand-bolt",
                cad_volume_mm3=float(bolt_cad.solids().val().Volume()),
            )
            self.assertTrue(bolt_report.passed, bolt_report.errors)
            self.assertAlmostEqual(bolt_report.bounds_max_mm[2], expected_bolt_len, delta=0.1)

            bolt_mesh, _, _ = sv.load_stl_unrepaired(bolt_stl)
            bolt_probe = sv.probe_radial_thread_profile(
                bolt_mesh,
                phone_stand.KNOB_THICKNESS_MM + phone_stand.BOLT_UNTHREADED_LEN_MM + 0.5,
                expected_bolt_len - 1.5,
                mode="outer",
                step_mm=0.1,
            )
            self.assertGreaterEqual(bolt_probe.thread_depth_mm, 0.70)
            self.assertTrue(bolt_probe.is_helical)
            self.assertEqual(bolt_probe.handedness, "right")
            self.assertIsNotNone(bolt_probe.max_phase_error_deg)
            assert bolt_probe.max_phase_error_deg is not None
            self.assertLess(bolt_probe.max_phase_error_deg, 10.0)
            self.assertIsNotNone(bolt_probe.measured_pitch_mm)
            assert bolt_probe.measured_pitch_mm is not None
            self.assertAlmostEqual(
                bolt_probe.measured_pitch_mm, phone_stand.THREAD_PITCH_MM, delta=0.15
            )

    def test_committed_stl_components_threads_pitch_and_mating_dimensions(self) -> None:
        """Directly verify all 4 components, bolt/nut threads, pitch, and mating clearances on STL."""
        expected_bolt_len = (
            phone_stand.KNOB_THICKNESS_MM
            + phone_stand.BOLT_UNTHREADED_LEN_MM
            + phone_stand.BOLT_THREADED_LEN_MM
        )
        report = sv.validate_stl(
            COMMITTED_STL_PATH,
            expected_components=4,
            expected_extents_mm=(
                self.plate_metrics["x_len_mm"],
                self.plate_metrics["y_len_mm"],
                self.plate_metrics["z_len_mm"],
            ),
            cad_volume_mm3=self.plate_metrics["total_volume_mm3"],
        )
        self.assertTrue(report.passed, report.errors)
        self.assertEqual(len(report.sha256), 64)

        _, comps, _ = sv.load_stl_unrepaired(COMMITTED_STL_PATH)
        self.assertEqual(len(comps), 4)

        # Identify the 4 independent STL components unambiguously by Z height:
        # nut (~7.5 mm) < leg (~15.0 mm) < cradle (~46.0 mm) < bolt (~80.5 mm)
        by_z = sorted(comps, key=lambda c: float(c.extents[2]))
        nut_mesh, leg_mesh, cradle_mesh, bolt_mesh = by_z

        # Per-component critical dimensions directly from STL
        self.assertAlmostEqual(float(nut_mesh.extents[2]), phone_stand.NUT_THICKNESS_MM, delta=0.15)
        self.assertAlmostEqual(float(leg_mesh.extents[0]), phone_stand.LEG_OUTER_WIDTH_MM, delta=0.15)
        self.assertAlmostEqual(float(leg_mesh.extents[2]), 2.0 * phone_stand.LEG_KNUCKLE_RADIUS_MM, delta=0.15)
        self.assertAlmostEqual(float(cradle_mesh.extents[2]), phone_stand.CRADLE_WIDTH_MM, delta=0.15)
        self.assertAlmostEqual(float(bolt_mesh.extents[2]), expected_bolt_len, delta=0.15)
        self.assertAlmostEqual(float(bolt_mesh.bounds[1][2]), expected_bolt_len, delta=0.15)

        # Verify bolt reaches cleanly past leg outer width + nut thickness
        effective_reach = float(bolt_mesh.bounds[1][2]) - phone_stand.KNOB_THICKNESS_MM
        self.assertGreater(
            effective_reach,
            phone_stand.LEG_OUTER_WIDTH_MM + phone_stand.NUT_THICKNESS_MM + 2.0,
        )

        # Probe external bolt threads directly from STL mesh (including helical phase)
        bolt_probe = sv.probe_radial_thread_profile(
            bolt_mesh,
            phone_stand.KNOB_THICKNESS_MM + phone_stand.BOLT_UNTHREADED_LEN_MM + 0.5,
            expected_bolt_len - 1.5,
            mode="outer",
            step_mm=0.1,
        )
        self.assertGreaterEqual(bolt_probe.thread_depth_mm, 0.70)
        self.assertGreaterEqual(bolt_probe.peak_count, 5)
        self.assertTrue(bolt_probe.is_helical)
        self.assertEqual(bolt_probe.handedness, "right")
        self.assertIsNotNone(bolt_probe.max_phase_error_deg)
        assert bolt_probe.max_phase_error_deg is not None
        self.assertLess(bolt_probe.max_phase_error_deg, 10.0)
        self.assertIsNotNone(bolt_probe.measured_pitch_mm)
        assert bolt_probe.measured_pitch_mm is not None
        self.assertAlmostEqual(
            bolt_probe.measured_pitch_mm, phone_stand.THREAD_PITCH_MM, delta=0.15
        )

        # Probe internal nut threads directly from STL mesh (including helical phase)
        nut_probe = sv.probe_radial_thread_profile(
            nut_mesh,
            0.5,
            phone_stand.NUT_THICKNESS_MM - 0.5,
            mode="inner",
            step_mm=0.1,
        )
        self.assertGreaterEqual(nut_probe.thread_depth_mm, 0.70)
        self.assertGreaterEqual(nut_probe.peak_count, 3)
        self.assertTrue(nut_probe.is_helical)
        self.assertEqual(nut_probe.handedness, "right")
        self.assertIsNotNone(nut_probe.max_phase_error_deg)
        assert nut_probe.max_phase_error_deg is not None
        self.assertLess(nut_probe.max_phase_error_deg, 10.0)
        self.assertIsNotNone(nut_probe.measured_pitch_mm)
        assert nut_probe.measured_pitch_mm is not None
        self.assertAlmostEqual(
            nut_probe.measured_pitch_mm, phone_stand.THREAD_PITCH_MM, delta=0.15
        )

        # Critical mating clearances & thread overlap directly between STL bolt and STL nut
        crest_radial_clearance = nut_probe.max_radius_mm - bolt_probe.max_radius_mm
        root_radial_clearance = nut_probe.min_radius_mm - bolt_probe.min_radius_mm
        radial_tooth_overlap = bolt_probe.max_radius_mm - nut_probe.min_radius_mm
        self.assertGreaterEqual(crest_radial_clearance, 0.20)
        self.assertLessEqual(crest_radial_clearance, 0.55)
        self.assertGreaterEqual(root_radial_clearance, 0.20)
        self.assertLessEqual(root_radial_clearance, 0.55)
        self.assertGreaterEqual(radial_tooth_overlap, 0.40)

        # Verify cradle width fits cleanly inside the outer leg's U-frame opening directly from STL
        # Slice at Z = 2.0 mm (solid U-frame below the hinge bolt hole centered at Z = 7.5 mm)
        leg_u_z = 2.0
        leg_loops = sv.slice_mesh_z_loops(leg_mesh, leg_u_z)
        self.assertEqual(len(leg_loops), 1)
        # Measure inner opening along X at mid-arm Y (between hinge knuckle and bottom bar)
        y_mid = 0.5 * (float(leg_mesh.bounds[0][1]) + float(leg_mesh.bounds[1][1]))
        segs = sv.slice_mesh_z_segments(leg_mesh, leg_u_z)
        y0 = segs[:, 0, 1] - y_mid
        y1 = segs[:, 1, 1] - y_mid
        crosses = (y0 <= 0.0) != (y1 <= 0.0)
        t = y0[crosses] / (y0[crosses] - y1[crosses])
        xs_at_mid = sorted(
            float(x) for x in (segs[crosses, 0, 0] + t * (segs[crosses, 1, 0] - segs[crosses, 0, 0]))
        )
        # 4 crossings along X: left outer, left inner, right inner, right outer
        self.assertEqual(len(xs_at_mid), 4)
        leg_inner_gap_stl = xs_at_mid[2] - xs_at_mid[1]
        cradle_width_stl = float(cradle_mesh.extents[2])
        self.assertAlmostEqual(leg_inner_gap_stl, phone_stand.LEG_INNER_GAP_MM, delta=0.15)
        self.assertGreaterEqual(leg_inner_gap_stl - cradle_width_stl, 0.8)


if __name__ == "__main__":
    unittest.main()
