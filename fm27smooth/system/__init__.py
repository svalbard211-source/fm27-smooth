"""The few things that Windows and macOS do differently.

Both modules offer the same functions:

    app_data()               folder for the backups
    steam_roots()            folders where Steam may be installed
    epic_manifests()         folder where Epic Games lists the installed games
    game_running()           is the game open?
    graphics_card()          (name, dedicated memory in GB)
    screen()                 (width, height, refresh rate) of the main screen
    render_scale(game, new)  read the 3D scale of the game, or set it when `new` is given
"""
import sys

if sys.platform == "win32":
    from .windows import app_data, epic_manifests, game_running, graphics_card, render_scale, screen, steam_roots
else:
    from .mac import app_data, epic_manifests, game_running, graphics_card, render_scale, screen, steam_roots

IS_MAC = sys.platform == "darwin"

__all__ = ["IS_MAC", "app_data", "epic_manifests", "game_running", "graphics_card", "render_scale",
           "screen", "steam_roots"]
