import math

from pyglm import glm

from models.character.character import Character
from models.model import MeshModel, Model
from models.scenery.floor import Floor
from models.scenery.rock import Rock
from models.scenery.tree import TREE_TYPES
from utils.consts import RADIUS_CELLS, TILE_SIZE
from utils.transformations import Ry, S, T

M = 0xFFFFFFFF
EXISTS_SEED = 0
X_SEED = 1
Z_SEED = 2
ROT_SEED = 3
SCALE_SEED = 4
TREE_TYPE_SEED = 5

# Disjoint ranges of the same spatial hash: each cell spawns a rock, a tree, or stays empty.
ROCK_H_MIN = 0.91
ROCK_H_MAX = 0.93
TREE_H_MIN = 0.10
TREE_H_MAX = 0.50


def _mix(x):
    """32-bit integer avalanche mixer (lowbias32 finalizer)."""
    x ^= x >> 16
    x = (x * 0x7FEB352D) & M
    x ^= x >> 15
    x = (x * 0x846CA68B) & M
    x ^= x >> 16
    return x


def hash(cx, cz, seed=0):
    """Deterministic spatial hash mapping grid cell (cx, cz) and seed to [0, 1)."""
    h = _mix(seed & M)
    h = _mix(h ^ (cx & M))
    h = _mix(h ^ (cz & M))
    return h / 4294967296.0


class Scenery(Model):
    """Deterministic infinite procedural forest with cylindrical XZ obstacle collision."""

    __rock: MeshModel
    __floor: MeshModel
    __trees: tuple[MeshModel, ...]
    __last_cell: tuple[int, int] | None
    __rock_transforms: list[glm.mat4]
    __tree_transforms: list[tuple[MeshModel, glm.mat4]]

    def __init__(self):
        super().__init__()
        self.__rock = Rock()
        self.__floor = Floor()
        self.__trees = tuple(cls() for cls in TREE_TYPES)
        self.__last_cell = None
        self.__rock_transforms = []
        self.__tree_transforms = []
        self.reset()

    @staticmethod
    def _cell_transform(cx: int, cz: int) -> glm.mat4:
        x = (cx + hash(cx, cz, X_SEED)) * TILE_SIZE
        z = (cz + hash(cx, cz, Z_SEED)) * TILE_SIZE
        angle = hash(cx, cz, ROT_SEED) * math.tau
        s = 0.7 + 0.8 * hash(cx, cz, SCALE_SEED)
        return T(x, 0, z) @ Ry(angle) @ S(s, s, s)

    def _rebuild_transforms(self, cell: tuple[int, int]) -> None:
        character_cx, character_cz = cell
        R = RADIUS_CELLS
        rock_transforms: list[glm.mat4] = []
        tree_transforms: list[tuple[MeshModel, glm.mat4]] = []

        for cx in range(character_cx - R, character_cx + R + 1):
            for cz in range(character_cz - R, character_cz + R + 1):
                h = hash(cx, cz, EXISTS_SEED)

                if ROCK_H_MIN <= h < ROCK_H_MAX:
                    rock_transforms.append(self._cell_transform(cx, cz))
                elif TREE_H_MIN <= h < TREE_H_MAX:
                    variant = int(hash(cx, cz, TREE_TYPE_SEED) * len(self.__trees))
                    tree = self.__trees[variant]
                    tree_transforms.append((tree, self._cell_transform(cx, cz)))

        self.__rock_transforms = rock_transforms
        self.__tree_transforms = tree_transforms

    def move_character(
        self,
        position: glm.vec3,
        movement: glm.vec3,
        radius: float,
    ) -> glm.vec3:
        """Apply XZ movement and resolve cylindrical collisions via radial push-out."""
        x = position.x + movement.x
        z = position.z + movement.z
        obstacles = [
            (transform, self.__rock.collision_radius)
            for transform in self.__rock_transforms
        ]
        obstacles.extend(
            (transform, tree.collision_radius)
            for tree, transform in self.__tree_transforms
        )

        # Iterative projection handles corners where two obstacle circles overlap.
        for _ in range(3):
            for transform, obstacle_radius in obstacles:
                scale = glm.length(glm.vec3(transform[0]))
                combined_radius = radius + obstacle_radius * scale
                dx = x - transform[3].x
                dz = z - transform[3].z
                distance_squared = dx * dx + dz * dz

                if distance_squared >= combined_radius * combined_radius:
                    continue

                if distance_squared < 1e-8:
                    dx, dz = -movement.x, -movement.z
                    distance_squared = dx * dx + dz * dz
                    if distance_squared < 1e-8:
                        dx, dz, distance_squared = 1.0, 0.0, 1.0

                scale = combined_radius / math.sqrt(distance_squared)
                x = transform[3].x + dx * scale
                z = transform[3].z + dz * scale

        return glm.vec3(x, position.y, z)

    def reset(self) -> None:
        self.__last_cell = None
        self.__floor.reset()

    def update(self, dt: float) -> None:
        cell = Character().cell
        if cell != self.__last_cell:
            self.__last_cell = cell
            self._rebuild_transforms(cell)

            self.__floor.update(dt)

    def draw(self) -> None:
        for transform in self.__rock_transforms:
            self.__rock.draw(transform)

        for tree, transform in self.__tree_transforms:
            tree.draw(transform)

        self.__floor.draw()
