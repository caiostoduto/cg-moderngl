"""Centralized keyboard event dispatcher shared across all GLFW windows."""

from collections.abc import Callable

import glfw

KeyCallback = Callable[[glfw._GLFWwindow, int, int, int, int], None]


# Event subscriber pattern adapted from:
# https://medium.com/@idelossantosruiz/events-in-python-e2b3cb76ac2d
class InteractionHandler:
    """Broadcasts GLFW keyboard events from any game window to registered listeners."""

    def __init__(self) -> None:
        self.__key_listeners: list[KeyCallback] = []

    def add_window(self, window: glfw._GLFWwindow) -> None:
        """Attach the shared key callback to a GLFW window."""
        glfw.set_key_callback(window, self.__on_key)

    def subscribe_key(self, callback: KeyCallback) -> None:
        """Register a listener to receive keyboard events from all windows."""
        self.__key_listeners.append(callback)

    def __on_key(
        self,
        window: glfw._GLFWwindow,
        key: int,
        scancode: int,
        action: int,
        mods: int,
    ) -> None:
        for callback in tuple(self.__key_listeners):
            callback(window, key, scancode, action, mods)


# Global singleton instance
INTERACTION_HANDLER = InteractionHandler()
