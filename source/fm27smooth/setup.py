"""Put the switch in the game folder, and take it away.

The switch is loaded by BepInEx, the usual loader for mods of Unity games. It comes with this download,
exactly as published. If the game already has it, that one is used and never touched.

No file of the game is changed. What is added is written down in `installed.json`, next to the switch.
"""
import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path

from . import SmoothError, __version__, light

LOADER = Path("BepInEx/core/BepInEx.Unity.IL2CPP.dll")
PLUGIN = Path("BepInEx/plugins/FM27Smooth")
SETTINGS = Path("BepInEx/config/fm27smooth.cfg")
RECORD = PLUGIN / "installed.json"
LOADER_SHA256 = "5b63d7d0e92a2448ccd13b738ff95ff1cc1026c6d718555d4df8e6c824953ac4"
_START = "winhttp.dll"  # the file that starts BepInEx with the game: written last, removed first
_LOADER_ITEMS = (_START, "doorstop_config.ini", ".doorstop_version", "changelog.txt", "dotnet", "BepInEx")
_NO_CONSOLE = "[Logging.Console]\n\nEnabled = false\n"  # otherwise a black window opens with the game


def _write(path, data):
    """Replace a file in one go: it is never left half-written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".new")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _remove(path):
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def _record(folder):
    try:
        return json.loads((folder / RECORD).read_text("utf8"))
    except (OSError, ValueError):
        return {}


def _add_loader(folder, archive):
    """True if BepInEx in this game comes from here."""
    ours = _record(folder).get("loader", False)
    if (folder / LOADER).is_file() and (folder / _START).is_file():
        return ours
    others = [name for name in (_START, "doorstop_config.ini", "BepInEx/core") if (folder / name).exists()]
    if others and not ours:
        raise SmoothError("Another mod loader is in the game folder (%s). Remove it first." % ", ".join(others))
    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != LOADER_SHA256:
        raise SmoothError("The download is damaged. Download FM27 Smooth again.")
    _save_record(folder, loader=True)  # first, so that an install that stops half-way can be removed
    with zipfile.ZipFile(archive) as z:
        files = [name for name in z.namelist() if not name.endswith("/")]
        for name in sorted(files, key=lambda name: name == _START):
            if name.split("/")[0] not in _LOADER_ITEMS or ".." in name:
                raise SmoothError("The download is damaged. Download FM27 Smooth again.")
            _write(folder / name, z.read(name))
    settings = folder / "BepInEx/config/BepInEx.cfg"
    if not settings.exists():
        _write(settings, _NO_CONSOLE.encode())
    return True


def _save_record(folder, **values):
    _write(folder / RECORD, json.dumps({"version": __version__, **values}, indent=1).encode())


def install(game, files, speed, log=lambda text: None):
    """`files`: folder with BepInEx.zip and FM27Smooth.dll. Returns the parts this game version does not allow."""
    folder = game.folder
    loader = _add_loader(folder, files / "BepInEx.zip")
    made_from, missing, kept = [], [], {"FM27Smooth.dll", RECORD.name, "made-from.txt"}
    for source, made in light.make(game, log):
        if isinstance(made, SmoothError):
            missing.append(source)
            continue
        size = game.path(source).stat().st_size
        for name, data in made.items():
            _write(folder / PLUGIN / name, data)
            kept.add(name)
            path = game.path(source).relative_to(folder).as_posix()
            made_from.append("%s\t%s\t%d" % (name, path, size))
    # The switch leaves out what was made from a file that the game has replaced since.
    _write(folder / PLUGIN / "made-from.txt", "\n".join(made_from).encode())
    _write(folder / PLUGIN / "FM27Smooth.dll", (files / "FM27Smooth.dll").read_bytes())
    for old in (folder / PLUGIN).iterdir():
        if old.name not in kept:
            _remove(old)
    _save_record(folder, loader=loader)
    _set_speed(folder, speed)
    return missing


def _set_speed(folder, speed):
    """Only this line is written: the player's other choices stay."""
    path = folder / SETTINGS
    line = "CardSpeed = %g" % speed
    try:
        lines = path.read_text("utf8").splitlines()
    except OSError:
        lines = ["[General]", ""]
    at = [i for i, text in enumerate(lines) if text.partition("=")[0].strip() == "CardSpeed"]
    if at:
        lines[at[0]] = line
    else:
        lines.append(line)
    _write(path, ("\n".join(lines) + "\n").encode())


def installed(game):
    return (game.folder / PLUGIN).is_dir()


def uninstall(game):
    """Returns the names of the other mods when BepInEx stays for them."""
    folder = game.folder
    ours = _record(folder).get("loader", False)
    others = sorted(p.name for name in ("plugins", "patchers") if (folder / "BepInEx" / name).is_dir()
                    for p in (folder / "BepInEx" / name).iterdir() if p != folder / PLUGIN)
    if ours and not others:
        _remove(folder / _START)
        for name in _LOADER_ITEMS:
            _remove(folder / name)
        return []
    _remove(folder / PLUGIN)
    _remove(folder / SETTINGS)
    return others
