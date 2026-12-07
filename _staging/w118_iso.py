"""w118_iso.py -- separate the three sections at the corrected scale, and read the cloth census.

WHY. w117 photographed the reimported asset (325.107 -> 192.054 cm) and the figure now reads as a
hooded garment instead of a lattice. Two things are still unexplained, and neither can be argued from
a single frame:

  1. the SOURCE front (Saved/shots/bfbx_v43_az270.png) shows an OPEN cape: two panels at the sides,
     the metal spine rings, pelvis and one leg visible through a V from the collar down. Unreal at
     270 deg shows a CLOSED white cone. Either the cloak is closed at runtime or the metal body
     inside it is not rendering where the source says it is.
  2. whether the Chaos cloth contributes any RENDERED geometry at all. Its census reported
     `render_verts=0` on 2026-10-04, i.e. a cloth asset that simulates but draws nothing; if that is
     still true the visible garment is the authored section and the cloth can be judged separately.

So this run isolates sections the way w105 did (show_material_section) but at scale 1.0 on the
corrected asset, and reads CensusClothAsset in the same session:

   0 = GN_Face   1 = GN_Metal   2 = GN_Cloth

Shots: whole figure front/side, cloak only front/side, body only front, face+body only front, and a
head close-up aimed at the face card's own world height (mesh-local 1.63 m -> world ~183 cm, so
aim_z = 183 - 116 = 67).

Writes Saved/shots/w118_*.png and _staging/w118_iso.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w118_owner", None) is not None:
    unreal.log("[W118] second execution ignored")
    raise SystemExit
unreal._w118_owner = "w118_iso"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w118_iso.json"
PAWN_Z = 101.28
SCALE = 1.0
CLOTH = "/Game/GN_Character/CA_GN_Cloak"

S = {"frame": 0, "phase": "boot", "errors": [], "shots": [], "bones": {}, "census": {}}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None}


def L(m):
    unreal.log("[W118] " + str(m))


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


def fill_light(pawn, on):
    try:
        comps = pawn.get_components_by_class(unreal.SpotLightComponent)
        if not comps:
            return
        c = comps[0]
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_visibility(True)
        c.set_attenuation_radius(5000.0)
        c.set_inner_cone_angle(48.0)
        c.set_outer_cone_angle(85.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(6000.0 if on else 0.0)
    except Exception as e:
        S["errors"].append("fill_light: " + str(e)[:120])


def stand(pawn, pc, target, az_in, dist, aim_z):
    a = math.radians(az_in)
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pitch = math.degrees(math.atan2((target[2] + aim_z) - (PAWN_Z + 58.0), dist))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


def bone_reads(comp):
    out = {}
    for b in ("root", "head", "hand_l", "foot_l"):
        try:
            out[b] = v3(comp.get_socket_location(b))
        except Exception:
            pass
    if isinstance(out.get("root"), list) and isinstance(out.get("head"), list):
        out["_head_above_root_cm"] = round(out["head"][2] - out["root"][2], 2)
    return out


# label, azimuth, distance, aim_z, hidden section indices
PLAN = [
    ("full_front270", 270.0, 300.0, 80.0, []),
    ("cloak_front270", 270.0, 300.0, 80.0, [0, 1]),
    ("body_front270", 270.0, 300.0, 80.0, [2]),
    ("full_side000", 0.0, 300.0, 80.0, []),
    ("cloak_side000", 0.0, 300.0, 80.0, [0, 1]),
    ("body_side000", 0.0, 300.0, 80.0, [2]),
    ("head_full270", 270.0, 110.0, 67.0, []),
]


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
            try:
                S["census"] = str(unreal.GNClothAuthorLibrary.census_cloth_asset(CLOTH))[:2500]
                L("CENSUS " + S["census"][:800])
            except Exception as e:
                S["census_error"] = str(e)[:300]
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            _st["phase"] = "find"
        except Exception:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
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
        except Exception as e:
            S["errors"].append("set scale: " + str(e)[:120])
        S["bones"] = bone_reads(comp)
        L("BONES " + json.dumps(S["bones"], default=str))
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        try:
            _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
        except Exception:
            pass
        if _st["n"] >= 45:
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["i"] >= len(PLAN):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        label, az, dist, aim_z, hide = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            for s in range(3):
                try:
                    _st["comp"].show_material_section(s, s, s not in hide, 0)
                except Exception as e:
                    S["errors"].append("show %d: %s" % (s, str(e)[:110]))
            try:
                _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
            except Exception:
                pass
            fill_light(_st["pawn"], True)
        stand(_st["pawn"], _st["pc"], loc, az, dist, aim_z)
        _st["wait"] += 1
        if _st["wait"] < 16:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w118_" + label + ".png")
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w118_" + label, "png": png, "azimuth": az,
                               "dist": dist, "aim_z": aim_z, "hidden": hide,
                               "threat_loc": loc, "frame": f})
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
            for s in range(3):
                _st["comp"].show_material_section(s, s, True, 0)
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
