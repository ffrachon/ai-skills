---
name: tap-circles
description: Add circles that show where the user taps or clicks in a screen recording, working the taps out from the video itself, and optionally cut repeats, speed up slow parts and brighten it. Use whenever someone shares a phone or desktop screen recording, app demo or walkthrough and wants touches, taps or clicks shown, or wants the demo made shorter or easier to follow.
---

# Tap circles

A screen recording does not store touches, but most taps leave a trace: a button changes color, a link highlights, a page starts loading. Find those traces, confirm each one by eye, then draw a circle at that time and place.

Needs `ffmpeg`, Python 3, `opencv-python-headless` and `numpy`. `SKILL_DIR` below is the folder that holds this file. Work on copies and never change the original recording.

## 1. Scan

```bash
python3 SKILL_DIR/scripts/scan.py INPUT.mp4 work/
```

This makes `work/work.mp4`, contact sheets (`sheet_NN.jpg`) and a list of moments when the screen starts changing. Look at every sheet. You need to know what happens in the video before you can tell a tap from a scroll, or a repeat from a new step. Use `--every 0.5` for a fast-moving recording.

All times and coordinates from here on refer to `work.mp4`, not to the original.

## 2. Decide which events are taps

The scan lists candidates, not taps. In a test with 15 known taps it caught all 15, but among 62 events. Expect to reject most of them.

Likely taps:
- A small local change followed by a bigger one: a control reacts, then the page changes.
- The browser's reload icon turning into an X. A page began loading, so a link or button was tapped just before. The box then points at the icon, not at the tap: find the target from what loads next.
- A keyboard opening (the text field was tapped) or a message being sent (the send button was tapped).

Not taps:
- Scrolling. A link that lights up as a scroll starts was only touched on the way.
- A blinking cursor (a thin box about every half second), streaming text, spinners, banners, or toolbars that slide by themselves.
- Keyboard keys. Skip them unless asked: circles on every key are noise.

Zoom in on the candidates, about four per call:

```bash
python3 SKILL_DIR/scripts/zoom.py work/work.mp4 work/zoom.png 11.83 15.43 22.77
```

Read the target's center off the grid. Set the tap time about 0.03 to 0.1 s before the first visible change, because the screen reacts after the finger lands. When two controls lead to the same place (a link and a tab, say), compare the frames to see which one reacted. If you still can't tell, leave the circle out, or tell the user it is a guess.

A tap with no visible effect can't be recovered. Don't invent one.

## 3. Write the edit

Save `work/edit.json`:

```json
{
  "work": "work.mp4",
  "output": "Demo with taps.mp4",
  "taps": [[11.70, 84, 734], [22.76, 148, 548]],
  "segments": [[0, 10.8, 1.7], [10.8, 12.3, 1], [15.0, 40, 3]],
  "hold": 2
}
```

Only `work`, `output` and `taps` are required. Without `segments` the video keeps its full length and speed. Cut, speed up or brighten only when the user asked for a shorter or clearer video, or agrees to it.

- **Segments** are `[start, end, speed]`. Anything between two segments is cut. Keep about 0.5 to 1 s on each side of a tap at 1x so that viewers see the cause and the effect. Good starting points: scrolling and reading 1.5 to 3x, typing 5 to 7x, waiting 6 to 12x.
- **Repeats:** when the same steps run several times, keep the run that shows the most and cut the others. Start and end a cut on a page change so it looks like normal navigation. Check that nothing in the kept part (a counter, a "next" label) contradicts the cut; if it does, tell the user.
- **Brightness:** `gain` above 1 brightens. Phone recordings can come out dim, with white near 130 out of 255. `220 / white level` is a good start, up to about 1.8. Look at the sheets first: a dark-mode app has no white and may not be dim at all.
- **Sound:** if the scan reports a real audio peak, set `"audio"` to the original file, and avoid high speeds over speech. A peak near -91 dB is silence.
- **Look:** `color` and `radius` are optional. Change the color if it blends into the app's own.

## 4. Render and check

```bash
python3 SKILL_DIR/scripts/render.py work/edit.json --check work/check.png
```

The check image shows one frame just before every tap. Look at each one: the circle should sit on the control that reacts next. Also look at frames around every cut. Fix `edit.json` and render again if anything is off. A circle never carries over a cut, so a tap placed right after one looks cropped.

## 5. Deliver

Watch for private things while reviewing: message notifications, names, email addresses, keys, account numbers. Tell the user what you saw and where. If the video is meant for others, offer to cut it, or cut it and say so.

Send the video with the old and new length, what was cut, and what changed speed. Say plainly that the circles are worked out from the screen's reactions: the control is reliable, the exact finger position is an estimate. Name any circle that is a guess. If parts are sped up, mention that response times will look faster than they are.
