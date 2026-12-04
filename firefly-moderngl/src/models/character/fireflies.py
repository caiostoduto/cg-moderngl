import math
from dataclasses import dataclass

import moderngl
import numpy as np
from pyglm import glm

from models.character.character import Character
from models.component.scoreboard import Scoreboard
from models.light import Light
from models.model import Model
from utils.consts import RADIUS_CELLS, TILE_SIZE
from utils.transformations import T
from utils.window import WINDOW

RADIUS = 0.03
SEGMENTS = 16
RINGS = 12

SEED = 11
Y_RANGE = (0.4, 2.4)
FIREFLY_PROBABILITY = 0.8  # ~0.8 fireflies per TILE_SIZE x TILE_SIZE cell

COLOUR = glm.vec3(1.0, 0.9, 0.3)


@dataclass
class _Firefly:
    pos: glm.vec3
    phase: float
    light: Light
    cell: tuple[int, int]


def uv_sphere(radius: float, segments: int, rings: int) -> np.ndarray:
    """Generate an indexed parametric UV sphere (vertices, triangle indices).

    Parametrization:
        x = r * sin(theta) * cos(phi)
        y = r * cos(theta)
        z = r * sin(theta) * sin(phi)
    """
    theta = np.linspace(0.0, np.pi, rings + 1, dtype="f4").reshape(-1, 1)
    phi = np.linspace(0.0, 2.0 * np.pi, segments + 1, dtype="f4").reshape(1, -1)

    sin_theta = np.sin(theta)
    x = sin_theta * np.cos(phi)
    y = np.cos(theta) * np.ones_like(phi)
    z = sin_theta * np.sin(phi)

    vertices = np.float32(radius) * np.stack((x, y, z), axis=-1)

    # Triangulate each (ring, segment) quad using index = i * rows + j.
    rows = segments + 1
    a = rows * np.arange(rings, dtype="u4").reshape(-1, 1) + np.arange(
        segments, dtype="u4"
    ).reshape(1, -1)

    b = a + rows  # Same column, next ring down
    c = b + 1  # Next column right, next ring down
    d = a + 1  # Next column right, same ring

    indices = np.concatenate((np.stack((a, c, b), axis=2), np.stack((a, d, c), axis=2)))
    return vertices, indices.reshape(-1)


class Fireflies(Model):
    """Cell-streamed firefly swarm with pooled point lights and pulsing emissive spheres."""

    __vao: moderngl.VertexArray
    __vbo: moderngl.Buffer
    __ebo: moderngl.Buffer
    __model: moderngl.Uniform
    __colour: moderngl.Uniform
    __cells: dict[tuple[int, int], list[_Firefly]]
    __active: list[_Firefly]
    __light_pool: list[Light]
    __rng: np.random.Generator
    __last_cell: tuple[int, int] | None
    __t: float
    lights: list[Light]

    def __init__(self) -> None:
        vertices, indices = uv_sphere(RADIUS, SEGMENTS, RINGS)

        self.__vbo = WINDOW.ctx.buffer(vertices.tobytes())
        self.__ebo = WINDOW.ctx.buffer(indices.tobytes())

        self.__vao = WINDOW.ctx.vertex_array(
            WINDOW.firefly_prog, self.__vbo, "pos", index_buffer=self.__ebo
        )

        self.__model = WINDOW.firefly_prog["model"]
        self.__colour = WINDOW.firefly_prog["colour"]
        self.__colour.value = tuple(COLOUR)

        # Per-cell firefly cache: only cells inside the visible fog radius are populated,
        # and their entries persist as long as the cell remains visible.
        self.__cells = {}

        # Flattened list of active fireflies used by draw(); rebuilt only when cells
        # enter/leave the visible window or a firefly is captured.
        self.__active = []

        # Active Light objects aligned with __active.
        self.lights = []

        # Pool of recycled Light objects to avoid allocations on tile transitions or captures.
        self.__light_pool = []

        self.__rng = np.random.default_rng(SEED)

        self.__last_cell = None

        self.__t = 0.0
        self.reset()

    def __reset_state(self) -> None:
        """Return all active lights to the pool and clear the cell cache."""
        for fireflies in self.__cells.values():
            for firefly in fireflies:
                self.__light_pool.append(firefly.light)

        self.__cells.clear()
        self.__active = []
        self.lights = []
        self.__last_cell = None
        self.__t = 0.0
        self.__rng = np.random.default_rng(SEED)

    def __acquire_light(self, pos: glm.vec3) -> Light:
        if self.__light_pool:
            light = self.__light_pool.pop()
            light.pos = pos
            light.intensity = 0.2 * glm.vec3(COLOUR)
            light.directional = False
            return light
        return Light(pos, 0.2 * glm.vec3(COLOUR))

    def __generate_cell(self, cell: tuple[int, int]) -> list[_Firefly]:
        """Spawn fireflies for a newly visible grid cell."""
        cx, cz = cell
        rng = self.__rng
        if rng.random() >= FIREFLY_PROBABILITY:
            return []

        x = (cx + rng.random()) * TILE_SIZE
        z = (cz + rng.random()) * TILE_SIZE
        y = rng.uniform(*Y_RANGE)
        pos = glm.vec3(float(x), float(y), float(z))
        return [
            _Firefly(
                pos, float(rng.uniform(0.0, math.tau)), self.__acquire_light(pos), cell
            )
        ]

    def __flatten(self) -> None:
        self.__active = [firefly for cell in self.__cells.values() for firefly in cell]
        self.lights = [firefly.light for firefly in self.__active]

    def __refresh(self, cell: tuple[int, int]) -> None:
        """Synchronize the cell cache with the visible grid window around the player."""
        cx, cz = cell
        radius = RADIUS_CELLS
        needed = {
            (x, z)
            for x in range(cx - radius, cx + radius + 1)
            for z in range(cz - radius, cz + radius + 1)
        }

        # Populate newly entered cells while preserving existing ones.
        for new_cell in sorted(needed - self.__cells.keys()):
            self.__cells[new_cell] = self.__generate_cell(new_cell)

        # Recycle lights from cells that have left the visible radius.
        for old_cell in self.__cells.keys() - needed:
            for firefly in self.__cells.pop(old_cell):
                self.__light_pool.append(firefly.light)

        self.__flatten()

    def reset(self) -> None:
        self.__reset_state()

        cell = Character().cell
        self.__last_cell = cell
        self.__refresh(cell)

    def update(self, dt: float) -> None:
        self.__t += dt
        cell = Character().cell
        if cell != self.__last_cell:
            self.__last_cell = cell
            self.__refresh(cell)

        for firefly in self.__active:
            pulse = 0.5 + 0.5 * math.sin(2.0 * self.__t + firefly.phase)
            firefly.light.intensity = pulse * 0.45 * glm.vec3(COLOUR)

    def __capture(self, firefly: _Firefly) -> glm.vec3:
        self.__cells[firefly.cell].remove(firefly)
        self.__light_pool.append(firefly.light)
        self.__flatten()
        Scoreboard().update_score()
        return glm.vec3(firefly.pos)

    def __closest_in_front(
        self,
        origin: glm.vec3,
        direction: glm.vec3,
        distance: float,
        radius: float,
        depth: float,
    ) -> _Firefly | None:
        direction = glm.normalize(direction)
        closest = None
        closest_dist2 = float("inf")

        for firefly in self.__active:
            delta = firefly.pos - origin
            along = glm.dot(delta, direction)
            if along <= 0 or abs(along - distance) > depth:
                continue

            offset = delta - direction * along
            dist2 = glm.dot(offset, offset)
            if dist2 <= radius * radius and dist2 < closest_dist2:
                closest = firefly
                closest_dist2 = dist2

        return closest

    def can_capture_in_front(
        self,
        origin: glm.vec3,
        direction: glm.vec3,
        distance: float,
        radius: float,
        depth: float,
    ) -> bool:
        return (
            self.__closest_in_front(origin, direction, distance, radius, depth)
            is not None
        )

    def capture_in_front(
        self,
        origin: glm.vec3,
        direction: glm.vec3,
        distance: float,
        radius: float,
        depth: float,
    ) -> glm.vec3 | None:
        closest = self.__closest_in_front(origin, direction, distance, radius, depth)
        return self.__capture(closest) if closest is not None else None

    def capture_near(self, position: glm.vec3, radius: float) -> glm.vec3 | None:
        """Capture and return the closest firefly position within `radius`."""
        closest = None
        closest_dist2 = radius * radius
        for firefly in self.__active:
            delta = firefly.pos - position
            dist2 = delta.x * delta.x + delta.y * delta.y + delta.z * delta.z
            if dist2 <= closest_dist2:
                closest, closest_dist2 = firefly, dist2

        if closest is None:
            return None

        # Keep the emptied cell cached so the captured firefly does not respawn
        # while the cell remains within the visible window.
        return self.__capture(closest)

    def draw(self) -> None:
        # Reuse one sphere VAO for all fireflies, updating only color and model matrix.
        for firefly in self.__active:
            pulse = 0.5 + 0.5 * math.sin(2.0 * self.__t + firefly.phase)
            self.__colour.value = pulse * 1.1 * COLOUR + 0.05

            model = T(firefly.pos.x, firefly.pos.y, firefly.pos.z)
            self.__model.write(model.to_bytes())
            self.__vao.render(moderngl.TRIANGLES)

    def release(self) -> None:
        self.__vao.release()
        self.__vbo.release()
        self.__ebo.release()
