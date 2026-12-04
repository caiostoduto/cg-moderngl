from pyglm import glm

__all__ = ("Rx", "Ry", "Rz", "S", "T")

_IDENTITY = glm.mat4(1.0)


def Rx(angle: float) -> glm.mat4:
    """Rotation matrix around the X axis (radians)."""
    return glm.rotate(_IDENTITY, angle, glm.vec3(1.0, 0.0, 0.0))


def Ry(angle: float) -> glm.mat4:
    """Rotation matrix around the Y axis (radians)."""
    return glm.rotate(_IDENTITY, angle, glm.vec3(0.0, 1.0, 0.0))


def Rz(angle: float) -> glm.mat4:
    """Rotation matrix around the Z axis (radians)."""
    return glm.rotate(_IDENTITY, angle, glm.vec3(0.0, 0.0, 1.0))


def S(sx: float, sy: float, sz: float) -> glm.mat4:
    """Non-uniform scale matrix."""
    return glm.scale(_IDENTITY, glm.vec3(sx, sy, sz))


def T(x: float, y: float, z: float) -> glm.mat4:
    """Translation matrix."""
    return glm.translate(_IDENTITY, glm.vec3(x, y, z))
