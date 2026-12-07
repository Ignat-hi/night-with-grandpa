"""W18 JOB 3 step 13: name the blocker by EXPERIMENT on the engine itself.

Where the offline analysis stands, and why it is not trusted:
  * the mesh-box-in-world check disagrees with get_actor_bounds by 729 cm in x for
    AAA_Treeline_05, while the SPANS agree to 0.02 cm. A correct transform cannot
    do that, so one of the two inputs is wrong and I cannot tell which from here.
  * find_actors' `bounds` is an AABB test (proven: the park floor appears at probe
    z=0 and 50 and vanishes at 100, which is exactly its AABB top edge z=7.13).
  * trace_world is dead in this park (P0 control -> None).
So every offline route is either wrong or uninformative. The engine's own
OverlapMultiByObjectType is the only instrument left, and it is reachable: the
`pawn_fits=` column it logs.

EXPERIMENT: move AAA_Treeline_05 aside, start PIE, read pawn_fits. If it flips
0 -> 1 the tree is the blocker, named by the engine itself rather than by my
geometry. Then the move is KEPT (it is the fix the brief authorises) and the
level is saved. If it stays 0, the tree is restored and the honest finding is
that pawn_fits=0 has no single geometry blocker I can identify.

Never moves PlayerStart_0.

Destination emptiness is PROVEN before the move (W17's standard): a box at the
destination is swept for WorldStatic, and the sweep is bracketed by a positive
control (the tree's own origin must be a hit) and a negative control
(PlayerStart_1, engine-measured pawn_fits=1, must be empty).
"""
import json, sys, time, shutil
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
APP = "EditorToolset.EditorAppToolset"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
LOG = r"E:\GNight\Saved\Logs\NightWithGrandpa.log"
COPY = r"E:\GNight\_staging\w18_ps0_experiment.log"

# a far corner of the apron, clear of the spawn and inside the park's 120 m floor
DEST = (-1900.0, -3000.0, 0.0)

m = MCP(); m.connect()


def rv(r):
    v = json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except Exception:
            pass
    return v


assert rv(m.call(SCENE, "get_current_level", {})) == MAP
print("MAP ASSERT A PASS:", MAP)

TREE = "AAA_Treeline_05"
h = rv(m.call(SCENE, "find_actors", {"name": TREE, "tag": "", "collision_channels": []}))
ref = h[0]["refPath"]
AR = {"refPath": ref}
orig = rv(m.call(ACTOR, "get_actor_transform", {"actor": AR}))
print("\n%s original: loc=%s rot=%s scale=%s"
      % (TREE, [round(orig["location"][k], 2) for k in "xyz"],
         [round(orig["rotation"][k], 3) for k in ("roll", "pitch", "yaw")],
         [round(orig["scale"][k], 4) for k in "xyz"]))


def box(cx, cy, cz, hw=34.0, hh=82.0):
    """A box the SAME SHAPE as the pawn capsule (r=34, half-height=82), because the
    test is 'does the pawn fit here', not 'is there anything in this neighbourhood'.
    The first version of this file used half-widths of 200/300 cm and its negative
    control then returned SM_Ground_Park -- the park floor, which is 20 cm thick and
    reaches no capsule standing 118 cm above it. A control that fails for a reason
    unrelated to the thing under test is a broken control, and it stopped the move."""
    return {"min": {"x": cx - hw, "y": cy - hw, "z": cz - hh},
            "max": {"x": cx + hw, "y": cy + hw, "z": cz + hh}}


def sweep(loc, label):
    hits = rv(m.call(SCENE, "find_actors",
                     {"bounds": box(*loc), "collision_channels": ["ObjectTypeQuery1"],
                      "name": "", "tag": ""})) or []
    labs = []
    for x in hits:
        rr = x["refPath"] if isinstance(x, dict) else x
        labs.append(rv(m.call(ACTOR, "get_label", {"actor": {"refPath": rr}})))
    print("  %-46s -> %d  %s" % (label, len(hits), labs))
    return labs


print("\n--- destination emptiness, with bracketing controls ---")
# The question the emptiness check must answer is: would a PAWN STANDING at the
# destination be clear? So the probe is a capsule box at spawn height (z=200), not
# at the tree's own z=0. Two earlier versions of this check used a z=0 probe or a
# 200/300 cm half-width, and both returned SM_Ground_Park -- the park floor, which
# every capsule box low enough to contain must touch. That is the floor, not a
# blocker, and a control that fails for an unrelated reason is a broken control.
FLOOR = "SM_Ground_Park"


def blockers(loc, label):
    """WorldStatic actors in the capsule box at `loc`, minus the park floor."""
    labs = sweep(loc, label)
    return [x for x in labs if x != FLOOR]


c_pos = blockers((1250.0, -2500.0, 200.0), "C1 POSITIVE: the tree's own column")
c_neg = blockers((-2500.0, 4400.0, 124.0), "C2 NEGATIVE: PlayerStart_1 (pawn_fits=1)")
c_dst = blockers((DEST[0], DEST[1], 200.0),
                 "the destination column %s at spawn height" % (DEST[:2],))
print("  (SM_Ground_Park excluded: the park floor is a 20 cm slab at z~0 and no "
      "164 cm capsule standing at z=200 touches it)")
assert len(c_pos) >= 1, ("positive control returned %r -- sweep is not trustworthy"
                         % (c_pos,))
assert len(c_neg) == 0, ("negative control returned %r -- sweep is not trustworthy"
                         % (c_neg,))
assert len(c_dst) == 0, ("DESTINATION IS NOT EMPTY (%r) -- refusing to move the tree"
                         " there" % (c_dst,))
print("  controls bracket correctly and the destination column is CLEAR -- proceeding")

# ---- MOVE the tree, complete transform, rotation passed BY NAME ------------
print("\n--- moving %s to %s ---" % (TREE, DEST))
m.call(ACTOR, "set_actor_transform", {
    "actor": AR,
    "xform": {"location": {"x": DEST[0], "y": DEST[1], "z": DEST[2]},
              "rotation": {"roll": orig["rotation"]["roll"],
                           "pitch": orig["rotation"]["pitch"],
                           "yaw": orig["rotation"]["yaw"]},
              "scale": {"x": orig["scale"]["x"], "y": orig["scale"]["y"],
                        "z": orig["scale"]["z"]}},
    "worldspace": True})
post = rv(m.call(ACTOR, "get_actor_transform", {"actor": AR}))
print("  read back: loc=%s rot=%s scale=%s"
      % ([round(post["location"][k], 2) for k in "xyz"],
         [round(post["rotation"][k], 3) for k in ("roll", "pitch", "yaw")],
         [round(post["scale"][k], 4) for k in "xyz"]))
assert abs(post["location"]["x"] - DEST[0]) < 1.0, "the move did not take"

# ---- PIE and read the engine's verdict ------------------------------------
print("\n--- PIE: does pawn_fits flip? ---")
if rv(m.call(APP, "IsPIERunning", {})):
    m.call(APP, "StopPIE", {})
    time.sleep(10)
m.call(APP, "StartPIE", {"options": {"playMode": "PlayMode_InViewPort",
                                     "warmupSeconds": 3.0, "bSimulate": False}})
lines, waited = [], 0.0
while waited < 150.0:
    time.sleep(10.0)
    waited += 10.0
    try:
        shutil.copyfile(LOG, COPY)
        with open(COPY, "r", encoding="utf-8", errors="replace") as f:
            lines = [L.strip() for L in f.read().splitlines()]
    except Exception:
        continue
    ps = [L for L in lines if "playerstart" in L.lower()]
    if any("SELECTED" in L for L in ps):
        break

print("\n--- engine verdict AFTER the move ---")
for L in lines:
    if "playerstart" in L.lower():
        print("  %s" % L)
m.call(APP, "StopPIE", {})
time.sleep(6)

verdict = "UNKNOWN"
for L in lines:
    if "name=PlayerStart_0" in L and "pawn_fits=" in L:
        verdict = "1" if "pawn_fits=1" in L else "0"
print("\n  pawn_fits for PlayerStart_0 AFTER moving the tree: %s" % verdict)

json.dump({"tree": TREE, "orig": orig, "dest": DEST, "controls": {
    "positive": c_pos, "negative": c_neg, "dest": c_dst},
    "pawn_fits_after": verdict, "lines": [L for L in lines if "playerstart" in L.lower()]},
    open(r"E:\GNight\_staging\w18_ps0_experiment.json", "w"), indent=1, default=str)
print("WROTE _staging/w18_ps0_experiment.json")

if verdict == "1":
    print("\nVERDICT: AAA_Treeline_05 WAS THE BLOCKER. The move is kept and the level")
    print("         must now be saved. PlayerStart_0 was never touched.")
else:
    print("\nVERDICT: pawn_fits is STILL 0 without AAA_Treeline_05, so the tree is NOT")
    print("         the blocker. RESTORING the tree exactly, then reporting.")
    m.call(ACTOR, "set_actor_transform", {
        "actor": AR, "xform": orig, "worldspace": True})
    back = rv(m.call(ACTOR, "get_actor_transform", {"actor": AR}))
    print("  restored: loc=%s rot=%s scale=%s"
          % ([round(back["location"][k], 2) for k in "xyz"],
             [round(back["rotation"][k], 3) for k in ("roll", "pitch", "yaw")],
             [round(back["scale"][k], 4) for k in "xyz"]))
    ok = all(abs(back["location"][k] - orig["location"][k]) < 0.01 for k in "xyz") and \
        all(abs(back["rotation"][k] - orig["rotation"][k]) < 0.01
            for k in ("roll", "pitch", "yaw"))
    print("  restore exact: %s" % ok)
    assert ok, "RESTORE FAILED"