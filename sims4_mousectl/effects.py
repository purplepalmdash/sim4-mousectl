"""Host-side lighting effects.

The mouse itself only understands "set LED color".  Everything that looks
like an animation (color shift, breathing, rainbow) is a stream of color
frames produced here.  SteelSeries Engine on Windows does the same: its
sequencer sends one color frame every 100 ms.

The built-in ``preset`` gradients follow the color-shift presets that
SteelSeries Engine 3 shipped for this mouse.
"""

from __future__ import annotations

import math
from typing import Callable, Iterator, List, Optional, Sequence, Tuple

from . import protocol
from .colors import RGB, hsv_to_rgb, lerp_rgb, scale_rgb

#: Interval used for color-shift presets (matches SteelSeries Engine).
DEFAULT_INTERVAL = protocol.SEQUENCE_STEP_INTERVAL
#: The firmware asks for >= 10 ms between commands; keep a small margin.
MIN_INTERVAL = 0.011

EffectFn = Callable[[float], RGB]


def _closed(stops: Sequence[RGB]) -> bool:
    return len(stops) > 2 and tuple(stops[0]) == tuple(stops[-1])


def gradient_at(stops: Sequence[RGB], t: float) -> RGB:
    """Sample a cyclic gradient at phase ``t`` (0..1 is one full loop).

    Stops are interpolated linearly in RGB.  If the first and last stop are
    equal the list is treated as a closed path without an extra closing
    segment (this keeps the 'spectrum' preset's black gaps evenly spaced).
    """
    if not stops:
        raise ValueError("gradient needs at least one stop")
    if len(stops) == 1:
        return tuple(stops[0])  # type: ignore[return-value]
    n = len(stops)
    closed = _closed(stops)
    segments = n - 1 if closed else n
    position = (t % 1.0) * segments
    index = int(position) % segments
    frac = position - int(position)
    if closed:
        a, b = stops[index], stops[index + 1]
    else:
        a, b = stops[index], stops[(index + 1) % n]
    return lerp_rgb(a, b, frac)


#: Windows-style color-shift presets (gradient stops, seconds per loop).
PRESETS = {
    "aurora": {
        "stops": [(255, 0, 225), (255, 234, 0), (0, 204, 255)],
        "period": 22.0,
        "summary": "magenta -> yellow -> cyan -> magenta",
    },
    "ember": {
        "stops": [(255, 77, 0), (255, 234, 0)],
        "period": 22.0,
        "summary": "orange <-> yellow (fire-like glow)",
    },
    "ocean": {
        "stops": [(59, 209, 255), (140, 0, 255), (0, 204, 255)],
        "period": 22.0,
        "summary": "sky blue -> violet -> cyan",
    },
    "spectrum": {
        "stops": [
            (0, 0, 0),
            (255, 0, 0),
            (0, 0, 0),
            (255, 255, 0),
            (0, 0, 0),
            (0, 255, 0),
            (0, 0, 0),
            (0, 255, 255),
            (0, 0, 0),
            (0, 0, 255),
            (0, 0, 0),
            (255, 0, 255),
            (0, 0, 0),
        ],
        "period": 22.0,
        "summary": "rainbow pulse with black gaps between colors",
    },
}


def make_steady(rgb: RGB) -> EffectFn:
    color = tuple(rgb)

    def effect(_t: float) -> RGB:
        return color  # type: ignore[return-value]

    return effect


def make_breathe(
    rgb: RGB,
    period: float = 2.4,
    minimum: float = 0.08,
    maximum: float = 1.0,
) -> EffectFn:
    """Cosine breathing between ``minimum`` and ``maximum`` brightness."""
    minimum = max(0.0, min(1.0, minimum))
    maximum = max(minimum, min(1.0, maximum))

    def effect(t: float) -> RGB:
        level = minimum + (maximum - minimum) * (1.0 - math.cos(2.0 * math.pi * t / period)) / 2.0
        return scale_rgb(rgb, level)

    return effect


def make_rainbow(period: float = 8.0, saturation: float = 1.0, value: float = 1.0) -> EffectFn:
    def effect(t: float) -> RGB:
        return hsv_to_rgb((t / period) % 1.0, saturation, value)

    return effect


def make_shift(stops: Sequence[RGB], period: float = 4.0) -> EffectFn:
    if len(stops) < 2:
        raise ValueError("a color shift needs at least two colors")

    def effect(t: float) -> RGB:
        return gradient_at(stops, t / period)

    return effect


def make_preset(name: str, period: Optional[float] = None) -> EffectFn:
    preset = PRESETS[name]
    return make_shift(preset["stops"], period=period or preset["period"])


def clamp_interval(interval: float) -> float:
    if interval < MIN_INTERVAL:
        return MIN_INTERVAL
    return interval


def plan_total_time(period: float, repeat: int = 0, duration: Optional[float] = None) -> Optional[float]:
    """Return the run time in seconds, or None to run until interrupted.

    ``repeat`` counts full loops (0 = until interrupted); ``duration`` caps
    the run in seconds.  When both are given the shorter one wins.
    """
    if repeat < 0:
        raise ValueError("repeat must be >= 0")
    if duration is not None and duration <= 0:
        raise ValueError("duration must be > 0")
    limits: List[float] = []
    if repeat > 0:
        limits.append(repeat * period)
    if duration is not None:
        limits.append(duration)
    return min(limits) if limits else None


def iter_effect(effect: EffectFn, interval: float, total_time: float) -> Iterator[Tuple[int, float, RGB]]:
    """Yield ``(index, seconds, rgb)`` for a finite run of ``total_time``.

    Tick 0 is at t=0; ticks stop before ``total_time`` so one full loop of
    ``period`` seconds yields exactly ``period / interval`` frames.
    """
    if total_time <= 0:
        return
    interval = clamp_interval(interval)
    count = int(math.ceil(total_time / interval - 1e-9))
    for i in range(count):
        t = i * interval
        yield i, t, effect(t)