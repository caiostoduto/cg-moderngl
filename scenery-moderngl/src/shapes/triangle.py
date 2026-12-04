"""Arbitrary triangle primitive backed by a VBO and VAO."""

import moderngl
from numpy.typing import NDArray

from shapes.shape import Shape


class Triangle(Shape):
    """Single triangle defined by three 3D vertices."""

    def __init__(
        self,
        ctx: moderngl.Context,
        prog: moderngl.Program,
        vertexes: NDArray | None = None,
    ) -> None:
        """Upload triangle vertices to the GPU."""
        super().__init__(prog)

        self.__vbo = ctx.buffer(vertexes.tobytes())
        self.__vao = ctx.vertex_array(prog, self.__vbo, "pos")

    def destroy(self) -> None:
        """Release the vertex array and vertex buffer."""
        self.__vao.release()
        self.__vbo.release()

    def draw(self, model: NDArray, colour: tuple[float, float, float]) -> None:
        """Draw the triangle with the given model matrix and RGB colour."""
        self.set_uniforms(model, colour)
        self.__vao.render(moderngl.TRIANGLES)
