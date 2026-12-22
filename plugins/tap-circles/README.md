# tap-circles - a Claude skill

Adds circles that show where the user taps or clicks in a screen recording. The recording
doesn't need any touch data: Claude works the taps out from what the screen does (a button
changes color, a page starts loading), confirms each one by looking at the frames, then
draws the circles.

After a first look at the video, Claude shows a card where you select the changes you want:

- **Show taps**
- **Speed up slow parts** (typing, waiting, scrolling)
- **Cut repeats**
- **Brighten**, when the recording is dim

It only makes the changes you select, and keeps the sound in sync with the edit.

## Install

| You use | How |
|---|---|
| **Claude desktop app** | **Settings > Customize > Plugins > + Add** > add the marketplace `ffrachon/ai-skills`, then install **tap-circles** from the list |
| **Claude Code in a terminal** | `/plugin marketplace add ffrachon/ai-skills`, then `/plugin install tap-circles@ai-skills` |
| **claude.ai in a browser** | Download [`tap-circles.skill`](../../dist/tap-circles.skill) and upload it under **Settings > Customize > Skills** |

More detail and fallbacks: the [dev-pc-tuning install notes](../dev-pc-tuning/README.md#install)
apply here too, with the skill name changed.

The scripts need `ffmpeg`, Python 3, `opencv-python-headless` and `numpy`.

## Use

Attach a screen recording and ask, for example: *"Show where I'm tapping in this video"* or
*"Make this demo shorter, remove the repeats and add circles on the taps."*

## Limits

- The circles are worked out, not recorded. The control is reliable; the exact finger
  position is an estimate.
- A tap that changes nothing on screen can't be found.
- Swipes and keyboard keys are not marked.
- Recordings can show private things (notifications, names, keys). Claude is told to point
  them out, but watch the result yourself before you share it.

## Folder layout

```
.claude-plugin/plugin.json      plugin manifest
skills/tap-circles/             the skill
  SKILL.md                      workflow and rules
  scripts/scan.py               lists moments that may be taps, makes contact sheets
  scripts/zoom.py               shows frames around a moment with a coordinate grid
  scripts/render.py             draws the circles and applies cuts, speed and brightness
```

## Licence

MIT - see [LICENSE](../../LICENSE). Provided as is, without warranty.
