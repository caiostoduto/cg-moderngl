"""Game constants, maze layout, movement tables, shader sources, and sprite assets."""

from enum import Enum
from pathlib import Path
from typing import ClassVar

from PIL import Image
from pyglm import glm

__ROOT_PATH = Path(__file__).parent.parent.parent

_SHADERS_PATH = __ROOT_PATH / "shaders"
_SPRITES_PATH = __ROOT_PATH / "sprites/png"

# Duration (in seconds) of the win/loss overlay before automatically resetting the round.
SCREEN_TIME = 3


class Map:
    """Static 19x22 maze layout and normalized OpenGL tile geometry constants."""

    class MapElement(Enum):
        """Cell types encoded in the maze matrix."""

        WALL = 0
        BISCUIT = 1
        EMPTY = 2
        BLOCK = 3  # Ghost house interior (walkable only while exiting)
        PILL = 4   # Power pellet that frightens ghosts

    map: ClassVar[list[list[int]]] = [
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0],
        [0, 4, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 4, 0],
        [0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0],
        [0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0],
        [0, 1, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0],
        [0, 1, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 1, 0],
        [0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0],
        [2, 2, 2, 0, 1, 0, 1, 1, 1, 1, 1, 1, 1, 0, 1, 0, 2, 2, 2],
        [0, 0, 0, 0, 1, 0, 1, 0, 0, 3, 0, 0, 1, 0, 1, 0, 0, 0, 0],
        [2, 2, 2, 2, 1, 1, 1, 0, 3, 3, 3, 0, 1, 1, 1, 2, 2, 2, 2],
        [0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0],
        [2, 2, 2, 0, 1, 0, 1, 1, 1, 2, 1, 1, 1, 0, 1, 0, 2, 2, 2],
        [0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0],
        [0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0],
        [0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0],
        [0, 4, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 4, 0],
        [0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 0, 0],
        [0, 1, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 1, 0],
        [0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0],
        [0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    ]

    # Aspect-preserving NDC bounds in [-1, 1] and half-tile radius (`tile_size`).
    map_size = (len(map[0]), len(map))
    map_max_side = max(*map_size)
    map_scale = (map_size[0] / map_max_side, map_size[1] / map_max_side)
    tile_size = map_scale[0] / map_size[0]


class Movement:
    """Cardinal direction enums, unit vectors, and fixed-timestep speed constants."""

    class Direction(Enum):
        """Cardinal movement directions ordered clockwise from RIGHT."""

        RIGHT = 0
        DOWN = 1
        LEFT = 2
        UP = 3

    opposite: ClassVar[dict[Direction, Direction]] = {
        Direction.UP: Direction.DOWN,
        Direction.DOWN: Direction.UP,
        Direction.LEFT: Direction.RIGHT,
        Direction.RIGHT: Direction.LEFT,
    }

    ticks_per_second = 60
    # Step divides full tile width (2 * tile_size) evenly so characters hit exact centers.
    velocity = Map.tile_size * 1 / 5

    vel_vector: ClassVar[dict[Direction, glm.vec2]] = {
        Direction.RIGHT: glm.vec2(1, 0),
        Direction.DOWN: glm.vec2(0, -1),
        Direction.LEFT: glm.vec2(-1, 0),
        Direction.UP: glm.vec2(0, 1),
    }

    vec_to_dir: ClassVar[dict[tuple[int, int], Direction]] = {
        (int(v.x), int(v.y)): d for d, v in vel_vector.items()
    }


class Shaders:
    """GLSL source strings loaded once from `shaders/`."""

    main_vertex = (_SHADERS_PATH / "main.vert").read_text(encoding="utf-8")
    main_fragment = (_SHADERS_PATH / "main.frag").read_text(encoding="utf-8")


class Sprites:
    """PIL images for Pac-Man, maze, and ghost sprite sheets."""

    # Pac-Man
    pacman = Image.open(_SPRITES_PATH / "pacman/pacman_right.png")
    arrow = Image.open(_SPRITES_PATH / "pacman/arrow_right.png")

    # Maze
    maze = Image.open(_SPRITES_PATH / "maze.png")

    # Ghosts
    blinky = Image.open(_SPRITES_PATH / "blinky/blinky.png")
    clyde = Image.open(_SPRITES_PATH / "clyde/clyde.png")
    inky = Image.open(_SPRITES_PATH / "inky/inky.png")
    pinky = Image.open(_SPRITES_PATH / "pinky/pinky.png")
    scared = Image.open(_SPRITES_PATH / "scared/scared.png")
