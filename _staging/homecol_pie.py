"""
homecol_pie.py -- verify the saved PlayerStart from a fresh load, delete the
probe assets I created, and run a real night in PIE.

WHY THIS SCRIPT IS SHAPED DIFFERENTLY
  The previous run saved the level successfully (L_HomeDawn.umap 145245 ->
  195999 B, so the PlayerStart change is ON DISK) and then crashed with
  EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects and packages".
  That is a world-teardown leak assertion and it was provoked by repeatedly
  swapping worlds INSIDE a slate post-tick callback (PARK -> HOME -> PARK ->
  HOME). So: this script loads L_HomeDawn EXACTLY ONCE, right after boot, and
  never swaps again. Because the editor boots cold (EditorStartupMap is the
  park) and Home is loaded from disk here, reading PlayerStart_0 back in this
  session IS the from-disk verification -- no second swap needed.

  Nothing about the collision diagnosis is revisited here. It is settled:
  Home projects 418/441 grid points onto a navmesh with a park control of
  441/441, so Home has walkable collision and the inherited "no floor" figure
  was an artifact of a caller that passed query_extent=(0,0,0).

WHAT THIS RUN DELIVERS
  1. PlayerStart_0 as read back FROM DISK.
  2. The 19 probe assets deleted (they were created by me this session for the
     fresh-name collision test; the project had 19 Home meshes before and must
     have 19 after).
  3. A real night: gn.night.autoplay is issued, the PIE world is polled, and the
     GNCharacter pawn is recorded at non-zero coordinates. The brief's bar is
     a real pawn in the world -- `player=GNCharacter_0` at non-zero coords --
     and that is what is reported or its absence.

STILL UNVERIFIED, carried forward honestly: a line_trace impact_normal.z and a
true island/adjacency count. find_path_to_location_synchronously links 0 of 840
grid-adjacent pairs in the PARK here, where the documented value is 840/840, so
any island number computed here would be an artifact and is not reported.
"""

import json
import traceback
import unreal

HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
PROBE_DIR = "/Game/Art/Home/_COLPROBE"
REPORT = r"E:/GNight/_staging/homecol_pie.json"
EXT = unreal.Vector(300.0, 300.0, 300.0)
NIGHT_LIMIT_S = 420.0
SAMPLE_EVERY = 5.0

S = {"phase": 0, "t": 0.0, "R": {}, "samples": []}


def out(m):
    unreal.log("[HCPIE] " + str(m))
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


def phase_load():
    unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem).load_level(HOME)
    out("loaded %s ONCE -- no further world swaps this session"
        % ew().get_name())
    S["phase"] = 1
    S["t"] = 0.0


def phase_verify():
    w = ew()
    if not w or "HomeDawn" not in w.get_name():
        S["R"]["fatal"] = "wrong map %s" % (w.get_name() if w else None)
        S["phase"] = 9
        return
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(ea.get_all_level_actors())
    kinds = {}
    for a in actors:
        cn = a.get_class().get_name()
        kinds[cn] = kinds.get(cn, 0) + 1
    S["R"]["actor_classes"] = kinds
    out("actor classes: %s" % json.dumps(kinds))

    ps = [{"name": a.get_name(), "label": str(a.get_actor_label()),
           "loc": [round(a.get_actor_location().x, 1),
                   round(a.get_actor_location().y, 1),
                   round(a.get_actor_location().z, 1)]}
          for a in actors if isinstance(a, unreal.PlayerStart)]
    S["R"]["playerstart_from_disk"] = ps
    out("PlayerStart FROM DISK: %s" % json.dumps(ps))
    if ps:
        loc = ps[0]["loc"]
        fl = proj(w, loc[0], loc[1], 0.0)
        S["R"]["playerstart_floor_under_it"] = fl
        out("navmesh floor under the start (700,400): %s" % json.dumps(fl))

    prot = {}
    for a in actors:
        n = a.get_name()
        if n in ("NavMeshBoundsVolume_0", "RecastNavMesh-Default",
                 "BP_Threat_C_0"):
            prot[n] = prot.get(n, 0) + 1
        if isinstance(a, unreal.StaticMeshActor):
            prot["static_mesh_actors"] = prot.get("static_mesh_actors", 0) + 1
    S["R"]["protected"] = prot
    out("protected: %s" % json.dumps(prot))

    # delete the probe assets I created
    deleted = []
    try:
        for a in unreal.EditorAssetLibrary.list_assets(PROBE_DIR, True):
            d = a if isinstance(a, dict) else {"package_name": str(a)}
            p = d.get("package_name")
            if not p:
                continue
            try:
                r = unreal.EditorAssetLibrary.delete_asset(str(p))
            except Exception as e:
                r = "ERR %s" % type(e).__name__
            deleted.append({"path": str(p), "result": str(r)})
    except Exception as e:
        out("list_assets raised %s" % e)
    try:
        unreal.EditorAssetLibrary.delete_directory(PROBE_DIR)
    except Exception as e:
        out("delete_directory raised %s" % e)
    S["R"]["probe_deleted"] = deleted
    out("deleted %d probe assets" % len(deleted))
    try:
        unreal.EditorAssetLibrary.save_directory(PROBE_DIR, only_if_is_dirty=False)
    except Exception:
        pass
    S["phase"] = 2
    S["t"] = 0.0


def phase_pie_start():
    out("issuing gn.night.autoplay")
    try:
        unreal.SystemLibrary.execute_console_command(ew(),
                                                     "gn.night.autoplay")
    except Exception as e:
        out("console raised %s" % e)
        S["R"]["verdict"] = "autoplay command failed"
        S["phase"] = 9
        return
    S["t"] = 0.0
    S["phase"] = 3


def phase_pie():
    g = gw()
    if g is None:
        if S["t"] > 240.0:
            out("no PIE world after 240 s")
            S["R"]["verdict"] = "no PIE world"
            S["phase"] = 9
        return
    if S["R"].get("pie_world") is None:
        S["R"]["pie_world"] = g.get_name()
        out("PIE world: %s" % g.get_name())
        flush()
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    pawns = []
    for a in ea.get_all_level_actors():
        if "GNCharacter" in a.get_name():
            v = a.get_actor_location()
            pawns.append({"name": a.get_name(),
                          "loc": [round(v.x, 1), round(v.y, 1),
                                  round(v.z, 1)]})
    if pawns and S["t"] > S.get("next_sample", 0.0):
        S["next_sample"] = S["t"] + SAMPLE_EVERY
        S["samples"].append({"t": round(S["t"], 1), "pawns": pawns})
        if len(S["samples"]) == 1:
            S["R"]["pawn_first_seen"] = pawns
            out("FIRST PAWN: %s" % json.dumps(pawns))
            flush()
    if S["t"] > NIGHT_LIMIT_S:
        out("night window %.0f s elapsed; ending measurement" % NIGHT_LIMIT_S)
        S["phase"] = 9


def on_tick(delta):
    S["t"] += delta
    ph = S["phase"]
    try:
        if ph == 0:
            if S["t"] < 5.0:
                return False
            phase_load()
            return False
        if ph == 1:
            if S["t"] < 25.0 or not ready(ew()):
                if S["t"] > 420.0:
                    out("bake did not settle")
                return False
            S["t"] = 0.0
            phase_verify()
            return False
        if ph == 2:
            if S["t"] < 3.0:
                return False
            S["t"] = 0.0
            phase_pie_start()
            return False
        if ph == 3:
            phase_pie()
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
