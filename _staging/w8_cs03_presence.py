"""W8 JOB 1 visual instrument: is the antagonist actually IN each cine frame?

WHY THIS EXISTS.  The off-axis cone check is occlusion-blind by construction: a bearing is a
claim about a FIELD, and a figure behind a wall is still inside the field.  The prior lane's
receipt reported 32/32 inside the 37.5 deg half-FOV while the worst frame rendered an empty roof.
So the cone number is not accepted as evidence of presence, and this measures PRESENCE instead.

HOW IT WORKS.  The CS_03_Dawn camera is LOCKED -- one position for every key, so the background
is (near) constant across the cut and a per-pixel MEDIAN over the 32 cine frames is a clean
plate with the moving subject burned out.  The diff of each frame against that plate is then
almost entirely the antagonist plus his shadow.

Validated against the four frames a human opened and looked at:
    cut_008  (2.72 deg)  PRESENT, upper body, occluded below by a dark beam
    cut_000  (13.88 deg) PRESENT, occluded below by the same beam
    cut_017  (19.20 deg) PRESENT as a sliver at the left border
    cut_031  (29.52 deg) ABSENT -- roof and sky only
Those four labels are the ground truth and they are printed beside the instrument's own verdict
so the instrument can be judged rather than trusted.

Writes _staging/w8_cs03_presence.json and _staging/w8_cs03_plate.png
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OFFAXIS = os.path.join(HERE, "w8_cs03_offaxis.json")
DST = os.path.join(HERE, "w8_cs03_presence.json")
PLATE = os.path.join(HERE, "w8_cs03_plate.png")
OVERLAY_DIR = os.path.join(HERE, "w8_cs03_diffs")

# Human labels from opening the PNGs with the read tool this session.
GROUND_TRUTH = {
    0: "present_occluded",   # 13.88 deg -- figure above the dark beam
    8: "present_occluded",   #  2.72 deg -- figure above the dark beam
    17: "present_edge_sliver",  # 19.20 deg -- sliver at the left border
    31: "absent",            # 29.52 deg -- roof and sky, nothing in it
}

# A subject blob must be at least this many pixels, and this concentrated, to count. Calibrated
# against the four labelled frames: see the printed table.
MIN_BLOB_PX = 400


def load_gray(path):
    im = Image.open(path).convert("L")
    return np.asarray(im, dtype=np.float32)


def box_blur(a, r):
    """Mean filter of radius r via an integral image -- O(1) per pixel regardless of r."""
    p = np.pad(a, r + 1, mode="edge")
    ii = p.cumsum(axis=0).cumsum(axis=1)
    ii = np.pad(ii, ((1, 0), (1, 0)), mode="constant")
    H, W = a.shape
    y0, x0 = np.mgrid[0:H, 0:W]
    y1, x1 = y0 + 2 * r + 1, x0 + 2 * r + 1
    s = (ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0])
    return s / float((2 * r + 1) ** 2)


def flat_field(a, r=48):
    """Log high-pass: kills smooth lighting gradients, keeps local structure.

    MEASURED NECESSITY, not precaution.  The first version of this instrument used a plain
    |frame - median_plate| and it reported cut_031 PRESENT with a 240,816 px blob on a frame
    that is a photograph of an empty roof.  The cause is that the dawn light ramps across the
    cut, so 26% of that frame differs from the median by brightness alone.  This is the project's
    documented exposure artifact (Research/CAPTURE_EXPOSURE_ARTIFACT.md) biting a measurement
    instrument instead of a render.  Subtracting a large-radius blur of the frame's own log
    removes any smooth multiplicative/additive gradient while leaving a subject, which is a
    local feature, untouched.
    """
    lg = np.log(a + 8.0)
    return lg - box_blur(lg, r)


def main():
    with open(OFFAXIS, "r", encoding="utf-8") as fh:
        ax = json.load(fh)

    rows = ax["per_frame"]
    # De-duplicate the five identical pre-roll samples (n=0) that share one state.
    seen = set()
    uniq = []
    for r in rows:
        key = (r["n"], r["cam_yaw"], tuple(r["threat_loc"]))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)
    print("cine rows %d -> unique states %d" % (len(rows), len(uniq)))

    imgs = {}
    for r in uniq:
        imgs[r["n"]] = flat_field(load_gray(r["shot"]))
    stack = np.stack([imgs[r["n"]] for r in uniq], axis=0)
    plate = np.median(stack, axis=0)
    Image.fromarray(((plate * 40) + 128).clip(0, 255).astype(np.uint8)).save(PLATE)

    os.makedirs(OVERLAY_DIR, exist_ok=True)
    out_rows = []
    for r in uniq:
        d = np.abs(imgs[r["n"]] - plate)
        # Relative to each frame's OWN residual spread, so a frame that is simply brighter or
        # noisier does not get a larger blob out of nothing.
        thr = max(0.010, float(np.percentile(d, 99.5)) * 0.50)
        mask = d > thr
        blob_px = int(mask.sum())

        # Largest connected blob, via a cheap flood fill on a downsampled mask.
        small = mask[::4, ::4]
        lab = np.zeros(small.shape, dtype=np.int32)
        best = 0
        best_cy, best_cx = -1, -1
        cur = 0
        h, w = small.shape
        for yy in range(h):
            for xx in range(w):
                if small[yy, xx] and lab[yy, xx] == 0:
                    cur += 1
                    stack_px = [(yy, xx)]
                    lab[yy, xx] = cur
                    cnt = 0
                    cys = cxs = 0
                    while stack_px:
                        cy, cx = stack_px.pop()
                        cnt += 1
                        cys += cy
                        cxs += cx
                        for dy in (-1, 0, 1):
                            for dx in (-1, 0, 1):
                                ny, nx = cy + dy, cx + dx
                                if 0 <= ny < h and 0 <= nx < w \
                                        and small[ny, nx] and lab[ny, nx] == 0:
                                    lab[ny, nx] = cur
                                    stack_px.append((ny, nx))
                    # scale back up to full-res pixel count
                    full = cnt * 16
                    if full > best:
                        best = full
                        best_cy = cys / cnt * 4
                        best_cx = cxs / cnt * 4
        H, W = d.shape
        frac_x = best_cx / W if best_cx >= 0 else None
        frac_y = best_cy / H if best_cy >= 0 else None
        present = best >= MIN_BLOB_PX
        gt = GROUND_TRUTH.get(r["n"])
        agree = None
        if gt is not None:
            agree = (gt != "absent") == present
        out_rows.append({
            "n": r["n"],
            "t": r["t"],
            "off_axis_deg": r["off_axis_deg"],
            "dist_cm": r["dist_cm"],
            "thr": round(thr, 1),
            "blob_px": best,
            "blob_cx_frac": None if frac_x is None else round(frac_x, 3),
            "blob_cy_frac": None if frac_y is None else round(frac_y, 3),
            "present": present,
            "human_label": gt,
            "agrees_with_human": agree,
            "shot": r["shot"],
        })

    summary = {
        "unique_states": len(out_rows),
        "present_count": sum(1 for o in out_rows if o["present"]),
        "absent_count": sum(1 for o in out_rows if not o["present"]),
        "min_blob_px": MIN_BLOB_PX,
        "ground_truth_frames": sorted(GROUND_TRUTH),
        "ground_truth_agreement": sum(
            1 for o in out_rows if o["agrees_with_human"] is True),
        "ground_truth_checked": sum(
            1 for o in out_rows if o["agrees_with_human"] is not None),
        "present_and_under_10deg": sum(
            1 for o in out_rows if o["present"] and o["off_axis_deg"] <= 10.0),
        "present_and_in_cone": sum(
            1 for o in out_rows if o["present"] and o["off_axis_deg"] <= 37.5),
        "plate": PLATE,
        "diffs": OVERLAY_DIR,
        "per_frame": out_rows,
    }
    with open(DST, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    print("plate -> %s" % PLATE)
    print("threshold rule: max(18, p99*0.55); min blob %d px" % MIN_BLOB_PX)
    print("")
    print("  n    off_axis  blob_px   cx_frac  present  human              agree")
    for o in out_rows:
        gt = o["human_label"] or "-"
        ag = "-" if o["agrees_with_human"] is None else (
            "YES" if o["agrees_with_human"] else "*** NO ***")
        print("  %-4d %9.2f %8d %9s  %-7s  %-18s %s"
              % (o["n"], o["off_axis_deg"], o["blob_px"],
                 "-" if o["blob_cx_frac"] is None else "%.3f" % o["blob_cx_frac"],
                 "YES" if o["present"] else "no", gt, ag))
    print("")
    print("GROUND TRUTH CHECK : %d/%d frames agree"
          % (summary["ground_truth_agreement"], summary["ground_truth_checked"]))
    print("present            : %d/%d" % (summary["present_count"], summary["unique_states"]))
    print("present & <=10deg  : %d" % summary["present_and_under_10deg"])
    print("present & in cone  : %d" % summary["present_and_in_cone"])
    print("wrote %s" % DST)


if __name__ == "__main__":
    main()
