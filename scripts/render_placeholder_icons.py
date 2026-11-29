#!/usr/bin/env python3
"""Render the neutral placeholder app icons (pure Python, no dependencies).

Draws the same mark as ``brand/assets/icon.svg`` - a play triangle on the brand
background - over every launcher / launch image in the Flutter project, keeping
each file's existing pixel size. Rerun after changing the colours in
``brand/brand.json``; replace the artwork entirely once a real logo exists.

    python3 scripts/render_placeholder_icons.py
"""

from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Triangle vertices in the 1024-unit space of brand/assets/icon.svg.
TRIANGLE = ((400.0, 300.0), (740.0, 512.0), (400.0, 724.0))


def png_size(path: Path) -> tuple[int, int]:
    return struct.unpack(">II", path.read_bytes()[16:24])


def inside(px: float, py: float) -> bool:
    (ax, ay), (bx, by), (cx, cy) = TRIANGLE
    d1 = (px - bx) * (ay - by) - (ax - bx) * (py - by)
    d2 = (px - cx) * (by - cy) - (bx - cx) * (py - cy)
    d3 = (px - ax) * (cy - ay) - (cx - ax) * (py - ay)
    negative = d1 < 0 or d2 < 0 or d3 < 0
    positive = d1 > 0 or d2 > 0 or d3 > 0
    return not (negative and positive)


def render(width: int, height: int, fg: tuple, bg: tuple | None, scale: float) -> bytes:
    """RGBA pixels. ``bg`` None = transparent; ``scale`` shrinks the mark around the centre."""
    side = min(width, height)
    ox, oy = (width - side) / 2, (height - side) / 2
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            hits = 0
            for sy in (0.25, 0.75):
                for sx in (0.25, 0.75):
                    u = ((x + sx - ox) / side * 1024 - 512) / scale + 512
                    v = ((y + sy - oy) / side * 1024 - 512) / scale + 512
                    hits += inside(u, v)
            a = hits / 4
            if bg is None:
                rows += bytes((*fg, round(255 * a)))
            else:
                rows += bytes((*(round(f * a + b * (1 - a)) for f, b in zip(fg, bg)), 255))
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")


def rgb(value: str) -> tuple:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def main() -> None:
    colors = json.loads((ROOT / "brand" / "brand.json").read_text())["colors"]
    fg, bg = rgb(colors["primary"]), rgb(colors["background"])
    app = ROOT / "app"
    files = sorted(
        [*app.glob("android/app/src/main/res/mipmap-*/*.png"), *app.glob("ios/Runner/Assets.xcassets/*/*.png")]
    )
    for path in files:
        width, height = png_size(path)
        name = path.name.lower()
        if "foreground" in name:  # adaptive icon layer: keep inside the safe zone
            data = render(width, height, fg, None, 0.6)
        elif "launch" in name:
            data = render(width, height, fg, None, 1.0)
        else:
            data = render(width, height, fg, bg, 1.0)
        path.write_bytes(data)
        print(f"{width}x{height} {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
