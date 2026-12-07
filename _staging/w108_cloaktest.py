"""w108_cloaktest.py -- is the "blade" the Chaos cloth's render, or the authored cloak?

THE STATE OF THE EVIDENCE, because this run only makes sense on top of it.

_staging/w107_fbx.json measured the SOURCE file in Blender: the whole mesh is 1.921 m tall, the
rig is 1.795 m with root->head 1.580 m, all 25 999 vertices are fully weighted (every weight sum
exactly 1.0), the face card is centred at X = -0.001 m at head height, and the cloak is a real
garment wrapping the body (X -0.344..0.369, Z 0.127..1.896, i.e. 15 cm above the head).

A live PIE world measures the same rig at root->head 155.05 cm with `relative_scale3d` = 1.0 and
91.57 cm with `relative_scale3d` = 0.5906 (w103_scale.json). 155.05 cm against the source's
158 cm means the import is 1:1 -- the model was never oversized. w98's 0.5906 was derived from a
325.1 cm BOUNDS reading and therefore shrank a correctly-sized character to 1.11 m.

So the geometry the user is complaining about cannot be the mesh. The two remaining candidates
are runtime-only and must be separated, not argued about:

  (a) the 0.5906 component scale, which rescales the skinned body but NOT the Chaos cloth's sim
      geometry unless `ClothGeometryScale` compensates -- the classic recipe for a sheet that
      hangs off a small body;
  (b) the cloth asset's own render, which replaces section 2 the moment it is bound.

This run therefore photographs the same actor, at component scale 1.0, with the cloth asset bound
and with it unbound. The unbound copy is a DUPLICATE asset (`GN_Grandpa_v43_probeA`), so the
shipped `GN_Grandpa_v43` is never modified and the test is repeatable.

Every shot records which mesh asset the component was actually holding, so a frame cannot be
attributed to the wrong variant.

PNGs to Saved/shots, facts to _staging/w108_cloaktest.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w108_owner", None) is not None:
    unreal.log("[W108] second execution ignored")
    raise SystemExit
unreal._w108_owner = "w108_cloaktest"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w108_cloaktest.json"

SRC_MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"
DUP_PATH = "/Game/GN_Character/GN_Grandpa_v43_probeA"

PAWN_Z = 101.28
DIST = 300.0
SCALE = 1.0

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [],
     "dup": {}, "scale": None, "cloth_census": {}}
_st = {"phase": "boot", "settle": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None,
       "orig": None, "dup": None}


def L(m):
    unreal.log("[W108] " + str(m))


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
    return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]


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
    comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
    return comps[0] if comps else None


def make_nocloth_copy():
    """Duplicate the shipped mesh and clear its clothing assets, leaving the original untouched."""
    out = {}
    try:
        eal = unreal.EditorAssetLibrary
        if eal.does_asset_exist(DUP_PATH):
            eal.delete_asset(DUP_PATH)
            out["deleted_old"] = True
        dup = eal.duplicate_asset(SRC_MESH, DUP_PATH)
        out["duplicated"] = dup is not None
        if dup is None:
            return out, None
        # what is bound right now, before the edit -- so the "after" is comparable
        try:
            before = dup.get_editor_property("mesh_clothing_assets")
            out["clothing_before"] = [str(c.get_path_name()) for c in before] if before else []
        except Exception as e:
            out["clothing_before"] = "err " + str(e)[:120]
        try:
            dup.set_editor_property("mesh_clothing_assets", [])
            out["cleared"] = True
        except Exception as e:
            out["cleared"] = "err " + str(e)[:160]
        try:
            after = dup.get_editor_property("mesh_clothing_assets")
            out["clothing_after"] = [str(c.get_path_name()) for c in after] if after else []
        except Exception as e:
            out["clothing_after"] = "err " + str(e)[:120]
        try:
            out["saved"] = eal.save_loaded_asset(dup)
        except Exception as e:
            out["saved"] = "err " + str(e)[:120]
        return out, dup
    except Exception as e:
        import traceback
        out["fatal"] = traceback.format_exc()[-300:]
        return out, None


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
        c.set_outer_cone_angle(80.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(5000.0 if on else 0.0)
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


def census(comp):
    try:
        r = unreal.GNClothAuthorLibrary.census_cloth_binding(comp)
        return str(r)
    except Exception as e:
        return "census err " + str(e)[:120]


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            name = w.get_name() if w else None
            S["editor_world"] = name
            if not name or "L_ParkNight" not in name:
                S["errors"].append("WRONG MAP: " + str(name))
                _st["phase"] = "failed"
                save()
                return
            _st["phase"] = "duplicate"
        except Exception:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "duplicate":
        info, dup = make_nocloth_copy()
        S["dup"] = info
        _st["dup"] = dup
        L("DUPLICATE " + json.dumps(info, default=str)[:400])
        try:
            _st["orig"] = unreal.EditorAssetLibrary.load_asset(SRC_MESH)
        except Exception as e:
            S["errors"].append("load orig: " + str(e)[:120])
        try:
            les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
            les.editor_request_begin_play()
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
        threat = find_threat(world)
        comp = skel_comp(threat) if threat is not None else None
        pawn = pc = None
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
        S["bones_after_scale"] = bone_reads(comp)
        S["cloth_census"] = census(comp)
        L("BONES " + json.dumps(S["bones_after_scale"], default=str))
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        force_view(_st["pc"], _st["pawn"])
        if _st["settle"] >= 45:
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    # variant, azimuth
    PLAN = [("orig_az000", "orig", 0.0), ("nocloth_az000", "nocloth", 0.0),
            ("orig_az090", "orig", 90.0), ("nocloth_az090", "nocloth", 90.0),
            ("orig_az225", "orig", 225.0), ("nocloth_az225", "nocloth", 225.0)]

    if _st["phase"] == "shoot":
        if _st["i"] >= len(PLAN):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        label, variant, az = PLAN[_st["i"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        if _st["wait"] == 0:
            mesh = _st["dup"] if variant == "nocloth" else _st["orig"]
            try:
                if mesh is not None:
                    _st["comp"].set_skeletal_mesh_asset(mesh)
                    _st["comp"].set_relative_scale3d(unreal.Vector(SCALE, SCALE, SCALE))
                    S.setdefault("applied", []).append(
                        {"shot": label, "mesh": mesh.get_path_name()})
                else:
                    S.setdefault("applied", []).append(
                        {"shot": label, "mesh": "None -- duplicate unavailable"})
            except Exception as e:
                S["errors"].append("set mesh %s: %s" % (variant, str(e)[:140]))
            force_view(_st["pc"], _st["pawn"])
            fill_light(_st["pawn"], True)
        stand(_st["pawn"], _st["pc"], loc, az, DIST, 90.0)
        _st["wait"] += 1
        if _st["wait"] < 16:
            save()
            return
        if _st["busy"]:
            return
        png = os.path.join(OUT, "w108_" + label + ".png")
        _st["busy"] = True
        try:
            cur = None
            try:
                cur = _st["comp"].get_skeletal_mesh_asset().get_name()
            except Exception:
                pass
            bones = bone_reads(_st["comp"])
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": "w108_" + label, "png": png, "variant": variant,
                               "azimuth": az, "mesh_on_component": cur,
                               "cam_loc": cam_loc(_st["pc"]), "threat_loc": loc,
                               "scale": SCALE, "bones": bones, "frame": f})
            L("SHOT %s mesh=%s head=%s" % (label, cur, bones.get("_head_above_root_cm")))
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        _st["i"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 30:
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
    S["notes"].append("tick callback registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
