import re
from pathlib import Path

__ROOT_PATH = Path(__file__).parent.parent.parent

_SHADERS_PATH = __ROOT_PATH / "shader"

_MODELS_PATH = __ROOT_PATH / "off"

_TEXTURES_PATH = __ROOT_PATH / "texture"

_INCLUDE_RE = re.compile(r'^\s*#include\s+"([^"]+)"\s*$', re.MULTILINE)


def _read_shader(name: str, _stack: tuple[str, ...] = ()) -> str:
    """Read a GLSL shader file, recursively expanding `#include "file"` directives."""
    if name in _stack:
        raise RuntimeError(f"Include cycle: {' -> '.join((*_stack, name))}")

    source = (_SHADERS_PATH / name).read_text(encoding="utf-8")

    def expand(match):
        return _read_shader(match.group(1), (*_stack, name))

    return _INCLUDE_RE.sub(expand, source)


SCREEN_TIME = 3

EPS = 1e-12
MIN_TAN = 1e-9  # Below this threshold, a vertex has no well-defined tangent.

LIGHT_STRIDE = 32  # std140 byte stride per Light entry
MAX_LIGHTS = 60

HALF_WORLD_SIZE = 100
TILE_SIZE = 4
FOG_END = 30

RADIUS_CELLS = min(int(HALF_WORLD_SIZE // TILE_SIZE), int(FOG_END // TILE_SIZE) + 1)

WORLD_COLOR = (0.01, 0.01, 0.04)


class Shaders:
    sprite_vertex = _read_shader("sprite.vert")
    sprite_fragment = _read_shader("sprite.frag")

    mesh_vertex = _read_shader("mesh.vert")
    mesh_fragment = _read_shader("mesh.frag")

    firefly_vertex = _read_shader("firefly.vert")
    firefly_fragment = _read_shader("firefly.frag")
