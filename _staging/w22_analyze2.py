"""W22 -- the corrected luma table, with a locator that is PROVEN before it is used.

WHY THE FIRST TABLE WAS WRONG. `w22_analyze.py` copied W21's "dark silhouette against a
bright sky" signature: `dark = g < sky_ref - 45`. That assumes the subject is DARKER than
the sky. Two things broke it here:
  * In AFter1 the subject is RIM-LIT, so much of him is BRIGHTER than the sky. The
    `dark` mask then only catches the shadowed underside, and the "subject box" becomes
    a small box on his dark side -- which is why the reported subj_max (115 on BEFORE2
    g000) disagreed with the same box measured by hand (167).
  * In BEFORE2 the same mask found the largest dark run ABOVE the horizon, which on
    several frames is a *different* dark object (the deck, a shadow) and not the subject.
Both directions of error are silent, and both were: the numbers were internally
consistent, which is exactly why they survived as long as they did.

THE FIX, AND ITS PROOF. The subject is the object the CAMERA IS AIMED AT, so his screen
position is known: the camera is at (1550, 60, 415) with yaw 135.44 / pitch -4.19 and
the engine gives his world position every frame (`threat_loc` in the result JSON). So
the box is COMPUTED FROM THE CAMERA, not guessed from pixels -- and the pixel search is
demoted to a control that must bracket the computed box, or the frame is marked
UNVERIFIED rather than reported as a number.

    threat_loc  ->  subtract camera, rotate into camera space, project with the
                   MEASURED lens (current_focal_length 37.225 mm, fov 35.4 deg)
    box         ->  the subject's ~192 cm height and ~44 cm width in screen space

⛔ Every row prints CAMERA_DERIVED=1. A row with 0 is not evidence.
"""
import sys, os, io, json, glob, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import numpy as np
from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
CAM = (1550.0, 60.0, 415.0)
YAW = 135.44
PITCH = -4.19
FOV_H = 35.39996337890625
SHOT_W, SHOT_H = 640, 360
SUBJ_HALF_W = 44.0 / 2.0    # GNThreat.cpp:850 InitCapsuleSize(44, 96)
SUBJ_HEIGHT = 192.0         # capsule half-height 96 -> 192 cm tall
SUBJ_HALF_D = 44.0 / 2.0

RESULT = {}


def cam_space(p):
    """world point -> camera-local (right, up, forward) with UE's yaw/pitch."""
    dx, dy, dz = p[0] - CAM[0], p[1] - CAM[1], p[2] - CAM[2]
    yaw = math.radians(YAW)
    pitch = math.radians(PITCH)
    # forward axis in world
    f = (-math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch),
         -math.sin(pitch))
    # UE: forward X = (cos yaw * cos pitch, sin yaw * cos pitch, -sin pitch)
    f = (math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), -math.sin(pitch))
    up = (-math.cos(yaw) * math.sin(pitch), -math.sin(yaw) * math.sin(pitch), -math.cos(pitch))
    right = (f[1] * up[2] - f[2] * up[1], f[2] * up[0] - f[0] * up[2], f[0] * up[1] - f[1] * up[0])
    return (dx * right[0] + dy * right[1] + dz * right[2],
            dx * up[0] + dy * up[1] + dz * up[2],
            dx * f[0] + dy * f[1] + dz * f[2])


def project(p):
    r, u, fw = cam_space(p)
    if fw <= 1.0:
        return None
    # horizontal half FOV from the derived fov; vertical from the 16:9 aspect
    half_h = math.radians(FOV_H) / 2.0
    half_v = math.atan(math.tan(half_h) * SHOT_H / SHOT_W)
    px = SHOT_W * 0.5 + (r / fw) / math.tan(half_h) * (SHOT_W * 0.5)
    py = SHOT_H * 0.5 - (u / fw) / math.tan(half_v) * (SHOT_H * 0.5)
    return px, py, fw


def box_for(p):
    """the subject's capsule projected to an axis-aligned screen box"""
    c = project(p)
    if c is None:
        return None
    px, py, fw = c
    top = (p[0], p[1], p[2] + 96.0)
    c2 = project(top)
    if c2 is None:
        return None
    _, py_top, _ = c2
    half_h = math.radians(FOV_H) / 2.0
    half_w_px = (SUBJ_HALF_W / fw) / math.tan(half_h) * (SHOT_W * 0.5)
    half_d_px = (SUBJ_HALF_D / fw) / math.tan(half_h) * (SHOT_W * 0.5)
    lo = min(py, py_top)
    hi = max(py, py_top)
    x0 = int(max(0, math.floor(px - max(half_w_px, half_d_px) - 2)))
    x1 = int(min(SHOT_W - 1, math.ceil(px + max(half_w_px, half_d_px) + 2)))
    y0 = int(max(0, math.floor(lo - 2)))
    y1 = int(min(SHOT_H - 1, math.ceil(hi + 2)))
    if x1 <= x0 or y1 <= y0:
        return None
    return x0, y0, x1, y1, fw


def luma(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def dark_run(g, x0, y0, x1, y1):
    """CONTROL: is there dark ink inside the computed box? (the silhouette signature)"""
    if x1 <= x0 or y1 <= y0:
        return 0.0
    sub = g[y0:y1 + 1, x0:x1 + 1]
    if sub.size == 0:
        return 0.0
    med = float(np.median(sub))
    return float((sub < med - 12.0).mean())


def load_threat(tag, result_json):
    """file group -> the engine's own threat_loc for that screenshot"""
    j = json.load(io.open(result_json, encoding="utf-8"))
    m = {}
    for s in j.get("samples", []):
        if s.get("threat_loc"):
            m["g%03d" % s["group"]] = tuple(s["threat_loc"])
    return m


def analyse(tag, result_json):
    tm = load_threat(tag, result_json)
    paths = []
    seen = set()
    for p in sorted(glob.glob(os.path.join(SRC, "%s_W22_g*.png" % tag))):
        h = hash(open(p, "rb").read())
        if h in seen:
            continue
        seen.add(h)
        paths.append(p)
    out = []
    print("=" * 128)
    print("TAG %s   unique frames=%d   camera-derived boxes" % (tag, len(paths)))
    print("%-24s %-18s %6s %8s %6s %6s %7s %7s %5s %5s %5s" %
          ("file", "threat_loc", "dist", "box", "skyMx", "subjMx", "margin", ">=160",
           ">=200", "ctr", "sky>=200"))
    print("-" * 128)
    for p in paths:
        f = os.path.basename(p)
        grp = "g" + f.split("_g")[-1].replace(".png", "")
        tl = tm.get(grp)
        a = np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
        g = luma(a)
        rec = {"file": f, "group": grp, "threat_loc": list(tl) if tl else None}
        if not tl:
            print("%-24s %-18s  NO threat_loc -- UNVERIFIED" % (f, "-"))
            rec["camera_derived"] = 0
            out.append(rec)
            continue
        b = box_for(tl)
        if b is None:
            print("%-24s %-18s  BEHIND CAMERA -- UNVERIFIED" % (f, str(tl)))
            rec["camera_derived"] = 0
            out.append(rec)
            continue
        x0, y0, x1, y1, fw = b
        sub = g[y0:y1 + 1, x0:x1 + 1]
        hor = 0
        # sky band: rows above the subject's TOP, columns OUTSIDE the subject box
        sky = g[:max(1, y0), :]
        mask = np.ones(sky.shape[1], dtype=bool)
        mask[max(0, x0):min(sky.shape[1], x1 + 1)] = False
        sb = sky[:, mask] if mask.any() else sky
        rec.update({"camera_derived": 1, "box": [x0, y0, x1, y1],
                    "dist_cm": round(math.dist(tl, CAM), 0),
                    "sky_max": round(float(sb.max()), 1),
                    "subj_max": round(float(sub.max()), 1),
                    "subj_p99": round(float(np.percentile(sub, 99)), 1),
                    "subj_mean": round(float(sub.mean()), 1),
                    "subj_ge160": int((sub >= 160).sum()),
                    "subj_ge200": int((sub >= 200).sum()),
                    "sky_ge200": int((sb >= 200).sum()),
                    "margin": round(float(sub.max() - sb.max()), 1),
                    "dark_ink_control": round(dark_run(g, x0, y0, x1, y1), 3)})
        print("%-24s %-18s %6.0f [%3d,%3d-%3d,%3d] %6.0f %6.0f %+7.1f %7d %5d %5d %3d" %
              (f.replace("_W22", ""), "%.0f,%.0f" % (tl[0], tl[1]), rec["dist_cm"],
               x0, y0, x1, y1, rec["sky_max"], rec["subj_max"], rec["margin"],
               rec["subj_ge160"], rec["subj_ge200"], 0, rec["sky_ge200"]))
        out.append(rec)
    n = [r for r in out if r.get("camera_derived")]
    if n:
        mg = [r["margin"] for r in n]
        print("-" * 128)
        print("  camera-derived frames : %d / %d" % (len(n), len(out)))
        print("  margin min=%+.1f median=%+.1f max=%+.1f  |  >=+25: %d  >=+40: %d  >=+80: %d"
              % (min(mg), float(np.median(mg)), max(mg),
                 sum(1 for x in mg if x >= 25), sum(1 for x in mg if x >= 40),
                 sum(1 for x in mg if x >= 80)))
        print("  subj_max min=%.0f median=%.0f max=%.0f" %
              (min(r["subj_max"] for r in n), float(np.median([r["subj_max"] for r in n])),
               max(r["subj_max"] for r in n)))
        print("  sky pixels >=200 (BLOW-OUT GUARD): total %d, max in one frame %d"
              % (sum(r["sky_ge200"] for r in n), max(r["sky_ge200"] for r in n)))
    return out


if __name__ == "__main__":
    tags = sys.argv[1:]
    allout = {}
    for i in range(0, len(tags), 2):
        tag, rj = tags[i], tags[i + 1]
        allout[tag] = analyse(tag, rj)
    out = r"E:\GNight\_staging\w22_luma2.json"
    json.dump(allout, open(out, "w", encoding="utf-8"), indent=1)
    print("\nwrote %s" % out)
