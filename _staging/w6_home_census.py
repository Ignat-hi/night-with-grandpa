"""W6 JOB 3 step 1 - READ-ONLY census of L_HomeDawn, and verification of the proposed fix point.

The diagnosis (Research/home_level_unwinnable_2026-10-05.md) proposes moving BP_Threat_C_0 so the
pawn sits OUTSIDE the WanderRadius box, and it explicitly marks (700,1150) as a PROPOSAL whose
on-mesh status is UNVERIFIED. So this script measures instead of assuming.

TRAPS HONOURED:
  * EditorStartupMap is the park -> load_level() explicitly, and the map name is asserted THREE
    independent ways.
  * find_actors(name=...) filters on LABEL, not actor name, and fails toward manufacturing work.
    So this does a FULL CENSUS by iterating every actor and enumerating class + own name + label.
  * project_point_to_navigation's query_extent DEFAULTS TO (0,0,0) AND A ZERO EXTENT MATCHES
    NOTHING. Every projection here passes an explicit extent.
  * LOAD ONCE - no world swapping inside a tick callback.
"""
import json
import math

import unreal

LEVEL = "/Game/GrandpaNight/Maps/L_HomeDawn"
OUT = r"E:\GNight\_staging\w6_home_census.json"
EXT = 200.0          # cm, explicit - the default (0,0,0) matches nothing
UP = unreal.Vector(0.0, 0.0, EXT)
DOWN = unreal.Vector(0.0, 0.0, -EXT)


def P(*a):
    print("[W6]", *a, flush=True)


# ---- load ONCE, assert the map three ways -----------------------------------
P("=== LOAD LEVEL (once) ===")
# EditorLoadingAndSavingUtils.load_level does NOT exist in 5.8, and neither does
# EditorLevelLibrary.get_current_level (both measured AttributeError). The subsystem API does.
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level(LEVEL)
P("  LevelEditorSubsystem.load_level(%s) done" % LEVEL)

UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
P("")
P("=== API NAMES AVAILABLE (so nothing below is a guess) ===")
for cls, names in ((unreal.LevelEditorSubsystem, ("load_level", "get_current_level")),
                   (unreal.UnrealEditorSubsystem, ("get_current_level", "get_editor_world")),
                   (unreal.EditorActorSubsystem, ("get_all_level_actors",))):
    P("  %s: %s" % (cls.__name__,
                    ", ".join("%s=%s" % (n, hasattr(cls, n)) for n in names)))

P("")
P("=== MAP NAME, THREE INDEPENDENT WAYS ===")
world = UES.get_editor_world()
w1 = LES.get_current_level()
P("  way 1  LevelEditorSubsystem.get_current_level().get_path_name() -> %s"
  % w1.get_path_name())
P("  way 2  get_editor_world().get_path_name()                        -> %s"
  % world.get_path_name())
P("  way 3  get_editor_world().get_name()                             -> %s"
  % world.get_name())
ok_map = ("L_HomeDawn" in w1.get_path_name()
          and "L_HomeDawn" in world.get_path_name()
          and "L_HomeDawn" in world.get_name())
P("  MAP NAME AGREES ON ALL THREE: %s" % ok_map)
if not ok_map:
    P("ABORT: wrong map loaded; refusing to measure")
    raise SystemExit(1)

actors = list(EAS.get_all_level_actors())
P("")
P("=== FULL CENSUS: %d actors (every one enumerated, not name-filtered) ===" % len(actors))
rows = []
for a in actors:
    try:
        cn = a.get_class().get_name()
    except Exception:
        cn = "?"
    try:
        label = a.get_actor_label()
    except Exception:
        label = "?"
    try:
        loc = a.get_actor_location()
        locs = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]
    except Exception:
        locs = None
    rows.append({"class": cn, "name": a.get_name(), "label": label, "loc": locs})
from collections import Counter
for cn, n in sorted(Counter(r["class"] for r in rows).items()):
    P("   %-34s %d" % (cn, n))

P("")
P("=== every actor whose OWN NAME or LABEL mentions threat/playerstart ===")
threat = [r for r in rows if "threat" in r["name"].lower() or "threat" in r["label"].lower()]
starts = [r for r in rows if "playerstart" in r["name"].lower()
          or "playerstart" in r["label"].lower()]
for r in threat:
    P("   THREAT  name=%-22s label=%-22s loc=%s" % (r["name"], r["label"], r["loc"]))
for r in starts:
    P("   START   name=%-22s label=%-22s loc=%s" % (r["name"], r["label"], r["loc"]))
P("   (by LABEL alone this is what find_actors(name=...) would have matched)")
lab = [r["label"] for r in rows if "threat" in r["label"].lower()]
P("   label-match count=%d  own-name-match count=%d" % (len(lab), len(threat)))

# ---- the threat instance and its per-instance tuning ------------------------
P("")
P("=== BP_Threat_C_0 transform + per-instance GNThreat overrides ===")
tpath = "/Game/GrandpaNight/Maps/L_HomeDawn.L_HomeDawn:PersistentLevel.BP_Threat_C_0"
t = unreal.load_object(None, tpath)
if t is None:
    cand = [a for a in actors if a.get_name() == "BP_Threat_C_0"]
    t = cand[0] if cand else None
    P("  load_object by path failed; resolved from census: %s" % (t.get_name() if t else None))
info = {}
if t is not None:
    # Transform has no .location in 5.8 Python; the direct getters do (and the census above
    # already used get_actor_location successfully).
    loc = t.get_actor_location()
    rot = t.get_actor_rotation()
    scl = t.get_actor_scale3d()
    P("  actor location = (%.1f, %.1f, %.1f)" % (loc.x, loc.y, loc.z))
    P("  actor rotation yaw=%.1f  scale=(%.2f, %.2f, %.2f)"
      % (rot.yaw, scl.x, scl.y, scl.z))
    info["loc"] = [loc.x, loc.y, loc.z]
    info["rot"] = float(rot.yaw)
    KEYS = ["wander_radius", "attack_distance", "hearing_range", "stalk_acceptance_radius",
            "retreat_distance", "flashlight_lethal_range", "flashlight_vertical_lethal_range",
            "wander_speed", "walk_speed", "stalk_speed", "charge_speed"]
    info["tuning"] = {}
    for k in KEYS:
        try:
            v = t.get_editor_property(k)
            info["tuning"][k] = v
            P("    %-34s = %s" % (k, v))
        except Exception as e:
            info["tuning"][k] = "UNSETTABLE"
            P("    %-34s -- %s" % (k, str(e)[:60]))

# ---- navmesh: measure, do not assume ----------------------------------------
P("")
P("=== NAVMESH API PROBE ===")
P("  NavigationSystemV1 members: %s"
  % ", ".join(n for n in dir(unreal.NavigationSystemV1)
              if "current" in n.lower() or "project" in n.lower()))

NAVSYS = None
for getter in ("get_current", "get_current_navigation_system"):
    try:
        NAVSYS = getattr(unreal.NavigationSystemV1, getter)(world)
        P("  navsys via NavigationSystemV1.%s -> %s" % (getter, NAVSYS))
        if NAVSYS is not None:
            break
    except Exception as e:
        P("  NavigationSystemV1.%s failed: %s" % (getter, str(e)[:90]))
if NAVSYS is None:
    for a in actors:
        if a.get_class().get_name() == "NavMeshBoundsVolume":
            P("  trying nav data off the RecastNavMesh actor")
            break

P("")
P("=== NAVMESH GRID (explicit extent %.0f cm; the 0,0,0 default matches nothing) ===" % EXT)


def proj(x, y, z0=400.0):
    v = unreal.Vector(x, y, z0)
    tries = []
    if NAVSYS is not None:
        tries.append(("navsys.method", lambda: NAVSYS.project_point_to_navigation(
            v, unreal.Vector(0, 0, EXT), unreal.Vector(0, 0, -EXT), EXT)))
        tries.append(("navsys.k2", lambda: unreal.NavigationSystemV1.project_point_to_navigation(
            NAVSYS, v, unreal.Vector(0, 0, EXT), unreal.Vector(0, 0, -EXT), EXT)))
    tries.append(("static+navsys", lambda: unreal.NavigationSystemV1.project_point_to_navigation(
        NAVSYS, v, unreal.Vector(0, 0, EXT), unreal.Vector(0, 0, -EXT), EXT)))
    for nm, fn in tries:
        try:
            return fn()
        except Exception as e:
            last = "%s: %s" % (nm, str(e)[:80])
    P("   ALL proj strategies failed; last=%s" % last)
    return None


hits = []
for yi in range(0, 15):
    y = -200 + yi * 100
    row = []
    for xi in range(0, 13):
        x = -200 + xi * 100
        p = proj(x, y)
        row.append("%4d" % round(p.z) if p is not None else "  --")
        if p is not None:
            hits.append((x, y, round(p.z, 1)))
    P("   y=%5d : %s" % (y, " ".join(row)))
P("  on-mesh samples: %d / 195" % len(hits))
if hits:
    zs = [h[2] for h in hits]
    P("  z range on mesh: %.1f .. %.1f" % (min(zs), max(zs)))
    P("  x range: %d .. %d   y range: %d .. %d"
      % (min(h[0] for h in hits), max(h[0] for h in hits),
         min(h[1] for h in hits), max(h[1] for h in hits)))

P("")
P("=== CANDIDATE PLACEMENT POINTS: distance from the pawn at (700,400) ===")
for (cx, cy) in [(700, 1150), (700, 1200), (700, 1300), (1150, 400), (1150, 1150),
                 (200, 1150), (700, 1450)]:
    p = proj(cx, cy)
    d = math.hypot(cx - 700.0, cy - 400.0)
    if p is None:
        P("   (%5d,%5d) OFF-MESH   planar from pawn = %.0f cm" % (cx, cy, d))
    else:
        P("   (%5d,%5d) ON-MESH z=%7.1f  planar from pawn = %.0f cm  standing_z=%.1f"
          % (cx, cy, p.z, d, p.z + 96.0))
    info.setdefault("candidates", []).append(
        {"x": cx, "y": cy, "on_mesh": p is not None, "z": (p.z if p else None),
         "planar_from_pawn": round(d, 1)})

with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"map_ok": ok_map, "actor_count": len(actors), "rows": rows,
               "threat": info, "on_mesh": len(hits), "hits": hits}, f, indent=1)
P("")
P("written %s" % OUT)