"""Background scenery model providing sky palettes and layered grass strips."""

from models.model import Model
from utils.renderer import Renderer
from utils.transformations import S, T

# Colour palettes (normalized RGB)
GRASS = (0.42, 0.68, 0.28)
GRASS_DARK = (0.33, 0.57, 0.22)
SKY_DAY = (0.72, 0.88, 0.97)
SKY_DUSK = (0.68, 0.46, 0.45)

# Ground horizon line in normalized device coordinates (NDC)
GROUND = -0.26


class Scenery(Model):
    """Static two-tone grass ground plane placed behind the main character."""

    def update(self) -> None:
        """No-op update for static scenery."""
        pass

    def draw(self, renderer: Renderer) -> None:
        """Render the lower light-green meadow and darker top grass border at z = 0.9."""
        # Lower grass fill (light green)
        renderer.square.draw(T(0, GROUND - 1.0, 0.9) @ S(5, 1.0), GRASS)
        # Upper grass trim along the horizon (dark green)
        renderer.square.draw(T(0, GROUND - 0.02, 0.9) @ S(5, 0.02), GRASS_DARK)

    def destroy(self) -> None:
        """Shared square primitive is released by the Renderer."""
        pass
