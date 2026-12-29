"""macOS: preferences, graphics chip and screen."""
import json
import plistlib
import re
import subprocess
from pathlib import Path

from .. import SmoothError

_SUPPORT = Path.home() / "Library" / "Application Support"


def app_data():
    return _SUPPORT


def steam_roots():
    return [_SUPPORT / "Steam"]


def epic_manifests():
    return _SUPPORT / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"


def _output(*command):
    try:
        return subprocess.run(command, capture_output=True, check=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        raise SmoothError("This Mac could not be read (%s)." % command[0]) from e


def game_running():
    return subprocess.run(["pgrep", "-x", "fm"], capture_output=True).returncode == 0


def _displays():
    return json.loads(_output("system_profiler", "SPDisplaysDataType", "-json"))["SPDisplaysDataType"]


def graphics_card():
    card = parse_card(_displays())
    if not card:
        raise SmoothError("No graphics chip found. Choose a profile yourself: run.py on --profile fast")
    return card


def parse_card(displays):
    """Apple chips share the memory of the Mac, so they report no dedicated memory."""
    cards = []
    for d in displays:
        size = re.match(r"(\d+) (GB|MB)", d.get("spdisplays_vram", ""))
        memory = int(size[1]) / (1 if size[2] == "GB" else 1024) if size else 0
        cards.append((d.get("sppci_model", "unknown"), memory))
    return max(cards, key=lambda card: card[1]) if cards else None


def screen():
    found = parse_screen(_displays())
    if not found:
        raise SmoothError("The screen could not be read.")
    return found


def fastest_rate():
    return 0  # macOS does not list the other rates of the screen


def parse_screen(displays):
    screens = [s for d in displays for s in d.get("spdisplays_ndrvs", ())]
    screens.sort(key=lambda s: s.get("spdisplays_main") != "spdisplays_yes")  # main screen first
    for s in screens:
        pixels = re.search(r"(\d+) x (\d+)", s.get("_spdisplays_pixels", ""))
        if pixels:
            rate = re.search(r"@ ([\d.]+) ?Hz", s.get("_spdisplays_resolution", ""))
            return int(pixels[1]), int(pixels[2]), round(float(rate[1])) if rate else 60
    return None


def _domain(game):
    try:
        with open(game.folder / "fm.app" / "Contents" / "Info.plist", "rb") as f:
            return plistlib.load(f)["CFBundleIdentifier"]
    except (OSError, KeyError, plistlib.InvalidFileException) as e:
        raise SmoothError("The preferences of the game were not found.") from e


def preference(game, name):
    domain = _domain(game)
    found = subprocess.run(["defaults", "read-type", domain, name], capture_output=True, text=True).stdout
    number = {"Type is integer": int, "Type is float": float}.get(found.strip())
    return number(_output("defaults", "read", domain, name)) if number else None


def set_preference(game, name, value):
    if value is None:
        subprocess.run(["defaults", "delete", _domain(game), name], capture_output=True)
    else:
        _output("defaults", "write", _domain(game), name, "-float" if isinstance(value, float) else "-int", str(value))
