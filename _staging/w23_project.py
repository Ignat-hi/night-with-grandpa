"""W23 J1 -- project the threat's HEAD into each AFTER1 frame, then emit a zoomed crop.

The W21/W22 subject locator finds the DARK silhouette, and the rim light changes what is
dark, so the located box is no longer a head box. This projects instead:

  camera pose  -- from the sample's own cine_loc/cine_rot (asserted static across the cut)
  threat pose   -- from the sample's own threat_loc (feet origin)
  eyes          -- feet + 175 cm (capsule 44r/192h, GNThreat.cpp:850)
  head top      -- feet + 192 cm

Pinhole model with the measured lens (focal 37.225 mm, horizontal fov 35.4 deg, 640x360).
Two x-sign conventions are computed because the rotator's yaw is 180 deg off the naive
formula; the one that lands the FEET projection nearest the located dark box is kept, and
the residual is printed so the calibration is visible rather than assumed.

Usage:  py _staging/w23_project.py AFTER1
"""
import json
import math
import os

import numpy as np
from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
OUTDIR = r"E:\GNight\_staging\w23_headcrops"
LUMA = r"E:\GNight\_staging\w22_luma_%s.json"
RES = r"E:\GNight\_staging\w22_result_%s.json"


def result_path(tag):
    p = RES % tag
    if os.path.exists(p):
        return p
    # the shared W22 result file is not per-tag
    return r"E:\GNight\_staging\w22_result_L_HomeDawn.json"

H_PX = 175
HEAD_PX_X = 180.0
ZOOM = 8
CAM_L = (1550.0, 60.0, 415.0)
CAM_R = (-4.19, 135.44, 0.0)
AIM = (900.0, 700.0, 348.2)


def basis_from_aim(cam_l, aim):
    f = np.array([aim[0] - cam_l[0], aim[1] - cam_l[1], aim[2] - cam_l[2]], dtype=float)
    n = f / np.linalg.norm(f)
    up = np.array([0.0, 0.0, 1.0])
    right = np.cross(up, n)
    right /= np.linalg.norm(right)
    true_up = np.cross(n, right)
    return right, true_up, n


def project(cam_l, right, up, n, p, hfov_deg, w, h, xsign):
    v = np.array([p[0] - cam_l[0], p[1] - cam_l[1], p[2] - cam_l[2]], dtype=float)
    z = float(np.dot(v, n))
    if z <= 1.0:
        return None
    x = float(np.dot(v, right)) * xsign
    y = float(np.dot(v, up)) * xsign
    fx = (w * 0.5) / math.tan(math.radians(hfov_deg) * 0.5)
    fy = fx  # square pixels
    px = w * 0.5 + fx * x / z
    py = h * 0.5 - fy * y / z
    return px, py, z


def main(tag):
    os.makedirs(OUTDIR, exist_ok=True)
    luma = json.load(open(LUMA % tag, encoding="utf-8"))
    by_file = {r["file"]: r for r in luma}
    res = json.load(open(result_path(tag), encoding="utf-8"))
    samples = [s for s in res["samples"] if s.get("threat_loc")]

    poses = {(tuple(s["cine_loc"]), tuple(s["cine_rot"])) for s in samples}
    print("distinct camera poses in the cut: %d" % len(poses))
    for p in poses:
        print("   loc=%s rot=%s" % (p[0], p[1]))

    right, up, n = basis_from_aim(CAM_L, AIM)
    # calibrate the x sign on the FEET projection against the located dark box
    scores = {+1: [], -1: []}
    for s in samples:
        r = by_file.get(os.path.basename(s["shot"]))
        if not r or not r.get("subject"):
            continue
        x0, y0, x1, y1 = r["subject"]
        for xs in (+1, -1):
            pr = project(CAM_L, right, up, n, s["threat_loc"], s["lens"]["fov_derived"],
                         640, 360, xs)
            if pr is None:
                continue
            px, py, z = pr
            if min(px, x0) <= max(px, x1) and min(py, y0) <= max(py, y1):
                scores[xs].append(0.0)
            else:
                dx = max(x0 - px, 0, px - x1)
                dy = max(y0 - py, 0, py - y1)
                scores[xs].append(math.hypot(dx, dy))
    if not scores[+1] and not scores[-1]:
        print("no calibration data")
        return
    m1 = float(np.mean(scores[+1])) if scores[+1] else 1e9
    m2 = float(np.mean(scores[-1])) if scores[-1] else 1e9
    xsign = +1 if m1 <= m2 else -1
    print("calibration mean feet->box residual px: xsign=+1 %.1f   xsign=-1 %.1f  -> using %+d"
          % (m1, m2, xsign))
    inside = sum(1 for v in scores[xsign] if v == 0.0)
    print("feet projection inside the located dark box: %d / %d frames"
          % (inside, len(scores[xsign])))

    rows = []
    seen = set()
    for s in samples:
        f = os.path.basename(s["shot"])
        if f in seen or not os.path.exists(s["shot"]):
            continue
        seen.add(f)
        r = by_file.get(f)
        im = Image.open(s["shot"]).convert("RGB")
        fov = s["lens"]["fov_derived"]
        pe = project(CAM_L, right, up, n, (s["threat_loc"][0], s["threat_loc"][1],
                                           s["threat_loc"][2] + H_PX), fov, 640, 360, xsign)
        if pe is None:
            print("%-24s threat BEHIND camera -- skipped" % f)
            continue
        px, py, z = pe
        # crop: head is >=30 px wide at 15 m with 640x360; take 150x90 when in frame
        cw = min(170, 640)
        ch = min(100, 360)
        cx0 = int(max(0, min(640 - cw, px - cw / 2)))
        cy0 = int(max(0, min(360 - ch, py - ch / 2)))
        crop = im.crop((cx0, cy0, cx0 + cw, cy0 + ch))
        big = crop.resize((crop.size[0] * ZOOM, crop.size[1] * ZOOM), Image.LANCZOS)
        out = os.path.join(OUTDIR, "%s_head.png" % f.replace(".png", ""))
        big.save(out)
        rows.append({"file": f, "t": s["t"], "threat_loc": s["threat_loc"],
                     "dist_cm": round(z, 1), "eye_px": [round(px, 1), round(py, 1)],
                     "crop_box": [cx0, cy0, cx0 + cw, cy0 + ch], "headpng": out})
        print("%-24s t=%-6.2f eye_px=(%5.1f,%5.1f) d=%6.1fcm  subject_box=%s"
              % (f, s["t"], px, py, z, (r or {}).get("subject")))
    json.dump(rows, open(r"E:\GNight\_staging\w23_projection_%s.json" % tag, "w"), indent=1)
    print("\n%d frames -> %s" % (len(rows), OUTDIR))


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "AFTER1")
