"""w99_live.py -- photograph Grandpa's cloak with NOTHING teleported.

WHY THIS EXISTS. Every previous capture harness, including w98_shots.py, re-set the threat's
actor location every frame to pin him in front of the camera. A teleport is not a walk: it
moves the skeletal component's world transform in one frame, which resets the cloth's previous
positions and starves the solver of the velocities the drape depends on. w99_shots.py then
proved the harness had no discriminating power at all -- `p.ClothPhysics 0` and
`p.ClothPhysics 1` produced PIXEL-IDENTICAL frames (Saved/shots/w99_torso_on_f267.png vs
w99_torso_off_f443.png), which is what a cloth that is not simulating looks like.

So this harness never writes to the threat. It reads his location each frame, stands the pawn
at a fixed distance from him, waits a real settling time, and shoots the same framing several
times over ~25 s so the drape has a chance to evolve. If the blade appears here, it appears in
a state the game produces on its own; if it does not, the blade needs a specific game state and
this receipt says so instead of guessing.

Writes PNGs to Saved/shots and facts to _staging/w99_live.json. Judges nothing.
"""

import unreal
import os
import json
import math

if getattr(unreal, "_w99_live_owner", None) is not None:
    unreal.log("[W99LIVE] second execution ignored")
    raise SystemExit
unreal._w99_live_owner = "w99_live"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w99_live.json"

PAWN_Z = 101.28
FRAMES_SETTLE = 200          # ~6-7 s of real simulation before the first frame

# (label, distance cm, frames to wait after positioning)
SHOTS = [
    ("live_A", 300.0, 0),
    ("live_B", 300.0, 120),
    ("live_C", 300.0, 240),
    ("live_close", 160.0, 60),
    ("live_D", 300.0, 240),
    ("live_wide", 550.0, 60),
]

S = {"frame": 0, "phase": "boot", "errors": [], "notes": [], "shots": [], "threat_samples": []}
_st = {"phase": "boot", "settle": 0, "shot": 0, "hold": 0, "busy": False, "wait": 0,
       "threat": None, "pawn": None, "pc": None, "light": None}


def L(m):
    unreal.log("[W99LIVE] " + str(m))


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


def tloc(threat):
    try:
        l = threat.get_actor_location()
        return (round(l.x, 1), round(l.y, 1), round(l.z, 1))
    except Exception:
        return None


def bounds_of(actor):
    try:
        o, ext = actor.get_actor_bounds(False)
        return {"origin": [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                "extent": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)]}
    except Exception as e:
        return {"error": str(e)[:120]}


def skel_bounds(threat):
    try:
        comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        if not comps:
            return {"error": "none"}
        o, ext = comps[0].get_actor_bounds(False)
        return {"origin": [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                "extent": [round(ext.x, 1), round(ext.y, 1), round(ext.z, 1)]}
    except Exception as e:
        return {"error": str(e)[:120]}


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


def stand_at(pawn, pc, target, dist):
    """Put the pawn `dist` cm from the threat, facing him, WITHOUT touching the threat."""
    t = unreal.Vector(target[0], target[1], target[2])
    p = pawn.get_actor_location()
    d = unreal.Vector(t.x - p.x, t.y - p.y, 0.0)
    ln = max(1.0, math.sqrt(d.x * d.x + d.y * d.y))
    ux, uy = d.x / ln, d.y / ln
    pawn.set_actor_location(unreal.Vector(t.x - ux * dist, t.y - uy * dist, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(uy, ux))
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))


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
            S["errors"].append("begin play: " + str(e)[:200])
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
        S["map_name"] = world.get_name()
        S["threat_at_spawn"] = {"loc": tloc(threat), "bounds": bounds_of(threat),
                                "skel_bounds": skel_bounds(threat)}
        _st.update({"threat": threat, "pawn": pawn, "pc": pc})
        _st["phase"] = "settle"
        save()
        return

    if _st["phase"] == "settle":
        _st["settle"] += 1
        if _st["settle"] % 60 == 0:
            S["threat_samples"].append({"f": f, "loc": tloc(_st["threat"]),
                                        "skel": skel_bounds(_st["threat"])})
        if _st["settle"] >= FRAMES_SETTLE:
            _st["phase"] = "shoot"
            _st["shot"] = 0
            _st["hold"] = 0
            _st["wait"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["shot"] >= len(SHOTS):
            _st["phase"] = "flush"
            _st["settle"] = 0
            save()
            return
        label, dist, wait = SHOTS[_st["shot"]]
        loc = tloc(_st["threat"])
        if loc is None:
            save()
            return
        stand_at(_st["pawn"], _st["pc"], loc, dist)
        fill_light(_st["pawn"], True)
        _st["wait"] += 1
        if _st["wait"] < max(1, wait):
            save()
            return
        if _st.get("busy"):
            return
        png = os.path.join(OUT, "w99l_%s_f%d.png" % (label, f))
        _st["shot"] += 1
        _st["wait"] = 1
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["shots"].append({"label": label, "png": png, "dist": dist, "waited": wait,
                               "threat_loc": loc, "threat_bounds": bounds_of(_st["threat"]),
                               "skel_bounds": skel_bounds(_st["threat"])})
            L("SHOT " + png)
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
