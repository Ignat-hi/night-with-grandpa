"""
homecol_load.py -- load L_HomeDawn once and keep the editor alive so MCP
StartPIE can be driven against it.

`gn.night.autoplay` does NOT start PIE. Measured in homecol_run16.log:
  LogGNLog: [GNLog] autoplay armed on the core ticker
  LogGNLog: [GNLog] autoplay waiting for a game world, attempt=600
  ... attempt=1200 ... attempt=1800
It arms and then waits. So something else has to start PIE, and the tool that
exists is the editor MCP toolset's StartPIE. This script's only job is to have
L_HomeDawn loaded, have its navmesh settled, and leave the process alive.

It writes homecol_ready.txt so the shell can tell when to call StartPIE.
No measurements, no writes to any asset, no world swaps.
"""

import unreal

HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
READY = r"E:/GNight/_staging/homecol_ready.txt"
EXT = unreal.Vector(300.0, 300.0, 300.0)

S = {"t": 0.0, "n": 0}


def say(m):
    unreal.log("[HCLOAD] " + str(m))


def write(txt):
    try:
        with open(READY, "w") as fh:
            fh.write(txt)
    except Exception as e:
        say("ready write failed: " + str(e)[:120])


def ew():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def on_tick(delta):
    S["t"] += delta
    S["n"] += 1
    if S["n"] == 1:
        unreal.get_editor_subsystem(
            unreal.LevelEditorSubsystem).load_level(HOME)
        say("loaded %s" % ew().get_name())
        return False
    if S["t"] < 30.0:
        return False
    w = ew()
    try:
        n = unreal.NavigationSystemV1.get_navigation_system(w)
        ready = n is not None and not n.is_navigation_being_built_or_locked(w)
    except Exception:
        ready = False
    if not ready and S["t"] < 420.0:
        return False
    p = proj(w, 700.0, 400.0, 0.0)
    ps = []
    try:
        for a in unreal.get_editor_subsystem(
                unreal.EditorActorSubsystem).get_all_level_actors():
            if isinstance(a, unreal.PlayerStart):
                v = a.get_actor_location()
                ps.append((a.get_name(), round(v.x, 1), round(v.y, 1),
                           round(v.z, 1)))
    except Exception as e:
        say("ps err %s" % e)
    say("READY world=%s nav_ready=%s nav_under_start=%s playerstart=%s"
        % (w.get_name(), ready, p, ps))
    write("READY world=%s nav_ready=%s nav_under_start=%s playerstart=%s\n"
          % (w.get_name(), ready, p, ps))
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception:
        pass
    return False


def norm(r):
    if r is None or isinstance(r, bool):
        return None
    if isinstance(r, (tuple, list)):
        if len(r) < 2 or not bool(r[0]) or r[1] is None:
            return None
        v = r[1]
    else:
        v = r
    try:
        return (round(v.x, 1), round(v.y, 1), round(v.z, 1))
    except Exception:
        return None


def proj(w, x, y, z):
    try:
        return norm(unreal.NavigationSystemV1.project_point_to_navigation(
            w, unreal.Vector(x, y, z), None, None, EXT))
    except Exception:
        return None


try:
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    unreal.register_slate_post_tick_callback(on_tick)
except Exception as e:
    say("main err " + str(e)[:150])
