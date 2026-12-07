"""W94 drop4: spawn NEW mesh, play Idle, settle 600, ONE screenshot, wait for file.
"""
import json
import os

import unreal

REPORT = r"E:/GNight/_staging/w94_drop4.json"
OUT = r"E:/GNight/Saved/shots"
NEW_MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
IDLE = "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Idle.GN_Grandpa_Anim_GN_Endo_GN_Idle"

S = {"errors": [], "phase": "boot"}
_state = {"frame": 0, "phase": "boot", "settle": 0}

SENTINEL = r"E:/GNight/_staging/w94_drop4_sentinel.txt"
if os.path.exists(SENTINEL):
    unreal.log("[W94DROP4] second execution ignored")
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
            mesh = unreal.EditorAssetLibrary.load_asset(NEW_MESH)
            loc = unreal.Vector(1500, -2800, 200)
            act = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.SkeletalMeshActor, loc, unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            comp = act.get_component_by_class(unreal.SkeletalMeshComponent)
            comp.set_skeletal_mesh(mesh)
            _state["comp"] = comp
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
            try:
                seq = unreal.EditorAssetLibrary.load_asset(IDLE)
                _state["comp"].play_animation(seq, True)
                _state["comp"].set_position(seq.get_play_length() * 0.5)
                S["played"] = "Idle len=%s" % seq.get_play_length()
            except Exception as e:
                S["errors"].append("play: " + str(e)[:200])
            cam = unreal.Vector(1500, -3100, 350)
            tgt = unreal.Vector(1500, -2800, 200)
            rot = unreal.MathLibrary.find_look_at_rotation(cam, tgt)
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            try:
                les.set_level_viewport_camera_info(cam, rot, "")
            except Exception as e:
                S["errors"].append("camera: " + str(e)[:150])
            png = os.path.join(OUT, "w94_drop4.png")
            if os.path.exists(png):
                os.remove(png)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
            except Exception as e:
                S["errors"].append("shot: " + str(e)[:150])
        pending = os.path.join(OUT, "w94_drop4.png")
        if _state["settle"] > 605 and os.path.exists(pending):
            S["shot_bytes"] = os.path.getsize(pending)
            _state["phase"] = "done"
        elif _state["settle"] > 2500:
            S["errors"].append("drop4 shot never appeared")
            _state["phase"] = "done"
        save()
        return
    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
except Exception:
    import traceback
    print("[W94DROP4] register failed: %s" % traceback.format_exc()[:400])
