"""Panel settings model: validation, defaults and profile state.

A panel profile holds everything the mouse exposes in SteelSeries Engine's
3.2.6 configuration screen: LED effect/colour/brightness, CPI and polling rate.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .. import effects
from ..colors import RGB, scale_rgb

EFFECTS = ("steady", "colorshift", "off")
BRIGHTNESS_FACTORS = {"low": 0.35, "medium": 0.65, "high": 1.0}
BRIGHTNESS_CHOICES = ("low", "medium", "high")
#: 4 presets from SteelSeries Engine's color_sequences database plus a custom one.
PRESETS = ("aurora", "ember", "ocean", "spectrum", "custom")
CUSTOM_PERIOD = 8.0

CPI_CHOICES = (400, 800, 1200, 1600)
POLLING_CHOICES = (125, 250, 500)

CUSTOM_COLOR_MIN = 2
CUSTOM_COLOR_MAX = 6

DEFAULT_STATE: Dict[str, Any] = {
    "effect": "steady",
    "color": [255, 0, 0],
    "brightness": "high",
    "preset": "aurora",
    "custom_colors": [[255, 0, 0], [255, 220, 0], [0, 200, 255]],
    "cpi": 1600,
    "polling": 500,
}

STATE_KEYS = set(DEFAULT_STATE)


class StateError(ValueError):
    """Invalid panel state."""


def _fail(message: str) -> None:
    raise StateError(message)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _color(value: Any, what: str) -> List[int]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        _fail(f"{what} must be a list of three integers 0..255")
    out: List[int] = []
    for channel in value:
        if not _is_int(channel) or not 0 <= channel <= 255:
            _fail(f"{what} channels must be integers between 0 and 255")
        out.append(int(channel))
    return out


def normalize_state(raw: Any) -> Dict[str, Any]:
    """Validate and return a clean copy of a profile state."""
    if not isinstance(raw, dict):
        _fail("state must be an object")
    unknown = set(raw) - STATE_KEYS
    if unknown:
        _fail("unknown state field(s): " + ", ".join(sorted(unknown)))

    merged = dict(DEFAULT_STATE)
    merged.update(raw)

    effect = merged["effect"]
    if effect not in EFFECTS:
        _fail(f"effect must be one of {', '.join(EFFECTS)}")

    color = _color(merged["color"], "color")

    brightness = merged["brightness"]
    if brightness not in BRIGHTNESS_FACTORS:
        _fail(f"brightness must be one of {', '.join(BRIGHTNESS_CHOICES)}")

    preset = merged["preset"]
    if preset not in PRESETS:
        _fail(f"preset must be one of {', '.join(PRESETS)}")

    raw_custom = merged["custom_colors"]
    if not isinstance(raw_custom, (list, tuple)) or not CUSTOM_COLOR_MIN <= len(raw_custom) <= CUSTOM_COLOR_MAX:
        _fail(f"custom_colors must contain {CUSTOM_COLOR_MIN}..{CUSTOM_COLOR_MAX} colors")
    custom_colors = [_color(c, f"custom_colors[{i}]") for i, c in enumerate(raw_custom)]

    cpi = merged["cpi"]
    if not _is_int(cpi) or cpi not in CPI_CHOICES:
        _fail(f"cpi must be one of {', '.join(str(c) for c in CPI_CHOICES)}")

    polling = merged["polling"]
    if not _is_int(polling) or polling not in POLLING_CHOICES:
        _fail(f"polling must be one of {', '.join(str(p) for p in POLLING_CHOICES)}")

    return {
        "effect": effect,
        "color": color,
        "brightness": brightness,
        "preset": preset,
        "custom_colors": custom_colors,
        "cpi": int(cpi),
        "polling": int(polling),
    }


def brightness_factor(state: Dict[str, Any]) -> float:
    return BRIGHTNESS_FACTORS[state["brightness"]]


def scaled(color: RGB, state: Dict[str, Any]) -> RGB:
    return scale_rgb(color, brightness_factor(state))


def preset_stops(state: Dict[str, Any]) -> List[RGB]:
    if state["preset"] == "custom":
        return [tuple(c) for c in state["custom_colors"]]  # type: ignore[misc]
    return list(effects.PRESETS[state["preset"]]["stops"])


def preset_period(state: Dict[str, Any]) -> float:
    if state["preset"] == "custom":
        return CUSTOM_PERIOD
    return float(effects.PRESETS[state["preset"]]["period"])


def preset_summaries() -> List[Dict[str, Any]]:
    """Presets as shown in the panel dialog (gradient stops for previews)."""
    out = []
    for name in PRESETS:
        if name == "custom":
            out.append({
                "name": "custom",
                "label": "Custom",
                "summary": "your own colour stops",
                "period": CUSTOM_PERIOD,
                "stops": [tuple(c) for c in DEFAULT_STATE["custom_colors"]],
            })
        else:
            preset = effects.PRESETS[name]
            out.append({
                "name": name,
                "label": name.capitalize(),
                "summary": preset["summary"],
                "period": float(preset["period"]),
                "stops": [tuple(c) for c in preset["stops"]],
            })
    return out


def lighting_signature(state: Dict[str, Any]) -> Tuple[Any, ...]:
    """Fields that require re-applying the lighting when they change."""
    return (
        state["effect"],
        tuple(state["color"]),
        state["brightness"],
        state["preset"],
        tuple(tuple(c) for c in state["custom_colors"]),
    )