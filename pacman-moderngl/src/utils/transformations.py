"""2D affine transformation matrix helpers built on PyGLM."""

from pyglm import glm

__all__ = ("R", "S", "T")

_IDENTITY = glm.mat4(1.0)


def R(a: float) -> glm.mat4:
    """Return a 4x4 rotation matrix of `a` radians around the Z axis."""
    return glm.rotate(_IDENTITY, a, glm.vec3(0.0, 0.0, 1.0))


def S(sx: float, sy: float) -> glm.mat4:
    """Return a 4x4 scaling matrix along the X and Y axes."""
    return glm.scale(_IDENTITY, glm.vec3(sx, sy, 1.0))


def T(x: float, y: float, z: float) -> glm.mat4:
    """Return a 4x4 translation matrix by `(x, y, z)`."""
    return glm.translate(_IDENTITY, glm.vec3(x, y, z))
