"""The few things that Windows and macOS do differently.

Both modules offer the same functions:

    app_data()               folder for the backups
    steam_roots()            folders where Steam may be installed
    epic_manifests()         folder where Epic Games lists the installed games
    game_running()           is the game open?
    graphics_card()          (name, dedicated memory in GB)
    screen()                 (width, height, refresh rate) of the main screen
    fastest_rate()           the highest refresh rate this screen offers, 0 if unknown
    preference(game, name, new)  read a graphics preference of the game (None: not there yet),
                             or set it when `new` is given
"""
import sys

SCALE = "CustomTier.RenderScale"  # 1.0 is full size
FRAME_RATE = "CustomTier.FrameRate"

if sys.platform == "win32":
    from .windows import (
        app_data,
        epic_manifests,
        fastest_rate,
        game_running,
        graphics_card,
        preference,
        screen,
        steam_roots,
    )
else:
    from .mac import (
        app_data,
        epic_manifests,
        fastest_rate,
        game_running,
        graphics_card,
        preference,
        screen,
        steam_roots,
    )

IS_MAC = sys.platform == "darwin"

__all__ = ["FRAME_RATE", "IS_MAC", "SCALE", "app_data", "epic_manifests", "fastest_rate", "game_running",
           "graphics_card", "preference", "screen", "steam_roots"]
