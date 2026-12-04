"""Procedural unit circle rendered as a triangle fan."""

import moderngl
import numpy as np
from numpy.typing import NDArray

from shapes.shape import Shape


class Circle(Shape):
    """Unit circle tessellated into a 48-segment triangle fan."""

    __vbo: moderngl.Buffer
    __vao: moderngl.VertexArray

    def __init__(self, ctx: moderngl.Context, prog: moderngl.Program) -> None:
        """Generate unit circle vertices and upload them to a GPU VBO/VAO."""
        super().__init__(prog)

        # Sample 48 evenly spaced angles around [0, 2*pi)
        a = np.linspace(0, 2 * np.pi, 49)[:-1]
        poly = np.asarray(np.c_[np.cos(a), np.sin(a)], dtype="f4")

        # Anchor a triangle fan at the centroid and repeat poly[0] to close the loop
        c = poly.mean(axis=0)
        vertexes = np.insert(np.vstack([c, poly, poly[0]]).astype("f4"), 2, 0, axis=1)

        self.__vbo = ctx.buffer(vertexes.tobytes())
        self.__vao = ctx.simple_vertex_array(prog, self.__vbo, "pos")

    def draw(self, model: NDArray, colour: tuple[float, float, float]) -> None:
        """Draw the circle with the given model matrix and RGB colour."""
        self.set_uniforms(model, colour)
        self.__vao.render(moderngl.TRIANGLE_FAN)

    def destroy(self) -> None:
        """Release the vertex buffer and vertex array."""
        self.__vbo.release()
        self.__vao.release()
