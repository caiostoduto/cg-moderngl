import glfw
from pyglm import glm

from models.component.scoreboard import Scoreboard
from models.material import Material
from models.model import MeshModel
from utils.camera import CAMERA
from utils.consts import _MODELS_PATH
from utils.geometry import off_geometry
from utils.transformations import Ry, S, T
from utils.window import WINDOW

COLLISION_RADIUS = 0.35
CHARACTER_Y_SCALE = 1


class Character(MeshModel):
    """Player character with translucent material, WASD movement, and collision handling."""

    def __init__(self):
        super().__init__(
            off_geometry(_MODELS_PATH / "character.off"),
            material=Material(
                (0.10, 0.16, 0.20),  # ka
                (0.35, 0.55, 0.65),  # kd
                (0.10, 0.18, 0.22),  # ks
                8.0,  # specular shininess
                ke=(0.10, 0.20, 0.28),  # subtle self-emission
                opacity=0.45,  # translucent silhouette
            ),
        )

        self.reset()

    def reset(self) -> None:
        self.transform = T(0, 0, 2) @ Ry(CAMERA.yaw) @ S(1, CHARACTER_Y_SCALE, 1)
        self.speed = 4.0

    def update(self, dt: float) -> None:
        from utils.game_manager import OVERLAY_MANAGER

        scoreboard = Scoreboard()
        if len(OVERLAY_MANAGER) > 0 or scoreboard.game_over:
            return

        forward = CAMERA.flat_forward if not CAMERA.topdown_mode else glm.vec3(0, 0, 1)
        right = CAMERA.right if not CAMERA.topdown_mode else glm.vec3(1, 0, 0)
        movement = glm.vec3(0)
        if glfw.get_key(WINDOW.window, glfw.KEY_W) == glfw.PRESS:
            movement += forward
        if glfw.get_key(WINDOW.window, glfw.KEY_S) == glfw.PRESS:
            movement -= forward
        if glfw.get_key(WINDOW.window, glfw.KEY_D) == glfw.PRESS:
            movement -= right
        if glfw.get_key(WINDOW.window, glfw.KEY_A) == glfw.PRESS:
            movement += right
        position = self.pos
        if glm.length(movement) > 0:
            movement = glm.normalize(movement) * self.speed * dt
            from models.scenery.scenery import Scenery

            position = Scenery().move_character(
                self.pos,
                movement,
                COLLISION_RADIUS,
            )

        # Include yaw rotation in the character transform so attached objects
        # (such as the butterfly net) automatically follow the facing direction.
        self.transform = (
            T(position.x, 0, position.z) @ Ry(CAMERA.yaw) @ S(1, CHARACTER_Y_SCALE, 1)
        )
        CAMERA.follow(self.pos)
