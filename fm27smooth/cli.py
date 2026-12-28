"""Command line, and the small menu shown when the program is opened with a double-click."""
import argparse
import locale
import sys

from . import SmoothError, __version__, tuning, tweaks, windows
from .store import Store

_french = False


def say(en, fr=None):
    print(fr if _french and fr else en, flush=True)


def _detect_french():
    try:
        if sys.platform == "win32":
            import ctypes
            return ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x0C
        return (locale.getlocale()[0] or "").lower().startswith("fr")
    except (OSError, ValueError):
        return False


def _open_store(args):
    game = args.game or windows.find_game()
    if not windows.is_game(game):
        raise SmoothError("This folder does not contain Football Manager 27: %s" % game)
    return Store(game, args.backup or windows.backup_folder(game))


def _need_closed():
    if windows.game_running():
        raise SmoothError("Football Manager is open. Save, close it, then try again.")


def _pc():
    cards = windows.graphics_cards()
    if not cards:
        raise SmoothError("No graphics card found. Choose a profile yourself: install --profile fast")
    return (*cards[0], *windows.screen())


def _apply(store, profile, scale, extra):
    _need_closed()
    old_scale = windows.render_scale() if scale is not None else None
    values = {**tuning.PROFILES[profile], **extra}
    if values.get("crowd_far_triangles"):
        say("This takes about a minute.", "Cela prend environ une minute.")
    store.install(values, log=lambda text: print("  " + text, flush=True))
    store.state["profile"], store.state["extra"] = profile, extra
    if scale is not None:
        store.state.setdefault("original_scale", old_scale)
        store._save()
        windows.render_scale(scale)
    store._save()
    say("Installed: profile %s%s." % (profile, ", 3D scale %d%%" % round(scale * 100) if scale is not None else ""),
        "Installé : profil %s%s." % (profile, ", calcul 3D à %d %%" % round(scale * 100) if scale is not None else ""))
    say("In the game: Preferences > graphics quality Custom, frame rate Automatic.",
        "Dans le jeu : préférences, qualité graphique Custom, images par seconde Automatic.")


def cmd_install(args):
    store = _open_store(args)
    extra = {}
    for item in args.set or ():
        key, _, value = item.partition("=")
        extra[key] = value
    extra = {k: tweaks.OPTIONS[k].parse(v) if k in tweaks.OPTIONS else v for k, v in extra.items()}
    profile, scale = args.profile, args.scale
    if profile is None:
        card, memory, width, height, hertz = _pc()
        profile, guess = tuning.starting_point(card, memory, width, height)
        scale = guess if scale is None else scale
        print("  %s, %.0f GB, %d x %d, %d Hz" % (card, memory, width, height, hertz))
    _apply(store, profile, scale, extra)


def cmd_adjust(args):
    store = _open_store(args)
    profile = store.state.get("profile")
    if store.status() != "installed" or not profile:
        raise SmoothError("Install a profile first.")
    target = args.target or windows.screen()[2]
    scale = windows.render_scale()
    new = tuning.adjust(profile, scale, args.fps, target)
    if new == (profile, scale):
        lightest = args.fps < 0.92 * target
        say("Nothing lighter is left to try." if lightest else "Nothing to change: this is the right setting.",
            "Il n'y a rien de plus léger à essayer." if lightest else "Rien à changer : c'est le bon réglage.")
        return
    _apply(store, *new, store.state.get("extra", {}))
    say("Play a match again, then give the new frame rate.", "Rejoue un match, puis donne le nouveau chiffre.")


def cmd_uninstall(args):
    store = _open_store(args)
    _need_closed()
    store.uninstall()
    scale = store.state.pop("original_scale", None)
    if scale is not None:
        windows.render_scale(scale)
    store.state.pop("profile", None)
    store._save()
    say("The original game files are back.", "Les fichiers d'origine du jeu sont remis.")


def cmd_status(args):
    store = _open_store(args)
    status = store.status()
    print("%s  %s" % (status, store.state.get("profile", "") if status == "installed" else ""))
    if status == "installed":
        for key, value in sorted(store.state["settings"].items()):
            print("  %s = %s (original %s)" % (key, value, tweaks.OPTIONS[key].original))


def cmd_settings(args):
    for key, o in tweaks.OPTIONS.items():
        print("%-22s %s..%s, original %s: %s" % (key, o.low, o.high, o.original, o.help))


def _parser():
    p = argparse.ArgumentParser(prog="fm27-smooth", description="A smoother 3D match for Football Manager 27.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--game", help="game folder, if it is not found by itself")
    p.add_argument("--backup", help=argparse.SUPPRESS)
    sub = p.add_subparsers(dest="command")
    s = sub.add_parser("install", help="install; without --profile, chosen for this PC")
    s.add_argument("--profile", choices=tuning.ORDER)
    s.add_argument("--scale", type=float, help="3D scale, 0.25 to 1")
    s.add_argument("--set", action="append", metavar="KEY=VALUE", help="change one setting (see: settings)")
    s.set_defaults(run=cmd_install)
    s = sub.add_parser("adjust", help="next step, from the frame rate seen in a match")
    s.add_argument("fps", type=float)
    s.add_argument("--target", type=float, help="frame rate wanted (default: refresh rate of the screen)")
    s.set_defaults(run=cmd_adjust)
    for name, run, text in (("uninstall", cmd_uninstall, "put the original game files back"),
                            ("status", cmd_status, "what is installed"),
                            ("settings", cmd_settings, "list every setting")):
        sub.add_parser(name, help=text).set_defaults(run=run)
    return p


def _run(args):
    try:
        args.run(args)
        return 0
    except SmoothError as e:
        print("\n%s" % e, file=sys.stderr)
        return 1


def _menu(parser):
    while True:
        print("\nFM27 Smooth %s\n" % __version__)
        say("1  Install, with settings chosen for this PC", "1  Installer, avec des réglages choisis pour ce PC")
        say("2  Adjust, after a match", "2  Ajuster, après un match")
        say("3  Put the original game files back", "3  Remettre les fichiers d'origine du jeu")
        say("4  Quit", "4  Quitter")
        choice = input("> ").strip()
        if choice == "1":
            _run(parser.parse_args(["install"]))
        elif choice == "2":
            say("Frame rate seen during the match (Steam can show it: Settings > In Game > performance monitor):",
                "Images par seconde vues pendant le match (Steam peut les afficher : Paramètres > En jeu) :")
            answer = input("> ").strip().replace(",", ".")
            try:
                if not 1 <= float(answer) <= 1000:
                    raise ValueError
            except ValueError:
                say("A number is needed, for example 60.", "Il faut un nombre, par exemple 60.")
                continue
            _run(parser.parse_args(["adjust", answer]))
        elif choice == "3":
            _run(parser.parse_args(["uninstall"]))
        elif choice == "4":
            return 0


def main(argv=None):
    global _french
    _french = _detect_french()
    parser = _parser()
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        try:
            return _menu(parser)
        except (EOFError, KeyboardInterrupt):
            return 0
    args = parser.parse_args(argv)
    if not args.command:
        parser.error("a command is needed")
    return _run(args)
