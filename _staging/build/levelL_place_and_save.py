"""
levelL_place_and_save.py - place a valid PlayerStart in L_TowerNight and
L_HomeDawn, then SAVE both levels. Run once per session via -ExecutePythonScript.

WHY THIS ROUTE
  The MCP programmatic sandbox cannot import `unreal` and has no level-save
  tool (measured: SceneTools.save_actor returns
  "'PlayerStart_1' is not an external actor asset and cannot be saved
  individually. Save the level instead." - and no save_level tool exists in any
  of the 40 toolsets). Full Python has
  unreal.EditorLoadingAndSavingUtils.save_level, so persistence goes through
  here.

WHY THE PLACEMENT RULE IS EXPLICIT
  The project's own failure mode is a start placed under geometry: a previous
  attempt put Grandpa under geometry with walkable=0, floor_normal_z=-0.68, and
  the resulting 'both-on-navmesh-but-no-path' lines were GEOMETRY, not island
  disconnection. A point is accepted only if ALL of these hold:
     1. a downward trace HITS something (there is a floor at all);
     2. hit normal.z > 0.9 (UPWARD facing -> a floor, not a ceiling);
     3. all 8 neighbours at +/-100 cm are within 30 cm of the same height
        (flat pad -> not inside a prop, not on a step);
     4. a downward trace starting 200 cm ABOVE the floor hits nothing
        (headroom -> not under a deck).
  Points failing any test are rejected and reported, never placed.

Z LIFT: an APlayerStart's root capsule is centred on the actor location, so a
start authored exactly at floor height buries its lower half in the slab. The
start is written at floor_z + 90, which puts the capsule (r40 / h88) spanning
floor_z+2 .. floor_z+178.

The PARK IS NEVER SAVED. Config/DefaultEngine.ini:3 pins EditorStartupMap to
L_ParkNight, so the editor boots the park; every save below is an explicit
save_level of an explicitly named map.
"""

import unreal
import json
import os

REPORT = r"E:/GNight/_staging/levelL_place_report.json"
MAPS = [
    "/Game/GrandpaNight/Maps/L_TowerNight",
    "/Game/GrandpaNight/Maps/L_HomeDawn",
]

VIS = unreal.TraceTypeQuery.TRACE_TYPE_QUERY1  # Visibility
Z_LIFT = 90.0
NEIGHBOUR_R = 100.0
FLAT_TOL = 30.0
NORMAL_Z_MIN = 0.9
HEADROOM = 200.0
TRACE_START_Z = 4000.0
TRACE_END_Z = -600.0

R = {"maps": {}, "notes": []}


def L(m):
    unreal.log("[LEVELS] " + str(m))
    R["notes"].append(str(m))


def editor_world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def all_actors():
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return sub.get_all_level_actors()


def actors_named(clazz):
    out = []
    for a in all_actors():
        try:
            if isinstance(a, clazz):
                out.append(a)
        except Exception:
            pass
    return out


def trace(world, x, y, start_z, end_z):
    """-> (hit, z, normal_z) with z = world height of the hit surface."""
    s = unreal.Vector(x, y, start_z)
    e = unreal.Vector(x, y, end_z)
    res = unreal.SystemLibrary.line_trace_single(
        world, s, e, VIS, True, [], unreal.DrawDebugTrace.NONE, True)
    # 5.8 returns a BARE HitResult (measured:
    # "TypeError: cannot unpack non-iterable HitResult object"). Older builds
    # returned (bool, HitResult). Accept both, and read blocking_hit rather
    # than truthiness of the struct.
    if isinstance(res, tuple) or isinstance(res, list):
        hit = bool(res[0])
        hr = res[1]
    else:
        hr = res
        hit = bool(hr.blocking_hit) if hasattr(hr, "blocking_hit") else False
    if not hit:
        return False, None, None
    try:
        return True, round(hr.location.z, 1), round(hr.impact_normal.z, 4)
    except Exception:
        return True, None, None


def evaluate(world, x, y):
    """Full acceptance test for one candidate point. -> (ok, dict)."""
    ok, fz, nz = trace(world, x, y, TRACE_START_Z, TRACE_END_Z)
    info = {"x": x, "y": y, "floor_hit": ok, "floor_z": fz, "normal_z": nz,
            "reject": []}
    if not ok:
        info["reject"].append("no-floor")
        return False, info
    if nz is None or nz < NORMAL_Z_MIN:
        info["reject"].append("not-upward-facing(normal_z=%.3f)" % (nz if nz is not None else -99))
        return False, info

    # flatness: 8 neighbours
    worst = 0.0
    for dx, dy in ((NEIGHBOUR_R, 0), (-NEIGHBOUR_R, 0), (0, NEIGHBOUR_R),
                   (0, -NEIGHBOUR_R), (NEIGHBOUR_R, NEIGHBOUR_R),
                   (NEIGHBOUR_R, -NEIGHBOUR_R), (-NEIGHBOUR_R, NEIGHBOUR_R),
                   (-NEIGHBOUR_R, -NEIGHBOUR_R)):
        h, nz2, _ = trace(world, x + dx, y + dy, TRACE_START_Z, TRACE_END_Z)
        if not h or nz2 is None or nz2 < NORMAL_Z_MIN:
            info["reject"].append("neighbour(%d,%d) no-floor/upward" % (dx, dy))
            return False, info
        worst = max(worst, abs(nz2 - fz))
    info["neighbour_worst_delta"] = round(worst, 1)
    if worst > FLAT_TOL:
        info["reject"].append("not-flat(worst=%.1f)" % worst)
        return False, info

    # headroom: nothing between floor and floor+200
    h2, _, _ = trace(world, x, y, fz + HEADROOM, fz + 2.0)
    info["headroom_clear"] = (not h2)
    if h2:
        info["reject"].append("no-headroom(ceiling within %dcm)" % HEADROOM)
        return False, info

    info["reject"] = []
    return True, info


def scan(world):
    """Grid the level, collect accepted points, return (best, all_checked)."""
    checked = []
    accepted = []
    for x in range(-1600, 1601, 200):
        for y in range(-1600, 1601, 200):
            ok, info = evaluate(world, x, y)
            checked.append(info)
            if ok:
                accepted.append(info)
    L("scan: %d points checked, %d accepted" % (len(checked), len(accepted)))
    return accepted, checked


def save_level(package_path):
    """save_level wants a package object path in 5.x; try both spellings."""
    for cand in (package_path + "." + package_path.rsplit("/", 1)[-1],
                 package_path):
        try:
            res = unreal.EditorLoadingAndSavingUtils.save_level(cand, False)
            L("save_level(%s) -> %s" % (cand, res))
            if res:
                return True, cand
        except Exception as e:
            L("save_level(%s) RAISED %s" % (cand, str(e)[:160]))
    return False, None


def census(map_path):
    """Actor census of the CURRENTLY loaded level."""
    w = editor_world()
    counts = {}
    for a in all_actors():
        try:
            cn = a.get_class().get_name()
        except Exception:
            cn = "?"
        counts[cn] = counts.get(cn, 0) + 1
    ps = []
    for a in actors_named(unreal.PlayerStart):
        loc = a.get_actor_location()
        ps.append({"name": a.get_name(),
                   "loc": [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]})
    key = {"PlayerStart": [p["name"] for p in ps],
           "NavMeshBoundsVolume": counts.get("NavMeshBoundsVolume", 0),
           "RecastNavMesh": counts.get("RecastNavMesh", 0),
           "ANavData": counts.get("NavData", 0) + counts.get("AbstractNavData", 0),
           "Threat": counts.get("BP_Threat_C", 0) + counts.get("GNThreat", 0),
           "StaticMeshActor": counts.get("StaticMeshActor", 0),
           "total": len(all_actors())}
    return w, ps, key


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    for mp in MAPS:
        entry = {"package": mp}
        try:
            les.load_level(mp)
        except Exception as e:
            entry["error"] = "load_level: " + str(e)[:200]
            R["maps"][mp] = entry
            continue

        w = editor_world()
        # THE assertion this whole lane exists for. UWorld has no
        # get_map_name() in Python (AttributeError, measured) - this is
        # UGameplayStatics::GetCurrentLevelName, the same engine function the
        # brief's GetWorld().GetMapName() requirement is guarding.
        entry["editor_world_name"] = w.get_name() if w else None
        try:
            entry["map_name_assert"] = unreal.GameplayStatics.get_current_level_name(w, True)
        except Exception as e:
            entry["map_name_assert"] = "ERR " + str(e)[:120]
        L("=== %s editor_world=%s map=%s" % (mp, entry["editor_world_name"],
                                             entry["map_name_assert"]))
        if not entry["editor_world_name"] or mp.rsplit("/", 1)[-1] not in entry["editor_world_name"]:
            entry["error"] = "WRONG MAP after load_level"
            R["maps"][mp] = entry
            continue

        _, ps_before, key = census(mp)
        entry["census_before"] = key
        entry["playerstarts_before"] = ps_before
        L("%s census_before=%s" % (mp, json.dumps(key)))

        # ---- decide whether a start must be added ----
        # L_TowerNight: PlayerStart_0 exists but the GameMode REJECTS it -
        # measured this session: 'FindPlayerStart: PATHS NOT DEFINED or NO
        # PLAYERSTART with positive rating' + "SpawnDefaultPawnAtTransform:
        # Couldn't spawn Pawn of type GNCharacter" in runM_levels.log, while
        # L_FactoryNight's PlayerStart_1 spawned fine. So an EXISTING
        # PlayerStart is not sufficient evidence; the test is behavioural.
        # An EXISTING PlayerStart is not sufficient evidence: L_TowerNight HAS
        # PlayerStart_0 and the GameMode still rejected it (see above). The only
        # test that counts is behavioural - does a pawn spawn in PIE - so a
        # measured safe point is always added here.
        need = True
        entry["will_place"] = need

        if need:
            accepted, checked = scan(w)
            entry["scan_accepted_count"] = len(accepted)
            entry["scan_rejected_sample"] = [
                c for c in checked if c["reject"]][:6]
            if accepted:
                # deterministic pick: closest to the level origin among
                # accepted points, so the choice is reproducible.
                accepted.sort(key=lambda c: (c["x"] ** 2 + c["y"] ** 2))
                best = accepted[0]
                entry["placed_at_xy_floorz"] = [best["x"], best["y"], best["floor_z"]]
                z = best["floor_z"] + Z_LIFT
                entry["placed_location"] = [best["x"], best["y"], z]
                # remove any previous PlayerStart_1 so this is idempotent
                for a in actors_named(unreal.PlayerStart):
                    if a.get_name().endswith("PlayerStart_1"):
                        unreal.EditorActorSubsystem().destroy_actor(a)
                # EditorLevelLibrary was REMOVED in 5.8 (measured:
                # pie_driver.py:5 "v1 died on EditorLevelLibrary.
                # get_all_level_names (removed in 5.8)"). Use the subsystem,
                # with a name->object-path fallback chain.
                spawned = None
                try:
                    spawned = unreal.EditorActorSubsystem().spawn_actor_from_class(
                        unreal.PlayerStart,
                        unreal.Vector(best["x"], best["y"], z),
                        unreal.Rotator(0, 0, 0))
                except Exception as e:
                    entry["spawn_error"] = str(e)[:200]
                if spawned is None:
                    entry["error"] = "spawn_actor_from_class returned None"
                else:
                    try:
                        spawned.set_actor_label("PlayerStart_1")
                    except Exception:
                        pass
                    loc = spawned.get_actor_location()
                    entry["placed_actual"] = [round(loc.x, 1), round(loc.y, 1),
                                               round(loc.z, 1)]
                    L("PLACED %s at (%.0f, %.0f, %.0f) floor_z=%.1f"
                      % (spawned.get_name(), loc.x, loc.y, loc.z, best["floor_z"]))
            else:
                entry["error"] = ("no grid point passed the acceptance test; "
                                  "NOTHING WAS PLACED (see scan_rejected_sample)")
                L("NO SAFE POINT for %s - nothing placed" % mp)

        _, ps_after, key2 = census(mp)
        entry["census_after"] = key2
        entry["playerstarts_after"] = ps_after
        L("%s playerstarts_after=%s" % (mp, json.dumps(ps_after)))

        ok, used = save_level(mp)
        entry["saved"] = ok
        entry["saved_as"] = used
        R["maps"][mp] = entry

    # restore the park as the open level, never saved
    try:
        les.load_level("/Game/GrandpaNight/Maps/L_ParkNight")
        w = editor_world()
        L("restored editor world=%s" % (w.get_name() if w else None))
    except Exception as e:
        L("restore failed: " + str(e)[:150])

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