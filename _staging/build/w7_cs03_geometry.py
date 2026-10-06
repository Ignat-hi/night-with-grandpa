"""
w7_cs03_geometry.py -- the CS_03_Dawn remedy, worked out BEFORE any asset is rewritten.

WHAT IS WRONG, IN ONE LINE
==========================
author_cutscenes.py:458-472 gives CS_03_Dawn a `subject_path` of THREE IDENTICAL points:
(700,700,348.2) at t=0.00, t=3.60 and t=11.00.  A path with one distinct position makes
`_look_at` return the SAME (pitch, yaw) for every key, so the asset carries yaw +90.00 four
times -- measured, not inferred:

    CS_03_Dawn f0   cam( 700, 150, 415) -> subject( 700, 700, 348) rot(pitch -6.92, yaw +90.00)
    CS_03_Dawn f110 cam( 700, 120, 414) -> subject( 700, 700, 348) rot(pitch -6.47, yaw +90.00)
    CS_03_Dawn f220 cam( 700,  90, 413) -> subject( 700, 700, 348) rot(pitch -6.06, yaw +90.00)
    CS_03_Dawn f329 cam( 700,  90, 413) -> subject( 700, 700, 348) rot(pitch -6.06, yaw +90.00)

and the PIE receipt confirms the frozen yaw on all 32 sampled frames
(Research/evidence/cutscene_camcut_pie/after_w5/result_L_HomeDawn.json).  Meanwhile the same
receipt records him walking 733 cm to (42.0, 1024.5), so the cone grows monotonically to 35.14.

CS_01_Gate and CS_02_Factory both got a MEASURED path WITH the walk, which is why their yaw
tracks (144.4->142.0 and 142.4->161.1) and their worst cone is 2.93 / 6.48.  The remedy was
applied to two shots and not the third.  This file supplies the third shot's measured path and
searches for a camera that can carry it.

THE MEASURED PATH, AND HOW EACH SAMPLE GOT ITS FRAME NUMBER
===========================================================
Source: after_w5/result_L_HomeDawn.json, the 32 samples whose view_target_is_cine is true,
each with cine_loc / threat_loc read in PIE.  The receipt's own `t` column is NOT USED and the
reason is load-bearing: it is not monotone (the five pre-roll samples read 15.67, 15.25, 14.84,
14.43, 13.91 -- decreasing), and regressing it against the camera's own frame gives 24.2 fps with
per-step rates from 8.6 to 41.9 fps, i.e. noise.  A time axis that is not monotone cannot be used
to place a key.

Instead each sample's FRAME is recovered from cine_loc.y, which IS exact.  The camera keys are
authored at frames 0 / 110 / 220 / 329 with y = 150 / 120 / 90 / 90, and Sequencer's default 3D
transform keys interpolate location linearly -- the same arithmetic `_eval_camera` already
performs and states.  So while y is moving, frame is recovered exactly:

    y in [120,150]  ->  frame = 110 * (150 - y) / 30
    y in [ 90,120]  ->  frame = 110 + 110 * (120 - y) / 30
    y == 90         ->  frame >= 220, and y no longer discriminates

The first 21 samples come out strictly increasing and land the subject's first movement at
frame 167.2 (t = 5.57 s of an 11.0 s cut) -- consistent with the receipt, which shows him
perfectly still through sample 16 and moving at 64.6 cm from sample 17.  For samples 23..31 the
camera is on its hold key, so the frame is spread uniformly across the remaining 220..329 and
that is stated as an assumption in the file it feeds.  It affects only WHEN the pan happens, not
WHETHER the shot contains him.

WHAT THIS FILE DOES AND DOES NOT DECIDE
=======================================
It decides the camera POSITIONS.  It does not decide that they can see him: no trace API
reachable from Python passes a down-must-hit/up-must-miss control on this build
(_staging/w5_line_of_sight.json -- `"no API passed both controls"`), so occlusion is decided by
RENDERING candidates and looking at them.  That is the same instrument the previous lane used to
reject its own 12.2 m standoff, and the reason this file prints an explicit `see_through` risk
flag rather than pretending the arithmetic settles it.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "w7_cs03_geometry.json")

FPS = 30.0
HALF_FOV_H = 37.5
END_FRAME = 330

# ---------------------------------------------------------------------------------------------
# The measured walk. (sample_index, x, y, z, frame_or_None)
# ---------------------------------------------------------------------------------------------
HOLD = (700.0, 700.0, 348.2)
MEASURED = [
    (0, 700.0, 700.0, 348.2, 0.0),
    (16, 700.0, 700.0, 348.2, 151.4),
    (17, 656.5, 747.8, 348.2, 167.2),
    (18, 610.8, 798.1, 348.2, 182.6),
    (19, 565.0, 848.4, 348.2, 196.2),
    (20, 519.3, 898.7, 348.2, 207.5),
    (21, 473.5, 949.0, 348.2, 215.6),
    (22, 427.8, 999.4, 348.2, 219.6),
    # frames 220..329: the camera is on its hold key, so the frame is SPREAD, not measured.
    (23, 382.0, 1049.7, 348.2, 232.1),
    (24, 336.3, 1100.0, 348.2, 244.2),
    (25, 290.5, 1150.3, 348.2, 256.3),
    (26, 244.8, 1200.6, 348.2, 268.4),
    (27, 244.8, 1200.6, 348.2, 280.6),
    (28, 196.0, 1158.2, 348.2, 292.7),
    (29, 144.7, 1113.6, 348.2, 304.8),
    (30, 93.3, 1069.0, 348.2, 316.9),
    (31, 42.0, 1024.5, 348.2, 329.0),
]

# Positions seen on ANY night, from author_cutscenes.py:473-482 plus this wave's far end.
ENVELOPE = [
    (700.0, 700.0, 348.2),
    (315.0, 974.0, 348.2),
    (1283.0, 247.0, 348.2),
    (140.0, 1191.0, 348.2),
    (563.0, 1075.0, 348.2),
    (1058.0, 812.0, 348.2),
    (42.0, 1024.5, 348.2),
]

FLOOR_Z = 252.0          # author_cutscenes.py:484 -- "the floor here is at z=252"
EYE = FLOOR_Z + 163.0    # 415, a standing eye. 88 cm lower was KNEE height and rendered as
                         # half ceiling, which is why it is derived and not copied from the park.


# ---------------------------------------------------------------------------------------------
def look_at(eye, target):
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    h = math.hypot(dx, dy)
    if h < 1e-6 and abs(dz) < 1e-6:
        return None
    return (math.degrees(math.atan2(dz, h)), math.degrees(math.atan2(dy, dx)))


def fwd(pitch, yaw):
    p, y = math.radians(pitch), math.radians(yaw)
    return (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))


def cone(cam, pitch, yaw, subj):
    d = (subj[0] - cam[0], subj[1] - cam[1], subj[2] - cam[2])
    dist = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
    f = fwd(pitch, yaw)
    u = (d[0] / dist, d[1] / dist, d[2] / dist)
    c = max(-1.0, min(1.0, f[0] * u[0] + f[1] * u[1] + f[2] * u[2]))
    return math.degrees(math.acos(c)), dist


def pct_of_height(dist, figure_cm=200.0):
    """How much of frame HEIGHT the antagonist covers. vertical half-FOV from the 16:9 frame."""
    vhalf = math.atan(math.tan(math.radians(HALF_FOV_H)) * 9.0 / 16.0)
    return 100.0 * figure_cm / (2.0 * dist * math.tan(vhalf))


# ---------------------------------------------------------------------------------------------
def build_keys(cam_positions, path):
    """cam_positions: list of (frame, x, y, z).  Aim derived per key by the SAME _look_at."""
    out = []
    for frame, x, y, z in cam_positions:
        t = frame / FPS
        aim = at_time(path, t)
        got = look_at((x, y, z), aim)
        out.append((frame, float(x), float(y), float(z), 0.0, got[0], got[1]))
    return out


def at_time(path, t):
    if t <= path[0][0]:
        return tuple(path[0][1:])
    if t >= path[-1][0]:
        return tuple(path[-1][1:])
    for i in range(len(path) - 1):
        t0, t1 = path[i][0], path[i + 1][0]
        if t0 <= t <= t1:
            u = (t - t0) / ((t1 - t0) or 1e-9)
            return tuple(path[i][1 + j] + (path[i + 1][1 + j] - path[i][1 + j]) * u
                         for j in range(3))
    return tuple(path[-1][1:])


def eval_cam(cam7, frame):
    """Linear on location and on the euler angles -- the same bound _eval_camera states."""
    if frame <= cam7[0][0]:
        k = cam7[0]
        return (k[1], k[2], k[3]), (k[5], k[6])
    if frame >= cam7[-1][0]:
        k = cam7[-1]
        return (k[1], k[2], k[3]), (k[5], k[6])
    for i in range(len(cam7) - 1):
        a, b = cam7[i], cam7[i + 1]
        if a[0] <= frame <= b[0]:
            u = (frame - a[0]) / ((b[0] - a[0]) or 1.0)
            return ((a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, a[3] + (b[3] - a[3]) * u),
                    (a[5] + (b[5] - a[5]) * u, a[6] + (b[6] - a[6]) * u))
    k = cam7[-1]
    return (k[1], k[2], k[3]), (k[5], k[6])


def sweep(cam7, pts):
    worst = (0.0, -1, None)
    ok = tested = 0
    # inf, not 0.0: min(0, dist) is 0 for every dist, so a zero here would report the closest
    # approach as 0 cm and then divide by it. Same class of bug as the audit's swallowed-exception
    # zero -- a number that comes out of an initialiser rather than a measurement.
    dmin = dmax = float("inf")
    for frame in range(END_FRAME + 1):
        loc, (pitch, yaw) = eval_cam(cam7, frame)
        for s in pts:
            off, dist = cone(loc, pitch, yaw, s)
            tested += 1
            if frame == 0:
                dmin = min(dmin, dist)
                dmax = max(dmax, dist)
            if off > worst[0]:
                worst = (off, frame, s)
            if off < HALF_FOV_H:
                ok += 1
    return {"worst_off": round(worst[0], 2), "worst_frame": worst[1],
            "worst_at": [round(v, 1) for v in worst[2]] if worst[2] else None,
            "in_frame": ok, "tested": tested,
            "dmin_m": round(dmin / 100.0, 2), "dmax_m": round(dmax / 100.0, 2),
            "fig_pct_h": round(pct_of_height(dmin), 1)}


# ---------------------------------------------------------------------------------------------
def path_from_measured():
    return [(fr / FPS, x, y, z) for (_i, x, y, z, fr) in MEASURED]


# Candidate camera POSITIONS. The current shot's key 0 (700,150) is carried as the incumbent so
# the search's verdict on it is measured rather than asserted.
#
# WHY THE 5-KEY VARIANTS EXIST, and this is the second half of the remedy
# ======================================================================
# With the measured path in hand the yaw stops being frozen, and the residual worst off-axis is
# NOT aim error -- it is the path's ARC being cut by a straight yaw interpolation between keys.
# The walk is not a line: it goes north-west to (244.8, 1200.6) at frame ~268 and then turns back
# south-west to (42.0, 1024.5) at frame 329.  A single key pair spanning 220..329 interpolates
# one straight pan through the middle of that arc and misses its apex.  Putting a key ON the apex
# lets `_look_at` derive a yaw at the apex too, and the residual drops without moving the camera
# further away -- which matters, because distance buys angle at the cost of the antagonist's size
# in frame and size is what makes the shot a shot.
#
# The extra keys are placed at frames read off the MEASURED walk, not chosen for convenience:
# 167 is where he first moves (64.6 cm from the previous sample) and 268 is the apex (244.8,
# 1200.6), both recovered from cine_loc.y by the inversion documented at the top of this file.
ARC_KEY_FRAMES = (0, 110, 167, 268, 329)


def _k(frames, pts):
    """Flatten (frame, (x, y)) pairs into the (frame, x, y, z) 4-tuples build_keys consumes.
    Flattened HERE rather than inside build_keys, because a build_keys that accepted both shapes
    would also accept the wrong one silently -- and a silent shape mismatch is how the frozen-yaw
    defect survived in the first place."""
    return [(f, p[0], p[1], EYE) for f, p in zip(frames, pts)]


CANDIDATES = {
    # label: (key0, key1, key2, key3)  -- (frame, x, y, z), a hold on the last key is the house
    # style (author_cutscenes.py parks and factory both end on "hold").
    "incumbent":  [(0, 700, 150, EYE), (110, 700, 120, EYE - 1), (220, 700, 90, EYE - 2),
                   (329, 700, 90, EYE - 2)],
    # South-east of the whole route: bearings to the two ends of the walk differ by ~10 deg
    # instead of the incumbent's 37, so the pan is a drift rather than a whip.
    "se_of_route": [(0, 1150, 250, EYE), (110, 1120, 235, EYE), (220, 1080, 215, EYE),
                    (329, 1080, 215, EYE)],
    # Further south-east, longer lens-to-subject, pan still small.
    "se_far":     [(0, 1300, 120, EYE), (110, 1270, 110, EYE), (220, 1230, 95, EYE),
                   (329, 1230, 95, EYE)],
    # Due south of the route's midpoint (700, 950): the most symmetric choice.
    "due_south":  [(0, 700, 250, EYE), (110, 700, 240, EYE), (220, 700, 230, EYE),
                   (329, 700, 230, EYE)],
    # South, close: the incumbent's standoff, so the comparison isolates the AIM from the DISTANCE.
    "south_close": [(0, 700, 250, EYE), (110, 700, 220, EYE), (220, 700, 190, EYE),
                    (329, 700, 190, EYE)],
    # The 12.2 m standoff the previous lane rejected by render. Carried so the rejection is
    # re-tested against the TRACKING aim rather than the frozen one it was tested with.
    "standoff_1255": [(0, 700, -555, EYE), (110, 700, -555, EYE), (220, 700, -555, EYE),
                      (329, 700, -555, EYE)],
    # ---- the 5-key variants: a key on the arc apex, at the SAME camera position ------------
    # The position is held CONSTANT across the k5 rows on purpose. If the camera also moves, the
    # derived yaw at the apex is taken from a different vantage and the row stops measuring what
    # its name says it measures -- which is exactly how "se_far_k5" first came out WORSE than
    # "se_far" (14.8 vs 10.9) with the camera 180 cm further west and no longer comparable.
    "se_far_k5":  _k(ARC_KEY_FRAMES, [(1300, 120)] * 5),
    "se_route_k5": _k(ARC_KEY_FRAMES, [(1150, 250)] * 5),
    "due_south_k5": _k(ARC_KEY_FRAMES, [(700, 250)] * 5),
    "south_close_k5": _k(ARC_KEY_FRAMES, [(700, 250)] * 5),
    "standoff_k5": _k(ARC_KEY_FRAMES, [(700, -555)] * 5),
    # A locked-off camera plus two keys on the walk is the strongest form of the remedy: the pan
    # is entirely DERIVED, and a fixed position cannot drift out of the room it was verified in.
    "locked_se_k5": _k(ARC_KEY_FRAMES, [(1300, 120)] * 5),
    # ---- dolly variants: trade a moving camera for a larger figure at the far end -------------
    # A locked camera loses the antagonist as he walks AWAY from it: 27.7% of frame height at
    # frame 0 but 15.3% at frame 281. These move south-west WITH him so the distance stays
    # closer to constant. They are kept as candidates rather than assumed better, because a
    # moving camera also moves the vantage the aim is derived from -- the first attempt at this
    # ("se_far_k5" with a 180 cm drift) came out WORSE than the locked one at the same labels.
    "dolly_a": _k(ARC_KEY_FRAMES, [(1250, 150), (1240, 190), (1220, 260),
                                   (1120, 430), (1040, 550)]),
    "dolly_b": _k(ARC_KEY_FRAMES, [(1150, 250), (1140, 280), (1120, 340),
                                   (1040, 470), (980, 570)]),
}

# ---- dense-key variants: a camera key on EVERY measured sample, camera locked ---------------
#
# This is the last lever and it is the one the other two shots never needed. With a key on every
# measured position, `_look_at` derives the aim EXACTLY at every key, so the only off-axis left is
# the interpolation between consecutive samples -- and consecutive samples are ~11 frames apart.
# That decouples two things the earlier candidates had to trade off against each other:
#
#   * how CLOSE the camera can sit (a close camera makes him big in frame), from
#   * how far the camera must SWING (a close camera sees a bigger bearing change as he walks).
#
# `se_route_k5` already swings only 11.45 deg while losing him to 17.6% of frame height at the
# far end; a close dense-keyed camera gets both because the pan is absorbed by more keys rather
# than by more DISTANCE.
#
# Frames are the measured ones, deduplicated and rounded to whole display frames so the track has
# no two keys on the same frame (which would make the section's own ordering arbitrary).
DENSE_FRAMES = sorted({int(round(fr)) for (_i, _x, _y, _z, fr) in MEASURED})
CANDIDATES.update({
    "dense_se_route": _k(DENSE_FRAMES, [(1150, 250)] * len(DENSE_FRAMES)),
    "dense_se_near":  _k(DENSE_FRAMES, [(1000, 400)] * len(DENSE_FRAMES)),
    "dense_se_close": _k(DENSE_FRAMES, [(900, 480)] * len(DENSE_FRAMES)),
    "dense_se_far":   _k(DENSE_FRAMES, [(1300, 120)] * len(DENSE_FRAMES)),
})



def main():
    path = path_from_measured()
    rows = []
    for label, keys in sorted(CANDIDATES.items()):
        cam7 = build_keys(keys, path)
        yaws = [round(k[6], 2) for k in cam7]
        rows.append({
            "label": label,
            "keys": [[k[0], k[1], k[2], k[3]] for k in cam7],
            "yaw_per_key": yaws,
            "yaw_span_deg": round(max(yaws) - min(yaws), 2),
            "yaw_is_frozen": (max(yaws) - min(yaws)) < 0.05,
            "path": sweep(cam7, [(x, y, z) for (_i, x, y, z, _f) in MEASURED]),
            "envelope": sweep(cam7, ENVELOPE),
        })

# Per-frame table for the candidates that matter, so the report can quote a measured
    # off-axis PER FRAME rather than a single worst number.
    #
    # Every FRAME, not every 10th. A stride-10 table on the first run of this file reported a
    # worst of 2.1 deg for "se_far_k5" while the sweep -- which walks all 331 frames -- reported
    # 14.8 deg for the same candidate. The stride simply missed the peak, and a table that
    # contradicts the sweep is worse than no table: it is the same shape as the audit's finding
    # that a receipt's N/N and its arithmetic are different claims.
    per_frame = {}
    for label in ("incumbent", "se_far_k5", "dense_se_route", "dense_se_near", "dense_se_close", "dense_se_far"):
        cam7 = build_keys(CANDIDATES[label], path)
        seq = []
        for frame in range(END_FRAME + 1):
            loc, (pitch, yaw) = eval_cam(cam7, frame)
            s = at_time(path, frame / FPS)
            off, dist = cone(loc, pitch, yaw, s)
            seq.append({"f": frame, "yaw": round(yaw, 2), "pitch": round(pitch, 2),
                        "off": round(off, 2), "dist_m": round(dist / 100.0, 2),
                        "fig_pct_h": round(pct_of_height(dist), 1)})
        per_frame[label] = seq

    out = {
        "measured_path": [[round(t, 3), x, y, z] for (t, x, y, z) in path],
        "envelope": ENVELOPE,
        "half_fov_h": HALF_FOV_H,
        "candidates": rows,
        "per_frame": per_frame,
    }
    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=1)

    print("wrote %s" % OUT)
    print("")
    print("%-15s %-8s %-9s %-22s %-22s" % ("candidate", "yawspan", "frozen",
                                            "PATH worst/in", "ENVELOPE worst/in"))
    for r in rows:
        p, e = r["path"], r["envelope"]
        print("%-15s %7.2f  %-9s %5.1f deg %6d/%-6d %5.1f deg %6d/%-6d  fig %4.1f%%h @%.1fm" % (
            r["label"], r["yaw_span_deg"], r["yaw_is_frozen"],
            p["worst_off"], p["in_frame"], p["tested"],
            e["worst_off"], e["in_frame"], e["tested"],
            p["fig_pct_h"], p["dmin_m"]))
    print("")
    for label in ("incumbent", "se_far_k5", "dense_se_route", "dense_se_near", "dense_se_close", "dense_se_far"):
        seq = per_frame[label]
        worst = max(seq, key=lambda s: s["off"])
        print("-- %s : TRUE worst %.2f deg at frame %d (%.1f m, %.1f%% of frame height)"
              % (label, worst["off"], worst["f"], worst["dist_m"], worst["fig_pct_h"]))
        print("   yaw span %.2f deg, all 331 frames off-axis:" % (max(s["yaw"] for s in seq)
                                                                  - min(s["yaw"] for s in seq)))
        print("   " + " ".join("%.1f" % s["off"] for s in seq[::5]))
        print("   (every 5th frame; the printed worst is over ALL 331)")



if __name__ == "__main__":
    main()