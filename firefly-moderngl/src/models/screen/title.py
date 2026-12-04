import glfw
import moderngl
from PIL import Image

from models.model import Model
from models.screen.screen import Screen
from shapes.square import SQUARE
from utils.game_manager import OVERLAY_MANAGER as overlay_manager
from utils.interaction import INTERACTION_HANDLER as interaction_handler
from utils.transformations import S, T
from utils.window import WINDOW as window

BUTTON_CENTER = (0.0, -0.3)
BUTTON_PIXEL_WIDTH = 270.0
BUTTON_HOVER_PIXEL_WIDTH = 360.0
BUTTON_HIT_PADDING = 1.2


class _Button(Model):
    """Interactive start button with hover scaling and NDC hit-testing."""

    __texture: moderngl.Texture

    def __init__(self):
        button_img = Image.open("texture/titlescreen/button.png")
        self.__texture = self._load_sprite(button_img)
        self.__hovered = False

    def on_add(self) -> None:
        interaction_handler.subscribe_cursor(self.__on_cursor)
        interaction_handler.subscribe_mouse_button(self.__on_mouse_button)

    def on_remove(self) -> None:
        interaction_handler.unsubscribe_cursor(self.__on_cursor)
        interaction_handler.unsubscribe_mouse_button(self.__on_mouse_button)
        self.__hovered = False

    def draw(self) -> None:
        width, height = glfw.get_window_size(window.window)
        if width <= 0 or height <= 0:
            return

        # Keep a constant pixel width regardless of window dimensions.
        proportion = self.__texture.height / self.__texture.width
        pixel_width = (
            BUTTON_HOVER_PIXEL_WIDTH if self.__hovered else BUTTON_PIXEL_WIDTH
        )

        SQUARE.draw(
            T(*BUTTON_CENTER, 0)
            @ S(pixel_width / width, pixel_width * proportion / height, 1),
            texture=self.__texture,
            sprite_index=0,
            sprite_columns=1,
        )

    def update(self, _dt: float) -> None:
        pass

    def reset(self) -> None:
        pass

    def __on_mouse_button(
        self, _window: glfw._GLFWwindow, button: int, action: int, _mods: int
    ) -> None:
        if (
            button != glfw.MOUSE_BUTTON_LEFT
            or action != glfw.PRESS
            or not self.__hovered
        ):
            return

        # The button is a singleton subscribed to input events; only react while
        # TitleScreen is the active overlay.
        if overlay_manager.active is not TitleScreen():
            return

        overlay_manager.remove_overlay(TitleScreen())
        self.__hovered = False

    def __contains_cursor(self, x: float, y: float) -> bool:
        width, height = glfw.get_window_size(window.window)
        if width <= 0 or height <= 0:
            return False

        # GLFW cursor coordinates start at the top-left; convert to NDC.
        ndc_x = 2 * x / width - 1
        ndc_y = 1 - 2 * y / height

        # Match the drawn pixel dimensions with a small hit-test padding margin.
        proportion = self.__texture.height / self.__texture.width
        pixel_width = (
            BUTTON_HOVER_PIXEL_WIDTH if self.__hovered else BUTTON_PIXEL_WIDTH
        )
        half_width = pixel_width * BUTTON_HIT_PADDING / 2.0
        half_height = half_width * proportion
        center_x, center_y = BUTTON_CENTER
        return (
            abs(ndc_x - center_x) <= 2 * half_width / width
            and abs(ndc_y - center_y) <= 2 * half_height / height
        )

    def __on_cursor(self, _window: glfw._GLFWwindow, x: float, y: float) -> None:
        self.__hovered = self.__contains_cursor(x, y)


class TitleScreen(Screen):
    """Initial title overlay displayed over the procedural forest."""

    __texture_screen: moderngl.Texture

    __button: _Button = _Button()

    def __init__(self):
        super().__init__()
        self.reset()

        screen_img = Image.open("texture/titlescreen/screen.png")
        self.__texture_screen = self._load_sprite(screen_img)

    def draw(self) -> None:
        self._draw_screen_texture(self.__texture_screen)
        self.__button.draw()

    def update(self, dt: float) -> None:
        self.__button.update(dt)

    def on_add(self) -> None:
        self.__button.on_add()
        glfw.set_input_mode(window.window, glfw.CURSOR, glfw.CURSOR_NORMAL)

    def on_remove(self) -> None:
        self.__button.on_remove()
        glfw.set_input_mode(window.window, glfw.CURSOR, glfw.CURSOR_DISABLED)
