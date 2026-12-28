"""Tests without any game file: everything here is made up on the spot."""
import ast
import contextlib
import io
import json
import os
import plistlib
import random
import struct
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from fm27smooth import SmoothError, cli, game, mesh, shaders, store, system, tuning, tweaks
from fm27smooth.bundle import Bundle, lz4_compress, lz4_decompress
from fm27smooth.system import mac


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


def make_game(root, data="fm_Data", bundles="StandaloneWindows64"):
    (root / data / "StreamingAssets/aa" / bundles).mkdir(parents=True)
    (root / data / "globalgamemanagers").write_bytes(b"")


class Lz4(unittest.TestCase):
    def test_round_trip(self):
        r = random.Random(1)
        for data in (b"", b"a", b"abc" * 5000, bytes(100000), bytes(r.choices(b"abcd", k=70000)),
                     bytes(r.choices(range(256), k=5000))):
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


class Shaders(unittest.TestCase):
    def shader(self, *programs):
        """A Shader object with one compressed segment, and its fields as SerializedFile.read gives them."""
        packed = lz4_compress(b"xyz" + b"".join(programs))
        names = ("platforms.length", "platforms[0].data", "offsets[0].data.length", "offsets[0].data[0].data",
                 "compressedLengths[0].data[0].data", "compressedBlob.length")
        values = (1, 4, 1, 0, len(packed), len(packed))
        blob = packed + bytes(-len(packed) % 4)
        return struct.pack("<6I", *values) + blob + b"tail", {
            n: (100 + 4 * i, v) for i, (n, v) in enumerate(zip(names, values))}

    def test_only_listed_parts_change(self):
        first, second = (b"DXBC" + bytes([k]) * 16 + bytes(range(80)) for k in (1, 2))
        changes = {"programs": {"01" * 16: ["03" * 16, [6, 2], {"9": [7, 8]}]}}
        content, fields = self.shader(first, second)
        new = shaders.lighten(content, fields, 100, changes)
        size, = struct.unpack_from("<I", new, 20)
        self.assertEqual(struct.unpack_from("<I", new, 16)[0], size)
        self.assertTrue(new.endswith(b"tail"))
        data = lz4_decompress(new[24:24 + size])
        cut = bytearray(b"DXBC" + b"\3" * 16 + bytes(range(80)))
        struct.pack_into("<2I", cut, 24, 0x0100003A, 0x0100003A)
        struct.pack_into("<2I", cut, 36, 7, 8)
        self.assertEqual(data, b"xyz" + bytes(cut) + second)

    def test_unknown_shader_is_refused(self):
        content, fields = self.shader(b"DXBC" + bytes(100))
        with self.assertRaises(SmoothError):
            shaders.lighten(content, fields, 100, {"programs": {"01" * 16: ["03" * 16, [], {}]}})


class Values(unittest.TestCase):
    def test_profiles_are_valid(self):
        for name in tuning.ORDER:
            for on_mac in (False, True):
                values = tweaks.parse(tuning.settings(name, on_mac))
                self.assertTrue(values, name)
                if on_mac:
                    self.assertFalse([f for f in tweaks.files_for(values) if f.startswith("shaders")])

    def test_shader_list(self):
        for name in (*tweaks.SHADERS, tweaks.LAST_SHADER):
            changes = shaders.changes_for(name)
            self.assertTrue(changes.get("programs") or changes.get("words"), name)
            for checksum, (new, cuts, _) in changes.get("programs", {}).items():
                self.assertEqual((len(checksum), len(new), len(cuts) % 2), (32, 32, 0))

    def test_refuses_bad_values(self):
        for bad in ({"nope": 1}, {"msaa": 3}, {"model_detail": 9}, {"msaa": "x"}, {"grass_distance": "nan"}):
            with self.assertRaises(SmoothError):
                tweaks.parse(bad)

    def test_original_values_change_nothing(self):
        self.assertEqual(tweaks.parse(tweaks.ORIGINALS), {})


class Note(unittest.TestCase):
    def test_same_room_in_the_file(self):
        def stored(text, source):
            return struct.pack("<I", len(text)) + text + bytes(-len(text) % 4) + struct.pack("<i", source)

        data = b"abcd" + stored(tweaks._NOTE_BEFORE, 2) + b"efgh"
        raw = make_bundle(data)
        self.assertEqual(tweaks.apply(tweaks.INTERFACE, raw, {}), raw)
        self.assertEqual(Bundle(tweaks.apply(tweaks.INTERFACE, raw, {"note": 1})).data,
                         b"abcd" + stored(tweaks._NOTE, 0) + b"efgh")
        with self.assertRaises(SmoothError):  # changed by another mod
            tweaks.apply(tweaks.INTERFACE, make_bundle(b"abcd" * 50), {"note": 1})


class Tuning(unittest.TestCase):
    def test_speed_of_a_card(self):
        for card, memory, expected in (
                ("AMD Radeon 780M Graphics", 8, 1), ("AMD Radeon(TM) Graphics", 0.5, 0.45), ("Apple M2 Pro", 0, 2),
                ("Intel(R) Iris(R) Xe Graphics", 1, 0.5), ("NVIDIA GeForce RTX 4060", 8, 3.7),
                ("NVIDIA GeForce RTX 4060 Laptop GPU", 8, 3.7 * 0.75), ("AMD Radeon RX 6800M", 12, 5.5 * 0.75),
                ("Intel(R) Arc(TM) A750 Graphics", 8, 4.3), ("NVIDIA GeForce GTX 1660 SUPER", 6, 2),
                ("NVIDIA GeForce RTX 9999", 24, 5)):
            self.assertAlmostEqual(tuning.speed_of(card, memory), expected, msg=card)

    def test_as_measured_on_the_test_pc(self):
        self.assertEqual(tuning.choose(160, 1, 3840, 2160), ("fast", 0.5))

    def test_faster_card_gets_a_better_image(self):
        for size in ((3840, 2160), (2560, 1440), (1920, 1080)):
            rank = [tuning._choices(*size).index(tuning.choose(144, speed, *size)) for speed in (0.2, 1, 2, 4, 9, 40)]
            self.assertEqual(rank, sorted(rank, reverse=True))
            self.assertEqual(rank[-1], 0)


class FindTheGame(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_steam_libraries(self):
        f = self.folder / "libraryfolders.vdf"
        f.write_text('"0" { "path"  "C:\\\\Steam" }\n"1" { "path" "D:\\\\Jeux vidéo" }', "utf8")
        self.assertEqual(list(map(str, game.steam_libraries(f))), ["C:\\Steam", "D:\\Jeux vidéo"])

    def test_every_layout(self):
        for data, bundles in (("fm_Data", "StandaloneWindows64"), ("fm_Data", "StandaloneOSXUniversal"),
                              ("fm.app/Contents/Resources/Data", "StandaloneOSX")):
            root = self.folder / bundles
            make_game(root, data, bundles)
            found = game.Game(root)
            self.assertEqual(found.path("a.bundle"), root / data / "StreamingAssets/aa" / bundles / "a.bundle")
            self.assertEqual(found.path(game.CATALOG), root / data / "StreamingAssets/aa/catalog.bin")
            self.assertEqual(found.path("globalgamemanagers"), root / data / "globalgamemanagers")

    def test_steam_then_epic(self):
        make_game(self.folder / "epic game")
        self.folder.joinpath("bad.item").write_text("not json")
        self.folder.joinpath("fm.item").write_text(json.dumps(
            {"DisplayName": "Football Manager 27", "InstallLocation": str(self.folder / "epic game")}))
        with mock.patch.object(system, "steam_roots", lambda: [self.folder]), \
                mock.patch.object(system, "epic_manifests", lambda: self.folder):
            self.assertEqual(game.find().folder, self.folder / "epic game")
            make_game(self.folder / "steamapps/common/Football Manager 27")
            self.assertEqual(game.find().folder, self.folder / "steamapps/common/Football Manager 27")

    def test_not_found(self):
        with self.assertRaises(SmoothError):
            game.Game(self.folder)


class Mac(unittest.TestCase):
    """What a Mac answers, read on any computer."""
    DISPLAYS = [{"sppci_model": "Apple M2", "spdisplays_ndrvs": [
        {"_spdisplays_pixels": "3840 x 2160", "_spdisplays_resolution": "1920 x 1080 @ 60.00Hz"},
        {"_spdisplays_pixels": "3024 x 1964", "_spdisplays_resolution": "1512 x 982 @ 120.00Hz",
         "spdisplays_main": "spdisplays_yes"}]}]

    def test_reads_the_mac(self):
        self.assertEqual(mac.parse_card(self.DISPLAYS), ("Apple M2", 0))
        self.assertEqual(mac.parse_screen(self.DISPLAYS), (3024, 1964, 120))
        self.assertEqual(mac.parse_card([{"sppci_model": "AMD Radeon Pro 5500M", "spdisplays_vram": "8 GB"}]),
                         ("AMD Radeon Pro 5500M", 8))
        self.assertIsNone(mac.parse_screen([{}]))


@unittest.skipUnless(os.environ.get("CI") and sys.platform in ("win32", "darwin"), "only on a throwaway machine")
class ThisComputer(unittest.TestCase):
    def test_reads_the_computer(self):
        if sys.platform == "darwin" and not mac._displays():
            self.skipTest("this virtual Mac has no graphics chip")
        self.assertTrue(system.graphics_card()[0])
        self.assertFalse(system.game_running())
        if sys.platform == "win32":
            width, height, _ = system.screen()
            self.assertTrue(200 < width < 20000 and 200 < height < 20000)

    @unittest.skipUnless(sys.platform == "win32", "Windows")
    def test_scale_on_windows(self):
        import ctypes
        import winreg

        from fm27smooth.system import windows
        self.assertIsNone(system.preference(None, system.SCALE))
        name = windows._stored_name(system.SCALE)
        self.assertEqual(name, "CustomTier.RenderScale_h588417600")  # as seen in the registry of a real PC
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, windows.PREFERENCES) as k:
            ctypes.windll.advapi32.RegSetValueExW(ctypes.c_void_p(int(k)), name, 0, 4, struct.pack("<d", 0.5), 8)
            winreg.SetValueEx(k, windows._stored_name(system.FRAME_RATE), 0, winreg.REG_DWORD, 60)
        self.assertEqual(system.preference(None, system.SCALE), 0.5)
        system.set_preference(None, system.SCALE, 0.65)
        system.set_preference(None, system.FRAME_RATE, 240)
        self.assertEqual(system.preference(None, system.SCALE), 0.65)
        self.assertEqual(system.preference(None, system.FRAME_RATE), 240)
        system.set_preference(None, system.FRAME_RATE, None)
        self.assertIsNone(system.preference(None, system.FRAME_RATE))
        self.assertEqual([windows._stored_name(n) for n in system.CUSTOM],
                         ["CurrentQualityTierSave_h3058354026", "UnityGraphicsQuality_h1669003810",
                          "CustomTier.MSAAQuality_h2824330817"])
        self.assertEqual([windows._stored_name(n) for n in (*system.SIZE, system.USE_NATIVE)],
                         ["Screenmanager Resolution Width_h182942802", "Screenmanager Resolution Height_h2627697771",
                          "Screenmanager Resolution Use Native_h1405027254"])

    @unittest.skipUnless(sys.platform == "darwin", "Mac")
    def test_scale_on_mac(self):
        with TemporaryDirectory() as folder:
            root, domain = Path(folder), "com.example.fm27smooth.test"
            make_game(root, "fm.app/Contents/Resources/Data", "StandaloneOSX")
            (root / "fm.app/Contents/Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": domain}))
            self.assertIsNone(system.preference(game.Game(root), system.SCALE))
            subprocess.run(["defaults", "write", domain, system.SCALE, "-float", "0.5"], check=True)
            self.addCleanup(subprocess.run, ["defaults", "delete", domain])
            subprocess.run(["defaults", "write", domain, system.FRAME_RATE, "-int", "60"], check=True)
            for name, before, after in ((system.SCALE, 0.5, 0.65), (system.FRAME_RATE, 60, 240)):
                self.assertEqual(system.preference(game.Game(root), name), before)
                system.set_preference(game.Game(root), name, after)
                self.assertAlmostEqual(system.preference(game.Game(root), name), after)
                system.set_preference(game.Game(root), name, None)
                self.assertIsNone(system.preference(game.Game(root), name))


class InstallAndUninstall(unittest.TestCase):
    """The real store with one fake game file: a bundle whose value at 5000 is 50.0."""

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root, self.backup = Path(folder.name, "game"), Path(folder.name, "backup")
        make_game(root)
        self.game = game.Game(root)
        self.pitch, self.catalog = self.game.path(tweaks.PITCH), self.game.path(game.CATALOG)
        self.write_game(b"a")
        self.replace(tweaks, "_EDITS", {tweaks.PITCH: lambda bundle, ed, v: ed.swap(
            5000, "<f", 50.0, v.get("grass_distance", 50.0), "grass_distance")})

    def replace(self, target, name, value):
        patch = mock.patch.object(target, name, value)
        patch.start()
        self.addCleanup(patch.stop)

    def write_game(self, letter):
        data = bytearray(letter * 9000)
        struct.pack_into("<f", data, 5000, 50.0)
        raw = make_bundle(bytes(data))
        self.pitch.write_bytes(raw)
        self.catalog.write_bytes(b"head" + store._entry(raw) + b"tail")

    def files(self):
        return self.pitch.read_bytes(), self.catalog.read_bytes()

    def store(self):
        return store.Store(self.game, self.backup)

    def check(self, value):
        pitch, catalog = self.files()
        self.assertAlmostEqual(struct.unpack_from("<f", Bundle(pitch).data, 5000)[0], value)
        self.assertEqual(catalog.count(store._entry(pitch)), 1)

    def test_on_and_off(self):
        before, saved = self.files(), {"CurrentQualityTierSave": 0, system.FRAME_RATE: 60}
        preferences = dict(saved)

        def set_preference(game, name, value):
            preferences[name] = value
            if value is None:
                del preferences[name]
        self.replace(system, "preference", lambda game, name: preferences.get(name))
        self.replace(system, "set_preference", set_preference)
        self.replace(system, "game_running", lambda: False)
        self.replace(system, "graphics_card", lambda: ("AMD Radeon 780M Graphics", 8))
        self.replace(system, "screen", lambda: (3840, 2160, 160))
        self.replace(tuning, "PROFILES", {"fast": {"grass_distance": 5}})
        self.replace(cli, "_speaks_french", lambda: False)

        def run(command):
            text = io.StringIO()
            with contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
                code = cli.main(["--game", str(self.game.folder), "--backup", str(self.backup), command])
            return code, text.getvalue()
        self.assertEqual(run("off")[0], 0)  # nothing to undo
        self.assertEqual(run("on")[0], 0)
        self.check(5)
        self.assertEqual(preferences, {**system.CUSTOM, system.SCALE: 0.5, system.FRAME_RATE: 240})
        preferences[system.FRAME_RATE] = -1  # changed in the game
        self.assertEqual(run("on")[0], 0)
        self.assertEqual(preferences[system.FRAME_RATE], -1)
        with mock.patch.object(system, "game_running", lambda: True):
            self.assertIn("is open", run("off")[1])
        self.assertEqual(run("off")[0], 0)
        self.assertEqual((self.files(), preferences), (before, saved))

    def test_size_chosen_in_the_game(self):
        for native, width, height, expected in ((0, 1920, 1080, (1920, 1080)), (1, 1920, 1080, (3840, 2160)),
                                                (None, None, None, (3840, 2160)), (0, 5120, 2880, (3840, 2160))):
            values = dict(zip((system.USE_NATIVE, *system.SIZE), (native, width, height)))
            with mock.patch.object(system, "preference", lambda game, name, values=values: values[name]):
                self.assertEqual(tuple(cli._image_size(self.store(), 3840, 2160)), expected)

    def test_choices_on_the_command_line(self):
        self.replace(system, "preference", lambda game, name: 0.8)
        self.replace(system, "set_preference", lambda game, name, value: None)
        self.replace(system, "game_running", lambda: False)
        self.replace(system, "screen", lambda: (3840, 2160, 160))

        def run(*words):
            with mock.patch("sys.stdout"), mock.patch("sys.stderr"):
                return cli.main(["--game", str(self.game.folder), "--backup", str(self.backup), *words])
        self.replace(tuning, "PROFILES", {"quality": {"grass_distance": 20}, "fast": {"grass_distance": 5}})
        self.assertEqual(run("on", "--profile", "fast", "--scale", "0.5", "--set", "grass_distance=99"), 1)
        self.assertEqual(run("on", "--profile", "quality", "--scale", "0.5", "--set", "grass_distance=30"), 0)
        self.check(30)
        self.assertEqual(run("status"), 0)
        self.assertEqual(run("off"), 0)
        self.check(50)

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
        self.pitch.write_bytes(b"other mod")
        before = self.files()
        for action in (lambda: self.store().install({"grass_distance": 10}), self.store().uninstall):
            with self.assertRaises(SmoothError):
                action()
        self.assertEqual(self.files(), before)

    def test_other_catalog_changes_are_kept(self):
        self.store().install({"grass_distance": 20})
        c = self.catalog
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
        self.catalog.write_bytes(before[1])  # as if power was lost here
        self.store().uninstall()
        self.assertEqual(self.files(), before)


class Promises(unittest.TestCase):
    def test_no_network_module_is_imported(self):
        network = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "asyncio", "requests", "webbrowser"}
        for path in (Path(__file__).parent.parent / "fm27smooth").rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text("utf8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                    [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                self.assertFalse(network & {n.split(".")[0] for n in names}, path)


if __name__ == "__main__":
    unittest.main()
