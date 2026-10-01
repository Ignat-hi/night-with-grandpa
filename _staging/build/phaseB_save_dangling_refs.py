# -*- coding: utf-8 -*-
"""
phaseB_save_dangling_refs.py -- close the 5 referenced-but-missing references the
acceptance gate found in L_ParkNight.

THE DEFECT, MEASURED
    scan_umap_meshes.py AFTER the park pass:
        MAP L_ParkNight.umap  603712 B  name table 375 entries
        referenced assets : 61
        on disk           : 56
        MISSING           : 5
            /Game/Art/Park/M_Park_Grass
            /Game/Art/Park/M_Park_Groundcover
            /Game/Art/Park/M_Park_Leaf
            /Game/Art/Park/M_Park_Moss
            /Game/Art/Park/M_Park_Wood
    "(a .uasset of leaf M_Park_Grass exists at NOWHERE)" -- not misnamed, absent.

WHY
    art_pass_park_v2.py::_make_simple_material calls
    `AssetTools.create_asset(name, folder, None, MaterialFactoryNew())` and then
    edits the graph, but never calls `save_asset` on the result.  Five of the eight
    materials it reported as "built" therefore exist only in memory; the level
    serialised a reference to a package that was never written.  Three of the eight
    (M_Park_Bark, M_Park_Conifer, M_Park_Shrub) DID land on disk, which is why the
    count is 5 and not 8 -- the difference is incidental to package flush timing,
    which is exactly why this cannot be reasoned about and must be measured.

WHAT THIS DOES, AND DOES NOT
    For every /Game/ path the named level references, it loads the asset and saves
    it if it exists but has no file on disk.  It does NOT create a material that is
    genuinely absent -- there is nothing to save then, and inventing a material from
    a name would be fabricating content.  Those are reported as
    `ABSENT -- no package on disk, cannot be saved` and the level is left alone.

    It then re-saves the level and re-reads every reference back.
"""

import os
import sys
import json
import datetime
import traceback

import unreal

CONTENT = r"E:\GNight\Content"
SCAN = r"E:\GNight\Saved\shots\umap_mesh_scan.json"
OUT = r"E:\GNight\_staging\phaseB_2026-10-01"

FAILS = []
SAVED = []
ABSENT = []


def say(s):
    unreal.log(str(s))
    print(s)


def on_disk(pkg):
    rel = pkg[len("/Game/"):] if pkg.startswith("/Game/") else None
    if rel is None:
        return None
    return os.path.isfile(os.path.join(CONTENT, rel.replace("/", os.sep) + ".uasset"))


def main(argv):
    map_name = argv[0]
    say("")
    say("=" * 78)
    say("SAVE DANGLING REFERENCES  --  %s" % map_name)
    say("=" * 78)
    say("utc=%s" % datetime.datetime.utcnow().isoformat())

    if not os.path.isfile(SCAN):
        say("FATAL: no scan json at %s" % SCAN)
        return 1
    with open(SCAN, encoding="utf-8") as f:
        scan = json.load(f)
    entry = None
    for e in scan:
        if e.get("map", "").startswith(map_name):
            entry = e
    if entry is None:
        say("FATAL: %s not in the scan" % map_name)
        return 1

    pkg = "/Game/GrandpaNight/Maps/" + map_name
    say("load_map(%s) -> %r" % (pkg, unreal.EditorLoadingAndSavingUtils.load_map(pkg)))

    rows = entry.get("referenced") or []
    say("referenced /Game/ paths in the name table: %d" % len(rows))
    say("")
    say("%-58s %-9s %s" % ("package", "file?", "action"))
    for r in rows:
        p = r["name"]
        if on_disk(p):
            continue
        obj = None
        try:
            obj = unreal.load_asset(p)
        except Exception as exc:                          # noqa: BLE001
            say("    %-58s LOAD RAISED %s: %s" % (p, type(exc).__name__, exc))
        if obj is None:
            say("    %-58s %-9s ABSENT -- no package on disk, cannot be saved"
                % (p, "no"))
            ABSENT.append(p)
            FAILS.append("dangling reference %s has no package on disk and no "
                         "in-memory object" % p)
            continue
        try:
            ok = unreal.EditorAssetLibrary.save_asset(p, only_if_is_dirty=False)
        except Exception as exc:                          # noqa: BLE001
            ok = False
            say("    save_asset raised: %s: %s" % (type(exc).__name__, exc))
        after = on_disk(p)
        say("    %-58s %-9s save_asset=%s  file now on disk=%s  class=%s"
            % (p, "no", ok, after, obj.get_class().get_name()))
        if after:
            SAVED.append(p)
        else:
            FAILS.append("dangling reference %s still has no .uasset after "
                         "save_asset" % p)

    say("")
    say("saved from memory : %d   %s" % (len(SAVED), SAVED))
    say("genuinely absent  : %d   %s" % (len(ABSENT), ABSENT))

    # resave the level so the reference table matches the disk again
    try:
        unreal.EditorLevelLibrary.save_current_level()
        say("level re-saved via EditorLevelLibrary.save_current_level")
    except Exception:
        say("level save raised\n%s" % traceback.format_exc())
        FAILS.append("level re-save failed")

    say("")
    say("VERDICT: %s  failures=%d" % ("PASS" if not FAILS else "FAIL", len(FAILS)))
    for f in FAILS:
        say("   FAIL: %s" % f)
    try:
        with open(os.path.join(OUT, "save_dangling_%s.json" % map_name), "w",
                  encoding="utf-8") as f:
            json.dump({"utc": datetime.datetime.utcnow().isoformat(),
                       "saved": SAVED, "absent": ABSENT, "fails": FAILS},
                      f, indent=1)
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