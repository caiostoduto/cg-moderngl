"""Hierarchical 2D scene-graph node supporting layered parent-child transforms."""

from typing import Self

import numpy as np
from numpy.typing import NDArray

from models.model import Model
from utils.body import Body
from utils.renderer import Renderer
from utils.transformations import R, T


class Node(Model):
    """Transform node with attached geometry and back/front child subtrees."""

    pos_x: float
    pos_y: float
    angle: float
    bodies: list[Body]
    behind: list[Self]
    front: list[Self]
    visible: bool

    def __init__(self, pos_x: float = 0, pos_y: float = 0, angle: float = 0) -> None:
        """Initialize a node at (pos_x, pos_y) with rotation `angle` (radians)."""
        self.pos_x, self.pos_y, self.angle = pos_x, pos_y, angle
        self.bodies, self.behind, self.front = [], [], []
        self.visible = True

    def add(self, *bodies: Body) -> Self:
        """Attach one or more Body instances to this node and return self."""
        self.bodies.extend(bodies)
        return self

    def update(self) -> None:
        """No-op default update; parent models drive node transforms externally."""
        pass

    def draw(self, renderer: Renderer, parent: NDArray = None) -> None:
        """Propagate the parent transform and draw behind children, bodies, then front children."""
        if parent is None:
            parent = np.eye(3, dtype="f4")

        if not self.visible:
            return

        # Compose world transform: parent * T(pos_x, pos_y) * R(angle)
        world = parent @ T(self.pos_x, self.pos_y, 0) @ R(self.angle)

        # Layered painter's traversal: background children -> own shapes -> foreground children
        for c in self.behind:
            c.draw(renderer, world)
        for s in self.bodies:
            s.shape.draw(world @ s.local, s.colour)
        for c in self.front:
            c.draw(renderer, world)

    def destroy(self) -> None:
        """Recursively release all child nodes and attached shape resources."""
        for c in self.behind + self.front:
            c.destroy()

        for s in self.bodies:
            s.shape.destroy()
