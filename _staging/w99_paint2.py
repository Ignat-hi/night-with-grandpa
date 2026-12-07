"""w99_paint2.py -- isolate Grandpa's three material sections, with readbacks that prove it.

WHY A SECOND ATTEMPT. w99_paint.py built three materials from scratch and every one of them
rendered as the same flat khaki, which is the signature of `connect_material_property`
returning False on a pin-name miss with no diagnostic (this project has been bitten by exactly
that on TextureSampleParameter2D's coordinate pin). It reported no error because there was
none to report: the call returns a bare bool and the caller has to look.

So this run uses the tools that cannot fail silently:
  * `set_material(i, MIC)` on a MaterialInstanceConstant of /Engine/BasicShapes/BasicShapeMaterial
    with its `Color` vector parameter set, and the value READ BACK with
    get_vector_parameter_value AND the component's own get_material(i) re-read after the write;
  * `show_material_section(...)` to draw ONE section at a time where the API exists, which is
    the only way to see a single section's geometry against the sky with no material guessing.

Writes PNGs to Saved/shots and facts to _staging/w99_paint2.json. Judges nothing.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w99_paint2_owner", None) is not None:
    unreal.log("[W99P2] second execution ignored")
    raise SystemExit
unreal._w99_paint2_owner = "w99_paint2"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w99_paint2.json"
PKG = "/Game/GN_Debug"
BASE = "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"

PIN = (0.0, -680.0, 116.0)
PAWN_Z = 101.28
FRAMES = 90

# phase A: flat colours on all sections.  phase B: one section visible at a time.
SHOTS = [
    ("color_full", 0.0, 400.0, "all"),
    ("color_torso", 0.0, 180.0, "all"),
    ("color_head", 0.0, 110.0, "all"),
    ("only_face", 0.0, 180.0, "s0"),
    ("only_metal", 0.0, 180.0, "s1"),
    ("only_cloth_geo", 0.0, 180.0, "s2"),
    ("only_face_far", 0.0, 400.0, "s0"),
]

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [],
     "mi": {}, "section_api": {}, "readbacks": []}
_st = {"phase": "boot", "settle": 0, "shot": 0, "hold": 0, "busy": False,
       "threat": None, "pawn": None, "pc": None, "light": None, "comp": None, "mi": None}


def L(m):
    unreal.log("[W99P2] " + str(m))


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


def make_mic(name, rgb):
    """A MaterialInstanceConstant of the engine's BasicShapeMaterial with Color set."""
    path = PKG + "/" + name
    try:
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            mic = unreal.EditorAssetLibrary.load_asset(path)
        else:
            base = unreal.EditorAssetLibrary.load_asset(BASE)
            if base is None:
                S["errors"].append("base material missing: " + BASE)
                return None
            at = unreal.AssetToolsHelpers.get_asset_tools()
            mic = at.create_asset(name, PKG, unreal.MaterialInstanceConstant,
                                  unreal.MaterialInstanceConstantFactoryNew())
            if mic is None:
                S["errors"].append("create_asset null: " + name)
                return None
            unreal.MaterialEditingLibrary.set_material_instance_parent(mic, base)
            unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
                mic, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
            unreal.EditorAssetLibrary.save_loaded_asset(mic)
        # READBACK -- the whole point of this file.
        got = None
        try:
            got = unreal.MaterialEditingLibrary.get_material_instance_vector_parameter_value(mic, "Color")
            got = [round(got.r, 3), round(got.g, 3), round(got.b, 3), round(got.a, 3)]
        except Exception as e:
            got = "readback-err " + str(e)[:80]
        S["mi"][name] = {"path": path, "color_readback": got, "wanted": list(rgb)}
        return mic
    except Exception as e:
        S["errors"].append("make_mic %s: %s" % (name, str(e)[:200]))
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


def read_section_materials(comp, tag):
    out = []
    try:
        for i in range(comp.get_num_materials()):
            m = comp.get_material(i)
            out.append({"i": i, "material": m.get_path_name() if m else None})
    except Exception as e:
        out.append({"error": str(e)[:120]})
    S["readbacks"].append({"at": tag, "sections": out})
    return out


def apply_colors(comp, mi):
    ok = []
    for i, key in enumerate(("MI_GN_Red", "MI_GN_Green", "MI_GN_Blue")):
        m = (mi or {}).get(key)
        if m is None:
            continue
        try:
            comp.set_material(i, m)
            ok.append(i)
        except Exception as e:
            S["errors"].append("set_material %d: %s" % (i, str(e)[:140]))
    return ok


def probe_section_api(comp):
    """Does this build expose section visibility to Python? Record the answer either way."""
    res = {}
    for fn in ("show_material_section", "set_material", "get_num_sections",
               "get_num_materials", "get_material"):
        res[fn] = hasattr(comp, fn)
    S["section_api"] = res
    return res


def isolate(comp, which):
    """Draw one section, or all. Uses show_material_section where it exists."""
    if not hasattr(comp, "show_material_section"):
        return "no-api"
    try:
        want = {"all": None, "s0": 0, "s1": 1, "s2": 2}.get(which)
        for s in range(comp.get_num_materials()):
            comp.show_material_section(s, s, want is None or s == want, 0)
        return "ok"
    except Exception as e:
        return "err " + str(e)[:140]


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
        _st["light"].set_intensity(4000.0 if on else 0.0)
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
            mi = {
                "MI_GN_Red": make_mic("MI_GN_Red", (1.0, 0.02, 0.02)),
                "MI_GN_Green": make_mic("MI_GN_Green", (0.02, 1.0, 0.02)),
                "MI_GN_Blue": make_mic("MI_GN_Blue", (0.05, 0.25, 1.0)),
            }
            _st["mi"] = mi
            S["mi_ok"] = {k: (v is not None) for k, v in mi.items()}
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
            S["section_api"] = probe_section_api(comp)
            read_section_materials(comp, "before")
            S["painted_sections"] = apply_colors(comp, _st["mi"])
            read_section_materials(comp, "after_paint")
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
        label, angle, dist, which = SHOTS[_st["shot"]]
        _st["threat"].set_actor_location(unreal.Vector(PIN[0], PIN[1], PIN[2]), False, False)
        place(_st["pawn"], _st["pc"], angle, dist)
        fill_light(_st["pawn"], True)
        iso = isolate(_st["comp"], which)
        _st["hold"] += 1
        if _st["hold"] < 25:
            save()
            return
        if _st.get("busy"):
            return
        png = os.path.join(OUT, "w99p2_%s_f%d.png" % (label, f))
        _st["shot"] += 1
        _st["hold"] = 0
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": label, "png": png, "dist": dist, "which": which,
                               "isolate_result": iso, "frame": f})
            L("SHOT %s which=%s iso=%s" % (png, which, iso))
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 30:
            save()
            return
        try:
            read_section_materials(_st["comp"], "end")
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
