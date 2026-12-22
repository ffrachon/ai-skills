#!/usr/bin/env python3
"""Show frames around possible taps, with a coordinate grid, to confirm time and target.

usage: zoom.py WORK.mp4 OUT.png T [T ...]

One row per time: 0.3 s before, 0.07 s before, 0.1 s after, 0.6 s after.
Grid labels are pixels of work.mp4, the units that edit.json uses.
"""
import sys
import check; check.require()
import cv2, numpy as np
src, out, times = sys.argv[1], sys.argv[2], [float(t) for t in sys.argv[3:]]
if not times: sys.exit(__doc__)
c = cv2.VideoCapture(src); W, H, N = int(c.get(3)), int(c.get(4)), int(c.get(7))
tw = 460 if H > W else 900; s = tw / W; th = round(H * s)
g = next(v for v in (50, 100, 200, 250, 500) if v * s >= 45)
rows = []
for t in times:
    row = []
    for off in (-.3, -.07, .1, .6):
        c.set(1, min(N - 1, max(0, round((t + off) * 30)))); ok, f = c.read()
        f = cv2.resize(f, (tw, th), interpolation=cv2.INTER_AREA)
        w = np.percentile(f, 99.5)
        if w < 190: f = cv2.convertScaleAbs(f, alpha=min(2.0, 230 / max(w, 1)))
        o = f.copy()
        for v in range(g, W, g): cv2.line(o, (round(v * s), 0), (round(v * s), th), (0, 0, 255), 1)
        for v in range(g, H, g): cv2.line(o, (0, round(v * s)), (tw, round(v * s)), (0, 0, 255), 1)
        f = cv2.addWeighted(o, .35, f, .65, 0)
        for v in range(g, W, g): cv2.putText(f, str(v), (round(v * s) + 1, 44), 0, .36, (0, 200, 255), 1, cv2.LINE_AA)
        for v in range(g, H, g): cv2.putText(f, str(v), (1, round(v * s) - 2), 0, .36, (0, 200, 255), 1, cv2.LINE_AA)
        cv2.rectangle(f, (0, 0), (175, 28), (0, 0, 0), -1)
        cv2.putText(f, f"{t:.2f} {off:+.2f}s", (5, 21), 0, .62, (0, 255, 255), 2, cv2.LINE_AA)
        row.append(f)
    rows.append(np.hstack(row))
cv2.imwrite(out, np.vstack(rows)); print(out)
