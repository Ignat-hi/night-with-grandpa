"""w195_nav_probe.py -- ground truth on the park navmesh, and on the projection call itself.

WHY THIS EXISTS. w194's capture waited 180 s for the navmesh and the GAME's own retry loop (60
attempts over 480 s) still reported `no-polygon-within-max-ladder-extent` at `requested=(0,2600,114)`.
That is either
  (a) a park navmesh that does not cover Grandpa's spawn, or
  (b) a navmesh with no polygons anywhere,
and the difference decides whether the walking capture is blocked by a level fault or by a bake.

It also fixes an instrument error of my own: `project_point_to_navigation()` in 5.8 wants `nav_data`
as POSITIONAL ARG 3, so w194's probe raised on every call and every "off-mesh" reading in that run
was a Python TypeError wearing the costume of a measurement. This prints the reflected signature and
the docstring first, so the next script can call it correctly instead of guessing twice.

Read-only: loads L_ParkNight in the EDITOR world (no PIE), probes, writes JSON, quits nothing.
Writes _staging/w195_nav_probe.json.
"""

import unreal
import json
import math

REPORT = r"E:/GNight/_staging/w195_nav_probe.json"
S = {"errors": [], "calls": {}, "probes": [], "grid": []}


def L(m):
    unreal.log("[w195] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


# ---------------------------------------------------------------- correct signature, measured
try:
    fn = unreal.NavigationSystemV1.project_point_to_navigation
    S["calls"]["signature"] = str(getattr(fn, "__doc__", "no doc"))
except Exception as e:
    S["errors"].append("signature: " + str(e)[:200])

world = None
try:
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    S["editor_world"] = world.get_name() if world else None
except Exception as e:
    S["errors"].append("world: " + str(e)[:200])

if world is not None:
    nav = None
    try:
        nav = unreal.NavigationSystemV1.get_navigation_system(world)
        S["nav_system"] = nav is not None
    except Exception as e:
        S["errors"].append("nav system: " + str(e)[:200])

    # ---- probe forms, tried in order, on a point the project already knows is walkable
    KNOWN = unreal.Vector(0.0, -1000.0, 101.3)
    forms = {}
    try:
        forms["kw_extent"] = lambda p: unreal.NavigationSystemV1.project_point_to_navigation(
            world, p, None, None, query_extent=unreal.Vector(200.0, 200.0, 200.0))
    except Exception:
        pass
    forms["none_extent"] = lambda p: unreal.NavigationSystemV1.project_point_to_navigation(
        world, p, None, None, query_extent=unreal.Vector(200.0, 200.0, 200.0))
    forms["pos_none2"] = lambda p: unreal.NavigationSystemV1.project_point_to_navigation(
        world, p, None, None)
    for name, f in forms.items():
        try:
            r = f(KNOWN)
            S["calls"][name] = {"ok": r is not None, "value": v3(r) if r is not None else None}
        except Exception as e:
            S["calls"][name] = {"ok": False, "raised": str(e)[:200]}
        L("form %-12s -> %s" % (name, S["calls"].get(name)))

    # pick whichever form worked
    GOOD = None
    for name in ("none_extent", "pos_none2", "kw_extent"):
        if S["calls"].get(name, {}).get("ok"):
            GOOD = forms[name]
            S["form_used"] = name
            break
    L("form used: %s" % S.get("form_used"))

    def probe(label, p, extent=200.0):
        rec = {"label": label, "want": v3(p), "extent_cm": extent}
        if GOOD is None:
            rec["ok"] = None
            rec["why"] = "no working call form"
        else:
            try:
                r = unreal.NavigationSystemV1.project_point_to_navigation(
                    world, p, None, None, query_extent=unreal.Vector(extent, extent, extent))
                rec["ok"] = r is not None
                rec["got"] = v3(r) if r is not None else None
                if r is not None:
                    rec["delta_cm"] = round(math.sqrt((r.x - p.x) ** 2 + (r.y - p.y) ** 2
                                                      + (r.z - p.z) ** 2), 2)
            except Exception as e:
                rec["ok"] = None
                rec["why"] = "raised: " + str(e)[:160]
        S["probes"].append(rec)
        return rec

    # the two points that matter, at the same rungs GNThreat's own ladder tries
    for ext in (200.0, 600.0, 1500.0):
        probe("player_spawn_ext%d" % ext, KNOWN, ext)
        probe("threat_spawn_ext%d" % ext, unreal.Vector(0.0, 2600.0, 114.0), ext)

    # a coarse coverage grid over the park, so "the navmesh covers N% of the level" is measured
    ok = 0
    tot = 0
    for x in range(-4000, 4001, 1000):
        for y in range(-4000, 4001, 1000):
            r = probe("grid_%d_%d" % (x, y), unreal.Vector(float(x), float(y), 114.0), 600.0)
            tot += 1
            if r.get("ok"):
                ok += 1
            S["grid"].append({"x": x, "y": y, "ok": bool(r.get("ok")),
                              "got_z": (r.get("got") or [None, None, None])[2]})
    S["grid_ok"] = ok
    S["grid_total"] = tot
    S["grid_pct"] = round(100.0 * ok / max(1, tot), 1)
    L("grid %d/%d (%.1f%%)" % (ok, tot, S["grid_pct"]))

    # the NavMeshBoundsVolume, so out-of-bounds vs no-floor is distinguishable
    try:
        vols = []
        actors = unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors()
        for a in actors:
            try:
                cn = a.get_class().get_name()
            except Exception:
                continue
            if "NavMeshBounds" in cn:
                o, e = a.get_actor_bounds(False)
                vols.append({"name": a.get_actor_label(), "class": cn,
                             "origin": v3(o), "extent": v3(e)})
        S["nav_bounds_volumes"] = vols
        L("nav bounds volumes: " + json.dumps(vols, default=str)[:500])
    except Exception as e:
        S["errors"].append("bounds: " + str(e)[:200])

S["done"] = True
save()
L("DONE errors=%d" % len(S["errors"]))
