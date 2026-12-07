"""W94 vis: probe threat actor/component visibility, force visible, capture."""
import json
import math
import os

import unreal

REPORT = r"E:/GNight/_staging/w94_vis.json"
OUT = r"E:/GNight/Saved/shots"
V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"

S = {"errors": [], "phase": "boot"}
_state = {"frame": 0, "phase": "boot", "settle": 0}

SENTINEL = r"E:/GNight/_staging/w94_vis_sentinel.txt"
if os.path.exists(SENTINEL):
    unreal.log("[W94VIS] second execution ignored")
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
        actor = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    actor = a
                    break
            except Exception:
                continue
        comp = list(actor.get_components_by_class(unreal.SkeletalMeshComponent))[0]
        S["mesh_before"] = comp.get_skeletal_mesh_asset().get_name()
        comp.set_skeletal_mesh(unreal.load_asset(V43))
        S["mesh_after"] = comp.get_skeletal_mesh_asset().get_name()
        # visibility probes (call the methods, do not print bound-method objects)
        probes = {}
        for attr in ("is_visible", "is_in_editor", "hidden_in_game"):
            try:
                probes[attr] = getattr(comp, attr)
            except Exception as e:
                probes[attr] = "NOATTR %s" % str(e)[:80]
        S["comp_probes"] = {k: (str(v) if not callable(v) else "callable") for k, v in probes.items()}
        try:
            S["comp_is_visible_ret"] = comp.is_visible()
        except Exception as e:
            S["comp_is_visible_ret"] = "EXC %s" % str(e)[:150]
        for prop in ("hidden_in_game", "hidden_in_editor", "visibility_based_anim_tick_option"):
            try:
                S["prop_%s" % prop] = str(comp.get_editor_property(prop))
            except Exception as e:
                S["prop_%s" % prop] = "EXC %s" % str(e)[:120]
        try:
            S["actor_hidden"] = actor.is_hidden()
        except Exception as e:
            S["actor_hidden"] = "EXC %s" % str(e)[:120]
        # force visible: USceneComponent::SetVisibility(True, bPropagate=true)
        try:
            comp.set_visibility(True, True)
            S["forced"] = "set_visibility(True, True) ok"
        except Exception as e:
            S["forced"] = "EXC %s" % str(e)[:200]
        a = actor.get_actor_location()
        head = unreal.Vector(a.x, a.y, a.z + 70.0)
        fwd = actor.get_actor_forward_vector()
        _state["head"] = head
        _state["fwd"] = fwd
        try:
            light = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.PointLight, unreal.Vector(head.x + fwd.x * 90, head.y + fwd.y * 90, head.z + 60),
                unreal.Rotator(0.0, 0.0, 0.0))
            c = light.point_light_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_intensity(3000.0)
            c.set_attenuation_radius(5000.0)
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
            cam = unreal.Vector(_state["head"].x + _state["fwd"].x * 250,
                                _state["head"].y + _state["fwd"].y * 250,
                                _state["head"].z)
            rot = unreal.MathLibrary.find_look_at_rotation(cam, _state["head"])
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            try:
                les.set_level_viewport_camera_info(cam, rot, "")
            except Exception:
                pass
            png = os.path.join(OUT, "w94_vis.png")
            if os.path.exists(png):
                os.remove(png)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
            except Exception as e:
                S["errors"].append("shot: " + str(e)[:150])
        pending = os.path.join(OUT, "w94_vis.png")
        if _state["settle"] > 5 and os.path.exists(pending):
            S["shot_bytes"] = os.path.getsize(pending)
            _state["phase"] = "done"
        elif _state["settle"] > 600:
            S["errors"].append("vis shot never appeared")
            _state["phase"] = "done"
        save()
        return
    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
except Exception:
    import traceback
    print("[W94VIS] register failed: %s" % traceback.format_exc()[:400])
