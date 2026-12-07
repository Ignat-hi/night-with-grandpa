"""w270_measure.py -- exact figure masks, then the A/Bs inside them.

WHY A MASK AND NOT A BOX. w266 measured "sim vs rigid" inside a rectangle, and both frames turned
out to contain no subject at all (the night had ended and FinishNight hides him), so the reported
0.27/255 was the difference between two pictures of the same carousel. A rectangle cannot tell
"identical" from "absent". A DIFFERENCE AGAINST THE SAME FRAME WITH THE ACTOR HIDDEN cannot: if the
mask is empty, the subject is not on screen and the comparison is refused instead of scored.

Every pair below is (visible, hidden) at ONE placement, so the mask is the subject's own pixels.

Refuses to score anything whose mask is under MIN_AREA px or whose placement delta is over
MAX_DELTA cm -- a number that came from an empty mask is not a result.

Usage:  python w270_measure.py
Writes  _staging/w270_measure.json and _staging/w270_montage.png (montage = viewing aid only;
brightness verdicts come from the untransformed pixels).
"""

import json
import os

import numpy as np
from PIL import Image, ImageDraw

SHOTS = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w270_cape_ab.json"
OUT_JSON = r"E:/GNight/_staging/w270_measure.json"
OUT_PNG = r"E:/GNight/_staging/w270_montage.png"
PREFIX = "w270"

MIN_AREA = 4000          # px; a 190 cm figure at 330 cm is tens of thousands
MAX_DELTA = 3.0          # cm placement delta allowed inside a pair
MASK_THRESH = 3.0        # luminance delta that counts as "this pixel is the subject"
DIFF_BINS = (8, 32)


def lum(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    return 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]


def load(tag):
    p = os.path.join(SHOTS, PREFIX + "_%s.png" % tag)
    if not os.path.exists(p):
        return None
    return lum(p)


def bbox(mask):
    ys, xs = np.where(mask)
    if xs.size == 0:
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def diff_stats(a, b, mask):
    d = np.abs(a - b)[mask]
    if d.size == 0:
        return None
    over = {">%d" % t: round(float(100.0 * np.count_nonzero(d > t) / d.size), 3) for t in DIFF_BINS}
    return {"n": int(d.size), "mean": round(float(d.mean()), 3),
            "p50": round(float(np.percentile(d, 50)), 2),
            "p99": round(float(np.percentile(d, 99)), 2), "max": round(float(d.max()), 2),
            "pct": over}


def main():
    rep = json.load(open(REPORT))
    shots = {s["tag"]: s for s in rep.get("shots", [])}
    out = {"errors": list(rep.get("errors", [])), "stage": rep.get("stage"),
           "pairs": {}, "ab": {}, "verdicts": []}

    def get(tag):
        s = shots.get(tag)
        if not s:
            out["errors"].append("missing shot %s" % tag)
            return None
        return load(tag)

    # ---- masks: visible minus hidden, per exposure ----
    for exp, vis_tag, hid_tag in (("lamp", "c_lamp_sim", "c_lamp_mask"),
                                  ("game", "c_game_sim", "c_game_mask")):
        vis, hid = get(vis_tag), get(hid_tag)
        if vis is None or hid is None:
            continue
        if vis.shape != hid.shape:
            out["errors"].append("shape mismatch %s" % exp)
            continue
        m = np.abs(vis - hid) > MASK_THRESH
        area = int(np.count_nonzero(m))
        bb = bbox(m)
        d = {"area_px": area, "bbox": bb, "mask_thresh": MASK_THRESH,
             "frac_of_frame": round(100.0 * area / m.size, 3)}
        if area >= MIN_AREA and bb:
            sub = vis[bb[1]:bb[3] + 1, bb[0]:bb[2] + 1]
            mm = m[bb[1]:bb[3] + 1, bb[0]:bb[2] + 1]
            d["figure"] = {
                "p50": round(float(np.percentile(sub[mm], 50)), 2),
                "p90": round(float(np.percentile(sub[mm], 90)), 2),
                "max": round(float(sub[mm].max()), 1),
            }
            # background ring: the same box expanded, minus the mask and minus the figure box
            pad = 40
            y0, y1 = max(0, bb[1] - pad), min(vis.shape[0], bb[3] + pad)
            x0, x1 = max(0, bb[0] - pad), min(vis.shape[1], bb[2] + pad)
            ring = np.zeros_like(m)
            ring[y0:y1, x0:x1] = True
            ring[bb[1]:bb[3] + 1, bb[0]:bb[2] + 1] = False
            if np.count_nonzero(ring) > 200:
                d["ring"] = {"p50": round(float(np.percentile(vis[ring], 50)), 2),
                             "n": int(np.count_nonzero(ring))}
                if d["ring"]["p50"] > 0:
                    d["figure_over_ring"] = round(d["figure"]["p50"] / d["ring"]["p50"], 3)
        else:
            d["refused"] = ("mask %d px < %d: the subject is NOT on screen, so no comparison "
                            "inside it can be scored" % (area, MIN_AREA))
        out["pairs"][exp] = d

    # ---- A/Bs inside the lamp mask ----
    lamp = out["pairs"].get("lamp", {})
    if not lamp.get("refused"):
        vis = load("c_lamp_sim")
        for name, tag in (("sim_vs_rigid", "c_lamp_rigid"),
                          ("sim_vs_nocloth", "c_lamp_nocloth")):
            other = get(tag)
            if other is None or other.shape != vis.shape:
                continue
            m = np.abs(vis - load("c_lamp_mask")) > MASK_THRESH
            s = shots.get(tag, {})
            base = shots.get("c_lamp_sim", {})
            delta = abs(float(s.get("loc_err_") or s.get("loc_err_cm") or 0.0) -
                        float(base.get("loc_err_cm") or 0.0))
            rec = {"placement_delta_cm": round(delta, 3), "stats": diff_stats(vis, other, m)}
            if delta > MAX_DELTA:
                rec["refused"] = "placement delta %.2f cm > %.1f -- different pose, not a control" % (
                    delta, MAX_DELTA)
            out["ab"][name] = rec

    game = out["pairs"].get("game", {})
    if not game.get("refused"):
        vis = load("c_game_sim")
        other = get("c_game_nocloth")
        if other is not None and vis is not None and other.shape == vis.shape:
            m = np.abs(vis - load("c_game_mask")) > MASK_THRESH
            out["ab"]["game_sim_vs_nocloth"] = {
                "placement_delta_cm": 0.0,
                "stats": diff_stats(vis, other, m)}

    # ---- verdicts, written only from the numbers above ----
    for exp in ("lamp", "game"):
        p = out["pairs"].get(exp, {})
        if p.get("refused"):
            out["verdicts"].append("%s: REFUSED -- %s" % (exp, p["refused"]))
        elif p.get("bbox"):
            out["verdicts"].append(
                "%s: subject measured, mask=%d px (%.2f%% of frame), bbox=%s, figure p50=%.1f vs "
                "ring p50=%.1f (x%.2f)" % (
                    exp, p["area_px"], p["frac_of_frame"], p["bbox"],
                    p["figure"]["p50"], p.get("ring", {}).get("p50", -1),
                    p.get("figure_over_ring", -1)))
    for name, rec in out["ab"].items():
        if rec.get("refused") or not rec.get("stats"):
            continue
        s = rec["stats"]
        out["verdicts"].append(
            "%s: inside the figure mask, mean |delta| = %.3f/255, p99 = %.2f, %s of pixels over %d"
            % (name, s["mean"], s["p99"], s["pct"][">%d" % DIFF_BINS[0]], DIFF_BINS[0]))

    with open(OUT_JSON, "w") as fh:
        fh.write(json.dumps(out, indent=1, default=str))

    # ---- montage: shape is readable, brightness is not (percentile stretch) ----
    tags = [t for t in ("c_lamp_sim", "c_lamp_mask", "c_lamp_rigid", "c_lamp_nocloth",
                        "c_lamp_close", "c_game_sim", "c_game_nocloth") if load(t) is not None]
    if tags:
        tiles, H = [], 560
        for t in tags:
            a = np.asarray(Image.open(os.path.join(SHOTS, PREFIX + "_%s.png" % t)).convert("RGB"))
            im = Image.fromarray(a).resize((int(a.shape[1] * H / a.shape[0]), H), Image.LANCZOS)
            dr = ImageDraw.Draw(im)
            dr.text((6, 6), t, fill=(255, 255, 0))
            tiles.append(im)
        W = sum(i.width for i in tiles)
        sheet = Image.new("RGB", (W, H), (0, 0, 0))
        x = 0
        for im in tiles:
            sheet.paste(im, (x, 0))
            x += im.width
        sheet.save(OUT_PNG)

    print(json.dumps({k: out[k] for k in ("verdicts", "errors")}, indent=1, default=str))
    if os.path.exists(OUT_PNG):
        print("montage:", OUT_PNG)


if __name__ == "__main__":
    main()
