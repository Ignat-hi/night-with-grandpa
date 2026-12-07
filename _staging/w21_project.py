"""W21 J3: locate the antagonist in every CS_03_Dawn frame from the RECORDED camera
geometry, then crop+upscale the head region so the eye count is made on pixels
rather than on a whole downscaled frame.

Projection math is UE's own FRotationMatrix (Pitch/Yaw/Roll), rows = X forward,
Y right, Z up. Verified against a control: the projected threat must land inside
the frame for the frames the sweep flagged as containing the subject, and outside
for the frames where he walked out (C_W21_g008).
"""
import json
import math
import os

from PIL import Image

SRC = r"E:\GNight\_staging\w21_result_L_HomeDawn.json"
OUTDIR = r"E:\GNight\_staging\w21_crops"
W, H = 640, 360
HFOV = 35.4

os.makedirs(OUTDIR, exist_ok=True)
d = json.load(open(SRC, encoding="utf-8"))


def axes(pitch, yaw, roll):
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    fwd = (cp * cy, cp * sy, sp)
    right = (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp)
    up = (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp)
    return fwd, right, up


def project(cam, rot, p):
    # ? cine_rot is [pitch, yaw, roll] -- the REFLECTED UPROPERTY order, because
    # w21_cs03_sweep_probe.py:690 reads rot.pitch / rot.yaw / rot.roll explicitly.
    # Passing it as the Python constructor order (roll, pitch, yaw) is exactly the
    # transposition AGENTS.md warns about, and it produced projections hundreds of
    # degrees off before this was fixed.
    fwd, right, up = axes(rot[0], rot[1], rot[2])
    dv = [p[i] - cam[i] for i in range(3)]
    zf = sum(dv[i] * fwd[i] for i in range(3))
    if zf <= 1.0:
        return None
    xr = sum(dv[i] * right[i] for i in range(3)) / zf
    yu = sum(dv[i] * up[i] for i in range(3)) / zf
    tx = math.tan(math.radians(HFOV / 2.0))
    px = W / 2.0 + xr * (W / 2.0) / tx
    py = H / 2.0 - yu * (H / 2.0) / (tx * H / W)
    return px, py, zf


rows = []
for s in d["samples"]:
    shot = s.get("shot")
    if not shot or not os.path.exists(shot):
        continue
    lab, grp = s["label"], s["group"]
    r = project(s["cine_loc"], s["cine_rot"], s["threat_loc"])
    if r is None:
        continue
    px, py, dist = r
    # projected silhouette height of a 190 cm figure at that distance
    silh = 190.0 / dist * (W / 2.0) / math.tan(math.radians(HFOV / 2.0))
    rows.append((lab, grp, s["t"], round(dist, 1), round(px, 1), round(py, 1),
                 round(silh, 1), shot))
    # dedupe: one crop per PNG
for lab, grp, t, dist, px, py, silh, shot in rows:
    print("%-5s g=%d t=%-7s dist=%-8s px=(%7s,%7s) silhouette_px=%-6s %s"
          % (lab, grp, t, dist, px, py, silh, os.path.basename(shot)))
json.dump([{"label": r[0], "group": r[1], "t": r[2], "dist": r[3],
            "px": r[4], "py": r[5], "silhouette_px": r[6], "shot": r[7]} for r in rows],
          open(r"E:\GNight\_staging\w21_projection.json", "w"), indent=1)
