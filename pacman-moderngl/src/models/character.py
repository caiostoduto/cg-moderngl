"""Base class for grid-aligned moving characters (Pac-Man and ghosts)."""

from pyglm import glm

from models.model import Model
from utils.consts import Map, Movement
from utils.window import Window


class Character(Model):
    """Handles tile-centered grid navigation, OS window tracking, and sprite cycling."""

    window: Window

    # Movement state
    _velocity: float
    _vel_vector: glm.vec2
    pos: glm.vec2
    _intention_direction: Movement.Direction = Movement.Direction.LEFT

    # Half-tile radius in canvas NDC space
    _scale: float = Map.tile_size

    # Sprite animation state
    __acc_tex: int = 0
    _texture_index: int = 0
    __texture_length: int = 0

    def __init__(self, texture_length: int, velocity: float) -> None:
        super().__init__()

        self.__texture_length = texture_length
        self._velocity = velocity

        self.reset()

    def reset(self) -> None:
        """Stop character motion."""
        self._vel_vector = glm.vec2(0, 0)

    def calc_pos(self) -> None:
        """Advance position by one tick and queue the matching OS window move."""
        self.pos += self._vel_vector
        self.window.set_relative_window_pos(*self.pos)

    def heading(self) -> glm.vec2:
        """Return the unit heading vector in grid `(col, row)` coordinates."""
        eps = 1e-6
        sx = (self._vel_vector.x > eps) - (self._vel_vector.x < -eps)
        sy = (self._vel_vector.y > eps) - (self._vel_vector.y < -eps)
        return glm.vec2(sx, -sy)

    def calc_velocity(self) -> None:
        """Resolve queued turns at tile centers and stop cleanly against walls."""
        col, line = map(int, self.get_tile())

        curr_tile_pos = glm.vec2(
            -Map.map_scale[0] + Map.tile_size + 2 * (col * Map.tile_size),
            Map.map_scale[1] - Map.tile_size - 2 * (line * Map.tile_size),
        )

        is_centered = glm.distance2(self.pos, curr_tile_pos) < (self._velocity / 2) ** 2
        is_perpendicular_vel_intention = (
            glm.dot(self._vel_vector, Movement.vel_vector[self._intention_direction])
            == 0
        )

        # Allow instant 180-degree reversals (or continuing straight) anywhere in a corridor.
        if not is_perpendicular_vel_intention:
            self._vel_vector = (
                self._velocity * Movement.vel_vector[self._intention_direction]
            )

        if is_centered:
            # Snap to exact tile center to prevent floating-point drift on turns.
            self.pos = glm.vec2(curr_tile_pos)
            if is_perpendicular_vel_intention:
                next_intention_x = int(
                    col + Movement.vel_vector[self._intention_direction][0]
                )
                next_intention_y = int(
                    line - Movement.vel_vector[self._intention_direction][1]
                )

                # Commit a 90-degree turn only when the target adjacent tile is not a wall.
                if (
                    Map.map[next_intention_y][next_intention_x]
                    != Map.MapElement.WALL.value
                ):
                    self._vel_vector = (
                        self._velocity * Movement.vel_vector[self._intention_direction]
                    )

            # Halt if the next tile along the active heading is a wall.
            if self._vel_vector != glm.vec2(0, 0):
                next_tile = glm.vec2(col, line) + self.heading()

                if (
                    Map.map[round(next_tile.y)][round(next_tile.x)]
                    == Map.MapElement.WALL.value
                ):
                    self._vel_vector = glm.vec2(0, 0)

    def cycle_texture(self) -> None:
        """Advance the sprite animation frame every 3 ticks while moving."""
        self.__acc_tex += 1
        if self.__acc_tex >= 3 and self._vel_vector != glm.vec2(0, 0):
            self._texture_index = (self._texture_index + 1) % self.__texture_length
            self.__acc_tex = 0

    def get_tile(self) -> glm.vec2:
        """Convert current NDC position into maze grid coordinates `(col, row)`."""
        col = int((self.pos[0] + Map.map_scale[0]) / (2 * Map.tile_size))
        line = int((Map.map_scale[1] - self.pos[1]) / (2 * Map.tile_size))
        return glm.vec2(col, line)
