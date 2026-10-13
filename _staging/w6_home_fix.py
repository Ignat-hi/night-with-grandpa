"""W6 JOB 3 - make L_HomeDawn winnable: move BP_Threat_C_0 outside the WanderRadius box.

THE FIX, and why this placement rather than the report's proposal.

Measured this session, from the engine's own archived PIE lines
(_staging/camcut_L_HomeDawn_*.log, `threat move request ... nav_mesh=(x,y,z)`):
    nav mesh z = 260 at every sampled point; the actor stands at z = 348 there
    ON-MESH ACTOR positions: x -41..700, y 247..1197
    (624,1197) IS one of those engine-reported on-mesh positions
So (624,1197,348) is not a guess about the navmesh - it is a position this level has already
reported the antagonist standing on. The report's proposed (700,1150) was explicitly UNVERIFIED.

GEOMETRY, so the outcome is a proof and not a hope:
    anchor (624,1197), WanderRadius 500 -> the box is x in [124,1124], y in [697,1697]
    pawn (700,400) -> its nearest point in that box is 697-400 = 297 cm away
    AttackDistance 150 -> 297 > 150
    the box is CONVEX, so every leg between two points of it stays inside it
    => the threat's planar distance to the pawn is never below 297 cm
    => P(contact) = 0 identically, with 147 cm of margin
This is family (A) from the diagnosis: put the pawn outside the patrol box.

AUTHORED Z: the shipped Z is 92, which is 256 cm below the standing height on this level and
is why BeginPlay logged `travelled=168cm`. Authoring 348 - the value the engine itself reports
for this floor - removes that projection travel.

SCOPE: only the three values my brief names (transform, WanderRadius, AttackDistance). The
diagnosis also lists HearingRange/StalkAcceptance/RetreatDistance/FlashlightLethal x2; those do
not cause the capture and changing them is a design change beyond this brief, so they are left
at their class defaults and reported as still-unauthored.
"""
import hashlib
import json
import math
import os
import shutil

import unreal

LEVEL = "/Game/GrandpaNight/Maps/L_HomeDawn"
UMAP = r"E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap"
BACKUP = r"E:\GNight\_staging\w6_L_HomeDawn_before.umap"
OUT = r"E:\GNight\_staging\w6_home_fix.json"
BP = r"E:\GNight\Content\GN_Character\BP_Threat.uasset"

NEW_X, NEW_Y, NEW_Z = 624.0, 1197.0, 348.0
NEW_WANDER, NEW_ATTACK = 500.0, 150.0
PAWN_X, PAWN_Y = 700.0, 400.0


def P(*a):
    print("[W6]", *a, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest().upper()


bp_before = sha(BP)
umap_before_size = os.path.getsize(UMAP)
shutil.copy2(UMAP, BACKUP)
P("L_HomeDawn.umap BEFORE %d B  sha=%s" % (umap_before_size, sha(UMAP)[:32]))
P("  backup -> %s" % BACKUP)
P("BP_Threat sha BEFORE = %s" % bp_before)

LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES.load_level(LEVEL)
world = UES.get_editor_world()
lvl = LES.get_current_level()
ok3 = ("L_HomeDawn" in lvl.get_path_name() and "L_HomeDawn" in world.get_path_name()
       and "L_HomeDawn" in world.get_name())
P("map asserted 3 ways: %s" % ok3)
if not ok3:
    P("ABORT: wrong map")
    raise SystemExit(1)

actors = list(EAS.get_all_level_actors())
t = None
for a in actors:
    if a.get_name() == "BP_Threat_C_0":          # own NAME, not the label
        t = a
        break
if t is None:
    P("ABORT: BP_Threat_C_0 not found in a %d-actor census" % len(actors))
    raise SystemExit(1)
P("found %s (%s) among %d actors" % (t.get_name(), t.get_class().get_name(), len(actors)))

loc0 = t.get_actor_location()
rot0 = t.get_actor_rotation()
scl0 = t.get_actor_scale3d()
P("")
P("=== BEFORE ===")
P("  location (%.1f, %.1f, %.1f)  yaw=%.1f  scale=(%.2f,%.2f,%.2f)"
  % (loc0.x, loc0.y, loc0.z, rot0.yaw, scl0.x, scl0.y, scl0.z))
for k in ("wander_radius", "attack_distance"):
    P("  %-16s = %s" % (k, t.get_editor_property(k)))

# ---- apply. Three explicit calls, each with a full value, then read back.
#      (unreal.Rotator positional order is roll,pitch,yaw, so use keywords.)
P("")
P("=== APPLY ===")
t.set_actor_location(unreal.Vector(NEW_X, NEW_Y, NEW_Z), False, True)
t.set_actor_rotation(unreal.Rotator(roll=rot0.roll, pitch=rot0.pitch, yaw=rot0.yaw), False)
t.set_actor_scale3d(unreal.Vector(scl0.x, scl0.y, scl0.z))
t.set_editor_property("wander_radius", NEW_WANDER)
t.set_editor_property("attack_distance", NEW_ATTACK)

loc1 = t.get_actor_location()
rot1 = t.get_actor_rotation()
scl1 = t.get_actor_scale3d()
P("  location now (%.1f, %.1f, %.1f)  yaw=%.1f  scale=(%.2f,%.2f,%.2f)"
  % (loc1.x, loc1.y, loc1.z, rot1.yaw, scl1.x, scl1.y, scl1.z))
P("  wander_radius=%s  attack_distance=%s"
  % (t.get_editor_property("wander_radius"), t.get_editor_property("attack_distance")))

saved = False
for nm, fn in (("LevelEditorSubsystem.save_current_level", lambda: LES.save_current_level()),
               ("EditorLevelLibrary.save_current_level",
                lambda: unreal.EditorLevelLibrary.save_current_level())):
    try:
        r = fn()
        P("  %s -> %s" % (nm, r))
        if r:
            saved = True
            break
    except Exception as e:
        P("  %s failed: %s" % (nm, str(e)[:80]))
if not saved:
    P("  falling back to save_level via asset library")
    try:
        saved = bool(unreal.EditorAssetLibrary.save_asset(LEVEL, only_if_is_dirty=False))
    except Exception as e:
        P("  save_asset failed: %s" % str(e)[:80])
P("  SAVED: %s   umap now %d B (was %d)"
  % (saved, os.path.getsize(UMAP), umap_before_size))

# ---- the geometry, printed as arithmetic ----
d = math.hypot(NEW_X - PAWN_X, NEW_Y - PAWN_Y)
bx = (NEW_X - NEW_WANDER, NEW_X + NEW_WANDER)
by = (NEW_Y - NEW_WANDER, NEW_Y + NEW_WANDER)
near_y = max(by[0], PAWN_Y) if by[0] <= PAWN_Y <= by[1] else min(abs(by[0] - PAWN_Y),
                                                                abs(by[1] - PAWN_Y))
near_x = bx[0] if bx[0] <= PAWN_X <= bx[1] else min(abs(bx[0] - PAWN_X), abs(bx[1] - PAWN_X))
nearest = math.hypot(near_x, near_y)
P("")
P("=== GEOMETRY ===")
P("  anchor            = (%.0f, %.0f)   pawn = (%.0f, %.0f)" % (NEW_X, NEW_Y, PAWN_X, PAWN_Y))
P("  planar separation = %.1f cm        WanderRadius = %.0f  AttackDistance = %.0f"
  % (d, NEW_WANDER, NEW_ATTACK))
P("  patrol box        = x[%.0f,%.0f] y[%.0f,%.0f]" % (bx[0], bx[1], by[0], by[1]))
P("  pawn INSIDE box?  = %s" % (bx[0] <= PAWN_X <= bx[1] and by[0] <= PAWN_Y <= by[1]))
P("  nearest box pt to pawn = %.1f cm  -> margin over AttackDistance = %.1f cm"
  % (nearest, nearest - NEW_ATTACK))
P("  box is convex so every leg stays inside it => P(contact) = 0  iff %.1f > %.0f : %s"
  % (nearest, NEW_ATTACK, nearest > NEW_ATTACK))

bp_after = sha(BP)
P("")
P("BP_Threat sha AFTER = %s   UNCHANGED=%s" % (bp_after, bp_before == bp_after))

with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"saved": saved, "umap_before": umap_before_size,
               "umap_after": os.path.getsize(UMAP),
               "new_loc": [NEW_X, NEW_Y, NEW_Z],
               "wander_radius": NEW_WANDER, "attack_distance": NEW_ATTACK,
               "planar_separation": round(d, 1),
               "box": [list(bx), list(by)],
               "nearest_box_to_pawn": round(nearest, 1),
               "margin": round(nearest - NEW_ATTACK, 1),
               "p_contact_zero": bool(nearest > NEW_ATTACK),
               "bp_unchanged": bp_before == bp_after}, f, indent=1)
P("written %s" % OUT)