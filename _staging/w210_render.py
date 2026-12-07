"""w210_render.py -- re-render the cloak AFTER CA_GN_Cloak was re-authored from the current sheet.

w209 re-derived the whole asset (`import_sheet` -> `author_cloth_asset` -> render material ->
skeleton sync -> save) and every stage passed. That makes the sim's inputs current; it says nothing
about what the GPU draws, which is the only claim the owner cares about ("пока плащ не выглядит как
плащ").

So this is deliberately the smallest possible capture: one frame with the simulation ON and one with
it OFF, same actor, same camera, same frame budget -- the same A/B that established the defect in
w199. Nothing is tuned: `cloth_geometry_scale` is left alone (None), because w203 and w205 already
measured that the component-level cloth properties are inert on this path.

Writes Saved/shots/w210_*.png and _staging/w210_render.json.
"""

import unreal
import json
import time

REPORT = r"E:/GNight/_staging/w210_render.json"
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
    """`ClothGeometryScale` is the component's own correction for a cloth-geometry space mismatch:
    it scales the simulation geometry before the sheet is bound. The w203 sweep proved the distance
    clamp is inert here (md 0.0 still exploded), so the open question is whether the sheet leaves the
    body because its GEOMETRY is authored in a different unit from the mesh. A space error is a clean
    power of ten, so sweep those and nothing else."""
    for prop in ("cloth_geometry_scale",):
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
        return float(_st["comp"].get_editor_property("cloth_geometry_scale"))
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


# (tag, cloth_geometry_scale, sim_disabled) -- nothing is tuned here: the asset was re-authored
# (w209) and these two frames are the before/after of the one flag that has ever separated clean
# from exploded (w199). A geometry-scale value of None means "leave the component alone".
PLAN = [("sim_on", None, False),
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
        png = "%s/w210_%s.png" % (OUT, tag)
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

