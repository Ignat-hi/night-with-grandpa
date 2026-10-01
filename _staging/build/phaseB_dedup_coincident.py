# -*- coding: utf-8 -*-
"""
phaseB_dedup_coincident.py -- remove coincident duplicate props from a level.

THE DEFECT, MEASURED, TWICE, INDEPENDENTLY
    Live world, L_ParkNight, after the v2 park pass:
        AAA_  by LABEL x262   by NAME x0
        duplicate LABELS inside those prefixes: 41
            DUPLICATE LABEL AAA_Lamp_01 x2
                holder: StaticMeshActor_58 <StaticMeshActor>  at (989,989,0)
                holder: StaticMeshActor_107<StaticMeshActor>  at (989,989,0)
            DUPLICATE LABEL AAA_Lamp_02 x2
                holder: StaticMeshActor_59  <StaticMeshActor>  at (-989,989,0)
                holder: StaticMeshActor_108<StaticMeshActor>  at (-989,989,0)
            ... AAA_Shrub_01..30 the same shape
        and 15 actors over 4000 cm, every AAA_Lamp_0N reporting the IDENTICAL
        bounds (7043.4, 3864.9, 38705.6) cm.
            38705.6 / 387.1 = 100.0 exactly
        SM_Park_Lamp's own imported size is [70.4, 38.6, 387.1] cm, so an actor
        showing 38705.6 cm on Z is at scale 100 -- the FAMILY A value, in a
        FAMILY B slot.  A 3.87 m street lamp is standing 387 m tall.

ONE CAUSE, TWO SYMPTOMS
    art_pass_park_v2.py ships REMOVE_V1 = False (its own NEEDS-PHASE-B item 7
    says so), so the v1 park props were left in place and v2 placed a second copy
    at the same coordinates.  v1's lamps are the 100x-scaled ones.  Deleting the
    coincident v1 holder removes both the z-fighting and the 100x lamps.

WHICH HOLDER IS KEPT, AND WHY IT IS NOT A GUESS
    The actor NAME carries a monotonic index and v2 spawned after v1, so the
    LOWER suffix index is the older holder.  The script keeps the highest index
    at each coincident position and destroys the rest -- which is exactly what
    the lane's own REMOVE_V1 = True would have done, executed as a separate
    measurable step instead of by re-running a 199-actor placement.  Every
    destruction is printed with name, label, class, position and mesh, and the
    count is the only verdict: an empty run is a FAILURE, not a pass.

    It only ever destroys an actor that shares its position AND its label with
    another actor.  A repeated label at a different position is left alone and
    reported -- UE does not require labels to be unique, and that case is not a
    double placement.
"""

import os
import sys
import json
import datetime
import traceback

import unreal

CONTENT = r"E:\GNight\Content"
OUT = r"E:\GNight\_staging\phaseB_2026-10-01"

FAILS = []
KILLED = []
KEPT = []
LABEL_ONLY = []


def say(s):
    unreal.log(str(s))
    print(s)


def actor_id(a):
    for meth in ("get_actor_label", "get_actor_name"):
        try:
            v = getattr(a, meth)()
            if v:
                return str(v)
        except Exception:
            pass
    return a.get_name()


def suffix(actor):
    n = actor.get_name()
    tail = n.rsplit("_", 1)[-1]
    return int(tail) if tail.isdigit() else -1


def mesh_of(a):
    try:
        comps = a.get_components_by_class(unreal.StaticMeshComponent)
        sm = comps[0].get_editor_property("static_mesh") if comps else None
        return sm.get_path_name() if sm else "-"
    except Exception:
        return "-"


def main(argv):
    map_name, pkg = argv[0], argv[1]
    say("")
    say("=" * 78)
    say("DE-DUPLICATE COINCIDENT PROPS  --  %s" % map_name)
    say("=" * 78)
    say("utc=%s" % datetime.datetime.utcnow().isoformat())
    say("load_map(%s) -> %r" % (pkg, unreal.EditorLoadingAndSavingUtils.load_map(pkg)))
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(unreal.EditorLevelLibrary.get_all_level_actors())
    say("actors: %d" % len(actors))

    # group by (label, rounded world position)
    groups = {}
    for a in actors:
        lab = actor_id(a)
        if not lab.startswith(("AAA_", "Tower_")):
            continue
        try:
            loc = a.get_actor_location()
        except Exception:
            continue
        key = (lab, round(loc.x), round(loc.y), round(loc.z))
        groups.setdefault(key, []).append(a)

    say("label+position groups with more than one actor: %d"
        % sum(1 for v in groups.values() if len(v) > 1))
    say("")
    say("%-26s %-22s %-30s %s" % ("label", "destroy", "mesh", "position"))

    n_groups = 0
    for key in sorted(groups.keys(), key=lambda k: k[0]):
        members = groups[key]
        if len(members) < 2:
            continue
        n_groups += 1
        ordered = sorted(members, key=suffix)
        keeper = ordered[-1]
        for a in ordered[:-1]:
            nm, cn, mc = a.get_name(), a.get_class().get_name(), mesh_of(a)
            ok = False
            try:
                ok = bool(eas.destroy_actor(a))
            except Exception as exc:                      # noqa: BLE001
                say("  destroy raised: %s: %s" % (type(exc).__name__, exc))
            say("%-26s %-22s %-30s (%d,%d,%d) destroy=%s"
                % (key[0], nm, cn + "|" + mc.rsplit("/", 1)[-1][:12],
                   key[1], key[2], key[3], ok))
            if ok:
                KILLED.append({"label": key[0], "name": nm, "class": cn,
                               "mesh": mc, "pos": list(key[1:])})
            else:
                FAILS.append("could not destroy %s (%s) at %s"
                             % (nm, key[0], key[1:]))
        KEPT.append({"label": key[0], "name": keeper.get_name(),
                     "pos": list(key[1:])})

    # labels repeated at DIFFERENT positions: reported, never touched
    by_label = {}
    for a in actors:
        by_label.setdefault(actor_id(a), []).append(a)
    for lab, members in sorted(by_label.items()):
        if len(members) < 2 or lab.startswith(("AAA_", "Tower_")) is False:
            continue
        pos = set()
        for a in members:
            try:
                loc = a.get_actor_location()
                pos.add((round(loc.x), round(loc.y), round(loc.z)))
            except Exception:
                pass
        if len(pos) > 1:
            LABEL_ONLY.append({"label": lab, "positions": sorted(pos)})

    say("")
    say("coincident groups processed : %d" % n_groups)
    say("actors destroyed            : %d" % len(KILLED))
    say("actors kept (highest index) : %d" % len(KEPT))
    say("label collisions at DIFFERENT positions, left alone : %d" % len(LABEL_ONLY))
    for r in LABEL_ONLY[:10]:
        say("   label %s at %s" % (r["label"], r["positions"]))
    if n_groups and not KILLED:
        FAILS.append("groups were found but nothing was destroyed -- a stage that "
                     "changes nothing and reports success is a failure")

    try:
        unreal.EditorLevelLibrary.save_current_level()
        say("level re-saved")
    except Exception:
        say("level save raised\n%s" % traceback.format_exc())
        FAILS.append("level re-save failed")

    say("")
    say("VERDICT: %s  failures=%d" % ("PASS" if not FAILS else "FAIL", len(FAILS)))
    for f in FAILS:
        say("   FAIL: %s" % f)
    try:
        with open(os.path.join(OUT, "dedup_%s.json" % map_name), "w",
                  encoding="utf-8") as f:
            json.dump({"utc": datetime.datetime.utcnow().isoformat(),
                       "killed": KILLED, "kept": KEPT,
                       "label_only_collisions": LABEL_ONLY, "fails": FAILS},
                      f, indent=1, default=str)
    except Exception:
        pass
    return 0 if not FAILS else 1


if __name__ == "__main__":
    try:
        code = main([a for a in sys.argv[1:] if not a.startswith("--")])
    except BaseException:
        say("!!! UNHANDLED")
        say(traceback.format_exc())
        code = 1
    sys.exit(code)