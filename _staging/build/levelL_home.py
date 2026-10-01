"""
levelL_home.py - find a valid PlayerStart spot in L_HomeDawn from the level's
OWN geometry, place it, and save the level.

WHY
  L_HomeDawn's PlayerStart_0 at (700,400,0) is REJECTED by the GameMode -
  measured this session, runS_home.log:3397:
    LogGameMode: FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with
    positive rating
  with L_TowerNight showing the identical failure for its own PlayerStart_0
  (runM_levels.log:23811). A PlayerStart existing is NOT evidence; the only
  test that counts is whether a pawn spawns.

  A first probe of the quadrant x in [0,1400] step 100, y in [0,1200] step 100
  returned "no-floor" for ALL 195 points (levelL_fix_report.json,
  home_probe_histogram) - i.e. the 19 StaticMeshActors in that region present no
  Visibility-collision surface at all. So this pass probes WIDE and records a
  histogram of WHY each point fails, so the answer is a measurement rather than
  a guess.

ACCEPTANCE (unchanged from levelL_fix.py, deliberately strict):
  floor exists; impact_normal.z > 0.9 (UP-facing, so never a ceiling - the
  project's own past failure was walkable=0 / floor_normal_z=-0.68 under
  geometry); the 8 neighbours at +/-100cm are level within 30cm (flat pad, not
  inside a prop, not a step); nothing between floor and floor+200cm (headroom).
The start is written at floor_z + 90 so its capsule (r40/h88) spans
floor_z+2 .. floor_z+178 rather than burying itself in the slab.

If NO point passes, NOTHING IS PLACED and the histogram is reported. That would
be a real finding - an unplayable level - and is reported as one.

THE PARK IS NEVER SAVED.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/levelL_home_report.json"
MAP = "/Game/GrandpaNight/Maps/L_HomeDawn"
VIS = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
Z_START = 6000.0
Z_END = -800.0
Z_LIFT = 90.0

R = {"notes": [], "package": MAP}


def L(m):
    unreal.log("[HOME] " + str(m))
    R["notes"].append(str(m))


def world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def trace(w, x, y):
    res = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, Z_START), unreal.Vector(x, y, Z_END),
        VIS, True, [], unreal.DrawDebugTrace.NONE, True)
    if isinstance(res, (tuple, list)):
        hit, hr = bool(res[0]), res[1]
    else:
        hr = res
        hit = bool(hr.blocking_hit) if hasattr(hr, "blocking_hit") else False
    if not hit:
        return False, None, None
    try:
        return True, round(hr.location.z, 1), round(hr.impact_normal.z, 4)
    except Exception:
        return True, None, None


def probe(w, x, y):
    ok, fz, nz = trace(w, x, y)
    d = {"x": x, "y": y, "floor_hit": ok, "floor_z": fz, "normal_z": nz}
    if not ok:
        d["why"] = "no-floor"
        return False, d
    if nz is None or nz < 0.9:
        d["why"] = "not-upward"
        return False, d
    worst = 0.0
    for dx, dy in ((100, 0), (-100, 0), (0, 100), (0, -100),
                   (100, 100), (100, -100), (-100, 100), (-100, -100)):
        h, nz2, _ = trace(w, x + dx, y + dy)
        if not h or nz2 is None or nz2 < 0.9:
            d["why"] = "neighbour-bad"
            return False, d
        worst = max(worst, abs(nz2 - fz))
    d["neighbour_worst"] = round(worst, 1)
    if worst > 30.0:
        d["why"] = "not-flat"
        return False, d
    res = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, fz + 200.0), unreal.Vector(x, y, fz + 2.0),
        VIS, True, [], unreal.DrawDebugTrace.NONE, True)
    blocked = bool(res.blocking_hit) if hasattr(res, "blocking_hit") else False
    d["headroom_clear"] = (not blocked)
    if blocked:
        d["why"] = "no-headroom"
        return False, d
    return True, d


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(MAP)
    w = world()
    R["editor_world_name"] = w.get_name() if w else None
    R["map_name_assert"] = unreal.GameplayStatics.get_current_level_name(w, True)
    L("editor_world=%s map=%s" % (R["editor_world_name"], R["map_name_assert"]))
    if not R["editor_world_name"] or "HomeDawn" not in R["editor_world_name"]:
        R["error"] = "WRONG MAP"
        return

    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    before = []
    for a in subs.get_all_level_actors():
        try:
            if isinstance(a, unreal.PlayerStart):
                l = a.get_actor_location()
                before.append([a.get_name(), round(l.x, 1), round(l.y, 1), round(l.z, 1)])
        except Exception:
            pass
    R["playerstarts_before"] = before
    L("playerstarts_before=%s" % json.dumps(before))

    hist = {}
    floors = []
    good = []
    tested = 0
    for x in range(-4000, 4001, 200):
        for y in range(-4000, 4001, 200):
            tested += 1
            hit, fz, nz = trace(w, x, y)
            if hit:
                floors.append({"x": x, "y": y, "z": fz, "nz": nz})
            ok, d = probe(w, x, y)
            k = d.get("why", "ACCEPTED")
            hist[k] = hist.get(k, 0) + 1
            if ok:
                good.append(d)
    R["points_tested"] = tested
    R["reject_histogram"] = hist
    R["accepted"] = len(good)
    R["surfaces_found"] = len(floors)
    R["surfaces_sample"] = floors[:25]
    L("tested=%d histogram=%s accepted=%d surfaces=%d"
      % (tested, json.dumps(hist), len(good), len(floors)))

    if good:
        good.sort(key=lambda c: (c["x"] ** 2 + c["y"] ** 2))
        b = good[0]
        z = b["floor_z"] + Z_LIFT
        R["chosen"] = [b["x"], b["y"], b["floor_z"], z]
        for a in subs.get_all_level_actors():
            try:
                if isinstance(a, unreal.PlayerStart) and a.get_name().endswith("PlayerStart_1"):
                    subs.destroy_actor(a)
            except Exception:
                pass
        sp = subs.spawn_actor_from_class(
            unreal.PlayerStart, unreal.Vector(b["x"], b["y"], z),
            unreal.Rotator(0, 0, 0))
        if sp is None:
            R["error"] = "spawn returned None"
        else:
            try:
                sp.set_actor_label("PlayerStart_1")
            except Exception:
                pass
            l = sp.get_actor_location()
            R["placed"] = [round(l.x, 1), round(l.y, 1), round(l.z, 1)]
            L("PLACED PlayerStart_1 at (%.0f, %.0f, %.0f) floor_z=%.1f"
              % (l.x, l.y, l.z, b["floor_z"]))
    else:
        R["error"] = ("NO POINT PASSED - nothing placed. Home's meshes present "
                      "no upward-facing walkable surface in the probed area.")

    after = []
    for a in subs.get_all_level_actors():
        try:
            if isinstance(a, unreal.PlayerStart):
                l = a.get_actor_location()
                after.append([a.get_name(), round(l.x, 1), round(l.y, 1), round(l.z, 1)])
        except Exception:
            pass
    R["playerstarts_after"] = after
    L("playerstarts_after=%s" % json.dumps(after))

    try:
        ok = unreal.get_editor_subsystem(
            unreal.EditorAssetSubsystem).save_asset(MAP)
        R["saved"] = bool(ok)
        L("save_asset(%s) -> %s" % (MAP, ok))
    except Exception as e:
        R["saved"] = False
        L("save raised " + str(e)[:200])

    les.load_level("/Game/GrandpaNight/Maps/L_ParkNight")
    L("restored park (NOT saved)")
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
        L("report -> " + REPORT)
    except Exception as e:
        L("report write failed: " + str(e)[:150])


try:
    run()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
    except Exception:
        pass