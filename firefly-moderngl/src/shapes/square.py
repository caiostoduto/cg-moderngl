import moderngl
import numpy as np
from pyglm import glm

from shapes.shape import Shape
from utils.window import WINDOW

VERTEXES = np.insert(
    np.asarray([[-1, -1], [1, -1], [1, 1], [-1, 1]], dtype="f4"),
    2,
    0,
    axis=1,
)
INDEXES = np.array([0, 1, 2, 2, 3, 0], dtype="u4")


class Square(Shape):
    """Unit quad in NDC [-1, 1]^2 for rendering 2D sprites and colored rectangles."""

    __vao: moderngl.VertexArray

    def __init__(self) -> None:
        super().__init__()

        self.__vbo = WINDOW.ctx.buffer(VERTEXES.tobytes())
        self.__ebo = WINDOW.ctx.buffer(INDEXES.tobytes())

        self.__vao = WINDOW.ctx.vertex_array(
            WINDOW.sprite_prog, self.__vbo, "pos", index_buffer=self.__ebo
        )

    def destroy(self) -> None:
        self.__vao.release()
        self.__vbo.release()
        self.__ebo.release()

    def draw(
        self,
        transformation: glm.mat4,
        *,
        colour: tuple[float] | None = None,
        texture: moderngl.Texture | None = None,
        sprite_index: int | None = None,
        sprite_columns: int | None = None,
    ) -> None:
        """Render the quad using either a solid color or a sprite-sheet texture."""
        # Exactly one of colour or texture must be provided.
        if (colour is None) == (texture is None):
            raise ValueError("must specify colour xor texture")

        if colour is not None:
            self.set_uniforms(transformation, colour=colour, textured=False)
        elif texture is not None:
            if sprite_columns is None or sprite_columns <= 0:
                raise ValueError("sprite_columns must be positive")
            if sprite_index is None or not 0 <= sprite_index < sprite_columns:
                raise ValueError("sprite_index must be within the sprite sheet columns")

            # Compute UV scale and horizontal offset for the requested sprite column.
            tile_scale = 1 / sprite_columns, 1.0
            tile_offset = sprite_index / sprite_columns, 0.0

            self.set_uniforms(
                transformation,
                textured=True,
                uv_offset=tile_offset,
                uv_scale=tile_scale,
            )

            texture.use(location=0)

        self.__vao.render(moderngl.TRIANGLES)

    def release(self) -> None:
        self.__vao.release()
        self.__vbo.release()
        self.__ebo.release()


SQUARE = Square()
