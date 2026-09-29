# -*- coding: utf-8 -*-
"""
NAVSTALL -- the PFC has a live path and the pawn does not move. Is the pawn
embedded?

NAVPATROL measured, over 90 s of real time: pfc_dest held steady at
(-323, 152, 20) and BP_Threat_C_0's position never changed (x/y/z range
0.0 cm). So the request succeeds, the path is valid, the path following
component is pursuing it -- and the character does not take a step.

GrandpaNightGameMode.cpp now stands him on capsule_half_height above the
polygon, so the capsule bottom should be exactly on the surface. Measured Z is
113.1 with a 96 cm half-height, i.e. a bottom at 17.1 against a polygon at
Z=20: 2.9 cm BELOW it. bCanWalkOffLedges=false (GNThreat.cpp:356) refuses
movement off a floor the movement component does not consider walkable, so a
capsule that settles into the surface is a live candidate for the stall.

Three measurements, in order, so the answer is attributed rather than guessed:
  1. a downward line trace from the pawn: how far to the surface he rests on
  2. Nudge him to polygon Z + half-height + 10 cm and watch for 20 s
  3. if still stuck, drop the nudge and report both numbers

Keep-alive so the editor survives (EditorPythonExecuter.cpp:75). Pure ASCII.
"""

import math
import traceback

import unreal

OUT = r"E:\GNight\_staging\nav_stall_report.txt"
WATCH = 20.0

_l = []
_s = {"phase": 0, "t": 0.0, "pie_t": None, "threat": None, "acc": None,
      "next": 0.0, "start": None, "lifting": False}


def out(m):
    _l.append(str(m))
    try:
        unreal.log("[NAVSTALL] " + str(m))
    except Exception:
        pass


def flush():
    try:
        with open(OUT, "w", encoding="ascii", errors="replace") as fh:
            fh.write("\n".join(_l))
    except Exception:
        pass


def game_world():
    ues = getattr(unreal, "UnrealEditorSubsystem", None)
    if ues is None:
        return None
    try:
        return unreal.get_editor_subsystem(ues).get_game_world()
    except Exception:
        return None


def start():
    w = game_world()
    if w is None:
        out("no PIE world")
        return
    threat = None
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Character):
        if "Threat" in a.get_name():
            threat = a
            break
    if threat is None:
        out("no threat")
        return
    loc = threat.get_actor_location()
    out("threat=%s loc=(%.1f,%.1f,%.1f)" % (threat.get_name(), loc.x, loc.y, loc.z))
    try:
        cap = threat.get_component_by_class(unreal.CapsuleComponent)
        hh = cap.get_editor_property("capsule_half_height")
        hr = cap.get_editor_property("capsule_radius")
        out("capsule half_height=%s radius=%s -> bottom at z=%.1f"
            % (hh, hr, loc.z - float(hh)))
    except Exception as e:
        out("capsule read ERR %s" % e)
        hh = 96.0

    # 1. downward trace: what is he actually resting on?
    for tag, dz in (("from capsule centre", 0.0),
                    ("from 200cm above", 200.0)):
        s = unreal.Vector(loc.x, loc.y, loc.z + dz)
        e = unreal.Vector(loc.x, loc.y, loc.z + dz - 600.0)
        try:
            r = unreal.SystemLibrary.line_trace_single(w, None, s, e, None, None, None)
            out("trace down %s: hit=%s" % (tag, r))
            try:
                out("  -> hit at z=%.1f (pawn is %.1fcm above it)"
                    % (r.z, loc.z - r.z))
            except Exception:
                pass
        except Exception as ex:
            out("trace down %s ERR %s" % (tag, ex))

    _s["threat"] = threat
    _s["hh"] = float(hh)
    _s["start"] = (loc.x, loc.y, loc.z)
    _s["acc"] = [loc.x, loc.y, loc.z, loc.x, loc.y, loc.z]
    _s["far"] = 0.0
    _s["phase"] = 1
    _s["t"] = 0.0
    _s["next"] = 0.0
    flush()


def watch(delta):
    threat = _s["threat"]
    loc = threat.get_actor_location()
    a = _s["acc"]
    a[0] = min(a[0], loc.x); a[1] = min(a[1], loc.y); a[2] = min(a[2], loc.z)
    a[3] = max(a[3], loc.x); a[4] = max(a[4], loc.y); a[5] = max(a[5], loc.z)
    s = _s["start"]
    d = math.sqrt((loc.x - s[0]) ** 2 + (loc.y - s[1]) ** 2 + (loc.z - s[2]) ** 2)
    _s["far"] = max(_s["far"], d)
    if _s["t"] >= _s["next"]:
        _s["next"] = _s["t"] + 1.0
        try:
            vel = threat.get_velocity()
            sp = math.sqrt(vel.x ** 2 + vel.y ** 2 + vel.z ** 2)
        except Exception:
            sp = -1
        out("  t=%5.1f loc=(%7.1f,%7.1f,%6.1f) bottom_z=%6.1f dist_from_start=%6.0fcm speed=%.0fcm/s"
            % (_s["t"], loc.x, loc.y, loc.z, loc.z - _s["hh"], d, sp))
        flush()
    if _s["t"] >= WATCH:
        a = _s["acc"]
        out("")
        out("--- RESULT after lift ---")
        out("  x range=%.1fcm y range=%.1fcm z range=%.1fcm"
            % (a[3] - a[0], a[4] - a[1], a[5] - a[2]))
        out("  max distance from start=%.0fcm" % _s["far"])
        out("  VERDICT moves_after_lift=%s"
            % ("YES" if _s["far"] > 200.0 else "NO"))
        out("DONE")
        flush()
        _s["phase"] = 3


def on_tick(delta):
    if _s["phase"] == 0:
        _s["t"] += delta
        if _s["t"] < 10.0:
            return False
        w = game_world()
        if w is None:
            if _s["t"] > 900.0:
                out("TIMEOUT: no PIE world")
                out("DONE")
                flush()
                _s["phase"] = 3
            return False
        if _s["pie_t"] is None:
            _s["pie_t"] = _s["t"]
            out("PIE world=%s" % w.get_name())
            return False
        held = _s["t"] - _s["pie_t"]
        ready = True
        try:
            nav = unreal.NavigationSystemV1.get_navigation_system(w)
            if nav is not None:
                ready = not nav.is_navigation_being_built_or_locked(w)
        except Exception:
            pass
        if (not ready or held < 20.0) and held < 180.0:
            return False
        try:
            start()
            # 2. lift him clear: polygon Z (20) + half-height + 10 cm
            loc = _s["threat"].get_actor_location()
            newloc = unreal.Vector(loc.x, loc.y, 20.0 + _s["hh"] + 10.0)
            _s["threat"].set_actor_location(newloc, False, True)
            out("lifted to (%.1f,%.1f,%.1f) -- bottom now 10cm above the polygon"
                % (newloc.x, newloc.y, newloc.z))
            flush()
            _s["phase"] = 2
            _s["t"] = 0.0
            _s["next"] = 0.0
        except Exception:
            out("EXCEPTION in start/lift:")
            out(traceback.format_exc())
            out("DONE")
            flush()
            _s["phase"] = 3
        return False
    if _s["phase"] == 2:
        _s["t"] += delta
        try:
            watch(delta)
        except Exception:
            out("EXCEPTION in watch:")
            out(traceback.format_exc())
            out("DONE")
            flush()
            _s["phase"] = 3
        return False
    return False


def main():
    out("NAVSTALL start")
    c = getattr(unreal, "EditorPythonScripting", None)
    if c is not None and hasattr(c, "set_keep_python_script_alive"):
        try:
            c.set_keep_python_script_alive(True)
            out("keepalive set")
        except Exception:
            c = None
    if c is not None:
        unreal.register_slate_post_tick_callback(on_tick)
    else:
        out("no keepalive; aborting")
        flush()


try:
    main()
except Exception:
    out("EXCEPTION in main:")
    out(traceback.format_exc())
    flush()
