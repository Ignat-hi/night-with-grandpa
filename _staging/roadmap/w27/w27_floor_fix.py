# -*- coding: utf-8 -*-
r"""
w27_floor_fix.py -- flip the Factory floor actor's rotation so its front face points UP.

WHY
---
w27 RHI ablation (ablate_L_FactoryNight_20261217_134413.json, frames w27ablate_*) measured:
  * ctl / hide_all_sm / fog_zero / atmo_ground_green / floor_moved_down / floor_worldgrid
    -> the flat neutral-grey plane persists and is NOT the floor mesh: hiding all 196
    StaticMeshActors leaves it in place (it is the sky atmosphere's planet ground,
    GroundAlbedo 170,170,170, seen THROUGH the floor, which is never drawn);
  * floor_flip (SM_FactoryFloor actor roll -90 -> +90) -> the concrete floor mesh
    RENDERS, lit red, with concrete texture and relief
    (frame frames/w27ablate_L_FactoryNight_floor_flip.png).

The mesh SM_FactoryFloor_v2 is authored Y-up with its front face on +Y
(SM_FactoryFloor.obj local y = _relief(x, y) in -4.48..+1.082; the actor's world
bounds with roll -90 measured z -1.082..+4.48 = -relief, i.e. the plate faced DOWN)
and the material M_Concrete002_Ground is single sided (two_sided False), so from
above the floor was back-face culled.  With roll +90 local +Y maps to world +Z:
face up, relief un-mirrored.

THIS SCRIPT (ONE editor session, -nullrhi, edits + saves)
  1. load L_FactoryNight (EditorStartupMap is L_ParkNight) and assert the map identity
     three independent ways (way1 get_current_level, way2 get_current_level_name,
     way3 world.get_name()/get_path_name()).
  2. find the unique StaticMeshActor whose mesh is SM_FactoryFloor_v2; snapshot
     rotation / location / scale / bounds / slot-0 material.
  3. require the live rotation to be the authored OLD form   (roll -90, pitch 0, yaw 0)
     (or already NEW = roll +90 -- idempotent); any other value is NOT touched.
  4. set actor rotation roll=+90 pitch=0 yaw=0 (keyword Rotator), read back.
  5. save the level via LevelEditorSubsystem.save_current_level() (fallback
     EditorLevelLibrary.save_current_level()).
  6. RELOAD the map and read the actor back: persistence proof in the same process.
     (the RHI re-capture that follows re-loads the map in a fresh process too)

NOTHING ELSE IS MODIFIED.  No other actor is touched; no asset is saved.
OUTPUT  E:\GNight\_staging\roadmap\w27\w27_floor_fix_result.json
        log lines `[w27] W27FLOORFIX ...`, final line `[w27] W27FLOORFIX DONE ok=<0|1> ...`
"""

import json
import os
import re
import sys
import time
import traceback

import unreal

# --------------------------------------------------------------------------- config
FIX_VERSION = "w27-floorfix-1"
HERE_FALLBACK = r"E:\GNight\_staging\roadmap\w27"


def _here():
    try:
        p = os.path.dirname(os.path.abspath(__file__))
        if p:
            return p
    except Exception:
        pass
    return HERE_FALLBACK


HERE = _here()
OUT_JSON = os.path.join(HERE, "w27_floor_fix_result.json")

MAP_SHORT = "L_FactoryNight"
MAP_PATH = "/Game/GrandpaNight/Maps/L_FactoryNight"
FLOOR_MESH = "SM_FactoryFloor_v2"
FLOOR_LABEL = "SM_FactoryFloor"
OLD_ROT = {"roll": -90.0, "pitch": 0.0, "yaw": 0.0}
NEW_ROT = {"roll": 90.0, "pitch": 0.0, "yaw": 0.0}
ROT_EPS_DEG = 0.01
POS_EPS_CM = 0.01

DONE_MARKER = "[w27] W27FLOORFIX DONE"
PREFIX = "[w27] W27FLOORFIX "

R = {
    "fix_version": FIX_VERSION,
    "editor_pid": None,
    "started_utc": None,
    "finished_utc": None,
    "engine_version": None,
    "command_line": None,
    "rhi_mode": None,
    "out_json": OUT_JSON,
    "map_identity": {},
    "map_identity_reload": {},
    "actor": {},
    "before": {},
    "after": {},
    "apply": {},
    "save": {},
    "reload_readback": {},
    "checks": {},
    "errors": [],
    "meta_errors": [],
    "verdict": None,
    "ok": 0,
}

# ------------------------------------------------------------------------- logging


def iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def say(msg):
    line = PREFIX + str(msg)
    try:
        unreal.log(line)
    except Exception:
        pass
    try:
        print(line)
        sys.stdout.flush()
    except Exception:
        pass


def emit_done(ok, extra=""):
    line = "%s ok=%d%s" % (DONE_MARKER, int(ok), (" " + extra) if extra else "")
    try:
        unreal.log(line)
    except Exception:
        pass
    try:
        print(line)
        sys.stdout.flush()
    except Exception:
        pass


def write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True, default=str)
    os.replace(tmp, path)


# ------------------------------------------------------------------------- helpers
_UEDPIE = re.compile(r"^UEDPIE_\d+_")


def short_map(s):
    if not s:
        return None
    t = str(s).replace("\\", "/").rsplit("/", 1)[-1]
    if "." in t:
        t = t.split(".", 1)[0]
    return _UEDPIE.sub("", t)


def vec3(v):
    return {"x": round(float(v.x), 3), "y": round(float(v.y), 3), "z": round(float(v.z), 3)}


def rot3(r):
    return {"roll": round(float(r.roll), 3), "pitch": round(float(r.pitch), 3),
            "yaw": round(float(r.yaw), 3)}


def near_rot(a, b):
    return (abs(float(a["roll"]) - float(b["roll"])) <= ROT_EPS_DEG
            and abs(float(a["pitch"]) - float(b["pitch"])) <= ROT_EPS_DEG
            and abs(float(a["yaw"]) - float(b["yaw"])) <= ROT_EPS_DEG)


def near_vec(a, b):
    return (abs(float(a["x"]) - float(b["x"])) <= POS_EPS_CM
            and abs(float(a["y"]) - float(b["y"])) <= POS_EPS_CM
            and abs(float(a["z"]) - float(b["z"])) <= POS_EPS_CM)


def plain(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    try:
        return str(v)
    except Exception:
        return repr(v)


def editor_world(errs):
    last = None
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        if ues is not None:
            w = ues.get_editor_world()
            if w is not None:
                return w
            last = "get_editor_world returned None"
    except Exception as exc:
        last = "UnrealEditorSubsystem: %s" % exc
    try:
        w = unreal.EditorLevelLibrary.get_editor_world()
        if w is not None:
            return w
        last = (last or "") + "; EditorLevelLibrary returned None"
    except Exception as exc:
        last = (last or "") + "; EditorLevelLibrary: %s" % exc
    errs.append("editor world unavailable: %s" % last)
    return None


def all_level_actors(errs):
    last = None
    try:
        eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        if eas is not None:
            acts = eas.get_all_level_actors()
            if acts is not None:
                return list(acts), "EditorActorSubsystem.get_all_level_actors"
    except Exception as exc:
        last = "EditorActorSubsystem: %s" % exc
    try:
        acts = unreal.EditorLevelLibrary.get_all_level_actors()
        if acts is not None:
            return list(acts), "EditorLevelLibrary.get_all_level_actors"
    except Exception as exc:
        last = (last or "") + "; EditorLevelLibrary: %s" % exc
    errs.append("all_level_actors failed: %s" % last)
    return [], "NONE"


def actor_bounds(actor, tag, errs):
    try:
        res = actor.get_actor_bounds(False)
    except Exception as exc:
        errs.append("%s get_actor_bounds: %s" % (tag, exc))
        return None
    origin = extent = None
    if isinstance(res, (tuple, list)) and len(res) >= 2:
        origin, extent = res[0], res[1]
    else:
        try:
            origin = res.origin
            extent = res.box_extent
        except Exception:
            errs.append("%s get_actor_bounds unexpected shape: %r" % (tag, res))
            return None
    try:
        ox, oy, oz = float(origin.x), float(origin.y), float(origin.z)
        ex, ey, ez = float(extent.x), float(extent.y), float(extent.z)
    except Exception as exc:
        errs.append("%s bounds fields: %s" % (tag, exc))
        return None
    return {
        "origin": {"x": round(ox, 3), "y": round(oy, 3), "z": round(oz, 3)},
        "extent": {"x": round(ex, 3), "y": round(ey, 3), "z": round(ez, 3)},
        "aabb_min": {"x": round(ox - ex, 3), "y": round(oy - ey, 3), "z": round(oz - ez, 3)},
        "aabb_max": {"x": round(ox + ex, 3), "y": round(oy + ey, 3), "z": round(oz + ez, 3)},
        "span_x": round(2.0 * ex, 3),
        "span_y": round(2.0 * ey, 3),
        "span_z": round(2.0 * ez, 3),
    }


def mat_path(m):
    if m is None:
        return None
    try:
        return str(m.get_path_name())
    except Exception:
        try:
            return str(m)
        except Exception:
            return None


def find_floor_actor(errs, tag):
    """-> (actor_or_None, census_dict).  Unique actor whose mesh name == FLOOR_MESH."""
    acts, route = all_level_actors(errs)
    matches = []
    labels = []
    for a in acts:
        try:
            comp = a.get_editor_property("static_mesh_component")
        except Exception:
            comp = None
        if comp is None:
            continue
        try:
            m = comp.get_editor_property("static_mesh")
        except Exception:
            m = None
        if m is None:
            continue
        try:
            mn = str(m.get_name())
        except Exception:
            mn = ""
        if mn == FLOOR_MESH:
            matches.append(a)
            try:
                labels.append(str(a.get_actor_label()))
            except Exception:
                labels.append("?")
    census = {"route": route, "actors_total": len(acts),
              "matches": len(matches), "labels": labels}
    if len(matches) != 1:
        errs.append("%s: expected exactly 1 actor with mesh %s, found %d (%s)"
                    % (tag, FLOOR_MESH, len(matches), labels))
        return None, census
    return matches[0], census


def snapshot(actor, tag, errs):
    comp = None
    try:
        comp = actor.get_editor_property("static_mesh_component")
    except Exception as exc:
        errs.append("%s static_mesh_component: %s" % (tag, exc))
    m = None
    if comp is not None:
        try:
            m = comp.get_editor_property("static_mesh")
        except Exception as exc:
            errs.append("%s static_mesh: %s" % (tag, exc))
    snap = {
        "label": None,
        "name": None,
        "rotation": rot3(actor.get_actor_rotation()),
        "location": vec3(actor.get_actor_location()),
        "scale": vec3(actor.get_actor_scale3d()),
        "bounds": actor_bounds(actor, tag, errs),
        "mesh": str(m.get_name()) if m is not None else None,
        "material_slot0": None,
        "num_materials": None,
    }
    try:
        snap["label"] = str(actor.get_actor_label())
    except Exception as exc:
        errs.append("%s get_actor_label: %s" % (tag, exc))
    try:
        snap["name"] = str(actor.get_name())
    except Exception as exc:
        errs.append("%s get_name: %s" % (tag, exc))
    if comp is not None:
        try:
            snap["material_slot0"] = mat_path(comp.get_material(0))
        except Exception as exc:
            errs.append("%s get_material(0): %s" % (tag, exc))
        try:
            snap["num_materials"] = int(comp.get_num_materials())
        except Exception as exc:
            errs.append("%s get_num_materials: %s" % (tag, exc))
    return snap


# ------------------------------------------------------------------- map identity
def load_and_assert(tag, errs):
    """Load L_FactoryNight if not current, assert identity 3 ways + load return path."""
    expected = MAP_SHORT
    ident = {
        "expected": expected,
        "asset_path": MAP_PATH,
        "checked_utc": iso(),
        "map_before": None,
        "reloaded": False,
        "load_form": None,
        "load_returned_path": None,
        "way1_current_level_path": None,
        "way1_short": None,
        "way2_get_current_level_name": None,
        "way2_short": None,
        "way3_world_name": None,
        "way3_world_path": None,
        "way3_world_path_short": None,
        "checks": None,
        "all_ok": False,
        "map_name_assert": None,
    }
    w0 = editor_world([])
    before = None
    if w0 is not None:
        try:
            before = short_map(unreal.GameplayStatics.get_current_level_name(w0, False))
        except Exception as exc2:
            try:
                before = short_map(unreal.GameplayStatics.get_current_level_name(w0))
            except Exception as exc3:
                errs.append("%s before get_current_level_name: %s / %s" % (tag, exc2, exc3))
    ident["map_before"] = before

    if before == expected:
        ident["load_form"] = "already current -- not reloaded"
    else:
        loaded_world = None
        try:
            loaded_world = unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH)
        except Exception as exc:
            errs.append("%s load_map(%s) raised: %s" % (tag, MAP_PATH, exc))
        if loaded_world is None:
            if not any("load_map" in e for e in errs):
                errs.append("%s load_map(%s) returned None" % (tag, MAP_PATH))
        else:
            ident["reloaded"] = True
            ident["load_form"] = "EditorLoadingAndSavingUtils.load_map(%s)" % MAP_PATH
            try:
                ident["load_returned_path"] = str(loaded_world.get_path_name())
            except Exception as exc:
                errs.append("%s load_map return get_path_name: %s" % (tag, exc))

    w = editor_world(errs)
    if w is not None:
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            lvl = les.get_current_level() if les is not None else None
            if lvl is not None:
                p = str(lvl.get_path_name())
                ident["way1_current_level_path"] = p
                ident["way1_short"] = short_map(p)
            else:
                errs.append("%s way1: LevelEditorSubsystem.get_current_level returned None" % tag)
        except Exception as exc:
            errs.append("%s way1 get_current_level: %s" % (tag, exc))

        n = None
        try:
            n = unreal.GameplayStatics.get_current_level_name(w, False)
        except Exception as exc2:
            try:
                n = unreal.GameplayStatics.get_current_level_name(w)
            except Exception as exc3:
                errs.append("%s way2 get_current_level_name: %s / %s" % (tag, exc2, exc3))
        if n is not None:
            ident["way2_get_current_level_name"] = str(n)
            ident["way2_short"] = short_map(str(n))
        try:
            ident["way3_world_name"] = str(w.get_name())
        except Exception as exc:
            errs.append("%s world.get_name: %s" % (tag, exc))
        try:
            wp = str(w.get_path_name())
            ident["way3_world_path"] = wp
            ident["way3_world_path_short"] = short_map(wp)
        except Exception as exc:
            errs.append("%s world.get_path_name: %s" % (tag, exc))
    else:
        errs.append("%s way1/way2/way3: no editor world after load" % tag)

    load_short = short_map(ident.get("load_returned_path")) if ident.get("load_returned_path") else None
    checks = {
        "way1_get_current_level": ident["way1_short"] == expected,
        "way2_get_current_level_name": ident["way2_short"] == expected,
        "way3_world_name": short_map(ident["way3_world_name"]) == expected,
        "way3_world_path": ident["way3_world_path_short"] == expected,
        "load_return_path": (load_short == expected) if ident["reloaded"] else None,
    }
    ident["checks"] = checks
    all_ok = bool(
        checks["way1_get_current_level"]
        and checks["way2_get_current_level_name"]
        and checks["way3_world_name"]
        and checks["way3_world_path"]
        and (checks["load_return_path"] is None or checks["load_return_path"] is True))
    ident["all_ok"] = all_ok
    ident["map_name_assert"] = expected if all_ok else None
    if not all_ok:
        errs.append("%s map identity assert failed for %s: checks=%s" % (tag, expected, checks))
    say("MAP %s identity_ok=%s map_name_assert=%s load_form=%s way1=%s way2=%s way3_name=%s way3_path=%s"
        % (tag, all_ok, ident["map_name_assert"], ident["load_form"],
           ident["way1_short"], ident["way2_short"], ident["way3_world_name"],
           ident["way3_world_path_short"]))
    return (w if all_ok else None), ident


def save_current_level(errs, label):
    attempts = []
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if les is not None and hasattr(les, "save_current_level"):
            rv = les.save_current_level()
            attempts.append({"route": "LevelEditorSubsystem.save_current_level",
                             "return": plain(rv)})
            if rv is True:
                return True, "LevelEditorSubsystem.save_current_level", attempts
    except Exception as exc:
        attempts.append({"route": "LevelEditorSubsystem.save_current_level",
                         "error": str(exc)})
    try:
        rv = unreal.EditorLevelLibrary.save_current_level()
        attempts.append({"route": "EditorLevelLibrary.save_current_level",
                         "return": plain(rv)})
        if rv is True:
            return True, "EditorLevelLibrary.save_current_level", attempts
    except Exception as exc:
        attempts.append({"route": "EditorLevelLibrary.save_current_level",
                         "error": str(exc)})
    errs.append("%s: save_current_level did not return True: %s" % (label, attempts))
    return False, None, attempts


# ------------------------------------------------------------------------- run
def run():
    R["started_utc"] = iso()
    R["editor_pid"] = os.getpid()
    R["out_json"] = OUT_JSON
    try:
        R["engine_version"] = str(unreal.SystemLibrary.get_engine_version())
    except Exception as exc:
        R["meta_errors"].append("engine_version: %s" % exc)
    try:
        R["command_line"] = str(unreal.SystemLibrary.get_command_line())
    except Exception as exc:
        R["meta_errors"].append("command_line: %s" % exc)
        try:
            R["command_line"] = " ".join(str(a) for a in sys.argv)
            R["meta_errors"].append("command_line: fell back to sys.argv")
        except Exception:
            pass
    cmd = (R.get("command_line") or "").lower()
    if "-nullrhi" in cmd:
        R["rhi_mode"] = "nullrhi"
    elif cmd:
        R["rhi_mode"] = "rhi"
    else:
        R["rhi_mode"] = "UNVERIFIED"
    say("BEGIN version=%s pid=%s rhi=%s here=%s"
        % (FIX_VERSION, R["editor_pid"], R["rhi_mode"], HERE))

    errs = []
    world, ident = load_and_assert("load", errs)
    R["map_identity"] = ident
    R["errors"].extend(errs)

    if world is None:
        say("ABORT: map identity check failed -- nothing touched")
    else:
        ferrs = []
        actor, census = find_floor_actor(ferrs, "find")
        R["actor"] = census
        if actor is None:
            R["errors"].extend(ferrs)
            say("ABORT: floor actor not uniquely found: %s" % (ferrs,))
        else:
            before = snapshot(actor, "before", ferrs)
            R["before"] = before
            say("BEFORE label=%s name=%s rot=%s loc=%s scale=%s bbox_z=[%.3f, %.3f] span=%.1fx%.1fx%.3f mat=%s"
                % (before["label"], before["name"], before["rotation"], before["location"],
                   before["scale"],
                   (before["bounds"] or {}).get("aabb_min", {}).get("z", float("nan")),
                   (before["bounds"] or {}).get("aabb_max", {}).get("z", float("nan")),
                   (before["bounds"] or {}).get("span_x", float("nan")),
                   (before["bounds"] or {}).get("span_y", float("nan")),
                   (before["bounds"] or {}).get("span_z", float("nan")),
                   before["material_slot0"]))

            is_old = near_rot(before["rotation"], OLD_ROT)
            is_new = near_rot(before["rotation"], NEW_ROT)
            R["before_form"] = {"is_old_form": bool(is_old), "already_new": bool(is_new)}
            checks = R["checks"]

            if not (is_old or is_new):
                msg = ("floor actor rotation %s is neither the authored OLD form %s nor the "
                       "NEW form %s -- refusing to touch it" % (before["rotation"], OLD_ROT, NEW_ROT))
                R["errors"].append(msg)
                say("ABORT: " + msg)
            else:
                applied = False
                if is_old:
                    actor.set_actor_rotation(
                        unreal.Rotator(roll=90.0, pitch=0.0, yaw=0.0), False)
                    applied = True
                R["apply"] = {"applied": applied,
                              "target": NEW_ROT,
                              "note": ("rotation set roll -90 -> +90" if applied
                                       else "already roll +90 -- idempotent, no write")}
                after = snapshot(actor, "after", ferrs)
                R["after"] = after
                say("AFTER  rot=%s loc=%s scale=%s bbox_z=[%.3f, %.3f] span=%.1fx%.1fx%.3f"
                    % (after["rotation"], after["location"], after["scale"],
                       (after["bounds"] or {}).get("aabb_min", {}).get("z", float("nan")),
                       (after["bounds"] or {}).get("aabb_max", {}).get("z", float("nan")),
                       (after["bounds"] or {}).get("span_x", float("nan")),
                       (after["bounds"] or {}).get("span_y", float("nan")),
                       (after["bounds"] or {}).get("span_z", float("nan"))))

                checks["after_rotation_is_new"] = near_rot(after["rotation"], NEW_ROT)
                checks["after_location_unchanged"] = near_vec(after["location"], before["location"])
                checks["after_scale_unchanged"] = near_vec(after["scale"], before["scale"])
                checks["after_mesh_unchanged"] = after["mesh"] == before["mesh"]
                checks["after_material_unchanged"] = (
                    after["material_slot0"] == before["material_slot0"])
                if not checks["after_rotation_is_new"]:
                    R["errors"].append("readback rotation after set is %s, want %s"
                                       % (after["rotation"], NEW_ROT))
                if not checks["after_location_unchanged"]:
                    R["errors"].append("location moved: %s -> %s"
                                       % (before["location"], after["location"]))
                if not checks["after_scale_unchanged"]:
                    R["errors"].append("scale changed: %s -> %s" % (before["scale"], after["scale"]))
                if not checks["after_mesh_unchanged"]:
                    R["errors"].append("mesh changed: %s -> %s" % (before["mesh"], after["mesh"]))
                if not checks["after_material_unchanged"]:
                    R["errors"].append("material slot0 changed: %s -> %s"
                                       % (before["material_slot0"], after["material_slot0"]))

                serrs = []
                saved, sroute, attempts = save_current_level(serrs, "L_FactoryNight")
                R["save"] = {"saved": bool(saved), "route": sroute, "attempts": attempts}
                R["errors"].extend(serrs)
                say("SAVE saved=%s route=%s attempts=%s" % (saved, sroute, attempts))

                # --- reload the map FROM DISK and read the actor back in the same process
                #     LevelEditorSubsystem.LoadLevel: "Loading the level that is already
                #     open reloads it from disk." (LevelEditorSubsystem.h:201)
                rerrs = []
                reload_route = None
                reloaded = False
                try:
                    les2 = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
                    if les2 is not None and hasattr(les2, "load_level"):
                        rv = les2.load_level(MAP_PATH)
                        reload_route = "LevelEditorSubsystem.load_level(%s)" % MAP_PATH
                        reloaded = bool(rv)
                        R["reload_readback"]["load_level_return"] = plain(rv)
                    else:
                        R["reload_readback"]["load_level_return"] = "unavailable"
                except Exception as exc:
                    rerrs.append("reload load_level: %s" % exc)
                R["reload_readback"]["route"] = reload_route
                if not reloaded:
                    rerrs.append("reload: load_level did not return True (%s)"
                                 % R["reload_readback"].get("load_level_return"))
                world2, ident2 = load_and_assert("reload", rerrs)
                R["map_identity_reload"] = ident2
                R["errors"].extend(rerrs)
                if world2 is None:
                    R["errors"].append("reload: map identity failed after save")
                else:
                    ferrs2 = []
                    actor2, census2 = find_floor_actor(ferrs2, "reload")
                    R["reload_readback"]["census"] = census2
                    R["errors"].extend(ferrs2)
                    if actor2 is None:
                        R["errors"].append("reload: floor actor not uniquely found after reload")
                    else:
                        snap2 = snapshot(actor2, "reload", ferrs2)
                        R["reload_readback"]["snapshot"] = snap2
                        R["errors"].extend(ferrs2)
                        rr = {
                            "reload_rotation_is_new": near_rot(snap2["rotation"], NEW_ROT),
                            "reload_location_unchanged": near_vec(snap2["location"], before["location"]),
                            "reload_scale_unchanged": near_vec(snap2["scale"], before["scale"]),
                            "reload_mesh_unchanged": snap2["mesh"] == before["mesh"],
                            "reload_material_unchanged": (
                                snap2["material_slot0"] == before["material_slot0"]),
                            "reload_relief_now_up": bool(
                                snap2["bounds"]
                                and abs(snap2["bounds"]["aabb_min"]["z"] - (-4.48)) < 0.05
                                and abs(snap2["bounds"]["aabb_max"]["z"] - 1.082) < 0.05),
                        }
                        for k, v in rr.items():
                            checks[k] = bool(v)
                            if not v:
                                R["errors"].append("reload check %s failed (snap=%s)" % (k, snap2))
                        say("RELOAD rot=%s bbox_z=[%.3f, %.3f] checks=%s"
                            % (snap2["rotation"],
                               (snap2["bounds"] or {}).get("aabb_min", {}).get("z", float("nan")),
                               (snap2["bounds"] or {}).get("aabb_max", {}).get("z", float("nan")),
                               rr))
            R["errors"].extend([e for e in ferrs if e not in R["errors"]])

    R["finished_utc"] = iso()
    all_checks = R["checks"]
    checks_ok = bool(all_checks) and all(bool(v) for v in all_checks.values())
    if R["errors"]:
        R["verdict"] = "FAIL"
    elif not checks_ok:
        R["verdict"] = "FAIL"
        R["errors"].append("checks not all true: %s" % all_checks)
    else:
        R["verdict"] = "PASS"
    R["ok"] = 1 if R["verdict"] == "PASS" else 0

    wrote = False
    try:
        write_json(OUT_JSON, R)
        wrote = True
    except Exception as exc:
        R["errors"].append("write_json: %s" % exc)
    say("VERDICT %s ok=%d errors=%d wrote_json=%s json=%s"
        % (R["verdict"], R["ok"], len(R["errors"]), wrote, OUT_JSON))
    if R["errors"]:
        for e in R["errors"][:20]:
            say("ERR " + str(e))
    emit_done(R["ok"], "json=%s verdict=%s errors=%d" % (OUT_JSON, R["verdict"], len(R["errors"])))


def main():
    try:
        run()
    except Exception:
        tb = traceback.format_exc()
        lines = tb.strip().splitlines()
        short = lines[-1] if lines else "exception"
        try:
            R["errors"].append("fatal: " + short)
            R["fatal_traceback"] = tb
            R["finished_utc"] = iso()
            R["verdict"] = "FAIL"
            R["ok"] = 0
            write_json(OUT_JSON, R)
        except Exception:
            pass
        try:
            unreal.log_error("[w27] W27FLOORFIX FATAL\n" + tb)
        except Exception:
            pass
        try:
            print("[w27] W27FLOORFIX FATAL: " + short)
            sys.stdout.flush()
        except Exception:
            pass
        emit_done(0, "json=%s verdict=FAIL" % OUT_JSON)


try:
    main()
except Exception:
    pass
