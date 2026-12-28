# Details

## Command line

```
FM27-Smooth.exe install                          chosen for this PC
FM27-Smooth.exe install --profile fast --scale 0.6
FM27-Smooth.exe install --profile fast --set grass_distance=20 --set floodlights=8
FM27-Smooth.exe adjust 72 --target 120
FM27-Smooth.exe status
FM27-Smooth.exe settings                         every setting, with its range
FM27-Smooth.exe uninstall
```

`--game "D:\...\Football Manager 27"` goes before the command, if the game is not found.

With Python 3.11 or later, no download is needed: `python -m fm27smooth` from this folder does the same. There is nothing else to install.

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
- Originals are kept in `%LOCALAPPDATA%\FM27Smooth` (up to 180 MB). Every install starts from them. If a write fails, the files already written go back.
- The 3D scale is the game's own Custom setting, stored in the registry.

The first settings (`install` with no profile) are a guess from the name and memory of the card. `adjust` is what fits them to your PC.

## Tests

```
python -m unittest                                         no game needed
set FM27_ORIGINALS=C:\path\to\a\copy\of\the\original\game
python -m unittest tests.test_game_files                   on a copy of the real files
```

Never add a game file to this repository: they belong to Sports Interactive.
