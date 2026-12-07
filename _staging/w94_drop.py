"""W94 drop: spawn the NEW mesh as a plain SkeletalMeshActor at an open
location, light it, capture from the side. Isolates the asset from BP_Threat,
the capsule, and the possibly-embedded level actor placement.
"""
import json
import os

import unreal

REPORT = r"E:/GNight/_staging/w94_drop.json"
OUT = r"E:/GNight/Saved/shots"
NEW_MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"

S = {"errors": [], "phase": "boot"}
_state = {"frame": 0, "phase": "boot", "settle": 0}

SENTINEL = r"E:/GNight/_staging/w94_drop_sentinel.txt"
if os.path.exists(SENTINEL):
    unreal.log("[W94DROP] second execution ignored")
    raise SystemExit
open(SENTINEL, "w").write("ran")


def save():
    try:
        S["phase"] = _state["phase"]
        with open(REPORT, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def on_tick(delta):
    S["frame"] = S.get("frame", 0) + 1
    if _state["phase"] == "boot":
        if S["frame"] < 30:
            save()
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        S["editor_world"] = w.get_name() if w else None
        try:
            mesh = unreal.EditorAssetLibrary.load_asset(NEW_MESH)
            S["mesh"] = mesh.get_path_name() if mesh else None
            loc = unreal.Vector(1500, -2800, 200)
            act = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.SkeletalMeshActor, loc, unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            comp = act.get_component_by_class(unreal.SkeletalMeshComponent)
            comp.set_skeletal_mesh(mesh)
            S["spawned"] = [act.get_actor_label(), str(act.get_actor_location())]
            try:
                S["comp_vis"] = comp.is_visible()
            except Exception as e:
                S["comp_vis"] = "EXC %s" % str(e)[:120]
        except Exception as e:
            S["errors"].append("spawn: " + str(e)[:200])
        try:
            light = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.PointLight, unreal.Vector(1500, -3000, 600), unreal.Rotator(0.0, 0.0, 0.0))
            c = light.point_light_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_intensity(3000.0)
            c.set_attenuation_radius(6000.0)
            c.set_cast_shadows(False)
            _state["light"] = light
        except Exception as e:
            S["errors"].append("light: " + str(e)[:150])
        _state["phase"] = "shoot"
        _state["settle"] = 0
        save()
        return
    if _state["phase"] == "shoot":
        _state["settle"] += 1
        if _state["settle"] == 1:
            cam = unreal.Vector(1500, -3100, 350)
            tgt = unreal.Vector(1500, -2800, 200)
            rot = unreal.MathLibrary.find_look_at_rotation(cam, tgt)
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            try:
                les.set_level_viewport_camera_info(cam, rot, "")
            except Exception as e:
                S["errors"].append("camera: " + str(e)[:150])
            png = os.path.join(OUT, "w94_drop.png")
            if os.path.exists(png):
                os.remove(png)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
            except Exception as e:
                S["errors"].append("shot: " + str(e)[:150])
        pending = os.path.join(OUT, "w94_drop.png")
        if _state["settle"] > 5 and os.path.exists(pending):
            S["shot_bytes"] = os.path.getsize(pending)
            _state["phase"] = "done"
        elif _state["settle"] > 1200:
            S["errors"].append("drop shot never appeared")
            _state["phase"] = "done"
        save()
        return
    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
except Exception:
    import traceback
    print("[W94DROP] register failed: %s" % traceback.format_exc()[:400])
