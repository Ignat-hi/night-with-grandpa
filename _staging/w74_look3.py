"""w74_look3.py -- round 3: aim at the MESH, read the cloth asset's material list,
export the textures.

WHY ROUND 2 WAS BLIND, measured: the mesh is not at the actor's origin. The head
bone read back as (-2390.36, 1390.36, 1.47) against an actor at
(-2500.0, 1500.0, 116.0) - about 155 cm to one side and at floor height. Round 2
aimed at actor + 70 cm, which is why the 180 cm and 90 cm shots were empty
parkland and the 300 cm shot caught him only at the edge of frame. The datum
this round uses is the component's own world location.

WHAT THIS ANSWERS
  1. Where is he, and what does he look like when actually framed?
  2. What material does the CLOTH ASSET carry? The author writes
     /Engine/EditorMaterials/Cloth/CameraLitDoubleSided (GNClothCollectionAuthor
     .cpp:1011-1015), an EDITOR preview material, because no M_GNCloth exists.
     If the asset reports that path, the white sheet is measured, not inferred.
  3. What does T_GNCloth_BaseColor_Dark actually look like? A dark material on a
     white render is not a contradiction until the texture is seen.
"""

import unreal
import os
import json
import math

OUT = r"E:/GNight/Saved/shots"
TEXOUT = r"E:/GNight/Saved/shots/tex"
REPORT = r"E:/GNight/_staging/w74_look3.json"
V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
CLOTH = "/Game/GN_Character/CA_GN_Cloak.CA_GN_Cloak"

S = {"notes": [], "errors": [], "shots": [], "exports": [], "phase": "boot", "cloth": {}}

# (label, distance_cm, height_offset_cm, yaw_offset_deg)
SHOTS = [
    ("v3_front_400", 400.0, 20.0, 0.0),
    ("v3_front_250", 250.0, 20.0, 0.0),
    ("v3_head_200", 200.0, 70.0, 0.0),
    ("v3_threequarter_300", 300.0, 20.0, 40.0),
    ("v3_side_300", 300.0, 20.0, 90.0),
    ("v3_back_400", 400.0, 20.0, 180.0),
]

_state = {"phase": "boot", "frame": 0, "shot": 0, "settle": 0}


def L(m):
    unreal.log("[W74L3] " + str(m))


def save():
    try:
        S["phase"] = _state["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def read_cloth_asset():
    try:
        ca = unreal.load_asset(CLOTH)
        if ca is None:
            S["errors"].append("cloth asset did not load: " + CLOTH)
            return
        S["cloth"]["class"] = ca.get_class().get_name()
        try:
            S["cloth"]["num_sim_models"] = ca.get_num_cloth_simulation_models()
        except Exception as e:
            S["notes"].append("get_num_cloth_simulation_models: " + str(e)[:100])
        try:
            mats = ca.get_editor_property("materials")
            out = []
            for m in mats:
                rec = {}
                try:
                    mi = m.get_editor_property("material_interface")
                    rec["material"] = mi.get_name() if mi else "<NONE>"
                    rec["path"] = mi.get_path_name() if mi else None
                except Exception as e:
                    rec["error"] = str(e)[:100]
                out.append(rec)
            S["cloth"]["materials"] = out
            S["cloth"]["num_materials"] = len(out)
        except Exception as e:
            S["errors"].append("cloth materials: " + str(e)[:200])
    except Exception as e:
        S["errors"].append("cloth asset: " + str(e)[:200])


def export_textures():
    names = ["antag_face_4k", "T_GNCloth_BaseColor_Dark", "T_GNCloth_Normal",
             "T_GNCloth_ORM", "T_GNMetal_BaseColor"]
    found = []
    for n in names:
        for cand in ("/Game/Art/%s.%s" % (n, n),
                     "/Game/GN_Character/%s.%s" % (n, n),
                     "/Game/%s.%s" % (n, n)):
            try:
                if unreal.EditorAssetLibrary.does_asset_exist(cand):
                    found.append(cand)
                    break
            except Exception:
                continue
    S["notes"].append("export candidates: %d of %d" % (len(found), len(names)))
    try:
        unreal.EditorAssetLibrary.make_directory(TEXOUT)
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        tools.export_assets(found, TEXOUT)
        for p in found:
            base = p.split(".")[-1]
            png = os.path.join(TEXOUT, base + ".png")
            S["exports"].append({"asset": p, "png": png, "exists": os.path.exists(png)})
    except Exception as e:
        S["errors"].append("export_assets: " + str(e)[:220])


def on_tick(delta):
    _state["frame"] += 1
    f = _state["frame"]

    if _state["phase"] == "boot":
        if f < 25:
            save()
            return
        try:
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        except Exception as e:
            S["errors"].append("world: " + str(e)[:120])
            w = None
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

        al = actor.get_actor_location()
        S["actor_loc"] = [al.x, al.y, al.z]
        try:
            cl = comp.get_component_location()
            S["notes"].append("COMPONENT location = %s" % [round(cl.x), round(cl.y), round(cl.z)])
            anchor = cl
        except Exception as e:
            S["errors"].append("component location: " + str(e)[:120])
            anchor = al
        try:
            tr = comp.get_component_transform()
            S["notes"].append("component scale = %s" % [round(tr.scale3d.x), round(tr.scale3d.y), round(tr.scale3d.z)])
        except Exception:
            pass

        try:
            v43 = unreal.load_asset(V43)
            comp.set_skeletal_mesh(v43)
            S["notes"].append("mesh now " + comp.get_skeletal_mesh_asset().get_name())
        except Exception as e:
            S["errors"].append("swap: " + str(e)[:160])

        try:
            fwd = actor.get_actor_forward_vector()
        except Exception:
            fwd = unreal.Vector(1.0, 0.0, 0.0)
        _state["fwd"] = fwd
        _state["anchor"] = anchor

        read_cloth_asset()
        export_textures()

        try:
            lp = unreal.Vector(anchor.x + 150.0, anchor.y - 120.0, anchor.z + 180.0)
            light = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.PointLight, lp, unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            c = light.point_light_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_intensity(9000.0)
            c.set_attenuation_radius(2500.0)
            c.set_light_color(unreal.LinearColor(1.0, 0.97, 0.92, 1.0))
            c.set_cast_shadows(False)
            _state["light"] = light
            _state["light_loc"] = lp
            S["notes"].append("key light at %s" % [round(lp.x), round(lp.y), round(lp.z)])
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

        label, dist, dz, yaw = SHOTS[i]
        anchor = _state["anchor"]
        fwd = _state["fwd"]

        if _state["settle"] == 0:
            th = math.radians(yaw)
            dx = fwd.x * math.cos(th) - fwd.y * math.sin(th)
            dy = fwd.x * math.sin(th) + fwd.y * math.cos(th)
            aim = unreal.Vector(anchor.x, anchor.y, anchor.z + dz)
            loc = unreal.Vector(aim.x + dx * dist, aim.y + dy * dist, aim.z)
            rot = unreal.MathLibrary.find_look_at_rotation(loc, aim)
            try:
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)\
                    .set_level_viewport_camera_info(loc, rot, "")
                S["notes"].append("%s cam=%s aim=%s" % (label,
                                  [round(loc.x), round(loc.y), round(loc.z)],
                                  [round(aim.x), round(aim.y), round(aim.z)]))
            except Exception as e:
                S["errors"].append("camera %s: %s" % (label, str(e)[:140]))
            try:
                if _state.get("light") is not None:
                    _state["light"].set_actor_location(
                        unreal.Vector(loc.x + 120.0, loc.y - 100.0, loc.z + 120.0), False, False)
            except Exception as e:
                S["errors"].append("light %s: %s" % (label, str(e)[:120]))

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
        elif _state["settle"] > 400:
            S["errors"].append("shot %s never appeared" % label)
            _state["shot"] = i + 1
            _state["settle"] = 0
        save()
        return

    if _state["phase"] == "flush":
        _state["settle"] += 1
        if _state["settle"] < 30:
            save()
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

    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
    L("tick callback registered")
except Exception:
    import traceback
    L("REGISTER FAILED:\n" + traceback.format_exc())
