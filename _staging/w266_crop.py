"""w266_crop.py -- crop, upscale and grade regions so the plates can be judged by eye.

Usage: python _staging/w266_crop.py out.png x0 y0 x1 y1 [x0 y0 x1 y1 ...]
Writes one PNG per region, plus a combined strip. Percentile-stretched: a VIEWING AID only.
"""

import sys

import numpy as np
from PIL import Image, ImageDraw

FRAMES = {
    "90": r"E:/GNight/Saved/shots/w264_v_full90.png",
    "34": r"E:/GNight/Saved/shots/w264_v_full34.png",
}


def grad(a, lo_p=1.0, hi_p=99.5, gamma=1.6):
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    lo, hi = np.percentile(lum, lo_p), np.percentile(lum, hi_p)
    g = np.clip((a - lo) / max(hi - lo, 1e-3), 0, 1) ** (1 / gamma) * 255.0
    return np.clip(g, 0, 255)


def main():
    out = sys.argv[1]
    nums = [int(v) for v in sys.argv[2:6]]
    x0, y0, x1, y1 = nums
    tiles = []
    for key, path in FRAMES.items():
        im = Image.open(path).convert("RGB")
        a = np.asarray(im).astype(np.float32)[y0:y1, x0:x1]
        img = Image.fromarray(grad(a).astype(np.uint8))
        scale = max(1, min(4, int(900 / max(x1 - x0, 1))))
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
        tiles.append(("yaw " + key, img))
    w = sum(t[1].width for t in tiles)
    h = max(t[1].height for t in tiles)
    comb = Image.new("RGB", (w, h + 20), (0, 0, 0))
    d = ImageDraw.Draw(comb)
    x = 0
    for lbl, img in tiles:
        comb.paste(img, (x, 20))
        d.text((x + 4, 4), lbl, fill=(255, 255, 0))
        x += img.width
    comb.save(out)
    print("%s  %s  region=(%d,%d)-(%d,%d)  scale=%dx" % (out, comb.size, x0, y0, x1, y1, scale))


if __name__ == "__main__":
    main()
