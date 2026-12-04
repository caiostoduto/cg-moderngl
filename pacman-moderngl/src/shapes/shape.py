"""Abstract base class for renderable 2D primitives."""

from abc import ABC, abstractmethod

import moderngl
from pyglm import glm


class Shape(ABC):
    """Base class that caches shader uniform handles for fast per-draw updates."""

    __m: moderngl.Uniform
    __colour: moderngl.Uniform
    __use_sprite: moderngl.Uniform
    __sprite: moderngl.Uniform
    __uv_offset: moderngl.Uniform
    __uv_scale: moderngl.Uniform

    def __init__(self, prog: moderngl.Program) -> None:
        # Resolve uniform locations once to avoid repeated string lookups per draw call.
        self.__m = prog["m"]
        self.__colour = prog["colour"]
        self.__use_sprite = prog["use_sprite"]
        self.__sprite = prog["sprite"]
        self.__uv_offset = prog["uv_offset"]
        self.__uv_scale = prog["uv_scale"]

        # Sprites always bind to texture unit 0.
        self.__sprite.value = 0

    def set_uniforms(
        self,
        transformation: glm.mat4,
        textured: bool,
        *,
        colour: tuple[float, ...] = (0, 0, 0),
        uv_offset: tuple[float, float] = (0.0, 0.0),
        uv_scale: tuple[float, float] = (1.0, 1.0),
    ) -> None:
        """Upload transformation, color/sprite toggle, and UV slice uniforms."""
        self.__m.write(transformation.to_bytes())
        self.__colour.value = colour
        self.__use_sprite.value = textured
        self.__uv_offset.value = uv_offset
        self.__uv_scale.value = uv_scale

    @abstractmethod
    def draw(self, transformation, colour) -> None:
        """Render the primitive with the given transformation and appearance."""

    @abstractmethod
    def release(self) -> None:
        """Release OpenGL resources owned by this primitive."""
