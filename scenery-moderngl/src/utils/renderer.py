"""Central ModernGL renderer managing shaders, depth state, and shared primitives."""

import moderngl
import numpy as np

from consts.shaders import FRAGMENT_PRINCIPAL, VERTEX_PRINCIPAL
from shapes.blob import Blob
from shapes.circle import Circle
from shapes.square import Square
from shapes.triangle import Triangle


class Renderer:
    """Owns the shared shader program, reusable VAOs, and shape factories."""

    ctx: moderngl.Context
    prog: moderngl.Program

    # Reusable unit primitives shared across models to minimize GPU allocations
    circle: Circle
    square: Square

    def __init__(self, ctx: moderngl.Context) -> None:
        """Configure depth testing, compile shaders, and build shared primitives."""
        self.ctx = ctx

        # Enable depth testing with '<=' so coplanar 2D shapes follow painter's order
        # while distinct Z layers (sky/grass, character, confetti) occlude properly
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.depth_func = "<="

        self.prog = ctx.program(VERTEX_PRINCIPAL, FRAGMENT_PRINCIPAL)

        self.circle = Circle(self.ctx, self.prog)
        self.square = Square(self.ctx, self.prog)

    def create_blob(self, pts: list[tuple[float, float]], smooth: bool) -> Blob:
        """Create a new closed polygon (optionally Catmull-Rom smoothed)."""
        return Blob(self.ctx, self.prog, pts, smooth)

    def create_square(self, pts: list[tuple[float, float]]) -> Square:
        """Create a custom 4-vertex quad in the z = 0 plane."""
        return Square(
            self.ctx, self.prog, np.insert(np.asarray(pts, dtype="f4"), 2, 0, axis=1)
        )

    def create_triangle(self, pts: list[tuple[float, float]]) -> Triangle:
        """Create a custom 3-vertex triangle in the z = 0 plane."""
        return Triangle(
            self.ctx, self.prog, np.insert(np.asarray(pts, dtype="f4"), 2, 0, axis=1)
        )

    def destroy(self) -> None:
        """Release shared primitives and the compiled shader program."""
        self.circle.destroy()
        self.square.destroy()
        self.prog.release()
