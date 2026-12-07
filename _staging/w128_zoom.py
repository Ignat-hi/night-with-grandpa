"""w128_zoom.py -- the two remaining suspects in the re-shot turnaround, at native pixels.

w119_front_full (re-shot after the w127 ref-pose repair) shows two things worth naming before any
verdict: a BRIGHT RECTANGLE at pelvis height that reads as a window through the garment, and two dark
blocks at the hem that read as detached shoes. Both were also present in w121, so neither is a
by-product of the ref-pose repair; this crops them so the judgement is made on pixels.
"""

import json
import os
from PIL import Image

SHOTS = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w128_zoom.json"
S = {"crops": [], "errors": []}


def crop(name, src, box, zoom):
    try:
        im = Image.open(os.path.join(SHOTS, src)).convert("RGB")
        x0, y0, x1, y1 = box
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(im.width, x1), min(im.height, y1)
        part = im.crop((x0, y0, x1, y1))
        out = part.resize((part.width * zoom, part.height * zoom), Image.LANCZOS)
        p = os.path.join(SHOTS, "w128_%s.png" % name)
        out.save(p)
        S["crops"].append({"name": "w128_" + name, "src": src, "box": [x0, y0, x1, y1], "zoom": zoom})
    except Exception as e:
        S["errors"].append("%s: %s" % (name, str(e)[:200]))


# the bright rectangle at pelvis height, full body and cloak-only
crop("hole_full", "w119_front_full.png", (720, 400, 840, 500), 9)
crop("hole_cloak", "w119_front_cloak.png", (720, 400, 840, 500), 9)
# the hem + shoes, full body
crop("feet_full", "w119_front_full.png", (700, 520, 820, 620), 9)
# the face in the hood
crop("face_hood", "w119_front_full.png", (730, 230, 810, 310), 9)
# the hood peak from the side, where the old "sharp shard" complaint lived
crop("peak_side", "w119_left_full.png", (720, 210, 830, 330), 9)

with open(REPORT, "w") as fh:
    fh.write(json.dumps(S, indent=1))
print(json.dumps(S, indent=1))
