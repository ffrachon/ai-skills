---
name: demo-polish
description: Polish a screen recording into a clear demo. Shows where the user taps or clicks with circles, working the taps out from the video itself, speeds up slow parts, cuts repeats, brightens dim footage and compresses the file to a target size, after confirming the options on a card. Use whenever someone shares a phone or desktop screen recording, app demo or walkthrough and wants touches, taps or clicks shown, or wants it shorter, faster, easier to follow, or small enough to email or upload.
---

# Demo polish

Turn a raw screen recording into a demo that is easy to follow: circles on the taps, slow parts sped up, repeats cut, dim footage brightened, file size reduced. The user picks which.

The taps are the hard part. A screen recording does not store touches, but most taps leave a trace: a button changes color, a link highlights, a page starts loading. Find those traces, confirm each one by eye, then draw a circle at that time and place.

`SKILL_DIR` below is the folder that holds this file. Work on copies and never change the original recording.

## Before the first scan: check the requirements

```bash
python3 SKILL_DIR/scripts/check.py
```

It needs `ffmpeg`, Python 3.8 or newer, `opencv-python-headless` and `numpy`. If it prints `ready`, go on without mentioning it. Otherwise it lists what is missing with the install command for that system.

- **On the user's own computer:** tell them in plain words what is missing and what each part is for (`ffmpeg` reads and writes the video, the Python packages find the changes and draw the circles). Show the command and ask before running it, because it changes their machine. Commands that need `sudo` are theirs to run.
- **In a temporary cloud workspace:** install the missing Python packages without asking. If pip refuses with "externally managed environment", `--break-system-packages` is fine there, but not on the user's computer.
- **If Python itself is missing,** the check can't start. On Windows try `py` first, then suggest `winget install Python.Python.3.12`; on a Mac `brew install python`; on Debian or Ubuntu `sudo apt install python3 python3-pip`.

Run the check again after installing. On Windows a new terminal is needed before `ffmpeg` is found.

## 1. Scan

```bash
python3 SKILL_DIR/scripts/scan.py INPUT.mp4 work/
```

This makes `work/work.mp4`, contact sheets (`sheet_NN.jpg`) and a list of moments when the screen starts changing. Look at every sheet. You need to know what happens in the video before you can tell a tap from a scroll, or a repeat from a new step. Use `--every 0.5` for a fast-moving recording.

All times and coordinates from here on refer to `work.mp4`, not to the original.

## 2. Confirm the options on a card

Before editing anything, ask the user which changes they want, with the question card (`AskUserQuestion`). Do this even when their message already names some: they see everything on offer in one place and can add or drop an option before the slow work starts. Ask after the scan, not before it, so that the card can say what is in this video.

The card has two questions. The first, with `multiSelect: true`, is about the edits, such as "Which changes should I make to this 2:24 recording?", header "Edits". Offer these options, in this order:

| Label | Description to write | Offer it |
|---|---|---|
| Show taps | A circle on each tap I can find | always |
| Speed up slow parts | What is slow here and the rough new length, such as "typing and waiting; about 1:30" | always |
| Cut repeats | Which steps repeat, such as "the second approval, about 25 s". If nothing repeats, say "I found none so far" | always |
| Brighten | "The recording is dim" | only if it is dim |

The second question picks one file size (`multiSelect: false`), such as "How small should the finished file be?", header "File size":

| Label | Description to write |
|---|---|
| Best quality | "No extra compression" |
| Smaller file | "Same picture size, usually less than half the size" |
| Under 18 MB | "Fits most email limits" |
| Under 8 MB | "For strict upload limits; long videos may look softer" |

They can type any other target, such as "5 MB", under "Other". If the recording is already far below 18 MB, replace the last two with lower targets that would make a difference, such as 5 MB and 2 MB. If their message named a size, put that size first and mark it "(you asked for this)".

- Add "(you asked for this)" to the label of anything they already requested. The card can't tick options in advance, so this reminds them to select it again.
- Estimate lengths from the still stretches and the sheets. Say "about", since the taps aren't confirmed yet.
- If you saw something private (a message notification, a key, someone's details), add a third question to the same card, naming what and when: cut it, or keep it.
- The user may see only the card, so each question has to make sense without the rest of the chat.

If they select only a file size and no edits, skip to step 6 and compress the original directly.

Then do what they selected and nothing else. Their selection replaces the original request: if they asked for circles but left "Show taps" unselected, skip the circles. Text they type under "Other" counts too.

Ask once. Don't repeat the card for small follow-up changes to the same video. If there is no question card in this session, ask the same thing as a short list in the chat and wait. If the user said not to ask, dismissed the card, or isn't there to answer (a scheduled run), do what their message asked for, or only the circles if it named nothing, and say which options you used.

## 3. Decide which events are taps

Skip this step if they didn't select "Show taps", and use `"taps": []` in the edit.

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

## 4. Write the edit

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

Only `work`, `output` and `taps` are required. Without `segments` the video keeps its full length and speed. Add cuts, speed changes and `gain` only for the options they selected. If they chose "Cut repeats" without "Speed up slow parts", keep every segment at speed 1, and the other way round leave no gaps between segments.

- **Segments** are `[start, end, speed]`. Anything between two segments is cut. Keep about 0.5 to 1 s on each side of a tap at 1x so that viewers see the cause and the effect. Good starting points: scrolling and reading 1.5 to 3x, typing 5 to 7x, waiting 6 to 12x.
- **Repeats:** when the same steps run several times, keep the run that shows the most and cut the others. Start and end a cut on a page change so it looks like normal navigation. Check that nothing in the kept part (a counter, a "next" label) contradicts the cut; if it does, tell the user.
- **Brightness:** `gain` above 1 brightens. Phone recordings can come out dim, with white near 130 out of 255. `220 / white level` is a good start, up to about 1.8. Look at the sheets first: a dark-mode app has no white and may not be dim at all.
- **Sound:** if the scan reports a real audio peak, set `"audio"` to the original file, and avoid high speeds over speech. A peak near -91 dB is silence.
- **Look:** `color` and `radius` are optional. Change the color if it blends into the app's own.

## 5. Render and check

```bash
python3 SKILL_DIR/scripts/render.py work/edit.json --check work/check.png
```

The check image shows one frame just before every tap. Look at each one: the circle should sit on the control that reacts next. Also look at frames around every cut. Fix `edit.json` and render again if anything is off. A circle never carries over a cut, so a tap placed right after one looks cropped.

## 6. Compress to the chosen size

Skip this for "Best quality". Otherwise compress the checked render, never a file that was already compressed once, because the losses add up:

```bash
python3 SKILL_DIR/scripts/compress.py rendered.mp4 final.mp4               # Smaller file
python3 SKILL_DIR/scripts/compress.py rendered.mp4 final.mp4 --max-mb 18   # a target size
```

A target is a ceiling. If ordinary compression already fits, the script stops there; otherwise it aims just under the limit and reduces the picture only when text would smear. A target can take a few minutes for a long video. Email adds about a third to an attachment, so for a 25 MB mail limit use 18.

Read the line it prints. Then look at a frame full of small text from the result: if it is hard to read, say so and suggest a larger target or a shorter video. If it reports STILL OVER, tell the user the limit was not met and give the size it reached.

## 7. Deliver

Watch for private things while reviewing: message notifications, names, email addresses, keys, account numbers. Tell the user what you saw and where. If it wasn't on the card, offer to cut it.

Send the video with the old and new length, the file size, what was cut, and what changed speed. Say plainly that the circles are worked out from the screen's reactions: the control is reliable, the exact finger position is an estimate. Name any circle that is a guess. If parts are sped up, mention that response times will look faster than they are.
