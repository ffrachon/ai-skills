#!/usr/bin/env python3
"""Prepare a screen recording and list the moments that may be taps.

usage: scan.py INPUT OUTDIR [--every 1.0]

Writes to OUTDIR:
  work.mp4      constant 30 fps copy, upright; every time and coordinate below refers to it
  sheet_NN.jpg  contact sheets, each thumbnail stamped with its exact second
  events.json   every moment the screen starts changing after being still
"""
import argparse, json, os, subprocess
import check; check.require()
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("input"); ap.add_argument("outdir")
ap.add_argument("--every", type=float, default=1.0, help="seconds between thumbnails")
a = ap.parse_args()
os.makedirs(a.outdir, exist_ok=True)
work = os.path.join(a.outdir, "work.mp4")
FPS = 30
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.input, "-an", "-vf",
                "fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-crf", "10",
                "-preset", "ultrafast", "-pix_fmt", "yuv420p", work], check=True)
r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.input, "-vn", "-af",
                    "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
vol = [l.split("max_volume:")[1].strip() for l in r.splitlines() if "max_volume:" in l]

c = cv2.VideoCapture(work)
W, H = int(c.get(3)), int(c.get(4))
k = min(1.0, 480 / min(W, H)); w, h = round(W * k), round(H * k)
top = int(h * 0.055) if H > W else 0     # phone status bar: its clock is not an event
tw = 190 if H > W else 380; th = round(H * tw / W); cols = 1900 // tw; rows = max(1, 1300 // th)
prev, thumbs, whites, ev, still = None, [], [], [], []
last, i, step = -99, 0, max(1, round(a.every * FPS))

def bbox(d):
    ys, xs = np.where(d)
    return [int(xs.min() / k), int((ys.min() + top) / k), int(xs.max() / k), int((ys.max() + top) / k)]

while True:
    ok, x = c.read()
    if not ok: break
    g = cv2.cvtColor(cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA) if k < 1 else x, cv2.COLOR_BGR2GRAY)
    if i % step == 0:
        whites.append(float(np.percentile(g, 99.5)))
        t = cv2.resize(x, (tw, th), interpolation=cv2.INTER_AREA)
        cv2.rectangle(t, (0, 0), (74, 24), (0, 0, 0), -1)
        cv2.putText(t, f"{i/FPS:.0f}" if a.every >= 1 else f"{i/FPS:.1f}", (4, 19), 0, .65, (0, 255, 255), 2, cv2.LINE_AA)
        thumbs.append(t)
    if prev is not None:
        d = cv2.erode((cv2.absdiff(g, prev)[top:] > 9).astype(np.uint8), np.ones((2, 2), np.uint8))
        d[:, int(w * .985):] = 0         # scroll bars fading in and out
        n = int(d.sum())
        if n > 12:
            if i - last > FPS * .25:
                ev.append({"t": round(i / FPS, 2), "box": bbox(d), "first": n, "peak": n, "end": i})
                if last > 0 and i - last > FPS * 1.5: still.append([round(last / FPS, 1), round(i / FPS, 1)])
            ev[-1]["peak"] = max(ev[-1]["peak"], n); ev[-1]["end"] = i; last = i
    prev = g; i += 1

area = w * (h - top)
for e in ev:
    e["lasts"] = round(e.pop("end") / FPS - e["t"], 2)
    f, p = e.pop("first") / area, e.pop("peak") / area
    e["hint"] = ("page or panel change" if f > .04 else
                 "small change, then a bigger one" if p > .04 and f < .01 else
                 "small local change" if p < .01 else "movement (scroll or animation?)")
for s in range(0, len(thumbs), cols * rows):
    b = thumbs[s:s + cols * rows]; b += [np.zeros_like(b[0])] * (-len(b) % cols)
    cv2.imwrite(os.path.join(a.outdir, f"sheet_{s//(cols*rows)+1:02d}.jpg"),
                np.vstack([np.hstack(b[j:j + cols]) for j in range(0, len(b), cols)]), [1, 85])
json.dump({"size": [W, H], "duration": round(i / FPS, 2), "events": ev, "still": still},
          open(os.path.join(a.outdir, "events.json"), "w"), indent=1)
print(f"size {W}x{H}  duration {i/FPS:.2f}s  audio peak: {vol[0] if vol else 'no audio track'}")
print(f"brightest white seen: {max(whites):.0f}/255")
print("still stretches:", " ".join(f"{p}-{q}" for p, q in still))
print(f"{len(ev)} events (time, how long it lasts, box x0,y0,x1,y1 of the first change):")
for e in ev: print(f"  {e['t']:7.2f}  {e['lasts']:5.2f}s  {str(e['box']):24} {e['hint']}")
