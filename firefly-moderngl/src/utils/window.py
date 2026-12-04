import sys

import glfw
import moderngl

from utils.consts import Shaders
from utils.interaction import INTERACTION_HANDLER


class Window:
    """Manages the GLFW window, OpenGL 4.0 Core ModernGL context, and shader programs."""

    window: glfw._GLFWwindow
    ctx: moderngl.Context
    sprite_prog: moderngl.Program
    mesh_prog: moderngl.Program
    firefly_prog: moderngl.Program
    framebuffer_width: int
    framebuffer_height: int

    def __init__(
        self,
        width: int,
        height: int,
        title: str,
    ):
        if not glfw.init():
            raise RuntimeError("GLFW failed to initialize")

        self.__window_hints()

        self.window = glfw.create_window(width, height, title, None, None)
        if not self.window:
            glfw.terminate()
            sys.exit("ERROR: failed to create GLFW window")

        glfw.make_context_current(self.window)
        self.ctx = moderngl.create_context()
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        self.ctx.enable(moderngl.CULL_FACE)
        self.framebuffer_width, self.framebuffer_height = glfw.get_framebuffer_size(
            self.window
        )
        self.__set_viewport(
            self.window,
            self.framebuffer_width,
            self.framebuffer_height,
        )
        glfw.set_framebuffer_size_callback(self.window, self.__set_viewport)

        # Compile the three shader programs: 2D sprites/HUD, lit 3D meshes, and emissive fireflies.
        self.sprite_prog = self.ctx.program(
            vertex_shader=Shaders.sprite_vertex,
            fragment_shader=Shaders.sprite_fragment,
        )

        self.mesh_prog = self.ctx.program(
            vertex_shader=Shaders.mesh_vertex,
            fragment_shader=Shaders.mesh_fragment,
        )

        self.firefly_prog = self.ctx.program(
            vertex_shader=Shaders.firefly_vertex,
            fragment_shader=Shaders.firefly_fragment,
        )

        INTERACTION_HANDLER.add_window(self.window)

    @property
    def aspect_ratio(self) -> float:
        if self.framebuffer_height == 0:
            return 1.0
        return self.framebuffer_width / self.framebuffer_height

    def __set_viewport(
        self,
        _window: glfw._GLFWwindow,
        width: int,
        height: int,
    ) -> None:
        self.framebuffer_width = width
        self.framebuffer_height = height
        if width > 0 and height > 0:
            self.ctx.viewport = (0, 0, width, height)

    def __window_hints(self) -> None:
        """Configure GLFW window hints for an OpenGL 4.0 Core context with 4x MSAA."""
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 4)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 0)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, glfw.TRUE)  # Required on macOS
        glfw.window_hint(glfw.SAMPLES, 4)
        glfw.window_hint(glfw.RESIZABLE, True)

    def destroy(self) -> None:
        """Destroy the GLFW window."""
        glfw.destroy_window(self.window)


WINDOW = Window(
    900,
    900,
    "Firefly - vsync on - 0 fps",
)
