# How it works

`Install` puts three things in the game folder: BepInEx (the usual loader for mods of Unity games), the switch (`FM27Smooth.dll`), and lighter copies of the game's crowd and shaders. The copies are made on your computer from your own game files. No game file is changed, and none is in this repository.

While a match is shown and the switch is on, the module works in memory:

- the game's render settings are copied, the copy is made lighter and used instead (`Look.cs`)
- materials and spectators use the lighter copies (`Programs.cs`, `Crowd.cs`)
- the floodlights only draw the shadows of the people near the pitch, the goals and the ball (`Scene.cs`)
- the 3D resolution is chosen from the graphics card, the screen size and its refresh rate (`ImageSize.cs`)
- in 4K, Unity draws a full-screen game in its own picture and then copies it to the screen's picture. That copy is skipped (`Direct.cs`)

Turning the switch off puts back everything the game had. After five errors the module does it by itself and stops until the next start.

## Measurements

One PC (Radeon 780M, Ryzen 7 8845HS, 160 Hz), 4K, replay of a night match with full stands, no generated frames.

| Settings | fps |
| --- | --- |
| Original game, High | 9 to 10 |
| Original game, Custom with everything low, Render Scale 50% | 52 |
| Switch on, Render Scale 50% (1080p) | 159 |
| Switch on, 60% | 137 |
| Switch on, 67% | 123 |
| Switch on, 75% | 107 |
| Switch on, 100% | 75 |

Speeds of other cards in `cards.py` are estimates. To set the resolution yourself, use Render Scale in Custom, or `RenderScale` in `BepInEx\config\fm27smooth.cfg` for every level.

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
