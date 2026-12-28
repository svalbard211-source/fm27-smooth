"""What we need to know about this PC: game folder, graphics card, screen, 3D scale."""
import hashlib
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

from . import SmoothError

GAME = "Football Manager 27"
_PREFS = r"Software\Sports Interactive\Football Manager 27"
_SCALE = "CustomTier.RenderScale"


def _registry():
    if sys.platform != "win32":
        raise SmoothError("This command only works on Windows.")
    import winreg
    return winreg


def find_game():
    """Game folder from Steam's own library list."""
    winreg = _registry()
    roots = []
    for hive, key, name in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")):
        try:
            with winreg.OpenKey(hive, key) as k:
                roots.append(Path(winreg.QueryValueEx(k, name)[0]))
        except OSError:
            pass
    for root in roots:
        for library in [root, *steam_libraries(root / "steamapps" / "libraryfolders.vdf")]:
            game = library / "steamapps" / "common" / GAME
            if is_game(game):
                return game
    raise SmoothError('Game not found. Give its folder: --game "D:\\...\\%s"' % GAME)


def steam_libraries(vdf):
    try:
        text = Path(vdf).read_text("utf8", "replace")
    except OSError:
        return []
    return [Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', text)]


def is_game(folder):
    return (Path(folder) / "fm_Data" / "globalgamemanagers").is_file()


def backup_folder(game):
    base = os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share"
    key = hashlib.sha256(os.path.normcase(os.path.abspath(game)).encode()).hexdigest()[:8]
    return Path(base) / "FM27Smooth" / key


def game_running():
    if sys.platform != "win32":
        return False
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq fm.exe"], capture_output=True, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    return b"fm.exe" in r.stdout.lower()


def graphics_cards():
    """[(name, dedicated memory in GB)], best first."""
    winreg = _registry()
    cards = {}
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    for i in range(32):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, "%s\\%04d" % (base, i)) as k:
                name = winreg.QueryValueEx(k, "DriverDesc")[0]
                memory = 0
                for value in ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize"):
                    try:
                        memory = winreg.QueryValueEx(k, value)[0]
                        if isinstance(memory, bytes):
                            memory = int.from_bytes(memory, "little")
                        break
                    except OSError:
                        pass
                cards[name] = max(cards.get(name, 0), memory / 2 ** 30)
        except OSError:
            continue
    return sorted(cards.items(), key=lambda c: -c[1])


def screen():
    """(width, height, refresh rate) of the main screen."""
    _registry()
    import ctypes
    mode = ctypes.create_string_buffer(220)  # DEVMODEW
    struct.pack_into("<H", mode, 68, 220)
    if not ctypes.windll.user32.EnumDisplaySettingsW(None, -1, mode):
        raise SmoothError("The screen could not be read.")
    return struct.unpack_from("<II", mode, 172) + (struct.unpack_from("<I", mode, 184)[0],)


def pref_name(name):
    """Unity stores a preference under its name followed by a hash of that name."""
    h = 5381
    for c in name.encode():
        h = (h * 33 ^ c) & 0xFFFFFFFF
    return "%s_h%d" % (name, h)


def render_scale(value=None):
    """Read, or set, the 3D scale of the game's Custom quality (0.25 to 1)."""
    winreg = _registry()
    import ctypes
    api = ctypes.windll.advapi32
    name = pref_name(_SCALE)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _PREFS, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as k:
            data, size, kind = ctypes.create_string_buffer(16), ctypes.c_ulong(16), ctypes.c_ulong()
            r = api.RegQueryValueExW(ctypes.c_void_p(int(k)), name, None, ctypes.byref(kind), data, ctypes.byref(size))
            if r or kind.value != 4 or size.value != 8:  # Unity writes a double under the DWORD type
                raise SmoothError("In the game, set the graphics quality to Custom once, then try again.")
            if value is not None:
                if not 0.25 <= value <= 1:
                    raise SmoothError("The 3D scale goes from 0.25 to 1.")
                if api.RegSetValueExW(ctypes.c_void_p(int(k)), name, 0, 4, struct.pack("<d", value), 8):
                    raise SmoothError("The 3D scale could not be saved.")
                return value
            return struct.unpack("<d", data.raw[:8])[0]
    except FileNotFoundError as e:
        raise SmoothError("Start the game once, then try again.") from e
