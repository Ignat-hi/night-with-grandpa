"""W8 JOB 2 -- spawn GN_Grandpa on an inspection rig. No bind. Reports the ACTUAL transform.

WHY A DEDICATED RIG AND NOT THE LEVEL'S OWN LIGHTING
====================================================
The question is "is the cloak visible on the character", which is a question about a garment
against a body. Rendering that inside L_ParkNight at night, at whatever the park's practicals
happen to be doing at an arbitrary point in the level, makes the answer depend on the level --
and AGENTS.md 3 trap 4 already records that a single-frame capture of a dark scene is
unmeasurable because the eye has not adapted. So the character is put far outside the playable
area with its own lights, which makes the only variable between the "before" and "after" captures
the bind.

Nothing here is saved: the actors live in the loaded level for the life of the editor process
and are destroyed at the end of the run. No .umap is written.

Writes _staging/w8_cloth_spawn.json
"""
import json
import os

import unreal

HERE = r"E:\GNight"
OUT = os.path.join(HERE, "_staging", "w8_cloth_spawn.json")
MESH = "/Game/GN_Character/GN_Grandpa"
SPOT = (-12000.0, -12000.0, 400.0)


def log(m):
    print("[W8SP] %s" % m)


def main():
    rec = {"mesh": MESH, "spot": list(SPOT)}
    level = unreal.EditorLevelLibrary.get_editor_world()
    rec["map"] = level.get_name()

    asset = unreal.load_asset(MESH)
    if asset is None:
        rec["error"] = "GN_Grandpa did not load"
        log(rec["error"])
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=2)
        return

    sma = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SkeletalMeshActor,
        unreal.Vector(SPOT[0], SPOT[1], SPOT[2]),
        unreal.Rotator(0.0, 0.0, 0.0))
    comp = sma.skeletal_mesh_component
    comp.set_skeletal_mesh(asset)
    # ⛔ A COMPLETE transform every time: set_actor_transform treats OMITTED fields as IDENTITY
    # rather than "no change", and a scale-only call once silently zeroed 27 actors.
    sma.set_actor_transform(unreal.Transform(
        unreal.Vector(SPOT[0], SPOT[1], SPOT[2]),
        unreal.Rotator(0.0, 0.0, 0.0),
        unreal.Vector(1.0, 1.0, 1.0)), False, True)
    comp.set_editor_property("hidden_in_game", False)

    # Its own lights, so the render answers about the garment and not about the park's mood.
    #
    # A light actor has no get_light_component() on this build -- the first attempt called it and
    # died with "'DirectionalLight' object has no attribute 'get_light_component'". The component
    # is reached by class instead, and each light is created inside its own guard so one missing
    # class cannot take the whole rig down and leave a capture of an unlit figure that reads as
    # "the cloak is not visible".
    lights = []

    def add_light(cls, comp_classes, loc, rot, intensity, radius=None):
        try:
            # Rotator args are (roll,pitch,yaw) positionally; keyword form is the safe idiom (w19 rotator-residue)
            a = unreal.EditorLevelLibrary.spawn_actor_from_class(
                cls, unreal.Vector(*loc),
                unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
            lc = None
            for cc in comp_classes:
                lc = a.get_component_by_class(cc)
                if lc is not None:
                    break
            if lc is None:
                lights.append({"class": cls.__name__, "ok": False,
                               "why": "none of %s resolved" % [c.__name__ for c in comp_classes]})
                return None
            lc.set_editor_property("intensity", intensity)
            if radius is not None:
                lc.set_editor_property("radius", radius)
            lights.append({"class": cls.__name__, "ok": True,
                           "comp": lc.get_class().get_name(), "intensity": intensity})
            return a
        except Exception as exc:  # noqa: BLE001
            lights.append({"class": getattr(cls, "__name__", str(cls)), "ok": False,
                           "why": str(exc)})
            return None

    add_light(unreal.DirectionalLight, [unreal.DirectionalLightComponent],
              (SPOT[0] - 600.0, SPOT[1] - 900.0, SPOT[2] + 1400.0),
              # (roll,pitch,yaw): test sun 28 deg down, turned 38 deg. Was
              # (-28,38,0) positional = roll-28/pitch+38 (sun from below).
              # Sweep 2026-10-16. Test-world only, never shipped.
              (0.0, -28.0, 38.0), 8.0)
    # The point light's component class is named differently across builds, so the base class is
    # tried as well rather than assuming one spelling.
    add_light(unreal.PointLight,
              [getattr(unreal, "PointLightComponent", None), unreal.LightComponentBase],
              (SPOT[0] + 500.0, SPOT[1] - 700.0, SPOT[2] + 300.0),
              (0.0, 0.0, 0.0), 40000.0, 900.0)
    rec["lights"] = lights
    log("lights: %s" % [(l["class"], l["ok"], l.get("comp", l.get("why"))) for l in lights])

    # Read the transform BACK rather than trusting what was asked for: the capture transform
    # over MCP has to be the actor's real transform or the two renders are not comparable.
    t = sma.get_actor_transform()
    loc = t.translation
    rec["actor"] = sma.get_name()
    rec["actor_location"] = [float(loc.x), float(loc.y), float(loc.z)]
    rec["mesh_set"] = comp.get_editor_property("skeletal_mesh") is not None
    log("map=%s actor=%s at (%.1f, %.1f, %.1f) mesh_set=%s"
        % (rec["map"], rec["actor"], loc.x, loc.y, loc.z, rec["mesh_set"]))

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=2)
    log("wrote %s" % OUT)


main()
