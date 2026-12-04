from models.material import Material
from models.model import MeshModel
from utils.consts import _MODELS_PATH, _TEXTURES_PATH
from utils.geometry import off_geometry
from utils.transformations import S, T

FOLIAGE = Material(
    (0.020, 0.055, 0.015),
    (0.160, 0.360, 0.080),
    (0.040, 0.060, 0.035),
    8.0,
)

# Mesh.framing_matrix() normalizes each model to a unit bounding sphere centered at the origin.
# TREE_BASE lifts and scales the trunk base onto the ground plane; individual subclasses may
# pass a vertical offset (e.g. Tree12) to compensate for differing mesh proportions.
TREE_BASE = T(0, 1.05, 0) @ S(1.5, 1.5, 1.5)

TREE_COLLISION_RADIUS = 0.25


class Tree(MeshModel):
    """Base class for low-poly tree variants with shared foliage material and trunk collider."""

    def __init__(self, number: float, height: float) -> None:
        name = f"Tree_{number}"
        super().__init__(
            off_geometry(
                _MODELS_PATH / f"{name}.off",
                _MODELS_PATH / f"{name}.uv",
            ),
            texture_path=_TEXTURES_PATH / "nature" / f"{name}.png",
            material=FOLIAGE,
            transform=T(0, height, 0) @ TREE_BASE,
        )
        self.collision_radius = TREE_COLLISION_RADIUS

    def reset(self) -> None:
        pass

    def update(self, dt: float) -> None:
        pass


class Tree1(Tree):
    def __init__(self):
        super().__init__(1, 0.0)


class Tree2(Tree):
    def __init__(self):
        super().__init__(2, 0.0)


class Tree3(Tree):
    def __init__(self):
        super().__init__(3, 0.0)


class Tree4(Tree):
    def __init__(self):
        super().__init__(4, 0.0)


class Tree5(Tree):
    def __init__(self):
        super().__init__(5, 0.0)


class Tree6(Tree):
    def __init__(self):
        super().__init__(6, 0.0)


class Tree7(Tree):
    def __init__(self):
        super().__init__(7, 0.0)


class Tree8(Tree):
    def __init__(self):
        super().__init__(8, 0.0)


class Tree9(Tree):
    def __init__(self):
        super().__init__(9, 0.0)


class Tree10(Tree):
    def __init__(self):
        super().__init__(10, 0.0)


class Tree11(Tree):
    def __init__(self):
        super().__init__(11, 0.0)


class Tree12(Tree):
    def __init__(self):
        super().__init__(12, -0.7)


TREE_TYPES = (
    Tree1,
    Tree2,
    Tree3,
    Tree4,
    Tree5,
    Tree6,
    Tree7,
    Tree8,
    Tree9,
    Tree10,
    Tree11,
    Tree12,
)
