import math
import typing
from abc import ABC, ABCMeta, abstractmethod
from pathlib import Path

import moderngl
from PIL import Image, ImageFile
from pyglm import glm

from models.material import Material
from utils.consts import TILE_SIZE
from utils.geometry import Geometry
from utils.window import WINDOW

GL_SRGB8_ALPHA8 = 0x8C43


# Singleton metaclass adapted from https://stackoverflow.com/a/33364149
class SingletonMeta(ABCMeta):
    _instances: typing.ClassVar[dict[type, object]] = {}

    def __call__(cls, *args, **kwargs):
        if cls not in SingletonMeta._instances:
            SingletonMeta._instances[cls] = super().__call__(*args, **kwargs)
        return SingletonMeta._instances[cls]


class Model(ABC, metaclass=SingletonMeta):
    """Abstract base class for singleton scene and UI models."""

    def _load_sprite(self, image: ImageFile) -> moderngl.Texture:
        """Convert a Pillow image into a mipmapped RGBA OpenGL texture."""
        rgba = image.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        texture = WINDOW.ctx.texture(rgba.size, 4, rgba.tobytes())
        texture.build_mipmaps()
        texture.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)

        return texture

    @abstractmethod
    def reset(self) -> None:
        pass

    @abstractmethod
    def update(self, dt: float) -> None:
        pass

    @abstractmethod
    def draw(self) -> None:
        pass


class MeshModel(Model):
    """3D mesh rendered with the Blinn-Phong shader, optional sRGB albedo texture, and material."""

    __model: moderngl.Uniform
    __normal_matrix: moderngl.Uniform

    __base: moderngl.Uniform
    __has_texture: moderngl.Uniform
    __ka: moderngl.Uniform
    __kd: moderngl.Uniform
    __ks: moderngl.Uniform
    __ke: moderngl.Uniform
    __alpha: moderngl.Uniform
    __opacity: moderngl.Uniform

    def __init__(
        self,
        geometry: Geometry,
        texture_path: Path | None = None,
        material: Material | None = None,
        transform: glm.mat4 | None = None,
    ):
        self.framing = geometry.framing

        self.__vbo = WINDOW.ctx.buffer(geometry.data.tobytes())
        self.__ebo = WINDOW.ctx.buffer(geometry.indices.tobytes())

        # 8 floats per vertex: position (3), normal (3), texture coordinates (2).
        self.__vao = WINDOW.ctx.vertex_array(
            WINDOW.mesh_prog,
            [(self.__vbo, "3f 3f 2f", "pos", "normal", "tex_coord")],
            index_buffer=self.__ebo,
        )

        self.__material = (
            Material(
                (0.004, 0.000, 0.000),
                (0.319, 0.010, 0.010),
                (0.448, 0.319, 0.319),
                32.0,
            )
            if material is None
            else material
        )

        self.__texture = (
            self.load_texture(WINDOW.ctx, texture_path)
            if texture_path is not None
            else None
        )

        self.transform = transform if transform is not None else glm.mat4(1.0)

        # Cache uniform handles once to avoid per-draw string dictionary lookups.
        self.__model = WINDOW.mesh_prog["model"]
        self.__normal_matrix = WINDOW.mesh_prog["normal_matrix"]

        self.__base = WINDOW.mesh_prog["base"]
        self.__has_texture = WINDOW.mesh_prog["has_texture"]
        self.__ka = WINDOW.mesh_prog["ka"]
        self.__kd = WINDOW.mesh_prog["kd"]
        self.__ks = WINDOW.mesh_prog["ks"]
        self.__ke = WINDOW.mesh_prog["ke"]
        self.__alpha = WINDOW.mesh_prog["alpha"]
        self.__opacity = WINDOW.mesh_prog["opacity"]

        # Albedo textures always use texture unit 0.
        self.__base.value = 0

    @property
    def pos(self) -> glm.vec3:
        """World-space position of the model (translation column of `transform`)."""
        return glm.vec3(self.transform[3])

    @property
    def cell(self) -> tuple[int, int]:
        """Grid cell index (cx, cz) containing the model."""
        p = self.pos
        return math.floor(p.x / TILE_SIZE), math.floor(p.z / TILE_SIZE)

    @property
    def cell_coordinates(self) -> tuple[int, int]:
        """World-space origin (x, z) of the grid cell containing the model."""
        p = self.pos
        return (
            math.floor(p.x / TILE_SIZE) * TILE_SIZE,
            math.floor(p.z / TILE_SIZE) * TILE_SIZE,
        )

    @staticmethod
    def load_texture(ctx, path):
        """Load an sRGB RGBA texture with mipmaps, anisotropic filtering, and repeat wrap."""
        img = (
            Image.open(path).convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        )
        tex = ctx.texture(img.size, 4, img.tobytes(), internal_format=GL_SRGB8_ALPHA8)
        tex.build_mipmaps()
        tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        tex.anisotropy = min(8.0, ctx.max_anisotropy)

        # Allow repeating UVs outside [0, 1] (used by the tiled ground plane).
        tex.repeat_x = True
        tex.repeat_y = True

        return tex

    def normal_matrix(self, model: glm.mat4) -> glm.mat3:
        """Inverse-transpose of the upper-left 3x3 model matrix for transforming normals."""
        return glm.transpose(glm.inverse(glm.mat3(model)))

    def set_uniforms(self, transformation: glm.mat4) -> None:
        # Model and normal matrices vary per instance; camera uniforms are uploaded once per frame.
        self.__model.write(transformation.to_bytes())
        self.__normal_matrix.write(self.normal_matrix(transformation).to_bytes())

        self.__ka.value = self.__material.ka
        self.__kd.value = self.__material.kd
        self.__ks.value = self.__material.ks
        self.__ke.value = self.__material.ke
        self.__alpha.value = self.__material.alpha
        self.__opacity.value = self.__material.opacity

        self.__has_texture.value = self.__texture is not None

    def draw(
        self,
        transform: glm.mat4 | None = None,
    ) -> None:
        model = transform @ self.transform if transform is not None else self.transform
        self.set_uniforms(model @ self.framing)

        if self.__texture is not None:
            self.__texture.use(location=0)

        self.__vao.render(moderngl.TRIANGLES)

    def release(self):
        self.__vao.release()
        self.__vbo.release()
        self.__ebo.release()
