"""Two-Piece Snap-Fit Protective Case for Inland ESP32-WROOM-32E (38-Pin DevKit).

Parametric CadQuery CAD model tailored to the Inland ESP32-WROOM-32E 38-pin
development board with downward-pointing male pin headers, designed for
support-free PLA printing on a Bambu Lab A1 mini (0.4 mm nozzle).

Key features:
- Two-piece snap-fit enclosure: Bottom Tray (`esp32_case_bottom.stl`) and Top Lid
  (`esp32_case_top.stl`), printable together on one plate (`esp32_case_plate.stl`)
  or separately in two PLA colors with no AMS and zero supports.
- Protective lower pin chamber (9.6 mm internal clearance below PCB) shields all
  38 sharp downward header pins from bending or shorting on desks.
- Generous top-lid finger-access gaps over the EN and Boot tactile buttons
  (8.4 x 7.0 mm through-openings with wide 1.0 mm 45 deg finger-funnel bevels ->
  10.4 x 9.0 mm outer openings), plus a red power LED peek window and four
  cooling vent slots over the regulator and RF shield.
- Spacious 15.4 x 8.6 mm split U-notch front opening (with 4.1 mm upper relief
  above the USB centerline) for chunky white Micro-USB plug collars.
- Antenna-safe rear corner backstops that absorb USB plug-in force on the blue
  carrier PCB corners without touching the overhanging WROOM-32E PCB antenna.
- Four 11.2 mm low-strain (< 0.85% peak PLA strain) 45 deg outward-ramped
  cantilever snap arms engaging four rectangular side catch windows so the case
  clicks shut cleanly and can be unclipped later without screws or glue.

Target printer: Bambu Lab A1 mini (180 x 180 x 180 mm build volume)
Nozzle: 0.4 mm | Material: PLA | Supports: None
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

# ---------------------------------------------------------------------------
# Inland ESP32-WROOM-32E (38-pin DevKit) reference geometry (mm)
# ---------------------------------------------------------------------------
PCB_LENGTH_MM = 54.50
PCB_WIDTH_MM = 28.00
PCB_THICKNESS_MM = 1.60
ANTENNA_OVERHANG_MM = 1.50  # Black WROOM-32E PCB antenna extends past +X blue PCB edge
ANTENNA_WIDTH_MM = 18.00
USB_SHELL_WIDTH_MM = 7.60
USB_SHELL_HEIGHT_MM = 3.00
USB_SHELL_PROTRUSION_MM = 1.20
RF_SHIELD_HEIGHT_MM = 3.20  # Height above PCB top
RF_SHIELD_X_START_FROM_USB_MM = 29.00
RF_SHIELD_X_END_FROM_USB_MM = 47.00
PIN_DEPTH_BELOW_PCB_MM = 8.60  # 2.54 mm plastic shroud + 6.0 mm metal pin
PIN_ROW_Y_OFFSET_MM = 12.70  # Standard 1.00 in row spacing
PIN_SHROUD_HALF_WIDTH_MM = 1.27  # 2.54 mm wide header plastic
PIN_X_START_FROM_USB_MM = 2.00
PIN_X_END_FROM_USB_MM = 50.50  # 19 pins at 2.54 mm pitch
EN_BOOT_X_FROM_USB_MM = 5.00
EN_BOOT_Y_OFFSET_MM = 8.80
BUTTON_HEIGHT_ABOVE_PCB_MM = 2.50

PLA_DENSITY_G_PER_MM3 = 0.00124
INFILL_FRACTION = 0.20
A1_MINI_BUILD_VOLUME_MM = (180.0, 180.0, 180.0)

# ---------------------------------------------------------------------------
# Enclosure Envelope, Clearances & Vertical Stack (Assembled world, desk Z = 0)
# ---------------------------------------------------------------------------
CASE_LENGTH_MM = 62.00  # X = -31.00 .. +31.00 mm
CASE_WIDTH_MM = 37.40  # Y = -18.70 .. +18.70 mm
CASE_HALF_LEN_MM = CASE_LENGTH_MM / 2.0  # 31.00 mm
CASE_HALF_WID_MM = CASE_WIDTH_MM / 2.0  # 18.70 mm
CASE_OUTER_RADIUS_MM = 3.60

WALL_THICKNESS_MM = 2.00  # 5 x 0.4 mm nozzle passes
FLOOR_THICKNESS_MM = 2.00
ROOF_THICKNESS_MM = 2.00
OUTER_BEVEL_MM = 0.80  # 45 deg bed-contact bevel (zero elephant's foot)

INNER_LENGTH_MM = CASE_LENGTH_MM - 2.0 * WALL_THICKNESS_MM  # 58.00 mm (-29..+29)
INNER_WIDTH_MM = CASE_WIDTH_MM - 2.0 * WALL_THICKNESS_MM  # 33.40 mm (-16.7..+16.7)
INNER_HALF_LEN_MM = INNER_LENGTH_MM / 2.0  # 29.00 mm
INNER_HALF_WID_MM = INNER_WIDTH_MM / 2.0  # 16.70 mm
INNER_CORNER_RADIUS_MM = CASE_OUTER_RADIUS_MM - WALL_THICKNESS_MM  # 1.60 mm

# PCB coordinates inside cavity
PCB_X_MIN_MM = -28.20  # 0.80 mm behind -29.00 mm inner front wall
PCB_X_MAX_MM = PCB_X_MIN_MM + PCB_LENGTH_MM  # +26.30 mm
ANTENNA_TIP_X_MM = PCB_X_MAX_MM + ANTENNA_OVERHANG_MM  # +27.80 mm (1.20 mm inside rear wall)
PCB_HALF_WID_MM = PCB_WIDTH_MM / 2.0  # 14.00 mm

# Vertical stack (world Z)
PIN_CHAMBER_CLEAR_Z_MM = 9.60  # 1.00 mm safety air gap under 8.60 mm downward pins
Z_PCB_BOTTOM_MM = FLOOR_THICKNESS_MM + PIN_CHAMBER_CLEAR_Z_MM  # 11.60 mm
Z_PCB_TOP_MM = Z_PCB_BOTTOM_MM + PCB_THICKNESS_MM  # 13.20 mm
Z_RF_TOP_MM = Z_PCB_TOP_MM + RF_SHIELD_HEIGHT_MM  # 16.40 mm
TOP_AIR_GAP_MM = 1.40
Z_LID_INNER_MM = Z_RF_TOP_MM + TOP_AIR_GAP_MM  # 17.80 mm
Z_CASE_TOP_MM = Z_LID_INNER_MM + ROOF_THICKNESS_MM  # 19.80 mm

# Exterior parting seam between Bottom Tray rim and Top Lid skirt
Z_SPLIT_MM = 15.40
SEAM_GAP_MM = 0.05  # Nominal 0.05 mm CAD seam clearance (0.000 mm^3 overlap)
Z_LID_SKIRT_BOTTOM_MM = Z_SPLIT_MM + SEAM_GAP_MM  # 15.45 mm

# ---------------------------------------------------------------------------
# Bottom Tray Internal Supports & Locating Ribs
# ---------------------------------------------------------------------------
# Two longitudinal PCB support rails inside the pin-free central zone (|Y| <= 10.5 mm)
SUPPORT_RAIL_Y_CENTER_MM = 7.40
SUPPORT_RAIL_WIDTH_MM = 1.80  # |Y| = 6.50 .. 8.30 mm (> 3.1 mm clear of header shrouds!)
SUPPORT_RAIL_X_MIN_MM = -21.50  # Clears USB solder tabs (X < -23.0 mm)
SUPPORT_RAIL_X_MAX_MM = 24.50

# Six side-centering guide ribs (0.60 mm/side PCB & splayed-pin clearance, clear of snap arms)
PCB_SIDE_CLEARANCE_MM = 0.60
GUIDE_RIB_INNER_Y_MM = PCB_HALF_WID_MM + PCB_SIDE_CLEARANCE_MM  # 14.60 mm (29.20 mm slot)
GUIDE_RIB_TOP_Z_MM = 14.00
GUIDE_RIB_X_SPANS_MM = (
    (-26.00, -23.00),
    (-2.00, 2.00),
    (22.00, 25.00),
)

# Rear antenna-safe corner backstops (+X wall, outside +-9.0 mm Wi-Fi antenna)
REAR_STOP_X_FRONT_MM = PCB_X_MAX_MM + 0.50  # +26.80 mm
REAR_STOP_Y_INNER_MM = 10.60  # 1.60 mm outside +-9.0 mm antenna
REAR_STOP_Y_OUTER_MM = 14.00
REAR_STOP_TOP_Z_MM = 14.00

# Front corner stops (-X wall, outside +-7.7 mm Micro-USB opening)
FRONT_STOP_X_BACK_MM = PCB_X_MIN_MM - 0.40  # -28.60 mm
FRONT_STOP_Y_INNER_MM = 10.60
FRONT_STOP_Y_OUTER_MM = 14.00
FRONT_STOP_TOP_Z_MM = 14.00

# ---------------------------------------------------------------------------
# Two-Piece Snap-Fit Mechanism (4 Cantilever Arms + 4 Side Catch Windows)
# ---------------------------------------------------------------------------
SNAP_X_CENTERS_MM = (-13.00, 13.00)
SNAP_ARM_WIDTH_MM = 8.00
SNAP_ARM_THICKNESS_MM = 1.20  # 3 x 0.4 mm nozzle passes
SNAP_ARM_WALL_GAP_MM = 0.25  # Generous PLA sliding clearance inside bottom tray wall
SNAP_ARM_OUTER_Y_MM = INNER_HALF_WID_MM - SNAP_ARM_WALL_GAP_MM  # 16.45 mm
SNAP_ARM_INNER_Y_MM = SNAP_ARM_OUTER_Y_MM - SNAP_ARM_THICKNESS_MM  # 15.25 mm
SNAP_ARM_TIP_Z_MM = 5.40  # Cantilever free length from Z_LID_INNER (17.80) ~ 11.2 mm

# 45 deg ramped outward snap barb (100% support-free when lid prints upside-down!)
SNAP_BARB_PROTRUSION_MM = 0.80  # Outer tip at |Y| = 17.25 mm -> 0.55 mm wall hook overlap
SNAP_BARB_TIP_Y_MM = SNAP_ARM_OUTER_Y_MM + SNAP_BARB_PROTRUSION_MM  # 17.25 mm
SNAP_BARB_LEAD_Z0_MM = SNAP_ARM_TIP_Z_MM  # 5.40 mm (|Y| = 16.45)
SNAP_BARB_CREST_Z0_MM = SNAP_BARB_LEAD_Z0_MM + SNAP_BARB_PROTRUSION_MM  # 6.20 mm (|Y| = 17.25)
SNAP_BARB_CREST_Z1_MM = SNAP_BARB_CREST_Z0_MM + 0.90  # 7.10 mm (|Y| = 17.25)
SNAP_BARB_LOCK_Z1_MM = SNAP_BARB_CREST_Z1_MM + SNAP_BARB_PROTRUSION_MM  # 7.90 mm (|Y| = 16.45)

# Catch windows in Bottom Tray side walls (|Y| = 16.70 .. 18.70 mm)
SNAP_WINDOW_X_CLEARANCE_MM = 0.45  # Per side -> 8.90 mm wide window
SNAP_WINDOW_WIDTH_MM = SNAP_ARM_WIDTH_MM + 2.0 * SNAP_WINDOW_X_CLEARANCE_MM  # 8.90 mm
SNAP_WINDOW_Z_MIN_MM = 5.20  # 0.45 mm clear below barb wall-crossing (Z = 5.65)
SNAP_WINDOW_Z_MAX_MM = 7.95  # 0.30 mm clear above barb wall-crossing (Z = 7.65)

# Lid axial registration tabs + antenna-end PCB hold-down posts
LID_REG_TAB_Z_BOTTOM_MM = 14.40  # 0.40 mm above Bottom Tray corner stops (14.00)
LID_REG_TAB_THICKNESS_MM = 1.20
LID_REG_TAB_WALL_GAP_MM = 0.25  # Axial clearance inside +-29.00 mm end walls
LID_HOLD_POST_Z_BOTTOM_MM = Z_PCB_TOP_MM + 0.35  # 13.55 mm (0.35 mm gentle cushion above PCB)
LID_HOLD_POST_X_SPAN_MM = (23.60, 25.80)  # > 3.0 mm past Pin 19, strictly on bare blue corner
LID_HOLD_POST_Y_SPAN_MM = (11.20, 13.60)  # 2.2 mm outside +-9.0 mm Wi-Fi antenna

# ---------------------------------------------------------------------------
# Cutouts: Micro-USB, EN & Boot Button Gaps, Red Power LED, Cooling Vents
# ---------------------------------------------------------------------------
USB_NOTCH_WIDTH_MM = 15.40  # Y = -7.70 .. +7.70 mm (fits chunky white plug collar)
USB_NOTCH_Z_MIN_MM = 10.20  # 4.50 mm below USB center (Z = 14.70 mm)
USB_NOTCH_Z_MAX_MM = 18.80  # 4.10 mm above USB center (8.60 mm total height, 1.0 mm roof bridge)
USB_NOTCH_RELIEF_X_MAX_MM = -28.40  # Clears white plug collar flush up to PCB edge

# Generous beveled fingertip gaps for EN (+Y) and Boot (-Y) tactile switches
BTN_CUTOUT_X_CENTER_MM = PCB_X_MIN_MM + 4.80  # -23.40 mm
BTN_CUTOUT_Y_OFFSET_MM = EN_BOOT_Y_OFFSET_MM  # +-8.80 mm
BTN_CUTOUT_LEN_X_MM = 8.40  # Through-hole X = -27.60 .. -19.20 mm (outer bevel 10.40 mm)
BTN_CUTOUT_WID_Y_MM = 7.00  # Through-hole |Y| = 5.30 .. 12.30 mm (outer bevel 9.00 mm)
BTN_CUTOUT_RADIUS_MM = 2.40
BTN_CUTOUT_TOP_CHAMFER_MM = 1.00  # Wide 45 deg fingertip funnel -> 10.4 x 9.0 mm outer opening

# Red power LED peek window (separated cleanly from beveled Boot button rim and vents)
LED_WINDOW_X_CENTER_MM = -14.80
LED_WINDOW_Y_CENTER_MM = -3.40
LED_WINDOW_LEN_X_MM = 4.60
LED_WINDOW_WID_Y_MM = 3.20
LED_WINDOW_RADIUS_MM = 1.40

# Four transverse cooling / status vent slots over CP2102, AMS1117 & RF shield
VENT_SLOT_X_CENTERS_MM = (-9.00, -3.00, 3.00, 9.00)
VENT_SLOT_LEN_X_MM = 2.40
VENT_SLOT_WID_Y_MM = 18.00
VENT_SLOT_RADIUS_MM = 1.20

# Single-plate bed layout spacing (Bottom Tray + upside-down Top Lid side by side)
PLATE_PART_GAP_Y_MM = 10.00

DEFAULT_STL_TOLERANCE_MM = 0.03
DEFAULT_STL_ANGULAR_TOLERANCE_RAD = 0.1

MODEL_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"
BOTTOM_STL_NAME = "esp32_case_bottom.stl"
TOP_STL_NAME = "esp32_case_top.stl"
PLATE_STL_NAME = "esp32_case_plate.stl"
ASSEMBLY_STL_NAME = "esp32_case_assembly.stl"


def validate_parameters() -> None:
    """Verify geometric, tolerance, strain, and printability invariants."""
    if PIN_CHAMBER_CLEAR_Z_MM < PIN_DEPTH_BELOW_PCB_MM + 0.50:
        raise ValueError("Lower pin chamber must clear 8.6 mm downward pins by >= 0.50 mm.")
    if SUPPORT_RAIL_Y_CENTER_MM + SUPPORT_RAIL_WIDTH_MM / 2.0 > (
        PIN_ROW_Y_OFFSET_MM - PIN_SHROUD_HALF_WIDTH_MM - 2.0
    ):
        raise ValueError("Internal PCB support rails must stay >= 2.0 mm clear of pin header shrouds.")
    if ANTENNA_TIP_X_MM > INNER_HALF_LEN_MM - 0.80:
        raise ValueError("WROOM-32E antenna overhang must stay >= 0.80 mm clear of rear inner wall.")
    if REAR_STOP_Y_INNER_MM < ANTENNA_WIDTH_MM / 2.0 + 1.00:
        raise ValueError("Rear PCB backstops must stay >= 1.0 mm outside the Wi-Fi antenna width.")

    # Verify snap-fit deflection, PCB clearance at peak flex, and cantilever strain
    hook_overlap = SNAP_BARB_TIP_Y_MM - INNER_HALF_WID_MM
    if not (0.40 <= hook_overlap <= 0.80):
        raise ValueError(f"Snap hook overlap ({hook_overlap:.2f} mm) must be within 0.40..0.80 mm.")
    min_arm_y_at_flex = SNAP_ARM_INNER_Y_MM - hook_overlap
    if min_arm_y_at_flex < PCB_HALF_WID_MM + 0.40:
        raise ValueError("Flexed snap arm must stay >= 0.40 mm clear of PCB outer edge.")
    beam_len = Z_LID_INNER_MM - 0.5 * (SNAP_BARB_CREST_Z0_MM + SNAP_BARB_CREST_Z1_MM)
    peak_strain = 1.5 * SNAP_ARM_THICKNESS_MM * hook_overlap / (beam_len ** 2)
    if peak_strain > 0.012:
        raise ValueError(
            f"Snap arm peak bending strain ({peak_strain * 100:.2f}%) exceeds 1.2% PLA safe limit."
        )

    # Verify button cutouts cover EN & Boot centers with healthy roof margins
    btn_inner_y = BTN_CUTOUT_Y_OFFSET_MM - BTN_CUTOUT_WID_Y_MM / 2.0
    if btn_inner_y < 4.5:
        raise ValueError("Center roof bridge between EN and Boot button gaps must be >= 9.0 mm.")
    if BTN_CUTOUT_X_CENTER_MM - BTN_CUTOUT_LEN_X_MM / 2.0 < -INNER_HALF_LEN_MM + 1.2:
        raise ValueError("Front roof margin ahead of button cutouts must be >= 1.2 mm.")
    if USB_NOTCH_Z_MAX_MM > Z_CASE_TOP_MM - 0.80:
        raise ValueError("Top roof bridge above Micro-USB relief must be >= 0.80 mm thick.")


def _rounded_rect_prism(
    length_x: float,
    width_y: float,
    radius: float,
    z_min: float,
    height: float,
    center: tuple[float, float] = (0.0, 0.0),
) -> cq.Workplane:
    """Create a vertical rounded-rectangle prism spanning `z_min .. z_min + height`."""
    cx, cy = center
    r = min(radius, 0.49 * min(length_x, width_y))
    return (
        cq.Workplane("XY")
        .workplane(offset=z_min)
        .center(cx, cy)
        .sketch()
        .rect(length_x, width_y)
        .vertices()
        .fillet(r)
        .finalize()
        .extrude(height)
    )


def _box_xyz(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
) -> cq.Workplane:
    """Create an axis-aligned box over `[x0, x1] x [y0, y1] x [z0, z1]`."""
    return (
        cq.Workplane("XY")
        .workplane(offset=z0)
        .center(0.5 * (x0 + x1), 0.5 * (y0 + y1))
        .rect(x1 - x0, y1 - y0)
        .extrude(z1 - z0)
    )


def _rounded_rect_wire_xy(
    length_x: float,
    width_y: float,
    radius: float,
    z: float,
    center: tuple[float, float] = (0.0, 0.0),
) -> cq.Wire:
    """Create a closed CCW rounded-rectangle wire on plane Z = `z`."""
    cx, cy = center
    hx = length_x / 2.0
    hy = width_y / 2.0
    r = min(radius, 0.49 * min(length_x, width_y))
    pts = [
        (cx - hx + r, cy - hy),
        (cx + hx - r, cy - hy),
        (cx + hx, cy - hy + r),
        (cx + hx, cy + hy - r),
        (cx + hx - r, cy + hy),
        (cx - hx + r, cy + hy),
        (cx - hx, cy + hy - r),
        (cx - hx, cy - hy + r),
    ]
    arcs = [
        (cx + hx - r, cy - hy + r, -45.0),
        (cx + hx - r, cy + hy - r, 45.0),
        (cx - hx + r, cy + hy - r, 135.0),
        (cx - hx + r, cy - hy + r, 225.0),
    ]

    def v3(x: float, y: float) -> cq.Vector:
        return cq.Vector(x, y, z)

    edges: list[cq.Edge] = []
    for i in range(4):
        p0 = pts[2 * i]
        p1 = pts[2 * i + 1]
        p2 = pts[(2 * i + 2) % 8]
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-6:
            edges.append(cq.Edge.makeLine(v3(*p0), v3(*p1)))
        acx, acy, mid_deg = arcs[i]
        rad = math.radians(mid_deg)
        pm = (acx + r * math.cos(rad), acy + r * math.sin(rad))
        edges.append(cq.Edge.makeThreePointArc(v3(*p1), v3(*pm), v3(*p2)))
    return cq.Wire.assembleEdges(edges)


def _loft_rounded_rect(
    len0: float,
    wid0: float,
    r0: float,
    z0: float,
    len1: float,
    wid1: float,
    r1: float,
    z1: float,
    center: tuple[float, float] = (0.0, 0.0),
) -> cq.Workplane:
    """Create a ruled solid loft between two coaxial rounded rectangles."""
    w0 = _rounded_rect_wire_xy(len0, wid0, r0, z0, center=center)
    w1 = _rounded_rect_wire_xy(len1, wid1, r1, z1, center=center)
    solid = cq.Solid.makeLoft([w0, w1], ruled=True)
    return cq.Workplane("XY").newObject([solid])


def _beveled_outer_prism(
    length_x: float,
    width_y: float,
    radius: float,
    z0: float,
    z1: float,
    bevel: float,
    *,
    bevel_bottom: bool,
) -> cq.Workplane:
    """Rounded-rectangle prism with a 45 deg chamfer on either the bottom or top outer edge."""
    main_h = (z1 - z0) - bevel
    r_small = max(0.4, radius - bevel)
    if bevel_bottom:
        bevel_solid = _loft_rounded_rect(
            length_x - 2.0 * bevel,
            width_y - 2.0 * bevel,
            r_small,
            z0,
            length_x,
            width_y,
            radius,
            z0 + bevel,
        )
        body = _rounded_rect_prism(length_x, width_y, radius, z0 + bevel, main_h)
        return bevel_solid.union(body)

    body = _rounded_rect_prism(length_x, width_y, radius, z0, main_h)
    bevel_solid = _loft_rounded_rect(
        length_x,
        width_y,
        radius,
        z1 - bevel,
        length_x - 2.0 * bevel,
        width_y - 2.0 * bevel,
        r_small,
        z1,
    )
    return body.union(bevel_solid)


def build_bottom_tray() -> cq.Workplane:
    """Build Part 1: Bottom Tray (flat on Z = 0, both assembled and print orientation)."""
    validate_parameters()

    # 1. Outer rounded shell with 45 deg bed-contact bevel (Z = 0 .. 15.20 mm)
    shell = _beveled_outer_prism(
        CASE_LENGTH_MM,
        CASE_WIDTH_MM,
        CASE_OUTER_RADIUS_MM,
        0.0,
        Z_SPLIT_MM,
        OUTER_BEVEL_MM,
        bevel_bottom=True,
    )

    # 2. Hollow interior pin & board cavity (Z = 2.00 .. 15.20 mm)
    cavity = _rounded_rect_prism(
        INNER_LENGTH_MM,
        INNER_WIDTH_MM,
        INNER_CORNER_RADIUS_MM,
        FLOOR_THICKNESS_MM,
        Z_SPLIT_MM - FLOOR_THICKNESS_MM + 1.0,
    )
    tray = shell.cut(cavity)

    # 3. Two longitudinal PCB support rails inside the pin-free central corridor
    half_rail = SUPPORT_RAIL_WIDTH_MM / 2.0
    for sign in (-1.0, 1.0):
        yc = sign * SUPPORT_RAIL_Y_CENTER_MM
        rail = _box_xyz(
            SUPPORT_RAIL_X_MIN_MM,
            SUPPORT_RAIL_X_MAX_MM,
            yc - half_rail,
            yc + half_rail,
            FLOOR_THICKNESS_MM - 0.4,
            Z_PCB_BOTTOM_MM,
        )
        tray = tray.union(rail)

    # 4. Six side-centering PCB guide ribs (clear of snap-arm X zones)
    for x0, x1 in GUIDE_RIB_X_SPANS_MM:
        for sign in (-1.0, 1.0):
            y_in = sign * GUIDE_RIB_INNER_Y_MM
            y_out = sign * (INNER_HALF_WID_MM + 0.4)
            rib = _box_xyz(
                x0,
                x1,
                min(y_in, y_out),
                max(y_in, y_out),
                FLOOR_THICKNESS_MM - 0.4,
                GUIDE_RIB_TOP_Z_MM,
            )
            tray = tray.union(rib)

    # 5. Rear antenna-safe corner backstops (+X wall, outside +-9.0 mm Wi-Fi antenna)
    for sign in (-1.0, 1.0):
        y0 = sign * REAR_STOP_Y_INNER_MM
        y1 = sign * REAR_STOP_Y_OUTER_MM
        stop = _box_xyz(
            REAR_STOP_X_FRONT_MM,
            INNER_HALF_LEN_MM + 0.4,
            min(y0, y1),
            max(y0, y1),
            FLOOR_THICKNESS_MM - 0.4,
            REAR_STOP_TOP_Z_MM,
        )
        tray = tray.union(stop)

    # 6. Front corner positioning stops (-X wall, outside +-7.5 mm Micro-USB U-notch)
    for sign in (-1.0, 1.0):
        y0 = sign * FRONT_STOP_Y_INNER_MM
        y1 = sign * FRONT_STOP_Y_OUTER_MM
        stop = _box_xyz(
            -INNER_HALF_LEN_MM - 0.4,
            FRONT_STOP_X_BACK_MM,
            min(y0, y1),
            max(y0, y1),
            FLOOR_THICKNESS_MM - 0.4,
            FRONT_STOP_TOP_Z_MM,
        )
        tray = tray.union(stop)

    # 7. Front Micro-USB open-top U-notch (-X wall)
    usb_cut = _box_xyz(
        -CASE_HALF_LEN_MM - 1.0,
        -INNER_HALF_LEN_MM + 0.5,
        -USB_NOTCH_WIDTH_MM / 2.0,
        USB_NOTCH_WIDTH_MM / 2.0,
        USB_NOTCH_Z_MIN_MM,
        Z_SPLIT_MM + 1.0,
    )
    tray = tray.cut(usb_cut)

    # 8. Four rectangular snap-fit catch windows in the -Y and +Y walls
    half_win = SNAP_WINDOW_WIDTH_MM / 2.0
    for xc in SNAP_X_CENTERS_MM:
        for sign in (-1.0, 1.0):
            y_in = sign * (INNER_HALF_WID_MM - 0.5)
            y_out = sign * (CASE_HALF_WID_MM + 1.0)
            win = _box_xyz(
                xc - half_win,
                xc + half_win,
                min(y_in, y_out),
                max(y_in, y_out),
                SNAP_WINDOW_Z_MIN_MM,
                SNAP_WINDOW_Z_MAX_MM,
            )
            tray = tray.cut(win)

    return tray.clean()


def _build_snap_arm_world(x_center: float, y_sign: float) -> cq.Workplane:
    """Build one outward-ramped 45 deg cantilever snap-fit arm in assembled world coordinates."""
    half_w = SNAP_ARM_WIDTH_MM / 2.0
    # 2D YZ profile of the arm + outward 45 deg barb, extruded along X
    # Attach 0.4 mm into lid roof (Z_LID_INNER_MM + 0.4) for a clean boolean union.
    y_in = y_sign * SNAP_ARM_INNER_Y_MM
    y_out = y_sign * SNAP_ARM_OUTER_Y_MM
    y_tip = y_sign * SNAP_BARB_TIP_Y_MM

    pts_yz = [
        (y_in, Z_LID_INNER_MM + 0.4),
        (y_out, Z_LID_INNER_MM + 0.4),
        (y_out, SNAP_BARB_LOCK_Z1_MM),
        (y_tip, SNAP_BARB_CREST_Z1_MM),
        (y_tip, SNAP_BARB_CREST_Z0_MM),
        (y_out, SNAP_BARB_LEAD_Z0_MM),
        (y_in, SNAP_BARB_LEAD_Z0_MM),
    ]
    if y_sign < 0.0:
        pts_yz = list(reversed(pts_yz))

    return (
        cq.Workplane("YZ")
        .workplane(offset=x_center - half_w)
        .polyline(pts_yz)
        .close()
        .extrude(SNAP_ARM_WIDTH_MM)
    )


def build_top_lid_world() -> cq.Workplane:
    """Build Part 2: Top Lid in assembled world coordinates (seated on Bottom Tray)."""
    validate_parameters()

    # 1. Outer rounded lid shell with 45 deg top bevel (Z = 15.25 .. 19.60 mm)
    shell = _beveled_outer_prism(
        CASE_LENGTH_MM,
        CASE_WIDTH_MM,
        CASE_OUTER_RADIUS_MM,
        Z_LID_SKIRT_BOTTOM_MM,
        Z_CASE_TOP_MM,
        OUTER_BEVEL_MM,
        bevel_bottom=False,
    )

    # 2. Hollow lid underside up to Z_LID_INNER_MM (17.60 mm)
    cavity = _rounded_rect_prism(
        INNER_LENGTH_MM,
        INNER_WIDTH_MM,
        INNER_CORNER_RADIUS_MM,
        Z_LID_SKIRT_BOTTOM_MM - 1.0,
        Z_LID_INNER_MM - Z_LID_SKIRT_BOTTOM_MM + 1.0,
    )
    lid = shell.cut(cavity)

    # 3. Four cantilever snap-fit latch arms
    for xc in SNAP_X_CENTERS_MM:
        for sign in (-1.0, 1.0):
            lid = lid.union(_build_snap_arm_world(xc, sign))

    # 4. End registration tabs (-X and +X) so the lid locks positively against X/Y shear
    x_rear_out = INNER_HALF_LEN_MM - LID_REG_TAB_WALL_GAP_MM  # +28.75 mm
    x_rear_in = x_rear_out - LID_REG_TAB_THICKNESS_MM  # +27.55 mm
    x_front_out = -INNER_HALF_LEN_MM + LID_REG_TAB_WALL_GAP_MM  # -28.75 mm
    x_front_in = x_front_out + LID_REG_TAB_THICKNESS_MM  # -27.55 mm
    for sign in (-1.0, 1.0):
        y0 = sign * 11.20
        y1 = sign * 14.40
        rear_tab = _box_xyz(
            x_rear_in,
            x_rear_out,
            min(y0, y1),
            max(y0, y1),
            LID_REG_TAB_Z_BOTTOM_MM,
            Z_LID_INNER_MM + 0.4,
        )
        front_tab = _box_xyz(
            x_front_out,
            x_front_in,
            min(y0, y1),
            max(y0, y1),
            LID_REG_TAB_Z_BOTTOM_MM,
            Z_LID_INNER_MM + 0.4,
        )
        lid = lid.union(rear_tab).union(front_tab)

    # 5. Two antenna-end gentle PCB corner hold-down posts (strictly clear of Pin 19 & antenna)
    px0, px1 = LID_HOLD_POST_X_SPAN_MM
    py0, py1 = LID_HOLD_POST_Y_SPAN_MM
    for sign in (-1.0, 1.0):
        y_a = sign * py0
        y_b = sign * py1
        post = _box_xyz(
            px0,
            px1,
            min(y_a, y_b),
            max(y_a, y_b),
            LID_HOLD_POST_Z_BOTTOM_MM,
            Z_LID_INNER_MM + 0.4,
        )
        lid = lid.union(post)

    # 6. Upper Micro-USB U-notch + 1.0 mm upper roof-lip relief in -X lid skirt
    # (15.4 x 8.6 mm total port opening with 4.1 mm clearance above USB center for chunky plugs!)
    usb_cut = _box_xyz(
        -CASE_HALF_LEN_MM - 1.0,
        USB_NOTCH_RELIEF_X_MAX_MM,
        -USB_NOTCH_WIDTH_MM / 2.0,
        USB_NOTCH_WIDTH_MM / 2.0,
        Z_LID_SKIRT_BOTTOM_MM - 1.0,
        USB_NOTCH_Z_MAX_MM,
    )
    lid = lid.cut(usb_cut)

    # 7. Precision finger-access gaps for EN (+Y) and Boot (-Y) tactile switches
    # Include a 45 deg top exterior bevel for smooth fingertip comfort (zero overhang when printed upside-down)
    for sign in (-1.0, 1.0):
        cy = sign * BTN_CUTOUT_Y_OFFSET_MM
        through_cut = _rounded_rect_prism(
            BTN_CUTOUT_LEN_X_MM,
            BTN_CUTOUT_WID_Y_MM,
            BTN_CUTOUT_RADIUS_MM,
            Z_LID_INNER_MM - 1.0,
            ROOF_THICKNESS_MM + 2.0,
            center=(BTN_CUTOUT_X_CENTER_MM, cy),
        )
        c = BTN_CUTOUT_TOP_CHAMFER_MM
        bevel_cut = _loft_rounded_rect(
            BTN_CUTOUT_LEN_X_MM,
            BTN_CUTOUT_WID_Y_MM,
            BTN_CUTOUT_RADIUS_MM,
            Z_CASE_TOP_MM - c,
            BTN_CUTOUT_LEN_X_MM + 2.0 * (c + 0.2),
            BTN_CUTOUT_WID_Y_MM + 2.0 * (c + 0.2),
            BTN_CUTOUT_RADIUS_MM + c + 0.2,
            Z_CASE_TOP_MM + 0.2,
            center=(BTN_CUTOUT_X_CENTER_MM, cy),
        )
        lid = lid.cut(through_cut).cut(bevel_cut)

    # 8. Red power LED peek window
    led_cut = _rounded_rect_prism(
        LED_WINDOW_LEN_X_MM,
        LED_WINDOW_WID_Y_MM,
        LED_WINDOW_RADIUS_MM,
        Z_LID_INNER_MM - 1.0,
        ROOF_THICKNESS_MM + 2.0,
        center=(LED_WINDOW_X_CENTER_MM, LED_WINDOW_Y_CENTER_MM),
    )
    lid = lid.cut(led_cut)

    # 9. Four transverse cooling vent slots over regulator & ESP32 RF shield
    for vx in VENT_SLOT_X_CENTERS_MM:
        slot_cut = _rounded_rect_prism(
            VENT_SLOT_LEN_X_MM,
            VENT_SLOT_WID_Y_MM,
            VENT_SLOT_RADIUS_MM,
            Z_LID_INNER_MM - 1.0,
            ROOF_THICKNESS_MM + 2.0,
            center=(vx, 0.0),
        )
        lid = lid.cut(slot_cut)

    return lid.clean()


def build_top_lid_print() -> cq.Workplane:
    """Build Part 2: Top Lid oriented upside-down on the print bed (outer roof flat on Z = 0)."""
    lid_world = build_top_lid_world()
    return (
        lid_world.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0)
        .translate((0.0, 0.0, Z_CASE_TOP_MM))
        .clean()
    )


def build_print_plate() -> cq.Workplane:
    """Build single-plate 2-part print layout (Bottom Tray + upside-down Top Lid on Z = 0)."""
    shift_y = 0.5 * (CASE_WIDTH_MM + PLATE_PART_GAP_Y_MM)
    bottom = build_bottom_tray().translate((0.0, -shift_y, 0.0))
    top = build_top_lid_print().translate((0.0, shift_y, 0.0))
    comp = cq.Compound.makeCompound([bottom.val(), top.val()])
    return cq.Workplane("XY").newObject([comp])


def build_esp32_reference_world() -> cq.Workplane:
    """Build a simplified Inland ESP32-WROOM-32E 38-pin mechanical envelope in assembled world coords."""
    # Blue carrier PCB
    pcb = _box_xyz(
        PCB_X_MIN_MM,
        PCB_X_MAX_MM,
        -PCB_HALF_WID_MM,
        PCB_HALF_WID_MM,
        Z_PCB_BOTTOM_MM,
        Z_PCB_TOP_MM,
    )
    # ESP32-WROOM-32E RF metal shield + overhanging PCB antenna
    rf_x0 = PCB_X_MIN_MM + RF_SHIELD_X_START_FROM_USB_MM
    rf_x1 = PCB_X_MIN_MM + RF_SHIELD_X_END_FROM_USB_MM
    rf = _box_xyz(
        rf_x0,
        rf_x1,
        -ANTENNA_WIDTH_MM / 2.0,
        ANTENNA_WIDTH_MM / 2.0,
        Z_PCB_TOP_MM,
        Z_RF_TOP_MM,
    )
    antenna = _box_xyz(
        rf_x1,
        ANTENNA_TIP_X_MM,
        -ANTENNA_WIDTH_MM / 2.0,
        ANTENNA_WIDTH_MM / 2.0,
        Z_PCB_TOP_MM,
        Z_PCB_TOP_MM + 0.90,
    )
    # Micro-USB receptacle
    usb = _box_xyz(
        PCB_X_MIN_MM - USB_SHELL_PROTRUSION_MM,
        PCB_X_MIN_MM + 5.20,
        -USB_SHELL_WIDTH_MM / 2.0,
        USB_SHELL_WIDTH_MM / 2.0,
        Z_PCB_TOP_MM,
        Z_PCB_TOP_MM + USB_SHELL_HEIGHT_MM,
    )
    # Two rows of 19 downward male header pins (bounding prisms)
    board = pcb.union(rf).union(antenna).union(usb)
    pin_x0 = PCB_X_MIN_MM + PIN_X_START_FROM_USB_MM
    pin_x1 = PCB_X_MIN_MM + PIN_X_END_FROM_USB_MM
    for sign in (-1.0, 1.0):
        yc = sign * PIN_ROW_Y_OFFSET_MM
        hdr = _box_xyz(
            pin_x0,
            pin_x1,
            yc - PIN_SHROUD_HALF_WIDTH_MM,
            yc + PIN_SHROUD_HALF_WIDTH_MM,
            Z_PCB_BOTTOM_MM - PIN_DEPTH_BELOW_PCB_MM,
            Z_PCB_BOTTOM_MM,
        )
        board = board.union(hdr)

    # EN (+Y) and Boot (-Y) tactile switches
    btn_x = PCB_X_MIN_MM + EN_BOOT_X_FROM_USB_MM
    for sign in (-1.0, 1.0):
        by = sign * EN_BOOT_Y_OFFSET_MM
        sw = _box_xyz(
            btn_x - 1.80,
            btn_x + 1.80,
            by - 1.50,
            by + 1.50,
            Z_PCB_TOP_MM,
            Z_PCB_TOP_MM + BUTTON_HEIGHT_ABOVE_PCB_MM,
        )
        board = board.union(sw)

    return board.clean()


def build_assembly_model() -> cq.Workplane:
    """Build 2-part closed assembly compound (Bottom Tray on Z = 0 + Top Lid snapped on)."""
    bottom = build_bottom_tray()
    top = build_top_lid_world()
    comp = cq.Compound.makeCompound([bottom.val(), top.val()])
    return cq.Workplane("XY").newObject([comp])


def inspect_part(part: cq.Workplane, name: str) -> dict[str, object]:
    """Compute bounding box, solid validity, build-volume fit, and estimated PLA mass."""
    solids = part.solids().vals()
    bb = part.val().BoundingBox()
    x_len = bb.xmax - bb.xmin
    y_len = bb.ymax - bb.ymin
    z_len = bb.zmax - bb.zmin
    vol_mm3 = sum(float(s.Volume()) for s in solids)
    # Thin-walled 2.0 mm PLA shells are mostly solid perimeters (~95% effective fill)
    est_pla_g = vol_mm3 * PLA_DENSITY_G_PER_MM3 * 0.95
    fits = (
        x_len <= A1_MINI_BUILD_VOLUME_MM[0]
        and y_len <= A1_MINI_BUILD_VOLUME_MM[1]
        and z_len <= A1_MINI_BUILD_VOLUME_MM[2]
    )
    return {
        "name": name,
        "solid_count": len(solids),
        "all_valid": all(s.isValid() for s in solids),
        "x_len_mm": x_len,
        "y_len_mm": y_len,
        "z_len_mm": z_len,
        "z_min_mm": bb.zmin,
        "z_max_mm": bb.zmax,
        "volume_mm3": vol_mm3,
        "estimated_pla_g": est_pla_g,
        "fits_a1_mini": fits,
    }


def export_stl(part: cq.Workplane, out_path: Path) -> Path:
    """Export a CadQuery Workplane to a binary STL file."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(
        part,
        str(out_path),
        exportType="STL",
        tolerance=DEFAULT_STL_TOLERANCE_MM,
        angularTolerance=DEFAULT_STL_ANGULAR_TOLERANCE_RAD,
    )
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build and export the Inland ESP32-WROOM-32E Two-Piece Snap-Fit Case."
    )
    parser.add_argument("--check", action="store_true", help="Verify CAD geometry without writing STL files.")
    parser.add_argument("--bottom-only", action="store_true", help="Export only Bottom Tray STL.")
    parser.add_argument("--top-only", action="store_true", help="Export only Top Lid (print orientation) STL.")
    parser.add_argument("--plate-only", action="store_true", help="Export only combined 2-part print plate STL.")
    parser.add_argument("--assembly-only", action="store_true", help="Export only closed assembly STL.")
    parser.add_argument("--output", type=Path, help="Optional output STL path for single-target export.")
    args = parser.parse_args()

    validate_parameters()
    parts = {
        "bottom": build_bottom_tray(),
        "top": build_top_lid_print(),
        "plate": build_print_plate(),
        "assembly": build_assembly_model(),
    }

    for name, wp in parts.items():
        info = inspect_part(wp, name)
        print(
            f"[CAD] {name:10s}: solids={info['solid_count']} valid={info['all_valid']} "
            f"size={info['x_len_mm']:.2f}x{info['y_len_mm']:.2f}x{info['z_len_mm']:.2f} mm "
            f"z=[{info['z_min_mm']:.2f}, {info['z_max_mm']:.2f}] "
            f"vol={info['volume_mm3']:.1f} mm^3 est_pla={info['estimated_pla_g']:.1f} g"
        )

    if args.check:
        return

    single_flags = [
        ("bottom", args.bottom_only, BOTTOM_STL_NAME),
        ("top", args.top_only, TOP_STL_NAME),
        ("plate", args.plate_only, PLATE_STL_NAME),
        ("assembly", args.assembly_only, ASSEMBLY_STL_NAME),
    ]
    selected = [item for item in single_flags if item[1]]
    if len(selected) > 1:
        raise SystemExit("Select at most one --*-only flag at a time.")

    if selected:
        key, _, default_name = selected[0]
        dest = args.output if args.output is not None else MODEL_DIR / default_name
        export_stl(parts[key], dest)
        print(f"Exported {dest}")
        return

    for key, _, default_name in single_flags:
        dest = MODEL_DIR / default_name
        export_stl(parts[key], dest)
        print(f"Exported {dest}")


if __name__ == "__main__":
    main()
