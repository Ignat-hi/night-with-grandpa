"""W22 frame analysis: ASCII luma map + region stats, so a silhouette can be inspected
without a viewer. Usage:
    py _staging/w22_zoom.py map <png> [cols]
    py _staging/w22_zoom.py crop <png> <x y w h> <scale> <out.png>
    py _staging/w22_zoom.py stats <png> <x y w h>
"""
import sys, os
import numpy as np
from PIL import Image


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


RAMP = " .:-=+*#%@"


def _blocks(L, cols):
    h, w = L.shape
    rows = max(1, int(round(cols * h / w / 2.0)))
    ys = np.linspace(0, h, rows + 1).astype(int)
    xs = np.linspace(0, w, cols + 1).astype(int)
    return rows, ys, xs


def cmd_map(path, cols):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    h, w, _ = a.shape
    L = luma(a)
    rows, ys, xs = _blocks(L, cols)
    print("%s  %dx%d  min=%.0f max=%.0f mean=%.1f" % (os.path.basename(path), w, h,
                                                      L.min(), L.max(), L.mean()))
    print("--- MAX map ---")
    for i in range(rows):
        line = []
        for j in range(cols):
            blk = L[ys[i]:ys[i + 1], xs[j]:xs[j + 1]]
            line.append(RAMP[min(9, int(blk.max() / 25.6))] if blk.size else " ")
        print("%3d|%s" % (ys[i], "".join(line)))
    print("--- MIN map (dark features against sky) ---")
    for i in range(rows):
        line = []
        for j in range(cols):
            blk = L[ys[i]:ys[i + 1], xs[j]:xs[j + 1]]
            line.append(RAMP[min(9, int(blk.min() / 25.6))] if blk.size else " ")
        print("%3d|%s" % (ys[i], "".join(line)))
    print("   " + "".join(str((j // 10) % 10) if j % 10 == 0 else " " for j in range(cols)))


def cmd_crop(path, x, y, w, h, scale, out):
    im = Image.open(path).convert("RGB")
    im2 = im.crop((x, y, x + w, y + h)).resize((w * scale, h * scale), Image.NEAREST)
    a = np.asarray(im2).astype(np.float32)
    L = luma(a)
    # write both the image and an ASCII map of the upscaled crop so the shape is legible
    im2.save(out)
    cols = min(160, w * scale)
    rows = max(1, int(round(cols * (h * scale) / (w * scale) / 2.0)))
    ys = np.linspace(0, h * scale, rows + 1).astype(int)
    xs = np.linspace(0, w * scale, cols + 1).astype(int)
    print("%s -> %s  crop=(%d,%d,%d,%d) x%d  min=%.0f max=%.0f mean=%.1f"
          % (os.path.basename(path), out, x, y, w, h, scale, L.min(), L.max(), L.mean()))
    for i in range(rows):
        line = []
        for j in range(cols):
            blk = L[ys[i]:ys[i + 1], xs[j]:xs[j + 1]]
            line.append(RAMP[min(9, int(blk.max() / 25.6))] if blk.size else " ")
        print("   %s" % "".join(line))


def cmd_stats(path, x, y, w, h):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    L = luma(a)
    r = L[y:y + h, x:x + w]
    if r.size == 0:
        print("EMPTY REGION")
        return
    print("%s box=(%d,%d,%d,%d)  n=%d  max=%.1f  p999=%d  p99=%d  p95=%d  mean=%.1f  min=%.0f"
          % (os.path.basename(path), x, y, w, h, r.size, r.max(),
             int(np.percentile(r, 99.9)), int(np.percentile(r, 99)),
             int(np.percentile(r, 95)), r.mean(), r.min()))
    # how many pixels above a candidate "lit feature" threshold, and where
    for t in (140, 160, 200):
        m = r >= t
        if m.any():
            yy, xx = np.nonzero(m)
            print("   >=%3d : %5d px   bbox x[%d..%d] y[%d..%d]"
                  % (t, m.sum(), xx.min(), xx.max(), yy.min(), yy.max()))
        else:
            print("   >=%3d :     0 px" % t)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "map":
        cmd_map(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 120)
    elif c == "crop":
        cmd_crop(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]),
                 int(sys.argv[6]), int(sys.argv[7]), sys.argv[8])
    elif c == "stats":
        cmd_stats(sys.argv[2], *[int(v) for v in sys.argv[3:7]])
