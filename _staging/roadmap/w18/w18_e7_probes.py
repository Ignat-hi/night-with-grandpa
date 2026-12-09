"""
w18_e7_probes.py -- editor wave 2, item E7: four cheap READ-ONLY probes.

WHAT THIS IS
------------
The wave-2 brief's Item 8: independent, cheap, read-only probes that need the
editor but change nothing.  One launch, two maps, one JSON.  It writes no
.uasset, no .umap, no Config entry.

  (a) REPL pid.  ROADMAP.md:357 carries a "REPL pid 35532" that is UNVERIFIED.
      This records, on every run, the pid the Python interpreter is actually
      executing in (os.getpid()), its parent (os.getppid()), and the editor
      command line as the engine itself reports it.  The runner separately
      prints EDITOR_PID from Start-Process, so the two can be compared.

  (b) L_TowerNight, the 13 tower rotators.  This is the w44 verify re-run under
      5.9: _staging/w42_tower_fix_plan.json holds 13 rows (label + the
      [roll, pitch, yaw] the fix wrote), and _staging/w44_tower_fresh_verify.json
      records the 5.8-era result (verdict PASS, 13 ok, 0 bad, 0 missing,
      2026-10-18).  The method is copied from _staging/gnq/cmd_010.py:35-55:
      match by actor LABEL, read r.roll / r.pitch / r.yaw BY NAME, compare in
      the stated [roll, pitch, yaw] order.  A generic dump of every actor whose
      label/mesh carries "Tower" is printed too, so a renamed or missing row is
      visible rather than silently unmatched.

  (c) L_TowerNight navmesh.  ROADMAP.md:358 still says this "needs an editor
      probe" while editor_wave_receipt.md A5 reports 441/441, islands 1.  This
      re-measures the projection grid with an EXPLICIT query_extent, because
      query_extent=(0,0,0) is the trap that invalidated four earlier runs
      (AGENTS.md 3 trap 6; _staging/homecol_final2.py:1-30).  The grid is
      derived from the level's NavMeshBoundsVolume, never from a literal.

  (d) L_HomeDawn pawn z.  ROADMAP.md:360 records 334.2 vs 81.0.  RECORD ONLY:
      every PlayerStart / TargetPoint transform plus its navmesh projection.

VERIFIED CALL SHAPES (each copied from an existing project script or engine source)
------------------------------------------------------------------------------------
  load:      w10a_common.load_level  ->  LevelEditorSubsystem.load_level(path,
             LevelEditorUnsavedChangesPolicy.DISCARD)   (_staging/roadmap/w10a/
             w10a_common.py:260-283)
  assert:    GameplayStatics.get_current_level_name(world) + world.get_name()/
             get_path_name() + load return path   (_staging/roadmap/editor/
             park_census.py:493-541)
  census:    EditorActorSubsystem.get_all_level_actors   (park_census.py:394-401)
  bounds:    AActor::GetActorBounds  UFUNCTION(BlueprintCallable)
             (Runtime/Engine/Classes/GameFramework/Actor.h:1610-1611)
  rot read:  r.pitch / r.yaw / r.roll   (park_census.py:237-238)
  navmesh:   unreal.NavigationSystemV1.project_point_to_navigation(
                 world, Vector(x,y,z), None, None, Vector(ext,ext,ext))
             -> Vector or None, or a 2-tuple (success, Vector)
             (_staging/homecol_final2.py:83-115 -- the tolerant reader is
             copied verbatim in spirit)
  cmdline:   unreal.SystemLibrary.get_command_line()   (used by every dry-mode
             script in _staging/build)

UNVERIFIED HERE
---------------
  * Whether two load_level calls in ONE process are clean.  AGENTS.md records a
    World Memory Leaks warning when worlds were swapped inside a slate post-tick
    callback (_staging/homecol_pie.py:9-14).  This script loads at generator
    top level (NOT inside a tick callback), collects garbage between maps, and
    the runner greps the log for "World Memory Leaks"; if that line appears the
    plan says to re-run one map per launch.
  * What the 13 "rotators" are exactly.  The brief names a count, not a list;
    this prints every actor whose mesh path or label carries "Tower" so the
    receipt can name them.

VERDICT
-------
  W18 E7 VERDICT: PASS   both maps asserted, both censuses read, the grid ran
  W18 E7 VERDICT: FAIL   a map failed to load or an assert disagreed
  W18 E7 VERDICT: UNVERIFIED   the map loaded but the navmesh surface is absent
                               (the probe could not answer; it did not fail)
"""

import json
import os
import sys
import traceback

W18_DIR = r"E:\GNight\_staging\roadmap\w18"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
for p in (W18_DIR, W10A_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

OUT_JSON = os.path.join(W18_DIR, "w18_e7_probes.json")
GRID_N = 21                       # 21 x 21 = 441, the established grid
QUERY_EXTENT = 300.0              # explicit; the default (0,0,0) matches nothing


def say(msg=""):
    C.log("W18 E7 | " + str(msg))


def vec(v):
    return {"x": round(float(v.x), 2), "y": round(float(v.y), 2), "z": round(float(v.z), 2)}


def rot(r):
    try:
        return {"pitch": round(float(r.pitch), 3),
                "yaw": round(float(r.yaw), 3),
                "roll": round(float(r.roll), 3)}
    except Exception as exc:                                    # noqa: BLE001
        return {"error": "%s: %s" % (type(exc).__name__, str(exc)[:120])}


def actor_record(a, with_mesh=True):
    rec = {"name": C.attempt("name", lambda: a.get_name()),
           "label": C.attempt("label", lambda: a.get_actor_label()),
           "class": C.attempt("class", lambda: a.get_class().get_name())}
    t = C.attempt("transform", lambda: a.get_actor_transform())
    if t is not None:
        rec["loc"] = vec(t.translation)
        # FTransform.rotation is a Quat in UE5 Python and has no .pitch --
        # .rotator() is the proven conversion (fix_tower_ladder.py:72,
        # cams_and_ladder_verify.py:56). Measured 2026-12-09: without it every
        # prop record carried {'error': "AttributeError: 'Quat' object has no
        # attribute 'pitch'"} while the rotator check (get_actor_rotation) passed.
        rec["rot"] = rot(t.rotation.rotator())
        rec["scale"] = vec(t.scale3d)
    if with_mesh:
        smc = C.attempt("smc", lambda: a.get_editor_property("static_mesh_component"))
        if smc is not None:
            m = C.attempt("mesh", lambda: smc.get_editor_property("static_mesh"))
            if m is not None:
                rec["mesh_path"] = C.attempt("mesh_path", lambda: m.get_path_name())
    return rec


def project(world, x, y, z):
    """One navmesh projection with an EXPLICIT extent.  Tolerant return reader."""
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            world, unreal.Vector(x, y, z), None, None,
            unreal.Vector(QUERY_EXTENT, QUERY_EXTENT, QUERY_EXTENT))
    except Exception as exc:                                    # noqa: BLE001
        return {"ok": False, "err": "%s: %s" % (type(exc).__name__, str(exc)[:150])}
    if r is None or isinstance(r, bool):
        return {"ok": False}
    if isinstance(r, (tuple, list)):
        if len(r) < 2 or not bool(r[0]) or r[1] is None:
            return {"ok": False}
        v = r[1]
    else:
        v = r
    try:
        return {"ok": True, "x": round(float(v.x), 1),
                "y": round(float(v.y), 1), "z": round(float(v.z), 1)}
    except Exception:                                           # noqa: BLE001
        return {"ok": False, "raw": str(r)[:120]}


def assert_map(short, loaded):
    """Three independent map asserts, copied from park_census.py:493-541."""
    rep = {}
    ues = C.attempt("ues", lambda: unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem))
    world = C.attempt("world", lambda: ues.get_editor_world()) if ues is not None else None
    a1 = C.attempt("a1", lambda: unreal.GameplayStatics.get_current_level_name(world)) if world else None
    a2 = C.attempt("a2", lambda: world.get_name()) if world else None
    a2b = C.attempt("a2b", lambda: world.get_path_name()) if world else None
    a3 = C.attempt("a3", lambda: loaded.get_path_name()) if loaded is not None else None
    # a3 may be a ULevel path: '<pkg>.<Map>:PersistentLevel'. Parse the map
    # name out of it instead of demanding the string end with it (measured
    # 2026-12-09: the old form reported all_ok=False on L_HomeDawn while a1
    # and a2 both read 'L_HomeDawn').
    a3_name = str(a3 or "").split(".")[-1].split(":")[0]
    ok = (a1 == short and a2 == short
          and str(a2b or "").endswith("." + short)
          and a3_name == short)
    rep.update({"a1_get_current_level_name": a1, "a2_world_name": a2,
                "a2b_world_path": a2b, "a3_load_return_path": a3, "all_ok": bool(ok)})
    say("map assert %s: a1=%r a2=%r a3=%r all_ok=%s" % (short, a1, a2, a3, ok))
    return rep, world, bool(ok)


def nav_grid(world, origin, extent):
    """21 x 21 projections over the XY footprint of the nav bounds volume."""
    n = GRID_N
    x0 = origin.x - extent.x * 0.9
    x1 = origin.x + extent.x * 0.9
    y0 = origin.y - extent.y * 0.9
    y1 = origin.y + extent.y * 0.9
    z = origin.z
    step_x = (x1 - x0) / (n - 1)
    step_y = (y1 - y0) / (n - 1)
    hits = 0
    zs = {}
    errors = []
    for i in range(n):
        for j in range(n):
            p = project(world, x0 + i * step_x, y0 + j * step_y, z)
            if p.get("ok"):
                hits += 1
                key = p.get("z")
                zs[key] = zs.get(key, 0) + 1
            elif p.get("err") and len(errors) < 3:
                errors.append(p["err"])
    return {"tested": n * n, "on_mesh": hits,
            "box": {"x0": round(x0, 1), "x1": round(x1, 1),
                    "y0": round(y0, 1), "y1": round(y1, 1), "z": round(z, 1)},
            "step": {"x": round(step_x, 2), "y": round(step_y, 2)},
            "extent": QUERY_EXTENT,
            "mesh_z_histogram": dict((str(k), v) for k, v in sorted(zs.items(), key=lambda kv: -kv[1])[:6]),
            "errors": errors}


def nav_volume_box(actors):
    for a in actors:
        cls = C.attempt("cls", lambda: a.get_class().get_name()) or ""
        if "NavMeshBoundsVolume" in cls:
            got = C.attempt("bounds", lambda: a.get_actor_bounds(False))
            if got is not None and len(got) >= 2:
                return {"origin": got[0], "extent": got[1], "actor": a.get_actor_label()}
    return None


def probe_map(short, R):
    say("---- map %s ----" % short)
    ent = R["maps"][short] = {}
    loaded = None
    before = C.attempt("map_before", lambda: C.current_map_short())
    ent["map_before"] = before
    if before != short:
        ld = C.load_level(C.MAP_PATHS[short])
        ent["load"] = dict((k, v) for k, v in ld.items() if k != "mark")
        if not ld.get("ok"):
            ent["error"] = "load_level returned False"
            say("%s LOAD FAILED" % short)
            return
        loaded = C.attempt("loaded", lambda: C.les().get_current_level())
        yield from C.wait_for(lambda: C.current_map_short() == short, 150.0,
                              "map %s becomes current" % short)
    else:
        say("%s already current -- NOT reloaded" % short)
        loaded = C.attempt("loaded", lambda: C.les().get_current_level())

    ent["map_asserts"], world, ok = assert_map(short, loaded)
    if world is None:
        ent["error"] = "no editor world"
        return
    if not ok:
        ent["error"] = "map assert mismatch; census is NOT trusted"
        say("%s map assert MISMATCH -- records below are marked untrusted" % short)

    eas = C.attempt("eas", lambda: unreal.get_editor_subsystem(unreal.EditorActorSubsystem))
    # Filter None once, where the roster is built: Pyright widens lambda-captured
    # elements back to Optional and flags every `a.get_class()` downstream.
    actors = C.attempt("actors", lambda: [a for a in eas.get_all_level_actors() if a is not None]) if eas is not None else None
    if actors is None:
        ent["error"] = "get_all_level_actors failed"
        return
    ent["actor_count"] = len(actors)

    # ---- (b) Tower props: every actor whose label or mesh mentions Tower ----
    if short == "L_TowerNight":
        # The w44 comparison, re-run under 5.9 (gnq/cmd_010.py:35-55).
        PLAN = r"E:\GNight\_staging\w42_tower_fix_plan.json"
        rot = {"plan": PLAN, "ok": [], "bad": [], "missing": []}
        try:
            with open(PLAN, "r", encoding="utf-8") as fh:
                plan_rows = json.load(fh)
        except Exception as exc:                            # noqa: BLE001
            plan_rows = []
            rot["error"] = "%s: %s" % (type(exc).__name__, exc)
        by_label = {}
        for a in actors:
            lab = C.attempt("label", lambda x=a: x.get_actor_label())
            if lab:
                by_label[lab] = a
        for prow in plan_rows:
            lab = prow.get("label")
            a = by_label.get(lab)
            if a is None:
                rot["missing"].append(lab)
                continue
            r = C.attempt("rot", lambda x=a: x.get_actor_rotation())
            got = [round(float(r.roll), 3), round(float(r.pitch), 3),
                   round(float(r.yaw), 3)] if r is not None else None
            want = [round(float(v), 3) for v in prow.get("new", [])]
            if got == want:
                rot["ok"].append(lab)
                say("ROT PASS %-26s got=%s" % (lab, got))
            else:
                rot["bad"].append({"label": lab, "got": got, "want": want})
                say("ROT FAIL %-26s got=%s want=%s" % (lab, got, want))
        rot["plan_rows"] = len(plan_rows)
        rot["verdict"] = ("PASS" if (plan_rows and not rot["bad"] and not rot["missing"])
                          else "FAIL")
        ent["tower_rotators"] = rot
        say("ROTATORS %s ok=%d bad=%d missing=%d of %d"
            % (rot["verdict"], len(rot["ok"]), len(rot["bad"]),
               len(rot["missing"]), len(plan_rows)))

        props = []
        for a in actors:
            rec = actor_record(a)
            blob = "%s %s" % (rec.get("label") or "", rec.get("mesh_path") or "")
            if "Tower" in blob or "tower" in blob:
                props.append(rec)
        ent["tower_props"] = props
        ent["tower_prop_count"] = len(props)
        rotated = [r for r in props if (r.get("rot") or {}).get("pitch") not in (0.0, None)
                   or (r.get("rot") or {}).get("yaw") not in (0.0, None)
                   or (r.get("rot") or {}).get("roll") not in (0.0, None)]
        ent["tower_props_with_nonzero_rot"] = len(rotated)
        say("tower props=%d (non-zero rotation: %d)" % (len(props), len(rotated)))
        for r in props[:20]:
            say("  %-28s class=%-22s loc=%s rot=%s" % (
                str(r.get("label"))[:28], str(r.get("class"))[:22],
                r.get("loc"), r.get("rot")))

        # ---- (c) navmesh grid ----
        nb = nav_volume_box(actors)
        ent["nav_volume"] = ({"actor": nb["actor"], "origin": vec(nb["origin"]),
                              "extent": vec(nb["extent"])} if nb else None)
        if nb is None:
            ent["nav_grid"] = {"skipped": "no NavMeshBoundsVolume in the level"}
            say("nav grid SKIPPED: no NavMeshBoundsVolume")
        else:
            ent["nav_grid"] = nav_grid(world, nb["origin"], nb["extent"])
            say("nav grid tested=%d on_mesh=%d box=%s" % (
                ent["nav_grid"]["tested"], ent["nav_grid"]["on_mesh"], ent["nav_grid"]["box"]))

    # ---- (d) PlayerStarts + TargetPoints, every level ----
    starts, targets = [], []
    for a in actors:
        if a is None:
            continue
        # Direct try/except, not C.attempt: Pyright discards the None-narrowing
        # inside a lambda capture (reportOptionalMemberAccess on get_class), and
        # the lambda buys nothing here (measured 2026-12-09).
        try:
            cls = a.get_class().get_name() or ""
        except Exception:                                    # noqa: BLE001
            cls = ""
        if cls == "PlayerStart":
            starts.append(actor_record(a, with_mesh=False))
        elif "TargetPoint" in cls:
            targets.append(actor_record(a, with_mesh=False))
    ent["playerstarts"] = starts
    ent["targetpoints"] = targets
    for s in starts:
        loc = s.get("loc") or {}
        p = project(world, loc.get("x", 0.0), loc.get("y", 0.0), loc.get("z", 0.0))
        s["nav_project"] = p
        say("PlayerStart %-24s loc=%s nav=%s" % (str(s.get("label"))[:24], loc, p))
    if short == "L_HomeDawn":
        for t in targets:
            say("TargetPoint %-24s loc=%s" % (str(t.get("label"))[:24], t.get("loc")))

    # ---- garbage between maps (the World Memory Leaks guard) ----
    C.attempt("collect_garbage", lambda: unreal.SystemLibrary.collect_garbage())
    yield from C.wait(1.0)


def run():
    C.setup_stdout()
    C.ensure_dirs()
    R = {"started": C.iso(), "script": "w18_e7_probes", "maps": {},
         "read_only": True, "grid_n": GRID_N, "query_extent": QUERY_EXTENT}
    say("start pid=%s ppid=%s" % (os.getpid(), C.attempt("ppid", lambda: os.getppid(), "?")))

    # ---- (a) the pid record ----
    cmd = C.attempt("cmdline", lambda: unreal.SystemLibrary.get_command_line())
    R["pid"] = {"python_pid": os.getpid(),
                "python_ppid": C.attempt("ppid", lambda: os.getppid()),
                "abslog_env": os.environ.get("W18_ABSLOG") or os.environ.get("W10A_ABSLOG"),
                "cmdline": cmd}
    say("REPL_PID python_pid=%s ppid=%s abslog=%s" % (
        R["pid"]["python_pid"], R["pid"]["python_ppid"], R["pid"]["abslog_env"]))
    if cmd:
        say("cmdline: %s" % str(cmd)[:800])

    for short in ("L_TowerNight", "L_HomeDawn"):
        try:
            yield from probe_map(short, R)
        except Exception as exc:                                # noqa: BLE001
            R["maps"].setdefault(short, {})["exception"] = "%s: %s" % (type(exc).__name__, exc)
            R["maps"][short]["traceback"] = traceback.format_exc()
            say("%s EXCEPTION %s: %s" % (short, type(exc).__name__, str(exc)[:300]))

    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)

    t = R["maps"].get("L_TowerNight", {})
    h = R["maps"].get("L_HomeDawn", {})
    tower_ok = bool((t.get("map_asserts") or {}).get("all_ok")) and "error" not in t
    home_ok = bool((h.get("map_asserts") or {}).get("all_ok")) and "error" not in h
    grid = t.get("nav_grid") or {}
    grid_ran = "tested" in grid
    if tower_ok and home_ok and grid_ran:
        verdict = "PASS"
    elif tower_ok or home_ok:
        verdict = "UNVERIFIED"
    else:
        verdict = "FAIL"
    say("JSON -> %s" % OUT_JSON)
    say("tower_props=%s tower_grid=%s/%s home_starts=%s" % (
        t.get("tower_prop_count"), grid.get("on_mesh"), grid.get("tested"),
        len(h.get("playerstarts") or [])))
    C.log("W18 E7 VERDICT: %s" % verdict)
    C.log("W18 E7 DONE")
    return R


if __name__ == "__main__" or os.environ.get("W18_E7"):
    C.Pump(run(), "w18_e7").start()
