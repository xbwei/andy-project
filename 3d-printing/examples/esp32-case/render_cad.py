"""Deterministic multi-angle Z-buffered CAD/STL renderer for the ESP32-WROOM-32E Case.

Rasterizes the ACTUAL exported binary STL meshes (`esp32_case_bottom.stl`,
`esp32_case_top.stl`, `esp32_case_plate.stl`) together with a procedural
Inland ESP32-WROOM-32E 38-pin reference board using an exact per-pixel NumPy
Z-buffer renderer.

Run via:
  uv run --python 3.11 --with-requirements 3d-printing/requirements.txt \
    --with pillow python 3d-printing/examples/esp32-case/render_cad.py
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

MODEL_DIR = Path(__file__).resolve().parent
RENDERS_DIR = MODEL_DIR / "renders"
if str(MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_DIR))

import esp32_case as ec  # noqa: E402

# Clean two-tone PLA colors + Inland ESP32-WROOM-32E hardware colors
COLOR_BOTTOM_PLA = np.array([0.16, 0.44, 0.86])  # Crisp cobalt blue tray
COLOR_TOP_PLA = np.array([0.92, 0.94, 0.97])  # Clean frost white lid
COLOR_PCB_BLUE = np.array([0.08, 0.27, 0.56])  # Inland blue PCB
COLOR_RF_SILVER = np.array([0.78, 0.80, 0.84])  # ESP32-WROOM-32E shield & USB
COLOR_ANTENNA_DARK = np.array([0.13, 0.14, 0.17])  # Black PCB trace antenna & header plastic
COLOR_CHIP_DARK = np.array([0.16, 0.17, 0.20])  # CP2102 / AMS1117 ICs
COLOR_BUTTON_CAP = np.array([0.85, 0.87, 0.90])  # EN & Boot tactile switches
COLOR_PIN_SILVER = np.array([0.72, 0.75, 0.79])  # 38 downward header pins
COLOR_LED_RED = np.array([0.96, 0.18, 0.16])  # Glowing red power LED
BG_RGB = np.array([0.95, 0.965, 0.985])


def _box_mesh(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
) -> trimesh.Trimesh:
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)])
    return b


def _build_esp32_visual_meshes(z_offset: float = 0.0) -> list[tuple[trimesh.Trimesh, np.ndarray]]:
    """Build procedural Inland ESP32-WROOM-32E (38-pin) visual reference meshes."""
    meshes: list[tuple[trimesh.Trimesh, np.ndarray]] = []

    def add(m: trimesh.Trimesh, color: np.ndarray) -> None:
        if abs(z_offset) > 1e-9:
            m = m.copy()
            m.apply_translation([0.0, 0.0, z_offset])
        meshes.append((m, color))

    # 1. Blue carrier PCB
    add(
        _box_mesh(
            ec.PCB_X_MIN_MM,
            ec.PCB_X_MAX_MM,
            -ec.PCB_HALF_WID_MM,
            ec.PCB_HALF_WID_MM,
            ec.Z_PCB_BOTTOM_MM,
            ec.Z_PCB_TOP_MM,
        ),
        COLOR_PCB_BLUE,
    )
    # 2. Metal ESP32-WROOM-32E RF shield + black overhanging antenna
    rf_x0 = ec.PCB_X_MIN_MM + ec.RF_SHIELD_X_START_FROM_USB_MM
    rf_x1 = ec.PCB_X_MIN_MM + ec.RF_SHIELD_X_END_FROM_USB_MM
    add(
        _box_mesh(rf_x0, rf_x1, -9.0, 9.0, ec.Z_PCB_TOP_MM, ec.Z_RF_TOP_MM),
        COLOR_RF_SILVER,
    )
    add(
        _box_mesh(rf_x1, ec.ANTENNA_TIP_X_MM, -9.0, 9.0, ec.Z_PCB_TOP_MM, ec.Z_PCB_TOP_MM + 0.9),
        COLOR_ANTENNA_DARK,
    )
    # 3. Micro-USB receptacle
    add(
        _box_mesh(
            ec.PCB_X_MIN_MM - ec.USB_SHELL_PROTRUSION_MM,
            ec.PCB_X_MIN_MM + 5.2,
            -ec.USB_SHELL_WIDTH_MM / 2.0,
            ec.USB_SHELL_WIDTH_MM / 2.0,
            ec.Z_PCB_TOP_MM,
            ec.Z_PCB_TOP_MM + ec.USB_SHELL_HEIGHT_MM,
        ),
        COLOR_RF_SILVER,
    )
    # 4. EN (+Y) and Boot (-Y) tactile switches (body + actuator)
    btn_x = ec.PCB_X_MIN_MM + ec.EN_BOOT_X_FROM_USB_MM
    for sign in (-1.0, 1.0):
        by = sign * ec.EN_BOOT_Y_OFFSET_MM
        add(
            _box_mesh(
                btn_x - 1.8, btn_x + 1.8, by - 1.5, by + 1.5, ec.Z_PCB_TOP_MM, ec.Z_PCB_TOP_MM + 1.6
            ),
            COLOR_CHIP_DARK,
        )
        add(
            _box_mesh(
                btn_x - 0.9,
                btn_x + 0.9,
                by - 0.9,
                by + 0.9,
                ec.Z_PCB_TOP_MM + 1.6,
                ec.Z_PCB_TOP_MM + ec.BUTTON_HEIGHT_ABOVE_PCB_MM,
            ),
            COLOR_BUTTON_CAP,
        )
    # 5. CP2102 USB bridge, AMS1117 regulator, and red power LED
    add(
        _box_mesh(
            ec.PCB_X_MIN_MM + 10.0,
            ec.PCB_X_MIN_MM + 15.0,
            -2.5,
            2.5,
            ec.Z_PCB_TOP_MM,
            ec.Z_PCB_TOP_MM + 1.2,
        ),
        COLOR_CHIP_DARK,
    )
    add(
        _box_mesh(
            ec.PCB_X_MIN_MM + 19.0,
            ec.PCB_X_MIN_MM + 24.5,
            -3.0,
            3.0,
            ec.Z_PCB_TOP_MM,
            ec.Z_PCB_TOP_MM + 1.8,
        ),
        COLOR_CHIP_DARK,
    )
    add(
        _box_mesh(
            ec.LED_WINDOW_X_CENTER_MM - 1.2,
            ec.LED_WINDOW_X_CENTER_MM + 1.2,
            ec.LED_WINDOW_Y_CENTER_MM - 0.8,
            ec.LED_WINDOW_Y_CENTER_MM + 0.8,
            ec.Z_PCB_TOP_MM,
            ec.Z_PCB_TOP_MM + 1.1,
        ),
        COLOR_LED_RED,
    )
    # 6. Two rows of 19 downward male header pins (plastic shroud + 19 silver pins each)
    pin_x0 = ec.PCB_X_MIN_MM + ec.PIN_X_START_FROM_USB_MM
    pin_x1 = ec.PCB_X_MIN_MM + ec.PIN_X_END_FROM_USB_MM
    for sign in (-1.0, 1.0):
        yc = sign * ec.PIN_ROW_Y_OFFSET_MM
        add(
            _box_mesh(
                pin_x0,
                pin_x1,
                yc - ec.PIN_SHROUD_HALF_WIDTH_MM,
                yc + ec.PIN_SHROUD_HALF_WIDTH_MM,
                ec.Z_PCB_BOTTOM_MM - 2.54,
                ec.Z_PCB_BOTTOM_MM,
            ),
            COLOR_ANTENNA_DARK,
        )
        for i in range(19):
            px = pin_x0 + 1.27 + i * 2.54
            add(
                _box_mesh(
                    px - 0.32,
                    px + 0.32,
                    yc - 0.32,
                    yc + 0.32,
                    ec.Z_PCB_BOTTOM_MM - ec.PIN_DEPTH_BELOW_PCB_MM,
                    ec.Z_PCB_BOTTOM_MM - 2.54,
                ),
                COLOR_PIN_SILVER,
            )

    return meshes


def _rasterize_scene(
    scene_meshes: list[tuple[trimesh.Trimesh, np.ndarray]],
    *,
    width: int = 720,
    height: int = 520,
    cam_azim_deg: float = -135.0,
    cam_elev_deg: float = 28.0,
    target: tuple[float, float, float] = (0.0, 0.0, 10.0),
    cam_dist: float = 190.0,
    fov_deg: float = 26.0,
) -> Image.Image:
    """Exact per-pixel Z-buffered perspective triangle rasterizer with 2x SSAA."""
    ss = 2
    w_ss, h_ss = width * ss, height * ss

    az = math.radians(cam_azim_deg)
    el = math.radians(cam_elev_deg)
    tgt = np.array(target, dtype=np.float64)
    cam_dir = np.array(
        [math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)],
        dtype=np.float64,
    )
    cam_pos = tgt + cam_dist * cam_dir
    forward = -cam_dir
    up_ref = np.array([0.0, 0.0, 1.0]) if abs(forward[2]) < 0.99 else np.array([0.0, 1.0, 0.0])
    right = np.cross(forward, up_ref)
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    up /= np.linalg.norm(up)

    l_key = 0.45 * right + 0.65 * up - 0.70 * forward
    l_key /= np.linalg.norm(l_key)
    l_fill = -0.65 * right + 0.35 * up - 0.40 * forward
    l_fill /= np.linalg.norm(l_fill)
    l_rim = 0.10 * right + 0.80 * up + 0.50 * forward
    l_rim /= np.linalg.norm(l_rim)

    focal = 0.5 * h_ss / math.tan(math.radians(fov_deg * 0.5))
    color_buf = np.broadcast_to(BG_RGB, (h_ss, w_ss, 3)).copy()
    z_buf = np.full((h_ss, w_ss), np.inf, dtype=np.float64)

    for mesh, base_rgb in scene_meshes:
        verts = np.asarray(mesh.vertices, dtype=np.float64)
        faces = np.asarray(mesh.faces, dtype=np.int64)
        normals = np.asarray(mesh.face_normals, dtype=np.float64)
        if len(faces) == 0:
            continue

        rel = verts - cam_pos[None, :]
        cx = rel @ right
        cy = rel @ up
        cz = rel @ forward

        sx = focal * (cx / cz) + (w_ss * 0.5)
        sy = -focal * (cy / cz) + (h_ss * 0.5)

        f0, f1, f2 = faces[:, 0], faces[:, 1], faces[:, 2]
        x0, y0, z0 = sx[f0], sy[f0], cz[f0]
        x1, y1, z1 = sx[f1], sy[f1], cz[f1]
        x2, y2, z2 = sx[f2], sy[f2], cz[f2]

        view_dir = -forward
        ndotv = normals @ view_dir
        n_eff = np.where((ndotv < 0)[:, None], -normals, normals)
        d_key = np.clip(n_eff @ l_key, 0.0, 1.0)
        d_fill = np.clip(n_eff @ l_fill, 0.0, 1.0)
        d_rim = np.clip(n_eff @ l_rim, 0.0, 1.0)
        half_vec = l_key + view_dir
        half_vec /= np.linalg.norm(half_vec)
        spec = np.clip(n_eff @ half_vec, 0.0, 1.0) ** 28

        lit = np.clip(0.32 + 0.56 * d_key + 0.22 * d_fill + 0.10 * d_rim, 0.0, 1.12)
        tri_colors = np.clip(base_rgb[None, :] * lit[:, None] + 0.10 * spec[:, None], 0.0, 1.0)

        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        valid = (np.abs(area) > 1e-4) & (z0 > 1.0) & (z1 > 1.0) & (z2 > 1.0)

        for i in np.nonzero(valid)[0]:
            ax0, ay0, az0 = x0[i], y0[i], z0[i]
            ax1, ay1, az1 = x1[i], y1[i], z1[i]
            ax2, ay2, az2 = x2[i], y2[i], z2[i]
            a_tri = area[i]

            min_x = max(0, int(math.floor(min(ax0, ax1, ax2))))
            max_x = min(w_ss - 1, int(math.ceil(max(ax0, ax1, ax2))))
            min_y = max(0, int(math.floor(min(ay0, ay1, ay2))))
            max_y = min(h_ss - 1, int(math.ceil(max(ay0, ay1, ay2))))
            if min_x > max_x or min_y > max_y:
                continue

            px = np.arange(min_x, max_x + 1, dtype=np.float64)[None, :] + 0.5
            py = np.arange(min_y, max_y + 1, dtype=np.float64)[:, None] + 0.5

            inv_a = 1.0 / a_tri
            w0 = ((ax1 - px) * (ay2 - py) - (ax2 - px) * (ay1 - py)) * inv_a
            w1 = ((ax2 - px) * (ay0 - py) - (ax0 - px) * (ay2 - py)) * inv_a
            w2 = 1.0 - w0 - w1

            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not np.any(inside):
                continue

            z_interp = w0 * az0 + w1 * az1 + w2 * az2
            z_slice = z_buf[min_y : max_y + 1, min_x : max_x + 1]
            closer = inside & (z_interp < z_slice)
            if not np.any(closer):
                continue

            z_slice[closer] = z_interp[closer]
            color_buf[min_y : max_y + 1, min_x : max_x + 1][closer] = tri_colors[i]

    img_ss = Image.fromarray((np.clip(color_buf, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGB")
    return img_ss.resize((width, height), resample=Image.Resampling.LANCZOS)


def _get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _compose_plate(
    panels: list[tuple[Image.Image, str]],
    suptitle: str,
    output_path: Path,
) -> Path:
    n = len(panels)
    pw, ph = panels[0][0].size
    pad = 22
    header_h = 60
    sub_h = 32
    total_w = n * pw + (n + 1) * pad
    total_h = header_h + sub_h + ph + pad

    canvas = Image.new("RGB", (total_w, total_h), color=(242, 246, 251))
    draw = ImageDraw.Draw(canvas)
    f_title = _get_font(21, bold=True)
    f_sub = _get_font(15, bold=True)

    tb = draw.textbbox((0, 0), suptitle, font=f_title)
    draw.text(((total_w - (tb[2] - tb[0])) // 2, 16), suptitle, fill=(15, 23, 42), font=f_title)

    for idx, (img, label) in enumerate(panels):
        x0 = pad + idx * (pw + pad)
        y0 = header_h + sub_h
        lb = draw.textbbox((0, 0), label, font=f_sub)
        draw.text((x0 + (pw - (lb[2] - lb[0])) // 2, header_h + 4), label, fill=(51, 65, 85), font=f_sub)
        canvas.paste(img, (x0, y0))
        draw.rectangle([x0, y0, x0 + pw - 1, y0 + ph - 1], outline=(203, 213, 225), width=2)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path)
    return output_path


def _top_print_to_world_mesh(top_print: trimesh.Trimesh) -> trimesh.Trimesh:
    """Transform exported upside-down Top Lid STL back to assembled world coordinates."""
    m = top_print.copy()
    t1 = np.eye(4)
    t1[2, 3] = -ec.Z_CASE_TOP_MM
    rx = np.eye(4)
    rx[1, 1] = -1.0
    rx[2, 2] = -1.0
    m.apply_transform(rx @ t1)
    return m


def render_all() -> list[Path]:
    """Generate three multi-angle CAD/STL verification plates."""
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    bottom_mesh = trimesh.load(str(MODEL_DIR / ec.BOTTOM_STL_NAME), process=False)
    top_print_mesh = trimesh.load(str(MODEL_DIR / ec.TOP_STL_NAME), process=False)
    top_world_mesh = _top_print_to_world_mesh(top_print_mesh)

    esp32_closed = _build_esp32_visual_meshes(z_offset=0.0)
    closed_scene = [
        (bottom_mesh, COLOR_BOTTOM_PLA),
        (top_world_mesh, COLOR_TOP_PLA),
        *esp32_closed,
    ]

    # Plate 1: Assembled 3/4 views showing EN/Boot button gaps, USB notch, LED, vents & snap windows
    p1_left = _rasterize_scene(
        closed_scene,
        cam_azim_deg=-138.0,
        cam_elev_deg=32.0,
        target=(0.0, 0.0, 10.0),
        cam_dist=165.0,
    )
    p1_top = _rasterize_scene(
        closed_scene,
        cam_azim_deg=-90.0,
        cam_elev_deg=82.0,
        target=(0.0, 0.0, 10.0),
        cam_dist=165.0,
    )
    out1 = _compose_plate(
        [
            (p1_left, "Assembled 3/4 (USB Notch, EN/Boot Gaps, Side Snap Windows)"),
            (p1_top, "Top View (EN & Boot Cutouts, Red LED Window, Cooling Vents)"),
        ],
        "Inland ESP32-WROOM-32E Snap-Fit Case — Assembled Overview",
        RENDERS_DIR / "render_hero_3quarter.png",
    )

    # Plate 2: Exploded stack + Front USB-end inspection
    esp32_mid = _build_esp32_visual_meshes(z_offset=16.0)
    top_exploded = top_world_mesh.copy()
    top_exploded.apply_translation([0.0, 0.0, 32.0])
    exploded_scene = [
        (bottom_mesh, COLOR_BOTTOM_PLA),
        *esp32_mid,
        (top_exploded, COLOR_TOP_PLA),
    ]
    p2_exp = _rasterize_scene(
        exploded_scene,
        cam_azim_deg=-130.0,
        cam_elev_deg=24.0,
        target=(0.0, 0.0, 24.0),
        cam_dist=215.0,
    )
    p2_usb = _rasterize_scene(
        closed_scene,
        cam_azim_deg=180.0,
        cam_elev_deg=14.0,
        target=(-12.0, 0.0, 11.0),
        cam_dist=145.0,
    )
    out2 = _compose_plate(
        [
            (p2_exp, "Exploded Stack (Pin Chamber, 38-Pin ESP32, 4 Snap Arms)"),
            (p2_usb, "Front Micro-USB End View (15.4 x 8.6 mm Relief Opening)"),
        ],
        "Inland ESP32-WROOM-32E Snap-Fit Case — Internals & USB Port",
        RENDERS_DIR / "render_exploded_internals.png",
    )

    # Plate 3: Support-free print bed orientation (Bottom Tray + upside-down Top Lid on Z = 0)
    shift_y = 0.5 * (ec.CASE_WIDTH_MM + ec.PLATE_PART_GAP_Y_MM)
    b_plate = bottom_mesh.copy()
    b_plate.apply_translation([0.0, -shift_y, 0.0])
    t_plate = top_print_mesh.copy()
    t_plate.apply_translation([0.0, shift_y, 0.0])
    plate_scene = [
        (b_plate, COLOR_BOTTOM_PLA),
        (t_plate, COLOR_TOP_PLA),
    ]
    p3_iso = _rasterize_scene(
        plate_scene,
        cam_azim_deg=-130.0,
        cam_elev_deg=34.0,
        target=(0.0, 0.0, 7.0),
        cam_dist=220.0,
    )
    p3_side = _rasterize_scene(
        plate_scene,
        cam_azim_deg=-45.0,
        cam_elev_deg=26.0,
        target=(0.0, 0.0, 7.0),
        cam_dist=220.0,
    )
    out3 = _compose_plate(
        [
            (p3_iso, "Print Plate 3/4 (Both Parts Flat on Z = 0, Zero Supports)"),
            (p3_side, "Rear 3/4 (Internal Support Rails & 45 deg Snap Barbs)"),
        ],
        "Inland ESP32-WROOM-32E Snap-Fit Case — Support-Free Print Bed Layout",
        RENDERS_DIR / "render_print_plate.png",
    )

    return [out1, out2, out3]


if __name__ == "__main__":
    paths = render_all()
    for p in paths:
        print(f"Rendered {p}")
