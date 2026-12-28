"""Command line, and the small menu shown when the program is opened with a double-click."""
import argparse
import locale
import sys

from . import SmoothError, __version__, game, system, tuning, tweaks
from .store import Store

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
    found = game.Game(args.game) if args.game else game.find()
    return Store(found, args.backup)


def _need_closed():
    if system.game_running():
        raise SmoothError("Football Manager is open. Save, close it, then try again.")


def _apply(store, profile, scale, extra):
    """Install a profile, then set the 3D scale of the game (`scale` None: left alone)."""
    _need_closed()
    before = None if scale is None else system.render_scale(store.game)  # fails here, before any change
    say("This takes a few minutes.", "Cela prend quelques minutes.")
    store.install({**tuning.settings(profile, system.IS_MAC), **extra}, log=lambda text: say("  " + text))
    store.save(profile=profile, extra=extra)
    if scale is not None:
        store.save(original_scale=store.state.get("original_scale", before))
        system.render_scale(store.game, scale)
    percent = "" if scale is None else "%d%%" % round(scale * 100)
    say("Installed: profile %s%s." % (profile, percent and ", 3D scale " + percent),
        "Installé : profil %s%s." % (profile, percent and ", calcul 3D à " + percent))
    say("If you change a graphics setting in the game later, restart the game: until then, matches are slower.",
        "Si tu changes ensuite un réglage graphique dans le jeu, relance-le : sinon, les matchs restent plus lents.")


def install(args):
    store = _open_store(args)
    extra = dict(item.partition("=")[::2] for item in args.set or ())
    tweaks.parse(extra)
    if args.scale is not None and not 0.25 <= args.scale <= 1:
        raise SmoothError("The 3D scale goes from 0.25 to 1.")
    profile, scale = args.profile, args.scale
    if profile is None:
        (card, memory), (width, height, rate) = system.graphics_card(), system.screen()
        say("  %s, %d x %d, %d Hz" % (card, width, height, rate))
        profile, guess = tuning.starting_point(card, memory, width, height)
        scale = guess if scale is None else scale
    _apply(store, profile, scale, extra)


def adjust(args):
    store = _open_store(args)
    if store.status() != "installed" or "profile" not in store.state:
        raise SmoothError("Install a profile first.")
    target = args.target or system.screen()[2]
    if not (1 <= args.fps <= 1000 and 1 <= target <= 1000):
        raise SmoothError("Frame rates go from 1 to 1000.")
    now = store.state["profile"], system.render_scale(store.game)
    new = tuning.adjust(*now, args.fps, target)
    if new != now:
        _apply(store, *new, store.state.get("extra", {}))
        say("Play a match again, then give the new frame rate.", "Rejoue un match, puis donne le nouveau chiffre.")
    elif tuning.too_slow(args.fps, target):
        say("Nothing lighter is left to try.", "Il n'y a rien de plus léger à essayer.")
    else:
        say("Nothing to change: this is the right setting.", "Rien à changer : c'est le bon réglage.")


def uninstall(args):
    store = _open_store(args)
    _need_closed()
    store.uninstall()
    if store.state.get("original_scale") is not None:
        system.render_scale(store.game, store.state["original_scale"])
    for note in ("original_scale", "profile", "extra"):
        store.state.pop(note, None)
    store.save()
    say("The original game files are back.", "Les fichiers d'origine du jeu sont remis.")


def status(args):
    store = _open_store(args)
    now = store.status()
    say(now)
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

    c = commands.add_parser("install", help="install; without --profile, chosen for this computer")
    c.add_argument("--profile", choices=tuning.ORDER)
    c.add_argument("--scale", type=float, help="3D scale, 0.25 to 1")
    c.add_argument("--set", action="append", metavar="KEY=VALUE", help="change one setting (see: settings)")
    c.set_defaults(run=install)
    c = commands.add_parser("adjust", help="next step, from the frame rate seen in a match")
    c.add_argument("fps", type=float)
    c.add_argument("--target", type=float, help="frame rate wanted (default: refresh rate of the screen)")
    c.set_defaults(run=adjust)
    commands.add_parser("uninstall", help="put the original game files back").set_defaults(run=uninstall)
    commands.add_parser("status", help="what is installed").set_defaults(run=status)
    commands.add_parser("settings", help="list every setting").set_defaults(run=settings)
    return p


def _run(args):
    try:
        args.run(args)
        return 0
    except SmoothError as e:
        print("\n%s" % e, file=sys.stderr, flush=True)
        return 1


def _menu(parser):
    while True:
        say("\nFM27 Smooth %s\n" % __version__)
        if system.IS_MAC:
            say("Mac: experimental, not tried on a real Mac yet.\n",
                "Mac : expérimental, pas encore essayé sur un vrai Mac.\n")
        say("1  Install, with settings chosen for this computer",
            "1  Installer, avec des réglages choisis pour cet ordinateur")
        say("2  Adjust, after a match", "2  Ajuster, après un match")
        say("3  Put the original game files back", "3  Remettre les fichiers d'origine du jeu")
        say("4  Quit", "4  Quitter")
        choice = input("> ").strip()
        if choice == "1":
            _run(parser.parse_args(["install"]))
        elif choice == "2":
            say("Frame rate seen during the match:", "Images par seconde vues pendant le match :")
            answer = input("> ").strip().replace(",", ".")
            if answer.replace(".", "", 1).isdigit():
                _run(parser.parse_args(["adjust", answer]))
            else:
                say("A number is needed, for example 60.", "Il faut un nombre, par exemple 60.")
        elif choice == "3":
            _run(parser.parse_args(["uninstall"]))
        elif choice == "4":
            return 0


def main(argv=None):
    global _french
    _french = _speaks_french()
    argv = sys.argv[1:] if argv is None else argv
    parser = _parser()
    if argv:
        return _run(parser.parse_args(argv))
    try:
        return _menu(parser)
    except (EOFError, KeyboardInterrupt):
        return 0
