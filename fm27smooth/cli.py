"""The commands: `on` and `off`, opened with a double-click, and a few more for the curious."""
import argparse
import locale
import sys

from . import SmoothError, __version__, game, system, tuning, tweaks
from .store import Store

_NO_WAIT = 240  # a frame rate above the screen's own: the game stops waiting for the screen
_french = False


def say(english, french=None):
    print(french if _french and french else english, flush=True)


def _speaks_french():
    if sys.platform == "win32":
        import ctypes
        return ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x0C
    try:
        return (locale.getlocale()[0] or "").lower().startswith("fr")
    except ValueError:
        return False


def _open_store(args):
    return Store(game.Game(args.game) if args.game else _find_game(), args.backup)


def _find_game():
    try:
        return game.find()
    except SmoothError as e:
        if not sys.stdin or not sys.stdin.isatty():
            raise
        say(str(e).splitlines()[0])
    while True:
        say("Drag the folder of the game into this window, then press Enter.",
            "Fais glisser le dossier du jeu dans cette fenêtre, puis appuie sur Entrée.")
        folder = input("> ").strip().strip('"\'')
        if system.IS_MAC:
            folder = folder.replace("\\ ", " ")  # how the Mac terminal writes a space
        try:
            return game.Game(folder)
        except SmoothError as e:
            say(str(e))


def _need_closed():
    if system.game_running():
        raise SmoothError("Football Manager is open. Save, close it, then try again.")


def _apply(store, profile, scale, extra, first=False):
    """Change the game files, then the game's own 3D scale."""
    _need_closed()
    before = system.preference(store.game, system.SCALE)  # stops here, before any change, if it is missing
    if before is None:
        raise SmoothError("In the game, set the graphics quality to Custom once, close it, then try again.")
    original = store.state["preferences"] = {} if first else store.state.get("preferences", {})
    original.setdefault(system.SCALE, before)
    say("This takes a few minutes.", "Cela prend quelques minutes.")
    store.install({**tuning.settings(profile, system.IS_MAC), **extra}, log=lambda text: say("  " + text))
    store.save(profile=profile, extra=extra)
    system.preference(store.game, system.SCALE, scale)
    limit = system.preference(store.game, system.FRAME_RATE) if first else None
    if limit is not None and system.screen()[2] < _NO_WAIT:
        original.setdefault(system.FRAME_RATE, limit)
        store.save()
        system.preference(store.game, system.FRAME_RATE, _NO_WAIT)
    say("On: profile %s, 3D scale %d%%." % (profile, round(scale * 100)),
        "Activé : profil %s, calcul 3D à %d %%." % (profile, round(scale * 100)))


def turn_on(args):
    store = _open_store(args)
    extra = dict(item.partition("=")[::2] for item in args.set or ())
    tweaks.parse(extra)
    if args.scale is not None and not 0.25 <= args.scale <= 1:
        raise SmoothError("The 3D scale goes from 0.25 to 1.")
    profile, scale = args.profile, args.scale
    if profile is None or scale is None:
        (card, memory), (width, height, rate) = system.graphics_card(), system.screen()
        say("  %s, %d x %d, %d Hz" % (card, width, height, rate))
        fastest = system.fastest_rate()
        if fastest > rate + 1:  # 59 and 60 Hz are the same
            say("  This screen can go up to %d Hz: Windows Settings > System > Display > Advanced display. "
                "Then turn this on again." % fastest,
                "  Cet écran peut monter à %d Hz : Paramètres Windows > Système > Affichage > Affichage avancé. "
                "Ensuite, active de nouveau." % fastest)
        chosen = tuning.choose(rate, tuning.speed_of(card, memory), width, height)
        profile, scale = profile or chosen[0], scale or chosen[1]
    _apply(store, profile, scale, extra, first=store.status() != "installed")
    say("Sharper or faster: in the game, Preferences, Render Scale. Restart the game after a change.",
        "Plus net ou plus rapide : dans le jeu, Preferences, Render Scale. Relance le jeu après un changement.")


def turn_off(args):
    store = _open_store(args)
    _need_closed()
    store.uninstall()
    for name, value in store.state.pop("preferences", {}).items():
        system.preference(store.game, name, value)
    store.save()
    say("Off: the original game files are back.", "Désactivé : les fichiers d'origine du jeu sont remis.")


def status(args):
    store = _open_store(args)
    now = store.status()
    say({"installed": "on", "original": "off", "changed": "off (the game was updated)"}[now])
    if now == "installed":
        for key, value in sorted(store.state["settings"].items()):
            say("  %s = %s (original: %s)" % (key, value, tweaks.OPTIONS[key].original))


def settings(args):
    for key, o in tweaks.OPTIONS.items():
        say("%-22s %s to %s, original: %s. %s" % (key, o.low, o.high, o.original, o.help))


def _parser():
    p = argparse.ArgumentParser(prog="fm27-smooth", description="A smoother 3D match for Football Manager 27.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--game", help="game folder, if it is not found by itself")
    p.add_argument("--backup", help="folder for the original files, instead of the usual one")
    commands = p.add_subparsers(dest="command", required=True)

    c = commands.add_parser("on", help="turn on, with settings chosen for this computer")
    c.add_argument("--profile", choices=tuning.ORDER, help="choose it yourself")
    c.add_argument("--scale", type=float, help="3D scale, 0.25 to 1")
    c.add_argument("--set", action="append", metavar="KEY=VALUE", help="change one setting (see: settings)")
    c.set_defaults(run=turn_on)
    commands.add_parser("off", help="put the original game files back").set_defaults(run=turn_off)
    commands.add_parser("status", help="is it on, and with which settings").set_defaults(run=status)
    commands.add_parser("settings", help="list every setting").set_defaults(run=settings)
    return p


def main(argv=None):
    global _french
    _french = _speaks_french()
    args = _parser().parse_args(argv)
    try:
        args.run(args)
        return 0
    except SmoothError as e:
        print("\n%s" % e, file=sys.stderr, flush=True)
    except (EOFError, KeyboardInterrupt):
        pass
    return 1
