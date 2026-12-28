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
import struct
import zlib
from pathlib import Path

from . import SmoothError, __version__, tweaks
from .bundle import Bundle


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _write(path, data):
    tmp = path.with_name(path.name + ".fm27smooth")
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _entry(raw):
    """What the catalog stores for a bundle: checksum of its content, then its size."""
    return struct.pack("<II", zlib.crc32(Bundle(raw).data), len(raw))


class Store:
    def __init__(self, game, folder):
        self.game, self.folder = Path(game), Path(folder)
        self.state_path = self.folder / "state.json"
        try:
            self.state = json.loads(self.state_path.read_text("utf8"))
        except FileNotFoundError:
            self.state = {"files": {}, "settings": {}}
        except ValueError as e:
            raise SmoothError("The backup record is damaged: %s" % self.state_path) from e

    # state: files -> {path: {original, known, entries}}; `known` lists the checksums this tool may meet
    def _save(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        _write(self.state_path, json.dumps(self.state, indent=1).encode())

    def _backup(self, path):
        return self.folder / "originals" / path.replace("/", "__")

    def _read(self, path):
        try:
            return (self.game / path).read_bytes()
        except FileNotFoundError as e:
            raise SmoothError("Game file not found: %s" % path) from e

    def status(self):
        """'original', 'installed' or 'changed' (updated by Steam or by another tool)."""
        found = set()
        for path, f in self.state["files"].items():
            sha = _sha(self._read(path))
            found.add("original" if sha == f["original"] else "installed" if sha == f["known"][-1] else "changed")
        if not found or found == {"original"}:
            return "original"
        return "changed" if "changed" in found or not self.state["settings"] else "installed"

    def _forget_if_updated(self):
        """After a game update or a Steam check, start again from the new originals."""
        files = self.state["files"]
        unknown = [p for p, f in files.items() if _sha(self._read(p)) not in (f["original"], *f["known"])]
        if not unknown:
            return
        try:
            for path in files:
                raw = self._read(path)
                tweaks.apply(path, raw, {})
                self._check_catalog(path, raw)
        except SmoothError as e:
            raise SmoothError("The game files changed since the last install (game update or another mod).\n"
                              "In Steam: right-click the game > Properties > Installed Files > "
                              "Verify integrity of game files. Then install again.") from e
        self.state = {"files": {}, "settings": {}}

    def _check_catalog(self, path, raw):
        if path.endswith(".bundle") and self._read(tweaks.CATALOG).count(_entry(raw)) != 1:
            raise SmoothError("The game catalog does not match %s." % path.split("/")[-1])

    def _original(self, path):
        f = self.state["files"].get(path)
        if f:
            raw = self._backup(path).read_bytes() if self._backup(path).exists() else b""
            if _sha(raw) != f["original"]:
                raise SmoothError("The backup of %s is missing or damaged. Verify the game files in Steam." % path)
            return raw
        raw = self._read(path)
        tweaks.apply(path, raw, {})  # refuses a file that is not original
        self._check_catalog(path, raw)
        return raw

    def install(self, values, log=lambda text: None):
        values = tweaks.parse(values)
        self._forget_if_updated()
        wanted = tweaks.files_for(values)
        new = {}
        for path in wanted:
            log("Preparing %s" % path.split("/")[-1])
            raw = self._original(path)
            changed = tweaks.apply(path, raw, {k: v for k, v in values.items() if tweaks.OPTIONS[k].path == path})
            if path not in self.state["files"]:
                backup = self._backup(path)
                backup.parent.mkdir(parents=True, exist_ok=True)
                _write(backup, raw)
                if backup.read_bytes() != raw:
                    raise SmoothError("The backup could not be written.")
                self.state["files"][path] = {"original": _sha(raw), "known": [],
                                             "entries": [_entry(raw).hex()] if path.endswith(".bundle") else []}
            new[path] = changed
        for path in self.state["files"]:
            if path not in new:
                new[path] = self._original(path)
        self._commit(new, values)

    def uninstall(self):
        self._forget_if_updated()
        self._commit({path: self._original(path) for path in self.state["files"]}, {})

    def _commit(self, new, values):
        catalog = self._read(tweaks.CATALOG)
        patched = catalog
        for path, raw in new.items():
            f = self.state["files"][path]
            sha = _sha(raw)
            f["known"] = [s for s in f["known"] if s != sha] + [sha]
            if path.endswith(".bundle"):
                entry = _entry(raw).hex()
                if entry not in f["entries"]:
                    f["entries"].append(entry)
                hits = [bytes.fromhex(e) for e in f["entries"] if patched.count(bytes.fromhex(e))]
                if len(hits) != 1 or patched.count(hits[0]) != 1:
                    raise SmoothError("The game catalog does not match. Verify the game files in Steam.")
                patched = patched.replace(hits[0], bytes.fromhex(entry))
        self.state.update(settings=values, version=__version__)
        self._save()  # before the game files, so that a crash can always be undone
        before = {}
        try:
            for path, raw in [*new.items(), (tweaks.CATALOG, patched)]:
                current = self._read(path)
                if current != raw:
                    _write(self.game / path, raw)
                    before[path] = current
        except BaseException as e:
            try:
                for path, raw in before.items():
                    _write(self.game / path, raw)
            except OSError:
                raise SmoothError("The install stopped half-way. Close the game, then use: uninstall") from e
            if isinstance(e, PermissionError):
                raise SmoothError("Windows refused to write in the game folder. Close the game and Steam, "
                                  "then try again as administrator.") from e
            if isinstance(e, OSError):
                raise SmoothError("The game files could not be written (%s). Nothing was changed." % e) from e
            raise
