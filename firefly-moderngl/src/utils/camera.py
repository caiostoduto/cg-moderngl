from pyglm import glm


class Camera:
    """First-person and top-down perspective camera following the player."""

    __eye: glm.vec3
    __target: glm.vec3
    __topdown_mode: bool = False
    __yaw: float = 0.0
    __pitch: float = 0.0
    __position: glm.vec3
    __mouse_x: float | None = None
    __mouse_y: float | None = None

    def __init__(self):
        self.__position = glm.vec3(0.0, 0.0, 1.0)
        self.__eye = glm.vec3(0.0, 1.6, 1.0)
        self.__target = self.__eye + self.forward

    @property
    def far(self) -> float:
        return 100.0

    @property
    def near(self) -> float:
        return 0.1

    @property
    def fov_y(self) -> float:
        return glm.radians(55.0)

    @property
    def eye(self) -> glm.vec3:
        """World-space eye position used by view() and distance fog."""
        if self.__topdown_mode:
            return self.__position + glm.vec3(0.0, 8.0, 0.0)
        return self.__eye

    def toggle_topdown(self) -> None:
        self.__topdown_mode = not self.__topdown_mode
        self.__mouse_x = self.__mouse_y = None

    @property
    def topdown_mode(self) -> bool:
        return self.__topdown_mode

    @property
    def yaw(self) -> float:
        return self.__yaw

    @property
    def forward(self):
        cp = glm.cos(self.__pitch)
        return glm.normalize(glm.vec3(glm.sin(self.__yaw) * cp, glm.sin(self.__pitch), glm.cos(self.__yaw) * cp))

    @property
    def flat_forward(self):
        return glm.normalize(glm.vec3(glm.sin(self.__yaw), 0.0, glm.cos(self.__yaw)))

    @property
    def right(self):
        return glm.normalize(glm.cross(glm.vec3(0, 1, 0), self.flat_forward))

    def on_mouse_move(self, _window, x: float, y: float) -> None:
        if self.__topdown_mode:
            self.__mouse_x = self.__mouse_y = None
            return
        if self.__mouse_x is None:
            self.__mouse_x, self.__mouse_y = x, y
            return
        self.__yaw -= (x - self.__mouse_x) * 0.0025
        self.__pitch = glm.clamp(self.__pitch - (y - self.__mouse_y) * 0.0025, -1.45, 1.45)
        self.__mouse_x, self.__mouse_y = x, y

    def view(self):
        if self.__topdown_mode:
            return glm.lookAt(self.eye, self.__position, glm.vec3(0, 0, 1))
        else:
            return glm.lookAt(self.eye, self.__target, glm.vec3(0, 1, 0))

    def follow(self, position):
        self.__position = glm.vec3(position)
        self.__eye = self.__position + glm.vec3(0.0, 1.6, 0.0)
        self.__target = self.__eye + self.forward

    def perspective(self, aspect: float):
        return glm.perspective(self.fov_y, max(aspect, 1e-6), self.near, self.far)

CAMERA = Camera()
