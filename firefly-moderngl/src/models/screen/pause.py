import glfw
import moderngl
from PIL import Image

from models.screen.screen import Screen
from utils.window import WINDOW as window


class PauseScreen(Screen):
    """Pause overlay that freezes the world simulation and unlocks the cursor."""

    __texture_screen: moderngl.Texture

    def __init__(self):
        super().__init__()

        screen_img = Image.open("texture/pausescreen/screen.png")
        self.__texture_screen = self._load_sprite(screen_img)

    def draw(self) -> None:
        self._draw_screen_texture(self.__texture_screen)

    def update(self, _dt: float) -> None:
        pass

    def on_add(self) -> None:
        glfw.set_input_mode(window.window, glfw.CURSOR, glfw.CURSOR_NORMAL)

    def on_remove(self) -> None:
        glfw.set_input_mode(window.window, glfw.CURSOR, glfw.CURSOR_DISABLED)
