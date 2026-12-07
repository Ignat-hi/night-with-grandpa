"""w203_clothlevers.py -- sweep the cloth distance clamp; turn "explodes" into a number.

WHAT IS ESTABLISHED before this run, each from a command this session:
  * the blades are CLOTH: one-flag A/B on `bDisableClothSimulation` gives clean vs exploded with
    nothing else changed (w199);
  * the blades are SECTION 2: showing only section 2 reproduces them (w202);
  * the 100x bind chain is NOT the cause any more: the live mesh's bones compose to 1.0128, which is
    just the actor scale (w201). That refutes the w30 explanation rather than inheriting it.

So the remaining question is mechanical: is the simulation RUNNING AWAY (positions diverge and
nothing pulls them back), or are the CONSTRAINTS wrong (they exist but hold the sheet in the wrong
place)? `SetClothMaxDistanceScale` separates the two, because it clamps every simulated vertex to
within `max_distance * scale` of its skinned position:

    scale 1.0  -> the authored max distances, i.e. the shipped behaviour
    scale 0.0  -> every vertex pinned to its skinned position: geometrically identical to no sim
    in between -> if the figure gets steadily more coherent as scale falls, the sheet is being
                  dragged away from the body and the CONSTRAINT STIFFNESS/DISTANCE is the lever;
                  if it stays exploded even at 0.2, the sim is producing garbage positions rather
                  than merely travelling too far, which points at the rest mesh instead.

The numeric instrument is `AActor::GetActorBounds(only_colliding_components=False)`, which folds in
the mesh component's bounds. `SkeletalMeshComponent.bounds` is not a readable UPROPERTY (measured:
"Failed to find property 'bounds'"), and skinned bounds are what the cloth moves, so the actor-level
call is the only numeric window on this. A 189.6 cm figure should read an extent near 100 cm; metres
mean the garment left the body.

Writes Saved/shots/w203_*.png and _staging/w203_clothlevers.json.
"""

import unreal
import json
import time

REPORT = r"E:/GNight/_staging/w203_clothlevers.json"
OUT = r"E:/GNight/Saved/shots"
PAWN_Z = 101.28
CAM_BACK = 620.0

S = {"phase": "boot", "frame": 0, "errors": [], "steps": [], "notes": []}
_st = {"phase": "boot", "n": 0, "wait": 0, "step": 0, "busy": False, "world": None,
       "threat": None, "comp": None, "pawn": None, "pc": None, "t0": None}


def L(m):
    unreal.log("[w203] " + str(m))


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def actor_extent():
    """Skinned bounds through the actor, because the component's own `bounds` is not exposed."""
    try:
        origin, extent = _st["threat"].get_actor_bounds(False, False)
        return {"origin": v3(origin), "extent": v3(extent),
                "max_cm": round(max(extent.x, extent.y, extent.z), 1)}
    except Exception as e:
        S["errors"].append("actor_bounds: " + str(e)[:140])
        return None


def set_md(scale):
    for fn in ("set_cloth_max_distance_scale",):
        f = getattr(_st["comp"], fn, None)
        if f is None:
            continue
        try:
            f(float(scale))
            return fn + "()"
        except Exception as e:
            S["errors"].append(fn + ": " + str(e)[:120])
    for prop in ("cloth_max_distance_scale",):
        try:
            _st["comp"].set_editor_property(prop, float(scale))
            return "prop:" + prop
        except Exception as e:
            S["errors"].append("prop " + prop + ": " + str(e)[:120])
    return None


def set_sim(disabled):
    for name in ("disable_cloth_simulation", "bDisableClothSimulation"):
        try:
            _st["comp"].set_editor_property(name, bool(disabled))
            return name
        except Exception:
            continue
    return None


def read_md():
    try:
        return float(_st["comp"].get_editor_property("cloth_max_distance_scale"))
    except Exception:
        return None


def place_camera(origin):
    _st["pawn"].set_actor_location(
        unreal.Vector(origin[0] + CAM_BACK, origin[1], PAWN_Z), False, False)
    _st["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-7.0, yaw=180.0))


def wrapper_info(comp):
    info = {}
    try:
        mesh = comp.get_editor_property("skeletal_mesh")
        info["mesh"] = mesh.get_name() if mesh else None
        ws = mesh.get_editor_property("mesh_clothing_assets")
        info["wrapper_count"] = len(ws) if ws else 0
        # which asset is assigned to which section, if the accessor exists on this build
        for lod in range(3):
            for sec in range(4):
                for meth in ("get_section_clothing_asset",):
                    f = getattr(mesh, meth, None)
                    if f is None:
                        break
                    try:
                        a = f(lod, sec)
                        if a is not None:
                            info.setdefault("section_map", {})["L%dS%d" % (lod, sec)] = \
                                a.get_name()
                    except Exception:
                        pass
    except Exception as e:
        info["error"] = str(e)[:140]
    return info


# (tag, max_distance_scale, sim_disabled)
PLAN = [("md_default", None, False),
        ("md_050", 0.5, False),
        ("md_020", 0.2, False),
        ("md_000", 0.0, False),
        ("sim_off", None, True)]


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        S["editor_world"] = w.get_name() if w else None
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        _st["t0"] = time.time()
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
        try:
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
        except Exception as e:
            S["errors"].append("pause: " + str(e)[:120])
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
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        _st.update({"threat": threat, "comp": cs[0] if cs else None,
                    "pawn": unreal.GameplayStatics.get_player_pawn(world, 0),
                    "pc": unreal.GameplayStatics.get_player_controller(world, 0)})
        if None in (_st["comp"], _st["pawn"], _st["pc"]):
            S["errors"].append("missing components")
            _st["phase"] = "failed"
            save()
            return
        try:
            lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(7000.0)
                lights[0].set_inner_cone_angle(40.0)
                lights[0].set_outer_cone_angle(62.0)
                lights[0].set_intensity(6000.0)
        except Exception:
            pass
        _st["phase"] = "settle"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 40:
            save()
            return
        S["wrappers"] = wrapper_info(_st["comp"])
        S["md_initial"] = read_md()
        try:
            S["sim_running_interactor"] = str(
                _st["comp"].get_clothing_simulation_interactor() is not None)
        except Exception as e:
            S["errors"].append("interactor: " + str(e)[:120])
        L("wrappers=%s md_initial=%s" % (json.dumps(S["wrappers"], default=str)[:600],
                                         S["md_initial"]))
        _st["phase"] = "run"
        _st["step"] = 0
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "run":
        if _st["step"] >= len(PLAN):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, md, disable = PLAN[_st["step"]]
        place_camera(v3(_st["threat"].get_actor_location()))
        applied_sim = set_sim(disable)
        applied_md = None
        if md is not None:
            applied_md = set_md(md)
        _st["wait"] += 1
        if _st["wait"] < 30:
            save()
            return
        if _st["busy"]:
            return
        png = "%s/w203_%s.png" % (OUT, tag)
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            rec = {"tag": tag, "png": png, "md_requested": md, "md_applied_via": applied_md,
                   "md_read_back": read_md(), "sim_flag": applied_sim,
                   "bounds": actor_extent()}
            S["steps"].append(rec)
            L("STEP %-11s md=%s read=%s bounds_max=%s"
              % (tag, md, rec["md_read_back"],
                 (rec["bounds"] or {}).get("max_cm")))
        except Exception as e:
            S["errors"].append("step " + tag + ": " + str(e)[:140])
        _st["busy"] = False
        _st["step"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 20:
            save()
            return
        try:
            set_md(1.0)
            set_sim(False)
            for s in range(4):
                try:
                    _st["comp"].show_material_section(s, s, True, 0)
                except Exception:
                    pass
            _st["comp"].set_cast_shadow(True)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:140])
        _st["phase"] = "done"
        L("DONE steps=%d errors=%d" % (len(S["steps"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-300:])
    save()
