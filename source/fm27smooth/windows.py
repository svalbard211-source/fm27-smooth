"""What is asked to Windows: folders, graphics card, preferences of the game."""
import contextlib
import ctypes
import os
import struct
import subprocess
from pathlib import Path

from . import SmoothError

try:
    import winreg
except ImportError:  # the tests also run on other systems
    winreg = None

PREFERENCES = r"Software\Sports Interactive\Football Manager 27"
_DISPLAY_ADAPTERS = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
_REG_DWORD = 4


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
        return "unknown", 0
    return max(cards.items(), key=lambda card: card[1])


def _memory(key):
    for name in ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize"):
        try:
            size = winreg.QueryValueEx(key, name)[0]
        except OSError:
            continue
        return (int.from_bytes(size, "little") if isinstance(size, bytes) else size) / 2 ** 30
    return 0


def _stored_name(name):
    """Unity stores a preference under its name followed by a hash of that name."""
    h = 5381
    for c in name.encode():
        h = (h * 33 ^ c) & 0xFFFFFFFF
    return "%s_h%d" % (name, h)


def set_preference(name, value):
    # Unity writes a decimal number as 8 bytes under the 4-byte DWORD type. The winreg module refuses
    # that, so the writing goes straight to Windows.
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, PREFERENCES) as key:
        if value is None:
            with contextlib.suppress(FileNotFoundError):
                winreg.DeleteValue(key, _stored_name(name))
            return
        data = struct.pack("<d" if isinstance(value, float) else "<i", value)
        if ctypes.windll.advapi32.RegSetValueExW(
                ctypes.c_void_p(int(key)), _stored_name(name), 0, _REG_DWORD, data, len(data)):
            raise SmoothError("The preferences of the game could not be saved.")
