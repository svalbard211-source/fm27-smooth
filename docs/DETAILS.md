# Details

## Command line

On Windows, open a terminal in the extracted folder. On a Mac, write `"./FM27 Smooth.command"` instead.

```
"FM27 Smooth.bat" on                               for the refresh rate of your screen
"FM27 Smooth.bat" on --fps 60                      for another goal
"FM27 Smooth.bat" on --profile fast --scale 0.6    chosen by hand
"FM27 Smooth.bat" on --set grass_distance=20       one setting changed, kept until the next --set
"FM27 Smooth.bat" adjust 72                        after a match at 72 frames per second
"FM27 Smooth.bat" status
"FM27 Smooth.bat" settings                         every setting, with its range
"FM27 Smooth.bat" off
```

`--game "D:\...\Football Manager 27"` goes before the command, if the game is not found.

From a copy of this repository, `python -m fm27smooth` does the same with Python 3.9 or later. Nothing else has to be installed.

## How it chooses

There are three profiles, from the best image to the lightest: `quality`, `balanced` and `fast`. Each works with a 3D scale from 40% to 100%. The program knows about how long each combination takes on the test PC, and takes the first one that should reach your goal, starting from the best image. It keeps the 3D image at 1440p or more as long as it can.

The first time, the speed of your computer is a guess from the name and memory of the card. The frame rate you give after a match replaces it, and measured numbers always win over the estimate. If even the lightest settings miss the goal, often because of the processor, it returns to the best image among the fastest ones.

## What made the difference

Found by changing one thing at a time on the test PC (Radeon 780M, 4K output, 3D scale 50%, night match):

- **Reflection probes and decals.** `fast` keeps one reflection probe, and the lighter technique for pitch and stadium decals.
- **The depth-only first pass.** The scene was drawn once just for depth.
- **The pitch and its shaders.** The pitch reads many textures and computes every light for each pixel. The lighter version keeps the colours: from about 97 to about 118 frames per second, together with lighter edge smoothing.
- **Stewards and photographers.** They cost more than the whole crowd: 13,000 triangles each, now about 2,200, with no shadow. About 8 frames per second.
- **The resident drawer.** The processor sorted every object of the stadium again for each image. Turning it off changes nothing on screen: from 135 to 142.
- **Vertical sync.** "Automatic" waits for the screen. A frame rate above the screen's own removes that wait.
- **Edge smoothing and glow.** Together they took about 1 millisecond per image. The lighter smoothing takes about 0.5 instead of 0.85, and `fast` turns the glow off.

Tried and left out: turning off the lighting mode (black image), forcing depth priming (the crowd disappears), removing trees and buildings (the match crashes), fewer triangles in the crowd (no gain).

An overlay such as Discord's can also slow the game down: it stops Windows from showing the image directly.

## How it works

- Values are changed in place in the game's own files, for the **Custom** quality level where the setting belongs to a level. The crowd, pitch and floodlight changes apply to every level.
- Fields are found by name through Unity's type trees. The two files without names are checked against the original values. Anything unexpected stops the install before the first write.
- Bundles are rebuilt block by block; the matching checksum in the game's catalog is updated.
- Originals are kept in `%LOCALAPPDATA%\FM27Smooth` on Windows and `~/Library/Application Support/FM27Smooth` on a Mac (about 600 MB). Every install starts from them. If a write fails, the files already written go back.
- The lighter shaders are described in `shaders.json`: for each program, its checksum and the instructions replaced by "do nothing". It holds positions and a few rewritten instructions, no game code. Shaders are different on a Mac, so this part is left out there, with the settings that depend on it.
- The game's filter for colour-blind players is left alone.
- The 3D scale is the game's own Custom setting, stored with its preferences (the registry on Windows).

## Where to look in the code

| File | What it does |
| --- | --- |
| `cli.py` | menu and commands |
| `tuning.py`, `profiles.json` | choice of the settings |
| `game.py`, `system/` | finds the game, reads the screen and graphics card |
| `store.py` | the only file that writes in the game folder: backup, install, undo |
| `tweaks.py` | what each setting changes |
| `shaders.py`, `shaders.json` | which parts of the shaders are skipped |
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
