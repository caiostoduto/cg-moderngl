from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from pyglm import glm

from utils.consts import HALF_WORLD_SIZE, TILE_SIZE
from utils.mesh import Mesh, read_off, read_uv


@dataclass
class Geometry:
    """Interleaved vertex buffer (pos, normal, uv), triangle indices, and framing transform."""

    data: NDArray[np.float32]
    indices: NDArray[np.int32]
    framing: glm.mat4 = field(default_factory=lambda: glm.mat4(1.0))

    def __post_init__(self) -> None:
        if self.data.dtype != np.float32:
            raise TypeError("Geometry.data must be float32")

        if self.data.size % 8 != 0:
            raise ValueError(
                "Geometry.data must have 8 floats per vertex (pos 3, normal 3, uv 2)"
            )

        if self.indices.dtype != np.int32:
            if not np.issubdtype(self.indices.dtype, np.integer):
                raise TypeError("Geometry.indices must be integer indices")

            info = np.iinfo(np.int32)
            if self.indices.size and (
                self.indices.min() < info.min or self.indices.max() > info.max
            ):
                raise ValueError("Geometry.indices do not fit in int32")

            self.indices = self.indices.astype(np.int32)


def off_geometry(
    off_path: Path,
    uv_path: Path | None = None,
    fix_seam: bool = True,
) -> Geometry:
    """Load an OFF mesh (with optional UV sidecar) and return processed Geometry."""
    vertices, faces = read_off(off_path)
    uv = read_uv(uv_path, len(vertices)) if uv_path is not None else None
    mesh = Mesh(vertices, faces, uv)
    data, indices = mesh.textured(fix_seam=fix_seam)
    return Geometry(data, indices, mesh.framing_matrix())


def floor_geometry(half: float = HALF_WORLD_SIZE, tile: float = TILE_SIZE) -> Geometry:
    """Build a ground quad on the XZ plane with UVs scaled to repeat every `tile` units."""
    h, t = np.float32(half), np.float32(tile)

    # fmt: off
    data = np.array([
        -h, 0, -h,  0, 1, 0,  -h/t, -h/t,
        -h, 0,  h,  0, 1, 0,  -h/t,  h/t,
         h, 0,  h,  0, 1, 0,   h/t,  h/t,
         h, 0, -h,  0, 1, 0,   h/t, -h/t,
    ], dtype="f4")
    # fmt: on
    indices = np.array([0, 1, 2, 0, 2, 3], dtype="i4")

    return Geometry(data, indices)
