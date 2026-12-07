"""w74_capture.py -- after-fix captures of Grandpa, via SceneCapture2D.

WHY NOT take_high_res_screenshot. It was used for the before-image and it is not
reproducible: the same call from the same tick callback wrote one frame in one launch and
zero in the next (_staging/w74_fixshot.json: "shot fix_front_400_lit never appeared" after
600 outer ticks). Re-entrancy was ruled out this run with a guard, so the request is simply
not landing. A capture instrument that works once per session is not an instrument.

WHAT THIS USES INSTEAD. A SceneCapture2D writing into a RenderTarget2D and
URenderingLibrary::ExportRenderTarget -- no viewport, no window focus, no async file drop,
and the PNG exists when the call returns. The camera is aimed exactly as before, at the
actor's location, so the pair stays comparable with Saved/shots/v3_front_400.png.

It also prints the bound cloth asset's material list in the SAME process that draws, so the
image and the claim come from one world state.
"""

import unreal
import os
import json
import math

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w74_capture.json"
V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
CLOTH = "/Game/GN_Character/CA_GN_Cloak.CA_GN_Cloak"

S = {"notes": [], "errors": [], "shots": [], "phase": "boot"}
_state = {"phase": "boot", "frame": 0, "in_tick": False}

# (label, distance_cm, aim_height_cm_above_actor, yaw_offset_deg, key_light_intensity)
SHOTS = [
    ("fix_front_400_lit", 400.0, 20.0, 0.0, 2500.0),
    ("fix_front_400_parklit", 400.0, 20.0, 0.0, 0.0),
    ("fix_face_220_lit", 220.0, 85.0, 0.0, 2500.0),
    ("fix_side_300_lit", 300.0, 20.0, 75.0, 2500.0),
    ("fix_back_300_lit", 300.0, 20.0, 180.0, 2500.0),
]


def L(m):
    unreal.log("[W74CAP] " + str(m))


def save():
    S["phase"] = _state["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def guarded(delta):
    if _state.get("in_tick"):
        return
    _state["in_tick"] = True
    try:
        tick(delta)
    except Exception:
        import traceback
        S["errors"].append("tick: " + traceback.format_exc()[-800:])
        _state["phase"] = "failed"
        save()
    finally:
        _state["in_tick"] = False


def shoot(w, label, cam, aim, fov=60.0):
    """Capture one frame through a SceneCapture2D and export it. Synchronous."""
    rt = unreal.RenderingLibrary.create_render_target2d(w, 1280, 720)
    if rt is None:
        S["errors"].append("%s: no render target" % label)
        return False
    rot = unreal.MathLibrary.find_look_at_rotation(cam, aim)
    cap = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SceneCapture2D, cam, rot)
    if cap is None:
        S["errors"].append("%s: no capture actor" % label)
        return False
    comp = cap.capture_component2d
    comp.set_editor_property("texture_target", rt)
    comp.set_editor_property("fov_angle", fov)
    # LDR final colour: the frame is tone-mapped, so what lands is what the eye would see.
    try:
        comp.set_editor_property("capture_source",
                                 unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    except Exception as e:
        S["errors"].append("%s: capture_source %s" % (label, str(e)[:80]))
    try:
        comp.set_editor_property("b_always_persist_rendering_state", True)
    except Exception:
        pass
    comp.capture_scene()
    try:
        unreal.RenderingLibrary.export_render_target(w, rt, OUT, label)
    except Exception as e:
        S["errors"].append("%s: export %s" % (label, str(e)[:160]))
    try:
        unreal.EditorLevelLibrary.destroy_actor(cap)
    except Exception:
        pass
    png = os.path.join(OUT, label + ".png")
    if os.path.exists(png):
        S["shots"].append(png)
        S["notes"].append("%s landed %d bytes" % (label, os.path.getsize(png)))
        return True
    S["errors"].append("%s: PNG did not land" % label)
    return False


def tick(delta):
    if _state["phase"] != "boot":
        return
    _state["frame"] += 1
    if _state["frame"] < 30:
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
    orig = comp.get_skeletal_mesh_asset().get_name()
    loc = actor.get_actor_location()
    fwd = actor.get_actor_forward_vector()
    S["actor_loc"] = [loc.x, loc.y, loc.z]
    S["orig_mesh"] = orig

    comp.set_skeletal_mesh(unreal.load_asset(V43))
    S["notes"].append("mesh now " + comp.get_skeletal_mesh_asset().get_name())

    ca = unreal.load_asset(CLOTH)
    mats = []
    for m in ca.get_editor_property("materials"):
        mi = m.get_editor_property("material_interface")
        mats.append(mi.get_path_name() if mi else None)
    S["cloth_materials"] = mats

    light = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PointLight, unreal.Vector(loc.x + 150.0, loc.y - 120.0, loc.z + 180.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    lc = light.point_light_component
    lc.set_mobility(unreal.ComponentMobility.MOVABLE)
    lc.set_intensity(2500.0)
    lc.set_attenuation_radius(2000.0)
    lc.set_light_color(unreal.LinearColor(1.0, 0.97, 0.92, 1.0))
    lc.set_cast_shadows(False)

    for label, dist, dz, yaw, intensity in SHOTS:
        try:
            lc.set_intensity(intensity)
            lc.set_visibility(intensity > 0.0)
        except Exception:
            pass
        th = math.radians(yaw)
        dx = fwd.x * math.cos(th) - fwd.y * math.sin(th)
        dy = fwd.x * math.sin(th) + fwd.y * math.cos(th)
        aim = unreal.Vector(loc.x, loc.y, loc.z + dz)
        cam = unreal.Vector(aim.x + dx * dist, aim.y + dy * dist, aim.z)
        try:
            light.set_actor_location(
                unreal.Vector(cam.x + 120.0, cam.y - 100.0, cam.z + 150.0), False, False)
        except Exception:
            pass
        shoot(w, label, cam, aim)
        save()

    try:
        unreal.EditorLevelLibrary.destroy_actor(light)
    except Exception:
        pass
    try:
        m = unreal.load_asset("/Game/GN_Character/%s.%s" % (orig, orig))
        if m is not None:
            comp.set_skeletal_mesh(m)
            S["notes"].append("restored " + orig)
    except Exception as e:
        S["errors"].append("restore: " + str(e)[:120])

    _state["phase"] = "done"
    L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
    save()


try:
    unreal.register_slate_post_tick_callback(guarded)
    L("tick callback registered")
except Exception:
    import traceback
    L("REGISTER FAILED:\n" + traceback.format_exc())
