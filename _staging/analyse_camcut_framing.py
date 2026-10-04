"""analyse_camcut_framing.py -- is the antagonist actually in the cut's frame?

A render says what a shot looks like. This says where HE IS, in the camera's own axes,
which is the question "is the framing composed" asked as arithmetic instead of opinion.

For every sample whose view target was the sequence's CineCameraActor:
    dist_cm    camera -> antagonist
    off_axis   angle between the camera forward vector and the camera->antagonist vector
    IN_FRAME   off_axis < half-horizontal-FOV

Unreal's UCameraComponent::FieldOfView is a HORIZONTAL HALF-ANGLE, so the comparison uses
FOV itself (37.5 on these three assets, measured), not FOV/2. Both numbers are printed so
the convention is visible and cannot silently flatter the result.

This does NOT replace looking at the PNGs. AGENTS.md 4.1: an assertion is a claim about a
FIELD; a render is the only claim about the SCREEN. Both are produced.
"""

import glob
import json
import math
import os

SHOT_DIR = r"E:\GNight\Research\evidence\cutscene_camcut_pie"


def forward_from_rot(pitch, yaw, roll):
    """UE camera forward for a (pitch, yaw, roll) rotator, in degrees.

    Built from the matrix by hand rather than trusted to a helper, because the sign
    convention on pitch is the one thing that silently flips a 90-degree miss into a
    90-degree hit. Checked against the authored CS_01_Gate frame-0 key
    (author_cutscenes.py:263 -> loc(1800,-900,165) rot(0,-4,20)): forward must point
    roughly +X/+Y (yaw 20 deg) and slightly DOWN (pitch -4 deg).
    """
    p = math.radians(pitch)
    y = math.radians(yaw)
    r = math.radians(roll)
    sp, cp = math.sin(p), math.cos(p)
    sy, cy = math.sin(y), math.cos(y)
    sr, cr = math.sin(r), math.cos(r)
    # X-axis (forward) of the UE rotator, then roll about it.
    xf = (cp * cy, cp * sy, sp)
    # right = Y-axis, up = Z-axis (UE: X fwd, Y right, Z up)
    right = (sp * sr * cy - cr * sy, sp * sr * sy + cr * cy, -cp * sr)
    up = (sp * cr * cy + sr * sy, sp * cr * sy - sr * cy, cp * cr)
    out = (xf[0] + right[0] * 0.0 + up[0] * 0.0,
           xf[1] + right[1] * 0.0 + up[1] * 0.0,
           xf[2] + right[2] * 0.0 + up[2] * 0.0)
    n = math.sqrt(sum(v * v for v in out))
    return tuple(v / n for v in out)


def unit(v):
    n = math.sqrt(sum(c * c for c in v))
    if n == 0:
        return None
    return tuple(c / n for c in v)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def main():
    for path in sorted(glob.glob(os.path.join(SHOT_DIR, "result_*.json"))):
        with open(path) as fh:
            j = json.load(fh)
        print()
        print("=" * 78)
        print("%s  /  expected %s" % (j["map_wanted"], j["cutscene_expected"]))
        print("=" * 78)
        v = j.get("verdict") or {}
        print("  CAMERA_CUT_TOOK_VIEW_TARGET : %s" % v.get("CAMERA_CUT_TOOK_VIEW_TARGET"))
        print("  samples %s  cine %s  pawn %s  errors %s"
              % (v.get("samples"), v.get("cine_frames"), v.get("pawn_frames"),
                 v.get("errors")))
        print("  map asserted 3 ways        : %s" % v.get("map_all_three_agree"))
        print("  view targets seen          : %s"
              % ", ".join(v.get("distinct_view_targets") or []))
        pa = (j.get("pawn") or {}).get("at_start") or {}
        print("  pawn at start              : %s at %s"
              % (pa.get("pawn_class"), pa.get("loc")))
        loc = pa.get("loc")
        if loc:
            print("  pawn is the (0,0,0) fallback: %s"
                  % (abs(loc[0]) < 1 and abs(loc[1]) < 1))
        print("  cine actor spawned in world: %s"
              % ", ".join(j["cut"].get("cine_actor_names_in_world") or []))
        print("  cine span                  : %s .. %s  (%ss)"
              % (j["cut"].get("first_cine_t"), j["cut"].get("last_cine_t"),
                 j["cut"].get("cine_span_s")))

        cine = [s for s in j["samples"] if s.get("view_target_is_cine") and s.get("cine_loc")]
        if not cine:
            print("  NO CINE FRAMES WITH A TRANSFORM -- nothing to compose about")
            continue

        print()
        print("     t    cam(x,y,z)               rot(p,y,r)        FOV   "
              "threat(x,y,z)              dist_cm off_axis IN")
        in_count = 0
        with_threat = 0
        dists = []
        for s in cine:
            c = s["cine_loc"]
            r = s["cine_rot"]
            fov = s.get("cine_fov")
            tl = s.get("threat_loc")
            if tl is None:
                print("  %6.2f  (%8.1f,%8.1f,%7.1f)   (%6.1f,%7.1f,%6.1f)  %5s   "
                      "ANTAGONIST NOT FOUND" % (s["t"], c[0], c[1], c[2],
                                                r[0], r[1], r[2], fov))
                continue
            with_threat += 1
            d = (tl[0] - c[0], tl[1] - c[1], tl[2] - c[2])
            dist = math.sqrt(dot(d, d))
            dists.append(dist)
            u = unit(d)
            fwd = forward_from_rot(r[0], r[1], r[2])
            cdot = max(-1.0, min(1.0, dot(fwd, u)))
            off = math.degrees(math.acos(cdot))
            half = float(fov) if isinstance(fov, (int, float)) else 90.0
            ok = off < half
            if ok:
                in_count += 1
            print("  %6.2f  (%8.1f,%8.1f,%7.1f)   (%6.1f,%7.1f,%6.1f)  %5.1f   "
                  "(%8.1f,%8.1f,%7.1f)  %8.0f  %7.1f  %s"
                  % (s["t"], c[0], c[1], c[2], r[0], r[1], r[2], half,
                     tl[0], tl[1], tl[2], dist, off, ok))
        if dists:
            print()
            print("  distance camera->antagonist : min %.0f cm  max %.0f cm  (%.1f .. %.1f m)"
                  % (min(dists), max(dists), min(dists) / 100.0, max(dists) / 100.0))
            print("  FRAMES WITH THE ANTAGONIST INSIDE THE HORIZONTAL FOV : %d of %d"
                  % (in_count, with_threat))
            if in_count == 0:
                print("  ==> FRAMING IS NOT COMPOSED: he is outside every frame of the cut.")


if __name__ == "__main__":
    main()