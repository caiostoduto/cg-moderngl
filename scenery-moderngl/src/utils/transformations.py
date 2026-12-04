"""4x4 homogeneous transformation matrices for 2D/3D affine transforms."""

import math

import numpy as np
from numpy.typing import NDArray


def R(a: float) -> NDArray:
    """Build a 4x4 counter-clockwise rotation matrix around the Z axis (radians)."""
    c, s = math.cos(a), math.sin(a)
    return np.array(
        [
            [c, -s, 0, 0],
            [s, c, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1],
        ],
        dtype="f4",
    )


def S(sx: float, sy: float) -> NDArray:
    """Build a 4x4 non-uniform scaling matrix along the X and Y axes."""
    return np.array(
        [
            [sx, 0, 0, 0],
            [0, sy, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1],
        ],
        dtype="f4",
    )


def T(x: float, y: float, z: float) -> NDArray:
    """Build a 4x4 homogeneous translation matrix by (x, y, z)."""
    return np.array(
        [
            [1, 0, 0, x],
            [0, 1, 0, y],
            [0, 0, 1, z],
            [0, 0, 0, 1],
        ],
        dtype="f4",
    )
