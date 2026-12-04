"""Persistent win-tally scoreboard using incremental double-buffered rendering."""

import glfw
from pyglm import glm

from utils.transformations import S, T
from utils.window import WINDOW_MANAGER, Window


class Scoreboard:
    """Top-left window that appends a tally bar on each win without clearing buffers."""

    _window: Window
    __score: int = 0

    # Grid layout parameters in NDC [-1, 1]
    __block_size: glm.vec2 = glm.vec2(0.02, 0.1)
    __blocks_per_row: float = 20
    __screen_padding: float = 0.05
    __screen_workarea: float = (
        2 - 2 * __screen_padding - __block_size.x  # Total NDC span |[-1, 1]| = 2
    )
    __gutter = (__screen_workarea - __blocks_per_row * __block_size.x) / (
        __blocks_per_row - 1
    )

    def __init__(self) -> None:
        self._window = WINDOW_MANAGER.create_window(300, 100, "Scoreboard")
        win = self._window.window

        glfw.set_window_pos(win, 0, glfw.get_window_frame_size(self._window.window)[1])

        # Clear both front and back buffers once so subsequent draws accumulate cleanly.
        glfw.make_context_current(win)
        self._window.ctx.clear(0, 0, 0, 1.0)
        glfw.swap_buffers(win)
        self._window.ctx.clear(0, 0, 0, 1.0)

    def update_score(self) -> None:
        """Increment the win tally and draw the new bar into both swapchain buffers."""
        self.__score += 1

        win = self._window.window
        glfw.make_context_current(win)

        # Draw into back buffer, swap to display, then replicate onto the other buffer.
        self.__draw()
        glfw.swap_buffers(win)
        self.__draw()

    def __draw(self) -> None:
        """Draw only the newest tally bar without calling `ctx.clear()`."""
        j = (self.__score - 1) // self.__blocks_per_row
        i = (self.__score - 1) % self.__blocks_per_row

        self._window.renderer.square.draw(
            T(
                -1
                + self.__screen_padding
                + self.__block_size.x
                + i * (self.__gutter + self.__block_size.x),
                1
                - self.__screen_padding
                - self.__block_size.y
                - j * (0.2 + self.__block_size.y),
                0,
            )
            @ S(*self.__block_size),
            colour=(1, 1, 1),
        )
