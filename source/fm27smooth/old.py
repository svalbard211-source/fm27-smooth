"""Undo version 1.0, which changed files of the game and kept a copy of the originals."""
import hashlib
import json
import os
import shutil

from . import SmoothError
from . import windows as system
from .game import CATALOG


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def restore(game):
    """Put the originals back, then delete the copies. A file that the game has replaced since is left alone."""
    folder = game.backup_folder()
    try:
        state = json.loads((folder / "state.json").read_text("utf8"))
    except FileNotFoundError:
        return False
    except ValueError as e:
        raise SmoothError("The record of version 1.0 is damaged. Verify the game files in Steam, then delete %s."
                          % folder) from e
    catalog, new = game.read(CATALOG), {}
    for name, f in state["files"].items():
        now = _sha(game.read(name))
        if now != f["original"]:
            if now not in f["known"]:
                continue  # a newer one
            backup = folder / "originals" / name
            raw = backup.read_bytes() if backup.is_file() else b""
            if _sha(raw) != f["original"]:
                raise SmoothError("The original of %s is missing. With Steam: right-click the game > Properties > "
                                  "Installed Files > Verify integrity of game files." % name)
            new[name] = raw
        # the catalog holds the checksum of each bundle: the first entry is the original one
        for entry in f["entries"][1:]:
            catalog = catalog.replace(bytes.fromhex(entry), bytes.fromhex(f["entries"][0]))
    if catalog != game.read(CATALOG):
        new[CATALOG] = catalog
    for name, raw in new.items():  # if this stops half-way, opening Install again finishes it
        path = game.path(name)
        tmp = path.with_name(path.name + ".fm27smooth")
        tmp.write_bytes(raw)
        os.replace(tmp, path)
    for name, value in state.get("preferences", {}).items():
        system.set_preference(name, value)
    shutil.rmtree(folder)
    return True
