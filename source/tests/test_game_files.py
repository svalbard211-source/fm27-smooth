"""Tests on a copy of the real game files. Skipped unless FM27_ORIGINALS points to a game folder
with original files. Game files belong to Sports Interactive: never add them to this repository."""
import os
import unittest

from fm27smooth import light
from fm27smooth.bundle import Bundle
from fm27smooth.game import Game
from fm27smooth.serialized import SerializedFile

SOURCE = os.environ.get("FM27_ORIGINALS")


@unittest.skipUnless(SOURCE, "FM27_ORIGINALS is not set")
class GameFiles(unittest.TestCase):
    def test_everything_is_made_and_reads_back(self):
        game, names = Game(SOURCE), set()
        for source, made in light.make(game):
            self.assertIsInstance(made, dict, "%s: %s" % (source, made))
            for file, data in made.items():
                if file == "crowd.txt":
                    self.assertGreater(len(data.splitlines()), 100)
                    continue
                bundle = Bundle(data)
                main = next(name for name in bundle.files() if not name.endswith(".resS"))
                self.assertNotIn(main, names)
                self.assertNotIn(main, Bundle(game.read(source)).files() if source.endswith(".bundle") else ())
                names.add(main)
                for obj in SerializedFile(bundle.data, 0).objects:
                    self.assertLessEqual(obj.offset + obj.size, len(bundle.data))
        self.assertEqual(len(names), 9)


if __name__ == "__main__":
    unittest.main()
