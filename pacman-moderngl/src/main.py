"""Multi-window 2D Pac-Man built with ModernGL and GLFW.

Install: pip install -r requirements.txt
Run:     python src/main.py
Controls: Arrow keys = move, P = pause, R = reset, V = toggle V-Sync, ESC = quit
"""

import glfw

from models.ghost import Blinky, Clyde, Inky, Pinky
from models.pacman import Pacman
from models.scenery import Model, Scenery
from utils.consts import SCREEN_TIME
from utils.interaction import INTERACTION_HANDLER
from utils.scoreboard import Scoreboard
from utils.state import STATE_HANDLER
from utils.window import WINDOW_MANAGER

SHOULD_DESTROY = False
ENABLE_VSYNC = True


def main() -> None:
    """Initialize windows and game models, then run the main multi-window loop."""
    INTERACTION_HANDLER.subscribe_key(__on_key)

    models: dict[str, Model] = {
        "scenery": Scenery(),
        "protagonist": Pacman(),
        "blinky": Blinky(),
        "clyde": Clyde(),
        "inky": Inky(),
        "pinky": Pinky(),
    }

    # Focus Pac-Man's window so keyboard input is captured immediately.
    glfw.focus_window(Pacman().window.window)

    scoreboard = Scoreboard()

    # Disable V-Sync on all windows except the first to avoid cumulative swap waits.
    for win in WINDOW_MANAGER.windows[1:]:
        glfw.make_context_current(win.window)
        glfw.swap_interval(0)

    __set_vsync(ENABLE_VSYNC)

    previous_time = glfw.get_time()
    current_screen_dt = 0.0
    frame_counter, last_print = 0, previous_time

    while not SHOULD_DESTROY:
        glfw.poll_events()

        # Clamp dt to 50 ms so pausing or dragging windows does not cause large jumps.
        current_time = glfw.get_time()
        dt, previous_time = min(current_time - previous_time, 0.05), current_time

        # Advance win/loss cutscene timer and trigger round reset once it finishes.
        in_cutscene = current_screen_dt > 0
        current_screen_dt -= dt

        if current_screen_dt <= 0:
            current_screen_dt = 0.0

            if in_cutscene:
                STATE_HANDLER.should_reset()

        # Check win/loss state transitions.
        if STATE_HANDLER.win_flag and not STATE_HANDLER.cutscene_flag:
            scoreboard.update_score()
            current_screen_dt = SCREEN_TIME
            STATE_HANDLER.cutscene_flag = True
        elif STATE_HANDLER.lose_flag and not STATE_HANDLER.cutscene_flag:
            current_screen_dt = SCREEN_TIME
            STATE_HANDLER.cutscene_flag = True

        # Reset round entities without clearing the persistent win scoreboard.
        if STATE_HANDLER.reset_flag:
            for model in models.values():
                model.reset()
            STATE_HANDLER.reset()
            in_cutscene = False
            current_screen_dt = 0.0

        # Step game simulation when neither paused nor in a cutscene.
        if not STATE_HANDLER.pause_flag and not STATE_HANDLER.cutscene_flag:
            for model in models.values():
                model.update(dt)

        # Render all character windows (skipping the scoreboard window at index -1).
        # Swap the V-Sync-enabled window last so every window presents on the same vblank.
        for win in WINDOW_MANAGER.windows[1:-1] + WINDOW_MANAGER.windows[:1]:
            glfw.make_context_current(win.window)

            if glfw.window_should_close(win.window):
                break

            win.ctx.clear(0, 0, 0, 1.0)

            for model in models.values():
                model.draw(win, win.renderer)

            # Apply deferred OS window move right before presenting the new frame.
            win.apply_pending_pos()
            glfw.swap_buffers(win.window)
        else:
            # Update FPS and score in Pac-Man's title bar every 0.5 seconds.
            frame_counter += 1
            if current_time - last_print >= 0.5:
                glfw.set_window_title(
                    Pacman().window.window,
                    f"Score: {Pacman().score} - "
                    f"vsync {'on' if ENABLE_VSYNC else 'off'} - "
                    f"{frame_counter / (current_time - last_print):6.1f} fps",
                )
                frame_counter, last_print = 0, current_time

            continue

        # Exit if any window requested closure.
        break

    WINDOW_MANAGER.destroy()


def __set_vsync(enabled: bool) -> None:
    """Toggle V-Sync on the primary window only.

    Keeping V-Sync disabled on secondary windows prevents `glfw.swap_buffers`
    from waiting one refresh cycle per window on a single render thread.
    """
    glfw.make_context_current(WINDOW_MANAGER.windows[0].window)
    glfw.swap_interval(int(enabled))


def __on_key(
    _window: glfw._GLFWwindow, key: int, _scancode: int, action: int, _mods: int
) -> None:
    """Handle global keyboard shortcuts (pause, reset, V-Sync toggle, quit)."""
    global SHOULD_DESTROY, ENABLE_VSYNC
    if action != glfw.PRESS:
        return

    match key:
        case glfw.KEY_P:
            STATE_HANDLER.should_pause()
        case glfw.KEY_R:
            STATE_HANDLER.should_reset()
        case glfw.KEY_V:
            ENABLE_VSYNC = not ENABLE_VSYNC
            __set_vsync(ENABLE_VSYNC)
        case glfw.KEY_ESCAPE:
            SHOULD_DESTROY = True


if __name__ == "__main__":
    main()
