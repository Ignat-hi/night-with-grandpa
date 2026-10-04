"""camcut_api_probe3.py -- the three accessors the first run got wrong, MEASURED not guessed.

Measured failures from the first real run of cutscene_camcut_pie.py (log
camcut_L_ParkNight_015937.log), all three from the tick's own traceback:
  * 'PlayerController' object has no attribute 'get_pawn'
  * 'World' object has no attribute 'get_map_name'
  * and the launcher's PackageRestoreData line had a typo (fixed there, not here)

So the harness ran, armed, started PIE, issued autoplay, asserted the map, and then died
on its FIRST sample -- and still wrote a result.json whose verdict read
"CAMERA_CUT_TOOK_VIEW_TARGET": false. That is the worst failure shape in this project: a
verdict built on zero samples looks exactly like a measured negative. It is why the
verdict below now refuses to report a boolean when samples == 0.
"""

import json
import traceback

import unreal

OUT = r"E:\GNight\_staging\camcut_api_probe3.json"
R = {}


def say(m):
    unreal.log("[GNCAMPROBE3] %s" % m)


def members(cls, needle):
    try:
        return sorted(n for n in dir(cls) if needle in n.lower())
    except Exception as exc:
        return "EXC %s" % exc


def probe(label, fn):
    try:
        v = fn()
        R[label] = v
        say("%-56s = %r" % (label, v))
    except Exception as exc:
        R[label] = "EXC: %s: %s" % (type(exc).__name__, exc)
        say("%-56s = %s" % (label, R[label]))


# ---- 1. THE PAWN. get_pawn does not exist on the Python PlayerController in 5.8. -----
probe("PlayerController members with 'pawn'", lambda: members(unreal.PlayerController, "pawn"))
probe("PlayerController members with 'character'",
      lambda: members(unreal.PlayerController, "character"))

w = unreal.EditorLevelLibrary.get_editor_world()

def _pawn_via_gp():
    p = unreal.GameplayStatics.get_player_character(w, 0)
    return None if p is None else {"name": p.get_name(), "class": p.get_class().get_name()}

probe("GameplayStatics.get_player_character(editor,0)", _pawn_via_gp)

def _pawn_via_vp():
    vps = unreal.GameplayStatics.get_player_pawn(w, 0)
    return None if vps is None else {"name": vps.get_name(), "class": vps.get_class().get_name()}

probe("GameplayStatics.get_player_pawn(editor,0)", _pawn_via_vp)

def _pawn_via_pc():
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    return None if pc is None else {"pc": pc.get_name()}

probe("GameplayStatics.get_player_controller(editor,0)", _pawn_via_pc)

# ---- 2. THE MAP, third way. get_map_name does not exist on the Python World. --------
probe("World members with 'name'", lambda: members(type(w), "name"))
probe("World members with 'package' or 'map'",
      lambda: members(type(w), "map") or members(type(w), "package"))

def _outer():
    return str(w.get_outer())

probe("editor world get_outer()", _outer)

def _streaming_level():
    return str(w.get_current_level())

probe("editor world get_current_level()", _streaming_level)

# ---- 3. Is there a way to read the map name off the world at all? --------------
for cand in ("get_name", "get_path_name", "get_map_name", "get_current_level",
             "get_outer"):
    probe("World.%s exists" % cand, lambda c=cand: hasattr(w, c))

def _mapname_via_path():
    return str(w.get_path_name())

probe("editor world get_path_name()", _mapname_via_path)

# ---- 4. Actor finders used by find_threat(): Character census + naming. ---------
def _chars():
    cs = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Character)
    return {"count": len(cs), "names": sorted(c.get_name() for c in cs)[:20]}

probe("GameplayStatics.get_all_actors_of_class(world, Character)", _chars)

def _vectors():
    v = unreal.Vector(1.0, 2.0, 3.0)
    return {"has_dist": hasattr(v, "dist"), "has_length": hasattr(v, "length")}

probe("unreal.Vector dist/length", _vectors)

def _cam_props():
    return sorted(n for n in dir(unreal.CineCameraActor) if "component" in n.lower())

probe("CineCameraActor component members", _cam_props)

try:
    with open(OUT, "w") as fh:
        json.dump(R, fh, indent=2, default=str)
    say("wrote %s" % OUT)
except Exception as exc:
    say("COULD NOT WRITE: %s: %s" % (type(exc).__name__, exc))
    say(traceback.format_exc())

try:
    unreal.SystemLibrary.quit_editor()
except Exception:
    pass