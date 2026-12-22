# demo-polish - a Claude skill

Turns a raw screen recording into a demo that is easy to follow. It shows where the user taps
or clicks, speeds up slow parts, cuts repeats, brightens dim footage and
compresses the file to the size you need.

The recording doesn't need any touch data: Claude works the taps out from what the screen does (a button
changes color, a page starts loading), confirms each one by looking at the frames, then
draws the circles.

After a first look at the video, Claude shows a card where you select the changes you want:

- **Show taps**
- **Speed up slow parts** (typing, waiting, scrolling)
- **Cut repeats**
- **Brighten**, when the recording is dim
- **File size**: best quality, a smaller file, or a target such as under 18 MB for email. You
  can type your own target

It only makes the changes you select, and keeps the sound in sync with the edit.

## Install

| You use | How |
|---|---|
| **Claude desktop app** | **Settings > Customize > Plugins > + Add** > add the marketplace `ffrachon/ai-skills`, then install **demo-polish** from the list |
| **Claude Code in a terminal** | `/plugin marketplace add ffrachon/ai-skills`, then `/plugin install demo-polish@ai-skills` |
| **claude.ai in a browser** | Download [`demo-polish.skill`](../../dist/demo-polish.skill) and upload it under **Settings > Customize > Skills** |

More detail and fallbacks: the [dev-pc-tuning install notes](../dev-pc-tuning/README.md#install)
apply here too, with the skill name changed.

## Requirements

**Claude app or browser:** normally nothing to install. Claude runs the scripts in its own
workspace and adds Python packages there if one is missing.

**Claude Code on your computer:** the scripts run on your machine, so it needs:

- **ffmpeg** with H.264 support, to read and write the video
- **Python 3.8 or newer**
- **OpenCV and NumPy** (Python packages), to find the taps and draw the circles

| System | Install ffmpeg and Python | Then |
|---|---|---|
| Windows | `winget install Gyan.FFmpeg` and `winget install Python.Python.3.12`, then open a new terminal | `py -m pip install opencv-python-headless numpy` |
| Mac | `brew install ffmpeg python` | see the virtual environment below |
| Debian, Ubuntu | `sudo apt install ffmpeg python3 python3-venv` | see the virtual environment below |

Recent Homebrew and Debian/Ubuntu versions of Python refuse direct installs ("externally
managed environment"), so use a virtual environment there:

```bash
python3 -m venv ~/.venvs/demo-polish
~/.venvs/demo-polish/bin/python -m pip install opencv-python-headless numpy
```

and tell Claude to run the scripts with `~/.venvs/demo-polish/bin/python`.

You don't have to do this in advance. The first time you use the skill, Claude runs
`scripts/check.py`, which installs nothing. If something is missing, Claude shows you the
command for your system and asks before installing it.

## Use

Attach a screen recording and ask, for example: *"Show where I'm tapping in this video"* or
*"Make this demo shorter, remove the repeats and add circles on the taps."*

## Limits

- The circles are worked out, not recorded. The control is reliable; the exact finger
  position is an estimate.
- A tap that changes nothing on screen can't be found.
- A very small target for a long video makes text softer, or can be impossible. Claude tells
  you if the target wasn't met.
- Swipes and keyboard keys are not marked.
- Recordings can show private things (notifications, names, keys). Claude is told to point
  them out, but watch the result yourself before you share it.

## Folder layout

```
.claude-plugin/plugin.json      plugin manifest
skills/demo-polish/             the skill
  SKILL.md                      workflow and rules
  scripts/check.py              checks the requirements, installs nothing
  scripts/scan.py               lists moments that may be taps, makes contact sheets
  scripts/zoom.py               shows frames around a moment with a coordinate grid
  scripts/render.py             draws the circles and applies cuts, speed and brightness
  scripts/compress.py           makes the file smaller, optionally to a target size
```

## Licence

MIT - see [LICENSE](../../LICENSE). Provided as is, without warranty.
