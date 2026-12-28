<p align="center"><img src="docs/banner.jpg" alt="FM27 Smooth"></p>

[Download](../../releases/latest) · [Version française](README.fr.md) · [Technical details](docs/DETAILS.md)

FM27 Smooth makes 3D matches run faster in Football Manager 27. It's a small script that edits the game's graphics files so your PC has less to draw during a match. It picks the settings for your graphics card and screen, and it can put the original files back.

I've only measured it on one PC so far, a mini PC with no real graphics card (Radeon 780M, Ryzen 7 8845HS, 160 Hz screen). Same night match replayed each time, full stands, no generated frames:

| | Before | After |
| --- | --- | --- |
| 4K | 10 fps (High) | about 160 fps |
| 1080p | 58 fps (Custom, already lowered) | 164 fps |

In 4K the match is drawn at half resolution and then enlarged, which is a big part of the gain. In 1080p it stays at full resolution.

The image does take a hit. On a slow card like this one the stands are flatter and brighter, edges are rougher (look at the stairs), and in 4K the text on the ad boards gets blurry. Faster cards keep more of the original look. If you try it, [tell me what you get](../../issues/new/choose), I'd like numbers from other PCs.

## Install on Windows

1. Close the game.
2. Download `FM27-Smooth-Windows.zip` from the [latest release](../../releases/latest) and extract it.
3. Open `Turn on` in the extracted folder and wait a few minutes.

You'll need about 600 MB of disk space, because it keeps a copy of the original files.

To remove it, close the game and open `Turn off`. If you've lost the folder, "Verify integrity of game files" in Steam does the same for the game files.

If you want a sharper image or a bit more speed, change Render Scale in the game's preferences. After a game update, run `Turn on` again.

## Mac

There is a Mac version but nobody has tried it with the game yet, so expect surprises. You need [Python](https://www.python.org/downloads/), then it works the same way with `FM27-Smooth-Mac.zip`. macOS will probably block it the first time: go to System Settings > Privacy & Security > Open Anyway. The gain should be smaller than on Windows.

## Before you install

- It's unofficial and it modifies the game's files, which the license agreement may not allow. That's your call.
- It doesn't touch your saves, tactics or match results.
- It won't mix with mods that replace the same files, like some stadium or crowd packs. If it finds a file it doesn't recognise, it stops and leaves the game alone.
- Windows may warn you because the scripts aren't signed. They're plain Python, so you can read them, and the zip is built by GitHub from this code. If your antivirus names an actual threat, don't ignore it, [open an issue](../../issues/new/choose).
- It was made for the Steam version. Epic should work too but I haven't tried.

Most of the code was written with Claude, an AI, and tested on copies of the real game files.

MIT license. Not affiliated with Sports Interactive or SEGA.
