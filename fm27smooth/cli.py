"""Command line, and the small menu shown when the program is opened with a double-click."""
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
    return Store(game.Game(args.game) if args.game else game.find(), args.backup)


def _need_closed():
    if system.game_running():
        raise SmoothError("Football Manager is open. Save, close it, then try again.")


def _fps(text):
    if not tuning.is_number(text) or not 20 <= float(text) <= 1000:
        raise SmoothError("A frame rate from 20 to 1000 is needed, for example 60.")
    return float(text)


def _this_computer(store):
    """Card, screen and frame rates already seen here. They are forgotten on another card or screen."""
    (card, memory), (width, height, rate) = system.graphics_card(), system.screen()
    computer = [card, width, height]
    if store.state.get("computer") != computer:
        store.state.update(computer=computer, seen=[])
    seen = {(p, s): fps for p, s, fps in store.state["seen"]}
    return (card, memory), (width, height, rate), seen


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
    extra = dict(item.partition("=")[::2] for item in args.set) if args.set else store.state.get("extra", {})
    tweaks.parse(extra)
    if args.scale is not None and not 0.25 <= args.scale <= 1:
        raise SmoothError("The 3D scale goes from 0.25 to 1.")
    profile, scale = args.profile, args.scale
    if profile is None or scale is None:
        (card, memory), (width, height, rate), seen = _this_computer(store)
        goal = _fps(args.fps or store.state.get("goal") or rate)
        store.state["goal"] = goal
        say("  %s, %d x %d, %d Hz" % (card, width, height, rate))
        speed = tuning.guess_speed(card, memory)
        if store.state["seen"]:
            *choice, fps = store.state["seen"][-1]
            speed = tuning.speed_from(choice, fps, width, height)
        chosen = tuning.choose(goal, speed, width, height, seen)
        profile, scale = profile or chosen[0], scale or chosen[1]
    _apply(store, profile, scale, extra, first=store.status() != "installed")
    say("Play a match, then come back and give the frame rate you saw.",
        "Joue un match, puis reviens donner le nombre d'images par seconde que tu as vu.")


def adjust(args):
    store, fps = _open_store(args), _fps(args.fps)
    if store.status() != "installed" or "profile" not in store.state:
        raise SmoothError("Turn it on first.")
    _, (width, height, rate), _ = _this_computer(store)
    goal = store.state["goal"] = _fps(args.goal or store.state.get("goal") or rate)
    now = store.state["profile"], round(system.preference(store.game, system.SCALE), 2)
    store.state["seen"] = [s for s in store.state["seen"] if (s[0], s[1]) != now] + [[*now, fps]]
    seen = {(p, s): f for p, s, f in store.state["seen"]}
    new = tuning.choose(goal, tuning.speed_from(now, fps, width, height), width, height, seen)
    if new != now:
        _apply(store, *new, store.state.get("extra", {}))
        if new not in seen:
            say("Play a match again, then give the new frame rate.", "Rejoue un match, puis donne le nouveau chiffre.")
            return
    store.save()
    if tuning.reached(goal, seen[new]):
        say("This is the best image for your goal.", "C'est la meilleure image pour ton objectif.")
    else:
        say("This computer cannot go faster: you have the best image at its highest speed.",
            "Cet ordinateur ne peut pas aller plus vite : tu as la meilleure image à sa vitesse maximale.")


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
    c.add_argument("--fps", help="frame rate you want (default: refresh rate of the screen)")
    c.add_argument("--profile", choices=tuning.ORDER, help="choose it yourself")
    c.add_argument("--scale", type=float, help="3D scale, 0.25 to 1")
    c.add_argument("--set", action="append", metavar="KEY=VALUE", help="change one setting (see: settings)")
    c.set_defaults(run=turn_on)
    c = commands.add_parser("adjust", help="choose again, from the frame rate seen in a match")
    c.add_argument("fps")
    c.add_argument("--goal", help="frame rate you want")
    c.set_defaults(run=adjust)
    commands.add_parser("off", help="put the original game files back").set_defaults(run=turn_off)
    commands.add_parser("status", help="is it on, and with which settings").set_defaults(run=status)
    commands.add_parser("settings", help="list every setting").set_defaults(run=settings)
    return p


def _run(args):
    try:
        args.run(args)
        return 0
    except SmoothError as e:
        print("\n%s" % e, file=sys.stderr, flush=True)
        return 1


def _ask(english, french):
    say(english, french)
    return input("> ").strip().strip('"').replace(",", ".")


def _find_game():
    """Options that lead to the game: none, or the folder given by the player."""
    try:
        game.find()
        return []
    except SmoothError as e:
        say(str(e).splitlines()[0])
    while True:
        folder = _ask("Drag the folder of the game into this window, then press Enter.",
                      "Fais glisser le dossier du jeu dans cette fenêtre, puis appuie sur Entrée.")
        try:
            game.Game(folder)
            return ["--game", folder]
        except SmoothError as e:
            say(str(e))


def _menu(parser):
    say("\nFM27 Smooth %s" % __version__)
    if system.IS_MAC:
        say("Mac: experimental, not tried on a real Mac yet.", "Mac : expérimental, pas encore essayé sur un vrai Mac.")
    where = _find_game()
    while True:
        store = _open_store(parser.parse_args([*where, "status"]))
        if store.status() == "installed":
            goal = "%d" % store.state["goal"] if "goal" in store.state else "-"
            say("\nON. Goal: %s frames per second. Profile: %s.\n" % (goal, store.state["profile"]),
                "\nACTIVÉ. Objectif : %s images par seconde. Profil : %s.\n" % (goal, store.state["profile"]))
            entries = [("Turn off", "Désactiver", _menu_off),
                       ("After a match: give the frame rate you saw",
                        "Après un match : donner les images par seconde vues", _menu_adjust),
                       ("Change the goal", "Changer l'objectif", _menu_on)]
        else:
            say("\nOFF. The game is in its original state.\n", "\nDÉSACTIVÉ. Le jeu est dans son état d'origine.\n")
            entries = [("Turn on", "Activer", _menu_on)]
        entries.append(("Quit", "Quitter", None))
        for number, (english, french, _) in enumerate(entries, 1):
            say("%d  %s" % (number, english), "%d  %s" % (number, french))
        choice = input("> ").strip()
        if not choice.isdigit() or not 1 <= int(choice) <= len(entries):
            continue
        action = entries[int(choice) - 1][2]
        if action is None:
            return 0
        _run(parser.parse_args([*where, *action(store)]))


def _menu_on(store):
    goal = store.state.get("goal") or system.screen()[2]
    answer = _ask("Frames per second you want (Enter: %d):" % goal, "Images par seconde voulues (Entrée : %d) :" % goal)
    return ["on", "--fps", answer or str(goal)]


def _menu_adjust(store):
    return ["adjust", _ask("Frames per second seen during the match:", "Images par seconde vues pendant le match :")]


def _menu_off(store):
    return ["off"]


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
    except SmoothError as e:
        print("\n%s" % e, file=sys.stderr, flush=True)
        return 1
