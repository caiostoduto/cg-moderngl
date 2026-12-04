"""Multi-window GLFW management and desktop-to-OpenGL coordinate mapping."""

from __future__ import annotations

import sys

import glfw
import moderngl
from pyglm import glm

from utils.interaction import INTERACTION_HANDLER
from utils.renderer import Renderer
from utils.resources import SharedResources
from utils.transformations import S, T


class Window:
    """OS window with its own OpenGL context and desktop-to-canvas camera matrix."""

    window: glfw._GLFWwindow
    ctx: moderngl.Context
    renderer: Renderer

    # Physical OS window position and optional deferred move target
    __pos: tuple[int, int]
    __pending_pos: tuple[int, int] | None

    # Canvas-to-window NDC transformation matrix
    local: glm.mat4

    # Window client dimensions (fixed, non-resizable)
    __size: tuple[int, int]

    def __init__(
        self,
        manager: WindowManager,
        width: int,
        height: int,
        title: str,
        *,
        share: moderngl._GLFWwindowPointerT | None = None,
        visible: bool = True,
        decorator: bool = True,
    ) -> None:
        self.manager = manager
        self.__window_hints(visible, decorator)

        # Pass the anchor window as `share` so VBOs, EBOs, and textures are shared.
        self.window = glfw.create_window(width, height, title, None, share)
        if not self.window:
            glfw.terminate()
            sys.exit("ERROR: failed to create GLFW window")

        # Each window still owns its own OpenGL context and per-context VAOs.
        glfw.make_context_current(self.window)
        self.ctx = moderngl.create_context()
        if visible:
            self.renderer = Renderer(self.ctx, manager.shared)

        # Cache constant window frame decoration insets and client size.
        self.__frame_left, self.__frame_top, self.__frame_right, self.__frame_bottom = (
            glfw.get_window_frame_size(self.window)
        )
        self.__size = glfw.get_window_size(self.window)

        self.__pos = glfw.get_window_pos(self.window)
        self.__pending_pos = None
        self.local = self.__calc_local()

        if visible:
            INTERACTION_HANDLER.add_window(self.window)
            glfw.set_window_pos_callback(self.window, self.__on_window_pos)

    def destroy(self) -> None:
        """Release context-local OpenGL resources and destroy the GLFW window."""
        if hasattr(self, "renderer"):
            glfw.make_context_current(self.window)
            self.renderer.destroy()

        glfw.destroy_window(self.window)

    def __window_hints(self, visible: bool, decorator: bool = True) -> None:
        """Configure OpenGL 4.0 Core Profile and window decoration hints."""
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 4)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 0)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)

        # Required on macOS for Core Profile contexts.
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, glfw.TRUE)

        glfw.window_hint(glfw.RESIZABLE, False)
        glfw.window_hint(glfw.DECORATED, glfw.TRUE if decorator else glfw.FALSE)
        glfw.window_hint(glfw.VISIBLE, glfw.TRUE if visible else glfw.FALSE)

    def __on_window_pos(self, _window: glfw._GLFWwindow, x: int, y: int) -> None:
        """Track user-driven OS window drags and recompute the camera matrix."""
        self.__pos = (x, y)

        # Skip recomputing when a programmatic move is already queued for this frame.
        if self.__pending_pos is None:
            self.local = self.__calc_local()

    def __canvas_bounds(self) -> tuple[float, float, float]:
        """Return `(left, top, size)` of the largest square canvas inside the workarea.

        Accounts for OS taskbar/menu bar (`workarea`) and window frame decorations so
        characters never move behind desktop chrome.
        """
        workarea_x, workarea_y = self.manager.workarea_pos
        workarea_width, workarea_height = self.manager.workarea_size
        frame_l, frame_t, frame_r, frame_b = self.manager.frame

        usable_width = max(1, workarea_width - frame_l - frame_r)
        usable_height = max(1, workarea_height - frame_t - frame_b)
        canvas_size = min(usable_width, usable_height)
        canvas_left = workarea_x + frame_l + (usable_width - canvas_size) / 2
        canvas_top = workarea_y + frame_t + (usable_height - canvas_size) / 2
        return canvas_left, canvas_top, canvas_size

    def __calc_local(self, pos: tuple[int, int] | None = None) -> glm.mat4:
        """Build the transform mapping global canvas NDC `[-1, 1]` into this window.

        GLFW window coordinates originate at the top-left corner with +Y pointing down,
        whereas OpenGL NDC originates at the center with +Y pointing up.
        """
        window_x, window_y = self.__pos if pos is None else pos
        window_width, window_height = self.__size

        canvas_l, canvas_t, canvas_sz = self.__canvas_bounds()

        offset_x = window_x - canvas_l
        offset_y = window_y - canvas_t

        scale_x = canvas_sz / window_width
        scale_y = canvas_sz / window_height
        translate_x = (canvas_sz - 2 * offset_x - window_width) / window_width
        translate_y = (2 * offset_y + window_height - canvas_sz) / window_height

        return T(translate_x, translate_y, 0) @ S(scale_x, scale_y)

    def canvas_view(self) -> tuple[float, float, float, float]:
        """Return visible canvas bounds `(min_x, min_y, max_x, max_y)` in NDC.

        Used by `Scenery.draw` to cull maze tiles outside this window's viewport.
        """
        window_x, window_y = (
            self.__pos if self.__pending_pos is None else self.__pending_pos
        )
        window_width, window_height = self.__size

        canvas_l, canvas_t, canvas_sz = self.__canvas_bounds()

        min_x = 2 * (window_x - canvas_l) / canvas_sz - 1
        max_x = 2 * (window_x + window_width - canvas_l) / canvas_sz - 1
        max_y = 1 - 2 * (window_y - canvas_t) / canvas_sz
        min_y = 1 - 2 * (window_y + window_height - canvas_t) / canvas_sz

        return min_x, min_y, max_x, max_y

    def set_relative_window_pos(self, x: float, y: float) -> None:
        """Queue a window move centering this window on canvas NDC coordinates `(x, y)`.

        The target position is clamped to the monitor workarea (respecting window
        decorations) and applied right before `glfw.swap_buffers` to prevent visual
        tearing between window motion and rendered content.
        """
        workarea_width, workarea_height = self.manager.workarea_size
        window_width, window_height = self.__size

        canvas_l, canvas_t, canvas_sz = self.__canvas_bounds()

        # Map OpenGL NDC [-1, 1] (Y-up) to desktop pixel coordinates (Y-down).
        center_x = canvas_l + (x + 1) * canvas_sz / 2
        center_y = canvas_t + (1 - y) * canvas_sz / 2

        window_x = center_x - window_width / 2
        window_y = center_y - window_height / 2

        # Clamp the window inside the monitor workarea.
        min_x, min_y = self.manager.workarea_pos
        min_x += self.__frame_left
        min_y += self.__frame_top
        max_x = max(
            min_x,
            self.manager.workarea_pos[0]
            + workarea_width
            - window_width
            - self.__frame_right,
        )
        max_y = max(
            min_y,
            self.manager.workarea_pos[1]
            + workarea_height
            - window_height
            - self.__frame_bottom,
        )
        target_pos = (
            min(max(round(window_x), min_x), max_x),
            min(max(round(window_y), min_y), max_y),
        )

        if target_pos == self.__pos:
            self.__pending_pos = None
            self.local = self.__calc_local()
            return

        # Defer the OS move until the matching frame is ready to swap.
        self.__pending_pos = target_pos
        self.local = self.__calc_local(target_pos)

    def apply_pending_pos(self) -> None:
        """Apply any queued window position right before `glfw.swap_buffers`."""
        target_pos = self.__pending_pos
        if target_pos is None:
            return

        self.__pending_pos = None
        if target_pos == self.__pos:
            return

        glfw.set_window_pos(self.window, *target_pos)

        # Re-read the actual OS position in case the window manager adjusted it.
        self.__pos = glfw.get_window_pos(self.window)
        self.local = self.__calc_local()


class WindowManager:
    """Singleton manager owning the invisible anchor context and all game windows."""

    windows: list[Window]
    anchor: Window
    shared: SharedResources

    monitor: moderngl._GLFWmonitorPointerT
    workarea_pos: tuple[int, int]
    workarea_size: tuple[int, int]

    # Decoration frame size recorded from the first decorated window
    frame: tuple[int, int, int, int] = (0, 0, 0, 0)
    decorated: bool = False

    def __init__(self) -> None:
        if not glfw.init():
            raise RuntimeError("Failed to initialize GLFW")

        self.windows = []

        self.monitor = glfw.get_primary_monitor()
        workarea_x, workarea_y, workarea_width, workarea_height = (
            glfw.get_monitor_workarea(self.monitor)
        )
        self.workarea_pos = (workarea_x, workarea_y)
        self.workarea_size = (workarea_width, workarea_height)

        # Create a 1x1 hidden anchor window that owns all shared VBOs, EBOs, and textures.
        self.anchor = Window(self, 1, 1, "anchor", visible=False)
        glfw.make_context_current(self.anchor.window)
        self.shared = SharedResources(self.anchor.ctx)

    def create_window(
        self, width: int, height: int, title: str, *, decorator: bool = True
    ) -> Window:
        """Create a visible window whose OpenGL context shares resources with `anchor`."""
        win = Window(
            self, width, height, title, share=self.anchor.window, decorator=decorator
        )
        self.windows.append(win)

        if decorator and not self.decorated:
            self.decorated = True
            self.frame = glfw.get_window_frame_size(win.window)

        return win

    def destroy(self) -> None:
        """Destroy child windows first, then shared resources, anchor context, and GLFW."""
        for win in self.windows:
            win.destroy()

        glfw.make_context_current(self.anchor.window)
        self.shared.destroy()
        self.anchor.ctx.release()
        self.anchor.destroy()
        glfw.terminate()


WINDOW_MANAGER = WindowManager()
