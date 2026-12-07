"""W21 J3: crop each LOCATED subject (w21_locate.py) with a margin and upscale, so the
eye question is answered on the subject's own pixels rather than on a whole 640x360
frame."""
import json
import os

from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
OUTDIR = r"E:\GNight\_staging\w21_subjectcrops"
rows = json.load(open(r"E:\GNight\_staging\w21_located.json", encoding="utf-8"))
os.makedirs(OUTDIR, exist_ok=True)
recs = []
for r in rows:
    s = r["subject"]
    if not s:
        continue
    x0, y0, x1, y1 = s
    mx, my = 6, 4
    x0, y0 = max(0, x0 - mx), max(0, y0 - my)
    x1, y1 = min(639, x1 + mx), min(359, y1 + my)
    im = Image.open(os.path.join(SRC, r["file"])).convert("RGB")
    c = im.crop((x0, y0, x1 + 1, y1 + 1))
    up = c.resize((c.size[0] * 8, c.size[1] * 8), Image.LANCZOS)
    out = os.path.join(OUTDIR, "%s_W21_g%03d_subj.png" % (r["label"], r["group"]))
    up.save(out)
    recs.append({"label": r["label"], "group": r["group"], "file": r["file"],
                 "box": [x0, y0, x1, y1], "src": list(c.size), "out": out})
    print("%-28s %dx%d -> %dx%d" % (os.path.basename(out), c.size[0], c.size[1], up.size[0], up.size[1]))
json.dump(recs, open(r"E:\GNight\_staging\w21_subjectcrops.json", "w"), indent=1)
