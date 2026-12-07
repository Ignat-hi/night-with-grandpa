"""w99_paint.py -- paint each MATERIAL SECTION of Grandpa a flat unlit colour, in PIE.

WHY. Two artifacts are on screen at once and both are silhouettes: a black blade above his
head and a face-shaped card sitting off to his right, at both the OLD and the NEW model, so
neither is explained by the cloth constraint change alone. A black shape on a black sky
cannot say WHICH geometry it is.

Gerhard's rule for this project is that a claim needs an instrument, so this is the
instrument: section 0 (GN_Face) becomes red, section 1 (GN_Metal) green, section 2
(GN_Cloth) blue, unlit, so every pixel in the frame names the geometry that drew it.

The cloth's render material lives on the CLOTH ASSET, not on the component section, so
section 2's colour only paints the mesh's own cloak geometry; the simulated cloak is shot
twice, with the simulation on and off, which is the same A/B w99_shots.py makes.

Writes PNGs to Saved/shots and facts to _staging/w99_paint.json. Judges nothing.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w99_paint_owner", None) is not None:
    unreal.log("[W99PAINT] second execution ignored")
    raise SystemExit
unreal._w99_paint_owner = "w99_paint"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w99_paint.json"
PKG = "/Game/GN_Debug"

PIN = (0.0, -680.0, 116.0)
PAWN_Z = 101.28
FRAMES = 100

# (label, angle, dist, cloth sim on?)
SHOTS = [
    ("paint_full", 0.0, 400.0, True),
    ("paint_torso", 0.0, 180.0, True),
    ("paint_head", 0.0, 110.0, True),
    ("paint_side", 90.0, 220.0, True),
    ("paint_full_nocloth", 0.0, 400.0, False),
    ("paint_head_nocloth", 0.0, 110.0, False),
]

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [],
     "materials": {}, "sections": []}
_st = {"phase": "boot", "settle": 0, "shot": 0, "hold": 0, "busy": False,
       "threat": None, "pawn": None, "pc": None, "light": None, "cloth_on": None,
       "switch_wait": 0, "mats": None}


def L(m):
    unreal.log("[W99PAINT] " + str(m))


def save():
    try:
        S["phase"] = _st["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def gw():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    except Exception as e:
        S["errors"].append("get_game_world: " + str(e)[:150])
        return None


def make_flat(name, rgb):
    """A new unlit emissive material, so the colour IS the geometry index."""
    path = PKG + "/" + name
    try:
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            return unreal.EditorAssetLibrary.load_asset(path)
        at = unreal.AssetToolsHelpers.get_asset_tools()
        mat = at.create_asset(name, PKG, unreal.Material, unreal.MaterialFactoryNew())
        if mat is None:
            S["errors"].append("create_asset null: " + name)
            return None
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        mel = unreal.MaterialEditingLibrary
        expr = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -350, 0)
        expr.set_editor_property("parameter_name", "Tint")
        expr.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
        mel.connect_material_property(expr, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(mat)
        unreal.EditorAssetLibrary.save_loaded_asset(mat)
        S["materials"][name] = path
        return mat
    except Exception as e:
        S["errors"].append("make_flat %s: %s" % (name, str(e)[:180]))
        return None


def find_threat(world):
    try:
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    return a
            except Exception:
                continue
    except Exception as e:
        S["errors"].append("actors: " + str(e)[:150])
    return None


def skel_comp(threat):
    try:
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        return comps[0] if comps else None
    except Exception as e:
        S["errors"].append("skel comp: " + str(e)[:120])
        return None


def census_sections(comp):
    """Section count and each section's material, read from the live component."""
    out = []
    try:
        mesh = comp.get_skeletal_mesh_asset()
        S["mesh_asset"] = mesh.get_path_name() if mesh else None
    except Exception as e:
        S["errors"].append("mesh asset: " + str(e)[:120])
        mesh = None
    try:
        n = comp.get_num_materials()
        for i in range(n):
            entry = {"index": i}
            try:
                m = comp.get_material(i)
                entry["material"] = m.get_path_name() if m else None
            except Exception as e:
                entry["material"] = "ERR " + str(e)[:80]
            out.append(entry)
    except Exception as e:
        S["errors"].append("num materials: " + str(e)[:120])
    return out


def paint(comp, mats):
    """Assign red/green/blue to sections 0/1/2."""
    names = ("M_GN_FlatRed", "M_GN_FlatGreen", "M_GN_FlatBlue")
    done = []
    for i, key in enumerate(names):
        m = mats.get(key)
        if m is None:
            continue
        try:
            comp.set_material(i, m)
            done.append({"section": i, "material": m.get_path_name()})
        except Exception as e:
            S["errors"].append("set_material %d: %s" % (i, str(e)[:140]))
    return done


def set_cloth(world, on):
    """Toggle the simulation AND read the cvar back, because w99_shots.py proved that a
    toggle which logs nothing and changes nothing is indistinguishable from a toggle that
    worked on geometry that was never simulated."""
    try:
        unreal.SystemLibrary.execute_console_command(world, "p.ClothPhysics %d" % (1 if on else 0))
        got = "?"
        try:
            got = str(unreal.SystemLibrary.get_console_variable_string_value("p.ClothPhysics"))
        except Exception as e:
            got = "read-err " + str(e)[:60]
        S.setdefault("cloth_toggles", []).append({"want": on, "readback": got})
        L("p.ClothPhysics -> %s (readback %s)" % (on, got))
        return True
    except Exception as e:
        S["errors"].append("console: " + str(e)[:150])
        return False


def fill_light(pawn, on):
    if _st["light"] is None:
        try:
            comps = pawn.get_components_by_class(unreal.SpotLightComponent)
            if not comps:
                return
            c = comps[0]
            c.set_mobility(unreal.ComponentMobility.MOVABLE)
            c.set_visibility(True)
            c.set_attenuation_radius(6000.0)
            c.set_inner_cone_angle(40.0)
            c.set_outer_cone_angle(70.0)
            c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
            _st["light"] = c
        except Exception as e:
            S["errors"].append("light: " + str(e)[:150])
            return
    try:
        _st["light"].set_visibility(bool(on))
        _st["light"].set_intensity(1800.0 if on else 0.0)
    except Exception:
        pass


def place(pawn, pc, angle, dist):
    a = math.radians(angle)
    pawn.set_actor_location(unreal.Vector(PIN[0] + math.cos(a) * dist,
                                          PIN[1] + math.sin(a) * dist, PAWN_Z), False, False)
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=(angle + 180.0) % 360.0))


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        try:
            _st["mats"] = {
                "M_GN_FlatRed": make_flat("M_GN_FlatRed", (1.0, 0.0, 0.0)),
                "M_GN_FlatGreen": make_flat("M_GN_FlatGreen", (0.0, 1.0, 0.0)),
                "M_GN_FlatBlue": make_flat("M_GN_FlatBlue", (0.0, 0.35, 1.0)),
            }
            S["mats_ok"] = {k: (v is not None) for k, v in _st["mats"].items()}
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            name = w.get_name() if w else None
            S["editor_world"] = name
            if not name or "L_ParkNight" not in name:
                S["errors"].append("WRONG MAP: " + str(name))
                _st["phase"] = "failed"
                save()
                return
            les.editor_request_begin_play()
            _st["phase"] = "find"
        except Exception as e:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-400:])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        world = gw()
        if world is None:
            save()
            return
        pawn = pc = None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
        threat = find_threat(world)
        if pawn is None or pc is None or threat is None:
            save()
            return
        comp = skel_comp(threat)
        if comp is not None:
            S["sections"] = census_sections(comp)
            S["painted"] = paint(comp, _st["mats"] or {})
        S["map_name"] = world.get_name()
        _st.update({"threat": threat, "pawn": pawn, "pc": pc, "comp": comp})
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        if _st["settle"] >= FRAMES:
            _st["phase"] = "shoot"
            _st["shot"] = 0
            _st["hold"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["shot"] >= len(SHOTS):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        label, angle, dist, want_cloth = SHOTS[_st["shot"]]
        world = gw()
        if _st["cloth_on"] != want_cloth:
            if set_cloth(world, want_cloth):
                _st["cloth_on"] = want_cloth
                _st["switch_wait"] = 0
            save()
            return
        if _st["switch_wait"] < 25:
            _st["switch_wait"] += 1
            save()
            return

        _st["threat"].set_actor_location(unreal.Vector(PIN[0], PIN[1], PIN[2]), False, False)
        place(_st["pawn"], _st["pc"], angle, dist)
        fill_light(_st["pawn"], True)
        _st["hold"] += 1
        if _st["hold"] < 30:
            save()
            return
        if _st.get("busy"):
            return
        png = os.path.join(OUT, "w99p_%s_f%d.png" % (label, f))
        _st["shot"] += 1
        _st["hold"] = 0
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            cam = None
            try:
                pcm = unreal.GameplayStatics.get_player_camera_manager(_st["pc"].get_world(), 0)
                cam = pcm.get_camera_location()
            except Exception:
                pass
            b = {}
            try:
                o, ext = _st["threat"].get_actor_bounds(False)
                b = {"extent": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)]}
            except Exception:
                pass
            S["shots"].append({"label": label, "png": png, "dist": dist, "angle": angle,
                               "cloth": want_cloth, "bounds": b,
                               "cam": [round(cam.x, 1), round(cam.y, 1), round(cam.z, 1)] if cam else None})
            L("SHOT " + png)
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 40:
            save()
            return
        try:
            w = gw()
            if w is not None:
                set_cloth(w, True)
            fill_light(_st["pawn"], False)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:150])
        _st["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    S["notes"].append("tick callback registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
