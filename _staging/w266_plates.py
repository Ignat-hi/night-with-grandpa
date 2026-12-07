"""w266_plates.py -- locate the bright blobs beside the silhouette in the yaw-90 frame.

PURPOSE. The w264 pass recorded "two detached pale plates beside the silhouette at yaw 90" as
unexplained. That frame is on disk, so the blobs can be measured now instead of re-shot: bounding
boxes, peak and median luminance, area, and -- the decisive part -- whether each blob's screen
position is consistent with a FIXED WORLD OBJECT (park geometry, in which case it moves between yaw
34 and yaw 90 as the subject moves under it) or with the SUBJECT (in which case it tracks the
silhouette).

Method: threshold on luminance, 4-connected components, filter by area, report. No assumptions
about where anything is. Prints the same table for every frame given, so the comparison is like for
like.
"""

import sys

import numpy as np
from PIL import Image


def label(mask):
    """4-connected components, iterative flood fill (no scipy in this environment's guarantee)."""
    h, w = mask.shape
    lab = np.zeros((h, w), dtype=np.int32)
    n = 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if lab[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        lab[y0, x0] = n
        while stack:
            y, x = stack.pop()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                    lab[ny, nx] = n
                    stack.append((ny, nx))
    return lab, n


def report(path, thresh=110.0, min_area=250):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    print("=" * 100)
    print("%s  %dx%d  thresh=%.0f" % (path.split("\\")[-1], im.width, im.height, thresh))
    print("   whole-frame: p50=%.1f p90=%.1f p99=%.1f max=%.0f  >=%.0f: %.3f%%" % (
        np.percentile(lum, 50), np.percentile(lum, 90), np.percentile(lum, 99), lum.max(),
        thresh, 100.0 * (lum > thresh).mean()))

    # Downsample the mask before labelling so 1-px noise cannot dominate, then upscale the verdict.
    small = lum[::4, ::4]
    lab, n = label(small > thresh)
    blobs = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        area = ys.size * 16  # back to full-res pixels
        if area < min_area:
            continue
        x0, x1 = int(xs.min()) * 4, int(xs.max()) * 4 + 4
        y0, y1 = int(ys.min()) * 4, int(ys.max()) * 4 + 4
        sub = lum[y0:y1, x0:x1]
        blobs.append({
            "box": [x0, y0, x1, y1],
            "w": x1 - x0, "h": y1 - y0,
            "area": int(area),
            "p50": float(np.percentile(sub, 50)),
            "max": float(sub.max()),
            "cx": round((x0 + x1) / 2.0, 1), "cy": round((y0 + y1) / 2.0, 1),
        })
    blobs.sort(key=lambda b: -b["area"])
    print("   %d component(s) >= %d px" % (len(blobs), min_area))
    for b in blobs[:14]:
        print("     box=%-26s %4dx%-4d area=%7d  p50=%6.1f  max=%5.0f  centre=(%7.1f,%7.1f)" % (
            str(b["box"]), b["w"], b["h"], b["area"], b["p50"], b["max"], b["cx"], b["cy"]))
    return blobs


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        args = [
            r"E:/GNight/Saved/shots/w264_v_full90.png",
            r"E:/GNight/Saved/shots/w264_v_full34.png",
            r"E:/GNight/Saved/shots/w264_v_face.png",
            r"E:/GNight/Saved/shots/w264_v_shoulders.png",
        ]
    for p in args:
        try:
            report(p)
        except Exception as e:
            print("%s FAILED %s" % (p, e))
