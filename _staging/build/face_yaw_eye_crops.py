# -*- coding: utf-8 -*-
r"""
face_yaw_eye_crops.py -- magnified crops of the EYES in the PIE frames, plus the gate's own statistic.

WHY THIS FILE IS SEPARATE FROM face_yaw_crops.py
That one crops the editor-world passes, which turned out to be void: a component transform written
after the actor is registered does not reach the renderer on this build, so its "corrected" frames
are a second photograph of the uncorrected state.  The proof is
Research/evidence/face_yaw_correction/COMPARE_az270_asauthored_vs_corrected_x3.png -- two frames
from ONE camera azimuth at rel_yaw 180 and rel_yaw -90, identical.  These crops are taken from the
PIE frames instead, where AGNThreat::BeginPlay set the yaw and the log receipt reads
"[GNLog] threat face yaw applied=1 rel_yaw=-90.000".

THE NEGATIVE CONTROL IS PART OF THE EVIDENCE, not an afterthought.  pie_az000 is the frontal frame
and pie_az180 is the frame from directly behind his head.  A pair of bright points that is really
EYES must be present in one and absent in the other; a pair that is really a specular highlight or a
piece of the park behind him would be present in both.  Both crops are committed.

THE GATE STATISTIC, and what it is NOT
Criterion 1 is E4["c1_breathing_min"], the (max-min)/mean band 0.15-0.45, and criterion 4 is
max/min <= 1.5.  Those are computed here on a patch centred between the two eye points, and the
patch geometry is written into the receipt so the number is auditable.

This is NOT a run of the gate.  eyes_flicker_gate_e4/e5.py owns the gate's own rect, its settle
policy and its sampling loop, and re-deriving a verdict from a different patch would be exactly the
"green by a different instrument" move this project keeps retracting.  What is reported here is a
number on a named patch plus what the pixels look like, and the gate itself is left to be re-run.

The known instrument defect is carried forward rather than fixed: sampling averages 2.365 s against
a nominal 0.5 s because CaptureViewport alone costs 0.642 s.  0.5 s is below the instrument's floor,
so no flicker rate is claimed from a single frame and no threshold is widened.

RUN  python _staging\build\face_yaw_eye_crops.py
"""

import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, r"E:\GNight\_staging\build")

import crop_magnify  # noqa: E402  reused verbatim; only OUT_DIR is redirected

OUT_DIR = r"E:\GNight\Research\evidence\face_yaw_correction"
RECEIPT = r"E:\GNight\_staging\build\face_yaw_eye_crops_result.json"
crop_magnify.OUT_DIR = OUT_DIR

# Located by eye in pie_az000.png: two glowing points at ~(748,467) and ~(783,467), ~35 px apart.
# Stored as (x, y, w, h) because that is how crop_magnify.crop takes them, and converted to PIL's
# (left, upper, right, lower) at each call site -- PIL's crop silently wants corners, and passing it
# (x, y, w, h) raises "Coordinate 'right' is less than 'left'" the moment w < x.
EYE_PATCH = (713, 437, 105, 61)          # x, y, w, h -- spans both eyes with margin
C1_BAND = (0.15, 0.45)
C4_MAX_RATIO = 1.5


def pil_box(box):
    x, y, w, h = box
    return (x, y, x + w, y + h)


def stats(src, box):
    from PIL import Image
    im = Image.open(src).convert("RGB").crop(pil_box(box))
    px = list(im.getdata())
    lum = sorted(0.299 * r + 0.587 * g + 0.114 * b for r, g, b in px)
    n = len(lum)
    mean = sum(lum) / n
    mn, mx = lum[0], lum[-1]
    c1 = (mx - mn) / mean if mean else float("nan")
    c4 = (mx / mn) if mn > 0 else float("inf")
    return {"src": os.path.basename(src), "box": list(box), "n_px": n,
            "min": round(mn, 2), "mean": round(mean, 2), "max": round(mx, 2),
            "p50": round(lum[n // 2], 2), "p95": round(lum[int(n * .95)], 2),
            "p99": round(lum[min(n - 1, int(n * .99))], 2),
            "c1_breathing_min": round(c1, 4),
            "c1_in_band": bool(C1_BAND[0] <= c1 <= C1_BAND[1]),
            "c4_max_over_min": round(c4, 4),
            "c4_ok": bool(c4 <= C4_MAX_RATIO)}


def brightest_two(src, box):
    """Locate the two brightest COMPACT peaks in the patch and report their separation in px.

    Reported rather than assumed, because the whole investigation started from a claim that a bright
    pair 13 cm apart was "two eyes" when it was a row of teeth.  A separation in px plus the crop
    image is the evidence; the number alone is not.
    """
    from PIL import Image
    im = Image.open(src).convert("L").crop(pil_box(box))
    w, h = im.size
    px = list(im.getdata())
    lum = [0.299 * 0 + 0.0 for _ in range(0)]     # placeholder, replaced below
    lum = list(im.getdata())
    lum = [float(v) for v in lum]
    peak = max(lum)
    if peak <= 0:
        return None
    thr = peak * 0.60
    mask = [[lum[y * w + x] >= thr for x in range(w)] for y in range(h)]
    seen = [[False] * w for _ in range(h)]
    blobs = []
    for y in range(h):
        for x in range(w):
            if not mask[y][x] or seen[y][x]:
                continue
            stack = [(x, y)]
            seen[y][x] = True
            pts = []
            while stack:
                cx, cy = stack.pop()
                pts.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            if len(pts) >= 2:
                blobs.append(pts)
    blobs.sort(key=len, reverse=True)
    top = blobs[:2]
    cents = [(sum(p[0] for p in b) / len(b), sum(p[1] for p in b) / len(b)) for b in top]
    out = {"threshold_frac_of_peak": 0.60, "n_blobs": len(blobs),
           "top2_px_area": [len(b) for b in top],
           "centroids_in_patch": [[round(c[0], 1), round(c[1], 1)] for c in cents]}
    if len(cents) == 2:
        d = ((cents[0][0] - cents[1][0]) ** 2 + (cents[0][1] - cents[1][1]) ** 2) ** 0.5
        out["centroid_separation_px"] = round(d, 1)
        out["centroids_same_row_within_6px"] = bool(abs(cents[0][1] - cents[1][1]) <= 6)
    return out


def main():
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    rows = []
    for az, note in ((0, "FRONTAL - the camera is on his nose, face azimuth 0 by measurement"),
                     (180, "NEGATIVE CONTROL - the camera is directly behind his head"),
                     (90, "his left profile"),
                     (270, "his right profile - where the face pointed BEFORE the correction")):
        src = os.path.join(OUT_DIR, "pie_az%03d.png" % az)
        if not os.path.isfile(src):
            rows.append({"az": az, "error": "missing %s" % src})
            continue
        rec = {"az": az, "note": note}
        rec["stats"] = stats(src, EYE_PATCH)
        rec["blobs"] = brightest_two(src, EYE_PATCH)
        dst = os.path.join(OUT_DIR, "pie_az%03d_eyes_x8.png" % az)
        # brightness 1.0: these frames are dark but the eyes are already the brightest thing in the
        # patch, so dividing would only clip them.  The divisor is recorded in the filename anyway.
        crop_magnify.crop(src, dst, EYE_PATCH[0], EYE_PATCH[1], EYE_PATCH[2], EYE_PATCH[3], 8, 1.0)
        rec["crop"] = dst
        rows.append(rec)
        s = rec["stats"]
        print("")
        print("  az %03d  %s" % (az, note))
        print("    patch min %.2f  mean %.2f  max %.2f  p50 %.2f  p99 %.2f"
              % (s["min"], s["mean"], s["max"], s["p50"], s["p99"]))
        print("    criterion 1  (max-min)/mean = %.4f   band %s -> %s"
              % (s["c1_breathing_min"], C1_BAND, "IN BAND" if s["c1_in_band"] else "OUT OF BAND"))
        print("    criterion 4  max/min = %.4f   limit %.1f -> %s"
              % (s["c4_max_over_min"], C4_MAX_RATIO, "OK" if s["c4_ok"] else "EXCEEDS"))
        if rec["blobs"]:
            b = rec["blobs"]
            print("    brightest blobs: %d found, top-2 areas %s, separation %s px, same row: %s"
                  % (b["n_blobs"], b.get("top2_px_area"),
                     b.get("centroid_separation_px"), b.get("centroids_same_row_within_6px")))
    with open(RECEIPT, "w", encoding="utf-8") as fh:
        json.dump({"eye_patch": list(EYE_PATCH),
                   "c1_band": list(C1_BAND), "c4_max_ratio": C4_MAX_RATIO,
                   "instrument_defect": ("nominal sample period 0.5 s is below this instrument's "
                                         "floor: CaptureViewport alone costs 0.642 s and sampling "
                                         "averages 2.365 s, so no flicker rate is claimed here"),
                   "rows": rows}, fh, indent=1)
    print("")
    print("receipt: %s" % RECEIPT)


if __name__ == "__main__":
    main()
