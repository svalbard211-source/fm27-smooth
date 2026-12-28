"""Tests on a copy of the real game files. Skipped unless FM27_ORIGINALS points to a game folder
with original files. Game files belong to Sports Interactive: never add them to this repository."""
import os
import shutil
import struct
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

from fm27smooth import SmoothError, store, tuning, tweaks
from fm27smooth.bundle import Bundle
from fm27smooth.game import CATALOG, Game

SOURCE = os.environ.get("FM27_ORIGINALS")
FILES = (CATALOG, *tweaks.files_for(tweaks.OPTIONS))


@unittest.skipUnless(SOURCE, "FM27_ORIGINALS is not set")
class GameFiles(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source, copy = Game(SOURCE), Path(folder.name, "game")
        for name in FILES:
            target = copy / self.source.path(name).relative_to(self.source.folder)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.source.path(name), target)
        self.game, self.backup = Game(copy), Path(folder.name, "backup")

    def store(self):
        return store.Store(self.game, self.backup)

    def round_trip(self, values):
        self.store().install(values)
        self.assertEqual(self.store().status(), "installed")
        for name in FILES:
            if name.endswith(".bundle"):
                raw = self.game.read(name)
                entry = struct.pack("<II", zlib.crc32(Bundle(raw).data), len(raw))
                self.assertEqual(self.game.read(CATALOG).count(entry), 1, name)
        for name in tweaks.files_for(tweaks.parse(values)):
            with self.assertRaises(SmoothError):  # a modified file is never taken for an original
                tweaks.apply(name, self.game.read(name), {})
        self.store().uninstall()
        for name in FILES:
            self.assertEqual(self.game.read(name), self.source.read(name), name)

    def test_quality(self):
        self.round_trip(tuning.PROFILES["quality"])

    def test_balanced(self):
        self.round_trip(tuning.PROFILES["balanced"])

    def test_fast(self):
        self.round_trip({**tuning.PROFILES["fast"], "note": 1})

    def test_interface_of_another_mod(self):
        path = self.game.path(tweaks.INTERFACE)
        path.write_bytes(b"another mod")
        self.store().install({"note": 1, "crowd_shadows": 0})
        self.assertEqual(self.store().status(), "installed")
        self.store().uninstall()
        self.assertEqual(path.read_bytes(), b"another mod")

    def test_fast_on_mac(self):
        self.round_trip(tuning.settings("fast", mac=True))


if __name__ == "__main__":
    unittest.main()
