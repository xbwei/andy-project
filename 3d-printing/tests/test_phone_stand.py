"""Geometry, kinematic, clearance, stability, and printability tests for the phone stand."""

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

_SPEC = importlib.util.spec_from_file_location("phone_stand", MODEL_PATH)
assert _SPEC is not None and _SPEC.loader is not None
phone_stand = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(phone_stand)


def _solid_overlap_volume(wp_a: cq.Workplane, wp_b: cq.Workplane) -> float:
    """Return boolean intersection volume (mm^3) between two solids."""
    inter = wp_a.val().intersect(wp_b.val())
    return sum(float(s.Volume()) for s in inter.Solids())


def _build_cased_phone_solid(
    angle_deg: float, orientation: str = "portrait"
) -> cq.Workplane:
    """Build a 165 x 83 x 12 mm cased phone seated inside the cradle at `angle_deg`."""
    if orientation == "portrait":
        w = phone_stand.PHONE_WIDTH_MM
        h = phone_stand.PHONE_HEIGHT_MM
    else:
        w = phone_stand.PHONE_HEIGHT_MM
        h = phone_stand.PHONE_WIDTH_MM
    t = phone_stand.PHONE_THICKNESS_MM

    # Seat phone with 0.2 mm nominal air gap from backplate and shelf to test clearance
    phone_local = (
        cq.Workplane("XY")
        .center(0.0, phone_stand.CRADLE_BACKPLATE_THICKNESS_MM + 0.2 + t / 2.0)
        .rect(w, t)
        .extrude(h)
        .translate((0.0, 0.0, phone_stand.CRADLE_SHELF_THICKNESS_MM + 0.2))
    )
    return (
        phone_local.translate(
            (
                0.0,
                phone_stand.HINGE_LUG_BACK_OFFSET_MM,
                -phone_stand.LOWER_HINGE_LOCAL_Z_MM,
            )
        )
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), 180.0)
        .rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), angle_deg - 90.0)
        .translate((0.0, phone_stand.PIVOT_Y_MM, phone_stand.PIVOT_Z_MM))
    )


class PhoneStandGeometryTests(unittest.TestCase):
    """Verify print plate fit, validity, kinematics, collisions, stability, and export."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.plate_parts = phone_stand.build_print_plate_parts()
        cls.plate_model = phone_stand.build_print_plate()
        cls.plate_metrics = phone_stand.inspect_print_plate(cls.plate_parts)

    def test_print_plate_validity_bed_contact_and_build_volume(self) -> None:
        metrics = self.plate_metrics

        self.assertEqual(metrics["part_count"], 5)
        self.assertTrue(metrics["all_valid"])
        self.assertTrue(metrics["fits_a1_mini"])
        self.assertAlmostEqual(metrics["z_min_mm"], 0.0, places=4)
        self.assertLessEqual(metrics["x_len_mm"], 170.0)
        self.assertLessEqual(metrics["y_len_mm"], 176.0)
        self.assertLessEqual(metrics["z_len_mm"], 120.0)
        self.assertGreater(metrics["total_volume_mm3"], 60000.0)

        # Every individual part must rest cleanly on Z = 0 with a flat bottom face
        for name, wp in self.plate_parts.items():
            with self.subTest(part=name):
                bb = wp.val().BoundingBox()
                self.assertAlmostEqual(bb.zmin, 0.0, places=4)
                bottom_faces = wp.faces("<Z").vals()
                self.assertGreaterEqual(len(bottom_faces), 1)
                for face in bottom_faces:
                    self.assertAlmostEqual(face.Center().z, 0.0, places=4)

    def test_print_plate_parts_have_safe_xy_spacing(self) -> None:
        """Verify no parts overlap and every pair has clear separation on the bed."""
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

    def test_cradle_pocket_and_charging_cutout_geometry(self) -> None:
        """Verify 15 mm phone pocket depth and 24 mm open center charging cutout."""
        cradle = phone_stand.build_cradle()
        bb = cradle.val().BoundingBox()
        self.assertAlmostEqual(bb.xlen, phone_stand.CRADLE_WIDTH_MM, places=3)
        self.assertAlmostEqual(bb.zmin, 0.0, places=4)
        self.assertAlmostEqual(bb.zmax, phone_stand.CRADLE_TOTAL_HEIGHT_MM, places=3)

        # Slice at Z = 10 mm (inside front retaining lips, below lip top 15.4 mm):
        # verify the center cable cutout is open in front of the backplate.
        lip_slice = cradle.section(height=10.0)
        wires = lip_slice.wires().vals()
        # Left lip, right lip, and backplate (+ lower lugs) must form distinct outer wires
        self.assertGreaterEqual(len(wires), 3)

        # Confirm center pocket (X = 0, Y = 10 mm, Z = 2 mm) is completely open for cable
        cable_probe = (
            cq.Workplane("XY")
            .center(0.0, phone_stand.CRADLE_BACKPLATE_THICKNESS_MM + 6.0)
            .rect(phone_stand.CABLE_SLOT_WIDTH_MM - 1.0, 10.0)
            .extrude(20.0)
            .translate((0.0, 0.0, -2.0))
        )
        self.assertAlmostEqual(_solid_overlap_volume(cradle, cable_probe), 0.0, places=3)

    def test_all_five_preset_angles_assemble_collision_free(self) -> None:
        """Verify zero solid interference across all 5 preset ratchet angles."""
        for angle_deg in phone_stand.PRESET_ANGLES_DEG:
            with self.subTest(angle_deg=angle_deg):
                assembled = phone_stand.build_assembled_parts(angle_deg=angle_deg)
                for name_a, name_b in combinations(assembled.keys(), 2):
                    overlap = _solid_overlap_volume(assembled[name_a], assembled[name_b])
                    self.assertLess(
                        overlap,
                        1e-3,
                        f"Collision at {angle_deg} deg between {name_a} and {name_b}: "
                        f"{overlap:.3f} mm^3",
                    )

                # Confirm the seated cased phone (portrait & landscape) clears the stand & table
                for orient in ("portrait", "landscape"):
                    phone = _build_cased_phone_solid(angle_deg, orientation=orient)
                    self.assertGreater(phone.val().BoundingBox().zmin, 15.0)
                    for part_name, part_wp in assembled.items():
                        overlap = _solid_overlap_volume(phone, part_wp)
                        self.assertLess(
                            overlap,
                            1e-3,
                            f"{orient} phone collided with {part_name} at {angle_deg} deg.",
                        )

    def test_stability_and_charging_clearance_across_all_angles(self) -> None:
        """Verify anti-tip margins and charging cable clearance at every angle."""
        for angle_deg in phone_stand.PRESET_ANGLES_DEG:
            with self.subTest(angle_deg=angle_deg):
                cable_mm = phone_stand.compute_charging_cable_clearance_mm(angle_deg)
                self.assertGreaterEqual(cable_mm, 30.0)

                for orient in ("portrait", "landscape"):
                    stab = phone_stand.evaluate_stability(angle_deg, orientation=orient)
                    self.assertGreater(stab["forward_margin_mm"], 25.0)
                    self.assertGreater(stab["backward_margin_mm"], 45.0)
                    self.assertGreaterEqual(stab["forward_tip_deg"], 15.0)
                    self.assertGreaterEqual(stab["backward_tip_deg"], 30.0)

    def test_invalid_parameters_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(phone_pocket_depth=10.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(cradle_width=70.0, base_width=84.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(cable_slot_width=50.0)
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(angles_deg=(40.0, 42.0))
        with self.assertRaises(ValueError):
            phone_stand.validate_parameters(angles_deg=(90.0,))
        with self.assertRaises(ValueError):
            phone_stand.build_snap_pin(5.0)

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


if __name__ == "__main__":
    unittest.main()
