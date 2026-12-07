"""W23 J1 -- SELF-CALIBRATING head-basis + projection, with a control.

The problem: the recorded camera rot (-4.19, 135.44, 0) is UE's (pitch, yaw, roll), but
which of the three is the yaw is not documented where it is read. Two candidate bases,
both derived from the SAME numbers, disagree by a ~30x horizontal scale factor, and only
one of them can be right. Guessing is how a receipt ends up pointing at sky.

So this script does not guess. It computes BOTH and picks the one that reproduces the
measured framing -- the dark silhouette's bounding box, which the locator found in 41/41
AFTER1 frames and 32/33 BEFORE2 frames. The chosen basis is reported with the residual,
and the rejected basis is printed beside it so the discrimination is visible.

Then the head is projected with the winning basis and cropped.

Usage:  py _staging/w23_head_solve.py AFTER1
"""
import json
import math
import os

import numpy as np
from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
OUT = r"E:\GNight\_staging\w23_solve"
LUMA = r"E:\GNight\_staging\w22_luma_%s.json"
CAM_LOC = (1550.0, 60.0, 415.0)
AIM = (900.0, 700.0, 348.2)
W, H = 640, 360


def sub(a, b):
    return np.array([a[0] - b[0], a[1] - b[1], a[2] - b[2]], dtype=float)


def d(a, b):
    return float(np.dot(a, b))


def basis_aim(cam, aim):
    f = sub(aim, cam)
    f /= np.linalg.norm(f)
    r = np.cross([0.0, 0.0, 1.0], f)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return f, r, u


def basis_yawXY(pitch, yaw):
    p = math.radians(pitch)
    y = math.radians(yaw)
    f = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
    r = np.array([-math.sin(y), math.cos(y), 0.0])
    u = np.cross(r, f)
    return f, r, u


def basis_yawZY(pitch, yaw, sign=-1):
    p = math.radians(pitch)
    y = math.radians(yaw)
    f = np.array([math.cos(p) * math.sin(y) * sign, math.cos(p) * math.cos(y) * sign,
                  math.sin(p)])
    r = np.array([math.cos(y) * sign, -math.sin(y) * sign, 0.0])
    u = np.cross(r, f)
    return f, r, u


def project(cam, B, p, hfov, flip_x=1.0, flip_y=1.0):
    f, r, u = B
    v = sub(p, cam)
    z = d(v, f)
    if z <= 1.0:
        return None
    fpx = (W * 0.5) / math.tan(math.radians(hfov) * 0.5)
    px = W * 0.5 + flip_x * fpx * d(v, r) / z
    py = H * 0.5 - flip_y * fpx * d(v, u) / z
    return px, py


def score(B, cam, samples, luma, hfov, flip_x, flip_y, height=150.0):
    """Mean distance from the projected head to the CENTRE of the located dark box."""
    errs = []
    for s in samples:
        r = luma.get(os.path.basename(s["shot"]))
        if not r or not r.get("subject"):
            continue
        x0, y0, x1, y1 = r["subject"]
        pr = project(cam, B, (s["threat_loc"][0], s["threat_loc"][1],
                              s["threat_loc"][2] + height), hfov, flip_x, flip_y)
        if pr is None:
            continue
        errs.append(math.hypot(pr[0] - (x0 + x1) / 2.0, pr[1] - (y0 + y1) / 2.0))
    return (float(np.mean(errs)) if errs else 1e9), len(errs)


def main(tag):
    os.makedirs(OUT, exist_ok=True)
    luma = {r["file"]: r for r in json.load(open(LUMA % tag, encoding="utf-8"))}
    res = json.load(open(r"E:\GNight\_staging\w22_result_L_HomeDawn.json", encoding="utf-8"))
    samples, seen = [], set()
    for s in res["samples"]:
        fn = os.path.basename(s["shot"])
        if fn in seen or not os.path.exists(s["shot"]) or not s.get("threat_loc"):
            continue
        if not fn.startswith(tag):
            continue
        seen.add(fn)
        samples.append(s)
    hfov = samples[0]["lens"]["fov_derived"]
    rot = samples[0]["cine_rot"]
    print("frames=%d  cam=%s  recorded rot (pitch,yaw,roll)=%s  hfov=%.4f"
          % (len(samples), CAM_LOC, rot, hfov))

    # aim basis is the authoritative control: the shipped aim_locked target
    B_aim = basis_aim(CAM_LOC, AIM)
    cands = {
        "AIM_LOCKED (control)": B_aim,
        "yaw_XZ, pitch on Z": basis_yawXY(rot[0], rot[1]),
        "yaw_ZY+, pitch on Z": basis_yawZY(rot[0], rot[1], +1),
        "yaw_ZY-, pitch on Z": basis_yawZY(rot[0], rot[1], -1),
    }
    rows = []
    for h in (96.0, 150.0, 192.0):
        for name, B in cands.items():
            for fx in (1.0, -1.0):
                for fy in (1.0, -1.0):
                    e, n = score(B, CAM_LOC, samples, luma, hfov, fx, fy, h)
                    rows.append((e, n, name, h, fx, fy))
    rows.sort(key=lambda t: t[0])
    print("\n%-24s %6s %6s %6s  mean |proj head - located box centre| px"
          % ("basis", "h_cm", "flipX", "flipY"))
    for e, n, name, h, fx, fy in rows[:8]:
        print("%-24s %6.0f %6.0f %6.0f   %8.1f   (n=%d)" % (name, h, fx, fy, e, n))
    best = rows[0]
    print("\nWINNER: %s  h=%.0f flip=(%.0f,%.0f)  mean err %.1f px over %d frames"
          % (best[2], best[3], best[4], best[5], best[0], best[1]))
    B = cands[best[2]]
    h, fx, fy = best[3], best[4], best[5]

    # render head crops with the winning basis
    outdir = os.path.join(OUT, tag)
    os.makedirs(outdir, exist_ok=True)
    proj = []
    for s in samples:
        fn = os.path.basename(s["shot"])
        pr = project(CAM_LOC, B, (s["threat_loc"][0], s["threat_loc"][1],
                                  s["threat_loc"][2] + h), hfov, fx, fy)
        if pr is None:
            continue
        cw, ch = 130, 100
        cx0 = int(max(0, min(W - cw, pr[0] - cw / 2)))
        cy0 = int(max(0, min(H - ch, pr[1] - ch / 2)))
        im = Image.open(s["shot"]).convert("RGB")
        c = im.crop((cx0, cy0, cx0 + cw, cy0 + ch))
        c.resize((cw * 8, ch * 8), Image.LANCZOS).save(os.path.join(outdir, fn[:-4] + "_head.png"))
        proj.append({"file": fn, "t": s["t"], "threat_loc": s["threat_loc"],
                     "head_px": [round(pr[0], 1), round(pr[1], 1)], "crop": [cx0, cy0],
                     "h_cm": h, "flip": [fx, fy], "basis": best[2],
                     "located": (luma.get(fn) or {}).get("subject")})
        print("%-24s head_px=(%6.1f,%6.1f) located=%s"
              % (fn, pr[0], pr[1], proj[-1]["located"]))
    json.dump({"winner": {"basis": best[2], "h_cm": h, "flip": [fx, fy],
                          "mean_err_px": round(best[0], 1), "n": best[1]},
               "ranked": [{"basis": r[2], "h": r[3], "flip": [r[4], r[5]],
                           "err": round(r[0], 1), "n": r[1]} for r in rows[:8]],
               "frames": proj},
              open(r"E:\GNight\_staging\w23_solve_%s.json" % tag, "w"), indent=1)


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "AFTER1")
