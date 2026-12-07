"""w268_probe.py -- NUMBERS ONLY. Where is the threat's RENDERED geometry, and why was the frame empty?

WHY. The w266 run took six frames that contain no subject at all, while
`project_world_to_screen` said the chest was at (0.500, 0.204) of the frame and `loc_err_cm` was
0.00 for every case. Those two statements cannot both be true of the same camera unless the rendered
geometry is not where the actor's origin is. This project already has a known cause for exactly that
-- the Grandpa bind chain carries a 100x bone scale -- so the first thing to measure is the rendered
BOUNDS, not another picture.

No screenshots, no shots, no await: read the state, write it, end play. ~1 min after boot.

Reports, per object:
  * actor origin, actor bounds (origin + extent) from `GetActorBounds`
  * component bounds (origin + extent + sphere radius) from the primitive's own Bounds
  * component relative scale / location / rotation
  * visibility: actor hidden flags, component visible / visible-in-game
  * the player pawn's transform, the camera manager's POV and its FOV, the PC's view target
  * the distance from the camera to the actor origin, and the projection of origin / chest / head
"""

import json

import unreal

REPORT = r"E:/GNight/_staging/w268_probe.json"

S = {"phase": "boot", "frame": 0, "errors": [], "result": {}}
_st = {"phase": "boot", "n": 0, "busy": False}


def L(m):
    unreal.log("[w268] " + str(m))


def v3(v):
    try:
        return [round(float(v.x), 2), round(float(v.y), 2), round(float(v.z), 2)]
    except Exception:
        try:
            return [round(float(v[0]), 2), round(float(v[1]), 2), round(float(v[2]), 2)]
        except Exception:
            return None


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def try_call(obj, names, *args):
    """First callable that exists. This build keeps renaming accessors, and a swallowed exception
    would turn 'not readable' into 'nothing there' -- so every miss is recorded."""
    for n in names:
        fn = getattr(obj, n, None)
        if fn is None:
            continue
        try:
            return {"api": n, "value": fn(*args)}
        except Exception as e:
            S["errors"].append("%s%s: %s" % (n, args, str(e)[:110]))
    return None


def geom(obj, label):
    out = {"label": label, "class": None, "origin": None, "bounds": None, "scale": None,
           "vis": {}, "raw": {}}
    try:
        out["class"] = str(obj.get_class().get_name())
    except Exception:
        pass
    r = try_call(obj, ["get_actor_location"])
    if r:
        out["origin"] = v3(r["value"])
    r = try_call(obj, ["get_actor_bounds"], False)
    if r:
        val = r["value"]
        out["raw"]["get_actor_bounds"] = str(val)[:220]
        try:
            org, ext = val[0], val[1]
            out["bounds"] = {"origin": v3(org), "extent": v3(ext),
                             "api": r["api"],
                             "max_extent_cm": max(abs(ext.x), abs(ext.y), abs(ext.z))}
        except Exception as e:
            S["errors"].append("bounds unpack %s: %s" % (label, str(e)[:110]))
    r = try_call(obj, ["get_editor_property"], "bounds")
    if r:
        val = r["value"]
        try:
            out["bounds_comp"] = {"origin": v3(val.origin), "extent": v3(val.box_extent),
                                  "sphere_radius": round(float(val.sphere_radius), 2)}
        except Exception:
            out["bounds_comp"] = str(val)[:200]
    for prop, key in (("relative_scale3d", "scale"), ("relative_location", "rel_loc"),
                      ("relative_rotation", "rel_rot"), ("visible", "visible"),
                      ("hidden_in_game", "hidden_in_game"), ("visible_in_game", "visible_in_game"),
                      ("is_active", "is_active")):
        r = try_call(obj, ["get_editor_property"], prop)
        if r:
            val = r["value"]
            if key in ("scale", "rel_loc"):
                out["raw"][key] = v3(val)
            elif key == "rel_rot" and hasattr(val, "pitch"):
                out["raw"][key] = [round(float(val.pitch), 2), round(float(val.yaw), 2),
                                   round(float(val.roll), 2)]
            else:
                out["vis"][key] = val
    for api in ("is_visible", "is_visible_in_game", "get_component_scale"):
        r = try_call(obj, [api])
        if r:
            val = r["value"]
            out["vis"][api] = v3(val) if api == "get_component_scale" else val
    for prop in ("hidden", "hidden_in_game"):
        r = try_call(obj, ["get_editor_property"], prop)
        if r:
            out["vis"]["actor." + prop] = r["value"]
    return out


def _call_project(loc):
    pc = _st["pc"]
    last = None
    for args in ((pc, loc, False), (pc, loc)):
        try:
            return unreal.GameplayStatics.project_world_to_screen(*args)
        except Exception as e:
            last = e
    raise last


def project(loc):
    try:
        res = _call_project(loc)
    except Exception as e:
        S["errors"].append("project: " + str(e)[:160])
        return None
    if isinstance(res, (tuple, list)) and len(res) >= 2:
        ok, vec = bool(res[0]), res[1]
    else:
        ok, vec = True, res
    return {"ok": ok, "raw": [round(float(vec.x), 3), round(float(vec.y), 3)]}


def on_tick(delta):
    if _st["busy"]:
        return
    _st["busy"] = True
    try:
        _tick()
    finally:
        _st["busy"] = False


def _tick():
    S["frame"] += 1
    if _st["phase"] == "boot":
        _st["n"] += 1
        if _st["n"] < 30:
            return
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        _st["phase"] = "find"
        save()
        return

    if _st["phase"] == "find":
        world = None
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception:
            pass
        if world is None:
            save()
            return
        _st["world"] = world
        _st["n"] = 0
        _st["phase"] = "warm"
        save()
        return

    if _st["phase"] == "warm":
        # Let the game settle: the frame w266 shot was taken long after BeginPlay, so measure in the
        # same regime rather than at frame 1.
        _st["n"] += 1
        if _st["n"] < 240:
            save()
            return
        _st["phase"] = "read"
        save()
        return

    if _st["phase"] == "read":
        world = _st["world"]
        R = S["result"]
        threat = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    threat = a
                    break
            except Exception:
                continue
        if threat is None:
            S["errors"].append("no threat")
            _st["phase"] = "failed"
            save()
            return
        _st["threat"] = threat
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        comp = cs[0] if cs else None
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        cam = unreal.GameplayStatics.get_player_camera_manager(world, 0)
        _st["pc"] = pc

        R["threat_actor"] = geom(threat, "threat actor")
        if comp is not None:
            R["threat_comp"] = geom(comp, "threat SkeletalMeshComponent")
            r = try_call(comp, ["get_skeletal_mesh_asset"])
            if r and r["value"] is not None:
                R["mesh_asset"] = str(r["value"].get_name())
            r = try_call(comp, ["get_num_bones"])
            if r:
                R["num_bones"] = r["value"]
        R["pawn"] = geom(pawn, "player pawn") if pawn else None
        R["pc_view_target"] = None
        if pc is not None:
            r = try_call(pc, ["get_view_target"])
            if r and r["value"] is not None:
                try:
                    R["pc_view_target"] = str(r["value"].get_actor_name())
                except Exception:
                    R["pc_view_target"] = str(r["value"])[:120]
        if cam is not None:
            R["camera"] = {
                "loc": v3(cam.get_camera_location()),
                "rot": [round(float(x), 2) for x in (
                    cam.get_camera_rotation().pitch, cam.get_camera_rotation().yaw,
                    cam.get_camera_rotation().roll)],
                "fov": round(float(cam.get_fov_angle()), 2),
            }
            cl = cam.get_camera_location()
            ol = threat.get_actor_location()
            R["dist_cam_to_actor_cm"] = round(float(
                ((cl.x - ol.x) ** 2 + (cl.y - ol.y) ** 2 + (cl.z - ol.z) ** 2) ** 0.5), 2)
            for zoff, name in ((0, "origin"), (100, "chest"), (175, "head")):
                R["proj_" + name] = project(unreal.Vector(ol.x, ol.y, ol.z + zoff))
        # The player pawn's own forward, in case the pawn and the camera disagree about the view.
        if pawn is not None:
            pl = pawn.get_actor_location()
            pr = pawn.get_actor_rotation()
            R["pawn_fwd_from_rot"] = [
                round(float(unreal.MathLibrary.get_forward_vector(pr).x), 3),
                round(float(unreal.MathLibrary.get_forward_vector(pr).y), 3),
                round(float(unreal.MathLibrary.get_forward_vector(pr).z), 3)]
            R["pawn_loc"] = v3(pl)
        L("bounds=%s" % (R.get("threat_actor", {}).get("bounds")))
        _st["phase"] = "done"
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
