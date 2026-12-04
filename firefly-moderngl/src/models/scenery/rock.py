from models.material import Material
from models.model import MeshModel
from utils.consts import _MODELS_PATH, _TEXTURES_PATH
from utils.geometry import off_geometry
from utils.transformations import S, T


class Rock(MeshModel):
    """Instanced rock obstacle mesh with cylindrical collision radius."""

    collision_radius = 1.25

    def __init__(self):
        super().__init__(
            off_geometry(
                _MODELS_PATH / "Rock.off",
                _MODELS_PATH / "Rock.uv",
            ),
            texture_path=_TEXTURES_PATH / "nature" / "Rock.png",
            # Stone reflectance
            material=Material(
                (0.050, 0.050, 0.045),
                (0.300, 0.290, 0.270),
                (0.040, 0.040, 0.037),
                12.0,
            ),
            transform=T(0, 0.9, 0) @ S(3, 3, 3),
        )

    def reset(self) -> None:
        pass

    def update(self, dt: float) -> None:
        pass
