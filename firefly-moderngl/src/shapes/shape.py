from abc import ABC, abstractmethod

import moderngl
from pyglm import glm

from utils.window import WINDOW


class Shape(ABC):
    """Base class for 2D NDC shapes rendered with the sprite shader."""

    # Uniform handles resolved once at initialization to avoid per-draw string lookups.
    __m: moderngl.Uniform
    __colour: moderngl.Uniform
    __use_sprite: moderngl.Uniform
    __sprite: moderngl.Uniform
    __uv_offset: moderngl.Uniform
    __uv_scale: moderngl.Uniform

    def __init__(self):
        self.__m = WINDOW.sprite_prog["m"]
        self.__colour = WINDOW.sprite_prog["colour"]
        self.__use_sprite = WINDOW.sprite_prog["use_sprite"]
        self.__sprite = WINDOW.sprite_prog["sprite"]
        self.__uv_offset = WINDOW.sprite_prog["uv_offset"]
        self.__uv_scale = WINDOW.sprite_prog["uv_scale"]

        # Sprite textures are always bound to texture unit 0.
        self.__sprite.value = 0

    def set_uniforms(
        self,
        transformation: glm.mat4,
        textured: bool,
        *,
        colour: tuple[float] = (0, 0, 0),
        uv_offset: tuple[float, float] = (0.0, 0.0),
        uv_scale: tuple[float, float] = (1.0, 1.0),
    ) -> None:
        """Upload transform, color/texture mode, and sprite-sheet UV uniforms."""
        self.__m.write(transformation.to_bytes())
        self.__colour.value = colour
        self.__use_sprite.value = textured
        self.__uv_offset.value = uv_offset
        self.__uv_scale.value = uv_scale

    @abstractmethod
    def draw(self, transformation, colour) -> None:
        pass

    @abstractmethod
    def release(self) -> None:
        pass
