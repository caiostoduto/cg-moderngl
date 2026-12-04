"""Shared GPU buffers and textures owned by the anchor OpenGL context."""

import moderngl
from PIL import Image, ImageFile

from shapes.circle import CircleBuffers
from shapes.square import SquareBuffers
from utils.consts import Sprites


class SharedResources:
    """Shareable OpenGL objects (VBOs, EBOs, and textures) shared across all windows."""

    __textures_gc: list[moderngl.Texture]  # Tracked for cleanup on shutdown

    # Shared geometry buffers
    square: SquareBuffers
    circle: CircleBuffers

    # Shared sprite-sheet textures
    pacman_tex: moderngl.Texture
    arrow_tex: moderngl.Texture
    maze_tex: moderngl.Texture
    blinky_tex: moderngl.Texture
    clyde_tex: moderngl.Texture
    inky_tex: moderngl.Texture
    pinky_tex: moderngl.Texture
    scared_tex: moderngl.Texture

    def __init__(self, ctx: moderngl.Context) -> None:
        self.__textures_gc = []

        # Geometry buffers
        self.square = SquareBuffers(ctx)
        self.circle = CircleBuffers(ctx)

        # Pac-Man sprites
        self.pacman_tex = self.__load_sprite(ctx, Sprites.pacman)
        self.arrow_tex = self.__load_sprite(ctx, Sprites.arrow)

        # Maze sprite
        self.maze_tex = self.__load_sprite(ctx, Sprites.maze)

        # Ghost sprites
        self.blinky_tex = self.__load_sprite(ctx, Sprites.blinky)
        self.clyde_tex = self.__load_sprite(ctx, Sprites.clyde)
        self.inky_tex = self.__load_sprite(ctx, Sprites.inky)
        self.pinky_tex = self.__load_sprite(ctx, Sprites.pinky)
        self.scared_tex = self.__load_sprite(ctx, Sprites.scared)

    def __load_sprite(
        self, ctx: moderngl.Context, image: ImageFile
    ) -> moderngl.Texture:
        """Upload a PIL image as an RGBA OpenGL texture with nearest-neighbor filtering."""
        # Flip vertically so image rows align with OpenGL's bottom-left UV origin.
        rgba = image.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        texture = ctx.texture(rgba.size, 4, rgba.tobytes())

        # Use nearest-neighbor filtering to keep pixel-art sprites crisp when scaled.
        texture.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.__textures_gc.append(texture)

        return texture

    def destroy(self) -> None:
        """Release all shared textures."""
        for texture in self.__textures_gc:
            texture.release()
