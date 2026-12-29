# How it works

`Install` puts three things in the game folder: BepInEx (the usual loader for mods of Unity games), the switch (`FM27Smooth.dll`), and lighter copies of the game's crowd and shaders. The copies are made on your computer from your own game files. No game file is changed, and none is in this repository.

While a match is shown and the switch is on, the module works in memory:

- the game's render settings are copied, the copy is made lighter and used instead (`Look.cs`)
- materials and spectators use the lighter copies (`Programs.cs`, `Crowd.cs`)
- the sun and the floodlights only draw shadows that can be seen in the stadium: the stands, the people, the goals and the ball (`Sun.cs`, `Scene.cs`)
- the game's automatic exposure is worked out again from a tiny copy of the image, so day and night keep the game's own brightness (`Exposure.cs`)
- the 3D resolution is chosen from the graphics card, the screen size and its refresh rate (`ImageSize.cs`), and lowered a little if a match is too heavy
- in 4K, Unity draws a full-screen game in its own picture and then copies it to the screen's picture. That copy is skipped (`Direct.cs`)

Outside the match, two waits of the game are cut (`Waits.cs`):

- the card shown after Continue stays at least 3 seconds, even when the work is over. It now closes once the data has arrived and the screens have been still for half a second. The game works out the same things as before
- the opening videos are passed the way a key press does, once they've all been watched a first time

The game gets its own settings back just before it changes them (`Changes.cs`). Turning the switch off puts back everything the game had. After five errors the module does it by itself and stops until the next start.

## Measurements

One PC (Radeon 780M, Ryzen 7 8845HS, 160 Hz), full stands, no generated frames, switch off and then on.

| Match | Off | On |
| --- | --- | --- |
| 4K, High, at night | 9 to 10 | 154 to 159 |
| 4K, High, by day | 8 | 142 to 160 |
| 4K, Sharper Image, by day | 8 | 124 to 133 |
| 4K, a match played live | 9 | 137 to 159 |
| 1080p, High | 24 | 149 to 156 |
| 1080p, Balanced | 40 | 154 |

Speeds of other cards in `cards.py` are estimates. To set the resolution yourself, use Render Scale in Custom, or `RenderScale` in `BepInEx\config\fm27smooth.cfg` for every level. `ShorterWaits` and `SkipIntro` are in the same file.

Waits, with FM27 Smooth on and off:

| Wait | Off | On |
| --- | --- | --- |
| From starting the game to its menu | 59 to 61 s (3 tries) | 30 to 31 s (3 tries) |
| Cards after Continue, 14 days, small save | 24.2 s (3 tries) | 8.1 s (3 tries) |
| Cards after Continue, 7 days, large save | 14.0 s (2 tries) | 7.2 s (2 tries) |

A fourth start with it on, after the PC had been idle for hours, took 47 s: Windows needed 16 s more before the mod was even loaded. The videos themselves took 11 s instead of 39, as in the other tries.

## Where to look

| Folder | What it holds |
| --- | --- |
| `button/` | the module loaded by the game, in C# |
| `drawing/` | our two drawing programs, in HLSL |
| `fm27smooth/` | what `Install` and `Uninstall` run, in Python |
| `packaging/` | builds the download |
| `tests/` | `python -m unittest` |

`shaders.json` says which parts of the game's shaders are skipped: for each one its checksum, positions, and a few rewritten instructions. The only whole programs inside are the two from `drawing/`, and the [tests](../.github/workflows/test.yml) compile them again to check.

If the game was updated and a file is no longer the one known, that part is left out and the rest still works.

## The download

It holds readable scripts, Python from python.org, BepInEx from builds.bepinex.dev (both untouched), and `FM27Smooth.dll`. The [build](../.github/workflows/build.yml) checks where each one comes from and scans everything with Microsoft Defender.

`FM27Smooth.dll` can't be built on GitHub, because that needs files BepInEx makes from the game. To build it yourself, start the game once with BepInEx, then:

```
cd button
dotnet build -c Release -p:GameDir="C:\...\Football Manager 27"
```

To run the tests on real game files, set `FM27_ORIGINALS` to a folder with an original copy of the game. Never add a game file here: they belong to Sports Interactive.
