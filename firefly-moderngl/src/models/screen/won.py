import glfw
import moderngl
from PIL import Image

from models.screen.screen import Screen
from utils.window import WINDOW as window


class WinScreen(Screen):
    """Victory overlay shown once the target number of fireflies is captured."""

    __texture_screen: moderngl.Texture

    def __init__(self):
        super().__init__()

        screen_img = Image.open("texture/wonscreen/screen.png")
        self.__texture_screen = self._load_sprite(screen_img)

    def draw(self) -> None:
        self._draw_screen_texture(self.__texture_screen)

    def update(self, _dt: float) -> None:
        pass

    def on_add(self) -> None:
        glfw.set_input_mode(window.window, glfw.CURSOR, glfw.CURSOR_NORMAL)

    def on_remove(self) -> None:
        glfw.set_input_mode(window.window, glfw.CURSOR, glfw.CURSOR_DISABLED)
