"""The few things that Windows and macOS do differently.

Both modules offer the same functions:

    app_data()               folder for the backups
    steam_roots()            folders where Steam may be installed
    epic_manifests()         folder where Epic Games lists the installed games
    game_running()           is the game open?
    graphics_card()          (name, dedicated memory in GB)
    screen()                 (width, height, refresh rate) of the main screen
    fastest_rate()           the highest refresh rate this screen offers, 0 if unknown
    preference(game, name)   a graphics preference of the game, None if it is not there yet
    set_preference(game, name, value)  change it; None removes it
"""
import sys

SCALE = "CustomTier.RenderScale"  # 1.0 is full size
FRAME_RATE = "CustomTier.FrameRate"
# Size of the game's image in pixels, and 1 when it follows the screen instead.
SIZE = ("Screenmanager Resolution Width", "Screenmanager Resolution Height")
USE_NATIVE = "Screenmanager Resolution Use Native"
# The Custom quality, with anti-aliasing (MSAA) disabled, as the game stores them.
CUSTOM = {"CurrentQualityTierSave": -1, "UnityGraphicsQuality": 4, "CustomTier.MSAAQuality": 1}

if sys.platform == "win32":
    from .windows import (
        app_data,
        epic_manifests,
        fastest_rate,
        game_running,
        graphics_card,
        preference,
        screen,
        set_preference,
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
        set_preference,
        steam_roots,
    )

IS_MAC = sys.platform == "darwin"

__all__ = ["CUSTOM", "FRAME_RATE", "IS_MAC", "SCALE", "SIZE", "USE_NATIVE", "app_data", "epic_manifests",
           "fastest_rate", "game_running", "graphics_card", "preference", "screen", "set_preference", "steam_roots"]
