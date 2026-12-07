"""W22 J1 -- the before/after luminance table, one row per PNG.

LOCATOR. Re-uses W21's signature, unchanged, so BEFORE and AFTER are measured the same
way: `_staging/w21_locate.py` (dark silhouette above the ground line against the dawn
sky). sky_ref = median of the top 12% rows; horizon = first row where >50% of the row is
darker than sky_ref-18; subject = the largest connected dark run above the horizon at
sky_ref-45. The method is printed in full because a locator that silently finds nothing
makes an unlit subject look like an absent one.

THREE NUMBERS PER FRAME.
  sky_max    max luma in the sky beside and above him (rows above the horizon, columns
             OUTSIDE the subject box) -- what he is silhouetted against
  subj_max   max luma INSIDE the subject box -- the brightest feature on him
  margin     subj_max - sky_max -- the only number that says whether he reads

⛔ The frame top 12% is NOT used as the sky band: the subject is up to 104 px tall, so
>20% of the frame height is him, and a band that includes his own pixels measures him
against himself.

Usage:  py _staging/w22_analyze.py <tag> [<tag> ...]
        py _staging/w22_analyze.py BEFORE2 AFTER1 --json
"""
import sys, os, io, json, glob
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import numpy as np
from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"


def locate(path):
    g = np.asarray(Image.open(path).convert("L"), dtype=np.float32)
    H, W = g.shape
    sky_ref = float(np.median(g[: max(1, int(H * 0.12)), :]))
    horizon = 0
    for y in range(H):
        if float(np.mean(g[y, :] < sky_ref - 18.0)) > 0.5:
            horizon = y
            break
    if horizon == 0:
        horizon = int(H * 0.55)
    dark = (g[:horizon, :] < sky_ref - 45.0)
    best = None
    colsum = dark.sum(axis=0)
    xs = np.where(colsum > 0)[0]
    if len(xs):
        splits = np.where(np.diff(xs) > 6)[0]
        for xg in np.split(xs, splits + 1):
            if len(xg) < 2:
                continue
            sub = dark[:, xg[0]:xg[-1] + 1]
            ys = np.where(sub.sum(axis=1) > 0)[0]
            if len(ys) < 2:
                continue
            area = int(sub.sum())
            if best is None or area > best[0]:
                best = (area, int(xg[0]), int(ys[0]), int(xg[-1]), int(ys[-1]))
    rec = {"file": os.path.basename(path), "sky_ref": round(sky_ref, 1), "horizon": horizon,
           "w": W, "h": H}
    if best:
        area, x0, y0, x1, y1 = best
        rec.update({"subject": [x0, y0, x1, y1], "dark_px": area,
                    "subj_w": x1 - x0 + 1, "subj_h": y1 - y0 + 1})
    return g, rec


def numbers(g, rec):
    if not rec.get("subject"):
        rec.update({"sky_max": None, "subj_max": None, "subj_p99": None, "margin": None})
        return rec
    x0, y0, x1, y1 = rec["subject"]
    sub = g[y0:y1 + 1, x0:x1 + 1]
    hor = rec["horizon"]
    rows = max(y0, 0)
    sky = g[:rows, :]
    mask = np.ones(sky.shape[1], dtype=bool)
    mask[max(0, x0): min(sky.shape[1], x1 + 1)] = False
    sky_band = sky[:, mask] if mask.any() else sky
    rec.update({
        "sky_max": round(float(sky_band.max()), 1),
        "subj_max": round(float(sub.max()), 1),
        "subj_p99": round(float(np.percentile(sub, 99)), 1),
        "subj_mean": round(float(sub.mean()), 1),
        "subj_ge200": int((sub >= 200).sum()),
        "subj_ge160": int((sub >= 160).sum()),
        "sky_ge200": int((sky_band >= 200).sum()),
        "margin": round(float(sub.max() - sky_band.max()), 1),
    })
    return rec


def main():
    tags = sys.argv[1:]
    allrows = []
    for tag in tags:
        paths = sorted(glob.glob(os.path.join(SRC, "%s_W22_g*.png" % tag)))
        # de-duplicate byte-identical frames (the opening burst re-shoots one world time)
        seen = {}
        uniq = []
        for p in paths:
            b = open(p, "rb").read()
            h = hash(b)
            if h in seen:
                continue
            seen[h] = p
            uniq.append(p)
        print("=" * 118)
        print("TAG %-8s files=%d  unique(PNG bytes)=%d" % (tag, len(paths), len(uniq)))
        print("%-24s %6s %6s %6s %6s %8s %8s %7s %7s %6s"
              % ("file", "skyRf", "horiz", "skyMx", "subjMx", "subj_p99", "subjMean",
                 ">=160", ">=200", "MARGIN"))
        rows = []
        for p in uniq:
            g, rec = locate(p)
            rec = numbers(g, rec)
            rows.append(rec)
            if rec.get("subject"):
                print("%-24s %6.1f %6d %6.0f %6.0f %8.0f %8.1f %7d %7d %+7.1f"
                      % (rec["file"], rec["sky_ref"], rec["horizon"], rec["sky_max"],
                         rec["subj_max"], rec["subj_p99"], rec["subj_mean"],
                         rec["subj_ge160"], rec["subj_ge200"], rec["margin"]))
            else:
                print("%-24s %6.1f %6d   NO SUBJECT FOUND" %
                      (rec["file"], rec["sky_ref"], rec["horizon"]))
        for r in rows:
            r["tag"] = tag
        allrows.extend(rows)
        n = [r for r in rows if r.get("subject")]
        if n:
            mg = [r["margin"] for r in n]
            sm = [r["subj_max"] for r in n]
            sy = [r["sky_max"] for r in n]
            print("-" * 118)
            print("  frames with a located subject : %d / %d" % (len(n), len(uniq)))
            print("  margin  min=%+.1f  median=%+.1f  max=%+.1f  ->  frames with margin>=+25: %d"
                  % (min(mg), float(np.median(mg)), max(mg), sum(1 for x in mg if x >= 25)))
            print("  margin  >= +25: %d   >= +40: %d   >= +80: %d"
                  % (sum(1 for x in mg if x >= 25), sum(1 for x in mg if x >= 40),
                     sum(1 for x in mg if x >= 80)))
            print("  subj_max min=%.0f median=%.0f max=%.0f" % (min(sm), float(np.median(sm)), max(sm)))
            print("  sky_max min=%.0f median=%.0f max=%.0f" % (min(sy), float(np.median(sy)), max(sy)))
            print("  sky pixels >=200 (blow-out guard): %d total, max in one frame %d"
                  % (sum(r["sky_ge200"] for r in n), max(r["sky_ge200"] for r in n)))
    if "--json" in tags:
        tags = [t for t in tags if t != "--json"]
    out = os.path.join("E:/GNight/_staging", "w22_luma_%s.json" % "_".join(tags))
    json.dump(allrows, open(out, "w", encoding="utf-8"), indent=1)
    print("\nwrote %s (%d rows)" % (out, len(allrows)))


if __name__ == "__main__":
    main()
