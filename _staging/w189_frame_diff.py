"""w189_frame_diff.py -- what moved between the captures, and was it the cape?

The w188 report says the RIG is frozen (max bone delta 0.00 cm over 66 frames) while the PNG file
sizes differ, which can mean two very different things:

  * the world is ticking and the cape is simulating -- the difference is cloth;
  * the world is not ticking at all and the difference is render noise.

Those are separated by a control: a background patch that contains no geometry of his. Anything
that changes there is noise and must be subtracted from the claim before the cape's number means
anything. Nothing in this script judges the frames; it counts pixels, and the verdict is read off
the numbers plus a look at the same frames.

Run: python _staging/w189_frame_diff.py
"""

import json

import numpy as np
from PIL import Image

SHOTS = r"E:/GNight/Saved/shots/"
OUT = r"E:/GNight/_staging/w189_frame_diff.json"

# His silhouette in the 320 cm framing sits roughly here (read off w188_walk_a.png); the cape band
# is the torso-to-hem span, and the control patches are sky left of him and ground right of him,
# both far from the figure.
ACTOR_BOX = (600, 120, 960, 660)          # x0, y0, x1, y1
CAPE_BOX = (660, 230, 900, 600)
CONTROL_BACKGROUND = (60, 60, 420, 300)   # sky, no geometry
CONTROL_GROUND = (1000, 600, 1400, 820)   # lit ground, no figure

PAIRS = [("walk_a", "walk_b"), ("walk_a", "walk_c"), ("walk_a", "walk_d"),
         ("pin_a", "pin_b"), ("pin_a", "pin_c"), ("walk_d", "pin_a")]


def load(name):
    return np.asarray(Image.open(SHOTS + "w188_%s.png" % name).convert("RGB"), dtype=np.float32)


def luma(a):
    return 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]


def region_stats(la, lb, box, thresh=10.0):
    x0, y0, x1, y1 = box
    d = np.abs(la[y0:y1, x0:x1] - lb[y0:y1, x0:x1])
    moved = int((d > thresh).sum())
    total = int(d.size)
    return {"box": list(box), "pixels": total, "changed_gt10": moved,
            "pct_changed": round(100.0 * moved / max(1, total), 3),
            "mean_abs": round(float(d.mean()), 4),
            "max_abs": round(float(d.max()), 2)}


def main():
    R = {"pairs": {}, "boxes": {"actor": ACTOR_BOX, "cape": CAPE_BOX,
                                "control_background": CONTROL_BACKGROUND,
                                "control_ground": CONTROL_GROUND}}
    for a, b in PAIRS:
        ia, ib = load(a), load(b)
        la, lb = luma(ia), luma(ib)
        key = "%s_vs_%s" % (a, b)
        R["pairs"][key] = {
            "cape": region_stats(la, lb, CAPE_BOX),
            "actor": region_stats(la, lb, ACTOR_BOX),
            "control_background": region_stats(la, lb, CONTROL_BACKGROUND),
            "control_ground": region_stats(la, lb, CONTROL_GROUND),
        }
        c = R["pairs"][key]
        print("[w189] %-18s cape %6d px (%5.2f%%)  actor %6d px  ctrl_bg %5d px  ctrl_gnd %5d px"
              % (key, c["cape"]["changed_gt10"], c["cape"]["pct_changed"],
                 c["actor"]["changed_gt10"], c["control_background"]["changed_gt10"],
                 c["control_ground"]["changed_gt10"]))

    # Verdict on the pair that has the longest separation with no pose change.
    key = "walk_a_vs_walk_c"
    c = R["pairs"][key]
    noise = max(c["control_background"]["changed_gt10"], c["control_ground"]["changed_gt10"])
    signal = c["cape"]["changed_gt10"]
    R["verdict"] = {
        "cape_changed_px": signal,
        "control_noise_px": noise,
        "ratio_cape_over_noise": (round(float(signal) / noise, 2) if noise else None),
        "cape_is_moving": bool(signal > 20 * max(1, noise)),
    }
    print("[w189] cape changed px=%d   control noise px=%d   ratio=%s   cape_is_moving=%s"
          % (signal, noise, R["verdict"]["ratio_cape_over_noise"],
             R["verdict"]["cape_is_moving"]))

    with open(OUT, "w") as f:
        json.dump(R, f, indent=1)
    print("[w189] wrote " + OUT)


main()
