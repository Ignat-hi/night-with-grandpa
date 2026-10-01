# home_verify.py - fresh-load L_HomeDawn and prove the resave did not lose actors.
#
# WHY THIS EXISTS
# ---------------
# Adding one TargetPoint took the package from 195,999 B to 147,135 B, a 25%
# shrink. A save that removes a quarter of a map needs proving, not assuming:
# the byte scan shows the name strings survived, but a name table is not an
# actor table. This re-loads the map from disk and compares the full census
# against the 50-actor census home_actors.json recorded immediately before the
# save, so a dropped mesh or a dropped nav actor is a hard failure.
#
# Load ONCE and assert the map three ways (EditorStartupMap pins the park).

import json
import sys
import traceback

import unreal

REPORT = r"E:\GNight\_staging\home_verify.json"
PRIOR = r"E:\GNight\_staging\home_actors.json"
MAP = "/Game/GrandpaNight/Maps/L_HomeDawn"
MAP_NAME = "L_HomeDawn"

out = {"ok": False, "map": MAP, "errors": [], "checks": []}


def log(m):
    unreal.log("[HOMEVER] " + str(m))


def check(name, ok, detail=""):
    out["checks"].append({"check": name, "ok": bool(ok), "detail": detail})
    log("%-46s %s  %s" % (name, "OK" if ok else "*** FAIL ***", detail))
    return bool(ok)


def census():
    rows = []
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        try:
            rows.append((a.get_name(), a.get_actor_label(), a.get_class().get_name()))
        except Exception as exc:  # noqa: BLE001
            out["errors"].append("census read failed: %r" % (exc,))
    return rows


def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not les.load_level(MAP):
        raise RuntimeError("load_level(%s) returned False" % MAP)

    probes = {
        "editor world name": str(unreal.EditorLevelLibrary.get_editor_world().get_name()),
        "package path": str(les.get_current_level().get_path_name()),
        "outer package": str(les.get_current_level().get_outermost().get_name()),
    }
    out["map_probes"] = probes
    agree = [k for k, v in probes.items() if MAP_NAME in v]
    if len(agree) < 3:
        raise RuntimeError("level not confirmed by 3 probes: %r" % probes)
    log("level confirmed by %d probes: %s" % (len(agree), agree))

    rows = census()
    out["actor_count"] = len(rows)
    out["actors"] = [{"name": n, "label": l, "class": c} for (n, l, c) in rows]
    log("actors after a fresh disk load: %d" % len(rows))

    # compare against the census taken immediately before the save.
    # The prior file stores after_by_label as {OBJECT_NAME: LABEL}, so the two
    # sides have to be compared in the same space or the diff is meaningless.
    # The first version of this check did set(dict.keys()) - which is object
    # NAMES - against a set of LABEL values, and duly reported all 50 actors
    # "lost" while the census printed them all sitting right there.
    prior = {}
    try:
        with open(PRIOR, encoding="utf-8") as fh:
            pj = json.load(fh)
        prior = pj["census"].get("after_by_label", {})
    except Exception as exc:  # noqa: BLE001
        out["errors"].append("could not read prior census: %r" % (exc,))

    now_by_name = {n: l for (n, l, _) in rows}
    now_labels = set(l for (_, l, _) in rows)
    now_names = set(n for (n, _, _) in rows)

    # 1. nothing lost, compared NAME->LABEL on both sides
    lost_names = sorted(set(prior) - now_names)
    check("no actor lost across the resave (by object name)", not lost_names,
          "prior=%d now=%d lost=%s" % (len(prior), len(now_names), lost_names))

    relabelled = sorted(n for n in now_names if n in prior and prior[n] != now_by_name[n])
    check("no actor changed label across the resave", not relabelled, str(relabelled))

    missing_labels = sorted(v for v in prior.values() if v not in now_labels)
    check("no actor lost across the resave (by label)", not missing_labels, str(missing_labels))

    # 2. protected nav + antagonist actors, by LABEL
    for want in ("NavMeshBoundsVolume_Home", "RecastNavMesh-Default", "BP_Threat_C_0",
                 "PlayerStart_Home"):
        check("protected actor present: " + want, want in now_labels or want in now_names)

    # 3. the actor this session added
    check("TP_Stairwell present", "TP_Stairwell" in now_labels or "TP_Stairwell" in now_names)

    # 4. the corridor zone is still the ONE the level had, not a duplicate
    hz = [l for (_, l, _) in rows if l.startswith("HZ_")]
    check("exactly 5 HZ_* audio zones (no duplicate corridor)",
          len(hz) == 5, "found %d: %s" % (len(hz), sorted(hz)))
    check("corridor zone is HZ_H2_Corridor", "HZ_H2_Corridor" in hz)
    check("no Zone_Corridor duplicate was added", "Zone_Corridor" not in now_labels)

    # 5. all 19 static mesh actors still placed. NINETEEN, not twenty: the
    # level places 19 StaticMeshActors (18 Home_* pieces plus SM_Home_Ground),
    # which is also the 19 authored SM_Home_* assets now that the three
    # _W3 UV-round orphans are gone. The first version of this check expected
    # 20 and duly failed a map that had lost nothing.
    sm = [l for (_, l, c) in rows if c == "StaticMeshActor"]
    check("static mesh actors still 19", len(sm) == 19, "found %d" % len(sm))
    for want in ("Home_Walls", "Home_Floor", "Home_Roof", "Home_Ceiling",
                 "SM_Home_Ground"):
        check("mesh actor present: " + want, want in sm)

    # 6. the stairwell is LIT and the shaft is a real TargetPoint destination
    check("Lamp_Stairwell still present", "Lamp_Stairwell" in now_labels)
    tps = sorted(l for (_, l, c) in rows if c == "TargetPoint")
    check("8 TargetPoints now (7 prior + TP_Stairwell)", len(tps) == 8, str(tps))

    out["ok"] = all(c["ok"] for c in out["checks"])
    log("ALL CHECKS PASS" if out["ok"] else "*** SOME CHECKS FAILED ***")


try:
    main()
except Exception:
    out["ok"] = False
    out["errors"].append(traceback.format_exc())
    unreal.log_error("[HOMEVER] FAILED:\n" + traceback.format_exc())
finally:
    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    log("wrote " + REPORT + " ok=%s" % out["ok"])
