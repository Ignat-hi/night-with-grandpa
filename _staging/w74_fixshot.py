"""w74_fixshot.py -- after-fix captures of Grandpa's cloak.

WHAT CHANGED SINCE THE BEFORE-IMAGE (Saved/shots/v3_front_400.png, a pure white cone):
CA_GN_Cloak's render material is now /Game/GN_Character/GN_Cloth --
measured from the asset object and re-measured from disk in a fresh process
(_staging/w74_cloth_mat_probe.json: materials = [GN_Cloth]).

THE ONE STRUCTURAL FIX IN THIS SCRIPT: a re-entrancy guard. take_high_res_screenshot
re-enters the slate post-tick callback synchronously while it captures, so the previous
version's `settle` counter was incremented hundreds of times inside one screenshot call
and declared every later frame "never appeared". The guard makes the nested call return
immediately, so the counter measures OUTER frames only.

Camera framing is the same datum as the before-image (the actor's location), because an
A/B pair that also moves the camera proves nothing.
"""

import unreal
import os
import json
import math

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w74_fixshot.json"
V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"

S = {"notes": [], "errors": [], "shots": [], "phase": "boot"}
_state = {"phase": "boot", "frame": 0, "shot": 0, "settle": 0, "in_tick": False}

# (label, distance_cm, aim_height_offset_cm, yaw_offset_deg, key_light_intensity)
SHOTS = [
    ("fix_front_400_lit", 400.0, 20.0, 0.0, 2500.0),
    ("fix_front_400_parklit", 400.0, 20.0, 0.0, 0.0),
    ("fix_face_220_lit", 220.0, 85.0, 0.0, 2500.0),
    ("fix_side_300_lit", 300.0, 20.0, 75.0, 2500.0),
]


def L(m):
    unreal.log("[W74FIXSHOT] " + str(m))


def save():
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def body(on_tick):
    def guarded(delta):
        if _state.get("in_tick"):
            return
        _state["in_tick"] = True
        try:
            on_tick(delta)
        finally:
            _state["in_tick"] = False
    return guarded


@body
def tick(delta):
    _state["frame"] += 1
    f = _state["frame"]

    if _state["phase"] == "boot":
        if f < 30:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        name = w.get_name() if w else None
        S["editor_world"] = name
        if not name or "L_ParkNight" not in name:
            S["errors"].append("WRONG MAP: " + str(name))
            _state["phase"] = "failed"
            save()
            return

        actor = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    actor = a
                    break
            except Exception:
                continue
        if actor is None:
            S["errors"].append("no Threat actor")
            _state["phase"] = "failed"
            save()
            return

        comp = list(actor.get_components_by_class(unreal.SkeletalMeshComponent))[0]
        _state["actor"] = actor
        _state["comp"] = comp
        _state["orig"] = comp.get_skeletal_mesh_asset().get_name()
        loc = actor.get_actor_location()
        _state["loc"] = loc
        _state["fwd"] = actor.get_actor_forward_vector()
        S["actor_loc"] = [loc.x, loc.y, loc.z]

        try:
            comp.set_skeletal_mesh(unreal.load_asset(V43))
            S["notes"].append("mesh now " + comp.get_skeletal_mesh_asset().get_name())
        except Exception as e:
            S["errors"].append("swap: " + str(e)[:160])

        # Report what material the bound cloth asset carries NOW. This is the claim the
        # images are supposed to corroborate, so it is read in the same process that draws.
        try:
            cloth = list(unreal.EditorAssetLibrary.find_asset_data(
                "/Game/GN_Character/CA_GN_Cloak")).get_soft_object_path()
            ca = unreal.load_asset(str(cloth))
            mats = []
            for m in ca.get_editor_property("materials"):
                mi = m.get_editor_property("material_interface")
                mats.append(mi.get_path_name() if mi else None)
            S["cloth_materials"] = mats
        except Exception as e:
            S["errors"].append("cloth readback: " + str(e)[:200])

        try:
            lp = unreal.Vector(loc.x + 150.0, loc.y - 120.0, loc.z + 180.0)
            light = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.PointLight, lp, unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            c = light.point_light_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_intensity(2500.0)
            c.set_attenuation_radius(2000.0)
            c.set_light_color(unreal.LinearColor(1.0, 0.97, 0.92, 1.0))
            c.set_cast_shadows(False)
            _state["light"] = light
        except Exception as e:
            S["errors"].append("light: " + str(e)[:160])

        _state["phase"] = "shoot"
        _state["shot"] = 0
        _state["settle"] = 0
        save()
        return

    if _state["phase"] == "shoot":
        i = _state["shot"]
        if i >= len(SHOTS):
            _state["phase"] = "flush"
            _state["settle"] = 0
            save()
            return

        label, dist, dz, yaw, intensity = SHOTS[i]
        loc = _state["loc"]
        fwd = _state["fwd"]

        if _state["settle"] == 0:
            try:
                if _state.get("light") is not None:
                    lc = _state["light"].point_light_component
                    lc.set_intensity(intensity)
                    lc.set_visibility(intensity > 0.0)
            except Exception as e:
                S["errors"].append("intensity: " + str(e)[:120])

            th = math.radians(yaw)
            dx = fwd.x * math.cos(th) - fwd.y * math.sin(th)
            dy = fwd.x * math.sin(th) + fwd.y * math.cos(th)
            aim = unreal.Vector(loc.x, loc.y, loc.z + dz)
            cam = unreal.Vector(aim.x + dx * dist, aim.y + dy * dist, aim.z)
            rot = unreal.MathLibrary.find_look_at_rotation(cam, aim)
            try:
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)\
                    .set_level_viewport_camera_info(cam, rot, "")
            except Exception as e:
                S["errors"].append("camera %s: %s" % (label, str(e)[:140]))
            try:
                if _state.get("light") is not None:
                    _state["light"].set_actor_location(
                        unreal.Vector(cam.x + 120.0, cam.y - 100.0, cam.z + 150.0), False, False)
            except Exception:
                pass

            png = os.path.join(OUT, label + ".png")
            if os.path.exists(png):
                os.remove(png)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, png)
            except Exception as e:
                S["errors"].append("shot %s: %s" % (label, str(e)[:150]))
            _state["pending"] = png
            _state["settle"] = 1
            save()
            return

        _state["settle"] += 1
        pending = _state.get("pending")
        if pending and os.path.exists(pending):
            S["shots"].append(pending)
            S["notes"].append("landed %s (%d bytes)" % (label, os.path.getsize(pending)))
            _state["shot"] = i + 1
            _state["settle"] = 0
            save()
            return
        if _state["settle"] > 600:
            S["errors"].append("shot %s never appeared" % label)
            _state["shot"] = i + 1
            _state["settle"] = 0
        save()
        return

    if _state["phase"] == "flush":
        _state["settle"] += 1
        if _state["settle"] < 40:
            return
        try:
            if _state.get("light") is not None:
                unreal.EditorLevelLibrary.destroy_actor(_state["light"])
        except Exception:
            pass
        try:
            om = _state.get("orig")
            if om:
                m = unreal.load_asset("/Game/GN_Character/%s.%s" % (om, om))
                if m is not None:
                    _state["comp"].set_skeletal_mesh(m)
                    S["notes"].append("restored original mesh " + om)
        except Exception as e:
            S["errors"].append("restore: " + str(e)[:120])
        _state["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(tick)
    L("tick callback registered")
except Exception:
    import traceback
    L("REGISTER FAILED:\n" + traceback.format_exc())
