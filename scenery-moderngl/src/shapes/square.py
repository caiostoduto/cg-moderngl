"""Indexed quad primitive (unit square by default) backed by a VBO and EBO."""

import moderngl
import numpy as np
from numpy.typing import NDArray

from shapes.shape import Shape


class Square(Shape):
    """Four-vertex quad rendered as two triangles via an Element Buffer Object (EBO)."""

    __vao: moderngl.VertexArray

    def __init__(
        self,
        ctx: moderngl.Context,
        prog: moderngl.Program,
        vertexes: NDArray | None = None,
    ) -> None:
        """Create a unit square or custom 4-vertex quad on the GPU."""
        super().__init__(prog)

        if vertexes is None:
            vertexes = np.insert(
                np.asarray([[-1, -1], [1, -1], [1, 1], [-1, 1]], dtype="f4"),
                2,
                0,
                axis=1,
            )

        # Two counter-clockwise triangles sharing vertices 0 and 2
        indexes = np.array([0, 1, 2, 2, 3, 0], dtype="u4")

        self.__vbo = ctx.buffer(vertexes.tobytes())
        self.__ebo = ctx.buffer(indexes.tobytes())

        self.__vao = ctx.vertex_array(prog, self.__vbo, "pos", index_buffer=self.__ebo)

    def destroy(self) -> None:
        """Release the vertex array, vertex buffer, and index buffer."""
        self.__vao.release()
        self.__vbo.release()
        self.__ebo.release()

    def draw(self, model: NDArray, colour: tuple[float, float, float]) -> None:
        """Draw the quad with the given model matrix and RGB colour."""
        self.set_uniforms(model, colour)
        self.__vao.render(moderngl.TRIANGLES)
