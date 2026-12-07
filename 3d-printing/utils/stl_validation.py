"""Deterministic, non-repairing STL mesh validation utility for 3D printing models.

Validates actual exported binary STL files without silently repairing defects:
- Binary STL framing integrity and finite vertex coordinates
- Degenerate triangle detection (zero / near-zero area)
- Watertightness, 2-manifold edges, consistent face winding, and positive volume
- Connected component count and per-component bounds/volumes
- CAD-to-STL volume consistency
- Printer build-volume fit and print-bed placement (Z = 0)
- Exact horizontal Z-slice loop extraction and multi-angle helical thread probing
- Full SHA-256 file identity, PR head SHA, and tested checkout SHA reporting
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass, field
import hashlib
import math
from pathlib import Path
import struct
import subprocess
import sys

import numpy as np
import trimesh

# Default Bambu Lab A1 mini build volume (millimeters)
A1_MINI_BUILD_VOLUME_MM: tuple[float, float, float] = (180.0, 180.0, 180.0)
DEFAULT_DEGENERATE_AREA_TOL_MM2 = 1e-10
DEFAULT_BED_Z_TOL_MM = 0.05
DEFAULT_THREAD_PROBE_ANGLES_DEG: tuple[float, ...] = (0.0, 90.0, 180.0, 270.0)
DEFAULT_HELIX_PHASE_TOL_DEG = 20.0

_BINARY_STL_TRI_DTYPE = np.dtype(
    [("normal", "<f4", (3,)), ("vertices", "<f4", (3, 3)), ("attr", "<u2")]
)


@dataclass(frozen=True)
class ComponentMetrics:
    """Geometry and topology metrics for one connected mesh component."""

    index: int
    face_count: int
    bounds_min_mm: tuple[float, float, float]
    bounds_max_mm: tuple[float, float, float]
    extents_mm: tuple[float, float, float]
    signed_volume_mm3: float
    is_watertight: bool
    is_manifold: bool
    is_winding_consistent: bool
    boundary_edge_count: int
    non_manifold_edge_count: int
    inconsistent_winding_edge_count: int


@dataclass(frozen=True)
class ThreadProbeResult:
    """Measured thread geometry and helical phase directly extracted from an STL mesh."""

    mode: str
    center_xy_mm: tuple[float, float]
    z_range_mm: tuple[float, float]
    sample_count: int
    min_radius_mm: float
    max_radius_mm: float
    minor_diameter_mm: float
    major_diameter_mm: float
    thread_depth_mm: float
    peak_count: int
    measured_pitch_mm: float | None
    probe_angles_deg: tuple[float, ...] = (0.0,)
    angle_thread_depths_mm: dict[float, float] = field(default_factory=dict)
    relative_phase_deg: dict[float, float] = field(default_factory=dict)
    handedness: str | None = None
    max_phase_error_deg: float | None = None
    is_helical: bool = False


@dataclass
class StlValidationReport:
    """Complete deterministic validation report for an exported binary STL file."""

    stl_path: str
    file_size_bytes: int
    sha256: str
    triangle_count: int
    all_vertices_finite: bool
    degenerate_face_count: int
    is_watertight: bool
    is_manifold: bool
    is_winding_consistent: bool
    boundary_edge_count: int
    non_manifold_edge_count: int
    inconsistent_winding_edge_count: int
    component_count: int
    bounds_min_mm: tuple[float, float, float]
    bounds_max_mm: tuple[float, float, float]
    extents_mm: tuple[float, float, float]
    signed_volume_mm3: float
    fits_build_volume: bool
    on_build_plate: bool
    components: list[ComponentMetrics] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    cad_volume_mm3: float | None = None
    volume_rel_error: float | None = None
    profile_name: str | None = None
    feature_notes: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        """Return True only when zero validation errors were recorded."""
        return len(self.errors) == 0


def compute_sha256(path: Path) -> str:
    """Return full 64-character lowercase hexadecimal SHA-256 digest for `path`."""
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_binary_stl_raw(stl_path: Path) -> tuple[np.ndarray, str, int]:
    """Parse raw binary STL triangles without any repair or vertex collapsing.

    Returns `(vertices_f32_Nx3x3, sha256_hex, file_size_bytes)`.
    Raises `ValueError` if binary STL framing is invalid or truncated.
    """
    path = Path(stl_path)
    if not path.is_file():
        raise FileNotFoundError(f"STL file not found: {path}")

    data = path.read_bytes()
    file_size = len(data)
    sha256 = hashlib.sha256(data).hexdigest()

    if file_size <= 84:
        raise ValueError(
            f"Binary STL file '{path}' is too small ({file_size} bytes <= 84-byte header)."
        )

    tri_count = struct.unpack("<I", data[80:84])[0]
    expected_size = 84 + tri_count * 50
    if tri_count == 0:
        raise ValueError(f"Binary STL file '{path}' contains zero triangles.")
    if file_size != expected_size:
        raise ValueError(
            f"Binary STL size mismatch for '{path}': got {file_size} bytes, "
            f"expected {expected_size} bytes for {tri_count} triangles "
            "(file may be ASCII STL or truncated)."
        )

    records = np.frombuffer(data, dtype=_BINARY_STL_TRI_DTYPE, offset=84, count=tri_count)
    vertices = np.array(records["vertices"], dtype=np.float32, copy=True)
    return vertices, sha256, file_size


def _signed_volume(verts: np.ndarray, faces: np.ndarray) -> float:
    """Compute exact signed mesh volume via divergence theorem (positive = outward)."""
    if len(faces) == 0:
        return 0.0
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    return float(np.einsum("ij,ij->i", v0, np.cross(v1, v2)).sum() / 6.0)


def _analyze_topology(faces: np.ndarray) -> tuple[int, int, int]:
    """Compute `(boundary_edges, non_manifold_edges, inconsistent_winding_edges)`."""
    if len(faces) == 0:
        return (0, 0, 0)

    e01 = faces[:, [0, 1]]
    e12 = faces[:, [1, 2]]
    e20 = faces[:, [2, 0]]
    directed = np.vstack((e01, e12, e20))
    undirected = np.sort(directed, axis=1)

    _, u_counts = np.unique(undirected, axis=0, return_counts=True)
    boundary = int(np.sum(u_counts == 1))
    non_manifold = int(np.sum(u_counts > 2))

    # In a consistently oriented 2-manifold, no directed half-edge appears more than once
    _, d_counts = np.unique(directed, axis=0, return_counts=True)
    inconsistent_winding = int(np.sum(d_counts > 1))

    return (boundary, non_manifold, inconsistent_winding)


def _split_connected_face_groups(faces: np.ndarray) -> list[np.ndarray]:
    """Partition faces into edge-connected components using deterministic Union-Find."""
    n_faces = len(faces)
    if n_faces == 0:
        return []

    parent = list(range(n_faces))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra < rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    edge_owner: dict[tuple[int, int], int] = {}
    for fi, (v0, v1, v2) in enumerate(faces.tolist()):
        for a, b in ((v0, v1), (v1, v2), (v2, v0)):
            key = (a, b) if a < b else (b, a)
            prev = edge_owner.get(key)
            if prev is None:
                edge_owner[key] = fi
            else:
                union(prev, fi)

    groups: dict[int, list[int]] = defaultdict(list)
    for fi in range(n_faces):
        groups[find(fi)].append(fi)

    return [np.array(indices, dtype=np.int64) for indices in groups.values()]


def load_stl_unrepaired(
    stl_path: Path,
    degenerate_area_tol: float = DEFAULT_DEGENERATE_AREA_TOL_MM2,
) -> tuple[trimesh.Trimesh, list[trimesh.Trimesh], dict[str, object]]:
    """Load a binary STL into trimesh with exact vertex indexing and ZERO silent repairs.

    Returns `(full_mesh, component_meshes, raw_stats)`.
    """
    raw_verts, sha256, file_size = parse_binary_stl_raw(stl_path)
    tri_count = int(raw_verts.shape[0])
    all_finite = bool(np.all(np.isfinite(raw_verts)))

    if not all_finite:
        empty = trimesh.Trimesh(
            vertices=np.zeros((0, 3), dtype=np.float64),
            faces=np.zeros((0, 3), dtype=np.int64),
            process=False,
            validate=False,
        )
        return (
            empty,
            [],
            {
                "sha256": sha256,
                "file_size_bytes": file_size,
                "triangle_count": tri_count,
                "all_vertices_finite": False,
                "degenerate_face_count": tri_count,
            },
        )

    v64 = raw_verts.astype(np.float64)
    cross = np.cross(v64[:, 1] - v64[:, 0], v64[:, 2] - v64[:, 0])
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    degenerate_count = int(np.sum(areas <= degenerate_area_tol))

    # Index exact identical float32 vertex triples without collapsing nearby distinct vertices
    flat_f32 = raw_verts.reshape(-1, 3)
    unique_verts_f32, inverse = np.unique(flat_f32, axis=0, return_inverse=True)
    faces = inverse.reshape(-1, 3).astype(np.int64)
    unique_verts = unique_verts_f32.astype(np.float64)

    full_mesh = trimesh.Trimesh(
        vertices=unique_verts,
        faces=faces,
        process=False,
        validate=False,
    )

    face_groups = _split_connected_face_groups(faces)
    comp_meshes: list[trimesh.Trimesh] = []
    for f_idx in face_groups:
        sub_faces = faces[f_idx]
        used_v, remapped = np.unique(sub_faces, return_inverse=True)
        sub_verts = unique_verts[used_v]
        sub_mesh = trimesh.Trimesh(
            vertices=sub_verts,
            faces=remapped.reshape(-1, 3),
            process=False,
            validate=False,
        )
        comp_meshes.append(sub_mesh)

    # Sort components deterministically by (xmin, ymin, zmin)
    comp_meshes.sort(
        key=lambda m: (
            round(float(m.bounds[0][0]), 3),
            round(float(m.bounds[0][1]), 3),
            round(float(m.bounds[0][2]), 3),
        )
    )

    return (
        full_mesh,
        comp_meshes,
        {
            "sha256": sha256,
            "file_size_bytes": file_size,
            "triangle_count": tri_count,
            "all_vertices_finite": True,
            "degenerate_face_count": degenerate_count,
        },
    )


def fits_build_volume(
    extents_mm: tuple[float, float, float],
    build_volume_mm: tuple[float, float, float] = A1_MINI_BUILD_VOLUME_MM,
    tol_mm: float = 0.05,
) -> bool:
    """Return True if extents fit inside the printer's build volume (allowing 90 deg XY rotation)."""
    x_len, y_len, z_len = extents_mm
    max_x, max_y, max_z = build_volume_mm
    return z_len <= max_z + tol_mm and (
        (x_len <= max_x + tol_mm and y_len <= max_y + tol_mm)
        or (y_len <= max_x + tol_mm and x_len <= max_y + tol_mm)
    )


def validate_stl(
    stl_path: Path,
    *,
    expected_components: int | None = None,
    expected_extents_mm: tuple[float, float, float] | None = None,
    extents_tol_mm: float = 0.15,
    cad_volume_mm3: float | None = None,
    volume_rel_tol: float = 0.01,
    volume_abs_tol_mm3: float = 25.0,
    build_volume_mm: tuple[float, float, float] = A1_MINI_BUILD_VOLUME_MM,
    require_on_bed: bool = True,
    require_all_components_on_bed: bool = True,
    bed_z_tol_mm: float = DEFAULT_BED_Z_TOL_MM,
    degenerate_area_tol: float = DEFAULT_DEGENERATE_AREA_TOL_MM2,
) -> StlValidationReport:
    """Run all deterministic integrity, manifold, volume, and bed checks on a binary STL."""
    path = Path(stl_path)
    errors: list[str] = []

    try:
        full_mesh, comp_meshes, raw = load_stl_unrepaired(
            path, degenerate_area_tol=degenerate_area_tol
        )
    except (FileNotFoundError, ValueError) as exc:
        sha = compute_sha256(path) if path.is_file() else ""
        size = path.stat().st_size if path.is_file() else 0
        return StlValidationReport(
            stl_path=str(path),
            file_size_bytes=size,
            sha256=sha,
            triangle_count=0,
            all_vertices_finite=False,
            degenerate_face_count=0,
            is_watertight=False,
            is_manifold=False,
            is_winding_consistent=False,
            boundary_edge_count=0,
            non_manifold_edge_count=0,
            inconsistent_winding_edge_count=0,
            component_count=0,
            bounds_min_mm=(0.0, 0.0, 0.0),
            bounds_max_mm=(0.0, 0.0, 0.0),
            extents_mm=(0.0, 0.0, 0.0),
            signed_volume_mm3=0.0,
            fits_build_volume=False,
            on_build_plate=False,
            errors=[str(exc)],
            cad_volume_mm3=cad_volume_mm3,
        )

    sha256 = str(raw["sha256"])
    file_size = int(raw["file_size_bytes"])
    tri_count = int(raw["triangle_count"])
    all_finite = bool(raw["all_vertices_finite"])
    degen_count = int(raw["degenerate_face_count"])

    if not all_finite:
        errors.append("STL contains non-finite (NaN or Inf) vertex coordinates.")
        return StlValidationReport(
            stl_path=str(path),
            file_size_bytes=file_size,
            sha256=sha256,
            triangle_count=tri_count,
            all_vertices_finite=False,
            degenerate_face_count=degen_count,
            is_watertight=False,
            is_manifold=False,
            is_winding_consistent=False,
            boundary_edge_count=0,
            non_manifold_edge_count=0,
            inconsistent_winding_edge_count=0,
            component_count=0,
            bounds_min_mm=(0.0, 0.0, 0.0),
            bounds_max_mm=(0.0, 0.0, 0.0),
            extents_mm=(0.0, 0.0, 0.0),
            signed_volume_mm3=0.0,
            fits_build_volume=False,
            on_build_plate=False,
            errors=errors,
            cad_volume_mm3=cad_volume_mm3,
        )

    if degen_count > 0:
        errors.append(
            f"Mesh contains {degen_count} degenerate triangle(s) with area <= {degenerate_area_tol:g} mm^2."
        )

    boundary_edges, non_manifold_edges, bad_winding_edges = _analyze_topology(
        np.asarray(full_mesh.faces)
    )
    is_manifold = non_manifold_edges == 0
    is_watertight = boundary_edges == 0 and non_manifold_edges == 0
    is_winding_consistent = bad_winding_edges == 0

    if not is_manifold:
        errors.append(f"Mesh is non-manifold ({non_manifold_edges} edge(s) shared by >2 faces).")
    if not is_watertight:
        errors.append(
            f"Mesh is not watertight ({boundary_edges} open boundary edge(s), "
            f"{non_manifold_edges} non-manifold edge(s))."
        )
    if not is_winding_consistent:
        errors.append(
            f"Mesh has inconsistent face winding ({bad_winding_edges} reversed shared edge(s))."
        )

    bounds_min = tuple(float(v) for v in full_mesh.bounds[0])
    bounds_max = tuple(float(v) for v in full_mesh.bounds[1])
    extents = tuple(float(v) for v in full_mesh.extents)
    signed_vol = _signed_volume(np.asarray(full_mesh.vertices), np.asarray(full_mesh.faces))

    if signed_vol <= 0.0:
        errors.append(
            f"Mesh signed volume is non-positive ({signed_vol:.3f} mm^3; normals may be inverted)."
        )

    comp_metrics: list[ComponentMetrics] = []
    for idx, cm in enumerate(comp_meshes):
        cb, cnm, cw = _analyze_topology(np.asarray(cm.faces))
        c_vol = _signed_volume(np.asarray(cm.vertices), np.asarray(cm.faces))
        c_bmin = tuple(float(v) for v in cm.bounds[0])
        c_bmax = tuple(float(v) for v in cm.bounds[1])
        c_ext = tuple(float(v) for v in cm.extents)
        c_wt = cb == 0 and cnm == 0
        c_man = cnm == 0
        c_wind = cw == 0
        comp_metrics.append(
            ComponentMetrics(
                index=idx,
                face_count=len(cm.faces),
                bounds_min_mm=c_bmin,
                bounds_max_mm=c_bmax,
                extents_mm=c_ext,
                signed_volume_mm3=c_vol,
                is_watertight=c_wt,
                is_manifold=c_man,
                is_winding_consistent=c_wind,
                boundary_edge_count=cb,
                non_manifold_edge_count=cnm,
                inconsistent_winding_edge_count=cw,
            )
        )
        if c_vol <= 0.0:
            errors.append(
                f"Component {idx} has non-positive signed volume ({c_vol:.3f} mm^3)."
            )
        if require_on_bed and require_all_components_on_bed:
            if abs(c_bmin[2]) > bed_z_tol_mm:
                errors.append(
                    f"Component {idx} does not sit flat on Z = 0 (z_min = {c_bmin[2]:.3f} mm)."
                )

    comp_count = len(comp_metrics)
    if expected_components is not None and comp_count != expected_components:
        errors.append(
            f"Expected {expected_components} connected component(s), found {comp_count}."
        )

    if expected_extents_mm is not None:
        for axis, actual, expected in zip(("X", "Y", "Z"), extents, expected_extents_mm):
            if abs(actual - expected) > extents_tol_mm:
                errors.append(
                    f"Extent mismatch on {axis}: got {actual:.3f} mm, "
                    f"expected {expected:.3f} +/- {extents_tol_mm:.3f} mm."
                )

    vol_rel_err: float | None = None
    if cad_volume_mm3 is not None:
        if cad_volume_mm3 <= 0.0:
            errors.append(f"Invalid reference CAD volume: {cad_volume_mm3}.")
        else:
            diff = abs(signed_vol - cad_volume_mm3)
            vol_rel_err = diff / cad_volume_mm3
            if diff > max(volume_abs_tol_mm3, cad_volume_mm3 * volume_rel_tol):
                errors.append(
                    f"STL volume ({signed_vol:.2f} mm^3) diverges from CAD volume "
                    f"({cad_volume_mm3:.2f} mm^3; rel error {vol_rel_err * 100:.2f}%)."
                )

    fits_vol = fits_build_volume(extents, build_volume_mm=build_volume_mm)
    if not fits_vol:
        errors.append(
            f"Mesh extents ({extents[0]:.2f} x {extents[1]:.2f} x {extents[2]:.2f} mm) "
            f"exceed build volume ({build_volume_mm[0]:.0f} x {build_volume_mm[1]:.0f} x "
            f"{build_volume_mm[2]:.0f} mm)."
        )

    on_bed = abs(bounds_min[2]) <= bed_z_tol_mm and (
        not require_all_components_on_bed
        or all(abs(c.bounds_min_mm[2]) <= bed_z_tol_mm for c in comp_metrics)
    )
    if require_on_bed and abs(bounds_min[2]) > bed_z_tol_mm:
        errors.append(
            f"Mesh does not rest on print bed Z = 0 (z_min = {bounds_min[2]:.3f} mm)."
        )

    return StlValidationReport(
        stl_path=str(path),
        file_size_bytes=file_size,
        sha256=sha256,
        triangle_count=tri_count,
        all_vertices_finite=True,
        degenerate_face_count=degen_count,
        is_watertight=is_watertight,
        is_manifold=is_manifold,
        is_winding_consistent=is_winding_consistent,
        boundary_edge_count=boundary_edges,
        non_manifold_edge_count=non_manifold_edges,
        inconsistent_winding_edge_count=bad_winding_edges,
        component_count=comp_count,
        bounds_min_mm=bounds_min,
        bounds_max_mm=bounds_max,
        extents_mm=extents,
        signed_volume_mm3=signed_vol,
        fits_build_volume=fits_vol,
        on_build_plate=on_bed,
        components=comp_metrics,
        errors=errors,
        cad_volume_mm3=cad_volume_mm3,
        volume_rel_error=vol_rel_err,
    )


def slice_mesh_z_segments(mesh: trimesh.Trimesh, z_height: float) -> np.ndarray:
    """Compute exact 2D (x, y) line segments where triangles of `mesh` intersect Z = `z_height`."""
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    faces = np.asarray(mesh.faces, dtype=np.int64)
    if len(faces) == 0:
        return np.zeros((0, 2, 2), dtype=np.float64)

    tris = verts[faces]  # (N, 3, 3)
    zs = tris[:, :, 2] - z_height
    zs = np.where(np.abs(zs) < 1e-9, 1e-7, zs)

    above = zs > 0.0
    n_above = np.sum(above, axis=1)
    crossing_mask = (n_above == 1) | (n_above == 2)
    if not np.any(crossing_mask):
        return np.zeros((0, 2, 2), dtype=np.float64)

    c_tris = tris[crossing_mask]
    c_zs = zs[crossing_mask]
    c_above = above[crossing_mask]

    segments = np.empty((len(c_tris), 2, 2), dtype=np.float64)
    lone_above = np.sum(c_above, axis=1) == 1
    lone_mask = np.where(lone_above[:, None], c_above, ~c_above)
    lone_idx = np.argmax(lone_mask, axis=1)
    other1_idx = (lone_idx + 1) % 3
    other2_idx = (lone_idx + 2) % 3
    row = np.arange(len(c_tris))

    p_lone = c_tris[row, lone_idx]
    z_lone = c_zs[row, lone_idx]

    p_o1 = c_tris[row, other1_idx]
    z_o1 = c_zs[row, other1_idx]
    t1 = z_lone / (z_lone - z_o1)
    segments[:, 0, :] = p_lone[:, :2] + t1[:, None] * (p_o1[:, :2] - p_lone[:, :2])

    p_o2 = c_tris[row, other2_idx]
    z_o2 = c_zs[row, other2_idx]
    t2 = z_lone / (z_lone - z_o2)
    segments[:, 1, :] = p_lone[:, :2] + t2[:, None] * (p_o2[:, :2] - p_lone[:, :2])

    return segments


def slice_mesh_z_loops(
    mesh: trimesh.Trimesh,
    z_height: float,
    snap_decimals: int = 4,
) -> list[np.ndarray]:
    """Extract closed 2D contour loops from the horizontal slice of `mesh` at Z = `z_height`."""
    segments = slice_mesh_z_segments(mesh, z_height)
    if len(segments) == 0:
        return []

    def pt_key(pt: np.ndarray) -> tuple[float, float]:
        return (round(float(pt[0]), snap_decimals), round(float(pt[1]), snap_decimals))

    adj: dict[tuple[float, float], list[tuple[tuple[float, float], int]]] = defaultdict(list)
    coords: dict[tuple[float, float], np.ndarray] = {}
    valid_seg_count = 0
    for idx, seg in enumerate(segments):
        k0 = pt_key(seg[0])
        k1 = pt_key(seg[1])
        if k0 == k1:
            continue
        coords[k0] = seg[0]
        coords[k1] = seg[1]
        adj[k0].append((k1, idx))
        adj[k1].append((k0, idx))
        valid_seg_count += 1

    if valid_seg_count == 0:
        return []

    used_segs: set[int] = set()
    loops: list[np.ndarray] = []

    for start_key in list(adj.keys()):
        for next_key, seg_id in adj[start_key]:
            if seg_id in used_segs:
                continue
            used_segs.add(seg_id)
            chain = [coords[start_key], coords[next_key]]
            curr = next_key
            while curr != start_key:
                advanced = False
                for cand_key, cand_seg in adj[curr]:
                    if cand_seg not in used_segs:
                        used_segs.add(cand_seg)
                        chain.append(coords[cand_key])
                        curr = cand_key
                        advanced = True
                        break
                if not advanced:
                    break
            if len(chain) >= 3:
                loops.append(np.array(chain, dtype=np.float64))

    return loops


def _wrap_angle_deg(delta_deg: float) -> float:
    """Wrap an angle difference in degrees into `[-180, 180)`."""
    return ((delta_deg + 180.0) % 360.0) - 180.0


def _fundamental_phase_deg(
    z_arr: np.ndarray,
    signal: np.ndarray,
    pitch_mm: float,
) -> tuple[float, float] | None:
    """Return `(phase_deg, norm_amplitude)` of the `1/pitch_mm` harmonic over whole periods."""
    span = float(z_arr[-1] - z_arr[0])
    n_periods = int(math.floor((span + 1e-6) / pitch_mm))
    if n_periods < 1:
        return None
    window_end = float(z_arr[0]) + n_periods * pitch_mm
    mask = z_arr < window_end - 1e-9
    if int(np.sum(mask)) < 4:
        mask = z_arr <= window_end + 1e-6
    if int(np.sum(mask)) < 4:
        return None

    z_win = z_arr[mask]
    s_win = signal[mask] - float(np.mean(signal[mask]))
    ang = (2.0 * math.pi / pitch_mm) * z_win
    cos_sum = float(np.sum(s_win * np.cos(ang)))
    sin_sum = float(np.sum(s_win * np.sin(ang)))
    amp = math.hypot(cos_sum, sin_sum) / float(len(z_win))
    return math.degrees(math.atan2(sin_sum, cos_sum)), amp


def probe_radial_thread_profile(
    mesh: trimesh.Trimesh,
    z_min: float,
    z_max: float,
    *,
    mode: str = "outer",
    step_mm: float = 0.1,
    center_xy: tuple[float, float] | None = None,
    probe_angles_deg: tuple[float, ...] = DEFAULT_THREAD_PROBE_ANGLES_DEG,
    starts: int = 1,
    max_phase_error_tol_deg: float = DEFAULT_HELIX_PHASE_TOL_DEG,
) -> ThreadProbeResult:
    """Measure external or internal thread depth, pitch, and multi-angle helical phase on STL.

    Casts horizontal rays at each angle in `probe_angles_deg` from `center_xy` across exact
    triangle-plane Z-slices. Comparing the fundamental Fourier phase across angles cleanly
    distinguishes genuine helical threads (linear phase shift with angle) from annular grooves
    (constant zero phase shift across angles).
    """
    if mode not in ("outer", "inner"):
        raise ValueError(f"mode must be 'outer' or 'inner' (got {mode!r}).")
    if z_max <= z_min or step_mm <= 0:
        raise ValueError("Invalid Z range or step_mm for radial thread probe.")
    if len(probe_angles_deg) == 0:
        raise ValueError("probe_angles_deg must contain at least one angle.")
    if starts < 1:
        raise ValueError("starts must be >= 1.")

    if center_xy is None:
        cx = 0.5 * (float(mesh.bounds[0][0]) + float(mesh.bounds[1][0]))
        cy = 0.5 * (float(mesh.bounds[0][1]) + float(mesh.bounds[1][1]))
        center_xy = (cx, cy)
    else:
        cx, cy = center_xy

    angles = tuple(float(a) for a in probe_angles_deg)
    ray_basis = [
        (math.cos(math.radians(a)), math.sin(math.radians(a))) for a in angles
    ]
    per_angle_z: dict[float, list[float]] = {a: [] for a in angles}
    per_angle_r: dict[float, list[float]] = {a: [] for a in angles}

    z_samples = np.arange(z_min, z_max + 1e-9, step_mm, dtype=np.float64)
    for z in z_samples:
        segs = slice_mesh_z_segments(mesh, float(z))
        if len(segs) == 0:
            continue
        dx0 = segs[:, 0, 0] - cx
        dy0 = segs[:, 0, 1] - cy
        dx1 = segs[:, 1, 0] - cx
        dy1 = segs[:, 1, 1] - cy

        for angle, (ux, uy) in zip(angles, ray_basis):
            vx, vy = -uy, ux
            p0 = dx0 * vx + dy0 * vy
            p1 = dx1 * vx + dy1 * vy
            p0 = np.where(np.abs(p0) < 1e-9, 1e-7, p0)
            p1 = np.where(np.abs(p1) < 1e-9, 1e-7, p1)
            crosses = (p0 * p1) < 0.0
            if not np.any(crosses):
                continue
            t = p0[crosses] / (p0[crosses] - p1[crosses])
            a0 = dx0[crosses] * ux + dy0[crosses] * uy
            a1 = dx1[crosses] * ux + dy1[crosses] * uy
            along = a0 + t * (a1 - a0)
            pos_r = along[along > 1e-6]
            if len(pos_r) == 0:
                continue
            r_val = float(np.max(pos_r)) if mode == "outer" else float(np.min(pos_r))
            per_angle_z[angle].append(float(z))
            per_angle_r[angle].append(r_val)

    primary_angle = angles[0]
    if len(per_angle_r[primary_angle]) < 5:
        raise ValueError(
            f"Radial thread probe found only {len(per_angle_r[primary_angle])} valid slice(s) "
            f"at {primary_angle:.1f} deg in Z=[{z_min:.2f}, {z_max:.2f}]."
        )

    r_arr = np.array(per_angle_r[primary_angle], dtype=np.float64)
    z_arr = np.array(per_angle_z[primary_angle], dtype=np.float64)
    r_min = float(np.min(r_arr))
    r_max = float(np.max(r_arr))
    depth = r_max - r_min

    # Detect thread crest peaks along primary ray (outer: maxima; inner: minima)
    signal = r_arr if mode == "outer" else -r_arr
    mid_level = 0.5 * (float(np.min(signal)) + float(np.max(signal)))
    peak_zs: list[float] = []
    if depth >= 0.15:
        in_crest = False
        crest_start = 0
        for i, val in enumerate(signal):
            if val >= mid_level and not in_crest:
                in_crest = True
                crest_start = i
            elif val < mid_level and in_crest:
                in_crest = False
                seg_sig = signal[crest_start:i]
                seg_z = z_arr[crest_start:i]
                peak_mask = seg_sig >= float(np.max(seg_sig)) - 0.05 * depth
                peak_zs.append(float(np.mean(seg_z[peak_mask])))
        if in_crest:
            seg_sig = signal[crest_start:]
            seg_z = z_arr[crest_start:]
            if len(seg_sig) >= 2 and float(np.max(seg_sig)) >= mid_level + 0.25 * depth:
                peak_mask = seg_sig >= float(np.max(seg_sig)) - 0.05 * depth
                peak_zs.append(float(np.mean(seg_z[peak_mask])))

    measured_pitch: float | None = None
    if len(peak_zs) >= 2:
        diffs = np.diff(np.array(peak_zs, dtype=np.float64))
        measured_pitch = float(np.median(diffs))

    angle_depths: dict[float, float] = {}
    for a in angles:
        if len(per_angle_r[a]) >= 2:
            arr = np.array(per_angle_r[a], dtype=np.float64)
            angle_depths[a] = float(np.max(arr) - np.min(arr))
        else:
            angle_depths[a] = 0.0

    relative_phase_deg: dict[float, float] = {}
    handedness: str | None = None
    max_phase_err: float | None = None
    is_helical = False

    if (
        measured_pitch is not None
        and measured_pitch > 0.0
        and depth >= 0.15
        and len(angles) >= 3
        and all(
            len(per_angle_r[a]) >= 5 and angle_depths[a] >= max(0.15, 0.6 * depth)
            for a in angles
        )
    ):
        raw_phases: dict[float, float] = {}
        phase_ok = True
        for a in angles:
            za = np.array(per_angle_z[a], dtype=np.float64)
            ra = np.array(per_angle_r[a], dtype=np.float64)
            sa = ra if mode == "outer" else -ra
            res = _fundamental_phase_deg(za, sa, measured_pitch)
            if res is None or res[1] < 0.02 * depth:
                phase_ok = False
                break
            raw_phases[a] = res[0]

        if phase_ok:
            p0 = raw_phases[primary_angle]
            for a in angles:
                relative_phase_deg[a] = _wrap_angle_deg(raw_phases[a] - p0)

            right_errs = [
                abs(_wrap_angle_deg(relative_phase_deg[a] - starts * (a - primary_angle)))
                for a in angles[1:]
            ]
            left_errs = [
                abs(_wrap_angle_deg(relative_phase_deg[a] + starts * (a - primary_angle)))
                for a in angles[1:]
            ]
            err_right = max(right_errs)
            err_left = max(left_errs)

            if err_right <= err_left:
                max_phase_err = err_right
                candidate_hand = "right"
            else:
                max_phase_err = err_left
                candidate_hand = "left"

            if max_phase_err <= max_phase_error_tol_deg:
                is_helical = True
                handedness = candidate_hand

    return ThreadProbeResult(
        mode=mode,
        center_xy_mm=center_xy,
        z_range_mm=(z_min, z_max),
        sample_count=len(r_arr),
        min_radius_mm=r_min,
        max_radius_mm=r_max,
        minor_diameter_mm=2.0 * r_min,
        major_diameter_mm=2.0 * r_max,
        thread_depth_mm=depth,
        peak_count=len(peak_zs),
        measured_pitch_mm=measured_pitch,
        probe_angles_deg=angles,
        angle_thread_depths_mm=angle_depths,
        relative_phase_deg=relative_phase_deg,
        handedness=handedness,
        max_phase_error_deg=max_phase_err,
        is_helical=is_helical,
    )


def evaluate_thread_check(
    mesh: trimesh.Trimesh,
    *,
    label: str,
    mode: str,
    z_min: float,
    z_max: float,
    min_depth_mm: float,
    expected_pitch_mm: float,
    pitch_tol_mm: float = 0.15,
    min_peaks: int = 3,
    require_helical: bool = True,
    expected_handedness: str | None = "right",
    max_phase_error_tol_deg: float = DEFAULT_HELIX_PHASE_TOL_DEG,
    step_mm: float = 0.1,
) -> tuple[ThreadProbeResult | None, list[str], str | None]:
    """Run a reusable thread depth, pitch, and helical-phase check on a mesh."""
    errors: list[str] = []
    try:
        probe = probe_radial_thread_profile(
            mesh,
            z_min,
            z_max,
            mode=mode,
            step_mm=step_mm,
            max_phase_error_tol_deg=max_phase_error_tol_deg,
        )
    except ValueError as exc:
        return None, [f"{label} thread probe failed: {exc}"], None

    if probe.thread_depth_mm < min_depth_mm:
        errors.append(
            f"{label} thread depth too shallow: got {probe.thread_depth_mm:.3f} mm "
            f"(expected >= {min_depth_mm:.3f} mm)."
        )
    if probe.peak_count < min_peaks:
        errors.append(
            f"{label} thread crest count too low: found {probe.peak_count} "
            f"(expected >= {min_peaks})."
        )
    if probe.measured_pitch_mm is None:
        errors.append(f"{label} thread pitch could not be measured (no repeating crests found).")
    elif abs(probe.measured_pitch_mm - expected_pitch_mm) > pitch_tol_mm:
        errors.append(
            f"{label} thread pitch mismatch: got {probe.measured_pitch_mm:.3f} mm "
            f"(expected {expected_pitch_mm:.3f} +/- {pitch_tol_mm:.3f} mm)."
        )

    if require_helical:
        if not probe.is_helical:
            err_txt = (
                f"{probe.max_phase_error_deg:.1f} deg"
                if probe.max_phase_error_deg is not None
                else "unmeasurable"
            )
            errors.append(
                f"{label} failed multi-angle helical phase check (max phase error: {err_txt}; "
                "profile may be annular grooves or missing/partial threads)."
            )
        elif expected_handedness is not None and probe.handedness != expected_handedness:
            errors.append(
                f"{label} helix handedness mismatch: got {probe.handedness!r}, "
                f"expected {expected_handedness!r}."
            )

    note: str | None = None
    if not errors:
        pitch_s = f"{probe.measured_pitch_mm:.2f}" if probe.measured_pitch_mm is not None else "n/a"
        phase_s = (
            f"{probe.handedness} helix (phase err {probe.max_phase_error_deg:.1f} deg)"
            if probe.is_helical and probe.max_phase_error_deg is not None
            else "non-helical"
        )
        note = (
            f"{label} {mode} thread: depth={probe.thread_depth_mm:.2f} mm, "
            f"pitch={pitch_s} mm, peaks={probe.peak_count}, {phase_s}"
        )
    return probe, errors, note


def current_git_commit() -> str:
    """Return full 40-character current Git commit SHA when inside a repository, else 'unknown'."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return out or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def format_validation_report(
    report: StlValidationReport,
    *,
    checkout_sha: str | None = None,
    pr_head_sha: str | None = None,
    commit_sha: str | None = None,
) -> str:
    """Format a concise validation report tied to full SHA-256, PR head SHA, and checkout SHA."""
    tested_sha = checkout_sha or commit_sha or current_git_commit()
    pr_sha = pr_head_sha or "N/A"
    status = "PASS" if report.passed else "FAIL"
    profile_tag = f" (profile: {report.profile_name})" if report.profile_name else ""
    x_len, y_len, z_len = report.extents_mm
    lines = [
        f"[{status}] {report.stl_path}{profile_tag}",
        f"  PR Head SHA:         {pr_sha}",
        f"  Tested Checkout SHA: {tested_sha}",
        f"  SHA-256:             {report.sha256}",
        f"  Size:                {report.file_size_bytes:,} B",
        (
            f"  Mesh: {report.triangle_count:,} tris | Components: {report.component_count} | "
            f"Watertight: {report.is_watertight} | Manifold: {report.is_manifold} | "
            f"Winding: {report.is_winding_consistent} | Degenerate: {report.degenerate_face_count}"
        ),
        (
            f"  Bounds: {x_len:.2f} x {y_len:.2f} x {z_len:.2f} mm "
            f"(Z min: {report.bounds_min_mm[2]:.3f} mm, on bed: {report.on_build_plate}, "
            f"fits A1 mini: {report.fits_build_volume})"
        ),
        f"  Volume: {report.signed_volume_mm3:.2f} mm^3"
        + (
            f" (CAD: {report.cad_volume_mm3:.2f} mm^3, err: {report.volume_rel_error * 100:.3f}%)"
            if report.cad_volume_mm3 is not None and report.volume_rel_error is not None
            else ""
        ),
    ]
    if report.component_count > 1:
        for comp in report.components:
            cx, cy, cz = comp.extents_mm
            lines.append(
                f"    comp[{comp.index}]: {cx:.2f} x {cy:.2f} x {cz:.2f} mm | "
                f"Z=[{comp.bounds_min_mm[2]:.3f}, {comp.bounds_max_mm[2]:.3f}] | "
                f"vol={comp.signed_volume_mm3:.1f} mm^3 | wt={comp.is_watertight}"
            )
    if report.feature_notes:
        lines.append("  Feature checks:")
        for note in report.feature_notes:
            lines.append(f"    - {note}")
    if report.errors:
        lines.append("  Errors:")
        for err in report.errors:
            lines.append(f"    - {err}")
    return "\n".join(lines)


def _parse_float_csv(value: str, expected_len: int, flag_name: str) -> tuple[float, ...]:
    parts = [p.strip() for p in value.split(",")]
    if len(parts) != expected_len:
        raise argparse.ArgumentTypeError(
            f"{flag_name} expects {expected_len} comma-separated numbers (got {value!r})."
        )
    try:
        return tuple(float(p) for p in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Invalid float in {flag_name}: {value!r}") from exc


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for standalone STL validation (including temporary reprints)."""
    parser = argparse.ArgumentParser(
        description="Validate one or more binary STL files for 3D printing."
    )
    parser.add_argument(
        "stl_paths",
        nargs="+",
        type=Path,
        help="Binary STL file path(s) to validate.",
    )
    parser.add_argument(
        "--profile",
        type=str,
        default="auto",
        help=(
            "Model-specific feature check profile ('auto', 'none', or a registered profile name "
            "such as 'storage-bin', 'merry-christmas', 'phone-stand', 'phone-stand-bolt', "
            "'phone-stand-nut', 'phone-stand-leg', 'phone-stand-cradle')."
        ),
    )
    parser.add_argument(
        "--expected-components",
        type=int,
        default=None,
        help="Optional expected connected component count (applies to all given STLs).",
    )
    parser.add_argument(
        "--expected-extents",
        type=lambda s: _parse_float_csv(s, 3, "--expected-extents"),
        default=None,
        help="Optional expected X,Y,Z bounding extents in mm (e.g. '15.82,15.82,80.50').",
    )
    parser.add_argument(
        "--thread-mode",
        choices=("outer", "inner"),
        default=None,
        help="Optional generic radial thread probe mode for arbitrary single-part STLs.",
    )
    parser.add_argument(
        "--thread-z-range",
        type=lambda s: _parse_float_csv(s, 2, "--thread-z-range"),
        default=None,
        help="Required with --thread-mode: ZMIN,ZMAX in mm (e.g. '67.5,79.0').",
    )
    parser.add_argument(
        "--expected-pitch",
        type=float,
        default=None,
        help="Required with --thread-mode: expected thread pitch in mm (e.g. '2.0').",
    )
    parser.add_argument(
        "--min-thread-depth",
        type=float,
        default=0.70,
        help="Minimum required thread depth in mm when --thread-mode is used (default: 0.70).",
    )
    parser.add_argument(
        "--min-thread-peaks",
        type=int,
        default=3,
        help="Minimum required thread crests when --thread-mode is used (default: 3).",
    )
    parser.add_argument(
        "--expected-handedness",
        choices=("right", "left", "any"),
        default="right",
        help="Expected helical handedness when --thread-mode is used (default: right).",
    )
    parser.add_argument(
        "--pr-head-sha",
        type=str,
        default=None,
        help="Full Git SHA of the pull request head commit (if running on a PR).",
    )
    parser.add_argument(
        "--checkout-sha",
        type=str,
        default=None,
        help="Full Git SHA of the actual tested checkout (defaults to `git rev-parse HEAD`).",
    )
    parser.add_argument(
        "--commit",
        type=str,
        default=None,
        help="Alias for --checkout-sha when running locally.",
    )
    parser.add_argument(
        "--markdown-summary",
        type=Path,
        default=None,
        help="Optional path to append a Markdown summary table (e.g., GITHUB_STEP_SUMMARY).",
    )
    args = parser.parse_args(argv)
    if args.thread_mode is not None:
        if args.thread_z_range is None or args.expected_pitch is None:
            parser.error("--thread-mode requires both --thread-z-range and --expected-pitch.")
    return args


def _load_model_checks_module():
    """Import sibling `model_checks` cleanly whether invoked as package or script."""
    try:
        from . import model_checks  # type: ignore[no-redef]
        return model_checks
    except ImportError:
        import model_checks  # type: ignore[no-redef]
        return model_checks


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for validating committed or temporary single-part STL files."""
    args = parse_args(argv)
    model_checks = _load_model_checks_module()

    checkout_sha = args.checkout_sha or args.commit or current_git_commit()
    pr_head_sha = args.pr_head_sha or "N/A"
    reports: list[StlValidationReport] = []
    all_passed = True

    for stl_path in args.stl_paths:
        try:
            resolved_profile = model_checks.resolve_profile_name(stl_path, args.profile)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        if resolved_profile is not None:
            report = model_checks.validate_stl_with_profile(
                stl_path,
                profile_name=resolved_profile,
                expected_components=args.expected_components,
                expected_extents_mm=args.expected_extents,
            )
        else:
            report = validate_stl(
                stl_path,
                expected_components=args.expected_components,
                expected_extents_mm=args.expected_extents,
            )
            report.profile_name = "none"

        if args.thread_mode is not None and report.all_vertices_finite and report.component_count > 0:
            full_mesh, _, _ = load_stl_unrepaired(stl_path)
            handedness = None if args.expected_handedness == "any" else args.expected_handedness
            _, t_errs, t_note = evaluate_thread_check(
                full_mesh,
                label=stl_path.stem,
                mode=args.thread_mode,
                z_min=args.thread_z_range[0],
                z_max=args.thread_z_range[1],
                min_depth_mm=args.min_thread_depth,
                expected_pitch_mm=args.expected_pitch,
                min_peaks=args.min_thread_peaks,
                require_helical=True,
                expected_handedness=handedness,
            )
            report.errors.extend(t_errs)
            if t_note:
                report.feature_notes.append(t_note)

        reports.append(report)
        print(
            format_validation_report(
                report,
                checkout_sha=checkout_sha,
                pr_head_sha=pr_head_sha,
            )
        )
        all_passed = all_passed and report.passed

    if args.markdown_summary is not None:
        md_lines = [
            "### 3D Printing STL Validation",
            "",
            f"- **PR Head SHA**: `{pr_head_sha}`",
            f"- **Tested Checkout SHA**: `{checkout_sha}`",
            "",
            "| STL File | Profile | Status | Components | Dimensions (mm) | Volume (mm^3) | Full SHA-256 |",
            "| --- | --- | --- | ---: | --- | ---: | --- |",
        ]
        for r in reports:
            st = "PASS" if r.passed else "FAIL"
            prof = r.profile_name or "none"
            ex, ey, ez = r.extents_mm
            md_lines.append(
                f"| `{r.stl_path}` | `{prof}` | {st} | {r.component_count} | "
                f"{ex:.2f} × {ey:.2f} × {ez:.2f} | {r.signed_volume_mm3:.1f} | `{r.sha256}` |"
            )
        md_lines.append("")
        with args.markdown_summary.open("a", encoding="utf-8") as fh:
            fh.write("\n".join(md_lines) + "\n")

    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
