"""CLI utility to convert a 6-digit hex colour into a normalized RGB tuple."""

import re
import sys


def main() -> None:
    """Parse a hex colour argument and print its normalized (r, g, b) tuple."""
    res = re.match(
        r"#([A-Fa-f0-9]{2})([A-Fa-f0-9]{2})([A-Fa-f0-9]{2})", (sys.argv + [""])[1]
    )
    if len(sys.argv) != 2 or not res:
        print("Usage: python scripts/hex-to-rgb.py #123456")
        return

    r, g, b = [int(channel, 16) for channel in (res[1], res[2], res[3])]
    print(f"({r / 256:.2f}, {g / 256:.2f}, {b / 256:.2f})")


if __name__ == "__main__":
    main()
