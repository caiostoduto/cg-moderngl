"""GLFW window creation and OpenGL 4.0 Core Profile configuration."""

import sys

import glfw


class Window:
    """Thin wrapper around a fixed-size, multisampled GLFW OpenGL window."""

    window: glfw._GLFWwindow

    def __init__(self, width: int, height: int, title: str) -> None:
        """Initialize GLFW and create a window with an OpenGL 4.0 Core context."""
        if not glfw.init():
            sys.exit("ERROR: Failed to initialize GLFW")

        self.__window_hints()

        self.window = glfw.create_window(width, height, title, None, None)
        if not self.window:
            glfw.terminate()
            sys.exit("ERROR: Failed to create GLFW window")

    def __window_hints(self) -> None:
        """Configure OpenGL version, profile, MSAA, and window resize hints."""
        # Request OpenGL 4.0 Core Profile (forward-compatible for macOS)
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 4)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 0)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, glfw.TRUE)

        # Enable 4x multisample anti-aliasing (MSAA) and lock window dimensions
        glfw.window_hint(glfw.SAMPLES, 4)
        glfw.window_hint(glfw.RESIZABLE, False)
