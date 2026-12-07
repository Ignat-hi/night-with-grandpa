"""w97_mesh_ab.py -- is the splintering the ANIMATION or the v43 MESH?

WHY THIS EXISTS
  Two PIE runs and one editor capture now disagree in a way that matters:
    * the reference pose of GN_Grandpa_v43 renders as clean tapered tubes
      (Research/evidence/w94_cmanim3_reference_pose.png),
    * the ANIMATED v43 in PIE renders as a bundle of flat blades
      (Saved/shots/w95_cloak_full_a000_f226.png, _a180_f316.png),
    * the four sequences and both meshes all point at the SAME skeleton
      (_staging/w97_anim_binding.json), so this is not a retarget mismatch,
    * the sequences' IAnimationDataModel carries 25 bone tracks with ZERO keys,
      so "do the curves carry a 100x scale" could not be answered that way
      (_staging/testrun_animscale3_nullrhi.log.copy).

  This is the A/B that separates the two remaining causes with one PIE run. Same
  world, same pinned location, same camera, same animation, two meshes:
    1. GN_Grandpa_v43 at the derived component scale (what ships today),
    2. GN_Grandpa    -- the OLD mesh, same skeleton, same anims, scale 1.0,
    3. v43 again, to prove the swap is reversible and shot 1 was not a one-off.

  If the old mesh swims in blades too, the anims are the defect. If it stands there
  as a legible figure, v43's skin weights are. Either way the NEXT step stops being
  a guess.

RUN: py E:/GNight/_staging/w97_mesh_ab.py   (from w97_mesh_ab.ps1)
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w97_ab_owner", None) is not None:
    unreal.log("[W97AB] second execution ignored")
    raise SystemExit
unreal._w97_ab_owner = "w97_mesh_ab"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w97_mesh_ab.json"

PIN = (0.0, -680.0, 116.0)
PAWN_Z = 101.28
DIST = 320.0
AIM_Z = 110.0
HOLD = 60
SETTLE = 150

V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
OLD = "/Game/GN_Character/GN_Grandpa.GN_Grandpa"

S = {"frame": 0, "phase": "boot", "notes": [], "errors": [], "shots": []}
_st = {"phase": "boot", "shot": 0, "hold": 0, "settle": 0, "busy": False,
       "threat": None, "pawn": None, "pc": None, "comp": None, "light": None,
       "zoff": 0.0}


def L(m):
    unreal.log("[W97AB] " + str(m))


def save():
    try:
        S["phase"] = _st["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def game_world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    except Exception as e:
        S["errors"].append("get_game_world: " + str(e)[:150])
        return None


def find_threat(world):
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
    except Exception as e:
        S["errors"].append("actors: " + str(e)[:150])
        return None
    for a in actors:
        try:
            if "Threat" in a.get_class().get_name():
                return a
        except Exception:
            continue
    return None


def mesh_comp(threat):
    try:
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
    except Exception as e:
        S["errors"].append("components: " + str(e)[:150])
        return None
    return comps[0] if comps else None


def comp_state(comp):
    d = {}
    for k, fn in (("mesh", lambda: comp.get_skeletal_mesh_asset().get_name()),
                  ("scale", lambda: comp.get_relative_scale3d())):
        try:
            v = fn()
            d[k] = [round(v.x, 4), round(v.y, 4), round(v.z, 4)] if k == "scale" else v
        except Exception as e:
            d[k + "_error"] = str(e)[:100]
    return d


def bounds_of(actor):
    try:
        o, ext = actor.get_actor_bounds(False)
        return {"origin": [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                "extent": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)]}
    except Exception as e:
        return {"error": str(e)[:120]}


def flashlight_on(pawn):
    try:
        comps = pawn.get_components_by_class(unreal.SpotLightComponent)
    except Exception:
        return None
    if not comps:
        return None
    c = comps[0]
    try:
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_visibility(True)
        c.set_intensity(25000.0)
        c.set_attenuation_radius(3000.0)
        c.set_inner_cone_angle(45.0)
        c.set_outer_cone_angle(65.0)
        return c
    except Exception as e:
        S["errors"].append("light: " + str(e)[:150])
        return None


def place_camera(pawn, pc):
    zoff = _st["zoff"]
    loc = unreal.Vector(PIN[0] + DIST, PIN[1], PAWN_Z + zoff)
    pawn.set_actor_location(loc, False, False)
    yaw = 180.0
    try:
        pcm = unreal.GameplayStatics.get_player_camera_manager(pc.get_world(), 0)
        cam = pcm.get_camera_location()
        rot = pcm.get_camera_rotation()
        ray_z = cam.z + DIST * math.tan(math.radians(rot.pitch))
        _st["zoff"] = zoff + max(-60.0, min(60.0, AIM_Z - ray_z))
        S["last_aim"] = {"cam_z": round(cam.z, 1), "pitch": round(rot.pitch, 2),
                         "ray_z": round(ray_z, 1), "zoff": round(_st["zoff"], 1)}
    except Exception as e:
        S["errors"].append("aim: " + str(e)[:120])
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))


STEPS = [
    ("v43_scaled", V43, None, "what ships today: derived component scale, cloth bound"),
    ("old_mesh", OLD, (1.0, 1.0, 1.0), "same skeleton, same anim, no cloth, scale 1.0"),
    ("v43_restored", V43, None, "v43 again, to prove the swap is reversible"),
]


def apply_step(step):
    label, mesh_path, scale, why = step
    comp = _st["comp"]
    try:
        skm = unreal.load_asset(mesh_path)
        comp.set_skeletal_mesh_asset(skm)
    except Exception as e:
        S["errors"].append("set mesh %s: %s" % (label, str(e)[:160]))
    if scale is not None:
        try:
            comp.set_relative_scale3d(unreal.Vector(scale[0], scale[1], scale[2]))
        except Exception as e:
            S["errors"].append("set scale %s: %s" % (label, str(e)[:160]))
    S["notes"].append("%s: %s" % (label, why))
    L("STEP %s -> %s" % (label, json.dumps(comp_state(comp))))


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            name = w.get_name() if w else None
            S["editor_world"] = name
            if not name or "L_ParkNight" not in name:
                S["errors"].append("WRONG MAP: " + str(name))
                _st["phase"] = "failed"
                save()
                return
            les.editor_request_begin_play()
            S["notes"].append("PIE start requested")
            _st["phase"] = "find"
        except Exception as e:
            S["errors"].append("begin play: " + str(e)[:200])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        gw = game_world()
        if gw is None:
            save()
            return
        pawn = pc = threat = None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(gw, 0)
            pc = unreal.GameplayStatics.get_player_controller(gw, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
        threat = find_threat(gw)
        if pawn is None or pc is None or threat is None:
            save()
            return
        comp = mesh_comp(threat)
        if comp is None:
            S["errors"].append("threat has no SkeletalMeshComponent")
            _st["phase"] = "failed"
            save()
            return
        S["map_name"] = gw.get_name()
        S["threat"] = {"label": threat.get_actor_label(),
                       "bounds": bounds_of(threat),
                       "comp_before": comp_state(comp)}
        S["shipped_scale"] = comp_state(comp).get("scale")
        _st.update({"threat": threat, "pawn": pawn, "pc": pc, "comp": comp})
        _st["light"] = flashlight_on(pawn)
        _st["phase"] = "settle"
        _st["settle"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        if _st["settle"] >= SETTLE:
            _st["phase"] = "shoot"
            _st["hold"] = 0
            apply_step(STEPS[0])
        save()
        return

    if _st["phase"] == "shoot":
        if _st["shot"] >= len(STEPS):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        label = STEPS[_st["shot"]][0]
        _st["threat"].set_actor_location(unreal.Vector(PIN[0], PIN[1], PIN[2]), False, False)
        place_camera(_st["pawn"], _st["pc"])
        _st["hold"] += 1
        if _st["hold"] < HOLD:
            save()
            return
        if _st.get("busy"):
            return
        png = os.path.join(OUT, "w97_ab_%s_f%d.png" % (label, f))
        _st["shot"] += 1
        _st["hold"] = 0
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": label, "png": png,
                               "comp": comp_state(_st["comp"]),
                               "threat_bounds": bounds_of(_st["threat"]),
                               "aim": S.get("last_aim")})
            L("SHOT " + png)
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        if _st["shot"] < len(STEPS):
            apply_step(STEPS[_st["shot"]])
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 90:
            save()
            return
        try:
            if _st["light"] is not None:
                _st["light"].set_intensity(0.0)
        except Exception:
            pass
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end play: " + str(e)[:150])
        _st["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    S["notes"].append("tick callback registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
