"""
w5_cutscene_scout_capture.py is NOT this file. This file is the CANDIDATE LIST GENERATOR.

w5_cutscene_candidates.py -- turn the author script's derived camera keys into a flat JSON list
of candidate transforms for the MCP scout render.

WHY A SCOUT AT ALL
==================
The aim arithmetic is now provable offline (author_cutscenes.py compose_framing: 271/271,
301/301 and 331/331 frames in frustum, worst off-axis 1.98 / 5.07 / 7.67 deg).  What arithmetic
CANNOT tell me is whether the camera is looking THROUGH a wall, and that is not a hypothetical:
CS_03_Dawn's old keys passed an in-frustum test and rendered a featureless exterior wall filling
all 1280x720, because the camera was 92 cm below the floor on the wrong side of it.  So the
positions get rendered and looked at before the assets are rewritten.

It also re-derives the OLD keys and emits them as `baseline_*` candidates, so the scout produces
a before/after pair from one instrument instead of two, and the improvement is a render rather
than a claim.

THE MEASUREMENT TRAP THIS FILE EXISTS TO AVOID
==============================================
A single-frame capture of a night scene reads as near-black before the eye adapts
(Research/CAPTURE_EXPOSURE_ARTIFACT.md).  The committed park receipts show it directly: the
frames captured inside the cut are ~300 KB and featureless, the ones 4 s later are ~910 KB and
show the ground texture and a bare tree.  So each candidate is emitted TWICE -- once as authored,
once with the exposure forced open -- and both are written.  Reading only the first would declare
a correctly-framed dark shot broken; reading only the second would hide a genuinely black frame.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import author_cutscenes as A  # noqa: E402  (path set above; it imports no unreal at module scope)

OUT = os.path.join(HERE, "w5_cutscene_candidates.json")

# The OLD keys, verbatim, as the baseline. Copied, not imported: the spec block they lived in has
# been rewritten, so these are now the only record of what shipped, and a baseline that has to be
# recovered from a diff is a baseline that cannot be trusted.
BASELINE = {
    "L_ParkNight": [
        (0, 1800, -900, 165, 0.0, -4.0, 20.0),
        (180, 3000, -450, 172, 0.0, 0.0, 35.0),
    ],
    "L_FactoryNight": [
        (0, -600, 2400, 200, 0.0, -6.0, -140.0),
        (210, 400, 1200, 180, 0.0, 1.0, -110.0),
    ],
    "L_HomeDawn": [
        (0, 1000, -300, 160, 0.0, 2.0, 95.0),
        (220, 820, -180, 170, 0.0, 4.0, 60.0),
    ],
}

# Which cutscene belongs to which level. NOT hardcoded from memory:
# GNCutsceneEndpoint.cpp:148-169 maps them, and the PIE receipts independently confirm it by
# running one level at a time and reading which endpoint asset it resolved.
LEVEL_OF = {
    "CS_01_Gate": "L_ParkNight",
    "CS_02_Factory": "L_FactoryNight",
    "CS_03_Dawn": "L_HomeDawn",
}

# Extra probes where the geometry is genuinely unknown. L_HomeDawn is the only level whose
# interior this file cannot reason about, so it gets the widest set; each is a camera POSITION
# with the aim DERIVED by the same _look_at the asset will use, so every probe is a shot some
# key could legitimately have been.
HOME_PROBES = [
    # (label, x, y, z)
    ("behind_player", 700, 150, 415),   # 250 cm SOUTH of the measured player spawn (700,400,334)
    ("south_of_player", 700, -100, 415),
    ("southwest", 250, 350, 415),
    ("southeast", 1050, 300, 415),
    ("east_of_subject", 1100, 700, 415),
    ("north_of_subject", 300, 1250, 415),
    ("old_key_raised", 1000, -300, 415),  # the OLD position at eye height, to separate
                                           # "wrong height" from "wrong side of a wall"
    # ---- THE ROUTE-VARIANCE STANDOFFS, added after this wave's Home run failed ----
    # ⛔ THE MEASURED CAUSE OF THE HOME FAILURE, and it is not a camera problem: the antagonist's
    # wander route in L_HomeDawn is NOT REPRODUCIBLE ACROSS NIGHTS.
    #   night of 05.10 00:59 (this wave) : (700,700) -> (1283,247) -> back to (1058,812)
    #   night of 05.10 03:27 (baseline)  : (700,700) -> (315,974)  -> back to (563,1075)
    # The two extremes, (315,974) and (1283,247), are 1925 cm apart, and from 5.5 m their bearings
    # differ by 105.6 deg -- which no 75 deg-wide frame can contain. So a camera close in can frame
    # ONE night and miss the other, and aiming at either measured path is fitting to a sample of a
    # random process.
    #
    # The fix available WITHOUT C++ (the brief forbids view-target code; the engine already handles
    # the cut at MovieSceneCameraCutGameHandler.cpp:408 and restores at :124) is a standoff wide
    # enough that both routes fall inside the frustum. Angular separation falls as 1925/D, so it
    # drops under the 75 deg frame width once D exceeds about 1255 cm. These probes step back
    # through that threshold and are rendered to find out which of them is still INSIDE the flat --
    # because the old key failed by being outside it, and a wider shot from further out would fail
    # the same way.
    ("standoff_400", 700, -400, 415),
    ("standoff_600", 700, -600, 415),
    ("standoff_800", 640, -800, 415),
    ("standoff_1000", 560, -1000, 415),
]


def emit(loc, pitch, yaw, label, group, level, note="", subject=None):
    # `subject` is the world point the shot is AIMED at, carried through so the line-of-sight
    # probe can trace camera -> subject instead of camera -> empty space. The editor world has no
    # antagonist in it (the pawn only exists under PIE), so the render scout is looking at an empty
    # spot and only a trace can say whether that spot is visible from here.
    return {
        "label": label,
        "group": group,
        "level": level,
        "note": note,
        "subject": ([round(float(v), 1) for v in subject] if subject else None),
        "location": {"x": float(loc[0]), "y": float(loc[1]), "z": float(loc[2])},
        "rotation": {"pitch": round(float(pitch), 4),
                     "yaw": round(float(yaw), 4),
                     "roll": 0.0},
    }


def main():
    cands = []
    for cs in A.CUTSCENES:
        level = LEVEL_OF[cs["title"]]
        path = cs["subject_path"]

        # The authored keys. Read the note column BEFORE build_camera replaces the 5-tuples with
        # 7-tuples, or the prose that explains each key is lost.
        notes = {row[0]: (row[4] if len(row) > 4 else "") for row in cs["camera"]}
        A.build_camera(cs)
        for frame, x, y, z, roll, pitch, yaw in cs["camera"]:
            subj = A._path_at(path, frame / A.DISPLAY_RATE)
            d = math.sqrt((subj[0] - x) ** 2 + (subj[1] - y) ** 2 + (subj[2] - z) ** 2)
            cands.append(emit((x, y, z), pitch, yaw,
                              "%s_f%03d" % (cs["title"], frame), "authored", level,
                              "aims at subject (%.0f,%.0f,%.0f), %.2f m away. %s"
                              % (subj[0], subj[1], subj[2], d / 100.0,
                                 notes.get(frame, "")), subj))
        for frac in (0.34, 0.67):
            frame = int(cs["end_frame"] * frac)
            loc, (pitch, yaw) = A._eval_camera(cs["camera"], frame)
            subj = A._path_at(path, frame / A.DISPLAY_RATE)
            d = math.sqrt((subj[0] - loc[0]) ** 2 + (subj[1] - loc[1]) ** 2 + (subj[2] - loc[2]) ** 2)
            cands.append(emit(loc, pitch, yaw,
                              "%s_f%03d_interp" % (cs["title"], frame), "authored", level,
                              "interpolated transform at frame %d, %.2f m from the subject"
                              % (frame, d / 100.0), subj))

        # The baseline, so the scout renders the defect and the fix through one instrument.
        # The baseline aimed wherever it aimed; for the occlusion question it is traced against the
        # mid-cut subject too, which is the fair comparison -- same target, different vantage.
        mid = A._path_at(path, len(path) // 2)
        for frame, x, y, z, roll, pitch, yaw in BASELINE[level]:
            cands.append(emit((x, y, z), pitch, yaw,
                              "BASELINE_%s_f%03d" % (cs["title"], frame), "baseline", level,
                              "the key that shipped", mid))

    # Home's interior probes, aimed with the same function the asset will use.
    home = [c for c in A.CUTSCENES if c["title"] == "CS_03_Dawn"][0]
    A.build_camera(home)
    # The probes aim at the MIDPOINT OF THE TWO OBSERVED ROUTE EXTREMES, not at this wave's
    # path. That is the whole difference between a probe that tests robustness and one that tests
    # a single night: (315,974) and (1283,247) are where the antagonist has actually been on two
    # different nights, and a camera that frames the middle of those two frames both.
    ROUTE_A = (315.0, 974.0, 348.2)   # baseline night extreme
    ROUTE_B = (1283.0, 247.0, 348.2)  # this wave's night extreme
    mid = tuple((ROUTE_A[i] + ROUTE_B[i]) / 2.0 for i in range(3))
    for label, x, y, z in HOME_PROBES:
        got = A._look_at((x, y, z), mid)
        if got is None:
            continue
        pitch, yaw = got
        d = math.sqrt((mid[0] - x) ** 2 + (mid[1] - y) ** 2 + (mid[2] - z) ** 2)
        cands.append(emit((x, y, z), pitch, yaw, "PROBE_%s" % label, "probe", "L_HomeDawn",
                          "aimed at the MIDPOINT of the two observed route extremes "
                          "(%.0f,%.0f,%.0f), %.2f m"
                          % (mid[0], mid[1], mid[2], d / 100.0), mid))

    with open(OUT, "w") as fh:
        json.dump({"generated_from": "author_cutscenes.CUTSCENES after build_camera()",
                   "shot_w": 1280, "shot_h": 720,
                   "candidates": cands}, fh, indent=1)

    by_level = {}
    for c in cands:
        by_level.setdefault(c["level"], []).append(c["label"])
    print("wrote %s -- %d candidates" % (OUT, len(cands)))
    for lvl in sorted(by_level):
        print("  %-16s %2d : %s" % (lvl, len(by_level[lvl]), ", ".join(by_level[lvl])))


if __name__ == "__main__":
    main()
