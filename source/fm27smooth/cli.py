"""The two commands, `install` and `uninstall`, opened with a double-click."""
import argparse
import sys
from pathlib import Path

from . import SmoothError, __version__, cards, game, old, setup
from . import windows as system

_FILES = Path(__file__).resolve().parent.parent / "files"  # in the download
_french = False


def say(english, french=None):
    print(french if _french and french else english, flush=True)


def _speaks_french():
    if sys.platform != "win32":
        return False
    import ctypes
    return ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x0C


def _game(args):
    if args.game:
        return game.Game(args.game)
    try:
        return game.find()
    except SmoothError as e:
        if not sys.stdin or not sys.stdin.isatty():
            raise
        say(str(e).partition(". ")[0] + ".")
    while True:
        say("Drag the folder of the game into this window, then press Enter.",
            "Fais glisser le dossier du jeu dans cette fenêtre, puis appuie sur Entrée.")
        try:
            return game.Game(input("> ").strip().strip('"'))
        except SmoothError as e:
            say(str(e))


def _need_closed():
    if system.game_running():
        raise SmoothError("Football Manager is open. Save, close it, then try again.")


def install(args):
    found = _game(args)
    _need_closed()
    say("This takes a few minutes.", "Cela prend quelques minutes.")
    old.restore(found)
    missing = setup.install(found, args.files, cards.speed_of(*system.graphics_card()), lambda text: say("  " + text))
    if missing:
        say("This version of the game is newer than FM27 Smooth: it will work, but less well.\n"
            "Look for a new version of FM27 Smooth.",
            "Cette version du jeu est plus récente que FM27 Smooth : ça marchera, mais moins bien.\n"
            "Regarde s'il existe une nouvelle version de FM27 Smooth.")
    say("Installed. The next start of the game takes a few minutes, only once.",
        "Installé. Le prochain lancement du jeu prend quelques minutes, une seule fois.")


def uninstall(args):
    found = _game(args)
    _need_closed()
    restored = old.restore(found)
    if not setup.installed(found) and not restored:
        say("FM27 Smooth is not installed.", "FM27 Smooth n'est pas installé.")
        return
    others = setup.uninstall(found)
    if others:
        say("BepInEx stays, for your other mods: %s." % ", ".join(others),
            "BepInEx reste, pour tes autres mods : %s." % ", ".join(others))
    say("Uninstalled.", "Désinstallé.")


def main(argv=None):
    global _french
    _french = _speaks_french()
    p = argparse.ArgumentParser(prog="fm27-smooth", description="Smoother 3D matches in Football Manager 27.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--game", help="game folder, if it is not found by itself")
    p.add_argument("--files", type=Path, default=_FILES, help=argparse.SUPPRESS)
    p.add_argument("command", choices=("install", "uninstall"))
    args = p.parse_args(argv)
    try:
        {"install": install, "uninstall": uninstall}[args.command](args)
        return 0
    except SmoothError as e:
        print("\n%s" % e, file=sys.stderr, flush=True)
    except PermissionError as e:
        print("\nWindows refused to write a file: %s" % e.filename, file=sys.stderr, flush=True)
    except (EOFError, KeyboardInterrupt):
        pass
    return 1
