"""w124_zoom.py -- hood/face/cloak detail out of the w121 frames, at native pixels.

w121_head_front is the first frame in this project that is actually framed on the head with a level
camera, so it is the first one where a hood defect can be seen rather than inferred. It shows pale
vertical streaks down the hood and a hard-edged shoulder yoke. This crops those regions so the next
judgement is about pixels and not about a 1526x862 thumbnail.
"""

import json
import os
from PIL import Image

SHOTS = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w124_zoom.json"
S = {"crops": [], "errors": []}


def crop(name, src, box, zoom):
    try:
        im = Image.open(os.path.join(SHOTS, src)).convert("RGB")
        x0, y0, x1, y1 = box
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(im.width, x1), min(im.height, y1)
        part = im.crop((x0, y0, x1, y1))
        out = part.resize((part.width * zoom, part.height * zoom), Image.LANCZOS)
        p = os.path.join(SHOTS, "w124_%s.png" % name)
        out.save(p)
        S["crops"].append({"name": "w124_" + name, "png": p, "box": [x0, y0, x1, y1], "zoom": zoom})
        return im, (x0, y0, x1, y1)
    except Exception as e:
        S["errors"].append("%s: %s" % (name, str(e)[:200]))
        return None, None


# hood surface, above the face: the streaks
crop("hood_streaks", "w121_head_front.png", (640, 10, 900, 200), 5)
# the face and its immediate hood opening
crop("face_in_hood", "w121_head_front.png", (660, 40, 890, 250), 5)
# shoulder yoke, where the cloak meets the collar
crop("yoke", "w121_head_front.png", (590, 140, 960, 260), 4)
# a cloak panel edge-on, from the torso frame
crop("panel_edge", "w121_torso_front.png", (620, 180, 720, 480), 6)
# the feet, from the torso frame (the low shot was under the floor)
crop("feet", "w121_torso_front.png", (690, 500, 830, 620), 7)

with open(REPORT, "w") as fh:
    fh.write(json.dumps(S, indent=1))
print(json.dumps(S, indent=1))
