"""w120_crop.py -- enlarge the parts of the w119 frames that cannot be judged at 1526x862.

The turnaround says the garment now hangs like a cape. Two questions it cannot answer at that scale,
and neither needs a fresh editor launch:

  1. THE FACE, centred in the hood. w119_front_head missed the head entirely: `set_control_rotation`
     sets yaw and the pitch does not reach the camera in this pawn, so the close-up framed the
     ribcage. The head is present in w119_front_full at ~100 px tall, which is enough to measure a
     centring offset in pixels and not enough to see a defect.
  2. THE FEET. The figure hovers or it does not, and "it looks like it floats" is a claim about a
     handful of pixels at the contact point.

So this crops and nearest-neighbour upscales those regions out of the frames already on disk, and
prints the measured pixel extents so the numbers are in the report and not only in the image.

Writes Saved/shots/w120_*.png and _staging/w120_crop.json.
"""

import json
import os
from PIL import Image

SHOTS = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w120_crop.json"
S = {"crops": [], "measures": {}, "errors": []}


def crop(name, src, box, zoom):
    try:
        im = Image.open(os.path.join(SHOTS, src)).convert("RGB")
        x0, y0, x1, y1 = box
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(im.width, x1); y1 = min(im.height, y1)
        part = im.crop((x0, y0, x1, y1))
        out = part.resize((part.width * zoom, part.height * zoom), Image.NEAREST)
        p = os.path.join(SHOTS, "w120_%s.png" % name)
        out.save(p)
        S["crops"].append({"name": "w120_" + name, "src": src, "box": [x0, y0, x1, y1],
                           "zoom": zoom, "out_size": [out.width, out.height], "png": p})
        return im, (x0, y0, x1, y1)
    except Exception as e:
        S["errors"].append("%s: %s" % (name, str(e)[:200]))
        return None, None


# ---- 1. head, from the front-full frame -------------------------------------------------------
im, box = crop("head_front_full", "w119_front_full.png", (700, 180, 830, 330), 6)
if im is not None:
    # the face is the brightest warm cluster inside the hood; find its horizontal centre of mass
    # and compare it with the centre of the cloak silhouette on the same rows.
    px = im.load()
    rows = range(196, 300)
    darks, faces = [], []
    for x in range(690, 850):
        for y in rows:
            r, g, b = px[x, y]
            if r > 105 and g > 85 and b > 75 and r >= b + 8:
                faces.append((x, y, r))
    # silhouette: anything brighter than the night sky (which is < 25) in a wider band
    for x in range(640, 900):
        for y in rows:
            r, g, b = px[x, y]
            if r + g + b > 90:
                darks.append(x)
    if faces:
        fx = [p[0] for p in faces]
        S["measures"]["face_x"] = {"min": min(fx), "max": max(fx),
                                   "mean": round(sum(fx) / len(fx), 2), "n": len(fx)}
        S["measures"]["face_y"] = {"min": min(p[1] for p in faces),
                                   "max": max(p[1] for p in faces)}
    if darks:
        S["measures"]["torso_x"] = {"min": min(darks), "max": max(darks)}
        c = (min(darks) + max(darks)) / 2.0
        S["measures"]["torso_centre_x"] = round(c, 1)
        if faces:
            S["measures"]["face_offset_from_torso_centre_px"] = round(
                sum(f[0] for f in faces) / len(faces) - c, 1)

# ---- 2. feet, from the same frame --------------------------------------------------------------
im, box = crop("feet_front_full", "w119_front_full.png", (690, 500, 830, 610), 6)
if im is not None:
    px = im.load()
    bx0, by0, bx1, by1 = box
    # the shoes are the darkest saturated cluster at the bottom of the figure; the snow is bright
    # and the night sky above the horizon is near-black, so scan the row range under the hem only.
    bottom = None
    for y in range(by1 - 1, by0, -1):
        row = [x for x in range(bx0, bx1) if sum(px[x, y]) > 150]
        if len(row) > 6:
            bottom = y
            break
    S["measures"]["lowest_bright_snow_row"] = bottom

# ---- 3. the two rectangles in the left cloak panel ---------------------------------------------
crop("left_cloak_holes", "w119_left_cloak.png", (720, 350, 830, 540), 8)

# ---- 4. the front cloak alone, so the opening is judged without the body behind it -------------
crop("front_cloak_body", "w119_front_cloak.png", (690, 200, 860, 560), 4)

with open(REPORT, "w") as fh:
    fh.write(json.dumps(S, indent=1))
print(json.dumps(S, indent=1)[:3000])
