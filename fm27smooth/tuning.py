"""Choose the settings that give the frame rate a player wants, with the best image possible.

The first choice comes from a rough guess about the graphics card. After each match, the frame rate
seen by the player replaces the guess, and the choice is made again.
"""
import json
import math
import re
from pathlib import Path

PROFILES = json.loads((Path(__file__).parent / "profiles.json").read_text("utf8"))
ORDER = ("quality", "balanced", "fast")  # best image first

# Milliseconds per image on the test PC (Radeon 780M): a fixed part, then a part for each million pixels.
_COST = {"quality": (7.0, 6.0), "balanced": (4.7, 1.15), "fast": (4.1, 1.0)}
_INTEGRATED = re.compile(r"\b\d{3}M\b|Radeon(\(TM\))? Graphics|\bUHD\b|\bHD Graphics|\bIris\b|"
                         r"Arc(\(TM\))? Graphics|Arc.*\b\d{3}[VT]\b|^Apple", re.I)
_SHARP, _BLURRY = 3.6, 0.9  # million pixels: 1440p, and the least that still looks right
MIN_SCALE = 0.4
_CLOSE = 0.95  # 152 frames per second are good enough for a goal of 160

# On a Mac the shaders are different, so the settings that rely on the lighter ones are left out.
_WITHOUT_SHADERS = {"light_shaders": 0, "smooth_nearest": 0, "upscaling_filter": 1,
                    "player_shadows": 0, "floodlight_shadows": 0}


def settings(profile, mac=False):
    values = PROFILES[profile]
    return {**values, **_WITHOUT_SHADERS} if mac and "light_shaders" in values else values


def guess_speed(card, memory_gb):
    """Speed of a graphics card compared with the test PC. On purpose simple: a match corrects it."""
    if _INTEGRATED.search(card) or memory_gb < 3.5:
        return 1
    return 2.5 if memory_gb < 9 else 5


def _candidates(width, height):
    """Every (profile, 3D scale), best image first: effects are given up before sharpness, down to
    1440p; below that, only the lightest profile is used."""
    size = width * height / 1e6
    scales = [n / 20 for n in range(20, 0, -1)]
    scales = [s for s in scales if s == 1 or (s >= MIN_SCALE and s * s * size >= _BLURRY)]
    sharp = [s for s in scales if s == 1 or s * s * size >= _SHARP]
    return [(p, s) for p in ORDER for s in sharp] + [(ORDER[-1], s) for s in scales if s not in sharp]


def _fps(choice, width, height):
    """Frame rate expected on the test PC."""
    fixed, per_million = _COST[choice[0]]
    return 1000 / (fixed + per_million * choice[1] ** 2 * width * height / 1e6)


def speed_from(choice, fps, width, height):
    """Speed of this computer, from the frame rate seen with these settings."""
    return fps / _fps(choice, width, height)


def choose(goal, speed, width, height, seen=None):
    """(profile, 3D scale) for this goal. `seen` holds the frame rates measured: they always win
    over the estimate, so the search ends."""
    seen = seen or {}
    choices = _candidates(width, height)
    for c in choices:
        if seen[c] >= _CLOSE * goal if c in seen else speed * _fps(c, width, height) >= goal:
            return c
    if choices[-1] not in seen:
        return choices[-1]
    # Out of reach, often because of the processor: the best image among the fastest settings.
    best = max(seen[c] for c in choices if c in seen)
    return next(c for c in choices if seen.get(c, 0) >= _CLOSE * best)


def reached(goal, fps):
    return fps >= _CLOSE * goal


def is_number(text):
    try:
        return math.isfinite(float(text))
    except ValueError:
        return False
