from models.character.character import Character
from models.material import Material
from models.model import MeshModel
from utils.consts import _TEXTURES_PATH
from utils.geometry import floor_geometry
from utils.transformations import T

FLOOR_Y = -0.45


class Floor(MeshModel):
    """Tiled grass ground plane that snaps to the player's grid cell for an infinite floor."""

    def __init__(self):
        super().__init__(
            floor_geometry(),
            texture_path=_TEXTURES_PATH / "nature" / "grass.png",
            # Grass/foliage reflectance
            material=Material(
                (0.010, 0.040, 0.005),
                (0.050, 0.150, 0.025),
                (0.040, 0.060, 0.035),
                8.0,
            ),
        )
        self.reset()

    def reset(self) -> None:
        self.transform = T(0.0, FLOOR_Y, 0.0)

    def update(self, dt: float) -> None:
        # Snap in multiples of TILE_SIZE so the repeating texture stays world-locked
        # while the plane's distant edges remain hidden behind the fog.
        cx, cz = Character().cell_coordinates
        self.transform = T(float(cx), FLOOR_Y, float(cz))
