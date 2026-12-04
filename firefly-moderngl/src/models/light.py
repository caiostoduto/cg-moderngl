import struct

import numpy as np
from pyglm import glm

from utils.consts import MAX_LIGHTS


class Light:
    """Scene light source (directional or point) packed into std140 UBO format."""

    pos: glm.vec3
    intensity: glm.vec3
    directional: bool

    def __init__(self, position=None, intensity=None, directional=False):
        self.pos = position if position is not None else glm.vec3(1.6, 1.4, 2.4)
        self.intensity = intensity if intensity is not None else glm.vec3(1.0, 1.0, 1.0)
        self.directional = directional

    def tobytes(self):
        """Serialize to 32 bytes matching the GLSL std140 Light struct layout."""
        return (
            self.pos.to_bytes()
            + bytes(4)  # offset 0: vec3 (12B) + 4B padding -> 16B alignment
            + self.intensity.to_bytes()  # offset 16: vec3 (12B)
            + struct.pack("I", int(self.directional))  # offset 28: bool/uint (4B)
        )  # total: 32 bytes


def select_lights(lights, ref_pos, n=MAX_LIGHTS):
    """Return all directional lights plus the nearest point lights up to `n` in O(n) time."""
    # Directional lights are global (position-independent) and always preserved.
    directional = [l for l in lights if l.directional]
    points = [l for l in lights if not l.directional]

    k = n - len(directional)
    if k <= 0:
        return directional[:n]
    if len(points) <= k:  # All point lights fit within the UBO budget
        return directional + points

    pos = np.array([l.pos.to_list() for l in points], dtype=np.float32)
    ref = np.array(ref_pos.to_list(), dtype=np.float32)
    d2 = np.sum((pos - ref) ** 2, axis=1)
    idx = np.argpartition(d2, k)[:k]  # Select the k nearest without full sorting
    return directional + [points[i] for i in idx]
