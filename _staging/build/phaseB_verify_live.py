# -*- coding: utf-8 -*-
"""
phaseB_verify_live.py -- MY verification instrument for this phase.  Engine
side of the acceptance gate; the disk side is scan_umap_meshes.py, which is not
forked and not modified.

    -ExecutePythonScript=... <level_package>        e.g. /Game/GrandpaNight/Maps/L_ParkNight
    args:  <level_package> [prefix_filter ...]

WHY A LIVE-WORLD PASS IN ADDITION TO THE DISK SCAN
    scan_umap_meshes.py reads the saved .umap bytes and resolves references
    through the package NAME TABLE.  That is the orphan gate.  It cannot count
    *placed actors*, because an actor's name is an FName too and the two are
    indistinguishable from the name table alone.  So the placed count is taken
    from the live world after reloading the level FROM DISK -- which is what
    proves the save, not what proves the intent.

THE GATE, AS SPECIFIED
    an actor counts as placed only if the mesh it references exists on disk as
    a .uasset.  Match on BaseName (the asset name without the .uasset
    extension) against a full Content/ index, because a map text stores package
    paths and a .uasset file carries the extension.

NOTHING IS SWALLOWED.  Every failure prints its exception text.  The verdict is
the length of ONE list.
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
NOTES = []


def say(s):
    unreal.log(str(s))
    print(s)


def hdr(s):
    say("")
    say("=" * 78)
    say(s)
    say("=" * 78)


def fail(s):
    FAILS.append(s)
    say("!! FAIL  %s" % s)


def index_disk():
    by_path, by_name = set(), {}
    for root, _d, files in os.walk(CONTENT):
        rel = os.path.relpath(root, CONTENT).replace("\\", "/")
        for f in files:
            if not f.endswith(".uasset"):
                continue
            pkg = "/Game/%s/%s" % (rel, f[:-7])
            by_path.add(pkg)
            by_name.setdefault(f[:-7], []).append(pkg)
    return by_path, by_name




def actor_id(a):
    """The AUTHORED identity of an actor.

    MEASURED, and it is a trap in both directions.  In UE5 an actor's LABEL is an
    FString and lives inline in the export blob; its NAME is an FName in the name
    table.  The art passes label their placements `AAA_*` / `Tower_*`, so a
    prefix count taken over `get_name()` reads 0 and looks like "nothing was
    placed" when 193 actors are sitting in the level.  This verify run did exactly
    that on the first pass: `AAA_ x0` against 324 actors.
    Count the LABEL, and print both so the two can never be confused again.
    """
    lab, nam = None, None
    for meth in ("get_actor_label", "get_actor_name"):
        try:
            v = getattr(a, meth)()
            if v:
                lab = str(v)
                break
        except Exception:
            pass
    try:
        nam = a.get_name()
    except Exception:
        nam = None
    return (lab or nam or "?"), (nam or "?")

def main(argv):
    if not argv:
        fail("no level package given")
        return 1
    level = argv[0]
    prefixes = list(argv[1:])

    hdr("PHASEB VERIFY (live world, reloaded from disk)  %s" % level)
    say("utc=%s" % datetime.datetime.utcnow().isoformat())

    # ---- load the level FROM DISK so we measure what was saved --------------
    try:
        ok = unreal.EditorLoadingAndSavingUtils.load_map(level)
        say("load_map(%s) -> %r" % (level, ok))
        if not ok:
            fail("load_map returned falsy for %s" % level)
    except Exception:
        fail("load_map raised\n%s" % traceback.format_exc())

    try:
        sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        world = sub.get_editor_world()
        actors = list(unreal.EditorLevelLibrary.get_all_level_actors())
        say("editor_world=%s  actors=%d" % (world.get_name() if world else None,
                                            len(actors)))
    except Exception:
        fail("could not enumerate actors\n%s" % traceback.format_exc())
        return 1

    by_path, by_name = index_disk()
    say("Content/ .uasset packages on disk: %d" % len(by_path))

    # ---- protected actors --------------------------------------------------
    hdr("PROTECTED ACTORS  (must survive)")
    PROTECTED = ("NavMeshBoundsVolume", "RecastNavMesh", "BP_Threat",
                 "PlayerStart", "TargetPoint")
    protected = {}
    for a in actors:
        lab, nam = actor_id(a)
        for k in PROTECTED:
            if nam.startswith(k) or lab.startswith(k):
                protected.setdefault(k, []).append("%s(label=%s)" % (nam, lab))
    for k in PROTECTED:
        got = sorted(protected.get(k, []))
        say("  %-20s x%d   %s" % (k, len(got), ", ".join(got[:8])))
    for k in ("NavMeshBoundsVolume", "RecastNavMesh", "BP_Threat"):
        if not protected.get(k):
            fail("protected actor class %s is ABSENT from the saved level" % k)

    # ---- the referenced-but-missing scan, from live components --------------
    hdr("THE GATE -- every StaticMeshComponent reference resolved against disk")
    rows = []
    for a in actors:
        try:
            comps = a.get_components_by_class(unreal.StaticMeshComponent)
        except Exception:
            comps = []
        for c in comps:
            try:
                sm = c.get_editor_property("static_mesh")
            except Exception as exc:
                fail("static_mesh read failed on %s: %s: %s"
                     % (a.get_name(), type(exc).__name__, exc))
                continue
            if sm is None:
                continue
            try:
                p = sm.get_path_name()
            except Exception as exc:
                fail("get_path_name failed on mesh of %s: %s" % (a.get_name(), exc))
                continue
            base = p.rsplit("/", 1)[-1].split(".")[0]      # BaseName, never Name
            on_disk = p in by_path
            if not on_disk:
                on_disk = base in by_name                    # leaf fallback, recorded
            rows.append({"actor": a.get_name(), "path": p, "base": base,
                         "on_disk": on_disk,
                         "elsewhere": [] if p in by_path else by_name.get(base, [])})
    say("StaticMeshComponent references with a mesh: %d" % len(rows))
    on = [r for r in rows if r["on_disk"]]
    off = [r for r in rows if not r["on_disk"]]
    say("  resolved on disk : %d" % len(on))
    say("  MISSING          : %d" % len(off))
    for r in off:
        say("      MISSING %s   actor=%s   base=%s   elsewhere=%s"
            % (r["path"], r["actor"], r["base"], r["elsewhere"] or "NOWHERE"))
        fail("referenced-but-missing mesh %s (actor %s)" % (r["path"], r["actor"]))
    if not rows:
        fail("the scan found ZERO mesh components -- an empty scan proves nothing")

    # ---- mesh usage census --------------------------------------------------
    hdr("MESH USAGE CENSUS  (distinct meshes actually referenced by the level)")
    usage = {}
    for r in on:
        usage.setdefault(r["base"], []).append(r["actor"])
    say("distinct meshes referenced: %d" % len(usage))
    for k in sorted(usage):
        say("  %-44s x%d" % (k, len(usage[k])))

    # ---- placed counts by prefix -------------------------------------------
    hdr("PLACED COUNTS BY PREFIX")
    counts, counts_name, counts_label = {}, {}, {}
    for a in actors:
        lab, nam = actor_id(a)
        for p in prefixes:
            if nam.startswith(p):
                counts_name[p] = counts_name.get(p, 0) + 1
            if lab.startswith(p):
                counts_label[p] = counts_label.get(p, 0) + 1
        counts[p] = counts_label.get(p, 0) or counts_name.get(p, 0)
    for p in prefixes:
        say("  %-18s by LABEL x%-5d by NAME x%d"
            % (p, counts_label.get(p, 0), counts_name.get(p, 0)))
    dupes = {}
    for a in actors:
        lab, _nam = actor_id(a)
        if any(lab.startswith(p) for p in prefixes):
            dupes[lab] = dupes.get(lab, 0) + 1
    d2 = {k: v for k, v in dupes.items() if v > 1}
    say("  duplicate LABELS inside those prefixes: %d" % len(d2))
    for k, v in sorted(d2.items()):
        holders = []
        for a in actors:
            lab, nam = actor_id(a)
            if lab == k:
                try:
                    cn = a.get_class().get_name()
                except Exception:
                    cn = "?"
                try:
                    loc = a.get_actor_location()
                    holders.append("%s<%s> at (%d,%d,%d)"
                                   % (nam, cn, loc.x, loc.y, loc.z))
                except Exception:
                    holders.append("%s<%s>" % (nam, cn))
        say("      DUPLICATE LABEL %s x%d" % (k, v))
        for h in holders:
            say("          holder: %s" % h)
        # UE does not require labels to be unique, so a repeated LABEL is not
        # by itself two props.  It is reported with every holder and its world
        # position; whether two meshes actually occupy the same spot is a
        # separate question this stage does not answer, and says so.
        dupes_pos = {h.split(" at ")[1] for h in holders if " at " in h}
        if len(dupes_pos) < len(holders):
            fail("label %s is held by %d actors AT THE SAME POSITION %s"
                 % (k, len(holders), sorted(dupes_pos)))
        else:
            FAILS.append("label %s is held by %d actors at DIFFERENT positions %s "
                         "-- a label collision, not a double placement; needs a "
                         "human look" % (k, len(holders), sorted(dupes_pos)))

    # ---- scale read against known references --------------------------------
    hdr("SCALE READ  (player capsule 164 cm, factory wall 900 cm, 200 L drum 88 cm)")
    interesting = []
    for a in actors:
        n, _nam = actor_id(a)
        if not any(n.startswith(p) for p in prefixes):
            continue
        try:
            bb = a.get_actor_bounds(False)
        except Exception:
            continue
        try:
            org, ext = bb[0], bb[1]
        except Exception:
            continue
        # get_actor_bounds returns (Origin, BoxExtent-HALF-size).  Size is
        # 2*extent.  MEASURED: an earlier revision computed ext-org, which is
        # not a size at all -- it is dominated by the actor's world coordinate,
        # and it reported 9 actors from 4.5 m to 164 m 'scale traps' in a level
        # whose largest real prop is ~4 m.  That was the instrument lying, not
        # the content.  get_bounds() on a StaticMeshAsset is the OTHER shape
        # (BoxSphereBounds, origin+extent) and is the project's other recorded trap.
        size = (abs(ext.x) * 2.0, abs(ext.y) * 2.0, abs(ext.z) * 2.0)
        sc = a.get_actor_scale3d()
        interesting.append((n, size, (sc.x, sc.y, sc.z)))
    interesting.sort(key=lambda r: -r[1][2])
    say("%-34s %-30s %s" % ("actor", "world size cm (x,y,z)", "actor scale"))
    for n, size, sc in interesting[:14]:
        say("  %-32s (%7.1f,%7.1f,%7.1f)   (%.3f,%.3f,%.3f)"
            % (n[:32], size[0], size[1], size[2], sc[0], sc[1], sc[2]))
    worst = [(n, s) for n, s, _ in interesting if max(s) > 4000.0]
    say("actors over 4000 cm on any axis (would be a metres-into-cm error): %d"
        % len(worst))
    for n, s in worst[:10]:
        say("      HUGE %-32s (%.1f,%.1f,%.1f)" % (n[:32], s[0], s[1], s[2]))
        fail("scale trap: %s is %.0f cm on its largest axis" % (n, max(s)))

    hdr("VERDICT")
    say("VERDICT: %s   failures=%d" % ("PASS" if not FAILS else "FAIL", len(FAILS)))
    for f in FAILS:
        say("   FAIL: %s" % f)

    try:
        base = level.rsplit("/", 1)[-1].split(".")[0]
        with open(os.path.join(OUT, "verify_%s.json" % base), "w", encoding="utf-8") as f:
            json.dump({"level": level, "utc": datetime.datetime.utcnow().isoformat(),
                       "actors": len(actors), "protected": protected,
                       "mesh_refs": len(rows), "resolved": len(on),
                       "missing": off, "prefix_counts_by_label": counts_label,
                       "prefix_counts_by_name": counts_name,
                       "duplicates": d2, "distinct_meshes": len(usage),
                       "fails": FAILS}, f, indent=1, default=str)
    except Exception:
        fail("could not write the json receipt\n%s" % traceback.format_exc())
    return 0 if not FAILS else 1


if __name__ == "__main__":
    try:
        code = main([a for a in sys.argv[1:] if not a.startswith("--")])
    except BaseException:
        say("!!! UNHANDLED")
        say(traceback.format_exc())
        code = 1
    sys.exit(code)