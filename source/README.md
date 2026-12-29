# How it works, tests and measurements

All measured on one PC (Radeon 780M, Ryzen 7 8845HS, 160 Hz), same replay of a night match, full stands, no generated frames.

| Output | Settings | 3D scale | fps |
| --- | --- | --- | --- |
| 4K | original game, High | 100% | 10 |
| 4K | `fast` (chosen by itself) | 50% | 158-160 |
| 1080p | original game, Custom already lowered | 100% | 58 |
| 1080p | `fast` (chosen by itself) | 100% | 164 |
| 1080p | `balanced` | 100% | 150 |
| 1080p | `quality` | 100% | 66 |

## Command line

`Install` and `Uninstall` just run the commands `on` and `off`. For more control, open a terminal in the extracted folder, go to `app`, and use `..\python\python run.py` (Windows) or `python3 run.py` (Mac):

```
run.py on                               chosen for this computer
run.py on --profile quality --scale 0.8
run.py on --set grass_distance=20       one setting changed
run.py status
run.py settings                         every setting, with its range
run.py off
```

`--game "D:\...\Football Manager 27"` goes before the command, if the game is not found.

From this `source` folder, `python -m fm27smooth` does the same with Python 3.9 or later. Nothing else has to be installed.

## How it chooses

There are three profiles, from the best image to the lightest: `quality`, `balanced` and `fast`. Each works with a 3D scale from 40% to 100%. The program knows about how long each combination takes on the test PC, and how much faster or slower your graphics card should be. It takes the image size chosen in the game and the best image that should reach the refresh rate of your screen, and keeps the 3D image at 1440p or more as long as it can.

This is an estimate: only one card was measured. If it guessed wrong, change Render Scale in the game's preferences.

## If something looks off

- The image looks cut in two when the camera moves: set the frame rate to Automatic in the game. Matches will be a little slower.
- It's still not smooth: check that Windows uses the full refresh rate of your screen (Settings > System > Display > Advanced display). An overlay like Discord's can also slow the game down.
- The install stops or fails: it needs about 1.5 GB of free memory.

## What made the difference

I changed one thing at a time on the test PC (Radeon 780M, 4K, 3D scale 50%, night match). Some of these only apply to `fast` and `balanced`.

- Stewards and photographers cost more than the whole crowd. They have 13,000 triangles each. With about 2,200 and no shadow, that's around 8 fps back.
- The pitch reads a lot of textures and computes every light for each pixel. With a lighter version and lighter edge smoothing it went from about 97 to 118 fps.
- Unity's "resident drawer" sorted every object in the stadium again for each frame. Without it the image is identical and it goes from 135 to 142 fps.
- Edge smoothing now takes about 0.5 ms per frame instead of 0.85, and the glow 0.2 instead of 0.57.
- The scene was drawn an extra time just for depth, so that pass is skipped.
- Only one reflection probe is left, and decals use a cheaper technique.
- With the frame rate on Automatic the game waits for the screen. Setting it above the refresh rate removes the wait.

Things that didn't work: forcing depth priming (the crowd disappears), removing trees and buildings (the match crashes), turning off the lighting mode (black image). Fewer triangles in the crowd changed almost nothing.

## What it changes in the files

- Values are changed in place in the game's own files, for the Custom quality level where the setting belongs to a level. The crowd, pitch and floodlight changes apply to every level.
- Fields are found by name through Unity's type trees. The two files without names are checked against the original values. Anything unexpected stops the install before the first write.
- Bundles are rebuilt block by block; the matching checksum in the game's catalog is updated.
- Originals are kept in `%LOCALAPPDATA%\FM27Smooth` on Windows and `~/Library/Application Support/FM27Smooth` on a Mac (about 600 MB). Every change starts from them. If a write fails, the files already written go back.
- The lighter shaders are described in `shaders.json`: for each program, its checksum and the instructions replaced by "do nothing". It holds positions and a few rewritten instructions, no game code. Shaders are different on a Mac, so this part is left out there, with the settings that depend on it.
- The game's filter for colour-blind players is left alone.
- The quality level (Custom), anti-aliasing, the 3D scale and the frame rate are the game's own preferences (the registry on Windows). Turning off puts the previous ones back.

## Where to look in the code

| File | What it does |
| --- | --- |
| `cli.py` | the commands |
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
