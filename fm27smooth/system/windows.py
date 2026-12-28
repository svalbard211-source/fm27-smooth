"""Windows: registry, graphics card and screen."""
import contextlib
import ctypes
import itertools
import os
import struct
import subprocess
import winreg
from pathlib import Path

from .. import SmoothError

PREFERENCES = r"Software\Sports Interactive\Football Manager 27"
_DISPLAY_ADAPTERS = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
_REG_DWORD = 4
_NUMBERS = {4: "<i", 8: "<d"}  # size: format


def app_data():
    return Path(os.environ["LOCALAPPDATA"])


def steam_roots():
    for hive, key, name in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")):
        try:
            with winreg.OpenKey(hive, key) as k:
                yield Path(winreg.QueryValueEx(k, name)[0])
        except OSError:
            continue


def epic_manifests():
    return Path(os.environ["PROGRAMDATA"], "Epic", "EpicGamesLauncher", "Data", "Manifests")


def game_running():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq fm.exe"], capture_output=True, check=True)
    return b"fm.exe" in r.stdout.lower()


def graphics_card():
    cards = {}
    for i in range(32):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, "%s\\%04d" % (_DISPLAY_ADAPTERS, i)) as k:
                cards[winreg.QueryValueEx(k, "DriverDesc")[0]] = _memory(k)
        except OSError:
            continue
    if not cards:
        raise SmoothError("No graphics card found. Choose a profile yourself: run.py on --profile fast")
    return max(cards.items(), key=lambda card: card[1])


def _memory(key):
    for name in ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize"):
        try:
            size = winreg.QueryValueEx(key, name)[0]
        except OSError:
            continue
        return (int.from_bytes(size, "little") if isinstance(size, bytes) else size) / 2 ** 30
    return 0


def _screen_mode(number):
    """(width, height, refresh rate) of one mode of the main screen; None after the last one."""
    mode = ctypes.create_string_buffer(220)  # DEVMODEW, whose size is stored at offset 68
    struct.pack_into("<H", mode, 68, len(mode))
    if not ctypes.windll.user32.EnumDisplaySettingsW(None, number, mode):
        return None
    return (*struct.unpack_from("<II", mode, 172), struct.unpack_from("<I", mode, 184)[0])


def screen():
    now = _screen_mode(-1)
    if not now:
        raise SmoothError("The screen could not be read.")
    return now


def fastest_rate():
    """The highest refresh rate the main screen offers at its present size."""
    size, modes = screen()[:2], map(_screen_mode, itertools.count())
    return max((m[2] for m in itertools.takewhile(bool, modes) if m[:2] == size), default=0)


def _stored_name(name):
    """Unity stores a preference under its name followed by a hash of that name."""
    h = 5381
    for c in name.encode():
        h = (h * 33 ^ c) & 0xFFFFFFFF
    return "%s_h%d" % (name, h)


def preference(game, name):
    # Unity writes a decimal number as 8 bytes under the 4-byte DWORD type. The winreg module
    # refuses that, so the reading and writing go straight to Windows.
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, PREFERENCES)
    except FileNotFoundError:
        return None
    with key:
        data, size, kind = ctypes.create_string_buffer(16), ctypes.c_ulong(16), ctypes.c_ulong()
        error = ctypes.windll.advapi32.RegQueryValueExW(
            ctypes.c_void_p(int(key)), _stored_name(name), None, ctypes.byref(kind), data, ctypes.byref(size))
        if error or kind.value != _REG_DWORD or size.value not in _NUMBERS:
            return None
        return struct.unpack(_NUMBERS[size.value], data.raw[:size.value])[0]


def set_preference(game, name, value):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, PREFERENCES) as key:
        if value is None:
            with contextlib.suppress(FileNotFoundError):
                winreg.DeleteValue(key, _stored_name(name))
            return
        data = struct.pack("<d" if isinstance(value, float) else "<i", value)
        if ctypes.windll.advapi32.RegSetValueExW(
                ctypes.c_void_p(int(key)), _stored_name(name), 0, _REG_DWORD, data, len(data)):
            raise SmoothError("The preferences of the game could not be saved.")
