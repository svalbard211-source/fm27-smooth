# Details

## Command line

On Windows, open a terminal in the extracted folder. On a Mac, write `"./FM27 Smooth.command"` instead.

```
"FM27 Smooth.bat" install                          chosen for this computer
"FM27 Smooth.bat" install --profile fast --scale 0.6
"FM27 Smooth.bat" install --profile fast --set grass_distance=20 --set floodlights=8
"FM27 Smooth.bat" adjust 72 --target 120
"FM27 Smooth.bat" status
"FM27 Smooth.bat" settings                         every setting, with its range
"FM27 Smooth.bat" uninstall
```

`--game "D:\...\Football Manager 27"` goes before the command, if the game is not found.

From a copy of this repository, `python -m fm27smooth` does the same with Python 3.9 or later. Nothing else has to be installed.

### Fewer spectators

Every profile draws the full crowd. If you still need speed, `--set crowd_attendance=0.75` leaves a quarter of the spectators out. Only the picture changes: the attendance shown by the game stays the same.

## What made the difference

Found by changing one thing at a time on the test PC (Radeon 780M):

- **Floodlights and reflection probes.** The match scene has 8 floodlights and a stack of reflection probes, computed for every pixel. `fast` keeps two stronger lights and one probe.
- **Pitch and stadium decals.** The automatic technique costs far more than the lighter one, which keeps the colours.
- **The depth-only first pass.** The scene was drawn once just for depth. Skipping it: from 84-89 to 94-97 frames per second at 1440p.
- **Distant crowd.** About 340 triangles for a spectator a few pixels tall. The far models now have about a third of that.

Tried and left out, because the image broke: turning off the lighting mode (black image) and forcing depth priming (the crowd disappears).

## How it works

- Values are changed in place in the game's own files, for the **Custom** quality level where the setting belongs to a level. The crowd, pitch and floodlight changes apply to every level.
- Fields are found by name through Unity's type trees. The two files without names are checked against the original values. Anything unexpected stops the install before the first write.
- Bundles are rebuilt block by block; the matching checksum in the game's catalog is updated.
- Originals are kept in `%LOCALAPPDATA%\FM27Smooth` on Windows and `~/Library/Application Support/FM27Smooth` on a Mac (up to 180 MB). Every install starts from them. If a write fails, the files already written go back.
- The 3D scale is the game's own Custom setting, stored with its preferences (the registry on Windows).

The first settings (`install` with no profile) are a guess from the name and memory of the card. `adjust` is what fits them to your PC.

## Where to look in the code

| File | What it does |
| --- | --- |
| `cli.py` | menu and commands |
| `tuning.py`, `profiles.json` | choice of the settings |
| `game.py`, `system/` | finds the game, reads the screen and graphics card |
| `store.py` | the only file that writes in the game folder: backup, install, undo |
| `tweaks.py` | what each setting changes |
| `bundle.py`, `serialized.py`, `mesh.py` | read and write Unity's file formats |

## The downloads

`packaging/build.py` puts the scripts in a ZIP and, for Windows, adds the "embeddable package" from python.org without changing it. The same sources always give the same ZIP, so anyone can build it again and compare. The [build steps](../.github/workflows/build.yml) refuse a Windows program that is not signed by the Python Software Foundation or Microsoft, scan the result with Microsoft Defender, then open it on Windows and on a Mac.

## Tests

```
python -m unittest                                         no game needed
set FM27_ORIGINALS=C:\path\to\a\copy\of\the\original\game
python -m unittest tests.test_game_files                   on a copy of the real files
```

The first set runs on Windows and macOS after every change: compression, file formats, failed writes, unknown files, choice of the settings, and that no network module is used. The second installs each profile on a copy of the Windows game, reads every changed file again, uninstalls, and compares with the originals byte for byte. It cannot run in public, since game files must not be shared.

Never add a game file to this repository: they belong to Sports Interactive.
