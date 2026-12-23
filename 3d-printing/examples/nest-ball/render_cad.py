"""Deterministic multi-angle Z-buffered CAD/STL renderer for the 3-Inch Pokemon Nest Ball.

Rasterizes the ACTUAL exported binary STL meshes (`nest_ball_black_plate.stl`,
`nest_ball_white_plate.stl`, `nest_ball_green_plate.stl`, `nest_ball_yellow_plate.stl`)
and assembled CadQuery solids using an exact per-pixel NumPy Z-buffer renderer.

Run via:
  uv run --python 3.11 --with-requirements 3d-printing/requirements.txt \
    --with pillow python 3d-printing/examples/nest-ball/render_cad.py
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

import nest_ball as nb  # noqa: E402

# Pokemon Nest Ball PLA colors (linear 0..1 RGB)
COLOR_GREEN_PLA = np.array([0.22, 0.64, 0.30])  # Vibrant Nest Ball Green PLA
COLOR_YELLOW_PLA = np.array([0.96, 0.81, 0.22])  # Classic Nest Ball Yellow PLA
COLOR_WHITE_PLA = np.array([0.94, 0.95, 0.96])  # Bambu PLA Basic Jade White
COLOR_BLACK_PLA = np.array([0.14, 0.16, 0.18])  # Matte Charcoal/Black PLA
BG_RGB = np.array([0.95, 0.965, 0.975])  # Clean light studio backdrop

PART_COLORS: dict[str, np.ndarray] = {
    "white_bottom_dome": COLOR_WHITE_PLA,
    "white_button": COLOR_WHITE_PLA,
    "green_opener_coupler": COLOR_GREEN_PLA,
    "black_equator_core": COLOR_BLACK_PLA,
    "black_button_bezel": COLOR_BLACK_PLA,
    "green_1": COLOR_GREEN_PLA,
    "green_2": COLOR_GREEN_PLA,
    "green_3": COLOR_GREEN_PLA,
    "yellow_1": COLOR_YELLOW_PLA,
    "yellow_2": COLOR_YELLOW_PLA,
}


def _cq_to_trimesh(wp: cq.Workplane, tol: float = 0.05) -> trimesh.Trimesh:
    """Tessellate a CadQuery Workplane directly into a trimesh."""
    verts, tris = wp.val().tessellate(tol)
    v_arr = np.array([[v.x, v.y, v.z] for v in verts], dtype=np.float64)
    f_arr = np.array(tris, dtype=np.int64)
    return trimesh.Trimesh(vertices=v_arr, faces=f_arr, process=False)


def _rasterize_scene(
    scene_meshes: list[tuple[trimesh.Trimesh, np.ndarray]],
    *,
    width: int = 720,
    height: int = 580,
    cam_azim_deg: float = -125.0,
    cam_elev_deg: float = 18.0,
    target: tuple[float, float, float] = (0.0, 0.0, 36.5),
    cam_dist: float = 310.0,
    fov_deg: float = 24.0,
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

        lit = np.clip(0.30 + 0.56 * d_key + 0.22 * d_fill + 0.10 * d_rim, 0.0, 1.12)
        tri_colors = np.clip(base_rgb[None, :] * lit[:, None] + 0.11 * spec[:, None], 0.0, 1.0)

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
    pad = 24
    header_h = 62
    sub_h = 34
    total_w = n * pw + (n + 1) * pad
    total_h = header_h + sub_h + ph + pad

    canvas = Image.new("RGB", (total_w, total_h), color=(242, 246, 250))
    draw = ImageDraw.Draw(canvas)
    f_title = _get_font(22, bold=True)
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


def render_all() -> list[Path]:
    """Generate studio multi-angle, open-container, exploded-stack, and 4-plate bed renders."""
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)

    assembled_parts = nb.build_assembled_parts()
    assembled_scene = [(_cq_to_trimesh(wp), PART_COLORS[k]) for k, wp in assembled_parts.items()]

    # Open container pose (top lid twisted -60 deg and lifted 34 mm)
    open_parts = nb.build_assembled_parts(open_lift_mm=34.0, open_twist_deg=nb.BAYONET_UNLOCK_ROT_DEG)
    open_scene = [(_cq_to_trimesh(wp), PART_COLORS[k]) for k, wp in open_parts.items()]

    # Exploded 4-color zero-glue stack pose
    exploded_offsets = {
        "white_bottom_dome": (0.0, 0.0, -28.0),
        "green_opener_coupler": (0.0, 0.0, -14.0),
        "black_equator_core": (0.0, 0.0, 0.0),
        "black_button_bezel": (0.0, -16.0, 0.0),
        "white_button": (0.0, -30.0, 0.0),
        "green_1": (0.0, 0.0, 14.0),
        "yellow_1": (0.0, 0.0, 26.0),
        "green_2": (0.0, 0.0, 38.0),
        "yellow_2": (0.0, 0.0, 50.0),
        "green_3": (0.0, 0.0, 64.0),
    }
    exploded_scene = []
    for k, wp in assembled_parts.items():
        m = _cq_to_trimesh(wp)
        m.apply_translation(exploded_offsets[k])
        exploded_scene.append((m, PART_COLORS[k]))

    saved: list[Path] = []

    # 1. Hero 3/4 + Front & Back Views
    p1 = _compose_plate(
        [
            (
                _rasterize_scene(
                    assembled_scene,
                    width=560,
                    height=540,
                    cam_azim_deg=-124,
                    cam_elev_deg=22,
                    target=(0.0, 0.0, 36.5),
                    cam_dist=255.0,
                ),
                "Front-Left 3/4 View (3.0 in / 76.2 mm)",
            ),
            (
                _rasterize_scene(
                    assembled_scene,
                    width=560,
                    height=540,
                    cam_azim_deg=-90,
                    cam_elev_deg=10,
                    target=(0.0, 0.0, 36.5),
                    cam_dist=255.0,
                ),
                "Front View (Black Bezel & White Button)",
            ),
            (
                _rasterize_scene(
                    open_scene,
                    width=560,
                    height=540,
                    cam_azim_deg=-120,
                    cam_elev_deg=24,
                    target=(0.0, 0.0, 50.0),
                    cam_dist=325.0,
                ),
                "Open Container (60 deg Twist-Open Bayonet)",
            ),
        ],
        "3-Inch (76.2 mm) Openable 4-Color Pokemon Nest Ball — Assembled & Twist-Open Views",
        RENDERS_DIR / "render_hero_open.png",
    )
    saved.append(p1)

    # 2. Exploded 4-Color Glue-Free Assembly + 4 Single-Color Print Plates (loaded from ACTUAL STLs!)
    black_stl = trimesh.load(str(MODEL_DIR / nb.BLACK_PLATE_STL_NAME), process=False)
    white_stl = trimesh.load(str(MODEL_DIR / nb.WHITE_PLATE_STL_NAME), process=False)
    green_stl = trimesh.load(str(MODEL_DIR / nb.GREEN_PLATE_STL_NAME), process=False)
    yellow_stl = trimesh.load(str(MODEL_DIR / nb.YELLOW_PLATE_STL_NAME), process=False)

    # Arrange all 4 plates neatly in a 2x2 showcase grid
    plate_scenes = []
    for mesh, col, ox, oy in (
        (black_stl, COLOR_BLACK_PLA, -95.0, 68.0),
        (white_stl, COLOR_WHITE_PLA, 95.0, 68.0),
        (green_stl, COLOR_GREEN_PLA, -95.0, -68.0),
        (yellow_stl, COLOR_YELLOW_PLA, 95.0, -68.0),
    ):
        mc = mesh.copy()
        bounds = mc.bounds
        cx, cy = 0.5 * (bounds[0][0] + bounds[1][0]), 0.5 * (bounds[0][1] + bounds[1][1])
        mc.apply_translation([ox - cx, oy - cy, 0.0])
        plate_scenes.append((mc, col))

    p2 = _compose_plate(
        [
            (
                _rasterize_scene(
                    exploded_scene,
                    width=720,
                    height=580,
                    cam_azim_deg=-126,
                    cam_elev_deg=20,
                    target=(0.0, -4.0, 56.0),
                    cam_dist=460.0,
                ),
                "Exploded 4-Color Stack (High-Contrast Green Inner Coupler)",
            ),
            (
                _rasterize_scene(
                    plate_scenes,
                    width=720,
                    height=580,
                    cam_azim_deg=-75,
                    cam_elev_deg=44,
                    target=(0.0, 0.0, 12.0),
                    cam_dist=830.0,
                ),
                "4 Single-Color Plates on Z = 0 (Black 2, White 2, Green 4, Yellow 2)",
            ),
        ],
        "Zero-Glue Stack-and-Clamp Assembly & 4 Single-Color Print Plates (Actual Exported STLs)",
        RENDERS_DIR / "render_exploded_plates.png",
    )
    saved.append(p2)

    # 3. 4-Step Visual Assembly Guide (Rendered directly from exact CadQuery solids!)
    core_ball = nb.build_black_equator_core_ball()
    coupler_ball = nb.build_green_opener_coupler_ball()
    bezel_ball = nb.build_black_button_bezel_ball()
    btn_unlocked = nb.build_white_button_ball(unlocked_orientation=True)
    btn_locked = nb.build_white_button_ball(unlocked_orientation=False)

    # Step 1: Flip Black Equator Core upside-down; drop Green Coupler (notched end DOWN!) in & twist 60 deg CW
    core_up = core_ball.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0)
    cpl_up = coupler_ball.rotate((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 180.0).translate((0.0, 0.0, 24.0))
    step1_scene = [
        (_cq_to_trimesh(core_up), COLOR_BLACK_PLA),
        (_cq_to_trimesh(cpl_up), COLOR_GREEN_PLA),
    ]

    # Step 2: Seat Black Bezel & push White Button horizontally through into Green Coupler, then turn 90 deg
    step2_scene = [
        (_cq_to_trimesh(core_ball), COLOR_BLACK_PLA),
        (_cq_to_trimesh(coupler_ball), COLOR_GREEN_PLA),
        (_cq_to_trimesh(bezel_ball.translate((0.0, -12.0, 0.0))), COLOR_BLACK_PLA),
        (_cq_to_trimesh(btn_unlocked.translate((0.0, -28.0, 0.0))), COLOR_WHITE_PLA),
    ]

    # Step 3: Stack Green-1 -> Yellow-1 -> Green-2 -> Yellow-2 onto Black Core cone & twist Green-3 Crown 60 deg CW
    step3_scene = [
        (_cq_to_trimesh(core_ball), COLOR_BLACK_PLA),
        (_cq_to_trimesh(coupler_ball), COLOR_GREEN_PLA),
        (_cq_to_trimesh(bezel_ball), COLOR_BLACK_PLA),
        (_cq_to_trimesh(btn_locked), COLOR_WHITE_PLA),
        (_cq_to_trimesh(nb.build_stacking_ring_ball("green_1").translate((0.0, 0.0, 6.0))), COLOR_GREEN_PLA),
        (_cq_to_trimesh(nb.build_stacking_ring_ball("yellow_1").translate((0.0, 0.0, 14.0))), COLOR_YELLOW_PLA),
        (_cq_to_trimesh(nb.build_stacking_ring_ball("green_2").translate((0.0, 0.0, 22.0))), COLOR_GREEN_PLA),
        (_cq_to_trimesh(nb.build_stacking_ring_ball("yellow_2").translate((0.0, 0.0, 30.0))), COLOR_YELLOW_PLA),
        (_cq_to_trimesh(nb.build_green_crown_cap_ball().translate((0.0, 0.0, 42.0))), COLOR_GREEN_PLA),
    ]

    # Step 4: Seat assembled top onto White Bottom Dome and twist 60 deg CW to lock (60 deg CCW to open)
    p3 = _compose_plate(
        [
            (
                _rasterize_scene(
                    step1_scene,
                    width=420,
                    height=440,
                    cam_azim_deg=-118,
                    cam_elev_deg=26,
                    target=(0.0, 0.0, 4.0),
                    cam_dist=250.0,
                ),
                "Step 1: Green Coupler In (Twist 60° CW)",
            ),
            (
                _rasterize_scene(
                    step2_scene,
                    width=420,
                    height=440,
                    cam_azim_deg=-124,
                    cam_elev_deg=18,
                    target=(0.0, -14.0, 6.0),
                    cam_dist=260.0,
                ),
                "Step 2: Bezel + Button (Turn 90°)",
            ),
            (
                _rasterize_scene(
                    step3_scene,
                    width=420,
                    height=440,
                    cam_azim_deg=-124,
                    cam_elev_deg=22,
                    target=(0.0, 0.0, 32.0),
                    cam_dist=320.0,
                ),
                "Step 3: Stack Stripes + Crown 60° CW",
            ),
            (
                _rasterize_scene(
                    open_scene,
                    width=420,
                    height=440,
                    cam_azim_deg=-120,
                    cam_elev_deg=22,
                    target=(0.0, 0.0, 50.0),
                    cam_dist=310.0,
                ),
                "Step 4: White Bowl (CW Lock / CCW Open)",
            ),
        ],
        "4-Step Zero-Glue Assembly Guide (High-Contrast Green Inner Coupler)",
        RENDERS_DIR / "render_assembly_steps.png",
    )
    saved.append(p3)

    return saved


if __name__ == "__main__":
    for p in render_all():
        print(f"Rendered: {p}")
