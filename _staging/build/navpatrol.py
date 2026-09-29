# -*- coding: utf-8 -*-
"""
NAVPATROL -- does Grandpa actually patrol, or only twitch in place?

Acceptance bar for the nav fix is displacement over time, not a velocity
reading: UCharacterMovementComponent reports the INTENDED velocity even when
the pawn is blocked, so speed=170 cm/s proves nothing on its own. This samples
BP_Threat_C_0's position every 0.5 s of real engine time for 90 s and reports
the bounding box and the distance from the spawn projection, which is what
distinguishes a patrol from a twitch.

Also reports, once a second, the path following component's destination, so a
patrol that stalls can be attributed to a specific leg rather than guessed at.

Keep-alive so the editor survives the script (EditorPythonExecuter.cpp:75).
Pure ASCII (fix_navmesh.py:652).
"""

import math
import traceback

import unreal

OUT = r"E:\GNight\_staging\nav_patrol_report.txt"
DURATION = 90.0
SAMPLE = 0.5

_l = []
_s = {"phase": 0, "t": 0.0, "pie_t": None, "threat": None, "pfc": None,
      "acc": None, "next": 0.0, "start": None}


def out(m):
    _l.append(str(m))
    try:
        unreal.log("[NAVPATROL] " + str(m))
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
    out("threat=%s start=(%.1f,%.1f,%.1f)"
        % (threat.get_name(), loc.x, loc.y, loc.z))
    pfc = None
    try:
        aics = list(unreal.GameplayStatics.get_all_actors_of_class(
            w, unreal.AIController))
        if aics:
            pfc = aics[0].get_editor_property("path_following_component")
    except Exception as e:
        out("pfc ERR %s" % e)
    _s["threat"] = threat
    _s["pfc"] = pfc
    _s["start"] = (loc.x, loc.y, loc.z)
    _s["acc"] = [loc.x, loc.y, loc.z, loc.x, loc.y, loc.z, loc.x, loc.y, loc.z]
    _s["phase"] = 1
    _s["next"] = 0.0
    _s["t"] = 0.0
    flush()


def sample(delta):
    threat = _s["threat"]
    loc = threat.get_actor_location()
    x, y, z = loc.x, loc.y, loc.z
    a = _s["acc"]
    a[0] = min(a[0], x); a[1] = min(a[1], y); a[2] = min(a[2], z)
    a[3] = max(a[3], x); a[4] = max(a[4], y); a[5] = max(a[5], z)
    s = _s["start"]
    far = max(math.sqrt((x - s[0]) ** 2 + (y - s[1]) ** 2 + (z - s[2]) ** 2),
              _s.get("far", 0.0))
    _s["far"] = far
    if _s["t"] >= _s["next"]:
        _s["next"] = _s["t"] + 1.0
        dest = None
        pfc = _s["pfc"]
        if pfc is not None:
            try:
                d = pfc.get_path_destination()
                if d is not None:
                    dest = (round(d.x), round(d.y), round(d.z))
            except Exception:
                dest = "n/a"
        out("  t=%5.1f loc=(%7.1f,%7.1f,%6.1f) far_from_start=%6.0fcm pfc_dest=%s"
            % (_s["t"], x, y, z, far, dest))
        flush()
    if _s["t"] >= DURATION:
        a = _s["acc"]
        out("")
        out("--- RESULT over %.0fs ---" % DURATION)
        out("  x range = %.1f cm" % (a[3] - a[0]))
        out("  y range = %.1f cm" % (a[4] - a[1]))
        out("  z range = %.1f cm" % (a[5] - a[2]))
        out("  max distance from start = %.0f cm" % far)
        out("  VERDICT patrols=%s" % ("YES" if far > 200.0 else "NO"))
        out("DONE")
        flush()
        _s["phase"] = 2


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
                _s["phase"] = 2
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
        except Exception:
            out("EXCEPTION in start:")
            out(traceback.format_exc())
            out("DONE")
            flush()
            _s["phase"] = 2
        return False
    if _s["phase"] == 1:
        _s["t"] += delta
        try:
            sample(delta)
        except Exception:
            out("EXCEPTION in sample:")
            out(traceback.format_exc())
            out("DONE")
            flush()
            _s["phase"] = 2
        return False
    return False


def main():
    out("NAVPATROL start")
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
