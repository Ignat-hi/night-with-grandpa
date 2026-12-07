"""w191_walk_analyse.py -- did the w190 capture show a walking rig AND a moving cape?

w190 fixed the instrument (PIE was paused; it is now unpaused and the world clock advances 2.169 s
over 120 frames). This reads what the six samples actually recorded and separates the three claims
that are easy to conflate:

  1. LOCOMOTION  -- did his world location change? (the AI walked him)
  2. POSE        -- did the bones move RELATIVE TO HIS ORIGIN? (the clip is playing, not a statue
                    being dragged)
  3. CLOTH       -- did the cape's pixels change, above the render-noise floor measured in control
                    patches that contain none of his geometry?

Each is reported separately, and the frame difference is always paired with its control so a
nonzero number cannot be mistaken for motion when it is dither.

Usage: python _staging/w191_walk_analyse.py [prefix] [shots]
       defaults: prefix w190, shots 6
"""

import json
import math
import sys

import numpy as np
from PIL import Image

PREFIX = sys.argv[1] if len(sys.argv) > 1 else "w190"
NSHOT = int(sys.argv[2]) if len(sys.argv) > 2 else 6
SHOTS = r"E:/GNight/Saved/shots/"
REPORT = r"E:/GNight/_staging/%s_walk.json" % PREFIX
OUT = r"E:/GNight/_staging/%s_analyse.json" % PREFIX

ACTOR_BOX = (600, 120, 960, 660)
CAPE_BOX = (660, 230, 900, 600)
# Split, because the single box conflates the two things that can move in it: the head bobs ~1.4 cm
# on the Idle clip, and the garment swings. A change concentrated below the shoulders cannot be the
# head, and a change concentrated in the head band cannot be the cloth.
HEAD_BOX = (680, 230, 880, 375)
CLOTH_BOX = (655, 390, 905, 612)
CONTROL_BACKGROUND = (60, 60, 420, 300)
# The first choice for this patch was (1000,600)-(1400,820), bottom-right. It moved 21 966 px between
# consecutive frames of a static camera, because the PLAYER's own geometry sits in that corner -- the
# camera is the player's view, so a patch of "ground" there is partly the pawn. Moved left, away from
# both the figure and the player's body.
CONTROL_GROUND = (150, 620, 520, 800)


def load_img(name):
    # `name` is already the sample label ("w190_00"), so do not prepend the prefix again.
    return np.asarray(Image.open(SHOTS + "%s.png" % name).convert("RGB"),
                      dtype=np.float32)


def luma(a):
    return 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]


def stats(la, lb, box, thresh=10.0):
    x0, y0, x1, y1 = box
    d = np.abs(la[y0:y1, x0:x1] - lb[y0:y1, x0:x1])
    return {"changed_gt10": int((d > thresh).sum()), "pixels": int(d.size),
            "pct": round(100.0 * float((d > thresh).sum()) / max(1, d.size), 3)}


def dist(a, b):
    return math.sqrt(sum((a[k] - b[k]) ** 2 for k in range(3)))


def main():
    with open(REPORT, "r") as f:
        R = json.load(f)
    samples = R.get("samples") or []
    out = {"prefix": PREFIX, "world_advances": R.get("world_advances"),
           "branch": R.get("branch"), "settle_moved_cm": R.get("settle_moved_cm"),
           "pairs": {}}

    print("[w191] world_advances=%s branch=%s settle_moved=%s cm"
          % (R.get("world_advances"), R.get("branch"), R.get("settle_moved_cm")))

    # 1 + 2: locomotion and pose, per consecutive pair
    for i in range(1, len(samples)):
        a, b = samples[i - 1], samples[i]
        dc = None
        if a.get("clock_s") is not None and b.get("clock_s") is not None:
            dc = round(b["clock_s"] - a["clock_s"], 3)
        loc_d = (dist(a["threat_loc"], b["threat_loc"])
                 if a.get("threat_loc") and b.get("threat_loc") else None)
        pa, pb = a.get("pose_local") or {}, b.get("pose_local") or {}
        worst, who = 0.0, None
        for k in pb:
            if k not in pa:
                continue
            d = dist(pa[k], pb[k])
            if d > worst:
                worst, who = d, k
        key = "%s->%s" % (a["label"], b["label"])
        out["pairs"][key] = {"clock_delta_s": dc,
                             "locomotion_cm": round(loc_d, 2) if loc_d is not None else None,
                             "pose_max_delta_cm": round(worst, 2), "pose_worst_bone": who}
        print("[w191] %-20s clock=%+.3fs  locomotion=%6.2f cm  pose_max=%5.2f cm (%s)"
              % (key, dc or 0.0, loc_d or 0.0, worst, who))

    # 3: pixels, always next to the noise floor. The FIRST sample is excluded from the verdict:
    # when the pawn is teleported it falls and settles, which moves the camera and the spotlight for
    # a second and moved the ground control by 10 971 px in w190. The last consecutive pair is the
    # measurement; the first pair is still reported so the contamination stays visible.
    first, last = samples[0]["label"], samples[-1]["label"]
    pixel_pairs = [(samples[-3]["label"], samples[-2]["label"]),
                   (samples[-2]["label"], samples[-1]["label"]),
                   (first, last)]
    for a, b in pixel_pairs:
        la, lb = luma(load_img(a)), luma(load_img(b))
        cape = stats(la, lb, CAPE_BOX)
        head = stats(la, lb, HEAD_BOX)
        cloth = stats(la, lb, CLOTH_BOX)
        bg = stats(la, lb, CONTROL_BACKGROUND)
        gnd = stats(la, lb, CONTROL_GROUND)
        key = "%s_vs_%s" % (a, b)
        out["pairs"].setdefault(key, {})
        out["pairs"][key].update({"cape_changed_px": cape["changed_gt10"],
                                  "cape_pct": cape["pct"],
                                  "head_changed_px": head["changed_gt10"],
                                  "cloth_changed_px": cloth["changed_gt10"],
                                  "cloth_pct": cloth["pct"],
                                  "control_bg_px": bg["changed_gt10"],
                                  "control_ground_px": gnd["changed_gt10"]})
        print("[w191] pixels %-20s cape=%6d  head=%5d  CLOTH=%6d (%5.2f%%)  ctrl_bg=%d  ctrl_ground=%d"
              % (key, cape["changed_gt10"], head["changed_gt10"], cloth["changed_gt10"],
                 cloth["pct"], bg["changed_gt10"], gnd["changed_gt10"]))

    # verdict, stated as three independent claims
    locs = [s["threat_loc"] for s in samples if s.get("threat_loc")]
    loco_total = round(dist(locs[0], locs[-1]), 2) if len(locs) >= 2 else None
    poses = [s.get("pose_local") or {} for s in samples]
    pose_total = 0.0
    for i in range(1, len(poses)):
        for k in poses[i]:
            if k in poses[i - 1]:
                pose_total = max(pose_total, dist(poses[i - 1][k], poses[i][k]))
    cape_key = "%s_vs_%s" % (samples[-2]["label"], samples[-1]["label"])
    # Prefer a pair whose control patches are BOTH zero: that pair's difference cannot be camera,
    # pawn or lighting, so the only thing left in the figure's box is the figure.
    clean = [k for k in out["pairs"]
             if out["pairs"][k].get("control_bg_px") == 0
             and out["pairs"][k].get("control_ground_px") == 0
             and out["pairs"][k].get("cape_changed_px") is not None]
    if clean:
        cape_key = clean[-1]
    pair = out["pairs"][cape_key]
    cape_px = pair.get("cape_changed_px", 0)
    cloth_px = pair.get("cloth_changed_px", 0)
    head_px = pair.get("head_changed_px", 0)
    noise = max(pair.get("control_bg_px", 0), pair.get("control_ground_px", 0))
    out["verdict"] = {
        "pixel_pair_used": cape_key,
        "pixels_pair_controls_zero": bool(clean),
        "locomotion_total_cm": loco_total,
        "pose_max_delta_cm": round(pose_total, 2),
        "cape_changed_px": cape_px,
        "cloth_band_changed_px": cloth_px,
        "head_changed_px": head_px,
        "control_noise_px": noise,
        "rig_animates": bool(pose_total > 0.25),
        "actor_translates": bool((loco_total or 0) > 5.0),
        # cloth moving is claimed only when BOTH control patches are silent and the change below the
        # shoulders is larger than the head's, so a head bob cannot masquerade as a swinging cape
        "cape_moves": bool(noise == 0 and cloth_px > 500 and cloth_px > head_px),
    }
    v = out["verdict"]
    print("[w191] VERDICT locomotion=%.2f cm  pose_max=%.2f cm  cape=%d px  noise=%d"
          % (v["locomotion_total_cm"] or 0.0, v["pose_max_delta_cm"], cape_px, noise))
    print("[w191]   rig_animates=%s actor_translates=%s cape_moves=%s"
          % (v["rig_animates"], v["actor_translates"], v["cape_moves"]))

    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
    print("[w191] wrote " + OUT)


main()
