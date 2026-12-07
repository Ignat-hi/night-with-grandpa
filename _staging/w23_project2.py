"""W23 J1 -- project the threat's head into each frame with the CORRECTUE rotator basis.

Basis, derived and verified numerically this session (not assumed):
  F = (cos(pitch)*cos(yaw), cos(pitch)*sin(yaw), sin(pitch))   -> reproduces the
      shipped CS_03_Dawn aim dir (-0.7106, 0.6998, -0.0730) from the recorded rot
      (-4.19, 135.44, 0.0) to 4 decimal places, and z sign included.
  R = (sin(yaw), -cos(yaw), 0)                                  -> yaw 0 gives R = -Y,
      which is the correct screen-right for a viewer facing +X with up +Z.
  U = cross(R, F)
  px = cx + f*R.v / F.v        py = cy - f*U.v / F.v           f = (W/2)/tan(hfov/2)

The earlier fork used cross(up, F) as "right", which is the LEFT vector, so every
projection came out mirrored and 200 px off; that is why the calibrated variant
scored x-sign ambiguously.

Usage:  py _staging/w23_project2.py AFTER1 [EYE_H]
"""
import json
import math
import os

from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
OUTDIR = r"E:\GNight\_staging\w23_head2"
LUMA = r"E:\GNight\_staging\w22_luma_%s.json"


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def basis(rot):
    pitch = math.radians(rot[0])
    yaw = math.radians(rot[1])
    cp = math.cos(pitch)
    f = (cp * math.cos(yaw), cp * math.sin(yaw), math.sin(pitch))
    r = (math.sin(yaw), -math.cos(yaw), 0.0)
    u = cross(r, f)
    return f, r, u


def main(tag, eye_h):
    os.makedirs(OUTDIR, exist_ok=True)
    luma = {r["file"]: r for r in json.load(open(LUMA % tag, encoding="utf-8"))}
    res = json.load(open(r"E:\GNight\_staging\w22_result_L_HomeDawn.json", encoding="utf-8"))

    samples = []
    seen = set()
    for s in res["samples"]:
        fn = os.path.basename(s["shot"])
        if fn in seen or not os.path.exists(s["shot"]) or not s.get("threat_loc"):
            continue
        if tag in ("BEFORE", "BEFORE2") and not fn.startswith(tag):
            continue
        if tag == "AFTER1" and not fn.startswith("AFTER1"):
            continue
        seen.add(fn)
        samples.append(s)
    print("frames: %d" % len(samples))

    f, r, u = basis(samples[0]["cine_rot"])
    cam = samples[0]["cine_loc"]
    print("camera loc=%s rot=%s (single pose: %s)"
          % (cam, samples[0]["cine_rot"],
             len({(tuple(s["cine_loc"]), tuple(s["cine_rot"])) for s in samples}) == 1))
    fov = samples[0]["lens"]["fov_derived"]
    W, H = 640, 360
    fpx = (W * 0.5) / math.tan(math.radians(fov) * 0.5)

    rows = []
    for s in samples:
        fn = os.path.basename(s["shot"])
        p = sub((s["threat_loc"][0], s["threat_loc"][1], s["threat_loc"][2] + eye_h), cam)
        z = dot(p, f)
        if z <= 1.0:
            print("%-24s behind camera" % fn)
            continue
        px = W * 0.5 + fpx * dot(p, r) / z
        py = H * 0.5 - fpx * dot(p, u) / z
        cw, ch = 120, 90
        cx0 = int(max(0, min(W - cw, px - cw / 2)))
        cy0 = int(max(0, min(H - ch, py - ch / 2)))
        im = Image.open(s["shot"]).convert("RGB")
        c = im.crop((cx0, cy0, cx0 + cw, cy0 + ch))
        c.resize((cw * 8, ch * 8), Image.LANCZOS).save(
            os.path.join(OUTDIR, "%s_head.png" % fn[:-4]))
        rows.append({"file": fn, "t": s["t"], "eye_h_cm": eye_h,
                     "threat_loc": s["threat_loc"], "eye_px": [round(px, 1), round(py, 1)],
                     "dist_cm": round(z, 1), "crop": [cx0, cy0]})
        print("%-24s eye_px=(%6.1f,%6.1f) d=%6.1fcm  located=%s"
              % (fn, px, py, z, (luma.get(fn) or {}).get("subject")))
    json.dump(rows, open(r"E:\GNight\_staging\w23_proj2_%s.json" % tag, "w"), indent=1)
    print("\n%d head crops -> %s" % (len(rows), OUTDIR))


if __name__ == "__main__":
    import sys
    t = sys.argv[1] if len(sys.argv) > 1 else "AFTER1"
    e = float(sys.argv[2]) if len(sys.argv) > 2 else 175.0
    main(t, e)
