"""W22 -- a contact sheet built from ONE tag only, downscaled 3x.

Why this exists: reading 8 PNGs in one assistant turn returns the images in an
interleaved order that does not match the call order, and I twice read an AFTER frame
while believing it was a BEFORE frame. That is a measurement error of exactly the shape
this project keeps getting burned by: an instrument that returns the right data in the
wrong order reads like evidence.

The fix is one sheet per tag, one file, one read -- no ordering to get wrong. Each tile
carries its filename so the count can be tied back to the frame.
"""
import sys, os, io, glob, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import numpy as np
from PIL import Image, ImageDraw

SRC = r"E:\GNight\_staging\w16_pie"
tag = sys.argv[1]
scale = int(sys.argv[2]) if len(sys.argv) > 2 else 3

paths = sorted(glob.glob(os.path.join(SRC, "%s_W22_g*.png" % tag)))
rows = []
seen = set()
for p in paths:
    b = open(p, "rb").read()
    h = hash(b)
    if h in seen:
        continue
    seen.add(h)
    rows.append(p)
files = [os.path.basename(p) for p in rows]

# leave the names on so a count can be checked against a frame
try:
    from PIL import ImageFont
    font = ImageFont.load_default()
except Exception:
    font = None

W, H = 640 * scale // 2, 360 * scale // 2
cols = 4
n = len(rows)
rws = (n + cols - 1) // cols
sheet = Image.new("RGB", (cols * W, rws * (H + 16)), (16, 16, 16))
d = ImageDraw.Draw(sheet)
for i, p in enumerate(rows):
    im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
    r, c = divmod(i, cols)
    sheet.paste(im, (c * W, r * (H + 16)))
    d.text((c * W + 3, r * (H + 16) + H + 1), files[i], fill=(230, 230, 230), font=font)
out = r"E:\GNight\_staging\w22_sheet_%s.png" % tag
sheet.save(out)
print("tag=%s  frames=%d  -> %s  (%d B, %dx%d)" % (tag, n, out, os.path.getsize(out),
                                                    cols * W, rws * (H + 16)))
print("files in order:")
for i, f in enumerate(files):
    print("  %2d  %s" % (i, f))
json.dump(files, open(r"E:\GNight\_staging\w22_sheet_%s_files.json" % tag, "w"),
          encoding="utf-8")
