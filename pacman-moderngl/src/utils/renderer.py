"""Per-window OpenGL renderer holding context-local VAOs and shader programs."""

import moderngl

from shapes.circle import Circle
from shapes.square import Square
from utils.consts import Shaders
from utils.resources import SharedResources


class Renderer:
    """Per-context rendering resources that adopt shared GPU buffers and textures."""

    ctx: moderngl.Context
    __prog: moderngl.Program
    __textures_gc: list[moderngl.Texture]  # Tracked for cleanup on shutdown

    # Context-local VAOs (VAOs cannot be shared across OpenGL contexts)
    square: Square
    circle: Circle

    # Adopted shared textures
    pacman_tex: moderngl.Texture
    arrow_tex: moderngl.Texture
    maze_tex: moderngl.Texture
    blinky_tex: moderngl.Texture
    clyde_tex: moderngl.Texture
    inky_tex: moderngl.Texture
    pinky_tex: moderngl.Texture
    scared_tex: moderngl.Texture

    def __init__(self, ctx: moderngl.Context, shared: SharedResources) -> None:
        self.ctx = ctx
        self.shared = shared
        self.__textures_gc = []

        # Adopt shared textures into this window's ModernGL context.
        self.pacman_tex = self.load_external_texture(ctx, shared.pacman_tex)
        self.arrow_tex = self.load_external_texture(ctx, shared.arrow_tex)
        self.maze_tex = self.load_external_texture(ctx, shared.maze_tex)
        self.blinky_tex = self.load_external_texture(ctx, shared.blinky_tex)
        self.clyde_tex = self.load_external_texture(ctx, shared.clyde_tex)
        self.inky_tex = self.load_external_texture(ctx, shared.inky_tex)
        self.pinky_tex = self.load_external_texture(ctx, shared.pinky_tex)
        self.scared_tex = self.load_external_texture(ctx, shared.scared_tex)

        # Enable standard alpha blending for transparent sprite regions.
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA

        # Compile shader program and build per-context VAOs.
        self.__prog = ctx.program(Shaders.main_vertex, Shaders.main_fragment)
        self.square = Square(self.ctx, self.__prog, shared.square)
        self.circle = Circle(self.ctx, self.__prog, shared.circle)

    def load_external_texture(
        self, ctx: moderngl.Context, shared_texture: moderngl.Texture
    ) -> moderngl.Texture:
        """Wrap an OpenGL texture handle from the shared anchor context."""
        texture = ctx.external_texture(
            shared_texture.glo,
            shared_texture.size,
            shared_texture.components,
            0,
            shared_texture.dtype,
        )
        self.__textures_gc.append(texture)
        return texture

    def destroy(self) -> None:
        """Release context-local VAOs, texture wrappers, and shader program."""
        self.square.release()
        self.circle.release()

        for texture in self.__textures_gc:
            texture.release()

        self.__prog.release()
