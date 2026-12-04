"""GLSL shader source loader."""

from pathlib import Path

_SHADERS_DIR = Path(__file__).parent.parent.parent / "shaders"

# Raw GLSL shader source strings
VERTEX_PRINCIPAL = (_SHADERS_DIR / "main.vert").read_text(encoding="utf-8")
FRAGMENT_PRINCIPAL = (_SHADERS_DIR / "main.frag").read_text(encoding="utf-8")
