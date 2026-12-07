"""w74_look2.py -- round 2 of the Grandpa render: scale, night look, and the
textures themselves.

ROUND 1 MEASURED: the character renders as a white cloth hood that covers the
whole body and hides the face; from 180 cm the camera is INSIDE it. Nothing in
that run showed whether the white is the material's texture or its absence.

ROUND 2 asks four questions and answers each with an artefact:
  1. What does he look like at 600 cm - i.e. how big is the cloak relative to a
     body and to the park?                       -> v43_front_600 / side / back
  2. What does the PLAYER see at night, with no key light?  -> *_ambient
  3. Is the sheet part of GN_Grandpa_v43 or is it the separately-bound Chaos
     Cloth asset?                               -> orig_front_600 (original mesh)
  4. Is the cloth texture actually white?       -> exported PNGs of
     antag_face_4k / T_GNCloth_BaseColor_Dark / T_GNMetal_BaseColor
"""

import unreal
import os
import json
import math

OUT = r"E:/GNight/Saved/shots"
TEXOUT = r"E:/GNight/Saved/shots/tex"
REPORT = r"E:/GNight/_staging/w74_look2.json"
V43 = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"

S = {"notes": [], "errors": [], "shots": [], "exports": [], "phase": "boot"}

# (label, distance_cm, height_offset_cm, yaw_offset_deg, light_on, use_original_mesh)
SHOTS = [
    ("v43_front_600",        600.0,  0.0,   0.0, True,  False),
    ("v43_front_600_ambient", 600.0, 0.0,   0.0, False, False),
    ("v43_side_600",         600.0,  0.0,  90.0, True,  False),
    ("v43_back_600",         600.0,  0.0, 180.0, True,  False),
    ("v43_head_600",         600.0, 40.0,   0.0, True,  False),
    ("orig_front_600",       600.0,  0.0,   0.0, True,  True),
]

_state = {"phase": "boot", "frame": 0, "shot": 0, "settle": 0}


def L(m):
    unreal.log("[W74L2] " + str(m))


def save():
    try:
        S["phase"] = _state["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def export_textures():
    names = ["antag_face_4k", "antag_eye_mask_4k",
             "T_GNCloth_BaseColor_Dark", "T_GNCloth_Normal", "T_GNCloth_ORM",
             "T_GNMetal_BaseColor", "T_GNMetal_Normal", "T_GNMetal_ORM"]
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
        else:
            S["notes"].append("texture not found: " + n)

    if not found:
        S["errors"].append("no texture paths resolved")
        return
    S["notes"].append("exporting %d textures" % len(found))
    try:
        unreal.EditorAssetLibrary.make_directory(TEXOUT)
    except Exception:
        pass
    try:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        tools.export_assets(found, TEXOUT)
        for p in found:
            base = p.split(".")[-1]
            png = os.path.join(TEXOUT, base + ".png")
            S["exports"].append({"asset": p, "png": png, "exists": os.path.exists(png)})
        S["notes"].append("AssetTools.export_assets returned")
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

        comps = list(actor.get_components_by_class(unreal.SkeletalMeshComponent))
        if not comps:
            S["errors"].append("no SkeletalMeshComponent")
            _state["phase"] = "failed"
            save()
            return
        comp = comps[0]
        _state["actor"] = actor
        _state["comp"] = comp
        _state["orig_mesh_name"] = comp.get_skeletal_mesh_asset().get_name()
        S["notes"].append("editor mesh before swap: " + _state["orig_mesh_name"])

        try:
            v43 = unreal.load_asset(V43)
            comp.set_skeletal_mesh(v43)
            S["notes"].append("swapped to " + comp.get_skeletal_mesh_asset().get_name())
        except Exception as e:
            S["errors"].append("swap: " + str(e)[:160])

        loc = actor.get_actor_location()
        _state["actor_loc"] = loc
        _state["fwd"] = actor.get_actor_forward_vector()
        _state["aim"] = unreal.Vector(loc.x, loc.y, loc.z + 70.0)
        S["notes"].append("aim = actor + 70 cm = %s" % [round(_state["aim"].x), round(_state["aim"].y), round(_state["aim"].z)])

        # Temp key light, off to one side so the shape reads instead of flat fill.
        try:
            lp = unreal.Vector(loc.x + 200.0, loc.y - 150.0, loc.z + 200.0)
            light = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.PointLight, lp, unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
            c = light.point_light_component
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_intensity(12000.0)
            c.set_attenuation_radius(3000.0)
            c.set_light_color(unreal.LinearColor(1.0, 0.97, 0.92, 1.0))
            c.set_cast_shadows(False)
            _state["light"] = light
            _state["light_loc"] = lp
            S["notes"].append("key light at %s intensity 12000 cd" % [round(lp.x), round(lp.y), round(lp.z)])
        except Exception as e:
            S["errors"].append("light: " + str(e)[:200])

        export_textures()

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

        label, dist, dz, yaw, light_on, use_orig = SHOTS[i]
        aim = _state["aim"]
        fwd = _state["fwd"]

        if _state["settle"] == 0:
            th = math.radians(yaw)
            dx = fwd.x * math.cos(th) - fwd.y * math.sin(th)
            dy = fwd.x * math.sin(th) + fwd.y * math.cos(th)
            loc = unreal.Vector(aim.x + dx * dist, aim.y + dy * dist, aim.z + dz)
            rot = unreal.MathLibrary.find_look_at_rotation(loc, aim)
            try:
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)\
                    .set_level_viewport_camera_info(loc, rot, "")
                S["notes"].append("%s cam=%s" % (label, [round(loc.x), round(loc.y), round(loc.z)]))
            except Exception as e:
                S["errors"].append("camera %s: %s" % (label, str(e)[:140]))

            # Light on/off is a distance, not a visibility flag: a moved light is
            # one property write, while hiding an actor needs a different API in
            # this build (measured: set_actor_hidden_in_game does not affect the
            # editor viewport).
            try:
                if _state.get("light") is not None:
                    if light_on:
                        _state["light"].set_actor_location(_state["light_loc"], False, False)
                    else:
                        _state["light"].set_actor_location(
                            unreal.Vector(0.0, 0.0, -500000.0), False, False)
            except Exception as e:
                S["errors"].append("light %s: %s" % (label, str(e)[:120]))

            # Swap mesh for the last shot, so the sheet can be attributed to
            # v43 or to the separately bound cloth asset.
            try:
                if use_orig and _state.get("orig_mesh_name"):
                    om = unreal.load_asset("/Game/GN_Character/%s.%s"
                                           % (_state["orig_mesh_name"], _state["orig_mesh_name"]))
                    if om is not None:
                        _state["comp"].set_skeletal_mesh(om)
                        S["notes"].append("%s uses ORIGINAL mesh %s" % (label, _state["orig_mesh_name"]))
                elif not use_orig:
                    v43 = unreal.load_asset(V43)
                    if v43 is not None:
                        _state["comp"].set_skeletal_mesh(v43)
            except Exception as e:
                S["errors"].append("mesh switch %s: %s" % (label, str(e)[:140]))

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
                S["notes"].append("key light destroyed")
        except Exception as e:
            S["errors"].append("destroy light: " + str(e)[:120])
        try:
            om = _state.get("orig_mesh_name")
            if om:
                m = unreal.load_asset("/Game/GN_Character/%s.%s" % (om, om))
                if m is not None:
                    _state["comp"].set_skeletal_mesh(m)
                    S["notes"].append("restored original mesh " + om)
        except Exception as e:
            S["errors"].append("restore mesh: " + str(e)[:120])
        _state["phase"] = "done"
        L("DONE shots=%d exports=%d errors=%d"
          % (len(S["shots"]), len(S["exports"]), len(S["errors"])))
        save()
        return

    save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
    L("tick callback registered")
except Exception:
    import traceback
    L("REGISTER FAILED:\n" + traceback.format_exc())
