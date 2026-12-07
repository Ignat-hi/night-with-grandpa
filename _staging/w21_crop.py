"""W21 J3: crop the antagonist's head/upper-body region out of every CS_03_Dawn frame,
using the projection from w21_project.py, and upscale it ~5x so the eye question is
decided on pixels rather than on a 640x360 whole frame.
"""
import json
import os

from PIL import Image

PROJ = r"E:\GNight\_staging\w21_projection.json"
OUTDIR = r"E:\GNight\_staging\w21_crops"


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


rows = json.load(open(PROJ, encoding="utf-8"))
os.makedirs(OUTDIR, exist_ok=True)
seen = set()
n = 0
for r in rows:
    shot = r["shot"]
    if shot in seen:
        continue
    seen.add(shot)
    if not os.path.exists(shot):
        continue
    im = Image.open(shot).convert("RGB")
    W, H = im.size
    px, py, silh = r["px"], r["py"], r["silhouette_px"]
    # head/upper-body box: 1.25 silhouette-heights tall, centred just above the actor
    # origin (the capsule centre), which is where the eyes sit (~+0.35 h above origin)
    hh = max(24.0, silh * 1.25)
    cy = py - silh * 0.35
    x0 = clamp(int(px - hh * 0.5), 0, W - 1)
    x1 = clamp(int(px + hh * 0.5), 1, W)
    y0 = clamp(int(cy - hh * 0.5), 0, H - 1)
    y1 = clamp(int(cy + hh * 0.5), 1, H)
    crop = im.crop((x0, y0, x1, y1))
    scale = max(1, int(round(700 / max(1, crop.size[0]))))
    up = crop.resize((crop.size[0] * scale, crop.size[1] * scale), Image.LANCZOS)
    name = "%s_%s_g%03d.png" % (r["label"], "W21", r["group"])
    up.save(os.path.join(OUTDIR, name))
    n += 1
    print("%-14s src=%dx%d box=(%d,%d)-(%d,%d) silh=%.0f -> %dx%d x%d"
          % (name, W, H, x0, y0, x1, y1, silh, up.size[0], up.size[1], scale))
print("\n%d crops in %s" % (n, OUTDIR))
