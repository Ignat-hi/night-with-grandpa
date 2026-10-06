# Independent instrument check for the E4 eyes gate.
#
# The gate script does NOT compute pixel churn (grep: no 'churn' in
# eyes_flicker_gate_e4.py), so the "96% of pixels move >3/255 between captures"
# figure quoted in the brief is not reproducible from this script. This measures
# it, plus the only question that decides whether criterion 1 is measurable at
# all: does the 60x60 eye patch respond to EyeEmissive?
#
# READ ONLY on the PNGs. Touches nothing.

import glob
import json
import os

import numpy as np
from PIL import Image

PATCH = (426, 739, 60)          # (y, x, size) from the gate's eye_patch rect
OUT = r"E:\GNight\_staging\build\e4_instrument_check.json"

files = sorted(glob.glob(
    r"E:\GNight\Research\evidence\eyes_flicker_e4\gn16_e_flicker_*.png"))
if len(files) < 2:
    raise SystemExit("need at least 2 captures, found %d" % len(files))


def lum60(a):
    """Rec.601 luma, uint8 -> float64 0..255. Same definition the gate names."""
    return (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])


res = {"captures": len(files), "patch_rect_yxy": PATCH, "pairs": []}

prev_full = None
patch_series = []
patch_max_series = []
patch_p98_series = []
frame_mean_series = []

for f in files:
    a = np.asarray(Image.open(f).convert("RGB")).astype(np.float64)
    l = lum60(a)
    py, px, ps = PATCH
    p = l[py:py + ps, px:px + ps]
    patch_series.append(float(p.mean()))
    patch_max_series.append(float(p.max()))
    patch_p98_series.append(float(np.percentile(p, 98)))
    frame_mean_series.append(float(l.mean()))

    if prev_full is None:
        res["image_size"] = [int(a.shape[1]), int(a.shape[0])]
    else:
        d = np.abs(l - prev_full)
        res["pairs"].append({
            "pair": os.path.basename(files[len(patch_series) - 1]) + " -> "
                    + os.path.basename(f),
            "frac_pixels_churn_gt_3": float((d > 3.0).mean()),
            "mean_abs_delta_255": float(d.mean()),
            "max_abs_delta_255": float(d.max()),
        })
    prev_full = l

# The patch's own churn, which is what criterion 1 actually reads.
patch_arr = np.array(patch_series)
res["patch_mean_series"] = patch_series
res["patch_max_series"] = patch_max_series
res["patch_p98_series"] = patch_p98_series
res["frame_mean_series"] = frame_mean_series
res["patch_mean_min"] = float(patch_arr.min())
res["patch_mean_max"] = float(patch_arr.max())
res["patch_mean_amplitude_rel"] = float((patch_arr.max() - patch_arr.min()) / patch_arr.mean())
res["frame_mean_spread_255"] = float(np.array(frame_mean_series).max() - np.array(frame_mean_series).min())

# The decision-relevant question: is the patch's bright population - the eyes -
# moving at all, or is the wobble the dark majority of the rect?
mx = np.array(patch_max_series)
p98 = np.array(patch_p98_series)
res["patch_max_amplitude_rel"] = float((mx.max() - mx.min()) / mx.mean())
res["patch_p98_amplitude_rel"] = float((p98.max() - p98.min()) / p98.mean())

churns = [p["frac_pixels_churn_gt_3"] for p in res["pairs"]]
res["churn_gt3_min"] = min(churns)
res["churn_gt3_max"] = max(churns)
res["churn_gt3_mean"] = sum(churns) / len(churns)
res["criterion1_measurable"] = res["patch_max_amplitude_rel"] > 0.15

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=2)

print(json.dumps({k: v for k, v in res.items() if k != "pairs"}, indent=2))
print("\nper-pair churn >3/255:")
for p in res["pairs"]:
    print("  %-46s churn=%.4f  mean|d|=%.3f  max|d|=%.1f"
          % (p["pair"], p["frac_pixels_churn_gt_3"], p["mean_abs_delta_255"],
             p["max_abs_delta_255"]))
