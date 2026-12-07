"""w110_probe.py -- what does Unreal actually draw, and is the cloak culled from the outside?

THE QUESTION THIS ANSWERS, and why the previous twelve runs could not.

_staging/w107_fbx.json measured the SOURCE file in Blender: one 1.921 m mesh, 25 999 vertices, every
weight sum exactly 1.0, the face card centred at X = -0.001 m at head height, and a cloak that wraps
the body. Saved/shots/bfbx_v43_az*.png then RENDERED that file with no Unreal in the path, and it is
a coherent low-poly hooded cloak -- from the front it encloses the figure completely.

Unreal at component scale 1.0 draws something else: rods, flat panels and a sheet, with the body
visible through where the garment should be. Three things can produce that, and this run separates
them in one session because each has a different fix:

  (a) THE MATERIAL IS SINGLE-SIDED.  UMaterial::TwoSided defaults to false, so a cloak is drawn from
      the outside only; look at it from behind (or look *into* it) and the sheet vanishes and you see
      the metal body inside. That is exactly the "rods and planks" signature. GN_Cloth and GN_Face
      are both thin sheets, so both are exposed to it. Tested by SWAPPING IN A TWO-SIDED DUPLICATE
      MATERIAL at runtime -- the shipped assets are not edited, so the A/B is clean and repeatable.
  (b) THE CHAOS CLOTH'S RENDER REPLACES THE AUTHORED SECTION.  If a clothing asset is bound to
      section 2 the mesh renders the cloth's geometry, not the cloak that looks right in Blender.
      Tested by reading the binding and, visually, by hiding section 2 entirely.
  (c) THE MESH IS DRAWN BIGGER THAN ITS OWN SKELETON, i.e. the inverse bind matrices disagree with
      the pose. Tested by reading the component's RENDERED bounds against the bone positions in the
      same frame -- if the bounds are ~325 cm while root->head is 155 cm, that is the answer and the
      repair is a ref-skeleton sync, not an art pass.

AND ONE THING I GOT WRONG EARLIER, corrected here: the face card sits at Y -0.079..-0.026 in the
source, so the FRONT of the model is -Y. Every azimuth shot so far has been 0/90/225, none of which
is the front. The user's complaint is about the face, and I never photographed it. Azimuth 270 is
the front and it is the first shot in this plan.

Writes PNGs to Saved/shots/w110_*.png and facts to _staging/w110_probe.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w110_owner", None) is not None:
    unreal.log("[W110] second execution ignored")
    raise SystemExit
unreal._w110_owner = "w110_probe"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w110_probe.json"

MAT_CLOTH = "/Game/GN_Character/GN_Cloth"
MAT_FACE = "/Game/GN_Character/GN_Face"
MAT_METAL = "/Game/GN_Character/GN_Metal"
DUP_CLOTH = "/Game/GN_Character/GN_Cloth_2s"
DUP_FACE = "/Game/GN_Character/GN_Face_2s"

PAWN_Z = 101.28
DIST = 500.0
SCALE = 1.0

S = {"frame": 0, "phase": "boot", "errors": [], "materials": {}, "dups": {},
     "bounds": {}, "shots": [], "scale": None, "bones": {}, "sections": {},
     "clothing": {}}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None,
       "m_cloth": None, "m_face": None, "m2_cloth": None, "m2_face": None}


def L(m):
    unreal.log("[W110] " + str(m))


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


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def read_material(path, key):
    """Is this material drawn from both sides, and what does it blend?"""
    info = {"path": path}
    try:
        m = unreal.EditorAssetLibrary.load_asset(path)
        if m is None:
            info["loaded"] = False
            return info
        info["loaded"] = True
        info["class"] = m.get_class().get_name()
        for prop in ("two_sided", "blend_mode", "shading_model"):
            try:
                v = m.get_editor_property(prop)
                info[prop] = str(v)
            except Exception as e:
                info[prop] = "err " + str(e)[:80]
        S["materials"][key] = info
    except Exception as e:
        info["fatal"] = str(e)[:150]
        S["materials"][key] = info
    return info


def make_two_sided(src, dest, key):
    """Duplicate a material and switch TwoSided on the COPY. The shipped asset is untouched."""
    out = {}
    try:
        eal = unreal.EditorAssetLibrary
        if eal.does_asset_exist(dest):
            eal.delete_asset(dest)
        dup = eal.duplicate_asset(src, dest)
        out["duplicated"] = dup is not None
        if dup is None:
            S["dups"][key] = out
            return None
        out["class"] = dup.get_class().get_name()
        try:
            out["two_sided_before"] = str(dup.get_editor_property("two_sided"))
        except Exception as e:
            out["two_sided_before"] = "err " + str(e)[:80]
        try:
            dup.set_editor_property("two_sided", True)
            out["set"] = True
        except Exception as e:
            out["set"] = "err " + str(e)[:140]
        try:
            out["two_sided_after"] = str(dup.get_editor_property("two_sided"))
        except Exception as e:
            out["two_sided_after"] = "err " + str(e)[:80]
        try:
            out["saved"] = eal.save_loaded_asset(dup)
        except Exception as e:
            out["saved"] = "err " + str(e)[:120]
        S["dups"][key] = out
        return dup
    except Exception as e:
        import traceback
        out["fatal"] = traceback.format_exc()[-300:]
        S["dups"][key] = out
        return None


def force_view(pc, pawn):
    try:
        pc.set_view_target_with_blend(pawn, 0.0)
        vt = pc.get_view_target()
        return vt.get_class().get_name() if vt else None
    except Exception as e:
        S["errors"].append("force_view: " + str(e)[:120])
        return "err"


def cam_loc(pc):
    try:
        mgr = unreal.GameplayStatics.get_player_camera_manager(pc.get_world(), 0)
        return v3(mgr.get_camera_location())
    except Exception:
        return None


def fill_light(pawn, on):
    try:
        comps = pawn.get_components_by_class(unreal.SpotLightComponent)
        if not comps:
            return
        c = comps[0]
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_visibility(True)
        c.set_attenuation_radius(5000.0)
        c.set_inner_cone_angle(50.0)
        c.set_outer_cone_angle(85.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(6000.0 if on else 0.0)
    except Exception as e:
        S["errors"].append("fill_light: " + str(e)[:120])


def stand(pawn, pc, target, azimuth_deg, dist, aim_z):
    a = math.radians(azimuth_deg)
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pitch = math.degrees(math.atan2((target[2] + aim_z) - (PAWN_Z + 58.0), dist))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    return [round(px, 1), round(py, 1)]


def bone_reads(comp):
    out = {}
    for b in ("root", "head", "foot_l", "hand_l"):
        try:
            out[b] = v3(comp.get_socket_location(b))
        except Exception:
            pass
    if isinstance(out.get("root"), list) and isinstance(out.get("head"), list):
        out["_head_above_root_cm"] = round(out["head"][2] - out["root"][2], 2)
    return out


def rendered_bounds(comp):
    """What the renderer thinks the component occupies -- the number a skeleton cannot lie about."""
    out = {}
    for prop in ("bounds", "bounds_origin", "bounds_extent", "cached_bounds"):
        try:
            v = comp.get_editor_property(prop)
            out[prop] = str(v)
        except Exception as e:
            out[prop] = "err " + str(e)[:90]
    return out


def section_info(comp):
    out = {}
    try:
        mesh = comp.get_skeletal_mesh_asset()
        out["asset"] = mesh.get_path_name()
        try:
            arr = mesh.get_editor_property("mesh_clothing_assets")
            out["clothing_count"] = len(arr) if arr is not None else 0
            out["clothing"] = [c.get_path_name() for c in arr] if arr else []
        except Exception as e:
            out["clothing"] = "err " + str(e)[:110]
        for i in range(4):
            try:
                m = mesh.get_material(i)
                out["section_%d_material" % i] = m.get_path_name() if m else None
            except Exception as e:
                out["section_%d_material" % i] = "err " + str(e)[:80]
    except Exception as e:
        out["fatal"] = str(e)[:150]
    return out


def apply_materials(comp, cloth, face):
    try:
        if cloth is not None:
            comp.set_material(2, cloth)
        if face is not None:
            comp.set_material(0, face)
        return True
    except Exception as e:
        S["errors"].append("set_material: " + str(e)[:160])
        return False


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        try:
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            name = w.get_name() if w else None
            S["editor_world"] = name
            if not name or "L_ParkNight" not in name:
                S["errors"].append("WRONG MAP: " + str(name))
                _st["phase"] = "failed"
                save()
                return
        except Exception:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
            _st["phase"] = "failed"
            save()
            return
        _st["phase"] = "materials"
        save()
        return

    if _st["phase"] == "materials":
        read_material(MAT_CLOTH, "GN_Cloth")
        read_material(MAT_FACE, "GN_Face")
        read_material(MAT_METAL, "GN_Metal")
        L("MATERIALS " + json.dumps(S["materials"], default=str)[:700])
        _st["m2_cloth"] = make_two_sided(MAT_CLOTH, DUP_CLOTH, "cloth")
        _st["m2_face"] = make_two_sided(MAT_FACE, DUP_FACE, "face")
        L("DUPS " + json.dumps(S["dups"], default=str)[:700])
        try:
            _st["m_cloth"] = unreal.EditorAssetLibrary.load_asset(MAT_CLOTH)
            _st["m_face"] = unreal.EditorAssetLibrary.load_asset(MAT_FACE)
        except Exception as e:
            S["errors"].append("reload mats: " + str(e)[:120])
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            _st["phase"] = "find"
        except Exception as e:
            S["errors"].append("begin_play: " + str(e)[:150])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        world = gw()
        if world is None:
            save()
            return
        threat = None
        try:
            for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
                try:
                    if "Threat" in a.get_class().get_name():
                        threat = a
                        break
                except Exception:
                    continue
        except Exception as e:
            S["errors"].append("actors: " + str(e)[:150])
        comp = None
        pawn = pc = None
        if threat is not None:
            comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
            comp = comps[0] if comps else None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
        if threat is None or comp is None or pawn is None or pc is None:
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
        try:
            comp.set_relative_scale3d(unreal.Vector(SCALE, SCALE, SCALE))
            S["scale"] = [SCALE, SCALE, SCALE]
        except Exception as e:
            S["errors"].append("set scale: " + str(e)[:120])
        S["bones"] = bone_reads(comp)
        S["bounds"] = rendered_bounds(comp)
        S["sections"] = section_info(comp)
        L("BONES " + json.dumps(S["bones"], default=str))
        L("BOUNDS " + json.dumps(S["bounds"], default=str))
        L("SECTIONS " + json.dumps(S["sections"], default=str)[:600])
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        force_view(_st["pc"], _st["pawn"])
        if _st["n"] >= 45:
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    # label, material set, azimuth, distance, aim_z, hide_sections
    PLAN = [
        ("orig_front270", "orig", 270.0, DIST, 90.0, []),
        ("orig_side000", "orig", 0.0, DIST, 90.0, []),
        ("ts_front270", "twosided", 270.0, DIST, 90.0, []),
        ("ts_side000", "twosided", 0.0, DIST, 90.0, []),
        ("ts_back090", "twosided", 90.0, DIST, 90.0, []),
        ("ts_head", "twosided", 270.0, 160.0, 155.0, []),
        ("metal_front270", "twosided", 270.0, DIST, 90.0, [2, 0]),
    ]

    if _st["phase"] == "shoot":
        if _st["i"] >= len(PLAN):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        label, matset, az, dist, aim_z, hide = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            if matset == "twosided":
                apply_materials(_st["comp"], _st["m2_cloth"], _st["m2_face"])
            else:
                apply_materials(_st["comp"], _st["m_cloth"], _st["m_face"])
            # section visibility: 0=Face 1=Metal 2=Cloth
            for s in range(3):
                try:
                    _st["comp"].show_material_section(s, s, s not in hide, 0)
                except Exception as e:
                    S["errors"].append("show_section %d: %s" % (s, str(e)[:100]))
            force_view(_st["pc"], _st["pawn"])
            fill_light(_st["pawn"], True)
        stand(_st["pawn"], _st["pc"], loc, az, dist, aim_z)
        _st["wait"] += 1
        if _st["wait"] < 16:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w110_" + label + ".png")
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w110_" + label, "png": png, "matset": matset,
                               "azimuth": az, "dist": dist, "aim_z": aim_z,
                               "hide_sections": hide,
                               "cam_loc": cam_loc(_st["pc"]), "threat_loc": loc,
                               "bones": bone_reads(_st["comp"]),
                               "bounds": rendered_bounds(_st["comp"]),
                               "frame": f})
            L("SHOT %s" % label)
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        _st["i"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 30:
            save()
            return
        try:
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
    S["notes"] = ["tick callback registered"]
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
