"""Abstract lifecycle interface for renderable scene models."""

from abc import ABC, abstractmethod


class Model(ABC):
    """Base contract for scene entities updated and rendered each frame."""

    @abstractmethod
    def update(self) -> None:
        """Advance simulation or animation state for the current frame."""
        pass

    @abstractmethod
    def draw(self) -> None:
        """Submit draw calls to the renderer."""
        pass

    @abstractmethod
    def destroy(self) -> None:
        """Release any GPU resources owned exclusively by this model."""
        pass
