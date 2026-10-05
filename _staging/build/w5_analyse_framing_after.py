"""w5_analyse_framing_after.py -- the project's framing analyser, pointed at THIS WAVE's receipts.

Derived from _staging/analyse_camcut_framing.py with ONE substitution: SHOT_DIR now names the
after_w5 subdirectory, so the committed BEFORE evidence (result_*.json plus the 0/27, 0/29 and
15/32-into-a-wall renders) stays intact as the control.

The logic is not touched. It is a measured instrument -- it reads each sample's cine transform and
the antagonist's runtime position and reports the angle between the camera forward vector and the
camera->antagonist vector, against the asset's horizontal half-FOV.

WHY IT HAS TO BE RE-RUN AGAINST THE RUNTIME PATH AND NOT AGAINST THE AUTHORED ONE
===============================================================================
The camera aim in author_cutscenes.py is DERIVED from a `subject_path` measured on an earlier
night. The antagonist is an AI and his route is not guaranteed. So the authored certification
(271/271, 301/301, 331/331 frames in frustum) is a claim about the aim being correct FOR THE PATH IT
WAS GIVEN, and this analyser is the check of whether the path that actually happened still lands
inside the frustum. Those are different claims and the second is the one that ships.

MEASURED ALREADY, and the reason this matters: the L_HomeDawn run in this wave sent the antagonist
to (1283,247) where the baseline night sent him to (315,974) -- 1960 cm apart. The camera did not
move; the subject did. Whether he is still in frame is arithmetic, and this file is the arithmetic.
"""
import glob
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"E:\GNight\_staging")

# Reuse the measured helpers rather than restating the UE rotator convention. A second copy of
# forward_from_rot() would be a second chance to get the pitch sign backwards, which is what turns a
# 90-degree miss into a 90-degree hit.
import analyse_camcut_framing as BASE  # noqa: E402

BASE.SHOT_DIR = r"E:\GNight\Research\evidence\cutscene_camcut_pie\after_w5"


def main():
    worst_overall = {}
    for path in sorted(glob.glob(os.path.join(BASE.SHOT_DIR, "result_*.json"))):
        with open(path) as fh:
            j = json.load(fh)
        lvl = j["map_wanted"]
        print()
        print("=" * 78)
        print("%s  /  %s   (THIS WAVE's receipts)" % (lvl, j["cutscene_expected"]))
        print("=" * 78)
        v = j.get("verdict") or {}
        print("  CAMERA_CUT_TOOK_VIEW_TARGET : %s" % v.get("CAMERA_CUT_TOOK_VIEW_TARGET"))
        print("  samples %s  cine %s  pawn %s  errors %s"
              % (v.get("samples"), v.get("cine_frames"), v.get("pawn_frames"), v.get("errors")))
        print("  map asserted 3 ways        : %s" % v.get("map_all_three_agree"))
        print("  cut FINISHED               : %s .. %s  (%ss)"
              % (j["cut"].get("first_cine_t"), j["cut"].get("last_cine_t"),
                 j["cut"].get("cine_span_s")))

        cine = [s for s in j["samples"] if s.get("view_target_is_cine") and s.get("cine_loc")]
        if not cine:
            print("  NO CINE FRAMES WITH A TRANSFORM")
            continue
        in_count = 0
        with_threat = 0
        offs = []
        dists = []
        for s in cine:
            c, r = s["cine_loc"], s["cine_rot"]
            fov = s.get("cine_fov")
            tl = s.get("threat_loc")
            if tl is None:
                continue
            with_threat += 1
            d = (tl[0] - c[0], tl[1] - c[1], tl[2] - c[2])
            dist = math.sqrt(sum(v * v for v in d))
            dists.append(dist)
            fwd = BASE.forward_from_rot(r[0], r[1], r[2])
            n = math.sqrt(sum(v * v for v in d))
            u = tuple(v / n for v in d)
            off = math.degrees(math.acos(max(-1.0, min(1.0, BASE.dot(fwd, u)))))
            offs.append((off, s["t"], dist, c, r, tl, fov))
            if off < (float(fov) if isinstance(fov, (int, float)) else 90.0):
                in_count += 1
        offs.sort(reverse=True)
        print()
        print("  distance camera->antagonist : min %.0f cm  max %.0f cm  (%.1f .. %.1f m)"
              % (min(dists), max(dists), min(dists) / 100.0, max(dists) / 100.0))
        print("  INSIDE THE HORIZONTAL FOV   : %d of %d cine frames" % (in_count, with_threat))
        print()
        print("  the five WORST frames (off-axis, descending) -- if the worst one is inside the")
        print("  half-FOV then every frame is, and the shot is composed for the whole cut:")
        for off, t, dist, c, r, tl, fov in offs[:5]:
            print("     t=%6.2f  off-axis %6.2f deg (half-FOV %s)  dist %5.1f m  cam(%7.0f,%7.0f,%5.0f)"
                  "  threat(%7.0f,%7.0f,%5.0f)"
                  % (t, off, fov, dist / 100.0, c[0], c[1], c[2], tl[0], tl[1], tl[2]))
        half = 37.5
        verdict = "COMPOSED" if in_count == with_threat else "NOT COMPOSED"
        print()
        print("  ==> %s : %d/%d frames, worst off-axis %.2f deg against a %.1f deg half-FOV"
              % (verdict, in_count, with_threat, offs[0][0], half))
        worst_overall[lvl] = (in_count, with_threat, offs[0][0])

    print()
    print("=" * 78)
    print("SUMMARY, THIS WAVE")
    print("=" * 78)
    for lvl in sorted(worst_overall):
        i, n, w = worst_overall[lvl]
        print("  %-16s %2d/%2d in frame   worst %6.2f deg   %s"
              % (lvl, i, n, w, "COMPOSED" if i == n else "NOT COMPOSED"))


if __name__ == "__main__":
    main()
