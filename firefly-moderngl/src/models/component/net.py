import math

import glfw
from pyglm import glm

from models.character.character import Character
from models.character.fireflies import Fireflies
from models.component.scoreboard import Scoreboard
from models.material import Material
from models.model import MeshModel
from shapes.square import SQUARE
from utils.camera import CAMERA
from utils.consts import _MODELS_PATH
from utils.geometry import off_geometry
from utils.interaction import INTERACTION_HANDLER
from utils.transformations import Ry, Rz, S, T
from utils.window import WINDOW

NET_DISTANCE = 1.5
NET_RADIUS = 0.45
NET_DEPTH = 0.45
NET_HAND_HEIGHT = 1.2
INDICATOR_HALF_PX = 3.6
ANIMATION_TIME = 0.7


class Net(MeshModel):
    """Player's butterfly net, swing animation, firefly capture test, and HUD crosshair."""

    def __init__(self) -> None:
        super().__init__(
            off_geometry(_MODELS_PATH / "net.off"),
            material=Material(
                (0.09, 0.05, 0.02),
                (0.38, 0.21, 0.09),
                (0.06, 0.035, 0.015),
                16.0,
            ),
        )

        self.reset()
        INTERACTION_HANDLER.subscribe_mouse_button(self.__on_mouse_button)

    def __on_mouse_button(self, _window, button: int, action: int, _mods: int) -> None:
        if button != glfw.MOUSE_BUTTON_LEFT or action != glfw.PRESS or self.__catching:
            return

        from utils.game_manager import OVERLAY_MANAGER

        scoreboard = Scoreboard()
        if len(OVERLAY_MANAGER) > 0 or scoreboard.game_over:
            return

        self.__catching = True

        origin, direction = self.__aim()
        captured = Fireflies().capture_in_front(
            origin,
            direction,
            NET_DISTANCE,
            NET_RADIUS,
            NET_DEPTH,
        )
        if captured is None:
            scoreboard.lose_heart()

    @staticmethod
    def __aim() -> tuple[glm.vec3, glm.vec3]:
        """Return capture ray origin (player eye height) and forward direction."""
        return Character().pos + glm.vec3(0.0, 1.6, 0.0), CAMERA.forward

    def reset(self) -> None:
        # Net transform in the character's local space.
        self.__relative_transform = T(-0.5, 0.75, 1.0) @ Rz(-math.pi / 4)

        self.__can_catch = False
        self.__catching = False
        self.__catching_time = 0

    def update(self, dt: float) -> None:
        if self.__catching:
            self.__catching_time += dt

            self.__relative_transform = Ry(math.pi * dt) @ self.__relative_transform

            if self.__catching_time >= ANIMATION_TIME:
                self.reset()

    def draw(self) -> None:
        origin, direction = self.__aim()
        self.__can_catch = Fireflies().can_capture_in_front(
            origin,
            direction,
            NET_DISTANCE,
            NET_RADIUS,
            NET_DEPTH,
        )

        # Compose with the character's transform so the net inherits position, yaw, and scale.
        self.transform = Character().transform @ self.__relative_transform
        super().draw()

    def draw_indicator(self) -> None:
        """Draw the centered crosshair square, highlighted when a firefly is in capture range."""
        colour = (1.0, 1.0, 1.0) if self.__can_catch else (0.45, 0.45, 0.45)
        width, height = glfw.get_window_size(WINDOW.window)
        if width <= 0 or height <= 0:
            return

        # Keep a constant pixel size regardless of window resolution.
        scale_x = 2.0 * INDICATOR_HALF_PX / width
        scale_y = 2.0 * INDICATOR_HALF_PX / height
        SQUARE.draw(T(0, 0, 0) @ S(scale_x, scale_y, 1), colour=colour)

    def release(self) -> None:
        super().release()
