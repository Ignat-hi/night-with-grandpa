"""w74_view.py -- put Grandpa in front of the editor viewport and leave him there.

The two screenshot APIs are not reproducing in this build: take_high_res_screenshot wrote
one frame across two launches, and SceneCapture2D + export_render_target wrote none and
returned without landing a file. Rather than keep debugging the instrument, this script
only POSITIONS the scene -- mesh v43, a key light, and a viewport camera in front of the
actor -- and the desktop is photographed instead, which cannot silently no-op.

Measured in this same process, so the frame and the claim come from one world state:
CA_GN_Cloak's render material is /Game/GN_Character/GN_Cloth.GN_Cloth.
"""

import unreal
import json
import math

REPORT = r"E:/GNight/_staging/w74_view.json"
V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
CLOTH = "/Game/GN_Character/CA_GN_Cloak.CA_GN_Cloak"

S = {"notes": [], "errors": [], "phase": "boot"}
_state = {"frame": 0, "in_tick": False, "phase": "boot"}


def save():
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def setup():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    name = w.get_name() if w else None
    S["editor_world"] = name
    if not name or "L_ParkNight" not in name:
        S["errors"].append("WRONG MAP: " + str(name))
        _state["phase"] = "failed"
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
        return

    comp = list(actor.get_components_by_class(unreal.SkeletalMeshComponent))[0]
    comp.set_skeletal_mesh(unreal.load_asset(V43))
    S["notes"].append("mesh " + comp.get_skeletal_mesh_asset().get_name())

    ca = unreal.load_asset(CLOTH)
    S["cloth_materials"] = [
        (m.get_editor_property("material_interface").get_path_name()
         if m.get_editor_property("material_interface") else None)
        for m in ca.get_editor_property("materials")]

    loc = actor.get_actor_location()
    fwd = actor.get_actor_forward_vector()
    S["actor_loc"] = [loc.x, loc.y, loc.z]

    light = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PointLight, unreal.Vector(loc.x + 150.0, loc.y - 120.0, loc.z + 180.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    lc = light.point_light_component
    lc.set_mobility(unreal.ComponentMobility.MOVABLE)
    # 180 cd, not 3000. The previous capture was blown to pure white by its own key light,
    # which is AGENTS.md 3 trap 4 in a different costume: a single high-intensity frame
    # measures the lamp, not the material. This is only a fill so the silhouette separates
    # from the night; the park's own amber lamps do the real lighting.
    lc.set_intensity(180.0)
    lc.set_attenuation_radius(1800.0)
    lc.set_light_color(unreal.LinearColor(1.0, 0.97, 0.92, 1.0))
    lc.set_cast_shadows(False)

    # Which material is on which section. This is the question the image alone cannot
    # answer: a white mass could be overexposed cloth or a different slot entirely.
    try:
        n = comp.get_num_materials()
        S["num_slots"] = n
        S["slots"] = [(comp.get_material(i).get_name() if comp.get_material(i) else None)
                      for i in range(n)]
        S["num_sections"] = comp.get_num_sections(0)
        S["section_materials"] = [comp.get_material_index(i) for i in range(comp.get_num_sections(0))]
    except Exception as e:
        S["errors"].append("slots: " + str(e)[:200])

    # THE DATUM IS THE MESH COMPONENT, NOT THE ACTOR. At 330 cm the actor-origin aim framed
    # him near the left edge; at 150 cm he left the frame completely, which only happens if
    # the body does not sit where the actor does. The component's own world translation is
    # the only honest anchor, and the offset between the two is recorded below because it is
    # itself a finding: a body displaced from its capsule is exactly what makes an NPC read
    # as "no face" when the player looks at the capsule.
    try:
        tr = comp.get_component_transform()
        anchor = tr.translation
        S["component_translation"] = [anchor.x, anchor.y, anchor.z]
        S["offset_from_actor"] = [anchor.x - loc.x, anchor.y - loc.y, anchor.z - loc.z]
    except Exception as e:
        S["errors"].append("component transform: " + str(e)[:160])
        anchor = loc

    aim = unreal.Vector(anchor.x, anchor.y, anchor.z + 70.0)
    cam = unreal.Vector(aim.x + fwd.x * 220.0, aim.y + fwd.y * 220.0, aim.z + 10.0)
    rot = unreal.MathLibrary.find_look_at_rotation(cam, aim)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)\
        .set_level_viewport_camera_info(cam, rot, "")
    light.set_actor_location(unreal.Vector(cam.x + 100.0, cam.y - 60.0, cam.z + 160.0),
                             False, False)
    S["camera"] = [cam.x, cam.y, cam.z]
    S["aim"] = [aim.x, aim.y, aim.z]
    _state["phase"] = "ready"
    S["phase"] = "ready"


def guarded(delta):
    if _state["in_tick"]:
        return
    _state["in_tick"] = True
    try:
        _state["frame"] += 1
        if _state["phase"] == "boot" and _state["frame"] >= 40:
            setup()
            save()
    except Exception:
        import traceback
        S["errors"].append(traceback.format_exc()[-600:])
        _state["phase"] = "failed"
        S["phase"] = "failed"
        save()
    finally:
        _state["in_tick"] = False


try:
    unreal.register_slate_post_tick_callback(guarded)
    unreal.log("[W74VIEW] registered")
except Exception:
    import traceback
    unreal.log("[W74VIEW] REGISTER FAILED:\n" + traceback.format_exc())
