"""Automated CAD geometry, zero-interference, twist-open kinematics, mechanical retention,
overhang printability, and exported binary STL tests for the 3-Inch 4-Color Pokemon Nest Ball.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

import cadquery as cq
import numpy as np

PRINTING_DIR = Path(__file__).resolve().parents[1]
if str(PRINTING_DIR) not in sys.path:
    sys.path.insert(0, str(PRINTING_DIR))

from utils import model_checks  # noqa: E402
from utils import stl_validation as sv  # noqa: E402

MODEL_DIR = PRINTING_DIR / "examples" / "nest-ball"
MODEL_PATH = MODEL_DIR / "nest_ball.py"

_SPEC = importlib.util.spec_from_file_location("nest_ball", MODEL_PATH)
assert _SPEC is not None and _SPEC.loader is not None
nb = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(nb)


def _overlap_volume(wp_a: cq.Workplane, wp_b: cq.Workplane) -> float:
    """Return boolean intersection volume (mm^3) between two CadQuery solids."""
    inter = wp_a.val().intersect(wp_b.val())
    return sum(float(s.Volume()) for s in inter.Solids())


class NestBallTests(unittest.TestCase):
    """End-to-end CAD, clearance, kinematic, glue-free retention, printability, and STL tests."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.black_plate = nb.build_black_plate()
        cls.white_plate = nb.build_white_plate()
        cls.green_plate = nb.build_green_plate()
        cls.yellow_plate = nb.build_yellow_plate()
        cls.assembly_model = nb.build_assembly_model()
        cls.assembled = nb.build_assembled_parts()

    def test_four_color_plates_validity_bed_contact_and_build_volume(self) -> None:
        """All 4 single-color plates must be valid solids flat on Z=0 within A1 mini limits."""
        plate_specs = [
            ("black_plate", self.black_plate, 2),
            ("white_plate", self.white_plate, 2),
            ("green_plate", self.green_plate, 4),
            ("yellow_plate", self.yellow_plate, 2),
        ]
        total_g = 0.0
        for name, plate, exp_solids in plate_specs:
            with self.subTest(plate=name):
                m = nb.inspect_part(plate, name)
                self.assertEqual(m["solid_count"], exp_solids)
                self.assertTrue(m["all_valid"])
                self.assertTrue(m["fits_a1_mini"])
                self.assertAlmostEqual(m["z_min_mm"], 0.0, delta=0.05)
                # Every individual solid on the plate must touch Z = 0
                for solid in plate.val().Solids():
                    self.assertAlmostEqual(float(solid.BoundingBox().zmin), 0.0, delta=0.05)
                total_g += float(m["estimated_pla_g"])

        # Exact 3.0-inch sphere diameter parameter check
        self.assertAlmostEqual(nb.BALL_DIAMETER_MM, 76.20, places=4)
        self.assertGreater(total_g, 60.0)
        self.assertLess(total_g, 140.0)

    def test_zero_interference_across_all_45_assembled_pairs(self) -> None:
        """All 10 assembled parts must have 0.000 mm^3 pairwise solid interference."""
        keys = list(self.assembled.keys())
        self.assertEqual(len(keys), 10)
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                with self.subTest(pair=(keys[i], keys[j])):
                    ov = _overlap_volume(self.assembled[keys[i]], self.assembled[keys[j]])
                    self.assertLess(
                        ov,
                        1e-4,
                        f"Assembled interference between {keys[i]} and {keys[j]}: {ov:.4f} mm^3.",
                    )

    def test_opener_twist_and_lift_assembly_paths_are_collision_free(self) -> None:
        """Verify step-by-step assembly & opening paths: coupler first, button, crown, and CCW opener."""
        core_ball = nb.build_black_equator_core_ball()
        coupler_ball = nb.build_green_opener_coupler_ball()
        bezel_ball = nb.build_black_button_bezel_ball()
        crown_ball = nb.build_green_crown_cap_ball()

        # 1. Step 1: Insert Green Opener Coupler into Black Equator Core (before button!) and twist
        #    60 deg CW when viewed from below (-60 deg -> 0 deg about +Z) to lock against stop.
        for dz in (-10.0, -5.0, -2.0, 0.0):
            with self.subTest(coupler_insert_dz=dz):
                cpl_entry = coupler_ball.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), -60.0).translate(
                    (0.0, 0.0, dz)
                )
                self.assertLess(_overlap_volume(core_ball, cpl_entry), 1e-4)
        for rot_z in (-60.0, -40.0, -20.0, 0.0):
            with self.subTest(coupler_lock_rot=rot_z):
                cpl_rot = coupler_ball.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), rot_z)
                self.assertLess(_overlap_volume(core_ball, cpl_rot), 1e-4)

        # 2. Step 2: Insert White Center Button (horizontal T-key) through Bezel, Equator Core, and
        #    already-locked Green Opener Coupler front notch, then rotate smoothly 0 -> 90 deg.
        btn_unlocked = nb.build_white_button_ball(unlocked_orientation=True)
        for dy in (0.0, -2.5, -5.5, -9.0):
            with self.subTest(button_slide_dy=dy):
                btn_s = btn_unlocked.translate((0.0, dy, 0.0))
                self.assertLess(_overlap_volume(bezel_ball, btn_s), 1e-4)
                self.assertLess(_overlap_volume(core_ball, btn_s), 1e-4)
                self.assertLess(_overlap_volume(coupler_ball, btn_s), 1e-4)
        for btn_rot in (0.0, 15.0, 22.0, 30.0, 45.0, 60.0, 75.0, 90.0):
            with self.subTest(button_quarter_turn_deg=btn_rot):
                btn_r = btn_unlocked.rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), btn_rot)
                self.assertLess(_overlap_volume(bezel_ball, btn_r), 1e-4)
                self.assertLess(_overlap_volume(core_ball, btn_r), 1e-4)
                self.assertLess(_overlap_volume(coupler_ball, btn_r), 1e-4)

        # 3. Step 3: Unlock (+60 deg CCW from above) and lift Green-3 Crown Cap off Black Equator Core
        for rot_z in (0.0, 20.0, 40.0, nb.BAYONET_UNLOCK_ROT_DEG):
            with self.subTest(crown_twist_ccw=rot_z):
                crown_rot = crown_ball.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), rot_z)
                self.assertLess(_overlap_volume(core_ball, crown_rot), 1e-4)
        for dz in (0.0, 1.5, 4.0, 8.0):
            with self.subTest(crown_lift_dz=dz):
                crown_unlocked = crown_ball.rotate(
                    (0.0, 0.0, 0.0), (0.0, 0.0, 1.0), nb.BAYONET_UNLOCK_ROT_DEG
                ).translate((0.0, 0.0, dz))
                self.assertLess(_overlap_volume(core_ball, crown_unlocked), 1e-4)

        # 4. Step 4 (Opener): Twist top assembly 0 -> +60 deg CCW (from above) against White Dome
        for twist in (0.0, 20.0, 40.0, nb.BAYONET_UNLOCK_ROT_DEG):
            with self.subTest(opener_twist_ccw=twist):
                pose = nb.build_assembled_parts(open_lift_mm=0.0, open_twist_deg=twist)
                self.assertLess(
                    _overlap_volume(pose["white_bottom_dome"], pose["green_opener_coupler"]), 1e-4
                )
                self.assertLess(
                    _overlap_volume(pose["white_bottom_dome"], pose["black_button_bezel"]), 1e-4
                )

        # 5. Lift unlocked top assembly vertically off White Bottom Dome (0..15 mm)
        for dz in (0.0, 2.0, 5.0, 10.0, 15.0):
            with self.subTest(opener_lift_dz=dz):
                pose = nb.build_assembled_parts(
                    open_lift_mm=dz, open_twist_deg=nb.BAYONET_UNLOCK_ROT_DEG
                )
                self.assertLess(
                    _overlap_volume(pose["white_bottom_dome"], pose["green_opener_coupler"]), 1e-4
                )
                self.assertLess(
                    _overlap_volume(pose["white_bottom_dome"], pose["black_equator_core"]), 1e-4
                )

    def test_positive_glue_free_mechanical_retention_on_all_joints(self) -> None:
        """Prove every joint positively locks without glue and blocks CW over-rotation."""
        wb = self.assembled["white_bottom_dome"]
        cp = self.assembled["green_opener_coupler"]
        ec = self.assembled["black_equator_core"]
        bz = self.assembled["black_button_bezel"]
        bt = self.assembled["white_button"]
        g3 = self.assembled["green_3"]

        # Opener bayonet resists vertical pull-apart and blocks further CW (-8 deg about +Z) closing
        self.assertGreater(_overlap_volume(wb, cp.translate((0.0, 0.0, 2.0))), 50.0)
        self.assertGreater(
            _overlap_volume(wb, cp.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), -8.0)), 25.0
        )
        # Black Opener Coupler locks upward into Black Equator Core and blocks over-twist (+8 deg)
        self.assertGreater(_overlap_volume(ec, cp.translate((0.0, 0.0, -2.0))), 15.0)
        self.assertGreater(
            _overlap_volume(ec, cp.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 8.0)), 15.0
        )
        # Installed White Center Button tightly keys Coupler's narrow lower slot (blocks +-6 deg!)
        self.assertGreater(
            _overlap_volume(bt, cp.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), -6.0)), 1.0
        )
        # Tight helical wedge clamping check: only 0.40 mm axial pull immediately engages solid resistance!
        self.assertGreater(_overlap_volume(wb, cp.translate((0.0, 0.0, 0.40))), 5.0)
        self.assertGreater(_overlap_volume(ec, cp.translate((0.0, 0.0, -0.40))), 0.5)
        self.assertGreater(_overlap_volume(ec, g3.translate((0.0, 0.0, 0.40))), 0.5)
        # Green-3 Crown Cap locks downward onto Black Equator Core and blocks CW (-8 deg) over-twist
        self.assertGreater(_overlap_volume(ec, g3.translate((0.0, 0.0, 2.0))), 10.0)
        self.assertGreater(
            _overlap_volume(ec, g3.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), -8.0)), 5.0
        )
        # Locked White Button T-key resists pull-out AND captures Black Button Bezel
        self.assertGreater(_overlap_volume(ec, bt.translate((0.0, -2.5, 0.0))), 8.0)
        self.assertGreater(_overlap_volume(bt, bz.translate((0.0, -1.5, 0.0))), 40.0)

    def test_crown_cap_minimum_vertical_shell_thickness_prevents_bridging_holes(self) -> None:
        """Verify Green-3 top dome keeps >= 2.20 mm vertical thickness everywhere above internal bridge."""
        for r in (0.0, 4.0, 8.0, 11.25, 13.0, nb.CROWN_CHAN_R_MM):
            z_outer = (nb.BALL_RADIUS_MM**2 - r**2) ** 0.5
            thickness = z_outer - nb.CROWN_CHAN_TOP_Z_MM
            self.assertGreaterEqual(
                thickness,
                nb.CROWN_MIN_VERTICAL_WALL_MM,
                f"Green-3 crown vertical thickness at r={r:.2f} mm is too thin ({thickness:.2f} mm).",
            )

    def test_green_upgrade_reprint_plate_validates_with_cli_profile(self) -> None:
        """Combined 2-part green upgrade reprint (Crown + Dual-Wedge Coupler) passes STL validation."""
        reprint = nb.build_green_upgrade_reprint_plate()
        m = nb.inspect_part(reprint, "green_upgrade")
        self.assertEqual(m["solid_count"], 2)
        self.assertTrue(m["all_valid"])
        self.assertTrue(m["fits_a1_mini"])
        with tempfile.TemporaryDirectory() as tmpdir:
            out = nb.export_stl(reprint, Path(tmpdir) / nb.GREEN_UPGRADE_REPRINT_STL_NAME)
            report = model_checks.validate_stl_with_profile(
                out,
                profile_name="nest-ball-green-upgrade-reprint",
                cad_volume_mm3=float(m["volume_mm3"]),
            )
            self.assertTrue(report.passed, report.errors)

    def test_committed_binary_stls_pass_non_repairing_profiles_volume_and_overhangs(self) -> None:
        """Validate all 5 committed STLs: integrity, volume match, features, and support-free overhangs."""
        checks = [
            (
                MODEL_DIR / nb.BLACK_PLATE_STL_NAME,
                "nest-ball-black-plate",
                nb.inspect_part(self.black_plate, "black_plate")["volume_mm3"],
                51.0,
            ),
            (
                MODEL_DIR / nb.WHITE_PLATE_STL_NAME,
                "nest-ball-white-plate",
                nb.inspect_part(self.white_plate, "white_plate")["volume_mm3"],
                46.5,
            ),
            (
                MODEL_DIR / nb.GREEN_PLATE_STL_NAME,
                "nest-ball-green-plate",
                nb.inspect_part(self.green_plate, "green_plate")["volume_mm3"],
                46.5,
            ),
            (
                MODEL_DIR / nb.YELLOW_PLATE_STL_NAME,
                "nest-ball-yellow-plate",
                nb.inspect_part(self.yellow_plate, "yellow_plate")["volume_mm3"],
                46.5,
            ),
            (
                MODEL_DIR / nb.ASSEMBLY_STL_NAME,
                "nest-ball-assembly",
                nb.inspect_part(self.assembly_model, "assembly")["volume_mm3"],
                None,
            ),
        ]

        for stl_path, profile, cad_vol, max_curved_deg in checks:
            with self.subTest(stl=stl_path.name):
                self.assertTrue(stl_path.is_file(), f"Missing committed STL: {stl_path}")
                report = model_checks.validate_stl_with_profile(
                    stl_path,
                    profile_name=profile,
                    cad_volume_mm3=float(cad_vol),
                )
                self.assertTrue(report.passed, f"{stl_path.name} errors: {report.errors}")
                self.assertEqual(len(report.sha256), 64)
                self.assertTrue(report.is_watertight)
                self.assertTrue(report.is_manifold)
                self.assertTrue(report.is_winding_consistent)
                self.assertEqual(report.degenerate_face_count, 0)

                if max_curved_deg is not None:
                    mesh, _, _ = sv.load_stl_unrepaired(stl_path)
                    normals = np.asarray(mesh.face_normals, dtype=np.float64)
                    tris = np.asarray(mesh.vertices[mesh.faces], dtype=np.float64)
                    z_mean = tris[:, :, 2].mean(axis=1)
                    areas = np.asarray(mesh.area_faces, dtype=np.float64)
                    down = (normals[:, 2] < -1e-4) & (z_mean > 0.15) & (areas > 1e-4)
                    if np.any(down):
                        overhang_deg = np.degrees(np.arcsin(np.clip(-normals[down, 2], 0.0, 1.0)))
                        curved_bad = (overhang_deg > max_curved_deg) & (overhang_deg < 88.0)
                        self.assertEqual(
                            int(np.sum(curved_bad)),
                            0,
                            f"{stl_path.name} has curved overhangs in {max_curved_deg}..88 deg.",
                        )

    def test_fresh_export_matches_validation_profile(self) -> None:
        """Freshly exported single-color plate STL must pass CLI auto-profile validation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            out = nb.export_stl(self.yellow_plate, Path(tmpdir) / nb.YELLOW_PLATE_STL_NAME)
            report = model_checks.validate_stl_with_profile(
                out,
                profile_name="nest-ball-yellow-plate",
                cad_volume_mm3=float(nb.inspect_part(self.yellow_plate, "y")["volume_mm3"]),
            )
            self.assertTrue(report.passed, report.errors)


if __name__ == "__main__":
    unittest.main()
