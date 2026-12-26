"""Color parsing and small color math helpers (standard library only)."""

from __future__ import annotations

import re
from typing import Iterable, Tuple

RGB = Tuple[int, int, int]

#: A few handy names in addition to the CSS primary names.  "sims" is the
#: green of the default led_color stored by SteelSeries Engine for this mouse.
NAMED_COLORS = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "lime": (0, 255, 0),
    "blue": (0, 0, 255),
    "yellow": (255, 255, 0),
    "orange": (255, 128, 0),
    "purple": (128, 0, 255),
    "violet": (148, 0, 211),
    "pink": (255, 105, 180),
    "magenta": (255, 0, 255),
    "cyan": (0, 255, 255),
    "teal": (0, 128, 128),
    "gold": (255, 200, 0),
    "sky": (0, 160, 255),
    "warm-white": (255, 214, 170),
    "sims": (25, 255, 0),
    "sims-green": (25, 255, 0),
}

_HEX6 = re.compile(r"^#?([0-9a-fA-F]{6})$")
_HEX3 = re.compile(r"^#?([0-9a-fA-F]{3})$")
_RGB_FUNC = re.compile(r"^rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)$", re.IGNORECASE)


class ColorError(ValueError):
    """Raised when a color string cannot be parsed."""


def parse_color(text: str) -> RGB:
    """Parse ``#RRGGBB``, ``RRGGBB``, ``#RGB``, ``rgb(r,g,b)`` or a color name."""
    if not isinstance(text, str):
        raise ColorError(f"not a color string: {text!r}")
    value = text.strip()
    if not value:
        raise ColorError("empty color")

    name = value.lower().replace("_", "-").replace(" ", "-")
    if name in NAMED_COLORS:
        return NAMED_COLORS[name]

    m = _HEX6.match(value)
    if m:
        h = m.group(1)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

    m = _HEX3.match(value)
    if m:
        h = m.group(1)
        return (int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16))

    m = _RGB_FUNC.match(value)
    if m:
        channels = tuple(int(x) for x in m.groups())
        if all(0 <= c <= 255 for c in channels):
            return channels  # type: ignore[return-value]

    raise ColorError(
        f"unrecognized color {text!r} (use #RRGGBB, rgb(r,g,b) or a name; see `sims4-mousectl list`)"
    )


def format_color(rgb: RGB) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def scale_rgb(rgb: RGB, factor: float) -> RGB:
    """Multiply brightness by ``factor`` (0..1), rounding to bytes."""
    f = max(0.0, min(1.0, factor))
    return (
        int(round(rgb[0] * f)),
        int(round(rgb[1] * f)),
        int(round(rgb[2] * f)),
    )


def lerp_rgb(a: RGB, b: RGB, t: float) -> RGB:
    """Linear interpolation between two colors; ``t`` is clamped to 0..1."""
    t = max(0.0, min(1.0, t))
    return (
        int(round(a[0] + (b[0] - a[0]) * t)),
        int(round(a[1] + (b[1] - a[1]) * t)),
        int(round(a[2] + (b[2] - a[2]) * t)),
    )


def hsv_to_rgb(h: float, s: float, v: float) -> RGB:
    """HSV -> RGB.  ``h`` is in [0, 1) (wrapped), ``s`` and ``v`` in [0, 1]."""
    h = h % 1.0
    s = max(0.0, min(1.0, s))
    v = max(0.0, min(1.0, v))
    i = int(h * 6.0)
    f = h * 6.0 - i
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    i %= 6
    r, g, b = [
        (v, t, p),
        (q, v, p),
        (p, v, t),
        (p, q, v),
        (t, p, v),
        (v, p, q),
    ][i]
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def parse_color_list(values: Iterable[str]) -> Tuple[RGB, ...]:
    """Parse a list of color strings, splitting commas when given one item per flag."""
    colors = []
    for item in values:
        for part in str(item).split(","):
            part = part.strip()
            if part:
                colors.append(parse_color(part))
    if len(colors) < 2:
        raise ColorError("need at least two colors to build a color shift")
    return tuple(colors)