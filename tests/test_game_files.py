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

SOURCE = os.environ.get("FM27_ORIGINALS")
PATHS = (tweaks.CATALOG, tweaks.SETTINGS, tweaks.GRAPHICS, tweaks.SCENE, tweaks.CROWD, tweaks.PITCH,
         tweaks.ASSETS, tweaks.MANAGERS)


@unittest.skipUnless(SOURCE, "FM27_ORIGINALS is not set")
class Game(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.game, self.backup = Path(self.tmp.name, "game"), Path(self.tmp.name, "backup")
        for p in PATHS:
            (self.game / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(SOURCE, p), self.game / p)

    def read(self, path):
        return (self.game / path).read_bytes()

    def round_trip(self, values):
        store.Store(self.game, self.backup).install(values)
        catalog = self.read(tweaks.CATALOG)
        for p in PATHS:
            if p.endswith(".bundle"):
                raw = self.read(p)
                self.assertEqual(catalog.count(struct.pack("<II", zlib.crc32(Bundle(raw).data), len(raw))), 1, p)
        for p in tweaks.files_for(tweaks.parse(values)):
            with self.assertRaises(SmoothError):  # a modified file is never taken for an original
                tweaks.apply(p, self.read(p), {})
        self.assertEqual(store.Store(self.game, self.backup).status(), "installed")
        store.Store(self.game, self.backup).uninstall()
        for p in PATHS:
            self.assertEqual(self.read(p), Path(SOURCE, p).read_bytes(), p)

    def test_quality(self):
        self.round_trip(tuning.PROFILES["quality"])

    def test_fast(self):
        self.round_trip(tuning.PROFILES["fast"])


if __name__ == "__main__":
    unittest.main()
