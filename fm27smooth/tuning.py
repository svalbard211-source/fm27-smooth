"""Choose a profile and a 3D scale for a PC, then adjust them from the frame rate seen in a match."""
import json
import math
import re
from pathlib import Path

PROFILES = json.loads((Path(__file__).parent / "profiles.json").read_text("utf8"))
ORDER = ("quality", "fast")  # heaviest first
_INTEGRATED = re.compile(r"\b\d{3}M\b|Radeon(\(TM\))? Graphics|\bUHD\b|\bHD Graphics|\bIris\b|"
                         r"Arc(\(TM\))? Graphics|Arc.*\b\d{3}[VT]\b", re.I)
_MEGAPIXELS = {"small": 2.1, "middle": 3.7, "big": 8.3}  # 1080p, 1440p, 4K
MIN_SCALE = 0.4
# On a Mac the shaders are different, so the settings that rely on the lighter ones are left out.
_WITHOUT_SHADERS = {"light_shaders": 0, "smooth_nearest": 0, "upscaling_filter": 1,
                    "player_shadows": 0, "floodlight_shadows": 0}


def settings(profile, mac=False):
    values = PROFILES[profile]
    return {**values, **_WITHOUT_SHADERS} if mac and "light_shaders" in values else values


def _round(scale):
    return min(1.0, max(MIN_SCALE, round(scale * 20) / 20))


def starting_point(card, memory_gb, width, height):
    """A first guess, on purpose simple: `adjust` corrects it with a real measure."""
    if _INTEGRATED.search(card) or memory_gb < 3.5:
        size = "small"
    elif memory_gb < 9:
        size = "middle"
    else:
        size = "big"
    return "quality" if size == "big" else "fast", _round(math.sqrt(_MEGAPIXELS[size] * 1e6 / (width * height)))


def too_slow(fps, target):
    return fps < 0.92 * target


def adjust(profile, scale, fps, target):
    """Next (profile, scale) to try, or the same one when the frame rate is right.

    Going down: lighter profile first (it costs little sharpness), then a smaller 3D scale.
    Going up: the other way round.
    """
    i = ORDER.index(profile)
    ratio = fps / target
    if too_slow(fps, target):
        if i < len(ORDER) - 1:
            return ORDER[i + 1], scale
        # Part of the frame does not depend on the scale, so never jump further than 0.15.
        return profile, _round(max(scale - 0.15, scale * math.sqrt(ratio)))
    if ratio > 1.25:
        if scale < 1:
            return profile, _round(min(scale + 0.1, scale * math.sqrt(ratio)))
        if i > 0:
            return ORDER[i - 1], scale
    return profile, scale
