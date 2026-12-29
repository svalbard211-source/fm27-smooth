"""Find the game, and know where each of its files is, on Windows and on Mac."""
import hashlib
import json
import os
import re
from pathlib import Path

from . import SmoothError, system

NAME = "Football Manager 27"
CATALOG = "catalog.bin"

# Folder that holds the data files, seen from the folder that Steam or Epic installs.
_DATA = ("fm_Data", "fm.app/Contents/Resources/Data")
_BUNDLES = ("StandaloneWindows64", "StandaloneOSX", "StandaloneOSXUniversal")


class Game:
    """An installed game. Files are named without their folder: `path` finds them."""

    def __init__(self, folder):
        self.folder = Path(folder)
        for data in _DATA:
            self.data = self.folder / data
            self._assets = self.data / "StreamingAssets" / "aa"
            for bundles in _BUNDLES:
                self._bundles = self._assets / bundles
                if self._bundles.is_dir() and (self.data / "globalgamemanagers").is_file():
                    return
        raise SmoothError("This folder does not contain %s: %s" % (NAME, folder))

    def path(self, name):
        if name == CATALOG:
            return self._assets / name
        return (self._bundles if name.endswith(".bundle") else self.data) / name

    def read(self, name):
        try:
            return self.path(name).read_bytes()
        except FileNotFoundError as e:
            raise SmoothError("Game file not found: %s" % name) from e

    def backup_folder(self):
        key = hashlib.sha256(os.path.normcase(os.path.abspath(self.folder)).encode()).hexdigest()[:8]
        return system.app_data() / "FM27Smooth" / key


def find():
    """The installed game, from the lists kept by Steam, then by Epic Games."""
    for folder in (*_steam_folders(), *_epic_folders()):
        try:
            return Game(folder)
        except SmoothError:
            continue
    raise SmoothError('Game not found. Give its folder: --game "path to %s"' % NAME)


def _steam_folders():
    for root in system.steam_roots():
        for library in (root, *steam_libraries(root / "steamapps" / "libraryfolders.vdf")):
            yield library / "steamapps" / "common" / NAME


def steam_libraries(vdf):
    """Library folders listed in one of Steam's own files."""
    try:
        text = Path(vdf).read_text("utf8", "replace")
    except OSError:
        return []
    return [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', text)]


def _epic_folders():
    for item in sorted(system.epic_manifests().glob("*.item")):
        try:
            game = json.loads(item.read_text("utf8"))
            if NAME in game["DisplayName"]:
                yield Path(game["InstallLocation"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
