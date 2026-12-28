"""Tests without any game file: everything here is made up on the spot."""
import os
import random
import struct
import sys
import unittest
from unittest import mock
from pathlib import Path
from tempfile import TemporaryDirectory

from fm27smooth import SmoothError, mesh, store, tuning, tweaks, windows
from fm27smooth.bundle import Bundle, lz4_compress, lz4_decompress


def make_bundle(data, block=4096):
    blocks, table = [], b""
    for i in range(0, len(data), block):
        part = data[i:i + block]
        packed = lz4_compress(part)
        f = 3
        if len(packed) >= len(part):
            packed, f = part, 0
        blocks.append(packed)
        table += struct.pack(">IIH", len(part), len(packed), f)
    info = bytes(16) + struct.pack(">I", len(blocks)) + table
    info += struct.pack(">IQQI", 1, 0, len(data), 4) + b"CAB-test\0" + b"\0" * 64
    ci = lz4_compress(info)
    head = b"UnityFS\0" + struct.pack(">I", 8) + b"5.x.x\0" + b"6000.3\0"
    at = (len(head) + 20 + 15) & ~15
    table = ci + b"\0" * (-(at + len(ci)) % 16)
    body = b"".join(blocks)
    head += struct.pack(">QIII", at + len(table) + len(body), len(ci), len(info), 0x243)
    return head + b"\0" * (at - len(head)) + table + body


class Lz4(unittest.TestCase):
    def test_round_trip(self):
        r = random.Random(1)
        for data in (b"", b"a", b"abc" * 5000, bytes(r.randbytes(5000)), bytes(r.choices(b"abcd", k=70000)), bytes(100000)):
            self.assertEqual(lz4_decompress(lz4_compress(data)), data)


class Bundles(unittest.TestCase):
    def test_only_the_changed_block_moves(self):
        data = bytes(random.Random(2).choices(b"abcdef", k=20000))
        b = Bundle(make_bundle(data))
        self.assertEqual(b.data, data)
        self.assertEqual(b.files(), {"CAB-test": 0})
        new = bytearray(data)
        new[9000:9004] = b"\0\1\2\3"
        c = Bundle(b.rebuild(bytes(new)))
        self.assertEqual(c.data, bytes(new))
        self.assertEqual(c.blocks[0][1:], b.blocks[0][1:])

    def test_rejects_garbage(self):
        raw = make_bundle(b"abc" * 3000)
        for bad in (b"nope", raw[:-5], raw[:60] + b"\xff" * 20 + raw[80:]):
            with self.assertRaises(SmoothError):
                Bundle(bad)


class Mesh(unittest.TestCase):
    def test_simplify_keeps_vertices_and_extent(self):
        n = 12
        P = [(x / n, y / n, 0.0) for y in range(n + 1) for x in range(n + 1)]
        T = []
        for y in range(n):
            for x in range(n):
                a = y * (n + 1) + x
                T += [(a, a + 1, a + n + 1), (a + 1, a + n + 2, a + n + 1)]
        out = mesh.simplify(T, P.__getitem__, lambda i: P[i][:2], lambda i: {0: 1.0}, 60)
        self.assertLessEqual(len(out), 60)
        area = sum(mesh._cross(*(P[i] for i in t))[2] / 2 for t in out)
        self.assertAlmostEqual(area, 1, places=5)


class Values(unittest.TestCase):
    def test_profiles_are_valid(self):
        for name, values in tuning.PROFILES.items():
            self.assertTrue(tweaks.parse(values), name)

    def test_refuses_bad_values(self):
        for bad in ({"nope": 1}, {"msaa": 3}, {"model_detail": 9}, {"msaa": "x"}, {"grass_distance": "nan"}):
            with self.assertRaises(SmoothError):
                tweaks.parse(bad)

    def test_original_values_change_nothing(self):
        self.assertEqual(tweaks.parse(tweaks.ORIGINALS), {})


class Tuning(unittest.TestCase):
    def test_starting_point(self):
        for card, memory, w, h, expected in (
                ("AMD Radeon 780M Graphics", 8, 3840, 2160, ("fast", 0.5)),
                ("AMD Radeon(TM) Graphics", 0.5, 1920, 1080, ("fast", 1.0)),
                ("Intel(R) Iris(R) Xe Graphics", 1, 2560, 1440, ("fast", 0.75)),
                ("NVIDIA GeForce RTX 3060 Laptop GPU", 6, 2560, 1440, ("fast", 1.0)),
                ("NVIDIA GeForce RTX 4080", 16, 3840, 2160, ("quality", 1.0)),
                ("AMD Radeon RX 6800M", 12, 1920, 1080, ("quality", 1.0))):
            self.assertEqual(tuning.starting_point(card, memory, w, h), expected, card)

    def test_adjust_ends(self):
        for limit in (20, 60, 90, 400):
            state, seen = ("quality", 1.0), []
            for _ in range(40):
                p, s = state
                fps = limit * {"quality": 1, "fast": 2}[p] / (0.4 + 0.6 * s * s)
                new = tuning.adjust(p, s, fps, 144)
                if new == state:
                    break
                seen.append(state)
                state = new
            else:
                self.fail("never settles: %s" % seen[-4:])


class Windows(unittest.TestCase):
    def test_preference_name(self):
        self.assertEqual(windows.pref_name("CustomTier.RenderScale"), "CustomTier.RenderScale_h588417600")

    def test_steam_libraries(self):
        with TemporaryDirectory() as d:
            f = Path(d, "libraryfolders.vdf")
            f.write_text('"0" { "path"  "C:\\\\Steam" }\n"1" { "path" "D:\\\\Jeux vidéo" }', "utf8")
            self.assertEqual([str(p) for p in windows.steam_libraries(f)], ["C:\\Steam", "D:\\Jeux vidéo"])


@unittest.skipUnless(sys.platform == "win32" and os.environ.get("CI"), "only on a throwaway Windows machine")
class RealWindows(unittest.TestCase):
    def test_reads_the_pc(self):
        width, height, _ = windows.screen()
        self.assertTrue(200 < width < 20000 and 200 < height < 20000)
        self.assertTrue(windows.graphics_cards())
        self.assertFalse(windows.game_running())

    def test_render_scale(self):
        import ctypes
        import winreg
        with self.assertRaises(SmoothError):
            windows.render_scale()
        name = windows.pref_name("CustomTier.RenderScale")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, windows._PREFS) as k:
            ctypes.windll.advapi32.RegSetValueExW(ctypes.c_void_p(int(k)), name, 0, 4, struct.pack("<d", 0.5), 8)
        self.assertEqual(windows.render_scale(), 0.5)
        windows.render_scale(0.65)
        self.assertEqual(windows.render_scale(), 0.65)


class InstallAndUninstall(unittest.TestCase):
    """The real store with one fake game file: a bundle whose value at 5000 is 50.0."""

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.game, self.backup = Path(self.tmp.name, "game"), Path(self.tmp.name, "backup")
        for p in (tweaks.PITCH, tweaks.CATALOG):
            (self.game / p).parent.mkdir(parents=True, exist_ok=True)
        self.write_game(b"a")
        patch = mock.patch.object(tweaks, "_pitch", self.fake_pitch)
        patch.start()
        self.addCleanup(patch.stop)

    @staticmethod
    def fake_pitch(bundle, ed, v):
        ed.swap(5000, "<f", 50.0, v.get("grass_distance", 50.0), "grass_distance")

    def write_game(self, letter):
        data = bytearray(letter * 9000)
        struct.pack_into("<f", data, 5000, 50.0)
        raw = make_bundle(bytes(data))
        (self.game / tweaks.PITCH).write_bytes(raw)
        (self.game / tweaks.CATALOG).write_bytes(b"head" + store._entry(raw) + b"tail")

    def files(self):
        return {p: (self.game / p).read_bytes() for p in (tweaks.PITCH, tweaks.CATALOG)}

    def store(self):
        return store.Store(self.game, self.backup)

    def check(self, value):
        f = self.files()
        self.assertAlmostEqual(struct.unpack_from("<f", Bundle(f[tweaks.PITCH]).data, 5000)[0], value)
        self.assertEqual(f[tweaks.CATALOG].count(store._entry(f[tweaks.PITCH])), 1)

    def test_round_trip(self):
        before = self.files()
        self.store().install({"grass_distance": 20})
        self.check(20)
        self.assertEqual(self.store().status(), "installed")
        self.store().install({"grass_distance": 10})
        self.check(10)
        self.store().uninstall()
        self.assertEqual(self.files(), before)
        self.assertEqual(self.store().status(), "original")

    def test_game_update_is_detected(self):
        self.store().install({"grass_distance": 20})
        self.write_game(b"b")
        after_update = self.files()
        self.assertEqual(self.store().status(), "changed")
        self.store().uninstall()  # must not bring the old version back
        self.assertEqual(self.files(), after_update)
        self.store().install({"grass_distance": 20})
        self.check(20)
        self.store().uninstall()
        self.assertEqual(self.files(), after_update)

    def test_other_mod_is_left_alone(self):
        self.store().install({"grass_distance": 20})
        (self.game / tweaks.PITCH).write_bytes(b"other mod")
        before = self.files()
        for action in (lambda: self.store().install({"grass_distance": 10}), self.store().uninstall):
            with self.assertRaises(SmoothError):
                action()
        self.assertEqual(self.files(), before)

    def test_other_catalog_changes_are_kept(self):
        self.store().install({"grass_distance": 20})
        c = self.game / tweaks.CATALOG
        c.write_bytes(c.read_bytes() + b"other mod")
        self.store().uninstall()
        self.assertTrue(c.read_bytes().endswith(b"tailother mod"))
        self.check(50)

    def test_failed_write_changes_nothing(self):
        before, real = self.files(), store._write

        def broken(path, data):
            if path.name == "catalog.bin":
                raise OSError("disk full")
            real(path, data)
        with mock.patch.object(store, "_write", broken), self.assertRaises(SmoothError):
            self.store().install({"grass_distance": 20})
        self.assertEqual(self.files(), before)

    def test_crash_between_two_files(self):
        before = self.files()
        self.store().install({"grass_distance": 20})
        done = (self.game / tweaks.PITCH).read_bytes()
        (self.game / tweaks.CATALOG).write_bytes(before[tweaks.CATALOG])  # as if power was lost here
        self.assertEqual((self.game / tweaks.PITCH).read_bytes(), done)
        self.store().uninstall()
        self.assertEqual(self.files(), before)


if __name__ == "__main__":
    unittest.main()
