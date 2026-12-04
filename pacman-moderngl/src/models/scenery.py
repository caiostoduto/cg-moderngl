"""Maze geometry, collectible biscuits/pills, and per-window viewport culling."""

from copy import deepcopy

from pyglm import glm

from models.model import Model
from utils.consts import Map
from utils.renderer import Renderer
from utils.transformations import S, T
from utils.window import Window


class Scenery(Model):
    """Cached maze walls, biscuits, and power pills with per-window culling."""

    map: list[list[int]]

    def __init__(self) -> None:
        super().__init__()
        self.reset()

    def reset(self) -> None:
        """Restore the maze grid and rebuild cached tile transformation lists."""
        self.map = deepcopy(Map.map)
        self._rebuild_lists()

    def _rebuild_lists(self) -> None:
        """Precompute world-space positions and model matrices for all maze elements."""
        base_x = -Map.map_scale[0] + Map.tile_size
        base_y = Map.map_scale[1] - Map.tile_size
        step = 2 * Map.tile_size

        self.walls: list[tuple[float, float, glm.mat4]] = []
        self.biscuits: list[tuple[int, int, float, float, glm.mat4]] = []
        self.pills: list[tuple[int, int, float, float, glm.mat4]] = []
        self.biscuits_count: int = 0

        for i in range(Map.map_size[1]):
            for j in range(Map.map_size[0]):
                x = base_x + step * j
                y = base_y - step * i
                match self.map[i][j]:
                    case Map.MapElement.WALL.value:
                        transform = T(x, y, 0) @ S(Map.tile_size, Map.tile_size)
                        self.walls.append((x, y, transform))
                    case Map.MapElement.BISCUIT.value:
                        transform = T(x, y, 0) @ S(
                            Map.tile_size / 10, Map.tile_size / 10
                        )
                        self.biscuits.append((i, j, x, y, transform))
                        self.biscuits_count += 1
                    case Map.MapElement.PILL.value:
                        transform = T(x, y, 0) @ S(Map.tile_size / 5, Map.tile_size / 5)
                        self.pills.append((i, j, x, y, transform))

    def update(self, _dt: float) -> None:
        """No per-frame simulation needed for static maze tiles."""

    def draw(self, win: Window, renderer: Renderer) -> None:
        """Render only the walls, biscuits, and pills visible inside `win`."""
        min_x, min_y, max_x, max_y = win.canvas_view()
        margin = Map.tile_size

        for x, y, transform in self.walls:
            if (
                x + margin < min_x
                or x - margin > max_x
                or y + margin < min_y
                or y - margin > max_y
            ):
                continue
            renderer.square.draw(win.local @ transform, colour=(0.1, 0, 1))

        for _, _, x, y, transform in self.biscuits:
            if (
                x + margin < min_x
                or x - margin > max_x
                or y + margin < min_y
                or y - margin > max_y
            ):
                continue
            renderer.square.draw(win.local @ transform, colour=(0, 1, 0))

        for _, _, x, y, transform in self.pills:
            if (
                x + margin < min_x
                or x - margin > max_x
                or y + margin < min_y
                or y - margin > max_y
            ):
                continue
            renderer.circle.draw(win.local @ transform, colour=(1, 0, 1))
