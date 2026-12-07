"""w105_iso.py -- which section owns the shards?

w104's head close-up (150 cm) shows long triangles fanning off the skull and a black void where
the face should be, while the same actor at 300 cm reads as a hunched hooded figure. Those are
the same triangles seen at two distances, and the fix is completely different depending on
which material section they belong to:

  * section 1 (GN_Metal) -- the endoskeleton's own skinning is broken, and no amount of cloth
    work will help: the mesh needs reimporting at correct units;
  * section 2 (GN_Cloth) -- the cloak sheet is the problem, and it can be unbound or reauthored
    without touching the body.

`show_material_section` is the instrument, and w99_paint2 already proved it works on this
component (hiding section 1 removed the endoskeleton and left the cloth). This run uses it at
CLOSE range, where the shards are large enough to identify, at two azimuths, and records the
per-shot readback so a frame can never be attributed to the wrong filter.

PNGs to Saved/shots, facts to _staging/w105_iso.json.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w105_owner", None) is not None:
    unreal.log("[W105] second execution ignored")
    raise SystemExit
unreal._w105_owner = "w105_iso"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w105_iso.json"

PAWN_Z = 101.28
DIST = 200.0
FILTERS = [("all", "all"), ("s0", 0), ("s1", 1), ("s2", 2)]
AZIMUTHS = [0.0, 90.0]

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": []}
_st = {"phase": "boot", "settle": 0, "i": 0, "wait": 0, "busy": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "num_mat": 0}


def L(m):
    unreal.log("[W105] " + str(m))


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


def isolate(comp, which):
    """Show exactly one section, and REPORT what the engine ended up showing."""
    shown = []
    try:
        n = comp.get_num_materials()
        for s in range(n):
            want = True if which == "all" else (s == which)
            comp.show_material_section(s, s, want, 0)
            shown.append({"section": s, "shown": want})
        return shown
    except Exception as e:
        return [{"error": str(e)[:140]}]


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
        c.set_attenuation_radius(4000.0)
        c.set_inner_cone_angle(50.0)
        c.set_outer_cone_angle(80.0)
        c.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        c.set_intensity(4000.0 if on else 0.0)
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
        try:
            _st["num_mat"] = comp.get_num_materials()
            S["sections"] = [{"i": i, "material": (comp.get_material(i).get_path_name()
                                                  if comp.get_material(i) else None)}
                             for i in range(_st["num_mat"])]
        except Exception as e:
            S["errors"].append("sections: " + str(e)[:140])
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        force_view(_st["pc"], _st["pawn"])
        if _st["settle"] >= 40:
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        total = len(FILTERS) * len(AZIMUTHS)
        if _st["i"] >= total:
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        fi = _st["i"] % len(FILTERS)
        ai = _st["i"] // len(FILTERS)
        fname, which = FILTERS[fi]
        az = AZIMUTHS[ai]
        try:
            loc = v3(_st["threat"].get_actor_location())
        except Exception as e:
            S["errors"].append("threat loc: " + str(e)[:120])
            save()
            return
        force_view(_st["pc"], _st["pawn"])
        fill_light(_st["pawn"], True)
        dest = stand(_st["pawn"], _st["pc"], loc, az, DIST, 100.0)
        shown = isolate(_st["comp"], which)
        _st["wait"] += 1
        if _st["wait"] < 10:
            save()
            return
        if _st["busy"]:
            return
        label = "w105_az%03d_%s" % (int(az), fname)
        png = os.path.join(OUT, label + ".png")
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": label, "png": png, "azimuth": az, "filter": fname,
                               "shown": shown, "pawn": dest, "cam_loc": cam_loc(_st["pc"]),
                               "threat_loc": loc, "frame": f})
            L("SHOT %s filter=%s" % (label, fname))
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
            isolate(_st["comp"], "all")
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
