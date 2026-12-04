from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from pyglm import glm

from utils.consts import EPS, MIN_TAN
from utils.transformations import S, T


def normalize(v: NDArray[np.float32]) -> NDArray[np.float32]:
    norm = np.linalg.norm(v, axis=1, keepdims=True)
    return (v / np.maximum(norm, EPS)).astype("f4")


def edges_cross(
    vertices: NDArray[np.float32], faces: NDArray[np.uint32]
) -> NDArray[np.float32]:
    """Return unnormalized (A - C) x (B - C) per face (direction = normal, norm = 2 * area)."""
    a, b, c = (vertices[faces[:, i]] for i in range(3))
    return np.cross(a - c, b - c)


def compute_tangent(
    vertices: NDArray[np.float32],
    faces: NDArray[np.uint32],
    normals: NDArray[np.float32],
    uv: NDArray[np.float32],
) -> NDArray[np.float32]:
    """Compute one vertex tangent (x, y, z, handedness w) per vertex.

    Solves the per-face 2x2 UV edge system for tangent and bitangent, accumulates
    them per vertex, applies Gram-Schmidt orthogonalization against the vertex
    normal, and normalizes the result.
    """
    a, b, c = (vertices[faces[:, i]] for i in range(3))
    ta, tb, tc = (uv[faces[:, i]] for i in range(3))

    e1, e2 = b - a, c - a
    # Corresponding triangle edges in UV space, one (F, 1) column per component.
    du1, dv1 = np.split(tb - ta, 2, axis=1)
    du2, dv2 = np.split(tc - ta, 2, axis=1)

    det = du1 * dv2 - du2 * dv1
    # Degenerate UV faces (det ~ 0) contribute zero weight.
    r = np.zeros_like(det)
    valid = np.abs(det) > EPS
    r[valid] = 1.0 / det[valid]

    t_face = (dv2 * e1 - dv1 * e2) * r
    b_face = (du1 * e2 - du2 * e1) * r

    acc_t = np.zeros_like(vertices, dtype="f8")
    acc_b = np.zeros_like(vertices, dtype="f8")
    for i in range(3):
        np.add.at(acc_t, faces[:, i], t_face)
        np.add.at(acc_b, faces[:, i], b_face)

    # Gram-Schmidt: remove the component of t along the vertex normal.
    n = normals.astype("f8")
    t = acc_t - n * np.sum(n * acc_t, axis=1, keepdims=True)
    norm = np.linalg.norm(t, axis=1, keepdims=True)

    # Fallback for vertices with degenerate tangents: cross n with the coordinate
    # axis most orthogonal to n.
    orphans = (norm < MIN_TAN).ravel()
    if orphans.any():
        axis = np.zeros((orphans.sum(), 3))
        smallest = np.argmin(np.abs(n[orphans]), axis=1)
        axis[np.arange(orphans.sum()), smallest] = 1.0
        t[orphans] = np.cross(n[orphans], axis)
        norm = np.linalg.norm(t, axis=1, keepdims=True)

    t = t / np.maximum(norm, EPS)

    # Store handedness w = -1 where (n x t) opposes the accumulated bitangent.
    w = np.where(np.sum(np.cross(n, t) * acc_b, axis=1) < 0.0, -1.0, 1.0)
    return np.hstack([t, w[:, None]]).astype("f4")


def read_off(off_path: Path) -> tuple[NDArray[np.float32], NDArray[np.uint32]]:
    """Read a triangulated OFF file and return (vertices, faces)."""
    fields = []
    for line in off_path.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if line:
            fields.extend(line.split())

    if fields[0].upper() != "OFF":
        raise ValueError(f"{off_path}: File must start with OFF")

    n_vertices, n_faces = int(fields[1]), int(fields[2])
    p = 4  # fields[3] is the edge count (ignored)

    vertices = np.array(fields[p : p + 3 * n_vertices], dtype="f4").reshape(
        n_vertices, 3
    )
    p += 3 * n_vertices

    # Each triangular face has 4 fields: vertex count (3) followed by 3 indices.
    faces = np.array(fields[p : p + 4 * n_faces], dtype="u4").reshape(n_faces, 4)
    if not (faces[:, 0] == 3).all():
        raise ValueError(
            f"{off_path}: There are non-triangle faces; triangulate the mesh before exporting"
        )

    return vertices, np.ascontiguousarray(faces[:, 1:])


def read_uv(uv_path: Path, n_vertices: int) -> NDArray[np.float32]:
    """Read an exported .uv sidecar file with one 'u v' pair per OFF vertex."""
    fields = []
    for line in uv_path.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if line:
            fields.extend(line.split())

    if len(fields) != 2 * n_vertices:
        raise ValueError(
            f"{uv_path}: expected {n_vertices} u v pairs, found {len(fields) / 2:g}"
        )
    return np.array(fields, dtype="f4").reshape(n_vertices, 2)


class Mesh:
    """Triangle mesh container supporting framing, normals, UVs, and UV-seam splitting."""

    vertices: NDArray[np.float32]
    faces: NDArray[np.uint32]
    center: NDArray[np.float32]
    radius: float
    face_normals: NDArray[np.float32]
    vertex_normals: NDArray[np.float32]
    uv: NDArray[np.float32]

    def __init__(
        self,
        vertices: NDArray[np.float32],
        faces: NDArray[np.uint32],
        uv: NDArray[np.float32] | None = None,
    ) -> None:
        self.vertices = vertices
        self.faces = faces

        minimum = self.vertices.min(axis=0)
        maximum = self.vertices.max(axis=0)
        self.center = 0.5 * (minimum + maximum)

        self.radius = float(np.linalg.norm(vertices - self.center, axis=1).max())

        self.face_normals = self.compute_face_normals()
        self.vertex_normals = self.compute_vertex_normals()

        self.uv = (
            uv if uv is not None else self.coordinates(type="cylindrical", axis="y")
        )

    def compute_face_normals(self) -> NDArray[np.float32]:
        return normalize(edges_cross(self.vertices, self.faces))

    def compute_vertex_normals(self) -> NDArray[np.float32]:
        """Compute area-weighted smooth vertex normals without Python per-face loops."""
        n = edges_cross(self.vertices, self.faces)

        acc = np.zeros_like(self.vertices)
        # Using np.add.at ensures repeated vertex indices accumulate all incident faces.
        for i in range(3):
            np.add.at(acc, self.faces[:, i], n)
        return normalize(acc)

    def framing_matrix(self, F: float = 1.0) -> glm.mat4:
        """Return S(F/r) @ T(-c), mapping the bounding sphere to radius F at the origin."""
        s = F / self.radius
        return S(s, s, s) @ T(*(-self.center))

    def smooth(self) -> tuple[NDArray[np.float32], NDArray[np.uint32]]:
        """Return interleaved (data, indices) with vertex positions and smooth normals (V, 6)."""
        data = np.hstack([self.vertices, self.vertex_normals])
        return data.astype("f4"), self.faces

    def faceted(self) -> NDArray[np.float32]:
        """Return unindexed vertex data with flat face normals (3F, 6)."""
        pos = self.vertices[self.faces]  # (F, 3, 3)
        nor = np.repeat(self.face_normals[:, None], 3, axis=1)
        return np.concatenate([pos, nor], axis=2).reshape(-1, 6).astype("f4")

    def coordinates(
        self, type: str = "cylindrical", axis: str = "y"
    ) -> NDArray[np.float32]:
        """Generate procedural cylindrical or spherical (u, v) coordinates around `axis`."""
        polar_axis = {"y": [0, 1, 2], "z": [1, 2, 0], "x": [2, 0, 1]}
        if axis not in polar_axis:
            raise ValueError(f"invalid axis: {axis}")
        # Express vertices relative to the bounding-box center with the polar axis along Y.
        p = (self.vertices - self.center)[:, polar_axis[axis]]
        px, py, pz = p[:, 0], p[:, 1], p[:, 2]

        # Both mappings share u: azimuth around the polar axis mapped from (-pi, pi] to [0, 1].
        u = np.arctan2(px, pz) / (2.0 * np.pi) + 0.5

        if type == "cylindrical":  # Normalized height in [0, 1]
            v = (py - py.min()) / max(py.max() - py.min(), EPS)
        elif type == "spherical":  # Normalized elevation in [0, 1]
            norm = np.maximum(np.linalg.norm(p, axis=1), EPS)
            phi = np.arcsin(np.clip(py / norm, -1.0, 1.0))
            v = phi / np.pi + 0.5
        else:
            raise ValueError(f"invalid type: {type}")

        return np.stack([u, v], axis=1).astype("f4")

    def fix_seam(
        self, uv: NDArray[np.float32]
    ) -> tuple[NDArray[np.float32], NDArray[np.uint32], NDArray[np.uint32]]:
        """Duplicate vertices along the UV wraparound seam.

        For any triangle spanning the seam (max(u) - min(u) > 0.5), vertices on
        the u < 0.5 side are duplicated with u + 1.0 and reassigned to the
        triangle. Returns (uv, faces, origin) where origin[k] is the original
        vertex index for the k-th duplicate.
        """
        faces = self.faces.copy()
        n = len(uv)
        copies = {}  # original vertex index -> duplicated vertex index
        origin, extra_uv = [], []
        half_turn = 0.5

        for f, face in enumerate(faces):
            u = uv[face, 0]
            if u.max() - u.min() <= half_turn:
                continue  # Triangle does not cross the UV seam
            for k in range(3):
                i = face[k]
                if uv[i, 0] >= half_turn:  # Only duplicate the u ~ 0 side
                    continue
                if i not in copies:
                    copies[i] = n + len(origin)
                    origin.append(i)
                    extra_uv.append((uv[i, 0] + 1.0, uv[i, 1]))
                faces[f, k] = copies[i]

        if origin:
            uv = np.vstack([uv, np.array(extra_uv, dtype="f4")])
        return uv, faces, np.array(origin, dtype="u4")

    def textured(
        self, fix_seam: bool = True
    ) -> tuple[NDArray[np.float32], NDArray[np.uint32]]:
        """Return interleaved (data, indices) with 8 floats per vertex: pos (3), normal (3), uv (2)."""
        vertices, normals = self.vertices, self.vertex_normals
        uv = self.uv

        faces = self.faces
        if fix_seam:
            uv, faces, origin = self.fix_seam(uv)
            # Duplicated seam vertices inherit the original position and normal.
            vertices = np.vstack([vertices, vertices[origin]])
            normals = np.vstack([normals, normals[origin]])

        data = np.hstack([vertices, normals, uv]).astype("f4")
        return data, faces.astype("u4")
