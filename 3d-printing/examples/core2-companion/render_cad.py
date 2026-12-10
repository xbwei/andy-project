"""Deterministic multi-angle Z-buffered CAD/STL renderer for Core2 Desktop Companion.

Rasterizes the ACTUAL exported binary STL meshes (`core2_companion_blue_head.stl`,
`core2_companion_white_base.stl`) together with M5Stack Core2 for AWS mechanical
geometry using an exact per-pixel NumPy Z-buffer renderer (zero painter's-algorithm
bleed). Every pixel comes mathematically from the exported 3D triangle meshes.

Run via:
  uv run --python 3.11 --with-requirements 3d-printing/requirements.txt \
    --with pillow python 3d-printing/examples/core2-companion/render_cad.py
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

import cadquery as cq
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import trimesh

MODEL_DIR = Path(__file__).resolve().parent
RENDERS_DIR = MODEL_DIR / "renders"
if str(MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_DIR))

import core2_companion as cc  # noqa: E402

# Bambu PLA Basic colors + Core2 AWS hardware colors (linear 0..1 RGB)
COLOR_BLUE_PLA = np.array([0.11, 0.43, 0.90])  # Bambu PLA Basic Blue (10601)
COLOR_WHITE_PLA = np.array([0.93, 0.94, 0.96])  # Bambu PLA Basic Jade White (10100)
COLOR_CORE2_ORANGE = np.array([0.95, 0.56, 0.12])  # Core2 for AWS orange top housing
COLOR_CORE2_BLACK = np.array([0.17, 0.19, 0.22])  # AWS M5GO Bottom2 dark housing
COLOR_CORE2_GLASS = np.array([0.07, 0.08, 0.11])  # Front capacitive black glass
COLOR_CORE2_LED = np.array([0.62, 0.88, 1.00])  # Side translucent LED diffuser bars
COLOR_CORE2_GOLD = np.array([0.88, 0.72, 0.24])  # Brass M3 nut & Pogo pins
COLOR_CORE2_SILVER = np.array([0.74, 0.76, 0.80])  # Corner hex screws & USB shield
COLOR_PORT_RED = np.array([0.82, 0.16, 0.16])  # Port A (Red Grove)
COLOR_PORT_BLUE = np.array([0.14, 0.45, 0.86])  # Port C (Blue Grove)
COLOR_PORT_DARK = np.array([0.10, 0.11, 0.13])  # Recessed port/grille cavities
COLOR_FACE_CYAN = np.array([0.42, 0.85, 1.00])  # Cute cyan expression on Core2 screen
COLOR_TOUCH_RING = np.array([0.36, 0.40, 0.46])  # Subtle A/B/C capacitive circles
COLOR_USBC = np.array([0.16, 0.17, 0.20])  # USB-C plug & cable reference
BG_RGB = np.array([0.95, 0.965, 0.985])  # Clean light studio background


def _device_transform_matrix(
    tilt_deg: float = cc.TILT_ANGLE_DEG,
    slide_z_dev: float = 0.0,
) -> np.ndarray:
    """4x4 homogeneous transform from Core2 device frame to assembled world frame."""
    t1 = np.eye(4)
    t1[1, 3] = cc.HEAD_SEAT_Y_MM
    t1[2, 3] = -cc.HEAD_Z_REAR_MM + slide_z_dev

    ang = math.radians(90.0 - tilt_deg)
    rx = np.eye(4)
    rx[1, 1] = math.cos(ang)
    rx[1, 2] = -math.sin(ang)
    rx[2, 1] = math.sin(ang)
    rx[2, 2] = math.cos(ang)

    t2 = np.eye(4)
    t2[2, 3] = cc.BASE_REAR_SEAT_Z_MM
    return t2 @ rx @ t1


def _blue_head_print_to_device_matrix() -> np.ndarray:
    """Inverse of `device_wp_to_blue_head_print`: maps print STL back to device frame."""
    t1 = np.eye(4)
    t1[2, 3] = -cc.HEAD_Z_FRONT_MM
    rx = np.eye(4)
    rx[1, 1] = -1.0
    rx[2, 2] = -1.0
    return rx @ t1


def _cq_to_trimesh(wp: cq.Workplane, tol: float = 0.08) -> trimesh.Trimesh:
    """Tessellate a CadQuery Workplane directly into a trimesh without disk I/O."""
    verts, tris = wp.val().tessellate(tol)
    v_arr = np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64)
    f_arr = np.array(tris, dtype=np.int64)
    return trimesh.Trimesh(vertices=v_arr, faces=f_arr, process=False)


def _build_core2_visual_meshes(dev_to_world: np.ndarray) -> list[tuple[trimesh.Trimesh, np.ndarray]]:
    """Build a 100% deterministic procedural M5Stack Core2 for AWS hardware reference mesh.

    Constructed exclusively from the official K010-AWS mechanical coordinates (no
    machine-local cache or external files) so renders are identically reproducible on
    any fresh checkout.
    """
    meshes: list[tuple[trimesh.Trimesh, np.ndarray]] = []

    def add_mesh(m: trimesh.Trimesh, color: np.ndarray) -> None:
        mc = m.copy()
        mc.apply_transform(dev_to_world)
        meshes.append((mc, color))

    def add_box(
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        color: np.ndarray,
    ) -> None:
        b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
        b.apply_translation([0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)])
        add_mesh(b, color)

    # 1. Orange Core2 top shell (Z_dev = 8.0 .. 23.5 mm, R = 5.0 mm, R1 front fillet)
    orange_wp = cc._rounded_rect_xy(
        cc.CORE2_WIDTH_MM, cc.CORE2_HEIGHT_MM, cc.CORE2_CORNER_RADIUS_MM, 8.0, 15.5
    ).edges(">Z").fillet(cc.CORE2_FRONT_FILLET_MM)
    add_mesh(_cq_to_trimesh(orange_wp), COLOR_CORE2_ORANGE)

    # 2. Dark gray/black AWS M5GO Bottom2 housing (Z_dev = 0.0 .. 8.0 mm, R = 5.0 mm)
    bottom_wp = cc._rounded_rect_xy(
        cc.CORE2_WIDTH_MM, cc.CORE2_HEIGHT_MM, cc.CORE2_CORNER_RADIUS_MM, 0.0, 8.0
    ).edges("<Z").chamfer(0.8)
    add_mesh(_cq_to_trimesh(bottom_wp), COLOR_CORE2_BLACK)

    # 3. Left & Right translucent RGB LED diffuser bars (Y = -19.73 .. +19.73, Z = 3.55 .. 8.0)
    add_box(-27.08, -26.4, -19.73, 19.73, 3.55, 8.0, COLOR_CORE2_LED)
    add_box(26.4, 27.08, -19.73, 19.73, 3.55, 8.0, COLOR_CORE2_LED)

    # 4. Left side (-X = -27.0): Port A (Red Grove), USB-C, Power button
    add_box(-27.12, -26.6, -19.1, -8.9, 11.8, 17.0, COLOR_PORT_RED)
    add_box(-27.12, -26.6, -4.5, 4.5, 13.7, 17.0, COLOR_PORT_DARK)
    add_box(-27.12, -26.6, 9.4, 16.6, 10.4, 20.0, COLOR_PORT_DARK)
    add_box(-27.20, -26.8, 10.2, 15.8, 11.4, 17.2, COLOR_CORE2_ORANGE)

    # 5. Right side (+X = +27.0): 22-hole speaker grille
    for row_z, xs in (
        (13.5, np.linspace(-7.1, 16.9, 9)),
        (15.5, np.linspace(-5.6, 15.4, 8)),
        (17.5, np.linspace(-7.1, 16.9, 9)),
    ):
        for sy in xs:
            add_box(26.8, 27.12, float(sy) - 0.45, float(sy) + 0.45, row_z - 0.45, row_z + 0.45, COLOR_PORT_DARK)

    # 6. Top side (+Y = +27.0): Port B (Black Grove) and Port C (Blue Grove)
    add_box(-14.1, -3.9, 26.6, 27.12, 1.5, 6.5, COLOR_PORT_DARK)
    add_box(3.9, 14.1, 26.6, 27.12, 1.5, 6.5, COLOR_PORT_BLUE)

    # 7. Bottom side (-Y = -27.0): microSD slot, PDM Microphone slots, Reset button
    add_box(-12.9, -0.3, -27.12, -26.6, 14.8, 16.4, COLOR_PORT_DARK)
    add_box(5.0, 6.0, -27.12, -26.6, 10.0, 13.0, COLOR_PORT_DARK)
    add_box(7.0, 8.0, -27.12, -26.6, 10.0, 13.0, COLOR_PORT_DARK)
    add_box(6.2, 7.2, -27.12, -26.6, 15.7, 16.7, COLOR_PORT_DARK)
    add_box(10.9, 18.9, -27.12, -26.6, 12.9, 19.5, COLOR_PORT_DARK)

    # 8. Back face (Z_dev = 0.0): 2x2 LEGO studs, 6 Technic holes, M3 brass nut, 4 Pogo pins, 4 corner screws
    add_box(-10.5, 10.5, -10.5, 10.5, -0.08, 0.2, COLOR_PORT_DARK)
    for lx in (-4.0, 4.0):
        for ly in (-4.0, 4.0):
            stud = trimesh.creation.cylinder(radius=2.4, height=0.35, sections=20)
            stud.apply_translation([lx, ly, -0.15])
            add_mesh(stud, COLOR_CORE2_BLACK)
    for tx in (-16.0, 16.0):
        for ty in (-8.0, 0.0, 8.0):
            hole = trimesh.creation.cylinder(radius=2.45, height=0.25, sections=20)
            hole.apply_translation([tx, ty, -0.06])
            add_mesh(hole, COLOR_PORT_DARK)
    nut = trimesh.creation.cylinder(radius=2.6, height=0.25, sections=20)
    nut.apply_translation([0.0, 22.5, -0.08])
    add_mesh(nut, COLOR_CORE2_GOLD)
    for px in (-3.8, -1.3, 1.3, 3.8):
        pin = trimesh.creation.cylinder(radius=0.85, height=0.28, sections=14)
        pin.apply_translation([px, -20.5, -0.08])
        add_mesh(pin, COLOR_CORE2_GOLD)
    for sx in (-22.0, 22.0):
        for sy in (-22.0, 22.0):
            screw = trimesh.creation.cylinder(radius=1.9, height=0.22, sections=16)
            screw.apply_translation([sx, sy, -0.06])
            add_mesh(screw, COLOR_CORE2_SILVER)

    # 9. Front black capacitive glass panel (51.02 x 51.02 mm, R = 3.5 mm)
    glass_wp = cc._rounded_rect_xy(
        cc.CORE2_GLASS_SIZE_MM,
        cc.CORE2_GLASS_SIZE_MM,
        cc.CORE2_GLASS_CORNER_RADIUS_MM,
        23.20,
        0.35,
    )
    add_mesh(_cq_to_trimesh(glass_wp), COLOR_CORE2_GLASS)

    # Minimalist cyan eyes + smile + 3 touch button circles for realistic front reference
    for ex in (-9.2, 9.2):
        eye = trimesh.creation.cylinder(radius=2.9, height=0.14, sections=24)
        eye.apply_scale([1.0, 1.5, 1.0])
        eye.apply_translation([ex, 5.8, 23.62])
        add_mesh(eye, COLOR_FACE_CYAN)

    for a_deg in np.linspace(-52, 52, 13):
        rad = math.radians(a_deg)
        sx = 6.8 * math.sin(rad)
        sy = -1.5 - 3.6 * math.cos(rad)
        dot = trimesh.creation.cylinder(radius=1.15, height=0.14, sections=16)
        dot.apply_translation([sx, sy, 23.62])
        add_mesh(dot, COLOR_FACE_CYAN)

    for bx in (-14.5, 0.0, 14.5):
        btn = trimesh.creation.cylinder(radius=2.0, height=0.12, sections=20)
        btn.apply_translation([bx, -19.2, 23.60])
        add_mesh(btn, COLOR_TOUCH_RING)

    return meshes


def _build_usbc_plug_mesh(dev_to_world: np.ndarray) -> trimesh.Trimesh:
    """Build realistic USB-C plug housing + cable strain relief on Left (-X) port."""
    plug = trimesh.creation.box(extents=[16.0, 12.4, 7.0])
    plug.apply_translation([-27.0 - 8.2, 0.0, 15.35])
    strain = trimesh.creation.cylinder(radius=2.6, height=9.0, sections=18)
    strain.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2.0, [0, 1, 0]))
    strain.apply_translation([-27.0 - 20.5, 0.0, 15.35])
    cable = trimesh.creation.cylinder(radius=1.8, height=18.0, sections=16)
    cable.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2.0, [0, 1, 0]))
    cable.apply_translation([-27.0 - 33.5, 0.0, 15.35])
    comb = trimesh.util.concatenate([plug, strain, cable])
    comb.apply_transform(dev_to_world)
    return comb


def _rasterize_scene(
    scene_meshes: list[tuple[trimesh.Trimesh, np.ndarray]],
    *,
    width: int = 760,
    height: int = 620,
    cam_azim_deg: float = -125.0,
    cam_elev_deg: float = 18.0,
    target: tuple[float, float, float] = (0.0, 0.0, 42.0),
    cam_dist: float = 340.0,
    fov_deg: float = 24.0,
) -> Image.Image:
    """Exact per-pixel Z-buffered perspective triangle rasterizer with 2x SSAA."""
    # Supersample 2x for crisp anti-aliased edges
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

    # Studio 3-point lighting attached relative to camera
    l_key = (0.45 * right + 0.65 * up - 0.70 * forward)
    l_key /= np.linalg.norm(l_key)
    l_fill = (-0.65 * right + 0.35 * up - 0.40 * forward)
    l_fill /= np.linalg.norm(l_fill)
    l_rim = (0.10 * right + 0.80 * up + 0.50 * forward)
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

        # Backface check only for solid closed shells? Use two-sided abs dot for safety on official STL
        rel = verts - cam_pos[None, :]
        cx = rel @ right
        cy = rel @ up
        cz = rel @ forward  # Depth > 0 in front of camera

        # Project vertices to screen pixels
        sx = focal * (cx / cz) + (w_ss * 0.5)
        sy = -focal * (cy / cz) + (h_ss * 0.5)

        f0, f1, f2 = faces[:, 0], faces[:, 1], faces[:, 2]
        x0, y0, z0 = sx[f0], sy[f0], cz[f0]
        x1, y1, z1 = sx[f1], sy[f1], cz[f1]
        x2, y2, z2 = sx[f2], sy[f2], cz[f2]

        # Compute triangle shading (Lambert + gentle Blinn-Phong specular highlight)
        view_dir = -forward
        # Flip normal toward camera if needed (handles open surfaces cleanly)
        ndotv = normals @ view_dir
        n_eff = np.where((ndotv < 0)[:, None], -normals, normals)
        d_key = np.clip(n_eff @ l_key, 0.0, 1.0)
        d_fill = np.clip(n_eff @ l_fill, 0.0, 1.0)
        d_rim = np.clip(n_eff @ l_rim, 0.0, 1.0)
        half_vec = l_key + view_dir
        half_vec /= np.linalg.norm(half_vec)
        spec = np.clip(n_eff @ half_vec, 0.0, 1.0) ** 28

        lit = np.clip(0.30 + 0.56 * d_key + 0.22 * d_fill + 0.10 * d_rim, 0.0, 1.12)
        tri_colors = np.clip(base_rgb[None, :] * lit[:, None] + 0.10 * spec[:, None], 0.0, 1.0)

        # Signed 2D area
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        valid = (np.abs(area) > 1e-4) & (z0 > 1.0) & (z1 > 1.0) & (z2 > 1.0)

        idxs = np.nonzero(valid)[0]
        for i in idxs:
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
    """Compose 2 or 3 rendered panels into a clean titled engineering verification plate."""
    n = len(panels)
    pw, ph = panels[0][0].size
    pad = 24
    header_h = 64
    sub_h = 34
    total_w = n * pw + (n + 1) * pad
    total_h = header_h + sub_h + ph + pad

    canvas = Image.new("RGB", (total_w, total_h), color=(242, 246, 251))
    draw = ImageDraw.Draw(canvas)
    f_title = _get_font(22, bold=True)
    f_sub = _get_font(15, bold=True)

    tb = draw.textbbox((0, 0), suptitle, font=f_title)
    draw.text(((total_w - (tb[2] - tb[0])) // 2, 18), suptitle, fill=(15, 23, 42), font=f_title)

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


def _load_assembled_stl_meshes(
    slide_z_dev: float = 0.0,
) -> tuple[trimesh.Trimesh, trimesh.Trimesh]:
    """Load the ACTUAL exported printable STLs and place them in assembled world pose."""
    blue_print = trimesh.load(str(MODEL_DIR / cc.BLUE_HEAD_STL_NAME), process=False)
    white_base = trimesh.load(str(MODEL_DIR / cc.WHITE_BASE_STL_NAME), process=False)
    blue_world = blue_print.copy()
    blue_world.apply_transform(_blue_head_print_to_device_matrix())
    blue_world.apply_transform(_device_transform_matrix(slide_z_dev=slide_z_dev))
    return blue_world, white_base


def render_all() -> list[Path]:
    """Generate all four studio-quality multi-angle CAD verification render plates."""
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    blue_world, white_base = _load_assembled_stl_meshes()
    dev_to_w = _device_transform_matrix()
    core2_meshes = _build_core2_visual_meshes(dev_to_w)
    usbc_mesh = _build_usbc_plug_mesh(dev_to_w)

    assembled = [(white_base, COLOR_WHITE_PLA), (blue_world, COLOR_BLUE_PLA)] + core2_meshes
    assembled_usb = assembled + [(usbc_mesh, COLOR_USBC)]

    saved: list[Path] = []

    # 1. Hero 3/4 Views
    p1 = _compose_plate(
        [
            (
                _rasterize_scene(
                    assembled_usb,
                    width=760,
                    height=600,
                    cam_azim_deg=-124,
                    cam_elev_deg=17,
                    target=(-4.0, -2.0, 44.0),
                    cam_dist=310.0,
                ),
                "Front-Left 3/4 (USB-C Plug & Cable Clearance)",
            ),
            (
                _rasterize_scene(
                    assembled,
                    width=760,
                    height=600,
                    cam_azim_deg=-56,
                    cam_elev_deg=17,
                    target=(0.0, -2.0, 44.0),
                    cam_dist=300.0,
                ),
                "Front-Right 3/4 (Speaker & RGB LED Window)",
            ),
        ],
        "LBSocial Core2 Desktop Companion (V3 Concept-Faithful Form) — Actual Exported STL Renders",
        RENDERS_DIR / "render_hero_3quarter.png",
    )
    saved.append(p1)

    # 2. Front, Back & Top-Rear Views
    p2 = _compose_plate(
        [
            (
                _rasterize_scene(
                    assembled,
                    width=560,
                    height=540,
                    cam_azim_deg=-90,
                    cam_elev_deg=10,
                    target=(0.0, -2.0, 44.0),
                    cam_dist=310.0,
                ),
                "Front View (Clean Unbroken White Body & Blue Helmet)",
            ),
            (
                _rasterize_scene(
                    assembled,
                    width=560,
                    height=540,
                    cam_azim_deg=90,
                    cam_elev_deg=12,
                    target=(0.0, 0.0, 44.0),
                    cam_dist=310.0,
                ),
                "Back View (Open LEGO, M3 Nut, Pogo Pins)",
            ),
            (
                _rasterize_scene(
                    assembled,
                    width=560,
                    height=540,
                    cam_azim_deg=52,
                    cam_elev_deg=34,
                    target=(0.0, 0.0, 44.0),
                    cam_dist=315.0,
                ),
                "Rear-Top 3/4 (Open Port B & C Cutout)",
            ),
        ],
        "Front Bezel Clearance, Open Back (LEGO / Pogo / Cooling) & Top Port B/C Access",
        RENDERS_DIR / "render_front_back.png",
    )
    saved.append(p2)

    # 3. Left Side, Right Side & Low-Front Bottom Access Views
    p3 = _compose_plate(
        [
            (
                _rasterize_scene(
                    assembled_usb,
                    width=560,
                    height=540,
                    cam_azim_deg=-175,
                    cam_elev_deg=8,
                    target=(0.0, -2.0, 44.0),
                    cam_dist=320.0,
                ),
                "Left Side (Port A, USB-C, Power, LED Bar)",
            ),
            (
                _rasterize_scene(
                    assembled,
                    width=560,
                    height=540,
                    cam_azim_deg=-5,
                    cam_elev_deg=8,
                    target=(0.0, -2.0, 44.0),
                    cam_dist=310.0,
                ),
                "Right Side (13 deg Tilt, Speaker & LED Bar)",
            ),
            (
                _rasterize_scene(
                    assembled,
                    width=560,
                    height=540,
                    cam_azim_deg=-130,
                    cam_elev_deg=-42,
                    target=(0.0, -4.0, 20.0),
                    cam_dist=285.0,
                ),
                "Underside View (Open Bottom Cavity: microSD / Mic / Reset)",
            ),
        ],
        "Side Interface Windows & Under-Chin Access (microSD, Microphone, Reset)",
        RENDERS_DIR / "render_sides_bottom.png",
    )
    saved.append(p3)

    # 4. Exploded Assembly & Support-Free Print Orientations
    blue_exp, white_exp = _load_assembled_stl_meshes(slide_z_dev=32.0)
    core2_exp = _build_core2_visual_meshes(_device_transform_matrix(slide_z_dev=-32.0))
    exploded = [(white_exp, COLOR_WHITE_PLA), (blue_exp, COLOR_BLUE_PLA)] + core2_exp

    blue_bed = trimesh.load(str(MODEL_DIR / cc.BLUE_HEAD_STL_NAME), process=False)
    white_bed = trimesh.load(str(MODEL_DIR / cc.WHITE_BASE_STL_NAME), process=False)
    blue_bed.apply_translation([-42.0, 0.0, 0.0])
    white_bed.apply_translation([42.0, 0.0, 0.0])
    bed_scene = [(blue_bed, COLOR_BLUE_PLA), (white_bed, COLOR_WHITE_PLA)]

    p4 = _compose_plate(
        [
            (
                _rasterize_scene(
                    exploded,
                    width=760,
                    height=560,
                    cam_azim_deg=-132,
                    cam_elev_deg=20,
                    target=(0.0, -2.0, 48.0),
                    cam_dist=390.0,
                ),
                "Exploded Assembly (Slide Core2 In -> Slide Head Onto Base)",
            ),
            (
                _rasterize_scene(
                    bed_scene,
                    width=760,
                    height=560,
                    cam_azim_deg=-62,
                    cam_elev_deg=26,
                    target=(0.0, 0.0, 14.0),
                    cam_dist=360.0,
                ),
                "Print Orientations (2 Separate Color Plates, Flat on Z = 0, Zero Supports)",
            ),
        ],
        "Tool-Free Assembly Path & Support-Free Print Orientations (Bambu Lab A1 mini)",
        RENDERS_DIR / "render_exploded_print.png",
    )
    saved.append(p4)

    return saved


if __name__ == "__main__":
    for path in render_all():
        print(f"Rendered: {path}")
