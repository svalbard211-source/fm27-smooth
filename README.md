<p align="center"><img src="docs/banner.jpg" alt="FM27 Smooth: smoother 3D matches on the PC you already have"></p>

<p align="center">
  <a href="../../releases/latest"><b>Download</b></a> ·
  <a href="#install">Install</a> ·
  <a href="#is-it-safe">Is it safe?</a> ·
  <a href="docs/DETAILS.md">How it works</a> ·
  <a href="README.fr.md">Français</a>
</p>

FM27 Smooth lightens what Football Manager 27 draws during a 3D match: floodlights, reflections, shadows, pitch, distant crowd. **One file to open to turn it on, one to turn it off. Nothing to type.** It aims for all the frames your screen can show, with the best image that allows it.

## What it gives

One PC so far: Radeon 780M (graphics built into the processor), Ryzen 7 8845HS, 160 Hz screen, the same night match replay each time. These are real frames, not generated ones, with a full crowd.

| Setting | Output | 3D scale | Frames per second |
| --- | --- | --- | --- |
| Original game, High quality | 4K | 100% | 10 |
| Before (only the crowd lightened) | 4K | 50% | 34-37 |
| FM27 Smooth on, chosen by itself | 4K | 50% | **156-159** |
| Same, `balanced` profile | 4K | 100% | 63 |
| Same, `quality` profile | 4K | 50% | 60 |

Your numbers will differ. [Share them](../../issues/new/choose): no other computer has been measured yet, nor a day match.

**What you lose.** A fast graphics card loses little: shadows on the crowd and grass blades in the distance (`quality` profile). A slower one also loses reflections and the shadows that floodlights cast in the stands, while players keep theirs (`balanced`). The lightest profile, `fast`, also draws a coarser glow around lights and loses some sharpness on edges. Results, tactics and saves are not touched.

## Install

Save and close Football Manager first. There is nothing to set in the game.

### Windows

1. Download **FM27-Smooth-Windows.zip** from the [latest release](../../releases/latest).
2. Right-click it > **Extract All**.
3. In the extracted folder, open **Turn on**. It takes a few minutes, then tells you when it is done.

It keeps the original files (600 MB) and needs about 1.5 GB of memory while it works.

### Mac (experimental)

Written for the Mac version, but **not tried on a real Mac with the game yet**. If the files are not the ones expected, it stops without changing anything.

1. Install [Python](https://www.python.org/downloads/) if your Mac does not have it.
2. Download **FM27-Smooth-Mac.zip** from the [latest release](../../releases/latest) and open it.
3. Open **Turn on**. If macOS blocks it: **System Settings > Privacy & Security > Open Anyway**.

The gain should be smaller than on Windows: the lighter pitch and crowd shaders only exist for Windows.

## Then

- **Sharper or faster?** Move **Render Scale** in the game's own preferences. That is the only setting you need.
- **Turn it off:** close the game and open **Turn off**. The original files return, checked byte for byte.
- **Want much of the original look back for a while?** Choose the **High** quality in the game, then **Custom** to be smooth again. No restart needed.
- **Check that Windows uses the full speed of your screen:** Settings > System > Display > Advanced display. FM27 Smooth tells you if it does not.
- **If the image looks cut in two when the camera moves**, set the frame rate to **Automatic** in the game. The tearing goes away, and matches will be a little slower.

Steam can also bring the original files back: right-click the game > **Properties** > **Installed Files** > **Verify integrity of game files**.

## Is it safe?

You don't have to take our word for it. Everything can be read and checked.

- **Nothing hidden.** The download holds readable Python scripts. On Windows it also holds Python itself, exactly as published and signed by the Python Software Foundation.
- **No administrator rights, no Internet access, nothing left running.** It changes game files (21 at most) and four graphics preferences of the game (quality, anti-aliasing, 3D scale and frame rate), and keeps the originals.
- **It checks before it writes.** An unknown game version or a file changed by another mod stops it. If a write fails, the files already changed go back.
- **Built in public.** GitHub builds each download from this code, checks the signatures and scans it with Microsoft Defender. `SHA256SUMS.txt` lets you check your copy.
- **You may still see a warning.** Windows and macOS warn about scripts downloaded from the Internet that carry no paid signature. If your antivirus names a threat, don't bypass it: [tell us](../../issues/new/choose).

The code was written with the help of an AI (Claude), then tested on copies of the real game files. [How it is tested](docs/DETAILS.md#tests).

## Good to know

- **It is unofficial and changes the game's files on your computer.** The game's license agreement may not allow it. Your choice, your risk.
- **After a game update**, open **Turn on** again.
- **Other mods** that replace the same files (stadium or crowd packs, for example) don't mix with it.
- Made for the Steam version, built on Unity 6000.3.18f1. The Epic Games version should be found too, but has not been tried.
- No game file is in this repository, and none may be added.

MIT license. Not affiliated with Sports Interactive or SEGA.
