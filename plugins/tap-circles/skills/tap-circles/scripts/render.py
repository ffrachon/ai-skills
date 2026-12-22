#!/usr/bin/env python3
"""Draw tap circles on a recording, with optional cuts, speed changes and brightening.

usage: render.py EDIT.json [--check CHECK.png]

EDIT.json (only work, output and taps are required):
{
  "work": "work.mp4",            made by scan.py; times and coordinates refer to it
  "output": "demo with taps.mp4",
  "taps": [[11.70, 84, 734]],    time in seconds, x, y
  "segments": [[0, 12.3, 1], [12.3, 20, 3]],   start, end, speed; what is left out is cut
  "hold": 2,                     seconds the last frame stays up
  "gain": 1.75,                  brighten a dim recording; 1 = unchanged
  "color": "#ff8c3c",
  "radius": 26,                  pixels of work.mp4; default 5.4% of the short side
  "audio": "original.mp4",       keep the sound of this file, cut and sped up to match
  "min_width": 720               enlarge smaller videos so the circles look crisp
}
"""
import argparse, bisect, json, os, subprocess, tempfile
import check; check.require()
import cv2, numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("edit"); ap.add_argument("--check")
a = ap.parse_args(); E = json.load(open(a.edit))
if a.check: a.check = os.path.abspath(a.check)      # paths inside EDIT.json are relative to EDIT.json
os.chdir(os.path.dirname(os.path.abspath(a.edit)))
FPS = 30; c = cv2.VideoCapture(E["work"])
W, H, N = int(c.get(3)), int(c.get(4)), int(c.get(7)); DUR = N / FPS
S = [(float(p), min(float(q), DUR), float(v)) for p, q, v in E.get("segments") or [[0, DUR, 1]]]
for j, (p, q, v) in enumerate(S):
    if q <= p or v <= 0: raise SystemExit(f"segment {j+1} is empty or has no speed: {S[j]}")
    if j and p < S[j - 1][1] - 1e-6: raise SystemExit(f"segment {j+1} starts before segment {j} ends")
R = E.get("radius") or round(min(W, H) * .054)
col = tuple(int(E.get("color", "#ff8c3c").lstrip("#")[z:z + 2], 16) for z in (4, 2, 0))

# Timeline. A run is a stretch without a cut: a circle never spills over a cut onto another screen.
src, run, starts, r = [], [], [], 0
for j, (p, q, v) in enumerate(S):
    if j and p > S[j - 1][1] + .05: r += 1
    starts.append(len(src)); n = max(1, round((q - p) / v * FPS))
    src += [p + z * v / FPS for z in range(n)]; run += [r] * n
body = len(src); src += [src[-1]] * round(E.get("hold", 0) * FPS); run += [-1] * (len(src) - body)
taps = []
for t, x, y in E["taps"]:
    if not (0 <= x < W and 0 <= y < H): raise SystemExit(f"tap at {t}s is outside the {W}x{H} picture: {x},{y}")
    j = next((z for z, (p, q, v) in enumerate(S) if p <= t < q), None)
    if j is None: print(f"tap {t:.2f}s is in a removed part: no circle"); continue
    p, q, v = S[j]; k = min(body - 1, starts[j] + round((t - p) / v * FPS))
    taps.append((k, x, y, run[k])); print(f"tap {t:.2f}s -> {k/FPS:.2f}s in the new video" + (f"  (plays at {v}x)" if v > 1.5 else ""))
taps.sort(); keys = [z[0] for z in taps]

def ring(f, x, y, dt):
    """dt in seconds of the NEW video, so a circle stays visible in sped-up parts."""
    A, B, sh, u8 = .38, .42, 4, cv2.LINE_AA
    if not -A <= dt <= B: return f
    th = max(2, round(R * .15)); m = 1 << sh; o = (round(x * m), round(y * m)); rip = None
    if dt < 0: u = (dt + A) / A; rad = R * (1.54 - .54 * u); al = min(1, u * 2.5); fill = .32
    else: u = dt / B; rad = R; al = 1 - max(0, (u - .35) / .65); fill = .55 if dt < .18 else .32; rip = R * (1 + 1.3 * u)
    q = f.copy(); cv2.circle(q, o, int(rad * m), col, -1, u8, sh); f = cv2.addWeighted(q, fill * al, f, 1 - fill * al, 0)
    q = f.copy(); cv2.circle(q, o, int((rad + th / 2) * m), (40, 30, 30), max(1, th // 2), u8, sh)
    cv2.circle(q, o, int(rad * m), col, th, u8, sh)
    if rip: cv2.circle(q, o, int(rip * m), col, max(1, th // 2), u8, sh)
    return cv2.addWeighted(q, al, f, 1 - al, 0)

gain = float(E.get("gain", 1)); v = np.arange(256)
LY = np.clip((v - 16) * gain + 16, 0, 240).astype(np.uint8)
LC = np.clip((v - 128) * (1 + (gain - 1) * .73) + 128, 0, 255).astype(np.uint8)
def bright(f):
    if gain == 1: return f
    p, q, s = cv2.split(cv2.cvtColor(f, cv2.COLOR_BGR2YUV))
    return cv2.cvtColor(cv2.merge([cv2.LUT(p, LY), cv2.LUT(q, LC), cv2.LUT(s, LC)]), cv2.COLOR_YUV2BGR)

ow = max(W, E.get("min_width", 720)); oh = round(H * ow / W / 2) * 2; ow = round(ow / 2) * 2
cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-"]
if E.get("audio"):
    # Its own pass to a WAV first: ffmpeg would otherwise wait on both inputs at once.
    wav = tempfile.mktemp(suffix=".wav"); g = f"[0:a]asplit={len(S)}" + "".join(f"[i{j}]" for j in range(len(S))) + ";"
    for j, (p, q, s) in enumerate(S):
        g += f"[i{j}]atrim={p}:{q},asetpts=PTS-STARTPTS,"
        while s > 2: g += "atempo=2,"; s /= 2
        while s < .5: g += "atempo=0.5,"; s *= 2
        g += f"atempo={s},aresample=48000[o{j}];"
    g += "".join(f"[o{j}]" for j in range(len(S))) + f"concat=n={len(S)}:v=0:a=1,apad[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", E["audio"], "-filter_complex", g, "-map", "[a]", "-t", str(len(src) / FPS), wav], check=True)
    cmd += ["-i", wav, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "128k", "-shortest"]
cmd += ["-vf", f"scale={ow}:{oh}:flags=lanczos:out_color_matrix=bt709", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", E["output"]]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE); pos, raw, cur, shots = -1, None, None, []
for k, t in enumerate(src):
    i = min(N - 1, int(t * FPS + 1e-6))
    if i > pos + 90: c.set(cv2.CAP_PROP_POS_FRAMES, i); pos = i - 1
    while pos < i:
        ok, x = c.read(); pos += 1
        if ok: raw = x; cur = None
    if cur is None: cur = bright(raw)
    f = cur
    for z in taps[bisect.bisect_left(keys, k - 15):bisect.bisect_right(keys, k + 15)]:
        if z[3] == run[k]: f = ring(f, z[1], z[2], (k - z[0]) / FPS)
    if a.check and k + 2 in keys: shots.append(cv2.resize(f, (300, round(H * 300 / W)), interpolation=cv2.INTER_AREA))
    p.stdin.write(f.tobytes())
p.stdin.close()
if p.wait(): raise SystemExit("ffmpeg failed")
if E.get("audio"): os.remove(wav)
if a.check and shots:
    shots += [np.zeros_like(shots[0])] * (-len(shots) % min(8, len(shots))); n = min(8, len(shots))
    cv2.imwrite(a.check, np.vstack([np.hstack(shots[j:j + n]) for j in range(0, len(shots), n)]))
print(f"{E['output']}: {DUR:.1f}s -> {len(src)/FPS:.1f}s, {len(taps)} circles")
