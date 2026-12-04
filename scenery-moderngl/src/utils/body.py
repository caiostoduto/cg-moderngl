"""Drawable geometry attachment combining a Shape, colour, and local transform."""

from numpy.typing import NDArray

from shapes.shape import Shape
from utils.transformations import R, S, T


class Body:
    """Pairs a Shape with an RGB colour and a static local TRS matrix."""

    shape: Shape
    colour: tuple[float, float, float]
    local: NDArray

    def __init__(
        self,
        shape: Shape,
        colour: tuple[float, float, float],
        x: float = 0,
        y: float = 0,
        sx: float = 1,
        sy: float = 1,
        rot: float = 0,
    ) -> None:
        """Precompute the local Scale -> Rotate -> Translate matrix (T @ R @ S)."""
        self.shape, self.colour = shape, colour
        self.local = T(x, y, 0) @ R(rot) @ S(sx, sy)
