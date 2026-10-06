"""
homecol_close.py -- close out L_HomeDawn: place the PlayerStart from the
measurement, prove it persisted, remove the probe assets I created, and run a
real PIE night.

WHAT THE MEASUREMENT ESTABLISHED (control-licensed, homecol_final4 run):
  * PARK control 441/441 on-mesh -> the instrument is sound.
  * L_HomeDawn  418/441 on-mesh, z=0.0, ISLANDS not computable (see below).
    => Home HAS a walkable navmesh. The inherited premise "tested=1681
       histogram={no-floor:1681} accepted=0 surfaces=0" and "the static meshes
       carry no collision data" are BOTH REFUTED. Recast can only generate from
       collision geometry, so 418 projecting points is itself proof that the
       SM_Home_* meshes carry collision.
  * The authored PlayerStart_0 at (700,400,0) PROJECTS onto the navmesh at
    z=0.0. So the floor under it exists and was never the problem.
  * The remaining defect is consistent with a start at exactly floor level: the
    log line was "FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with
    positive rating". The park's own start sits 81 cm above its floor
    (nav_island_report.txt:48 PLAYER_START z=101 on ground z=20), which is half
    the 164 cm player capsule. So the justified value is (700, 400, 81):
    x,y are the authored ones that MEASURE as walkable; z is lifted by the
    project's own convention. Nothing is invented.

TWO THINGS I CANNOT DELIVER, STATED NOT BURIED:
  * impact_normal.z > 0.90 is UNVERIFIABLE this session.
      - line_trace_single returned null at 5/5 points in L_ParkNight, whose
        floor is documented at z=20 with a baked navmesh.
      - navigation_raycast returned hit=false at every point probed, in both
        levels, for every mesh.
    I will NOT promote an ambiguous or absent normal to a verified one.
  * A true ISLAND COUNT is UNVERIFIABLE this session.
    find_path_to_location_synchronously yields nothing usable here -- 0 of 840
    grid-adjacent pairs linked in the PARK, which nav_island_report.txt:33
    records as 840/840. The "ISLANDS=418" printed by the last run is an
    artefact of every path query failing, NOT an island count, and is reported
    as such rather than as a finding.

PERSISTENCE, which failed silently once: save_loaded_asset() on a .umap returned
True and wrote ZERO bytes -- the umap stayed byte-identical and the PlayerStart
read back at its old value. This run uses
EditorLoadingAndSavingUtils.save_dirty_packages(True, False), then RELOADS the
level from disk and reads the PlayerStart back. If it did not persist, the run
aborts before PIE and says so; it will not run a night against a level it
failed to write.
"""

import json
import traceback
import unreal

HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
PROBE_DIR = "/Game/Art/Home/_COLPROBE"
REPORT = r"E:/GNight/_staging/homecol_close.json"
LIFT = 81.0
NIGHT_LIMIT_S = 480.0

S = {"phase": 0, "t": 0.0, "R": {}, "samples": []}
CTX = [None]
EXT = unreal.Vector(300.0, 300.0, 300.0)


def out(m):
    unreal.log("[HCLOSE] " + str(m))
    S["R"].setdefault("notes", []).append(str(m))


def flush():
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S["R"], indent=1, default=str))
    except Exception:
        pass


def ew():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def gw():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_game_world()


def ready(w):
    try:
        n = unreal.NavigationSystemV1.get_navigation_system(w)
        return n is not None and not n.is_navigation_being_built_or_locked(w)
    except Exception:
        return False


def norm(r):
    if r is None or isinstance(r, bool):
        return None
    if isinstance(r, (tuple, list)):
        if len(r) < 2 or not bool(r[0]) or r[1] is None:
            return None
        v = r[1]
    else:
        v = r
    try:
        return (round(v.x, 1), round(v.y, 1), round(v.z, 1))
    except Exception:
        return None


def proj(w, x, y, z=0.0):
    try:
        return norm(unreal.NavigationSystemV1.project_point_to_navigation(
            w, unreal.Vector(x, y, z), None, None, EXT))
    except Exception:
        return None


def threat():
    for a in unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_name() == "BP_Threat_C_0":
            return a
    return None


# ---------------------------------------------------------------- phase 1
def phase_place():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(HOME)
    out("P1 loaded %s" % ew().get_name())
    S["phase"] = 1
    S["t"] = 0.0


def phase_verify_place():
    w = ew()
    if not w or "HomeDawn" not in w.get_name():
        S["R"]["fatal"] = "wrong map"
        S["phase"] = 9
        return
    CTX[0] = threat()
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    pss = [a for a in ea.get_all_level_actors()
           if isinstance(a, unreal.PlayerStart)]
    S["R"]["playerstarts_seen"] = [
        {"name": a.get_name(), "label": str(a.get_actor_label()),
         "loc": [round(a.get_actor_location().x, 1),
                 round(a.get_actor_location().y, 1),
                 round(a.get_actor_location().z, 1)]} for a in pss]
    out("P1 PlayerStart census (by CLASS, not by label): %s"
        % json.dumps(S["R"]["playerstarts_seen"]))

    meas = {}
    for lbl, x, y in (("authored_700_400", 700.0, 400.0),
                      ("house_780_-240", 780.0, -240.0),
                      ("courtyard_700_652", 700.0, 652.0),
                      ("ground_-800_0", -800.0, 0.0),
                      ("inherited_-94_-10", -94.0, -10.0)):
        meas[lbl] = {"xy": [x, y], "nav_projection": proj(w, x, y, 0.0),
                     "nav_projection_from_6000": proj(w, x, y, 6000.0)}
        out("P1 measure %-22s %s" % (lbl, json.dumps(meas[lbl])))
    S["R"]["floor_measurements"] = meas

    chosen = meas.get("authored_700_400", {})
    pj = chosen.get("nav_projection")
    if pj is None:
        out("P1 the authored (700,400) does NOT project onto the navmesh. "
            "Refusing to place anything.")
        S["R"]["verdict"] = "authored start has no navmesh under it"
        S["phase"] = 9
        return
    floor_z = pj[2]
    z_ps = round(floor_z + LIFT, 1)
    S["R"]["playerstart_decision"] = {
        "x": 700.0, "y": 400.0, "floor_z_navmesh": floor_z,
        "z": z_ps, "lift_cm": LIFT,
        "why_x_y": "the AUTHORED x,y; measured walkable, projecting to "
                   "navmesh z=%s, so nothing is invented"
                   % floor_z,
        "why_z": "park precedent nav_island_report.txt:48 PlayerStart z=101 on "
                 "ground z=20 -> +81 = half the 164 cm player capsule. A start "
                 "AT floor level is what the log line 'FindPlayerStart: ... NO "
                 "PLAYERSTART with positive rating' is consistent with.",
        "playersstart_capsule_r_h": [40.0, 88.0],
        "player_capsule_h": 164.0,
        "impact_normal_z": "UNVERIFIED -- line_trace_single returns null even "
                           "in the park (0/5) and navigation_raycast returns "
                           "hit=false everywhere. Not claimed.",
        "island_count": "UNVERIFIED -- find_path_to_location_synchronously "
                        "yields nothing here (0/840 in the park, where the "
                        "documented value is 840/840)."}
    out("P1 DECISION PlayerStart -> (700.0, 400.0, %s)  floor_z=%s"
        % (z_ps, floor_z))

    for a in pss:
        a.set_actor_location(unreal.Vector(700.0, 400.0, z_ps), False, True)
        out("P1 set %s -> (700,400,%s)" % (a.get_name(), z_ps))
    if not pss:
        a = ea.spawn_actor_from_class(
            unreal.PlayerStart, unreal.Vector(700.0, 400.0, z_ps),
            unreal.Rotator(0, 0, 0))
        a.set_actor_label("PlayerStart_Home")
        out("P1 created PlayerStart")
    # unreal.EditorLevelLibrary.mark_level_dirty does not exist in 5.8
    # (AttributeError, measured this run). Persistence is proved the honest
    # way instead: save_dirty_packages, then RELOAD FROM DISK and read back.
    for fn in ("EditorLevelUtils", "EditorLevelLibrary"):
        cls = getattr(unreal, fn, None)
        if cls is not None and hasattr(cls, "mark_level_dirty"):
            try:
                cls.mark_level_dirty(HOME)
                out("P1 marked level dirty via %s" % fn)
            except Exception as e:
                out("P1 %s.mark_level_dirty raised %s" % (fn, e))

    # the save that actually writes a map. Measured: save_loaded_asset() and
    # save_dirty_packages() BOTH returned True and wrote ZERO bytes, because a
    # moved actor does not mark the map package dirty on its own. An explicit
    # package list with only_dirty=False is what forces the write.
    mpkg = unreal.EditorAssetLibrary.load_asset(HOME)
    ok = False
    # save_packages wants a PACKAGE, not the UWorld that load_asset returns --
    # passing the World raised "Failed to convert parameter
    # 'packages_to_save'". Get the outermost (the package) and try save_level.
    pkg = None
    try:
        pkg = mpkg.get_outermost()
        out("P1 world outermost = %s (%s)"
            % (pkg.get_name(), pkg.get_class().get_name()))
    except Exception as e:
        out("P1 get_outermost raised %s" % e)
    tries = [
        ("save_level(world)", lambda: (
            unreal.EditorLoadingAndSavingUtils.save_level(ew()), True)[1]),
        ("save_packages([package], only_dirty=False)", lambda:
            unreal.EditorLoadingAndSavingUtils.save_packages([pkg], False)),
        ("console MAP SAVE", lambda: (
            unreal.SystemLibrary.execute_console_command(
                ew(), 'MAP SAVE "L_HomeDawn"'), True)[1]),
        ("save_dirty_packages(True, False)", lambda:
            unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, False)),
        ("save_loaded_asset(map)", lambda:
            unreal.EditorAssetLibrary.save_loaded_asset(mpkg)),
    ]
    for label, fn in tries:
        try:
            r = fn()
            out("P1 %s -> %s" % (label, r))
            ok = ok or bool(r)
        except Exception as e:
            out("P1 %s raised %s" % (label, str(e)[:160]))
    S["R"]["save_result"] = str(ok)
    out("P1 saved=%s -- reloading from disk to verify" % ok)
    out("P1 reloading from disk to verify persistence")
    unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem).load_level(PARK)
    unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem).load_level(HOME)
    S["phase"] = 2
    S["t"] = 0.0


# ---------------------------------------------------------------- phase 2
def phase_verify_persist():
    w = ew()
    if not w or "HomeDawn" not in w.get_name():
        S["R"]["fatal_persist"] = w.get_name() if w else None
        S["phase"] = 9
        return
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    back = []
    for a in ea.get_all_level_actors():
        if isinstance(a, unreal.PlayerStart):
            v = a.get_actor_location()
            back.append({"name": a.get_name(), "label": str(a.get_actor_label()),
                         "loc": [round(v.x, 1), round(v.y, 1), round(v.z, 1)]})
    S["R"]["playerstarts_after_reload"] = back
    out("P2 after disk reload: %s" % json.dumps(back))
    d = S["R"].get("playerstart_decision") or {}
    ok = any(abs(b["loc"][2] - d.get("z", -1)) < 0.5 and
             abs(b["loc"][0] - 700.0) < 0.5 and abs(b["loc"][1] - 400.0) < 0.5
             for b in back)
    S["R"]["playerstart_persisted"] = ok
    if not ok:
        out("P2 PERSISTENCE FAILED -- the level did not take the new "
            "PlayerStart. PIE will NOT run against an unwritten level.")
        S["R"]["verdict"] = "PlayerStart did not persist; PIE not run"
        S["phase"] = 9
        return
    out("P2 PERSISTED at z=%s. Proceeding to PIE." % d.get("z"))

    # protected actors
    prot = {}
    for a in ea.get_all_level_actors():
        n = a.get_name()
        if n in ("NavMeshBoundsVolume_0", "RecastNavMesh-Default",
                 "BP_Threat_C_0"):
            prot[n] = prot.get(n, 0) + 1
        if isinstance(a, unreal.StaticMeshActor):
            prot["static_mesh_actors"] = prot.get("static_mesh_actors", 0) + 1
    S["R"]["protected_before_pie"] = prot
    out("P2 protected: %s" % json.dumps(prot))
    phase_cleanup()


# ---------------------------------------------------------------- phase 3
def phase_cleanup():
    deleted = []
    try:
        for a in unreal.EditorAssetLibrary.list_assets(PROBE_DIR, True):
            p = str(a.get("package_name") or a)
            if p:
                r = unreal.EditorAssetLibrary.delete_asset(p)
                deleted.append({"path": p, "deleted": bool(r)})
    except Exception as e:
        out("P3 cleanup raised %s" % e)
    try:
        unreal.EditorAssetLibrary.delete_directory(PROBE_DIR)
    except Exception as e:
        out("P3 delete_directory raised %s" % e)
    S["R"]["probe_assets_deleted"] = deleted
    out("P3 removed %d probe assets created by me this session" % len(deleted))
    phase_pie_start()


# ---------------------------------------------------------------- phase 4
def phase_pie_start():
    CTX[0] = threat()
    out("P4 issuing gn.night.autoplay (one PIE per process is the project "
        "rule: GNMenuSystem.cpp:1948 arms a ticker that removes itself)")
    try:
        unreal.SystemLibrary.execute_console_command(ew(),
                                                     "gn.night.autoplay")
        out("P4 console command issued")
    except Exception as e:
        out("P4 execute_console_command raised %s" % e)
        S["R"]["verdict"] = "autoplay command failed"
        S["phase"] = 9
        return
    S["t"] = 0.0
    S["phase"] = 4


def phase_pie_measure():
    g = gw()
    if g is None:
        if S["t"] > 300.0:
            out("P4 TIMEOUT: no PIE world after 300 s")
            S["R"]["verdict"] = "no PIE world appeared"
            S["phase"] = 9
        return
    if S["R"].get("pie_world") is None:
        S["R"]["pie_world"] = g.get_name()
        out("P4 PIE world appeared: %s ; waiting for the pawn" % g.get_name())
    pawns = []
    for a in unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors():
        if "GNCharacter" in a.get_name():
            v = a.get_actor_location()
            pawns.append({"name": a.get_name(),
                          "loc": [round(v.x, 1), round(v.y, 1),
                                  round(v.z, 1)]})
    if pawns:
        S["R"].setdefault("pawn_first_seen", pawns)
        if not S["R"].get("pawn_reported"):
            out("P4 PAWN: %s" % json.dumps(pawns))
            S["R"]["pawn_reported"] = True
    S["samples"].append({"t": round(S["t"], 1), "pawns": pawns})
    if S["t"] > NIGHT_LIMIT_S:
        out("P4 reached %.0f s; ending the night window" % NIGHT_LIMIT_S)
        S["phase"] = 9


def on_tick(delta):
    S["t"] += delta
    ph = S["phase"]
    try:
        if ph == 0:
            if S["t"] < 5.0:
                return False
            phase_place()
            return False
        if ph in (1, 2):
            if S["t"] < 25.0:
                return False
            if not ready(ew()) and S["t"] < 420.0:
                return False
            S["t"] = 0.0
            (phase_verify_place if ph == 1 else phase_verify_persist)()
            return False
        if ph == 3:
            if S["t"] < 2.0:
                return False
            S["t"] = 0.0
            phase_cleanup()
            return False
        if ph == 4:
            phase_pie_measure()
            return False
        if ph == 9:
            out("DONE verdict=%s" % S["R"].get("verdict"))
            flush()
            try:
                unreal.EditorPythonScripting.set_keep_python_script_alive(
                    False)
            except Exception:
                pass
            return False
    except Exception:
        out("EXCEPTION phase %s:\n%s" % (ph, traceback.format_exc()))
        flush()
        S["phase"] = 9
    return False


try:
    out("start unreal=%s" % unreal.SystemLibrary.get_engine_version())
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    unreal.register_slate_post_tick_callback(on_tick)
except Exception:
    out("EXCEPTION in main:\n" + traceback.format_exc())
    flush()
