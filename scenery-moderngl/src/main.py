"""Interactive 2D harlequin dachshund scene built with ModernGL and GLFW.

Install:
    pip install -r requirements.txt

Run:
    python src/main.py

Controls:
    LEFT / RIGHT arrows : Walk
    B                   : Toggle birthday hat
    H                   : Cycle birthday hat colour palette
    C                   : Toggle confetti particle system
    D                   : Toggle day / dusk lighting
    ESC                 : Quit
"""

import glfw
import moderngl

from models.confetti import Confetti
from models.luna import Luna, WalkingState
from models.scenery import SKY_DAY, SKY_DUSK, Scenery
from utils.renderer import Renderer
from utils.window import Window

# Active directional key stack (most recently pressed/held key controls walking)
WALK: list[int] = []
DAY = True


def main() -> None:
    """Initialize the OpenGL context, scene models, and main render loop."""
    window = Window(900, 900, "Feliz aniversário, Luna!").window
    glfw.make_context_current(window)

    ctx = moderngl.create_context()
    renderer = Renderer(ctx)

    luna = Luna(renderer)
    confetti = Confetti()
    scenery = Scenery()

    def on_key(
        window: glfw._GLFWwindow, key: int, _scancode: int, action: int, _mods: int
    ) -> None:
        """Handle discrete key press and release events."""
        global DAY

        # Trigger toggles only on initial key press to avoid key-repeat flickering
        if action == glfw.PRESS:
            match key:
                case glfw.KEY_ESCAPE:
                    glfw.set_window_should_close(window, True)
                case glfw.KEY_C:
                    confetti.active = not confetti.active
                case glfw.KEY_B:
                    luna.hat.visible = not luna.hat.visible
                case glfw.KEY_D:
                    DAY = not DAY
                    renderer.prog["attenuation"].value = 1.0 if DAY else 0.5
                case glfw.KEY_H:
                    luna.cycle_hat()
                case glfw.KEY_LEFT | glfw.KEY_RIGHT:
                    WALK.append(key)

        if action == glfw.RELEASE:
            match key:
                case glfw.KEY_LEFT | glfw.KEY_RIGHT:
                    WALK.remove(key)

    glfw.set_key_callback(window, on_key)

    renderer.prog["attenuation"].value = 1.0

    while not glfw.window_should_close(window):
        glfw.poll_events()
        ctx.clear(*(SKY_DAY if DAY else SKY_DUSK), 1.0)

        match (WALK + [""])[0]:
            case glfw.KEY_LEFT:
                luna.set_walking(WalkingState.LEFT)
            case glfw.KEY_RIGHT:
                luna.set_walking(WalkingState.RIGHT)
            case _:
                luna.set_walking(WalkingState.NONE)

        for model in [scenery, luna, confetti]:
            model.update()
            model.draw(renderer)

        glfw.swap_buffers(window)

    for model in [scenery, luna, confetti]:
        model.destroy()

    renderer.destroy()
    glfw.terminate()


if __name__ == "__main__":
    main()
