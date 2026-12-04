"""Unit circle primitive rendered as a triangle fan."""

import moderngl
import numpy as np
from pyglm import glm

from shapes.shape import Shape


class CircleBuffers:
    """Shared GPU vertex buffer for a 48-segment unit circle triangle fan."""

    vbo: moderngl.Buffer

    def __init__(self, ctx: moderngl.Context) -> None:
        a = np.linspace(0, 2 * np.pi, 49)[:-1]
        poly = np.asarray(np.c_[np.cos(a), np.sin(a)], dtype="f4")
        c = poly.mean(axis=0)  # Triangle fan origin at polygon centroid
        vertexes = np.insert(np.vstack([c, poly, poly[0]]).astype("f4"), 2, 0, axis=1)

        self.vbo = ctx.buffer(vertexes.tobytes())

    def adopt(self, ctx: moderngl.Context) -> tuple[moderngl.Buffer]:
        """Wrap the shared VBO handle for use in another OpenGL context."""
        return (ctx.external_buffer(self.vbo.glo, self.vbo.size),)

    def destroy(self) -> None:
        """Release the shared VBO object."""
        self.vbo.release()


class Circle(Shape):
    """Per-context circle primitive rendered with `moderngl.TRIANGLE_FAN`."""

    __vao: moderngl.VertexArray

    def __init__(
        self, ctx: moderngl.Context, prog: moderngl.Program, buffers: CircleBuffers
    ) -> None:
        super().__init__(prog)

        # Build a lightweight 9-sided polygon fan for small power-pill pickups.
        a = np.linspace(0, 2 * np.pi, 10)[:-1]
        poly = np.asarray(np.c_[np.cos(a), np.sin(a)], dtype="f4")
        c = poly.mean(axis=0)
        vertexes = np.insert(np.vstack([c, poly, poly[0]]).astype("f4"), 2, 0, axis=1)

        self.__vbo = ctx.buffer(vertexes.tobytes())
        self.__vao = ctx.simple_vertex_array(prog, self.__vbo, "pos")

    def release(self) -> None:
        """Release the context-local VAO."""
        self.__vao.release()

    def draw(self, transformation: glm.mat4, colour: tuple[float, ...]) -> None:
        """Render the circle with the given transformation and solid RGB color."""
        self.set_uniforms(transformation, colour=colour, textured=False)
        self.__vao.render(moderngl.TRIANGLE_FAN)
