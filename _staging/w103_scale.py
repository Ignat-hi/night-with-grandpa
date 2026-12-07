"""w103_scale.py -- does the cloak belong to the body at component scale 1.0?

THE HYPOTHESIS, and why it is the first one worth testing.

w102 measured two things that cannot both be true of a healthy character:
  * `relative_scale3d` = 0.59 (w98's bounds-derived scale) and the rig reads
    root->head = 91.6 cm in world space;
  * `p.ClothPhysics 0` and `p.ClothPhysics 1` frames differ by 1 637 pixels of which the
    largest channel-sum delta is 24 -- i.e. dither, not motion.

So the cloth is not being simulated as a *displacement from what the mesh already draws*, and
the body is roughly half the height its capsule declares (192 cm). A Chaos cloth's rest
geometry is authored in absolute centimetres against the unscaled skeleton, while
`relative_scale3d` rescales the component. If the clothing asset was authored against the
unscaled mesh, shrinking the component shrinks the body and leaves the cloth at its own size:
a small figure wearing a 1.7x-too-big sheet. That is a vertical black blade over a small body.

This run therefore photographs the SAME actor at two component scales, from three angles each,
with the cloth solver on -- so the comparison is one variable and the framing is not left to a
camera the project does not control.

It also dumps every cloth-shaped attribute on the component, because "the sim is or is not
running" has been asserted twice in this project and measured zero times.

Nothing is judged here. PNGs to Saved/shots, facts to _staging/w103_scale.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w103_owner", None) is not None:
    unreal.log("[W103] second execution ignored")
    raise SystemExit
unreal._w103_owner = "w103_scale"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w103_scale.json"

PAWN_Z = 101.28
SCALES = [("s100", 1.0), ("s059", 0.5906)]
ANGLES = [("front", 0.0), ("side", 90.0), ("back", 180.0)]
DIST = 320.0

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [],
     "cloth_api": {}, "bone_by_scale": {}, "captures": []}
_st = {"phase": "boot", "settle": 0, "si": 0, "ai": 0, "wait": 0,
       "threat": None, "comp": None, "pawn": None, "pc": None}


def L(m):
    unreal.log("[W103] " + str(m))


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
    try:
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        return comps[0] if comps else None
    except Exception as e:
        S["errors"].append("skel comp: " + str(e)[:120])
        return None


def dump_cloth_api(comp):
    try:
        S["cloth_api"]["names"] = sorted([n for n in dir(comp) if "cloth" in n.lower()])
    except Exception as e:
        S["cloth_api"]["names"] = "err " + str(e)[:100]
    for fn in ("get_cloth_sim", "get_section_clothing_asset", "is_clothing_simulation_enabled"):
        S["cloth_api"][fn] = hasattr(comp, fn)
    S["cloth_api"]["mesh_clothing_assets_prop"] = str(
        getattr(unreal.SkeletalMeshComponent, "mesh_clothing_assets", "absent"))[:80]
    L("CLOTH API " + json.dumps(S["cloth_api"], default=str)[:600])


def bone_reads(comp):
    out = {}
    for b in ("root", "head", "foot_l", "hand_l"):
        try:
            v = comp.get_socket_location(b)
            out[b] = v3(v)
        except Exception as e:
            out[b] = "err " + str(e)[:60]
    if isinstance(out.get("root"), list) and isinstance(out.get("head"), list):
        out["_head_above_root_cm"] = round(out["head"][2] - out["root"][2], 2)
    return out


def set_cloth(world, on):
    try:
        unreal.SystemLibrary.execute_console_command(world, "p.ClothPhysics %d" % (1 if on else 0))
        return str(unreal.SystemLibrary.get_console_variable_string_value("p.ClothPhysics"))
    except Exception as e:
        return "err " + str(e)[:80]


def force_view(pc, pawn):
    try:
        pc.set_view_target_with_blend(pawn, 0.0)
        vt = pc.get_view_target()
        return vt.get_class().get_name() if vt else None
    except Exception as e:
        S["errors"].append("force_view: " + str(e)[:120])
        return "err"


def camera_samples(pc):
    out = {}
    try:
        mgr = unreal.GameplayStatics.get_player_camera_manager(pc.get_world(), 0)
        out["cam_loc"] = v3(mgr.get_camera_location())
    except Exception as e:
        out["cam_err"] = str(e)[:100]
    return out


def forward_yaw(threat):
    try:
        f = threat.get_actor_forward_vector()
        return math.degrees(math.atan2(f.y, f.x))
    except Exception:
        return 0.0


def place_for_angle(pawn, pc, target, yaw0, offset_deg, dist):
    """Stand `dist` from the threat at an angle measured off HIS facing direction."""
    a = math.radians(yaw0 + offset_deg)
    # a point on the circle around the threat, in the direction he faces + offset
    px = target[0] + math.cos(a) * dist
    py = target[1] + math.sin(a) * dist
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    # look back at him
    yaw = math.degrees(math.atan2(target[1] - py, target[0] - px))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    return [round(px, 1), round(py, 1)]


def fill_light(pawn, on):
    try:
        comps = pawn.get_components_by_class(unreal.SpotLightComponent)
        if not comps:
            return
        c = comps[0]
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        c.set_visibility(True)
        c.set_attenuation_radius(6000.0)
        c.set_inner_cone_angle(50.0)
        c.set_outer_cone_angle(80.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(6000.0 if on else 0.0)
    except Exception as e:
        S["errors"].append("fill_light: " + str(e)[:120])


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
            les.editor_request_begin_play()
            _st["phase"] = "find"
        except Exception as e:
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
        dump_cloth_api(comp)
        S["cloth_readback_at_boot"] = set_cloth(world, True)
        S["bones_at_boot"] = bone_reads(comp)
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        force_view(_st["pc"], _st["pawn"])
        if _st["settle"] >= 40:
            # apply the first scale before the first shot
            name, k = SCALES[0]
            try:
                _st["comp"].set_relative_scale3d(unreal.Vector(k, k, k))
                S["scale_applied"] = {"name": name, "k": k}
            except Exception as e:
                S["errors"].append("set scale: " + str(e)[:120])
            _st["phase"] = "shoot"
            _st["si"] = 0
            _st["ai"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["si"] >= len(SCALES):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        name, k = SCALES[_st["si"]]
        if _st["ai"] == 0 and _st["wait"] == 0:
            try:
                _st["comp"].set_relative_scale3d(unreal.Vector(k, k, k))
                S["bone_by_scale"][name] = bone_reads(_st["comp"])
            except Exception as e:
                S["errors"].append("set scale %s: %s" % (name, str(e)[:120]))
            set_cloth(gw(), True)
            fill_light(_st["pawn"], True)
        if _st["ai"] >= len(ANGLES):
            _st["si"] += 1
            _st["ai"] = 0
            _st["wait"] = 0
            save()
            return
        aname, off = ANGLES[_st["ai"]]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        yaw0 = forward_yaw(_st["threat"])
        force_view(_st["pc"], _st["pawn"])
        dest = place_for_angle(_st["pawn"], _st["pc"], loc, yaw0, off, DIST)
        _st["wait"] += 1
        if _st["wait"] < 12:
            save()
            return
        if _st.get("busy"):
            return
        label = "w103_%s_%s" % (name, aname)
        png = os.path.join(OUT, label + ".png")
        _st["busy"] = True
        try:
            reads = bone_reads(_st["comp"])
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": label, "png": png, "scale": k, "angle": aname,
                               "angle_off": off, "threat_yaw": round(yaw0, 1),
                               "threat_loc": loc, "pawn": dest, "bones": reads,
                               "frame": f, **camera_samples(_st["pc"])})
            L("SHOT %s head_above_root=%s" % (label, reads.get("_head_above_root_cm")))
        except Exception as e:
            S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
        _st["busy"] = False
        _st["ai"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["settle"] += 1
        if _st["settle"] < 30:
            save()
            return
        try:
            _st["comp"].set_relative_scale3d(unreal.Vector(0.5906, 0.5906, 0.5906))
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
