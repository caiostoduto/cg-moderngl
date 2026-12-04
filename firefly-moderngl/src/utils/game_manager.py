import moderngl
from pyglm import glm

from models.character.character import Character
from models.character.fireflies import Fireflies
from models.component.net import Net
from models.component.scoreboard import Scoreboard
from models.light import Light, select_lights
from models.model import Model
from models.scenery.scenery import Scenery
from models.screen.lost import LostScreen
from models.screen.pause import PauseScreen
from models.screen.screen import Screen
from models.screen.won import WinScreen
from utils.camera import CAMERA
from utils.consts import WORLD_COLOR, LIGHT_STRIDE, MAX_LIGHTS
from utils.window import WINDOW


class OverlayManager:
    """Manages active 2D screen overlays (title, pause, win, loss)."""

    __overlay_queue: list[Screen]

    def __init__(self):
        self.__overlay_queue: list[Screen] = []

    def add_overlay(self, screen: Screen) -> None:
        if screen in self.__overlay_queue:
            raise ValueError("Overlay already added")

        self.__overlay_queue.append(screen)
        screen.on_add()

    def remove_overlay(self, screen: Screen) -> None:
        if screen not in self.__overlay_queue:
            raise ValueError("Overlay not found")

        self.__overlay_queue.remove(screen)
        screen.on_remove()

    def toggle_overlay(self, screen: Screen) -> None:
        if screen in self.__overlay_queue:
            self.remove_overlay(screen)
        else:
            self.add_overlay(screen)

    def __len__(self) -> int:
        return len(self.__overlay_queue)

    @property
    def active(self) -> Screen | None:
        """Currently visible overlay (front of the queue)."""
        return self.__overlay_queue[0] if self.__overlay_queue else None

    def draw(self) -> None:
        if len(self.__overlay_queue) > 0:
            self.__overlay_queue[0].draw()

    def update(self, dt: float) -> None:
        for model in self.__overlay_queue:
            model.update(dt)

    def reset(self) -> None:
        for screen in self.__overlay_queue:
            screen.on_remove()
        self.__overlay_queue.clear()


OVERLAY_MANAGER = OverlayManager()


class GameManager:
    """Coordinates scene models, dynamic UBO lighting, camera uploads, and game state."""

    models: dict[str, Model] = {
        "character": Character(),
        "scenery": Scenery(),
        "fireflies": Fireflies(),
        "net": Net(),
        "scoreboard": Scoreboard(),
    }

    lights: list[Light] = [
        Light(intensity=glm.vec3(0.04, 0.04, 0.08), directional=True),
    ]

    # Dynamic Uniform Buffer Object (std140) storing up to MAX_LIGHTS scene lights.
    __ubo = WINDOW.ctx.buffer(reserve=MAX_LIGHTS * LIGHT_STRIDE, dynamic=True)
    WINDOW.mesh_prog["Lights"].binding = 0
    __ubo.bind_to_uniform_block(0)

    WINDOW.mesh_prog["ambient"].value = (0.006, 0.006, 0.008)  # Global ambient light
    WINDOW.mesh_prog["fog_color"].value = WORLD_COLOR
    WINDOW.firefly_prog["fog_color"].value = WORLD_COLOR

    # Per-frame camera uniforms shared across all 3D draw calls in each shader program.
    __camera_uniforms = (
        (
            WINDOW.mesh_prog["view"],
            WINDOW.mesh_prog["projection"],
            WINDOW.mesh_prog["camera_eye"],
        ),
        (
            WINDOW.firefly_prog["view"],
            WINDOW.firefly_prog["projection"],
            WINDOW.firefly_prog["camera_eye"],
        ),
    )

    def __init__(self):
        self._upload_nearest_lights()

    def _upload_nearest_lights(self) -> None:
        self.upload_lights(
            select_lights(
                self.lights + self.models["fireflies"].lights,
                self.models["character"].pos,
            )
        )

    def upload_lights(self, lights):
        """Pack active lights into the std140 UBO and update the light count uniform."""
        self.__ubo.write(b"".join(l.tobytes() for l in lights))
        WINDOW.mesh_prog["num_lights"].value = len(lights)

    def _upload_camera(self) -> None:
        # Camera matrices are invariant within a frame: upload once per 3D program.
        view = CAMERA.view().to_bytes()
        projection = CAMERA.perspective(WINDOW.aspect_ratio).to_bytes()
        eye = CAMERA.eye

        for view_uniform, projection_uniform, eye_uniform in self.__camera_uniforms:
            view_uniform.write(view)
            projection_uniform.write(projection)
            eye_uniform.value = eye

    def draw(self) -> None:
        """Render the 3D scene with depth testing, followed by the 2D HUD and overlays."""
        WINDOW.ctx.enable(moderngl.DEPTH_TEST)

        self._upload_camera()

        for name, model in self.models.items():
            if name in ("scoreboard", "character"):
                continue
            model.draw()

        # The character is translucent: render after opaque scenery so the background blends through.
        self.models["character"].draw()

        WINDOW.ctx.disable(moderngl.DEPTH_TEST)
        self.models["net"].draw_indicator()
        self.models["scoreboard"].draw()
        OVERLAY_MANAGER.draw()

    def update(self, dt: float) -> None:
        """Advance simulation state according to the active overlay."""
        active = OVERLAY_MANAGER.active
        if active is not None:
            OVERLAY_MANAGER.update(dt)

        # Local import avoids circular dependency with title.py importing OVERLAY_MANAGER.
        from models.screen.title import TitleScreen

        paused = isinstance(active, PauseScreen)
        title = isinstance(active, TitleScreen)

        if paused:
            # Pause is the only state that freezes the world simulation.
            pass
        elif title:
            # On the title screen, keep the scenery populated behind the overlay without
            # updating fireflies or allowing captures.
            self.models["scenery"].update(dt)
        else:
            # Active gameplay, win, or loss: keep updating the world.
            self.models["character"].update(dt)
            self.models["scoreboard"].update(dt)
            self.models["scenery"].update(dt)
            self.models["fireflies"].update(dt)
            self.models["net"].update(dt)

        # Character.update() is skipped while paused or on the title screen, so sync
        # the camera here to avoid a sudden jump when control resumes.
        if paused or title:
            CAMERA.follow(self.models["character"].pos)

        if len(OVERLAY_MANAGER) == 0:
            match self.models["scoreboard"].result:
                case "won":
                    OVERLAY_MANAGER.add_overlay(WinScreen())
                case "lost":
                    OVERLAY_MANAGER.add_overlay(LostScreen())

        self._upload_nearest_lights()

    def reset(self) -> None:
        """Reset all game models and clear active overlays."""
        for model in self.models.values():
            model.reset()

        OVERLAY_MANAGER.reset()


GAME_MANAGER = GameManager()
