"""Singleton abstract base class for all game entities."""

from abc import ABC, ABCMeta, abstractmethod

from utils.renderer import Renderer
from utils.window import Window


# Singleton metaclass compatible with ABCMeta (adapted from https://stackoverflow.com/a/33364149)
class SingletonMeta(ABCMeta):
    """Metaclass ensuring only one instance exists per concrete `Model` subclass."""

    _instances: dict[type, object] = {}

    def __call__(cls, *args, **kwargs):
        if cls not in SingletonMeta._instances:
            SingletonMeta._instances[cls] = super().__call__(*args, **kwargs)
        return SingletonMeta._instances[cls]


class Model(ABC, metaclass=SingletonMeta):
    """Abstract interface for game models updated and drawn each frame."""

    @abstractmethod
    def reset(self) -> None:
        """Reset entity state to the start of a round."""

    @abstractmethod
    def update(self, dt: float) -> None:
        """Advance entity simulation by `dt` seconds."""

    @abstractmethod
    def draw(self, win: Window, renderer: Renderer) -> None:
        """Render the entity into `win` using its context-local `renderer`."""
