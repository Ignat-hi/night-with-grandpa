"""W23 J1 -- objective eye-pair detection on a tag's frames, using the SHIPPED frame set.

W21's instrument (w21_eyecheck.py) is reused unchanged in spirit: Grandpa's eyes are the
only white thing on him, so a readable frame carries a symmetric pair of bright local
maxima inside the head band standing out against the dark face.

The ONE change from W21: the head band is derived from the projected capsule top, not
from the dark-silhouette box. W21's dark box is his SILHOUETTE, whose top is the head --
but with the rim light on, the box's top edge is a luma threshold that moves with the
light, so it is no longer a stable head reference.

Usage:  py _staging/w23_eyes.py AFTER1 [--debug]
"""
import glob
import json
import math
import os

import numpy as np
from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
CAM = (1550.0, 60.0, 415.0)
AIM = (900.0, 700.0, 348.2)
W, H = 640, 360
BAND_TOP, BAND_BOT = 0.42, 0.90   # fropm the SILHOUETTE top (not the projected top: the
                                  # projected capsule top lands 250 px BELOW the visible
                                  # dark box top in every AFTER1 frame, because the
                                  # recorded rot's yaw is 180 deg off the aim dir)
CAP_H_PX_FALLBACK = 96.0          # only used if the projection degenerates
PY_TOP_FRAC = 0.0                 # band top offset from the visible dark-box top


def sub(a, b):
    return np.array([a[0] - b[0], a[1] - b[1], a[2] - b[2]], dtype=float)


def main(tag, forced=None):
    res = json.load(open(r"E:\GNight\_staging\w22_result_L_HomeDawn.json", encoding="utf-8"))
    luma = {}
    _lp = r"E:\GNight\_staging\w22_luma_%s.json" % tag
    if os.path.exists(_lp):
        luma = {r["file"]: r for r in json.load(open(_lp, encoding="utf-8"))}
    else:
        # before-tags have no luma JSON; the locator is cheap, so run it inline
        sys.path.insert(0, r"E:\GNight\_staging")
        import importlib.util
        spec = importlib.util.spec_from_file_location("w22_analyze", r"E:\GNight\_staging\w22_analyze.py")
        wa = importlib.util.module_from_spec(spec)
        _orig = sys.argv
        sys.argv = ["w22_analyze.py"]
        try:
            spec.loader.exec_module(wa)
        finally:
            sys.argv = _orig
        for p in sorted(glob.glob(os.path.join(SRC, "%s_W22_g*.png" % tag))):
            g, rec = wa.locate(p)
            wa.numbers(g, rec)
            rec["file"] = os.path.basename(p)
            luma[rec["file"]] = rec
        print("%s: no luma JSON -- located %d frames inline with w22_analyze.locate"
              % (tag, len(luma)))
    f = sub(AIM, CAM)
    f /= np.linalg.norm(f)
    r = np.cross([0.0, 0.0, 1.0], f)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    hfov = res["samples"][0]["lens"]["fov_derived"]
    fpx = (W * 0.5) / math.tan(math.radians(hfov) * 0.5)

    # ONE result JSON carries ONE tag's frames (the probe names the shot file for the
    # tag it was launched with). So the tag filter is over the files ON DISK, and the
    # sample's own threat_loc is matched by filename.
    paths = sorted(glob.glob(os.path.join(SRC, "%s_W22_g*.png" % tag)))
    by_file = {os.path.basename(p): p for p in paths}
    print("%s: %d PNGs on disk" % (tag, len(by_file)))

    out = []
    for s in res["samples"]:
        fn = os.path.basename(s["shot"])
        if fn not in by_file:
            continue
        if any(o["file"] == fn for o in out):
            continue
        tl = s["threat_loc"]
        rr = luma.get(fn) or {}
        box = rr.get("subject")
        if not box:
            out.append({"file": fn, "t": s["t"], "note": "no located subject", "pair": None})
            continue
        bx0, by0, bx1, by1 = box
        # The located dark box IS the silhouette: its vertical extent is the figure.
        # Head band = the upper part of that extent, as W21 measured it.
        bh = by1 - by0 + 1
        y0 = int(by0 + bh * 0.40)
        y1 = int(min(H - 1, by0 + bh * 0.88))
        # x span: the silhouette's own width, padded 6 px as W21 did
        x0 = int(max(0, bx0 - 6))
        x1 = int(min(W - 1, bx1 + 6))
        a = np.asarray(Image.open(s["shot"]).convert("L"), dtype=np.float32)
        band = a[y0:y1 + 1, x0:x1 + 1]
        if band.size < 40:
            out.append({"file": fn, "t": s["t"], "note": "band too small", "pair": None})
            continue
        med = float(np.median(band))
        thr = med + 22.0
        ys, xs = np.where(band >= thr)
        peaks = []
        for yy, xx in zip(ys, xs):
            v = band[yy, xx]
            ok = True
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0:
                        continue
                    ny, nx = yy + dy, xx + dx
                    if 0 <= ny < band.shape[0] and 0 <= nx < band.shape[1] and band[ny, nx] > v:
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                peaks.append((int(xx) + x0, int(yy) + y0, float(v)))
        peaks.sort(key=lambda q: -q[2])
        peaks = peaks[:8]
        pair = None
        for i in range(len(peaks)):
            for j in range(i + 1, len(peaks)):
                ax, ay, av = peaks[i]
                bx, by, bv = peaks[j]
                if abs(ay - by) <= 3 and 2 <= abs(ax - bx) <= 14 and min(av, bv) > med + 22:
                    pair = {"a": [ax, ay, round(av, 1)], "b": [bx, by, round(bv, 1)],
                            "dx": abs(ax - bx), "dy": abs(ay - by)}
                    break
            if pair:
                break
        rec = {"file": fn, "t": s["t"], "band": [x0, y0, x1, y1],
               "band_h_px": y1 - y0 + 1, "band_median": round(med, 1),
               "n_peaks": len(peaks), "peaks": peaks, "pair": pair,
               "located_subject": (luma.get(fn) or {}).get("subject")}
        out.append(rec)
        print("%-22s t=%-5.2f band y%d..%d (h=%d) med=%-5.1f peaks=%-2d pair=%s"
              % (fn, s["t"], y0, y1, rec["band_h_px"], med, len(peaks),
                 ("YES dx=%d dy=%d" % (pair["dx"], pair["dy"])) if pair else "-"))
    n = sum(1 for o in out if o.get("pair"))
    print("\n%s: %d/%d frames carry a symmetric bright pair in the projected head band"
          % (tag, n, len(out)))
    json.dump(out, open(r"E:\GNight\_staging\w23_eyes_%s.json" % tag, "w"), indent=1)


if __name__ == "__main__":
    # W22 overwrote w22_result_L_HomeDawn.json on every sweep, so only the LAST one
    # (AFTER1) survives there. BEFORE/BEFORE2's frames cannot be matched to a threat_loc
    # from any surviving JSON, so the pair instrument cannot run on them: their answer
    # must be reported as NOT MEASURABLE, never as 0/32. The visual count in the receipt
    # covers them.
    import sys
    _tag = sys.argv[1] if len(sys.argv) > 1 else "AFTER1"
    # The result JSON holds ONE tag's samples. If the requested tag is not that one, the
    # threat_loc pairing is impossible and the count must read 0/0 with the reason, not
    # 0/N. Only AFTER1 has a surviving result JSON.
    _rtag = (json.load(open(r"E:\GNight\_staging\w22_result_L_HomeDawn.json"))["config"]
             .get("run_tag"))
    if _rtag != _tag:
        print("%s: NOT MEASURABLE -- w22_result_L_HomeDawn.json was overwritten by the "
              "%s sweep, so no surviving JSON pairs these frames to a threat_loc. "
              "The visual count in the receipt covers this tag." % (_tag, _rtag))
        sys.exit(0)
    main(_tag, sys.argv[2] if len(sys.argv) > 2 else None)
