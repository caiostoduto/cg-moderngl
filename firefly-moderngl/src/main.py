"""Firefly minigame built with ModernGL and GLFW.

Install: pip install -r requirements.txt
Run:     python src/main.py

Controls:
    WASD        Move
    Mouse       Look around (first-person)
    Left Click  Swing net
    T           Toggle First-Person / Top-Down camera
    P           Pause
    R           Restart
    V           Toggle V-Sync
    ESC         Quit
"""

import glfw

from models.screen.pause import PauseScreen
from models.screen.title import TitleScreen
from utils.camera import CAMERA as camera
from utils.consts import WORLD_COLOR
from utils.game_manager import GAME_MANAGER as game_manager
from utils.game_manager import OVERLAY_MANAGER as overlay_manager
from utils.interaction import INTERACTION_HANDLER as interaction_handler
from utils.window import WINDOW as window

ENABLE_VSYNC = True


def main():
    """Run the main GLFW event, update, and render loop."""
    interaction_handler.subscribe_key(__on_key)
    interaction_handler.subscribe_cursor(__on_cursor)

    # Enable V-Sync by default.
    glfw.swap_interval(int(ENABLE_VSYNC))

    # Timestamp of the previous frame, used to compute delta time (dt).
    previous_time = glfw.get_time()

    # Frame counter for periodic FPS updates in the window title.
    frame_counter, last_print = 0, previous_time

    # Start the game on the title screen overlay.
    overlay_manager.add_overlay(TitleScreen())

    while not glfw.window_should_close(window.window):
        glfw.poll_events()

        # Clamp dt to 50 ms to avoid large simulation jumps on frame hitches.
        current_time = glfw.get_time()
        dt, previous_time = min(current_time - previous_time, 0.05), current_time

        game_manager.update(dt)

        window.ctx.clear(*WORLD_COLOR, 1.0)
        game_manager.draw()
        glfw.swap_buffers(window.window)

        frame_counter += 1
        if current_time - last_print >= 0.5:
            glfw.set_window_title(
                window.window,
                "Firefly - "
                f"vsync {'on' if ENABLE_VSYNC else 'off'} - "
                f"{frame_counter / (current_time - last_print):.1f} fps",
            )
            frame_counter, last_print = 0, current_time

    window.destroy()
    glfw.terminate()


def __on_key(
    _window: glfw._GLFWwindow,
    key: int,
    _scancode: int,
    action: int,
    _mods: int,
):
    global ENABLE_VSYNC
    if action != glfw.PRESS:
        return

    match key:
        case glfw.KEY_T:
            camera.toggle_topdown()
        case glfw.KEY_P:
            overlay_manager.toggle_overlay(PauseScreen())
        case glfw.KEY_R:
            game_manager.reset()
        case glfw.KEY_V:
            ENABLE_VSYNC = not ENABLE_VSYNC
            glfw.swap_interval(int(ENABLE_VSYNC))
        case glfw.KEY_ESCAPE:
            glfw.set_window_should_close(window.window, True)


def __on_cursor(_window, x: float, y: float):
    if len(overlay_manager) == 0:
        camera.on_mouse_move(_window, x, y)


if __name__ == "__main__":
    main()
