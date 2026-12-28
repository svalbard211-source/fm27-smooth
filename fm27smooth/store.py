"""Install and uninstall, with a copy of every original file.

Rules:
- every install starts again from the originals, never from modified files;
- nothing is written unless every file is known (original, or written by this tool);
- if a write fails, everything goes back to how it was.

The game's catalog holds a checksum for each bundle. It is not backed up but patched
both ways, entry by entry, so changes made there by other mods are kept.
"""
import hashlib
import json
import os
import shutil
import struct
import zlib
from pathlib import Path

from . import SmoothError, __version__, tweaks
from .bundle import read_bundle
from .game import CATALOG


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _write(path, data):
    """Replace a file in one go: it is never left half-written."""
    tmp = path.with_name(path.name + ".fm27smooth")
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if path.exists():
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _entry(raw):
    """What the catalog stores for a bundle: checksum of its content, then its size."""
    return struct.pack("<II", zlib.crc32(read_bundle(raw).data), len(raw))


class Store:
    """The link between a game and the backup of its original files."""

    def __init__(self, game, folder=None):
        self.game, self.folder = game, Path(folder or game.backup_folder())
        self.state_path = self.folder / "state.json"
        try:
            self.state = json.loads(self.state_path.read_text("utf8"))
        except FileNotFoundError:
            self.state = {"files": {}, "settings": {}}
        except ValueError as e:
            raise SmoothError("The backup record is damaged: %s" % self.state_path) from e

    def save(self, **notes):
        """Write the record. For each game file it holds the checksum of the original, the
        checksums this tool may meet (`known`) and the matching catalog entries (`entries`)."""
        self.state.update(notes)
        self.folder.mkdir(parents=True, exist_ok=True)
        _write(self.state_path, json.dumps(self.state, indent=1).encode())

    def _backup(self, name):
        return self.folder / "originals" / name

    def status(self):
        """'original', 'installed' or 'changed' (updated by Steam or by another tool)."""
        found = set()
        for name, f in self.state["files"].items():
            sha = _sha(self.game.read(name))
            if name in tweaks.OPTIONAL and sha not in (f["original"], *f["known"]):
                continue
            found.add("original" if sha == f["original"] else "installed" if sha == f["known"][-1] else "changed")
        if not found or found == {"original"}:
            return "original"
        return "changed" if "changed" in found or not self.state["settings"] else "installed"

    def _forget_if_updated(self):
        """After a game update or a Steam check, start again from the new originals."""
        files = self.state["files"]
        for name in tweaks.OPTIONAL:
            if name in files and _sha(self.game.read(name)) not in (files[name]["original"], *files[name]["known"]):
                del files[name]  # it now belongs to another mod
        unknown = [p for p, f in files.items() if _sha(self.game.read(p)) not in (f["original"], *f["known"])]
        if not unknown:
            return
        try:
            for name in files:
                raw = self.game.read(name)
                tweaks.apply(name, raw, {})
                self._check_catalog(name, raw)
        except SmoothError as e:
            raise SmoothError("The game files changed since the last install (game update or another mod).\n"
                              "With Steam: right-click the game > Properties > Installed Files > "
                              "Verify integrity of game files. Then turn it on again.") from e
        self.state.update(files={}, settings={})

    def _check_catalog(self, name, raw):
        if name.endswith(".bundle") and self.game.read(CATALOG).count(_entry(raw)) != 1:
            raise SmoothError("The game catalog does not match %s." % name)

    def _original(self, name):
        f = self.state["files"].get(name)
        if f:
            raw = self._backup(name).read_bytes() if self._backup(name).exists() else b""
            if _sha(raw) != f["original"]:
                raise SmoothError("The backup of %s is missing or damaged. Verify the game files in Steam." % name)
            return raw
        raw = self.game.read(name)
        self._check_catalog(name, raw)
        return raw

    def _keep_original(self, name, raw):
        backup = self._backup(name)
        backup.parent.mkdir(parents=True, exist_ok=True)
        _write(backup, raw)
        if backup.read_bytes() != raw:
            raise SmoothError("The backup could not be written.")
        self.state["files"][name] = {"original": _sha(raw), "known": [],
                                     "entries": [_entry(raw).hex()] if name.endswith(".bundle") else []}

    def install(self, values, log=lambda text: None):
        values = tweaks.parse(values)
        self._forget_if_updated()
        new = {}
        for name in tweaks.files_for(values):
            wanted = {k: v for k, v in values.items() if name in tweaks.OPTIONS[k].files}
            log("Preparing %s" % name)
            try:
                raw = self._original(name)
                # refuses a file that is not original
                new[name] = tweaks.apply(name, raw, wanted)
            except SmoothError:
                if name not in tweaks.OPTIONAL:
                    raise
                log("Left as it is: %s" % name)
                continue
            if name not in self.state["files"]:
                self._keep_original(name, raw)
        for name in self.state["files"]:  # changed by an earlier install, not by this one
            if name not in new:
                new[name] = self._original(name)
        self._replace(new, values)

    def uninstall(self):
        self._forget_if_updated()
        self._replace({name: self._original(name) for name in self.state["files"]}, {})

    def _replace(self, new, values):
        """Put `new` files in the game, all of them or none."""
        catalog = self.game.read(CATALOG)
        for name, raw in new.items():
            known = self.state["files"][name]["known"]
            sha = _sha(raw)
            if sha in known:
                known.remove(sha)
            known.append(sha)  # the last one is what the game holds now
            if name.endswith(".bundle"):
                catalog = self._patch_catalog(catalog, name, raw)
        self.save(settings=values, version=__version__)  # first, so that a crash can always be undone
        self._write_all({**new, CATALOG: catalog})

    def _patch_catalog(self, catalog, name, raw):
        entries, entry = self.state["files"][name]["entries"], _entry(raw)
        if entry.hex() not in entries:
            entries.append(entry.hex())
        present = [e for e in map(bytes.fromhex, entries) if e in catalog]
        if len(present) != 1 or catalog.count(present[0]) != 1:
            raise SmoothError("The game catalog does not match. Verify the game files in Steam.")
        return catalog.replace(present[0], entry)

    def _write_all(self, files):
        before = {}
        try:
            for name, raw in files.items():
                current = self.game.read(name)
                if current != raw:
                    _write(self.game.path(name), raw)
                    entry = self.state["files"].get(name)
                    before[name] = None if entry and _sha(current) == entry["original"] else current
        except BaseException as e:
            try:
                for name, raw in before.items():
                    _write(self.game.path(name), self._backup(name).read_bytes() if raw is None else raw)
            except OSError:
                raise SmoothError("The install stopped half-way. Close the game, then turn it off") from e
            if isinstance(e, OSError):
                raise SmoothError("The game files could not be written, so nothing was changed.\n"
                                  "Close the game and try again. (%s)" % e) from e
            raise
