"""Abstract base class for GPU-backed 2D geometric primitives."""

from abc import ABC, abstractmethod

import moderngl
from numpy.typing import NDArray


class Shape(ABC):
    """Base interface for drawable shapes bound to a ModernGL shader program."""

    __prog: moderngl.Program

    def __init__(self, prog: moderngl.Program) -> None:
        """Bind the shape to the given shader program."""
        self.__prog = prog

    def set_uniforms(
        self, transformation: NDArray, colour: tuple[float, float, float]
    ) -> None:
        """Upload the 4x4 model matrix and RGB colour to the shader uniforms."""
        # NumPy stores matrices in row-major order; transpose for GLSL column-major layout
        self.__prog["m"].write(transformation.T.astype("f4").tobytes())
        self.__prog["colour"].value = colour

    @abstractmethod
    def draw(
        self, transformation: NDArray, colour: tuple[float, float, float]
    ) -> None:
        """Render the shape using the provided model transform and RGB colour."""
        pass

    @abstractmethod
    def destroy(self) -> None:
        """Release all OpenGL buffers and vertex arrays owned by this shape."""
        pass
