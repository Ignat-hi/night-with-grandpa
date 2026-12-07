"""w202_sections.py -- which SECTION do the exploding blades belong to?

WHAT IS NOW MEASURED, and the two hypotheses w200/w201 killed on the way:

  * w200 (editor world, mesh `GN_Grandpa`): root/pelvis/spine_*/neck/head at scale (100,100,100).
    That IS the w30 mechanism -- but it is the BLUEPRINT's mesh, which never renders.
  * w201 (PIE, live mesh): the component holds `GN_Grandpa_v43`, and every probed bone is
    (1.0128, 1.0128, 1.0128) -- that is the actor's 192/189.565 mesh scale and nothing else.
    So the 100x bind scale is GONE from the mesh that draws. The w30 explanation does not survive.
  * w201 also found the thing w30 never mentioned: THREE clothing assets are bound --
    `ChaosClothAssetSKMClothingAsset_0`, `_1`, `_2` -- where the design wants exactly one, on
    section 2. A wrapper bound to the wrong section simulates that section with the cloak's own
    simulation mesh, which is how a garment's sheet ends up dragging a body part across the park.

w199 already proved the sim is the cause with a one-flag A/B (`bDisableClothSimulation`:
OFF -> clean draped figure, ON -> blades to tens of metres). What it did not prove is WHERE the
blades come from. `show_material_section` makes that a measurement instead of a guess: hide one
section at a time and the blades either stay or go.

Also dumps the three wrappers' own properties, because "three wrappers" is only useful once we know
whether they point at one asset or three.

Writes Saved/shots/w202_*.png and _staging/w202_sections.json.
"""

import unreal
import json
import math
import time

REPORT = r"E:/GNight/_staging/w202_sections.json"
OUT = r"E:/GNight/Saved/shots"
PAWN_Z = 101.28
CAM_BACK = 620.0
SECTIONS = [0, 1, 2]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": [], "wrappers": [], "notes": []}
_st = {"phase": "boot", "n": 0, "wait": 0, "step": 0, "busy": False, "world": None,
       "threat": None, "comp": None, "pawn": None, "pc": None, "t0": None}


def L(m):
    unreal.log("[w202] " + str(m))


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


def place_camera(origin, yaw_deg=180.0):
    _st["pawn"].set_actor_location(
        unreal.Vector(origin[0] + CAM_BACK, origin[1], PAWN_Z), False, False)
    _st["pc"].set_control_rotation(
        unreal.Rotator(roll=0.0, pitch=-7.0, yaw=yaw_deg))


def show_only(visible):
    """MeshComponent::ShowMaterialSection(material_id, section_index, show, lod). Material id and
    section index are the same number for these three slots -- measured in w198's census
    ([0 mat=0] [1 mat=1] [2 mat=2 BOUND])."""
    for s in SECTIONS:
        try:
            _st["comp"].show_material_section(s, s, bool(s in visible), 0)
        except Exception as e:
            S["errors"].append("show_material_section(%d): " % s + str(e)[:110])


def read_wrappers(comp):
    out = []
    try:
        mesh = comp.get_editor_property("skeletal_mesh")
    except Exception as e:
        S["errors"].append("mesh: " + str(e)[:120])
        return out
    S["live_mesh"] = mesh.get_name() if mesh else None
    try:
        wrappers = mesh.get_editor_property("mesh_clothing_assets")
    except Exception as e:
        S["errors"].append("wrappers: " + str(e)[:140])
        return out
    for i, w in enumerate(wrappers or []):
        rec = {"index": i, "class": None, "props": {}}
        try:
            rec["class"] = w.get_class().get_name()
        except Exception:
            pass
        for p in ("cloth_asset", "asset_name", "bounds", "simulation_blend_weight",
                  "bUseSimulation", "bUseMultipleInfluences", "skinning_kernel_max_influences"):
            try:
                v = w.get_editor_property(p)
                if hasattr(v, "get_name"):
                    v = v.get_name()
                rec["props"][p] = str(v)
            except Exception:
                pass
        out.append(rec)
    return out


# visible set per shot: (tag, which sections are shown)
PLAN = [("all_simon", (0, 1, 2)),
        ("only_s0", (0,)),
        ("only_s1", (1,)),
        ("only_s2", (2,)),
        ("all_simoff", (0, 1, 2))]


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
        _st["threat"] = threat
        _st["comp"] = cs[0] if cs else None
        _st["pawn"] = unreal.GameplayStatics.get_player_pawn(world, 0)
        _st["pc"] = unreal.GameplayStatics.get_player_controller(world, 0)
        if _st["comp"] is None or _st["pawn"] is None or _st["pc"] is None:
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
        # let BeginPlay finish and the cloth take a few steps before anything is judged
        _st["phase"] = "settle"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 40:
            save()
            return
        S["wrappers"] = read_wrappers(_st["comp"])
        L("wrappers=%s" % json.dumps(S["wrappers"], default=str)[:900])
        for prop in ("cloth_geometry_scale", "disable_cloth_simulation", "cloth_blend_weight"):
            try:
                S.setdefault("cloth_props", {})[prop] = str(_st["comp"].get_editor_property(prop))
            except Exception:
                pass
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
        tag, visible = PLAN[_st["step"]]
        if tag == "all_simoff":
            for name in ("disable_cloth_simulation", "bDisableClothSimulation"):
                try:
                    _st["comp"].set_editor_property(name, True)
                    break
                except Exception:
                    continue
        place_camera(v3(_st["threat"].get_actor_location()))
        show_only(visible)
        _st["wait"] += 1
        if _st["wait"] < 25:
            save()
            return
        if _st["busy"]:
            return
        png = "%s/w202_%s.png" % (OUT, tag)
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"tag": tag, "png": png, "sections_visible": list(visible),
                               "loc": v3(_st["threat"].get_actor_location())})
            L("SHOT %s visible=%s" % (tag, visible))
        except Exception as e:
            S["errors"].append("shot " + tag + ": " + str(e)[:140])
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
            try:
                _st["comp"].set_editor_property("disable_cloth_simulation", False)
            except Exception:
                pass
            show_only((0, 1, 2))
            _st["comp"].set_cast_shadow(True)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:140])
        _st["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-300:])
    save()
