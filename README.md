<p align="center"><img src="docs/banner.jpg" alt="FM27 Smooth: smoother 3D matches on the PC you already have"></p>

<p align="center">
  <a href="../../releases/latest"><b>Download</b></a> ·
  <a href="#install">Install</a> ·
  <a href="#is-it-safe">Is it safe?</a> ·
  <a href="docs/DETAILS.md">How it works</a> ·
  <a href="README.fr.md">Français</a>
</p>

FM27 Smooth lightens what Football Manager 27 draws during a 3D match: floodlights, reflections, shadows, pitch, distant crowd. **You say how many frames per second you want, it looks for the best image that reaches them.** One key turns it on, one key turns it off.

## What it gives

One PC so far: Radeon 780M (graphics built into the processor), Ryzen 7 8845HS, 160 Hz screen, the same night match replay each time. These are real frames, not generated ones, with a full crowd.

| Setting | Output | 3D scale | Frames per second |
| --- | --- | --- | --- |
| Before (only the crowd lightened) | 4K | 50% | 34-37 |
| Goal of 160 (`fast` profile) | 4K | 50% | **about 160** |

Your numbers will differ. [Share them](../../issues/new/choose): no other computer has been measured yet, nor a day match.

**What you lose.** A low goal costs little: shadows on the crowd and grass blades in the distance (`quality` profile). A higher one also removes reflections and the shadows that floodlights cast in the stands, while players keep theirs (`balanced`). The highest removes the glow around lights and some sharpness on edges (`fast`), then lowers the 3D scale. Results, tactics and saves are not touched.

## Install

First, in the game's preferences: graphics quality **Custom**, anti-aliasing **Disabled**. Then save and close Football Manager.

### Windows

1. Download **FM27-Smooth-Windows.zip** from the [latest release](../../releases/latest).
2. Right-click it > **Extract All**.
3. Open **FM27 Smooth** in the extracted folder and type **1** to turn it on.
4. Type the number of frames per second you want, or just press Enter for the most your screen can show.

It takes a few minutes, 600 MB of disk space for the originals, and about 1.5 GB of memory while it works.

### Mac (experimental)

Written for the Mac version, but **not tried on a real Mac with the game yet**. If the files are not the ones expected, it stops without changing anything.

1. Install [Python](https://www.python.org/downloads/) if your Mac does not have it.
2. Download **FM27-Smooth-Mac.zip** from the [latest release](../../releases/latest) and open it.
3. Open **FM27 Smooth**. If macOS blocks it: **System Settings > Privacy & Security > Open Anyway**.
4. Type **1** to turn it on, then the number of frames per second you want.

The gain should be smaller than on Windows: the lighter pitch and crowd shaders only exist for Windows.

## Use it

Open **FM27 Smooth** again whenever you want. The game must be closed.

| Type | What it does |
| --- | --- |
| **1** | Turn it off. The original files return, checked byte for byte. |
| **2** | After a match, give the frame rate you saw (Steam can show it). It corrects its first guess with your real number, and tells you when nothing is left to change. |
| **3** | Change the number of frames per second you want. |

- **Restart the game after changing a graphics preference.** Until then, matches run slower (142 frames per second fell to 119 in our test).
- **If the image looks cut in two when the camera moves**, set the frame rate to **Automatic** in the game. The tearing goes away, and matches will be a little slower.

Steam can also bring the original files back: right-click the game > **Properties** > **Installed Files** > **Verify integrity of game files**.

## Is it safe?

You don't have to take our word for it. Everything can be read and checked.

- **Nothing hidden.** The download holds readable Python scripts. On Windows it also holds Python itself, exactly as published and signed by the Python Software Foundation.
- **No administrator rights, no Internet access, nothing left running.** It changes game files (21 at most) and two game preferences (3D scale and frame rate), and keeps the originals.
- **It checks before it writes.** An unknown game version or a file changed by another mod stops it. If a write fails, the files already changed go back.
- **Built in public.** GitHub builds each download from this code, checks the signatures and scans it with Microsoft Defender. `SHA256SUMS.txt` lets you check your copy.
- **You may still see a warning.** Windows and macOS warn about scripts downloaded from the Internet that carry no paid signature. If your antivirus names a threat, don't bypass it: [tell us](../../issues/new/choose).

The code was written with the help of an AI (Claude), then tested on copies of the real game files. [How it is tested](docs/DETAILS.md#tests).

## Good to know

- **It is unofficial and changes the game's files on your computer.** The game's license agreement may not allow it. Your choice, your risk.
- **After a game update**, turn it on again.
- **Other mods** that replace the same files (stadium or crowd packs, for example) don't mix with it.
- Made for the Steam version, built on Unity 6000.3.18f1. The Epic Games version should be found too, but has not been tried.
- No game file is in this repository, and none may be added.

MIT license. Not affiliated with Sports Interactive or SEGA.
