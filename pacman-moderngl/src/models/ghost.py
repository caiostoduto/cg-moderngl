"""Ghost AI base class and classic arcade personalities (Blinky, Pinky, Inky, Clyde)."""

from abc import abstractmethod

import moderngl
from pyglm import glm

from models.character import Character
from models.pacman import Pacman
from utils.consts import Map, Movement
from utils.renderer import Renderer
from utils.state import STATE_HANDLER
from utils.transformations import S, T
from utils.window import WINDOW_MANAGER, Window


class Ghost(Character):
    """Autonomous ghost with greedy Euclidean pathfinding and its own borderless window."""

    feared: bool = False

    # Fixed-timestep accumulator
    __acc_dt: float = 0.0

    # Spawn tile and initial heading
    __start_tile: tuple[int, int]
    __start_direction: Movement.Direction

    # Step sizes divide full tile width (2 * tile_size) so ghosts pass through exact centers.
    _normal_velocity: float = 2 * Map.tile_size / 12
    _feared_velocity: float = 2 * Map.tile_size / 16

    def __init__(
        self, start_tile: tuple[int, int], start_direction: Movement.Direction
    ) -> None:
        self.__start_tile = start_tile
        self.__start_direction = start_direction
        super().__init__(texture_length=2, velocity=self._normal_velocity)
        self.window = WINDOW_MANAGER.create_window(150, 150, "", decorator=False)

        Pacman().ghosts.append(self)

    def reset(self) -> None:
        """Respawn the ghost at its home tile with normal speed and state."""
        super().reset()

        self._intention_direction = self.__start_direction
        self._velocity = self._normal_velocity
        self.__acc_dt = 0.0
        self.feared = False

        line, col = self.__start_tile
        self.pos = glm.vec2(
            -Map.map_scale[0] + Map.tile_size + 2 * (col * Map.tile_size),
            Map.map_scale[1] - Map.tile_size - 2 * (line * Map.tile_size),
        )

    @abstractmethod
    def target(self) -> glm.vec2:
        """Return the ghost's current target tile in grid `(col, row)` coordinates."""

    @abstractmethod
    def texture(self, renderer: Renderer) -> moderngl.Texture:
        """Return the active sprite-sheet texture for this ghost."""

    def update(self, dt: float) -> None:
        """Step ghost AI, movement, and AABB collision check at 60 ticks/sec.

        Uses the "Fix Your Timestep!" accumulator pattern:
        https://gafferongames.com/post/fix_your_timestep/
        """
        self.__acc_dt += dt

        if self.__acc_dt < 1 / Movement.ticks_per_second:
            return

        self.__acc_dt -= 1 / Movement.ticks_per_second

        self._intention_direction = self.next_direction(self.get_tile(), self.target())
        self.calc_pos()

        # Resolve Pac-Man collision (frightened ghosts get eaten; normal ghosts end the round).
        if self.check_collision():
            if self.feared:
                self.reset()
                Pacman().score += 200 * (Pacman().eat_streak + 1)
                Pacman().eat_streak += 1
            else:
                STATE_HANDLER.should_lose()

        self.calc_velocity()
        self.cycle_texture()

    def in_house(self, current_tile: glm.vec2) -> bool:
        """Return True if the ghost is currently inside the ghost house."""
        return (
            Map.map[round(current_tile.y)][round(current_tile.x)]
            == Map.MapElement.BLOCK.value
        )

    def is_walkable(self, current_tile: glm.vec2, tile: glm.vec2) -> bool:
        """Return True if `tile` can be entered from `current_tile`."""
        x, y = map(int, tile)
        if not (0 <= x < Map.map_size[0] and 0 <= y < Map.map_size[1]):
            return False

        if self.in_house(current_tile):
            return Map.map[y][x] != Map.MapElement.WALL.value
        else:
            return (
                Map.map[y][x] != Map.MapElement.WALL.value
                and Map.map[y][x] != Map.MapElement.BLOCK.value
            )

    def next_direction(
        self, current_tile: glm.vec2, target_tile: glm.vec2
    ) -> Movement.Direction:
        """Choose the walkable non-reversing direction minimizing distance to `target_tile`."""
        if self.in_house(current_tile):
            return Movement.Direction.UP

        # Invert Y when converting OpenGL velocity vectors into grid (col, row) offsets.
        mirror = glm.vec2(1, -1)

        if self._vel_vector == glm.vec2(0, 0):
            curr_dir = None
        else:
            curr_vec = self.heading() * mirror
            curr_dir = Movement.vec_to_dir[(round(curr_vec.x), round(curr_vec.y))]

        best_dist = float("inf")
        best_dir = None
        for dir in Movement.Direction:
            # Classic arcade rule: ghosts cannot immediately reverse direction.
            if curr_dir is not None and dir == Movement.opposite[curr_dir]:
                continue

            neighbor = current_tile + Movement.vel_vector[dir] * mirror
            if not self.is_walkable(current_tile, neighbor):
                continue

            dist = glm.distance2(neighbor, target_tile)
            if dist < best_dist:
                best_dist, best_dir = dist, dir

        return best_dir if best_dir is not None else Movement.opposite[curr_dir]

    def draw(self, win: Window, renderer: Renderer) -> None:
        """Render the ghost sprite using its directional or frightened sprite sheet."""
        # Normal sheets have 8 columns (2 frames x 4 directions); frightened has 2 columns.
        direction_index = 0 if self.feared else 2 * self._intention_direction.value

        renderer.square.draw(
            win.local @ T(*self.pos, 0) @ S(self._scale, self._scale),
            texture=self.texture(renderer),
            sprite_index=direction_index + self._texture_index,
            sprite_columns=2 if self.feared else 8,
        )

    def check_collision(self) -> bool:
        """Check axis-aligned bounding-box (AABB) overlap with Pac-Man.

        Tunneling is mathematically prevented because `v_pacman + v_ghost <= 2 * _scale`.
        """
        pac = Pacman().pos

        return (
            abs(self.pos.x - pac.x) < 2 * self._scale
            and abs(self.pos.y - pac.y) < 2 * self._scale
        )


class Blinky(Ghost):
    """Red ghost: directly pursues Pac-Man's current tile (top-right corner when frightened)."""

    def __init__(self) -> None:
        super().__init__((8, 9), Movement.Direction.LEFT)

    def target(self) -> glm.vec2:
        if self.feared:
            return glm.vec2(Map.map_size[0] - 1, 0)
        else:
            return Pacman().get_tile()

    def texture(self, renderer: Renderer) -> moderngl.Texture:
        if self.feared:
            return renderer.scared_tex
        else:
            return renderer.blinky_tex


class Clyde(Ghost):
    """Orange ghost: chases Pac-Man when > 8 tiles away, otherwise retreats to bottom-left."""

    def __init__(self) -> None:
        super().__init__((10, 9), Movement.Direction.UP)

    def target(self) -> glm.vec2:
        if self.feared:
            return glm.vec2(0, Map.map_size[1] - 1)
        else:
            pac = Pacman().get_tile()
            if glm.distance2(self.get_tile(), pac) > 64:
                return pac
            else:
                return glm.vec2(0, Map.map_size[1] - 1)

    def texture(self, renderer: Renderer) -> moderngl.Texture:
        if self.feared:
            return renderer.scared_tex
        else:
            return renderer.clyde_tex


class Inky(Ghost):
    """Cyan ghost: doubles the vector from Blinky to 2 tiles ahead of Pac-Man."""

    def __init__(self) -> None:
        super().__init__((10, 9), Movement.Direction.UP)

    def target(self) -> glm.vec2:
        if self.feared:
            return glm.vec2(Map.map_size[0] - 1, Map.map_size[1] - 1)
        else:
            ahead = 2 * Pacman().heading() + Pacman().get_tile()
            return ahead + (ahead - Blinky().get_tile())

    def texture(self, renderer: Renderer) -> moderngl.Texture:
        if self.feared:
            return renderer.scared_tex
        else:
            return renderer.inky_tex


class Pinky(Ghost):
    """Pink ghost: ambushes 4 tiles ahead of Pac-Man's current heading."""

    def __init__(self) -> None:
        super().__init__((10, 9), Movement.Direction.UP)

    def target(self) -> glm.vec2:
        if self.feared:
            return glm.vec2(0, 0)
        else:
            return Pacman().get_tile() + 4 * Pacman().heading()

    def texture(self, renderer: Renderer) -> moderngl.Texture:
        if self.feared:
            return renderer.scared_tex
        else:
            return renderer.pinky_tex
