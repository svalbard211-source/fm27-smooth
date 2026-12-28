# FM27 Smooth

**A smoother 3D match for Football Manager 27, on the PC you already have.**

It lightens what FM27 draws during a match (floodlights, reflections, shadows, pitch, distant crowd), picks settings for your graphics card and screen, and can put everything back at any time.

## Measured

One PC so far: Radeon 780M (graphics built into the processor), Ryzen 7 8845HS, same match replay each time. These are real frames, not generated ones.

| Setting | Output | 3D scale | Frames per second |
| --- | --- | --- | --- |
| Game files with only the lighter crowd | 4K | 50% | 34-37 |
| `quality` profile | 4K | 50% | 48-49 |
| `fast` profile | 4K | 50% | 83-86 |
| `fast` profile | 1440p | 75% | 94-97 |

Your numbers will differ. No other graphics card has been measured yet: [share yours](../../issues).

**What you lose.** `quality`: shadows on the crowd, some spectators, grass blades in the distance. `fast`: also reflections, soft shadows and some contrast on the pitch. The match itself (results, tactics, save) is not touched.

## Install

1. Save and close Football Manager.
2. Download **[FM27-Smooth.exe](../../releases/latest)** (under *Assets*) and open it. If Windows says "protected your PC", click **More info**, then **Run anyway**: the program is not signed.
3. Type **1**, then Enter.
4. In the game's preferences, set the graphics quality to **Custom** and the frame rate to **Automatic**.

If it asks you to set Custom first, do step 4, close the game, and start again at step 2.

## Fit it to your PC

Play a match and look at the frame rate (Steam can show it). Open FM27 Smooth again, type **2** and give that number. It compares it with your screen's refresh rate, then moves one step: lighter if it is too slow, sharper if there is room. Repeat until it says there is nothing to change.

## Go back

Close the game, open FM27 Smooth, type **3**. The original files return, checked byte for byte.

You can also use Steam: right-click the game > **Properties** > **Installed Files** > **Verify integrity of game files**.

## Before you start

- **This changes the game's files on your PC.** It is unofficial, and the game's license agreement may not allow it. Your choice, your risk.
- **After a game update**, install again. If the update changed the files too much, the program stops without writing anything.
- **Other mods** that replace the same files (stadium or crowd packs, for example) will not mix with it: the program refuses rather than overwrite them.
- Windows and the Steam version only. Tested with the version of FM27 built on Unity 6000.3.18f1.
- No game file is in this repository. The program only edits the copy you own. It sends nothing over the Internet.

Want to change one setting, or see how it works? [Details](docs/DETAILS.md).

MIT license. Not affiliated with Sports Interactive or SEGA.

[Version française](README.fr.md)
