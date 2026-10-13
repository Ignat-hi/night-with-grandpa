"""W24 hold solver (2026-10-13, solo, pure python, no engine).

Question: what static (pitch, yaw) for the CS_03 camera at (1550, 60, 415)
minimizes the worst off-axis angle over the MEASURED two-night position set,
and does the best aim fit inside the calibrated frustum on BOTH axes?

Arithmetic is copied verbatim from _staging/build/author_cutscenes.py
(_look_at :839-858, _rot_forward :886-889, _angle_triple :892-919) so the
solver and the certification cannot drift by a tenth of a degree.

Position set: live threat_loc from the two committed HomeDawn nights
(w22_result_L_HomeDawn.json = AFTER2, w24_result_L_HomeDawn_NOTHREAT.json).
Limitation stated: the authored CS_03 subject_path is NOT included (it lives
in a module that imports unreal and cannot run headless); the set is 111 live
positions across two behaviors (route-walk + local wander).
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CAM = (1550.0, 60.0, 415.0)
HALF_H = 17.7
HALF_V = math.degrees(math.atan(math.tan(math.radians(HALF_H)) * 9.0 / 16.0))


def _rot_forward(pitch, yaw):
    p = math.radians(pitch)
    y = math.radians(yaw)
    return (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))


def _angle_triple(loc, pitch, yaw, subj):
    d = (subj[0] - loc[0], subj[1] - loc[1], subj[2] - loc[2])
    dist = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
    fwd = _rot_forward(pitch, yaw)
    unit = (d[0] / dist, d[1] / dist, d[2] / dist)
    c = max(-1.0, min(1.0, fwd[0] * unit[0] + fwd[1] * unit[1] + fwd[2] * unit[2]))
    off = math.degrees(math.acos(c))
    az = math.degrees(math.atan2(d[1], d[0])) - yaw
    while az > 180.0:
        az -= 360.0
    while az < -180.0:
        az += 360.0
    horiz = math.hypot(d[0], d[1])
    el = math.degrees(math.atan2(d[2], horiz)) - pitch
    return off, az, el, dist


def load(night):
    r = json.load(open(os.path.join(HERE, night), encoding="utf-8"))
    pts = []
    for s in r["samples"]:
        if s.get("view_target_is_cine") and s.get("threat_loc"):
            pts.append((night, tuple(s["threat_loc"])))
    return pts


def worst(pitch, yaw, pts):
    w = 0.0
    waz = wel = 0.0
    for _, p in pts:
        off, az, el, _ = _angle_triple(CAM, pitch, yaw, p)
        if off > w:
            w, waz, wel = off, az, el
    return w, waz, wel


def main():
    pts = (load("w22_result_L_HomeDawn.json") +
           load("w24_result_L_HomeDawn_NOTHREAT.json"))
    print("positions: %d (AFTER2 %d + NOTHREAT2 %d)" % (
        len(pts),
        sum(1 for n, _ in pts if "NOTHREAT" not in n),
        sum(1 for n, _ in pts if "NOTHREAT" in n)))
    print("vertical half-FOV from 16:9: %.2f deg" % HALF_V)
    cur = (-4.19, 135.44)
    w, az, el = worst(cur[0], cur[1], pts)
    print("current aim pitch=%.2f yaw=%.2f -> worst off=%.2f (az %.2f el %.2f)" % (
        cur[0], cur[1], w, az, el))
    best = None
    p = cur[0] - 6.0
    while p <= cur[0] + 6.0:
        y = cur[1] - 12.0
        while y <= cur[1] + 12.0:
            w2, _, _ = worst(p, y, pts)
            if best is None or w2 < best[0]:
                best = (w2, p, y)
            y += 0.25
        p += 0.25
    w2, bp, by = best
    _, baz, bel = worst(bp, by, pts)
    # axis-separated worst at best aim
    maxaz = maxel = 0.0
    for _, qp in pts:
        _, az2, el2, _ = _angle_triple(CAM, bp, by, qp)
        maxaz = max(maxaz, abs(az2))
        maxel = max(maxel, abs(el2))
    print("best aim pitch=%.2f yaw=%.2f -> worst off=%.2f" % (bp, by, w2))
    print("at best aim: max|az|=%.2f vs %.1f (margin %+.2f)  max|el|=%.2f vs %.2f (margin %+.2f)" % (
        maxaz, HALF_H, HALF_H - maxaz, maxel, HALF_V, HALF_V - maxel))
    print("aim delta from current: pitch %+.2f yaw %+.2f" % (bp - cur[0], by - cur[1]))
    # Pullback sweep: same best yaw, camera retreating along -forward. Price of
    # containment in centimetres of dolly plus figure height at the new distance.
    fwd = _rot_forward(bp, by)
    for k in (250, 500, 750, 1000, 1250, 1500):
        nc = (CAM[0] - fwd[0] * k, CAM[1] - fwd[1] * k, CAM[2] - fwd[2] * k)
        # re-solve yaw at the new station (pitch held; vertical already fits)
        bw2, bpy = None, None
        y = by - 12.0
        while y <= by + 12.0:
            w2, _, _ = worst_at(nc, bp, y, pts)
            if bw2 is None or w2 < bw2:
                bw2, bpy = w2, y
            y += 0.25
        maxaz = maxel = 0.0
        mind = 1e18
        for _, qp in pts:
            _, az2, el2, dd = _angle_triple(nc, bp, bpy, qp)
            maxaz = max(maxaz, abs(az2))
            maxel = max(maxel, abs(el2))
            mind = min(mind, dd)
        figpx = math.degrees(2.0 * math.atan(95.0 / max(mind, 1.0))) / (2.0 * HALF_V) * 360.0
        print("pullback %dcm cam=(%.0f,%.0f,%.0f) yaw=%.2f worst=%.2f maxaz=%.2f mAz=%+.2f maxel=%.2f mEl=%+.2f nearest=%.0f fig=%.0fpx" % (
            k, nc[0], nc[1], nc[2], bpy, bw2,
            maxaz, HALF_H - maxaz, maxel, HALF_V - maxel,
            mind, figpx))


def worst_at(cam, pitch, yaw, pts):
    w = 0.0
    waz = wel = 0.0
    for _, p in pts:
        off, az, el, _ = _angle_triple(cam, pitch, yaw, p)
        if off > w:
            w, waz, wel = off, az, el
    return w, waz, wel


if __name__ == "__main__":
    main()
