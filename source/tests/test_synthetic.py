"""Tests without any game file: everything here is made up on the spot."""
import ast
import contextlib
import hashlib
import io
import json
import os
import random
import struct
import sys
import unittest
import zipfile
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from fm27smooth import SmoothError, cards, cli, game, light, mesh, old, setup, shaders
from fm27smooth import windows as system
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


class Cards(unittest.TestCase):
    def test_speed_of_a_card(self):
        for card, memory, expected in (
                ("AMD Radeon 780M Graphics", 8, 1), ("AMD Radeon(TM) Graphics", 0.5, 0.45), ("unknown", 0, 1),
                ("Intel(R) Iris(R) Xe Graphics", 1, 0.5), ("NVIDIA GeForce RTX 4060", 8, 3.7),
                ("NVIDIA GeForce RTX 4060 Laptop GPU", 8, 3.7 * 0.75), ("AMD Radeon RX 6800M", 12, 5.5 * 0.75),
                ("Intel(R) Arc(TM) A750 Graphics", 8, 4.3), ("NVIDIA GeForce GTX 1660 SUPER", 6, 2),
                ("NVIDIA GeForce RTX 9999", 24, 5)):
            self.assertAlmostEqual(cards.speed_of(card, memory), expected, msg=card)


class Recipes(unittest.TestCase):
    def test_no_game_program_inside(self):
        """Only positions and a few instructions: never a whole program of the game."""
        for name in light.SHADERS:
            programs = shaders.changes_for(name)["programs"]
            self.assertTrue(programs)
            for checksum, (new, cuts, words) in programs.items():
                self.assertEqual((len(checksum), len(new), len(cuts) % 2), (32, 32, 0))
                self.assertLess(sum(map(len, words.values())), 100)


class FindTheGame(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_steam_libraries(self):
        f = self.folder / "libraryfolders.vdf"
        f.write_text('"0" { "path"  "C:\\\\Steam" }\n"1" { "path" "D:\\\\Jeux vidéo" }', "utf8")
        self.assertEqual(list(map(str, game.steam_libraries(f))), ["C:\\Steam", "D:\\Jeux vidéo"])

    def test_places(self):
        make_game(self.folder)
        found, data = game.Game(self.folder), self.folder / "fm_Data"
        self.assertEqual(found.path("a.bundle"), data / "StreamingAssets/aa/StandaloneWindows64/a.bundle")
        self.assertEqual(found.path(game.CATALOG), data / "StreamingAssets/aa/catalog.bin")
        self.assertEqual(found.path("globalgamemanagers"), data / "globalgamemanagers")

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


@unittest.skipUnless(os.environ.get("CI") and sys.platform == "win32", "only on a throwaway machine")
class ThisComputer(unittest.TestCase):
    def test_reads_the_computer(self):
        self.assertTrue(system.graphics_card()[0])
        self.assertFalse(system.game_running())

    def test_preferences(self):
        import winreg
        name = system._stored_name("CustomTier.RenderScale")
        self.assertEqual(name, "CustomTier.RenderScale_h588417600")  # as seen in the registry of a real PC
        system.set_preference("CustomTier.RenderScale", 0.5)
        system.set_preference("CustomTier.FrameRate", 240)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, system.PREFERENCES) as key:
            self.assertEqual(winreg.QueryValueEx(key, system._stored_name("CustomTier.FrameRate"))[0], 240)
        for preference in ("CustomTier.RenderScale", "CustomTier.FrameRate"):
            system.set_preference(preference, None)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, system.PREFERENCES) as key, \
                self.assertRaises(FileNotFoundError):
            winreg.QueryValueEx(key, name)


class InstallAndUninstall(unittest.TestCase):
    """A made-up game folder and a made-up BepInEx, with the real commands."""

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root, self.files, self.data = (Path(folder.name, name) for name in ("game", "files", "appdata"))
        make_game(self.root)
        self.files.mkdir()
        (self.files / "FM27Smooth.dll").write_bytes(b"switch")
        with zipfile.ZipFile(self.files / "BepInEx.zip", "w") as z:
            for name in (*setup._LOADER_ITEMS[:4], "dotnet/coreclr.dll", setup.LOADER.as_posix()):
                z.writestr(name, name)
        self.source = self.root / "fm_Data" / light.ASSETS
        self.source.write_bytes(b"assets")
        self.replace(setup, "LOADER_SHA256", hashlib.sha256((self.files / "BepInEx.zip").read_bytes()).hexdigest())
        self.made = {"a.bundle": b"light"}
        self.replace(light, "make", lambda game, log: [(light.ASSETS, self.made)])
        self.replace(system, "game_running", lambda: False)
        self.replace(system, "graphics_card", lambda: ("NVIDIA GeForce RTX 4060", 8))
        self.replace(system, "app_data", lambda: self.data)
        self.replace(cli, "_speaks_french", lambda: False)

    def replace(self, target, name, value):
        patch = mock.patch.object(target, name, value)
        patch.start()
        self.addCleanup(patch.stop)

    def run_command(self, command):
        text = io.StringIO()
        with contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
            code = cli.main(["--game", str(self.root), "--files", str(self.files), command])
        return code, text.getvalue()

    def content(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_round_trip(self):
        before = self.content()
        self.assertEqual(self.run_command("install")[0], 0)
        now, plugin = self.content(), setup.PLUGIN.as_posix() + "/"
        self.assertEqual({k: now[k] for k in before}, before)  # no file of the game changes
        self.assertEqual((now[plugin + "FM27Smooth.dll"], now[plugin + "a.bundle"]), (b"switch", b"light"))
        self.assertEqual(now[plugin + "made-from.txt"], b"a.bundle\tfm_Data/globalgamemanagers.assets\t6")
        self.assertIn(b"CardSpeed = 3.7", now[setup.SETTINGS.as_posix()])
        self.assertIn(b"Enabled = false", now["BepInEx/config/BepInEx.cfg"])
        (self.root / "BepInEx/interop").mkdir()  # made by the game's first start
        self.assertEqual(self.run_command("uninstall")[0], 0)
        self.assertEqual(self.content(), before)
        self.assertFalse((self.root / "BepInEx").exists())
        self.assertIn("not installed", self.run_command("uninstall")[1])

    def test_install_again(self):
        self.run_command("install")
        settings = self.root / setup.SETTINGS
        settings.write_text("[General]\n\nOn = false\nCardSpeed = 1\n")
        self.made = {"b.bundle": b"new"}
        self.assertEqual(self.run_command("install")[0], 0)
        self.assertEqual(settings.read_text(), "[General]\n\nOn = false\nCardSpeed = 3.7\n")
        self.assertEqual({p.name for p in (self.root / setup.PLUGIN).iterdir()},
                         {"FM27Smooth.dll", "installed.json", "made-from.txt", "b.bundle"})
        self.run_command("uninstall")
        self.assertFalse((self.root / "BepInEx").exists())

    def test_other_mods_keep_working(self):
        self.run_command("install")
        other = self.root / "BepInEx/plugins/Other.dll"
        other.write_bytes(b"other")
        self.assertIn("Other.dll", self.run_command("uninstall")[1])
        self.assertTrue(other.exists() and (self.root / "winhttp.dll").exists())
        self.assertFalse((self.root / setup.PLUGIN).exists())

    def test_bepinex_of_the_player_is_never_touched(self):
        for name in ("winhttp.dll", setup.LOADER, "BepInEx/config/BepInEx.cfg"):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_bytes(b"theirs")
        before = self.content()
        self.assertEqual(self.run_command("install")[0], 0)
        self.assertEqual({k: v for k, v in self.content().items() if k in before}, before)
        self.run_command("uninstall")
        self.assertEqual(self.content(), before)

    def test_another_loader_is_refused(self):
        (self.root / "winhttp.dll").write_bytes(b"something else")
        before = self.content()
        self.assertEqual(self.run_command("install")[0], 1)
        self.assertEqual(self.content(), before)

    def test_stopped_half_way(self):
        before, real = self.content(), setup._write

        def full(path, data):
            if path.name == "coreclr.dll":
                raise PermissionError(13, "refused", str(path))
            real(path, data)
        with mock.patch.object(setup, "_write", full):
            self.assertEqual(self.run_command("install")[0], 1)
        self.assertFalse((self.root / "winhttp.dll").exists())  # the game starts as usual
        self.assertEqual(self.run_command("uninstall")[0], 0)
        self.assertEqual(self.content(), before)

    def test_damaged_download(self):
        (self.files / "BepInEx.zip").write_bytes(b"cut")
        before = self.content()
        self.assertIn("damaged", self.run_command("install")[1])
        self.assertEqual(self.content(), before)

    def test_game_open(self):
        with mock.patch.object(system, "game_running", lambda: True):
            self.assertIn("is open", self.run_command("install")[1])

    def test_newer_game(self):
        self.replace(light, "make", lambda game, log: [(light.ASSETS, SmoothError("unknown"))])
        code, text = self.run_command("install")
        self.assertEqual(code, 0)
        self.assertIn("newer than FM27 Smooth", text)

    def test_version_1_0_is_undone(self):
        """That version changed the game files. `known`: what it wrote; `entries`: matching parts of the catalog."""
        def entry(raw):
            return struct.pack("<II", zlib.crc32(Bundle(raw).data), len(raw))
        found = game.Game(self.root)
        name, original, changed = "a.bundle", make_bundle(b"original" * 900), make_bundle(b"modified" * 900)
        found.path(name).write_bytes(changed)
        found.path(game.CATALOG).write_bytes(b"head" + entry(changed) + b"tail")
        folder = found.backup_folder()
        (folder / "originals").mkdir(parents=True)
        (folder / "originals" / name).write_bytes(original)
        (folder / "state.json").write_text(json.dumps({
            "files": {name: {"original": old._sha(original), "known": [old._sha(changed)],
                             "entries": [entry(original).hex(), entry(changed).hex()]}},
            "preferences": {"CustomTier.RenderScale": None}}))
        preferences = {}
        self.replace(system, "set_preference", preferences.__setitem__)
        self.assertEqual(self.run_command("install")[0], 0)
        self.assertEqual(found.read(name), original)
        self.assertEqual(found.read(game.CATALOG), b"head" + entry(original) + b"tail")
        self.assertEqual(preferences, {"CustomTier.RenderScale": None})
        self.assertFalse(folder.exists())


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
