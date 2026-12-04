from abc import abstractmethod

import moderngl

from models.model import Model
from shapes.square import SQUARE
from utils.transformations import S
from utils.window import WINDOW


class Screen(Model):
    """Base class for full-screen 2D overlays (title, pause, win, loss)."""

    def __init__(self):
        super().__init__()

    def _draw_screen_texture(self, texture: moderngl.Texture) -> None:
        """Draw the overlay texture preserving its aspect ratio without stretching.

        Because the unit quad spans NDC [-1, 1]^2, S(1, 1, 1) would stretch the
        texture to the window aspect ratio. Scaling down only the wider/taller
        axis leaves transparent margins so the 3D scene remains visible behind.
        """
        texture_aspect = texture.width / texture.height
        viewport_aspect = WINDOW.aspect_ratio

        if viewport_aspect > texture_aspect:
            scale_x, scale_y = texture_aspect / viewport_aspect, 1.0
        else:
            scale_x, scale_y = 1.0, viewport_aspect / texture_aspect

        SQUARE.draw(
            S(scale_x, scale_y, 1),
            texture=texture,
            sprite_index=0,
            sprite_columns=1,
        )

    def reset(self) -> None:
        pass

    @abstractmethod
    def on_add(self) -> None:
        pass

    @abstractmethod
    def on_remove(self) -> None:
        pass
