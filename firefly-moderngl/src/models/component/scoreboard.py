import glfw
import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from models.model import Model
from shapes.square import SQUARE
from utils.transformations import S, T
from utils.window import WINDOW

MAX_SCORE = 5
MAX_HEARTS = 3

# Pixel layout constants (calibrated for a 900x900 reference window).
HUD_TOP_PX = 54.0
HEART_MARGIN_PX = 81.0
HEART_SPACING_PX = 81.0
HEART_HALF_PX = 29.25
SCORE_RIGHT_MARGIN_PX = 27.0
SCORE_HALF_WIDTH_PX = 130.5
SCORE_TEXTURE_PADDING_PX = 24.0


def heart_vertices(segments: int = 180) -> np.ndarray:
    """Sample a parametric heart curve as a TRIANGLE_FAN centered at the origin."""
    t = np.linspace(0.0, -2.0 * np.pi, segments, endpoint=False)
    x = 16.0 * np.sin(t) ** 3
    y = (
        13.0 * np.cos(t)
        - 5.0 * np.cos(2.0 * t)
        - 2.0 * np.cos(3.0 * t)
        - np.cos(4.0 * t)
    )
    y -= 0.5 * (y.max() + y.min())
    x /= 17.0
    y /= 17.0

    fan = np.column_stack(
        (
            np.concatenate(([0.0], x, [x[0]])),
            np.concatenate(([0.0], y, [y[0]])),
            np.zeros(segments + 2),
        )
    ).astype("f4")
    return fan


class Scoreboard(Model):
    """2D HUD rendering parametric heart icons and a Pillow-rasterized score counter."""

    def __init__(self):
        self.reset()
        vertices = WINDOW.ctx.buffer(heart_vertices().tobytes())
        self.__heart_vao = WINDOW.ctx.vertex_array(
            WINDOW.sprite_prog,
            [(vertices, "3f", "pos")],
        )
        self.__heart_vertices = vertices
        self.__model = WINDOW.sprite_prog["m"]
        self.__colour = WINDOW.sprite_prog["colour"]
        self.__use_sprite = WINDOW.sprite_prog["use_sprite"]
        self.__texture = None
        self.__dirty = True

    @property
    def score(self) -> int:
        return self.__score

    @property
    def hearts(self) -> int:
        return self.__hearts

    @property
    def game_over(self) -> bool:
        return self.__result is not None

    @property
    def result(self) -> str | None:
        return self.__result

    def update_score(self) -> None:
        if self.game_over:
            return

        self.__score = min(self.__score + 1, MAX_SCORE)
        if self.__score == MAX_SCORE:
            self.__result = "won"
        self.__dirty = True

    def lose_heart(self) -> None:
        if self.game_over:
            return

        self.__hearts = max(self.__hearts - 1, 0)
        if self.__hearts == 0:
            self.__result = "lost"
        self.__dirty = True

    def reset(self) -> None:
        self.__score = 0
        self.__hearts = MAX_HEARTS
        self.__result = None
        self.__dirty = True

    def update(self, _dt: float) -> None:
        pass

    def __update_texture(self) -> None:
        image = Image.new("RGBA", (512, 112), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default(size=58)
        text = f"{self.__score} / {MAX_SCORE}"
        text_bbox = draw.textbbox((0, 0), text, font=font)
        # Right-align the score digits within the texture to keep a consistent right margin.
        text_x = 512 - SCORE_TEXTURE_PADDING_PX - text_bbox[2]
        draw.text((text_x, 22), text, font=font, fill="white")

        if self.__texture is not None:
            self.__texture.release()
        self.__texture = self._load_sprite(image)
        self.__texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.__dirty = False

    def draw(self) -> None:
        if self.__dirty:
            self.__update_texture()

        width, height = glfw.get_window_size(WINDOW.window)
        if width <= 0 or height <= 0:
            return

        def ndc(x_px: float, y_px: float) -> tuple[float, float]:
            """Convert top-left window pixels to NDC [-1, 1]."""
            return 2.0 * x_px / width - 1.0, 1.0 - 2.0 * y_px / height

        def scale(half_w_px: float, half_h_px: float) -> tuple[float, float]:
            """Convert pixel half-extents to NDC scale factors."""
            return 2.0 * half_w_px / width, 2.0 * half_h_px / height

        self.__use_sprite.value = False
        heart_scale = scale(HEART_HALF_PX, HEART_HALF_PX)
        for index in range(MAX_HEARTS):
            self.__colour.value = (
                (0.95, 0.08, 0.12) if index < self.__hearts else (0.22, 0.22, 0.24)
            )
            x, y = ndc(HEART_MARGIN_PX + index * HEART_SPACING_PX, HUD_TOP_PX)
            transformation = T(x, y, 0) @ S(*heart_scale, 1)
            self.__model.write(transformation.to_bytes())
            self.__heart_vao.render(moderngl.TRIANGLE_FAN, vertices=182)

        # Anchor to the right edge while preserving the score texture's aspect ratio.
        texture_aspect = self.__texture.width / self.__texture.height
        score_center_x_px = width - SCORE_RIGHT_MARGIN_PX - SCORE_HALF_WIDTH_PX
        x, y = ndc(score_center_x_px, HUD_TOP_PX)
        sx, sy = scale(SCORE_HALF_WIDTH_PX, SCORE_HALF_WIDTH_PX / texture_aspect)
        SQUARE.draw(
            T(x, y, 0) @ S(sx, sy, 1),
            texture=self.__texture,
            sprite_index=0,
            sprite_columns=1,
        )

    def release(self) -> None:
        self.__heart_vao.release()
        self.__heart_vertices.release()
        if self.__texture is not None:
            self.__texture.release()
