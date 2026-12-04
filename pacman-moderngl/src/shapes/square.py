"""Unit square primitive with shared VBO/EBO buffers and per-context VAO."""

import moderngl
import numpy as np
from pyglm import glm

from shapes.shape import Shape

VERTEXES = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], dtype=np.float32)
INDEXES = np.array([0, 1, 2, 2, 3, 0], dtype=np.uint32)


class SquareBuffers:
    """GPU vertex and index buffers for a unit quad, shared across GL contexts."""

    vbo: moderngl.Buffer
    ebo: moderngl.Buffer

    def __init__(self, ctx: moderngl.Context) -> None:
        self.vbo = ctx.buffer(VERTEXES.tobytes())
        self.ebo = ctx.buffer(INDEXES.tobytes())

    def adopt(self, ctx: moderngl.Context) -> tuple[moderngl.Buffer, moderngl.Buffer]:
        """Wrap the shared VBO and EBO handles for use in another OpenGL context."""
        return (
            ctx.external_buffer(self.vbo.glo, self.vbo.size),
            ctx.external_buffer(self.ebo.glo, self.ebo.size),
        )

    def destroy(self) -> None:
        """Release the shared VBO and EBO objects."""
        self.vbo.release()
        self.ebo.release()


class Square(Shape):
    """Per-context unit quad VAO supporting either solid colors or sprite sheets."""

    __vao: moderngl.VertexArray

    def __init__(
        self, ctx: moderngl.Context, prog: moderngl.Program, buffers: SquareBuffers
    ) -> None:
        super().__init__(prog)

        # VAOs are not shareable across OpenGL contexts, so each context builds its own
        # VAO referencing the shared VBO and EBO.
        vbo, ebo = buffers.adopt(ctx)
        self.__vao = ctx.vertex_array(prog, vbo, "pos", index_buffer=ebo)

    def release(self) -> None:
        """Release the context-local VAO."""
        self.__vao.release()

    def draw(
        self,
        transformation: glm.mat4,
        *,
        colour: tuple[float, ...] | None = None,
        texture: moderngl.Texture | None = None,
        sprite_index: int | None = None,
        sprite_columns: int | None = None,
    ) -> None:
        """Render the unit quad with either a solid RGB color or a sprite-sheet frame."""
        if (colour is None) == (texture is None):
            raise ValueError("must specify colour xor texture")

        if colour is not None:
            self.set_uniforms(transformation, colour=colour, textured=False)
        elif texture is not None:
            if sprite_columns is None or sprite_columns <= 0:
                raise ValueError("sprite_columns must be positive")
            if sprite_index is None or not 0 <= sprite_index < sprite_columns:
                raise ValueError("sprite_index must be within the sprite sheet columns")

            # Slice horizontal strip sprite sheet into equal-width UV columns.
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
