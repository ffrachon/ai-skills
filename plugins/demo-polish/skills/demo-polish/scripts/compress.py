#!/usr/bin/env python3
"""Make a video file smaller. H.264, so it plays everywhere.

usage: compress.py INPUT OUTPUT.mp4 [--max-mb 20]

Without --max-mb: a clearly smaller file at the same picture size, with text still sharp.
With --max-mb: the same, then squeezed further only if it is still over the limit.
"""
import argparse, os, shutil, subprocess, tempfile
import check; check.require()
import cv2

ap = argparse.ArgumentParser()
ap.add_argument("input"); ap.add_argument("output"); ap.add_argument("--max-mb", type=float)
a = ap.parse_args()
if os.path.abspath(a.input) == os.path.abspath(a.output): raise SystemExit("OUTPUT must be a different file from INPUT")
if a.max_mb is not None and a.max_mb <= 0: raise SystemExit("--max-mb must be above 0")
MB = 1_000_000                       # what mail and chat limits usually count in
size = lambda p: os.path.getsize(p) / MB
c = cv2.VideoCapture(a.input); W, H = int(c.get(3)), int(c.get(4)); fps = c.get(5) or 30; dur = c.get(7) / fps
if not W or dur <= 0: raise SystemExit("can't read this video")
tmp = tempfile.mkdtemp(); out = os.path.join(tmp, "out.mp4"); log = os.path.join(tmp, "pass"); keep = os.path.join(tmp, "best.mp4")
has_sound = "Audio:" in subprocess.run(["ffmpeg", "-hide_banner", "-i", a.input], capture_output=True, text=True).stderr
even = "trunc(iw/2)*2:trunc(ih/2)*2"

def run(*x): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.input, *x], check=True)
def encode(vf, rate, extra, sound):
    run("-map", "0:v:0", "-map", "0:a:0?", "-vf", vf, "-c:v", "libx264", "-preset", "medium", *rate, *extra,
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", f"{sound}k", "-movflags", "+faststart", out)

try:
    encode(f"scale={even}", ["-crf", "27"], [], 96); note = "same picture size"
    if a.max_mb and size(out) > a.max_mb:
        snd = (64 if a.max_mb * 8000 / dur > 200 else 32) if has_sound else 0
        v = max(20, a.max_mb * .95 * 8000 / dur - snd); best = None
        for attempt in range(4):
            # Too few bits per pixel smears text: then a smaller, sharp picture reads better.
            k = min(1.0, max(.35, (v * 1000 / (W * H * min(fps, 30) * .006)) ** .5))
            vf = f"fps={min(fps, 30):g},scale=trunc(iw*{k:.3f}/2)*2:trunc(ih*{k:.3f}/2)*2"
            rate = ["-b:v", f"{v:.0f}k"]; p = ["-passlogfile", log]
            run("-map", "0:v:0", "-vf", vf, "-c:v", "libx264", "-preset", "medium", *rate, "-pass", "1", *p,
                "-pix_fmt", "yuv420p", "-an", "-f", "null", os.devnull)
            encode(vf, rate, ["-pass", "2", *p], snd or 64)
            got = size(out)
            if got <= a.max_mb and (not best or got > best[0]):
                shutil.copyfile(out, keep); best = (got, k)
            if .85 * a.max_mb <= got <= a.max_mb: break
            if best and got > a.max_mb and attempt > 1: break
            v = max(20, v * min(2.0, a.max_mb * .94 / got))       # miss: aim again from the real result
        if best: shutil.copyfile(keep, out); k = best[1]
        note = "same picture size, lower quality" if k == 1 else f"picture reduced to {int(W*k)}x{int(H*k)}"
        if not best: note += f"; STILL OVER the {a.max_mb:g} MB limit, shorten the video"
    if size(out) >= size(a.input) * .97:
        shutil.copyfile(a.input, a.output); note = "already compact, copied unchanged"
        if a.max_mb and size(a.input) > a.max_mb: note += f"; OVER the {a.max_mb:g} MB limit"
    else: shutil.copyfile(out, a.output)
    print(f"{a.output}: {size(a.input):.1f} MB -> {size(a.output):.1f} MB ({note})")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
