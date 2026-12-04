"""Batch-convert SVG sprite assets into PNG files preserving directory structure."""

import sys
from pathlib import Path

import cairosvg


def main() -> None:
    """Convert all `.svg` files under the source directory into `.png` outputs."""
    if len(sys.argv) != 3:
        print("Usage: python scripts/svg-to-png.py sprites/svg sprites/png")
        return

    svg_path = Path(sys.argv[1])
    png_path = Path(sys.argv[2])

    for svg_file in svg_path.glob("**/*.svg"):
        dir_name = png_path / svg_file.relative_to(svg_path).parent
        png_file = dir_name / (svg_file.stem + ".png")
        dir_name.mkdir(parents=True, exist_ok=True)

        print(f"Converting {svg_file} -> {png_file}")
        cairosvg.svg2png(url=str(svg_file), write_to=str(png_file))


if __name__ == "__main__":
    main()
