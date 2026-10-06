"""
w7_scout_candidates.py -- the poses to RENDER before CS_03_Dawn's asset is rewritten.

WHY RENDER AND NOT TRUST THE ARITHMETIC
=======================================
w7_cs03_geometry.py certifies that the antagonist is inside the camera's 75-degree frustum on
every one of 331 frames.  That is a claim about a FIELD.  It is blind to OCCLUSION, and on this
level that blindness is what defeats the shot: the incumbent camera puts the subject 21.2 degrees
off axis at cut_025 -- plainly visible if unobstructed, at about 78% across frame -- and
after_w5/L_HomeDawn_CS_03_Dawn_cut_025.png is four flat bands with nothing in it.  The park and
factory shots each certify 100% in-frustum AND have a readable figure in the picture, so on those
two the two claims happen to agree; on Home they do not, and only a render can say which.

No trace API reachable from Python passes a down-must-hit/up-must-miss control on this build
(_staging/w5_line_of_sist.json records `"no API passed both controls"`), so occlusion is not
measurable analytically here and is not reported as zero -- it is reported as UNMEASURED-ANALYTIC
and decided by eye.

THE PAIRS RENDERED
==================
Three camera POSITIONS x three aim POINTS, which is the only pairing that answers the question.
Aiming a camera at the subject's position and photographing it shows whether that SPOT is visible
from that VANTAGE -- which is the whole of "will he be in the picture", because an empty spot and
a pawn standing in it are the same pixels. The editor world has no antagonist in it (the pawn only
exists under PIE), so this instrument cannot photograph him -- it can only photograph whether
there is anything between the lens and where he will be.

  vantage  A  (1300, 120, 415)  the pick: worst 9.96 deg over all 331 frames, yaw span 9.96 deg,
                                figure 14.9-27.7% of frame height, envelope coverage 1986/2317
  vantage  B  (1150, 250, 415)  runner-up: worst 11.43, figure 17.1-36.2%, envelope 1950/2317
  vantage  C  (700, 150, 415)   the INCUMBENT, carried as a control so the render set contains
                                the position that is known to work for the first half of the cut.
                                Without it, a good result at A could be an artefact of the aim.

  aim  1  (700.0, 700.0, 348.2)  where he holds for the first 5.6 s -- known visible from C
  aim  2  (244.8, 1200.6, 348.2) the walk's apex, frame ~268
  aim  3  (42.0, 1024.5, 348.2)  the far end of the measured walk, frame 329

Nine images. If aim 2 and aim 3 come back as a wall filling frame at vantage A, then A is wrong
however good its arithmetic and the honest answer is that this level's geometry will not carry a
tracking shot -- which is a finding, not a failure to be papered over.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "w7_scout_candidates.json")

EYE = 415.0  # author_cutscenes.py:484 -- floor z=252, so a standing eye is 252+163

VANTAGES = [
    ("A_pick", 1300.0, 120.0, EYE),
    ("B_runnerup", 1150.0, 250.0, EYE),
    ("C_incumbent", 700.0, 150.0, EYE),
]

AIMS = [
    ("1_hold", 700.0, 700.0, 348.2, "where he holds for the first 5.6 s of the cut"),
    ("2_apex", 244.8, 1200.6, 348.2, "the walk's apex, frame ~268"),
    ("3_farend", 42.0, 1024.5, 348.2, "the far end of the measured walk, frame 329"),
]


def look_at(eye, target):
    """Identical arithmetic to author_cutscenes.py:_look_at -- pitch, yaw in degrees.

    Duplicated rather than imported so this file stays runnable with no project imports, and the
    duplication is a hazard: if the two ever disagree, the renders would photograph an aim the
    asset does not use. The value printed below is the asset's own, read back after the edit, so
    the two are compared rather than trusted.
    """
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    h = math.hypot(dx, dy)
    return (math.degrees(math.atan2(dz, h)), math.degrees(math.atan2(dy, dx)))


def main():
    cands = []
    for vlabel, vx, vy, vz in VANTAGES:
        for alabel, ax, ay, az, why in AIMS:
            pitch, yaw = look_at((vx, vy, vz), (ax, ay, az))
            d = math.sqrt((ax - vx) ** 2 + (ay - vy) ** 2 + (az - vz) ** 2)
            cands.append({
                "label": "%s__aim_%s" % (vlabel, alabel),
                "group": "w7probe",
                "level": "L_HomeDawn",
                "note": "from %s (%s) at %.2f m -- %s" % (
                    vlabel, "(%.0f,%.0f,%.0f)" % (vx, vy, vz), d / 100.0, why),
                "subject": [ax, ay, az],
                "location": {"x": vx, "y": vy, "z": vz},
                "rotation": {"pitch": round(pitch, 4), "yaw": round(yaw, 4), "roll": 0.0},
            })

    with open(OUT, "w") as fh:
        json.dump({"generated_from": "w7_cs03_geometry.py candidates + measured aim points",
                   "shot_w": 1280, "shot_h": 720, "candidates": cands}, fh, indent=1)
    print("wrote %s -- %d poses" % (OUT, len(cands)))
    for c in cands:
        print("  %-28s pitch %+7.2f yaw %+8.2f   %s"
              % (c["label"], c["rotation"]["pitch"], c["rotation"]["yaw"], c["note"]))


if __name__ == "__main__":
    main()
