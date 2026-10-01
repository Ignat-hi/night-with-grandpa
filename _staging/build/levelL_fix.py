"""
levelL_fix.py - place a KNOWN-GOOD PlayerStart in L_TowerNight and L_HomeDawn,
discover the working level-save route, and save both.

MEASURED FACTS THIS SCRIPT BUILDS ON
  * Both levels ALREADY HAVE a PlayerStart_0:
      L_TowerNight (300, 350, 0)   census runP
      L_HomeDawn   (700, 400, 0)   census runP
    So existence is not the defect. BEHAVIOUR is:
      L_TowerNight + its PlayerStart_0 ->
        LogGameMode: FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART
        with positive rating
        LogGameMode: Warning: SpawnDefaultPawnAtTransform: Couldn't spawn
        Pawn of type GNCharacter
      (runM_levels.log, PIE session at 03:35:15)
      L_FactoryNight + its PlayerStart_1 -> pawn at (5600,-5600,89), full
        night to a Win at elapsed_s=360.000.
    Adding PlayerStart_1 at (0,400,90) in Tower REMOVED both warnings
    (runM_levels.log, PIE session at 03:40:41). That is the placement used
    here; its floor was measured by MCP trace_world, not assumed.

  * EditorLoadingAndSavingUtils has NO save_level in 5.8 Python (measured:
    "type object 'EditorLoadingAndSavingUtils' has no attribute
    'save_level'"). So the save route is DISCOVERED here by dir() rather than
    guessed, and several candidates are attempted.

  * line_trace_single returns a BARE HitResult in 5.8 (measured), and
    SystemLibrary.line_trace_single's trace_complex flag is honoured, so
    complex (triangle) collision is used - a BSP brush reports its true face.

THE PARK IS NEVER SAVED. Config/DefaultEngine.ini:3 pins EditorStartupMap to
L_ParkNight, so the editor boots the park; every save below names its map
explicitly and the park is reloaded at the end without saving.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/levelL_fix_report.json"
MAPS = [
    "/Game/GrandpaNight/Maps/L_TowerNight",
    "/Game/GrandpaNight/Maps/L_HomeDawn",
]

# Where to put a start, justified per level from its OWN measured geometry.
# Tower: (0,400) floor z=0, uniform with x=0/y=200 -> 0.0 and x=-200/y=400 ->
# 0.0 and x=200/y=400 -> 0.0; >=400cm from both grid props (the y=-200 cluster
# at z=111.5 and (0,0) at z=148.4); 400cm from the climb anchor TargetPoint_0
# (0,250,0). Home: filled in from its own scan below.
PLACE = {
    "/Game/GrandpaNight/Maps/L_TowerNight": (0.0, 400.0, 90.0),
    "/Game/GrandpaNight/Maps/L_HomeDawn": None,   # decided by the scan
}

VIS = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1
Z_START = 4000.0
Z_END = -600.0

R = {"maps": {}, "notes": [], "save_api": {}}


def L(m):
    unreal.log("[LEVELS] " + str(m))
    R["notes"].append(str(m))


def world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def actors():
    return unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem).get_all_level_actors()


def starts():
    out = []
    for a in actors():
        try:
            if isinstance(a, unreal.PlayerStart):
                out.append(a)
        except Exception:
            pass
    return out


def trace(w, x, y, sz, ez):
    res = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, sz), unreal.Vector(x, y, ez),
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
    """A point is acceptable only if: floor exists, it faces UP, the 8
    neighbours at +/-100cm are level with it (flat pad -> not inside a prop),
    and nothing sits between floor and floor+200cm (headroom)."""
    ok, fz, nz = trace(w, x, y, Z_START, Z_END)
    d = {"x": x, "y": y, "floor_hit": ok, "floor_z": fz, "normal_z": nz}
    if not ok:
        d["why"] = "no-floor"
        return False, d
    if nz is None or nz < 0.9:
        d["why"] = "not-upward(%.3f)" % (nz if nz is not None else -99.0)
        return False, d
    worst = 0.0
    for dx, dy in ((100, 0), (-100, 0), (0, 100), (0, -100),
                   (100, 100), (100, -100), (-100, 100), (-100, -100)):
        h, nz2, _ = trace(w, x + dx, y + dy, Z_START, Z_END)
        if not h or nz2 is None or nz2 < 0.9:
            d["why"] = "neighbour(%d,%d)-bad" % (dx, dy)
            return False, d
        worst = max(worst, abs(nz2 - fz))
    d["neighbour_worst"] = round(worst, 1)
    if worst > 30.0:
        d["why"] = "not-flat(%.1f)" % worst
        return False, d
    h2, _, _ = trace(w, x, y, fz + 200.0, fz + 2.0)
    d["headroom_clear"] = (not h2)
    if h2:
        d["why"] = "no-headroom"
        return False, d
    return True, d


def census():
    counts = {}
    for a in actors():
        try:
            cn = a.get_class().get_name()
        except Exception:
            cn = "?"
        counts[cn] = counts.get(cn, 0) + 1
    ps = []
    for a in starts():
        l = a.get_actor_location()
        ps.append({"name": a.get_name(),
                   "loc": [round(l.x, 1), round(l.y, 1), round(l.z, 1)]})
    return {"PlayerStart": [p["name"] for p in ps],
            "NavMeshBoundsVolume": counts.get("NavMeshBoundsVolume", 0),
            "RecastNavMesh": counts.get("RecastNavMesh", 0),
            "BP_Threat_C": counts.get("BP_Threat_C", 0),
            "StaticMeshActor": counts.get("StaticMeshActor", 0),
            "PointLight": counts.get("PointLight", 0),
            "total": len(actors())}


def discover_save_api():
    """Stop guessing the save route: enumerate what actually exists."""
    found = {}
    try:
        found["EditorLoadingAndSavingUtils"] = sorted(
            x for x in dir(unreal.EditorLoadingAndSavingUtils)
            if "save" in x.lower() or "load" in x.lower())
    except Exception as e:
        found["EditorLoadingAndSavingUtils"] = "ERR " + str(e)[:100]
    try:
        found["EditorLevelUtils"] = sorted(
            x for x in dir(unreal.EditorLevelUtils) if not x.startswith("_"))
    except Exception as e:
        found["EditorLevelUtils"] = "ERR " + str(e)[:100]
    try:
        sub = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
        found["EditorAssetSubsystem"] = sorted(
            x for x in dir(sub) if "save" in x.lower())
    except Exception as e:
        found["EditorAssetSubsystem"] = "ERR " + str(e)[:100]
    try:
        found["EditorAssetLibrary"] = sorted(
            x for x in dir(unreal.EditorAssetLibrary)
            if "save" in x.lower()) if hasattr(unreal, "EditorAssetLibrary") \
            else "absent"
    except Exception as e:
        found["EditorAssetLibrary"] = "ERR " + str(e)[:100]
    R["save_api"] = found
    L("save api discovery: " + json.dumps(found, default=str)[:900])
    return found


def try_save(pkg):
    """Attempt every plausible route; return (ok, route)."""
    short = pkg.rsplit("/", 1)[-1]
    attempts = []
    try:
        sub = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
        attempts.append(("EditorAssetSubsystem.save_asset",
                         lambda: sub.save_asset(pkg)))
        attempts.append(("EditorAssetSubsystem.save_asset_objpath",
                         lambda: sub.save_asset(pkg + "." + short)))
    except Exception as e:
        L("asset subsystem unavailable: " + str(e)[:120])
    try:
        attempts.append(("EditorLevelUtils.save_level",
                         lambda: unreal.EditorLevelUtils.save_level(pkg)))
    except Exception as e:
        L("EditorLevelUtils.save_level unavailable: " + str(e)[:120])
    if hasattr(unreal, "EditorAssetLibrary"):
        attempts.append(("EditorAssetLibrary.save_asset",
                         lambda: unreal.EditorAssetLibrary.save_asset(pkg, False)))
    for name, fn in attempts:
        try:
            res = fn()
            L("save via %s(%s) -> %s" % (name, pkg, res))
            if res:
                return True, name
        except Exception as e:
            L("save via %s RAISED %s" % (name, str(e)[:150]))
    return False, None


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    discover_save_api()

    for mp in MAPS:
        e = {"package": mp}
        R["maps"][mp] = e
        try:
            les.load_level(mp)
            w = world()
            e["editor_world_name"] = w.get_name() if w else None
            e["map_name_assert"] = unreal.GameplayStatics.get_current_level_name(w, True)
            L("=== %s editor_world=%s map=%s" % (mp, e["editor_world_name"],
                                                 e["map_name_assert"]))
            if not e["editor_world_name"] or mp.rsplit("/", 1)[-1] not in e["editor_world_name"]:
                e["error"] = "WRONG MAP after load_level (map=%s)" % e["map_name_assert"]
                L("REFUSING: " + e["error"])
                continue
        except Exception as ex:
            e["error"] = "load: " + str(ex)[:200]
            continue

        try:
            e["census_before"] = census()
            L("%s census_before=%s" % (mp, json.dumps(e["census_before"], default=str)))

            want = PLACE.get(mp)
            if want is None:
                # Home: choose from its own geometry.
                hist = {}
                good = []
                for x in range(0, 1401, 100):
                    for y in range(0, 1201, 100):
                        ok, d = probe(w, x, y)
                        hist[d.get("why", "ACCEPTED")] = \
                            hist.get(d.get("why", "ACCEPTED"), 0) + 1
                        if ok:
                            good.append(d)
                e["home_probe_histogram"] = hist
                e["home_accepted"] = len(good)
                L("%s probe histogram=%s accepted=%d" % (mp, json.dumps(hist), len(good)))
                if good:
                    good.sort(key=lambda c: (c["x"] ** 2 + c["y"] ** 2))
                    g = good[0]
                    want = (float(g["x"]), float(g["y"]), g["floor_z"] + 90.0)
                    e["home_chose"] = want
                else:
                    e["error"] = "Home: no point passed; nothing placed"

            if want is not None:
                # idempotent: drop any previous PlayerStart_1 first
                for a in starts():
                    if a.get_name().endswith("PlayerStart_1"):
                        unreal.EditorActorSubsystem().destroy_actor(a)
                v = unreal.Vector(want[0], want[1], want[2])
                sp = unreal.EditorActorSubsystem().spawn_actor_from_class(
                    unreal.PlayerStart, v, unreal.Rotator(0, 0, 0))
                if sp is None:
                    e["error"] = "spawn returned None"
                else:
                    try:
                        sp.set_actor_label("PlayerStart_1")
                    except Exception:
                        pass
                    l = sp.get_actor_location()
                    e["placed_location"] = [round(l.x, 1), round(l.y, 1),
                                            round(l.z, 1)]
                    L("PLACED %s at (%.0f, %.0f, %.0f)"
                      % (sp.get_name(), l.x, l.y, l.z))
        except Exception as ex:
            import traceback
            e["error"] = "place: " + str(ex)[:200]
            L("place EXC:\n" + traceback.format_exc()[-600:])

        try:
            e["census_after"] = census()
            L("%s census_after=%s" % (mp, json.dumps(e["census_after"], default=str)))
        except Exception as ex:
            e["census_after_error"] = str(ex)[:150]

        ok, route = try_save(mp)
        e["saved"] = ok
        e["saved_via"] = route

    try:
        les.load_level("/Game/GrandpaNight/Maps/L_ParkNight")
        w = world()
        L("restored editor world=%s (NOT saved)" % (w.get_name() if w else None))
    except Exception as ex:
        L("restore failed: " + str(ex)[:150])

    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
        L("report -> " + REPORT)
    except Exception as ex:
        L("report write failed: " + str(ex)[:150])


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