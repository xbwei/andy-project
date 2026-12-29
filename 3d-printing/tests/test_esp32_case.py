"""Automated CAD geometry, clearance, snap-fit retention, and exported STL tests
for the Inland ESP32-WROOM-32E (38-Pin) Two-Piece Snap-Fit Case.
"""

from __future__ import annotations

import importlib.util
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

MODEL_DIR = PRINTING_DIR / "examples" / "esp32-case"
MODEL_PATH = MODEL_DIR / "esp32_case.py"

_SPEC = importlib.util.spec_from_file_location("esp32_case", MODEL_PATH)
assert _SPEC is not None and _SPEC.loader is not None
ec = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ec)


def _overlap_volume(wp_a: cq.Workplane, wp_b: cq.Workplane) -> float:
    """Return boolean intersection volume (mm^3) between two CadQuery solids."""
    inter = wp_a.val().intersect(wp_b.val())
    return sum(float(s.Volume()) for s in inter.Solids())


class Esp32CaseTests(unittest.TestCase):
    """End-to-end CAD, button/port clearance, snap retention, and exported STL tests."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.bottom = ec.build_bottom_tray()
        cls.top_world = ec.build_top_lid_world()
        cls.top_print = ec.build_top_lid_print()
        cls.plate = ec.build_print_plate()
        cls.assembly = ec.build_assembly_model()
        cls.esp32 = ec.build_esp32_reference_world()

    def test_printable_parts_validity_bed_contact_and_build_volume(self) -> None:
        """All printable parts must be valid solids flat on Z = 0 within A1 mini limits."""
        b_info = ec.inspect_part(self.bottom, "bottom")
        t_info = ec.inspect_part(self.top_print, "top")
        p_info = ec.inspect_part(self.plate, "plate")

        for info, exp_solids, exp_x, exp_y, exp_z in (
            (b_info, 1, 62.0, 37.4, 15.4),
            (t_info, 1, 62.0, 37.4, 14.4),
            (p_info, 2, 62.0, 84.8, 15.4),
        ):
            with self.subTest(part=info["name"]):
                self.assertEqual(info["solid_count"], exp_solids)
                self.assertTrue(info["all_valid"])
                self.assertTrue(info["fits_a1_mini"])
                self.assertAlmostEqual(info["z_min_mm"], 0.0, delta=0.05)
                self.assertAlmostEqual(info["x_len_mm"], exp_x, delta=0.25)
                self.assertAlmostEqual(info["y_len_mm"], exp_y, delta=0.25)
                self.assertAlmostEqual(info["z_len_mm"], exp_z, delta=0.25)

        # Verify flat planar bottom faces rest squarely on Z = 0
        for part in (self.bottom, self.top_print):
            bottom_faces = part.faces("<Z").vals()
            self.assertGreaterEqual(len(bottom_faces), 1)
            for face in bottom_faces:
                self.assertAlmostEqual(face.Center().z, 0.0, places=3)

        # Lightweight fast print (~15..28 g PLA total)
        total_g = float(b_info["estimated_pla_g"]) + float(t_info["estimated_pla_g"])
        self.assertGreater(total_g, 15.0)
        self.assertLess(total_g, 28.0)

    def test_zero_interference_assembled_with_esp32_board(self) -> None:
        """Bottom tray, top lid, and 38-pin ESP32-WROOM-32E board must have zero overlap."""
        self.assertLess(_overlap_volume(self.bottom, self.top_world), 1e-4)
        self.assertLess(_overlap_volume(self.bottom, self.esp32), 1e-4)
        self.assertLess(_overlap_volume(self.top_world, self.esp32), 1e-4)

        # Even when all 4 snap arms flex inward by the full 0.55 mm barb overlap during snap-in,
        # the arms must still clear the ESP32 PCB outer edge.
        hook_overlap = ec.SNAP_BARB_TIP_Y_MM - ec.INNER_HALF_WID_MM
        self.assertGreaterEqual(
            ec.SNAP_ARM_INNER_Y_MM - hook_overlap - ec.PCB_HALF_WID_MM,
            0.40,
        )

    def test_positive_snap_fit_and_board_retention(self) -> None:
        """Prove the 4 snap barbs lock the lid against upward pull and the board is retained on all axes."""
        # 1. Pulling Top Lid upward (+Z) positively engages the 4 snap barbs against the tray window lintels
        for lift_z, min_ov in ((1.0, 6.5), (1.5, 14.0), (2.0, 14.0)):
            with self.subTest(lid_lift_z=lift_z):
                ov = _overlap_volume(self.bottom, self.top_world.translate((0.0, 0.0, lift_z)))
                self.assertGreater(ov, min_ov, f"Expected strong snap retention at lift_z={lift_z} mm.")

        # 2. Lateral shear (+-X, +-Y) of Top Lid is blocked by end registration tabs and snap arms
        for dx, dy in ((1.5, 0.0), (-1.5, 0.0), (0.0, 1.5), (0.0, -1.5)):
            with self.subTest(lid_shear=(dx, dy)):
                ov = _overlap_volume(self.bottom, self.top_world.translate((dx, dy, 0.0)))
                self.assertGreater(ov, 10.0)

        # 3. Pushing ESP32 backward (+X, as when plugging in Micro-USB) hits the rear corner backstops
        self.assertGreater(_overlap_volume(self.bottom, self.esp32.translate((1.5, 0.0, 0.0))), 5.0)
        # 4. Shifting ESP32 sideways (+-Y) hits the side guide ribs
        self.assertGreater(_overlap_volume(self.bottom, self.esp32.translate((0.0, 1.5, 0.0))), 5.0)
        self.assertGreater(_overlap_volume(self.bottom, self.esp32.translate((0.0, -1.5, 0.0))), 5.0)
        # 5. Pushing ESP32 downward (-Z) rests solidly on the 2 internal longitudinal support rails
        self.assertGreater(_overlap_volume(self.bottom, self.esp32.translate((0.0, 0.0, -0.5))), 20.0)

    def test_buttons_usb_led_pins_and_antenna_keepouts_are_clear(self) -> None:
        """Verify direct fingertip access to EN & Boot buttons, Micro-USB plug room, LED visibility,
        downward header pin clearance, and antenna overhang clearance.
        """
        enclosure = self.bottom.union(self.top_world)
        btn_x = ec.PCB_X_MIN_MM + ec.EN_BOOT_X_FROM_USB_MM

        keepouts: dict[str, cq.Workplane] = {
            # EN (+Y) tactile button vertical finger/stylus access corridor straight through top lid
            "en_button_finger_corridor": ec._box_xyz(
                btn_x - 3.0,
                btn_x + 3.0,
                ec.EN_BOOT_Y_OFFSET_MM - 2.6,
                ec.EN_BOOT_Y_OFFSET_MM + 2.6,
                ec.Z_PCB_TOP_MM + ec.BUTTON_HEIGHT_ABOVE_PCB_MM,
                ec.Z_CASE_TOP_MM + 12.0,
            ),
            # Boot (-Y) tactile button vertical finger/stylus access corridor straight through top lid
            "boot_button_finger_corridor": ec._box_xyz(
                btn_x - 3.0,
                btn_x + 3.0,
                -ec.EN_BOOT_Y_OFFSET_MM - 2.6,
                -ec.EN_BOOT_Y_OFFSET_MM + 2.6,
                ec.Z_PCB_TOP_MM + ec.BUTTON_HEIGHT_ABOVE_PCB_MM,
                ec.Z_CASE_TOP_MM + 12.0,
            ),
            # Chunky white Micro-USB plug housing + straight insertion corridor (14.4 x 8.0 mm up to X=-28.5 mm!)
            "micro_usb_plug_corridor": ec._box_xyz(
                -ec.CASE_HALF_LEN_MM - 20.0,
                -28.5,
                -7.2,
                7.2,
                10.5,
                18.5,
            ),
            # Red power LED line-of-sight peek corridor through top lid
            "red_power_led_sightline": ec._box_xyz(
                ec.LED_WINDOW_X_CENTER_MM - 1.8,
                ec.LED_WINDOW_X_CENTER_MM + 1.8,
                ec.LED_WINDOW_Y_CENTER_MM - 1.0,
                ec.LED_WINDOW_Y_CENTER_MM + 1.0,
                ec.Z_PCB_TOP_MM + 1.0,
                ec.Z_CASE_TOP_MM + 10.0,
            ),
            # Downward 38-pin header rows + 0.5 mm safety clearance below tips and around plastic shrouds
            "pin_row_pos_y_safety_zone": ec._box_xyz(
                ec.PCB_X_MIN_MM + ec.PIN_X_START_FROM_USB_MM - 0.5,
                ec.PCB_X_MIN_MM + ec.PIN_X_END_FROM_USB_MM + 0.5,
                ec.PIN_ROW_Y_OFFSET_MM - ec.PIN_SHROUD_HALF_WIDTH_MM - 0.4,
                ec.PIN_ROW_Y_OFFSET_MM + ec.PIN_SHROUD_HALF_WIDTH_MM + 0.4,
                ec.Z_PCB_BOTTOM_MM - ec.PIN_DEPTH_BELOW_PCB_MM - 0.5,
                ec.Z_PCB_BOTTOM_MM - 0.05,
            ),
            "pin_row_neg_y_safety_zone": ec._box_xyz(
                ec.PCB_X_MIN_MM + ec.PIN_X_START_FROM_USB_MM - 0.5,
                ec.PCB_X_MIN_MM + ec.PIN_X_END_FROM_USB_MM + 0.5,
                -ec.PIN_ROW_Y_OFFSET_MM - ec.PIN_SHROUD_HALF_WIDTH_MM - 0.4,
                -ec.PIN_ROW_Y_OFFSET_MM + ec.PIN_SHROUD_HALF_WIDTH_MM + 0.4,
                ec.Z_PCB_BOTTOM_MM - ec.PIN_DEPTH_BELOW_PCB_MM - 0.5,
                ec.Z_PCB_BOTTOM_MM - 0.05,
            ),
            # Overhanging WROOM-32E Wi-Fi PCB antenna + 0.8 mm clearance
            "wifi_antenna_keepout": ec._box_xyz(
                ec.PCB_X_MAX_MM + 0.05,
                ec.ANTENNA_TIP_X_MM + 0.8,
                -ec.ANTENNA_WIDTH_MM / 2.0 - 0.6,
                ec.ANTENNA_WIDTH_MM / 2.0 + 0.6,
                ec.Z_PCB_BOTTOM_MM - 0.5,
                ec.Z_PCB_TOP_MM + 2.0,
            ),
        }

        for name, zone in keepouts.items():
            with self.subTest(keepout=name):
                ov = _overlap_volume(enclosure, zone)
                self.assertLess(
                    ov,
                    1e-3,
                    f"Keep-out '{name}' collided with enclosure ({ov:.4f} mm^3).",
                )

    def test_exported_stl_files_pass_non_repairing_profiles_and_volume_match(self) -> None:
        """All 4 published binary STLs must pass full mesh, profile, and CAD-to-STL volume checks."""
        targets = (
            (MODEL_DIR / ec.BOTTOM_STL_NAME, "esp32-case-bottom", self.bottom),
            (MODEL_DIR / ec.TOP_STL_NAME, "esp32-case-top", self.top_print),
            (MODEL_DIR / ec.PLATE_STL_NAME, "esp32-case-plate", self.plate),
            (MODEL_DIR / ec.ASSEMBLY_STL_NAME, "esp32-case-assembly", self.assembly),
        )
        for stl_path, profile_name, cad_wp in targets:
            with self.subTest(stl=stl_path.name):
                self.assertTrue(stl_path.exists(), f"Missing exported STL: {stl_path}")
                cad_vol = sum(float(s.Volume()) for s in cad_wp.solids().vals())
                report = model_checks.validate_stl_with_profile(
                    stl_path,
                    profile_name=profile_name,
                    cad_volume_mm3=cad_vol,
                )
                self.assertTrue(report.passed, f"{stl_path.name} failed validation: {report.errors}")
                self.assertEqual(len(report.sha256), 64)

    def test_negative_regression_validator_catches_missing_button_cutouts(self) -> None:
        """A solid lid roof missing EN & Boot button cutouts must fail the esp32-case-top profile."""
        solid_fake_lid = ec._beveled_outer_prism(
            ec.CASE_LENGTH_MM,
            ec.CASE_WIDTH_MM,
            ec.CASE_OUTER_RADIUS_MM,
            0.0,
            ec.Z_CASE_TOP_MM - ec.SNAP_ARM_TIP_Z_MM,
            ec.OUTER_BEVEL_MM,
            bevel_bottom=True,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_path = Path(tmpdir) / "bad_lid.stl"
            ec.export_stl(solid_fake_lid, bad_path)
            report = model_checks.validate_stl_with_profile(
                bad_path,
                profile_name="esp32-case-top",
            )
            self.assertFalse(report.passed)
            self.assertTrue(
                any("roof slice" in err for err in report.errors),
                f"Expected roof cutout error, got: {report.errors}",
            )


if __name__ == "__main__":
    unittest.main()
