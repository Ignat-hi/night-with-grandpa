"""w28_tower_rot_probe.py -- READ-ONLY post-5.9 liveness re-read of the Tower 13 rotators.

Closes the ROADMAP P2 row "Tower 13-rotator fix under strict 5.9 liveness -- no
post-5.9 re-read exists" (v_todos.md caveat: the cold verify `_staging/w44_tower_fresh_verify.json`
is 5.8-era; `ce1fa9e` re-saved all four maps on 5.9 and no later tower art
script ran, so the fix is *expected* intact but was never re-read).

Expectation source: `_staging/w42_tower_fix_plan.json` -- the 13 rows the W43
fix wrote, each with `now` (the pre-fix wrong value, roll=±90) and `new`
(the absolute target the fix wrote: [0, ±90, 0] / [0, 90, 180]). NOTE: the
w42 live census `rot` field is the PRE-FIX state by construction; the first
draft of this probe compared against it and reported 13 false FAILs (the live
read [0, ±90, 0] is the CORRECT post-fix state). See the w28 receipt.

Checks (all read-only):
  * loads L_TowerNight ONCE and asserts map identity three ways;
  * enumerates EVERY actor with EditorActorSubsystem.get_all_level_actors();
  * all 13 plan labels present and live rot == plan `new` (tol 0.01 deg,
    components read by name roll/pitch/yaw), loc == plan `loc` (0.1 cm),
    scale == census scale (0.01);
  * every NON-plan StaticMeshActor has |roll| and |pitch| <= 0.01 (the w42
    census property: only the wall turns carry a nonzero pitch in the fixed
    state; everything else is yaw-only);
  * label set diff vs the w42 census rows (77): removed -> FAIL, added -> note.

Writes only E:\\GNight\\_staging\\roadmap\\w28\\w28_tower_rot_probe.json.
Marker line 'W28T DONE' for the runner poll.
"""
import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace", write_through=True)

MAP = "/Game/GrandpaNight/Maps/L_TowerNight"
OUT = r"E:\GNight\_staging\roadmap\w28\w28_tower_rot_probe.json"
PLAN = r"E:\GNight\_staging\w42_tower_fix_plan.json"
CENSUS = r"E:\GNight\_staging\w42_tower_rot_census.json"
ROT_TOL = 0.01
LOC_TOL = 0.1
SCALE_TOL = 0.01


def say(msg):
    print("[W28T] %s" % msg, flush=True)


def _r(v):
    return [float(v.x), float(v.y), float(v.z)]


def _rot(rot):
    # components read BY NAME: rot.roll, rot.pitch, rot.yaw (w13's positional
    # [pitch,yaw,roll] read is the artefact this order guards against)
    return [round(float(rot.roll), 4), round(float(rot.pitch), 4),
            round(float(rot.yaw), 4)]


def _write(payload):
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=1, default=str)
    except OSError as exc:
        say("FATAL: cannot write %s: %s: %s" % (OUT, type(exc).__name__, exc))


def _log_line():
    cands = []
    for k in ("W28_ABSLOG", "W27_ABSLOG"):
        v = os.environ.get(k)
        if v:
            cands.append(v)
    cands.append(r"E:\GNight\_staging\w28_tower_rot_probe.log")
    cands.append(r"E:\GNight\Saved\Logs\NightWithGrandpa.log")
    problems = []
    for path in cands:
        try:
            with open(path, "rb") as fh:
                fh.seek(0, 2)
                size = fh.tell()
                fh.seek(max(0, size - (1 << 19)))
                blob = fh.read()
        except OSError as exc:
            problems.append("%s: %s" % (path, exc))
            continue
        text = blob.decode("utf-8", "replace")
        for line in reversed(text.splitlines()):
            if (("Cmd: MAP LOAD FILE=" in line and "L_TowerNight.umap" in line)
                    or ("LogPlayLevel" in line and "L_TowerNight" in line)):
                return path, line.strip(), []
        problems.append("%s: readable, no L_TowerNight load line in tail" % path)
    return None, None, problems


def run(unreal):
    errors = []
    started = __import__("datetime").datetime.utcnow().strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    summary = {"map": MAP, "out": OUT, "rot_order": "roll,pitch,yaw (deg)",
               "rot_tol_deg": ROT_TOL, "loc_tol_cm": LOC_TOL,
               "expectation_source": PLAN,
               "verdict": "FAIL", "started_utc": started}

    try:
        with open(PLAN, "r", encoding="utf-8") as fh:
            plan = json.load(fh)
        with open(CENSUS, "r", encoding="utf-8") as fh:
            census = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        say("FATAL: cannot read plan/census: %s: %s"
            % (type(exc).__name__, exc))
        summary["errors"] = ["plan read failed: %s" % exc]
        _write(summary)
        return 2
    census_rows = {r["label"]: r for r in census.get("rows", [])}
    plan_by_label = {r["label"]: r for r in plan}
    say("plan rows=%d census rows=%d" % (len(plan), len(census_rows)))
    if len(plan) != 13:
        errors.append("plan has %d rows, not 13" % len(plan))

    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    if les is None or eas is None or ues is None:
        summary["errors"] = errors + ["subsystem unavailable"]
        _write(summary)
        return 2

    loaded = None
    load_how = "LevelEditorSubsystem.load_level"
    try:
        loaded = les.load_level(MAP)
    except Exception as exc:  # noqa: BLE001
        errors.append("load_level raised %s: %s" % (type(exc).__name__, exc))
    if not loaded:
        load_how = "EditorLoadingAndSavingUtils.load_map"
        try:
            loaded = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
        except Exception as exc:  # noqa: BLE001
            errors.append("load_map raised %s: %s" % (type(exc).__name__, exc))
            loaded = None
    if not loaded:
        say("FATAL: could not load %s" % MAP)
        summary["errors"] = errors + ["cannot load map"]
        _write(summary)
        return 2

    w = ues.get_editor_world()
    wname = w.get_name() if w else None
    wpath = w.get_path_name() if w else None
    cur_pkg = None
    try:
        cur = les.get_current_level()
        if cur is not None:
            cur_pkg = cur.get_outermost().get_name()
    except Exception as exc:  # noqa: BLE001
        errors.append("get_current_level raised %s: %s"
                      % (type(exc).__name__, exc))
    lpath, lline, lprob = _log_line()
    asserts = {"load_how": load_how, "way1_level_package": cur_pkg,
               "way2_world_name": wname, "way2b_world_path": wpath,
               "way3_log_path": lpath, "way3_log_line": lline,
               "way3_unavailable_reasons": lprob}
    say("way1 package=%r way2 world=%r way2b path=%r"
        % (cur_pkg, wname, wpath))
    say("way3 log line=%r" % (lline,))
    ok1 = bool(cur_pkg and cur_pkg.endswith("L_TowerNight"))
    ok2 = (wname == "L_TowerNight")
    if not (ok1 and ok2):
        say("FATAL wrong world after load")
        summary["asserts"] = asserts
        summary["errors"] = errors + ["map assertion failed"]
        _write(summary)
        return 2
    summary["asserts"] = asserts

    actors = list(eas.get_all_level_actors())
    class_hist = {}
    sm = []
    for a in actors:
        try:
            label = a.get_actor_label()
        except Exception as exc:  # noqa: BLE001
            errors.append("label read failed: %s" % exc)
            continue
        try:
            cls = a.get_class().get_name()
        except Exception as exc:  # noqa: BLE001
            errors.append("%s: class read failed: %s" % (label, exc))
            continue
        class_hist[cls] = class_hist.get(cls, 0) + 1
        if cls != "StaticMeshActor":
            continue
        rec = {"label": label, "class": cls}
        try:
            rec["rot_rpy"] = _rot(a.get_actor_rotation())
            rec["loc"] = _r(a.get_actor_location())
            rec["scale"] = _r(a.get_actor_scale3d())
        except Exception as exc:  # noqa: BLE001
            errors.append("%s: transform read failed: %s" % (label, exc))
            rec["rot_rpy"] = None
        sm.append(rec)

    say("actors enumerated=%d static_mesh=%d" % (len(actors), len(sm)))
    summary["class_hist"] = class_hist
    summary["actors"] = len(actors)
    summary["static_mesh"] = len(sm)

    sm_by_label = {}
    for rec in sm:
        sm_by_label.setdefault(rec["label"], []).append(rec)

    exp_rows = []
    bad = []
    missing = []
    for row in plan:
        lab = row["label"]
        want_rot = row["new"]  # absolute post-fix target the W43 fix wrote
        want_loc = row["loc"]
        crow = census_rows.get(lab)
        want_scale = crow["scale"] if crow else [1.0, 1.0, 1.0]
        got_list = sm_by_label.get(lab) or []
        if not got_list:
            missing.append(lab)
            say("EXPECTED MISSING %s" % lab)
            continue
        got = got_list[0]
        rec = {"label": lab, "want_rot": want_rot, "want_loc": want_loc,
               "want_scale": want_scale, "got": got,
               "plan_now_pre_fix": row.get("now")}
        if got.get("rot_rpy") is None:
            bad.append(lab)
            rec["why"] = "rotation unread"
            say("EXPECTED bad   %-22s rotation unread" % lab)
            exp_rows.append(rec)
            continue
        drot = max(abs(got["rot_rpy"][i] - float(want_rot[i]))
                   for i in range(3))
        dloc = max(abs(got["loc"][i] - float(want_loc[i])) for i in range(3))
        dscale = max(abs(got["scale"][i] - float(want_scale[i]))
                     for i in range(3))
        rec["drot_max_deg"] = round(drot, 4)
        rec["dloc_max_cm"] = round(dloc, 4)
        rec["dscale_max"] = round(dscale, 4)
        ok = drot <= ROT_TOL and dloc <= LOC_TOL and dscale <= SCALE_TOL
        rec["ok"] = ok
        if ok:
            say("EXPECTED ok    %-22s rot_rpy=%s want=%s drot=%.4f dloc=%.4f"
                % (lab, got["rot_rpy"], want_rot, drot, dloc))
        else:
            bad.append(lab)
            say("EXPECTED bad   %-22s rot_rpy=%s want=%s drot=%.4f dloc=%.4f "
                "dscale=%.4f" % (lab, got["rot_rpy"], want_rot, drot, dloc,
                                 dscale))
        exp_rows.append(rec)

    # NON-plan StaticMeshActors must be yaw-only (roll=0, pitch=0)
    nontarget_bad = []
    for rec in sm:
        if rec["label"] in plan_by_label:
            continue
        r = rec.get("rot_rpy")
        if r is None:
            continue
        if abs(r[0]) > ROT_TOL or abs(r[1]) > ROT_TOL:
            nontarget_bad.append({"label": rec["label"], "rot_rpy": r})
    for p in nontarget_bad:
        say("NONTARGET tilt %s rot_rpy=%s" % (p["label"], p["rot_rpy"]))

    live_labels = sorted(sm_by_label.keys())
    census_labels = sorted(census_rows.keys())
    removed = [l for l in census_labels if l not in sm_by_label]
    added = [l for l in live_labels if l not in census_rows]
    for l in removed:
        say("CENSUS label absent now: %s" % l)
    for l in added:
        say("EXTRA StaticMeshActor not in census: %s" % l)

    fail = []
    if bad:
        fail.append("expected_bad=%d" % len(bad))
    if missing:
        fail.append("expected_missing=%d" % len(missing))
    if len(exp_rows) != 13:
        fail.append("expected_checked=%d" % len(exp_rows))
    if nontarget_bad:
        fail.append("nontarget_tilt=%d" % len(nontarget_bad))
    if removed:
        fail.append("census_removed=%d" % len(removed))
    if errors:
        fail.append("errors=%d" % len(errors))
    verdict = "PASS" if not fail else "FAIL"
    summary.update({
        "expected_ok": [r["label"] for r in exp_rows if r.get("ok")],
        "expected_bad": bad, "expected_missing": missing,
        "expected_rows": exp_rows,
        "nontarget_tilt": nontarget_bad,
        "census_removed": removed, "census_added": added,
        "live_static_mesh_labels": live_labels,
        "errors": errors, "fail_reasons": fail, "verdict": verdict,
    })
    say("SUMMARY actors=%d sm=%d expected_ok=%d expected_bad=%d "
        "expected_missing=%d nontarget_tilt=%d removed=%d added=%d errors=%d"
        % (len(actors), len(sm), len(summary["expected_ok"]), len(bad),
           len(missing), len(nontarget_bad), len(removed), len(added),
           len(errors)))
    say("VERDICT %s%s" % (verdict, (" (" + ", ".join(fail) + ")") if fail
                          else ""))
    _write(summary)
    say("wrote %s" % OUT)
    say("W28T DONE")
    return 0


def main():
    try:
        import unreal
    except ImportError as exc:
        say("DRY: unreal not importable (%s) -- nothing done" % exc)
        return 0
    return run(unreal)


if __name__ == "__main__":
    raise SystemExit(main())
