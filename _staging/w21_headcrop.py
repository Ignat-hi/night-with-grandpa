"""W21 J3: tight, high-upscale crops of the antagonist's HEAD in the closest CS_03_Dawn
frames. The projection in w21_project.py lags the rendered frame by one screenshot
hitch (~0.45 s), during which the subject covers ~100 cm laterally, so the boxes here
are taken from a manual read of each full-size frame rather than from the projection.
Only frames whose subject is actually in frame get a box.
"""
import os

from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
OUTDIR = r"E:\GNight\_staging\w21_headcrops"
# label, group -> (x0, y0, x1, y1)  head/upper-torso box, read off the full-size PNG
BOXES = [
    ("LIVE", 2, 100, 92, 175, 190),
    ("LIVE", 3, 100, 96, 180, 200),
    ("A", 2, 88, 92, 158, 195),
    ("A", 4, 40, 120, 120, 200),
    ("C", 2, 190, 90, 268, 196),
    ("C", 3, 120, 130, 205, 210),
    ("G", 2, 170, 90, 250, 195),
    ("G", 3, 60, 130, 150, 215),
    ("LIVE", 4, 215, 80, 320, 175),
    ("LIVE", 8, 480, 90, 590, 175),
]
os.makedirs(OUTDIR, exist_ok=True)
for lab, grp, x0, y0, x1, y1 in BOXES:
    p = os.path.join(SRC, "%s_W21_g%03d.png" % (lab, grp))
    if not os.path.exists(p):
        print("missing", p)
        continue
    im = Image.open(p).convert("RGB")
    c = im.crop((x0, y0, x1, y1))
    s = 8
    up = c.resize((c.size[0] * s, c.size[1] * s), Image.LANCZOS)
    out = os.path.join(OUTDIR, "%s_W21_g%03d_head.png" % (lab, grp))
    up.save(out)
    print("%-24s src %dx%d at (%d,%d) -> %dx%d" % (os.path.basename(out), c.size[0], c.size[1], x0, y0, up.size[0], up.size[1]))
