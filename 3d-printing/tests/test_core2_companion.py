"""Automated CAD geometry, interface clearance, assembly path, overhang, stability, and STL tests
for the LBSocial Core2 Desktop Companion — V1.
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

MODEL_DIR = PRINTING_DIR / "examples" / "core2-companion"
MODEL_PATH = MODEL_DIR / "core2_companion.py"

_SPEC = importlib.util.spec_from_file_location("core2_companion", MODEL_PATH)
assert _SPEC is not None and _SPEC.loader is not None
cc = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(cc)


def _overlap_volume(wp_a: cq.Workplane, wp_b: cq.Workplane) -> float:
    """Return boolean intersection volume (mm^3) between two CadQuery solids."""
    inter = wp_a.val().intersect(wp_b.val())
    return sum(float(s.Volume()) for s in inter.Solids())


def _box_dev(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
) -> cq.Workplane:
    """Create an axis-aligned keep-out solid box in Core2 device coordinates."""
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center(0.5 * (x0 + x1), 0.5 * (y0 + y1))
        .rect(x1 - x0, y1 - y0)
        .extrude(z1 - z0)
    )


def _rounded_box_dev(
    width: float,
    height: float,
    radius: float,
    z0: float,
    z1: float,
    center: tuple[float, float] = (0.0, 0.0),
) -> cq.Workplane:
    """Create a rounded-rectangle keep-out solid in Core2 device coordinates."""
    return cc._rounded_rect_xy(width, height, radius, z0, z1 - z0, center=center)


class Core2CompanionTests(unittest.TestCase):
    """End-to-end CAD, clearance, kinematic, printability, stability, and STL tests."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.blue_head_print = cc.build_blue_head()
        cls.white_base_print = cc.build_white_base()
        cls.assembly_model = cc.build_assembly_model()
        cls.assembled = cc.build_assembled_parts(include_core2=True)

    def test_printable_parts_validity_bed_contact_and_build_volume(self) -> None:
        """Both printable parts must be single valid solids flat on Z = 0 within A1 mini limits."""
        bh = cc.inspect_part(self.blue_head_print, "blue_head")
        wb = cc.inspect_part(self.white_base_print, "white_base")

        for metrics, exp_x, exp_y, exp_z in (
            (bh, 68.0, 68.0, 26.80),
            (wb, 58.0, 44.30, 26.53),
        ):
            with self.subTest(part=metrics["name"]):
                self.assertEqual(metrics["solid_count"], 1)
                self.assertTrue(metrics["all_valid"])
                self.assertTrue(metrics["fits_a1_mini"])
                self.assertAlmostEqual(metrics["z_min_mm"], 0.0, delta=0.05)
                self.assertAlmostEqual(metrics["x_len_mm"], exp_x, delta=0.50)
                self.assertAlmostEqual(metrics["y_len_mm"], exp_y, delta=0.50)
                self.assertAlmostEqual(metrics["z_len_mm"], exp_z, delta=0.25)

        # Verify actual planar bottom faces lie dead flat on Z = 0
        for part in (self.blue_head_print, self.white_base_print):
            bottom_faces = part.faces("<Z").vals()
            self.assertGreaterEqual(len(bottom_faces), 1)
            for face in bottom_faces:
                self.assertAlmostEqual(face.Center().z, 0.0, places=3)

        # Big-head / small-body proportion check (68 mm pillowy helmet over 47.6 -> 58 mm white body)
        self.assertGreater(bh["x_len_mm"], wb["x_len_mm"] + 9.0)
        self.assertGreater(bh["x_len_mm"], 2.0 * cc.BASE_NECK_HALF_WIDTH_MM + 18.0)

        # Economical PLA usage (~25..50 g total)
        total_g = float(bh["estimated_pla_g"]) + float(wb["estimated_pla_g"])
        self.assertGreater(total_g, 25.0)
        self.assertLess(total_g, 50.0)

    def test_zero_interference_in_assembled_pose_and_along_assembly_paths(self) -> None:
        """Verify zero solid collision assembled AND along full Core2 and dovetail slide paths."""
        wb = self.assembled["white_base"]
        bh = self.assembled["blue_head"]
        c2 = self.assembled["core2"]

        self.assertLess(_overlap_volume(wb, bh), 1e-4)
        self.assertLess(_overlap_volume(bh, c2), 1e-4)
        self.assertLess(_overlap_volume(wb, c2), 1e-4)

        # 1. Core2 slides cleanly out/in through the open back of Blue Head (0..35 mm along -Z_dev)
        bh_dev = cc.build_blue_head_device()
        c2_dev = cc.build_core2_reference_device()
        for dz in (0.0, -5.0, -15.0, -25.0, -35.0):
            with self.subTest(core2_slide_dz=dz):
                self.assertLess(_overlap_volume(bh_dev, c2_dev.translate((0.0, 0.0, dz))), 1e-4)

        # 2. Blue Head + Core2 slide smoothly forward/off the White Base dovetail rails (0..30 mm)
        for slide in (0.0, 5.0, 12.0, 20.0, 30.0):
            with self.subTest(dovetail_slide=slide):
                pose = cc.build_assembled_parts(include_core2=True, head_slide_offset_mm=slide)
                self.assertLess(_overlap_volume(pose["white_base"], pose["blue_head"]), 1e-4)
                self.assertLess(_overlap_volume(pose["white_base"], pose["core2"]), 1e-4)

    def test_positive_mechanical_retention_without_snaps_or_hardware(self) -> None:
        """Prove Core2 is retained on all 6 axes and Blue Head cannot lift vertically off Base."""
        wb = self.assembled["white_base"]
        bh = self.assembled["blue_head"]
        c2 = self.assembled["core2"]

        # Pushing Core2 forward (+Z_dev) hits Blue Head front bezel rim
        c2_fwd = cc.device_wp_to_world(cc.build_core2_reference_device().translate((0.0, 0.0, 2.0)))
        self.assertGreater(_overlap_volume(bh, c2_fwd), 50.0)

        # Pushing Core2 backward (-Z_dev, e.g., screen tap) hits White Base rear corner backstops
        c2_back = cc.device_wp_to_world(cc.build_core2_reference_device().translate((0.0, 0.0, -2.5)))
        self.assertGreater(_overlap_volume(wb, c2_back), 20.0)

        # Pushing Core2 left/right (+-X) or up/down (+-Y_dev) hits Blue Head pocket walls
        for dx, dy in ((2.0, 0.0), (-2.0, 0.0), (0.0, 2.0), (0.0, -2.0)):
            c2_shift = cc.device_wp_to_world(
                cc.build_core2_reference_device().translate((dx, dy, 0.0))
            )
            self.assertGreater(_overlap_volume(bh, c2_shift), 50.0)

        # Lifting Blue Head straight up (+Y_dev, e.g., pressing Reset or picking up by head)
        # is positively blocked across the 45 deg paired dovetail lock engagement zone
        for lift_dy in (0.9, 1.4, 1.9):
            bh_lift = cc.device_wp_to_world(
                cc.build_blue_head_device().translate((0.0, lift_dy, 0.0))
            )
            self.assertGreater(
                _overlap_volume(wb, bh_lift),
                20.0,
                f"Expected strong dovetail vertical lock at lift dy={lift_dy} mm.",
            )

        # Sliding Blue Head further back (-Z_dev) is positively stopped by White Base rear stop
        bh_back = cc.device_wp_to_world(cc.build_blue_head_device().translate((0.0, 0.0, -2.0)))
        self.assertGreater(_overlap_volume(wb, bh_back), 50.0)

    def test_all_hardware_interfaces_and_real_plug_finger_keepouts_are_clear(self) -> None:
        """Verify zero obstruction for screen/glass, USB-C, Power, Reset, Speaker, Mic, SD, Ports A/B/C, LEDs, Back."""
        wb = self.assembled["white_base"]
        bh = self.assembled["blue_head"]
        enclosure = wb.union(bh)

        keepouts_dev: dict[str, cq.Workplane] = {
            # Stepped inner glass relief: 51.02 x 51.02 mm glass shifted worst-case +-0.30 mm has zero contact
            "front_glass_shifted_pos": _rounded_box_dev(
                cc.CORE2_GLASS_SIZE_MM,
                cc.CORE2_GLASS_SIZE_MM,
                cc.CORE2_GLASS_CORNER_RADIUS_MM,
                23.0,
                24.05,
                center=(cc.CORE2_XY_CLEARANCE_MM, cc.CORE2_XY_CLEARANCE_MM),
            ),
            "front_glass_shifted_neg": _rounded_box_dev(
                cc.CORE2_GLASS_SIZE_MM,
                cc.CORE2_GLASS_SIZE_MM,
                cc.CORE2_GLASS_CORNER_RADIUS_MM,
                23.0,
                24.05,
                center=(-cc.CORE2_XY_CLEARANCE_MM, -cc.CORE2_XY_CLEARANCE_MM),
            ),
            # Active LCD display + A/B/C capacitive touch buttons completely unobstructed forward
            "front_active_screen_and_abc": _box_dev(-24.0, 24.0, -24.0, 24.0, 23.0, 32.0),
            # Left (-X): Chunky USB-C plug housing (15 mm wide x 8.5 mm thick) + 30 mm bend & finger grip
            "usbc_plug_and_cable": _box_dev(-57.0, -27.2, -7.5, 7.5, 11.1, 19.6),
            # Left (-X): Port A (Red Grove HY2.0-4P) plug + latch clearance
            "port_a_grove_plug": _box_dev(-47.0, -27.2, -19.8, -8.2, 10.5, 18.5),
            # Left (-X): Power button normal & long-press fingertip access corridor
            "power_button_finger": _box_dev(-47.0, -27.2, 8.5, 18.5, 9.5, 20.8),
            # Left & Right RGB LED diffuser bars (Y = -19.73 .. +19.73, Z = 3.55 .. 8.0)
            "left_led_bar": _box_dev(-38.0, -27.2, -19.8, 19.8, 3.5, 8.1),
            "right_led_bar": _box_dev(27.2, 38.0, -19.8, 19.8, 3.5, 8.1),
            # Right (+X): Full 22-hole speaker grille acoustic path
            "speaker_grille": _box_dev(27.2, 42.0, -8.5, 18.5, 12.0, 19.0),
            # Top (+Y): Port B (Black Grove) & Port C (Blue Grove) plug + latch thumb clearance
            "port_b_grove_plug": _box_dev(-16.0, -2.5, 27.2, 47.0, 0.5, 9.5),
            "port_c_grove_plug": _box_dev(2.5, 16.0, 27.2, 47.0, 0.5, 9.5),
            # Bottom (-Y): microSD card (11 x 15 mm) full 16 mm insertion/ejection sweep!
            "microsd_full_pullout": _box_dev(-13.2, 0.0, -43.5, -27.2, 13.0, 18.0),
            # Bottom (-Y): PDM Microphone open downward cavity
            "microphone_downward_cavity": _box_dev(3.5, 9.5, -43.0, -27.2, 9.5, 18.0),
            # Back (-Z): Open back preserving LEGO 2x2 studs, 6 Technic holes, M3 nut, 4 Pogo pins, corner screws
            "back_lego_and_technic": _box_dev(-19.5, 19.5, -16.0, 16.0, -18.0, -0.5),
            "back_m3_brass_nut": _box_dev(-5.0, 5.0, 18.5, 26.0, -18.0, -0.5),
            "back_pogo_pins": _box_dev(-10.0, 10.0, -24.5, -17.0, -18.0, -0.5),
            "back_corner_screws_clear": _box_dev(-23.2, 23.2, -23.0, 25.0, -10.0, -0.5),
        }

        for name, zone_dev in keepouts_dev.items():
            with self.subTest(keepout=name):
                zone_world = cc.device_wp_to_world(zone_dev)
                ov = _overlap_volume(enclosure, zone_world)
                self.assertLess(
                    ov,
                    1e-3,
                    f"Interface keep-out '{name}' collided with enclosure ({ov:.3f} mm^3).",
                )

        # World-frame keep-outs verifying discreet V3 underside Reset finger corridor & front mic shadow throat
        keepouts_world: dict[str, cq.Workplane] = {
            "reset_button_underside_finger": (
                cq.Workplane("XY")
                .workplane(offset=0.0)
                .center(14.9, -14.8)
                .rect(9.0, 9.6)
                .extrude(27.5)
            ),
            "microphone_front_shadow_throat": (
                cq.Workplane("XY")
                .workplane(offset=19.0)
                .center(6.5, -22.0)
                .rect(10.0, 24.0)
                .extrude(2.4)
            ),
        }
        for name, zone_world in keepouts_world.items():
            with self.subTest(keepout=name):
                ov = _overlap_volume(enclosure, zone_world)
                self.assertLess(
                    ov,
                    1e-3,
                    f"World interface keep-out '{name}' collided with enclosure ({ov:.3f} mm^3).",
                )

    def test_stability_center_of_gravity_and_touch_tap_margins(self) -> None:
        """Assembled robot with 70 g Core2 must have generous anti-tip stability."""
        stab = cc.evaluate_stability()
        self.assertAlmostEqual(stab["cg_x_mm"], 0.0, delta=0.2)
        self.assertGreaterEqual(stab["forward_tip_deg"], 20.0)
        self.assertGreaterEqual(stab["backward_tip_deg"], 24.0)
        self.assertGreaterEqual(stab["lateral_tip_deg"], 28.0)
        # Capacitive touch triggers at ~0.15-0.30 N; require >= 0.85 N center and >= 2.5 N at Btn B
        self.assertGreaterEqual(stab["screen_center_35deg_tap_n"], 0.85)
        self.assertGreaterEqual(stab["btn_b_35deg_tap_n"], 2.50)

    def test_committed_binary_stls_pass_non_repairing_profiles_volume_and_overhangs(self) -> None:
        """Validate all 3 committed STLs directly: integrity, volume match, features, and printability."""
        checks = [
            (
                MODEL_DIR / cc.BLUE_HEAD_STL_NAME,
                "core2-companion-blue-head",
                cc.inspect_part(self.blue_head_print, "blue_head")["volume_mm3"],
                "allow_flat_bridges",
            ),
            (
                MODEL_DIR / cc.WHITE_BASE_STL_NAME,
                "core2-companion-white-base",
                cc.inspect_part(self.white_base_print, "white_base")["volume_mm3"],
                "allow_flat_bridges",
            ),
            (
                MODEL_DIR / cc.ASSEMBLY_STL_NAME,
                "core2-companion-assembly",
                cc.inspect_part(self.assembly_model, "assembly")["volume_mm3"],
                "none",
            ),
        ]

        for stl_path, profile, cad_vol, overhang_mode in checks:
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

                if overhang_mode != "none":
                    mesh, _, _ = sv.load_stl_unrepaired(stl_path)
                    normals = np.asarray(mesh.face_normals, dtype=np.float64)
                    tris = np.asarray(mesh.vertices[mesh.faces], dtype=np.float64)
                    z_mean = tris[:, :, 2].mean(axis=1)
                    areas = np.asarray(mesh.area_faces, dtype=np.float64)
                    down = (normals[:, 2] < -1e-4) & (z_mean > 0.15) & (areas > 1e-4)
                    if np.any(down):
                        overhang_deg = np.degrees(np.arcsin(np.clip(-normals[down, 2], 0.0, 1.0)))
                        if overhang_mode == "strict_45":
                            self.assertLessEqual(
                                float(np.max(overhang_deg)),
                                46.5,
                                f"{stl_path.name} has overhang > 46.5 deg ({np.max(overhang_deg):.2f} deg).",
                            )
                        elif overhang_mode == "allow_flat_bridges":
                            # Zero curved sagging overhangs in (46.5, 88) deg; only flat horizontal
                            # straight bridges across the two enclosed side-window rear rails are allowed
                            curved_bad = (overhang_deg > 46.5) & (overhang_deg < 88.0)
                            self.assertEqual(
                                int(np.sum(curved_bad)),
                                0,
                                f"{stl_path.name} has curved overhangs in 46.5..88 deg.",
                            )

    def test_fresh_export_matches_validation_profile(self) -> None:
        """Freshly exported single-part STL must pass CLI profile validation cleanly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            out = cc.export_stl(self.blue_head_print, Path(tmpdir) / cc.BLUE_HEAD_STL_NAME)
            report = model_checks.validate_stl_with_profile(
                out,
                profile_name="core2-companion-blue-head",
                cad_volume_mm3=float(cc.inspect_part(self.blue_head_print, "bh")["volume_mm3"]),
            )
            self.assertTrue(report.passed, report.errors)


if __name__ == "__main__":
    unittest.main()
