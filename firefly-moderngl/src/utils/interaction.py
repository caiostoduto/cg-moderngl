from collections.abc import Callable

import glfw

KeyCallback = Callable[[glfw._GLFWwindow, int, int, int, int], None]
CursorCallback = Callable[[glfw._GLFWwindow, float, float], None]
MouseButtonCallback = Callable[[glfw._GLFWwindow, int, int, int], None]


# Event-dispatcher pattern based on https://medium.com/@idelossantosruiz/events-in-python-e2b3cb76ac2d
class InteractionHandler:
    """Dispatches GLFW keyboard, cursor, and mouse button events to subscribers."""

    def __init__(self):
        self.__key_listeners: list[KeyCallback] = []
        self.__cursor_listeners: list[CursorCallback] = []
        self.__mouse_button_listeners: list[MouseButtonCallback] = []

    def add_window(self, window: glfw._GLFWwindow):
        """Attach GLFW input callbacks to the given window."""
        glfw.set_key_callback(window, self.__on_key)
        glfw.set_cursor_pos_callback(window, self.__on_cursor)
        glfw.set_mouse_button_callback(window, self.__on_mouse_button)

    def subscribe_key(self, callback: KeyCallback) -> None:
        """Register a listener for keyboard events."""
        self.__key_listeners.append(callback)

    def subscribe_cursor(self, callback: CursorCallback) -> None:
        """Register a listener for cursor movement in window coordinates."""
        self.__cursor_listeners.append(callback)

    def unsubscribe_cursor(self, callback: CursorCallback) -> None:
        """Remove a previously registered cursor listener."""
        self.__cursor_listeners = [
            cb for cb in self.__cursor_listeners if cb != callback
        ]

    def subscribe_mouse_button(self, callback: MouseButtonCallback) -> None:
        """Register a listener for mouse button events."""
        self.__mouse_button_listeners.append(callback)

    def unsubscribe_mouse_button(self, callback: MouseButtonCallback) -> None:
        """Remove a previously registered mouse button listener."""
        self.__mouse_button_listeners = [
            cb for cb in self.__mouse_button_listeners if cb != callback
        ]

    def __on_key(
        self,
        window: glfw._GLFWwindow,
        key: int,
        scancode: int,
        action: int,
        mods: int,
    ):
        for callback in tuple(self.__key_listeners):
            callback(window, key, scancode, action, mods)

    def __on_cursor(self, window: glfw._GLFWwindow, x: float, y: float):
        for callback in tuple(self.__cursor_listeners):
            callback(window, x, y)

    def __on_mouse_button(
        self, window: glfw._GLFWwindow, button: int, action: int, mods: int
    ):
        for callback in tuple(self.__mouse_button_listeners):
            callback(window, button, action, mods)


INTERACTION_HANDLER = InteractionHandler()
