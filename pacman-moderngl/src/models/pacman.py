"""Player-controlled Pac-Man character, power-pill state, and outcome overlays."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import glfw
from pyglm import glm

from models.character import Character
from models.scenery import Scenery
from utils.consts import Map, Movement
from utils.interaction import INTERACTION_HANDLER
from utils.renderer import Renderer
from utils.state import STATE_HANDLER
from utils.transformations import R, S, T
from utils.window import WINDOW_MANAGER, Window

# Guard type-only import to avoid circular dependency with `models.ghost`.
if TYPE_CHECKING:
    from models.ghost import Ghost


class Pacman(Character):
    """Main player character with arrow-key steering, tunnel wrap, and pellet eating."""

    # Fixed-timestep and power-pill duration accumulators
    __acc_dt: float
    __empowered_acc: float

    # Round score and consecutive frightened-ghost bonus streak
    score: int = 0
    eat_streak: int = 0

    # Active ghosts registered during their `__init__`
    ghosts: list[Ghost]

    def __init__(self) -> None:
        super().__init__(texture_length=4, velocity=Movement.velocity)
        self.ghosts = []

        INTERACTION_HANDLER.subscribe_key(self.__on_key)
        self.window = WINDOW_MANAGER.create_window(400, 400, "Pac-Man")

    def reset(self) -> None:
        """Reset Pac-Man position, direction, score, and power-pill timer."""
        super().reset()

        self._intention_direction = Movement.Direction.RIGHT
        self.__acc_dt = 0.0
        self.score = 0
        self.__empowered_acc = 0

        line, col = (16, 9)
        self.pos = glm.vec2(
            -Map.map_scale[0] + Map.tile_size + 2 * (col * Map.tile_size),
            Map.map_scale[1] - Map.tile_size - 2 * (line * Map.tile_size),
        )

    def __on_key(
        self,
        _window: glfw._GLFWwindow,
        key: int,
        _scancode: int,
        action: int,
        _mods: int,
    ) -> None:
        """Queue the player's next movement direction from arrow-key presses."""
        if action != glfw.PRESS:
            return

        match key:
            case glfw.KEY_LEFT:
                self._intention_direction = Movement.Direction.LEFT
            case glfw.KEY_RIGHT:
                self._intention_direction = Movement.Direction.RIGHT
            case glfw.KEY_UP:
                self._intention_direction = Movement.Direction.UP
            case glfw.KEY_DOWN:
                self._intention_direction = Movement.Direction.DOWN

    def update(self, dt: float) -> None:
        """Step Pac-Man simulation at a fixed 60 ticks/sec rate.

        Uses the "Fix Your Timestep!" accumulator pattern:
        https://gafferongames.com/post/fix_your_timestep/
        """
        self.__acc_dt += dt

        if self.__acc_dt < 1 / Movement.ticks_per_second:
            return

        self.__acc_dt -= 1 / Movement.ticks_per_second

        # Tick down power-pill empowerment (~8 seconds) and restore ghost speeds.
        if self.__empowered_acc > 0:
            self.__empowered_acc -= 1

            if self.__empowered_acc == 0:
                for ghost in self.ghosts:
                    ghost.feared = False
                    ghost._velocity = ghost._normal_velocity
                self.eat_streak = 0

        self.__check_teleport()
        self.calc_pos()
        self.calc_velocity()
        self.cycle_texture()

        col, line = map(int, self.get_tile())
        scenery = Scenery()

        # Consume biscuit and trigger victory once all biscuits are collected.
        if scenery.map[line][col] == Map.MapElement.BISCUIT.value:
            scenery.map[line][col] = Map.MapElement.EMPTY.value
            scenery.biscuits = [
                biscuit
                for biscuit in scenery.biscuits
                if not (biscuit[0] == line and biscuit[1] == col)
            ]
            self.score += 10
            scenery.biscuits_count -= 1

            if scenery.biscuits_count == 0:
                STATE_HANDLER.should_win()

        # Consume power pill and frighten all ghosts for 8 seconds.
        if scenery.map[line][col] == Map.MapElement.PILL.value:
            scenery.map[line][col] = Map.MapElement.EMPTY.value
            scenery.pills = [
                pill
                for pill in scenery.pills
                if not (pill[0] == line and pill[1] == col)
            ]

            self.__empowered_acc = 8 * Movement.ticks_per_second
            for ghost in self.ghosts:
                ghost.feared = True
                ghost._velocity = ghost._feared_velocity

    def __check_teleport(self) -> None:
        """Wrap Pac-Man horizontally across the row-10 side tunnel."""
        col, line = map(int, self.get_tile())
        if line != 10:
            return

        left = -Map.map_scale[0] + Map.tile_size
        right = Map.map_scale[0] - Map.tile_size

        if col == 0 and self._vel_vector.x < 0:
            self.pos.x = right
        elif col == Map.map_size[0] - 1 and self._vel_vector.x > 0:
            self.pos.x = left

    def draw(self, win: Window, renderer: Renderer) -> None:
        """Render Pac-Man, the queued-turn indicator arrow, and win/loss symbols."""
        # Rotate sprite to match active velocity, falling back to queued direction.
        direction = next(
            (
                direction
                for direction, velocity in Movement.vel_vector.items()
                if velocity == self._vel_vector / self._velocity
            ),
            self._intention_direction,
        )

        # Pac-Man sprite
        renderer.square.draw(
            win.local
            @ T(*self.pos, 0)
            @ S(self._scale, self._scale)
            @ R(-direction.value * math.pi / 2),
            texture=renderer.pacman_tex,
            sprite_index=self._texture_index,
            sprite_columns=4,
        )

        # Queued-turn indicator arrow
        renderer.square.draw(
            win.local
            @ T(*self.pos, 0)
            @ S(0.1, 0.1)
            @ R(-self._intention_direction.value * math.pi / 2),
            texture=renderer.arrow_tex,
            sprite_index=0,
            sprite_columns=1,
        )

        # Draw a green V on victory or a red X on defeat during the cutscene.
        if STATE_HANDLER.win_flag:
            color = (0.05, 1, 0.1)
            renderer.square.draw(
                win.local
                @ T(self.pos[0], self.pos[1] - self._scale, 0)
                @ R(-160 * math.pi / 180)
                @ T(0, -self._scale, 0)
                @ S(self._scale / 5, self._scale),
                colour=color,
            )

            renderer.square.draw(
                win.local
                @ T(self.pos[0], self.pos[1] - self._scale, 0)
                @ R(160 * math.pi / 180)
                @ T(0, -self._scale, 0)
                @ S(self._scale / 5, self._scale),
                colour=color,
            )
        elif STATE_HANDLER.lose_flag:
            color = (1, 0, 0)
            renderer.square.draw(
                win.local
                @ T(*self.pos, 0)
                @ R(math.pi / 4)
                @ S(self._scale / 5, self._scale),
                colour=color,
            )

            renderer.square.draw(
                win.local
                @ T(*self.pos, 0)
                @ R(-math.pi / 4)
                @ S(self._scale / 5, self._scale),
                colour=color,
            )
