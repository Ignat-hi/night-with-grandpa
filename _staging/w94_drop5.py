"""W94 drop5: spawn the OLD GN_Grandpa mesh (original path) at the same spot as
drop2/drop4, same camera/light/settle. A/B against the new v43 reference pose.
"""
import json
import os

import unreal

REPORT = r"E:/GNight/_staging/w94_drop5.json"
OUT = r"E:/GNight/Saved/shots"
OLD_MESH = "/Game/GN_Character/GN_Grandpa.GN_Grandpa"

S = {"errors": [], "phase": "boot"}
_state = {"frame": 0, "phase": "boot", "settle": 0}

SENTINEL = r"E:/GNight/_staging/w94_drop5_sentinel.txt"
if os.path.exists(SENTINEL):
    unreal.log("[W94DROP5] second execution ignored")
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
        try:
            mesh = unreal.EditorAssetLibrary.load_asset(OLD_MESH)
            S["mesh"] = mesh.get_path_name() if mesh else None
            loc = unreal.Vector(1500, -2800, 200)
            act = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.SkeletalMeshActor, loc, unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            comp = act.get_component_by_class(unreal.SkeletalMeshComponent)
            comp.set_skeletal_mesh(mesh)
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
        except Exception as e:
            S["errors"].append("light: " + str(e)[:150])
        _state["phase"] = "settle"
        _state["settle"] = 0
        save()
        return
    if _state["phase"] == "settle":
        _state["settle"] += 1
        if _state["settle"] == 600:
            cam = unreal.Vector(1500, -3100, 350)
            tgt = unreal.Vector(1500, -2800, 200)
            rot = unreal.MathLibrary.find_look_at_rotation(cam, tgt)
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            try:
                les.set_level_viewport_camera_info(cam, rot, "")
            except Exception as e:
                S["errors"].append("camera: " + str(e)[:150])
            png = os.path.join(OUT, "w94_drop5.png")
            if os.path.exists(png):
                os.remove(png)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
            except Exception as e:
                S["errors"].append("shot: " + str(e)[:150])
        pending = os.path.join(OUT, "w94_drop5.png")
        if _state["settle"] > 605 and os.path.exists(pending):
            S["shot_bytes"] = os.path.getsize(pending)
            _state["phase"] = "done"
        elif _state["settle"] > 2500:
            S["errors"].append("drop5 shot never appeared")
            _state["phase"] = "done"
        save()
        return
    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
except Exception:
    import traceback
    print("[W94DROP5] register failed: %s" % traceback.format_exc()[:400])
