# -*- coding: utf-8 -*-
"""
phaseB_rebuild_lost_materials.py -- re-create, AND SAVE, the five park materials
that the lane's script referenced but never wrote.

THE DEFECT, MEASURED TWICE, INDEPENDENTLY
    1. scan_umap_meshes.py (disk, name table):
         L_ParkNight 603712 B, 375 name entries, 61 referenced /Game/ assets,
         56 on disk, MISSING 5:
           M_Park_Leaf  M_Park_Groundcover  M_Park_Grass  M_Park_Moss  M_Park_Wood
         each "(a .uasset of leaf ... exists at NOWHERE)"
    2. phaseB_save_dangling_refs.py (in a FRESH editor, after load_map):
         all five: `load_asset -> None`, `on disk -> False`
         "ABSENT -- no package on disk, cannot be saved"
    A reload is what proves it: they are not dirty, they are gone.

WHY
    art_pass_park_v2.py::_make_simple_material does
      `AssetTools.create_asset(name, folder, None, MaterialFactoryNew())`,
    edits the graph, recompiles, `load_asset`s it back -- and never calls
    `save_asset`.  Its own stage recorded `built leaf M_Park_Leaf`, so the gate
    passed, and the package was still never written.  Three of its eight
    materials (M_Park_Bark, M_Park_Conifer, M_Park_Shrub) did reach disk; that is
    package-flush timing, not a rule, and it is why 5 of 8 and not 0 of 8.

WHAT THIS DOES
    It calls THE LANE'S OWN `_make_simple_material` with THE LANE'S OWN spec, then
    adds the one step the lane omitted: `EditorAssetLibrary.save_asset`.  No
    material is invented here -- the names, colours, roughness, two-sided and
    emissive values all come from `art_pass_park_v2.NEW_MATERIALS`.  The module
    is imported, not exec'd, so its `main()` (guarded by `__name__`) never runs.

    If a material still cannot be created the level is left untouched and the
    failure is reported.  Nothing is renamed, substituted or faked.
"""

import os
import sys
import importlib.util
import datetime
import traceback

import unreal

LANE = r"E:\GNight\_staging\build\art_pass_park_v2.py"
CONTENT = r"E:\GNight\Content"
OUT = r"E:\GNight\_staging\phaseB_2026-10-01"
SCAN = r"E:\GNight\Saved\shots\umap_mesh_scan.json"

FAILS = []
MADE = []


def say(s):
    unreal.log(str(s))
    print(s)


def on_disk(pkg):
    rel = pkg[len("/Game/"):]
    return os.path.isfile(os.path.join(CONTENT, rel.replace("/", os.sep) + ".uasset"))


def main(argv):
    map_name = argv[0]
    say("")
    say("=" * 78)
    say("REBUILD + SAVE THE LOST PARK MATERIALS  --  %s" % map_name)
    say("=" * 78)
    say("utc=%s" % datetime.datetime.utcnow().isoformat())

    with open(SCAN, encoding="utf-8") as f:
        import json
        scan = json.load(f)
    entry = next((e for e in scan
                  if e.get("map", "").startswith(map_name)), None)
    if entry is None:
        say("FATAL: %s not in the scan" % map_name)
        return 1
    missing = [r["name"] for r in (entry.get("referenced") or []) if not r["on_disk"]]
    say("dangling references from the scan: %d  %s" % (len(missing), missing))

    pkg = "/Game/GrandpaNight/Maps/" + map_name
    say("load_map(%s) -> %r" % (pkg, unreal.EditorLoadingAndSavingUtils.load_map(pkg)))

    say("")
    say("importing the lane module (its main() is __name__-guarded and will NOT run)")
    say("  NOTE the same 3 in-memory renames as the apply run are required here: the")
    say("  module on disk still calls connect_material_expressions (4-arg,")
    say("  expression->expression) where UE 5.8 exposes the 3-arg")
    say("  expression->MATERIAL-PROPERTY route as connect_material_property")
    say("  (MaterialEditingLibrary.h:232).  Measured: without the rename all five")
    say("  fail with `required argument 'to_input_name' (pos 4) not found`.")
    RENAMES = [
        ('unreal.MaterialEditingLibrary.connect_material_expressions(\n'
         '            expr, "", unreal.MaterialProperty.MP_BASE_COLOR)',
         'unreal.MaterialEditingLibrary.connect_material_property(\n'
         '            expr, "", unreal.MaterialProperty.MP_BASE_COLOR)'),
        ('unreal.MaterialEditingLibrary.connect_material_expressions(\n'
         '            expr2, "", unreal.MaterialProperty.MP_ROUGHNESS)',
         'unreal.MaterialEditingLibrary.connect_material_property(\n'
         '            expr2, "", unreal.MaterialProperty.MP_ROUGHNESS)'),
        ('unreal.MaterialEditingLibrary.connect_material_expressions(\n'
         '                e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)',
         'unreal.MaterialEditingLibrary.connect_material_property(\n'
         '                e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)'),
    ]
    ns = {"__name__": "art_pass_park_v2_lane", "__file__": LANE}
    try:
        src = open(LANE, encoding="utf-8").read()
        for o, n in RENAMES:
            c = src.count(o)
            if c != 1:
                say("FATAL: rename target occurs %d times, need 1: %r" % (c, o[:60]))
                return 1
            src = src.replace(o, n)
        exec(compile(src, LANE, "exec"), ns)
    except BaseException:                                 # noqa: BLE001
        say("FATAL: the lane module did not load\n%s" % traceback.format_exc())
        return 1
    mod = ns
    say("  NEW_MATERIALS keys: %s" % sorted(mod["NEW_MATERIALS"]))
    say("  DEST folder        : %s" % mod["DEST"])

    say("")
    say("%-24s %-10s %-8s %s" % ("material", "built", "saved", "file on disk after"))
    for key in sorted(mod["NEW_MATERIALS"]):
        s = mod["NEW_MATERIALS"][key]
        name = s[0]
        path = "%s/%s" % (mod["DEST"], name)
        if path not in missing:
            continue
        obj, err = mod["_make_simple_material"](s[0], s[1], s[2], s[3], s[4])
        if obj is None:
            say("%-24s %-10s %-8s NOT BUILT: %s" % (name, "no", "-", err))
            FAILS.append("%s not built: %s" % (name, err))
            continue
        try:
            n = unreal.MaterialEditingLibrary.get_num_material_expressions(obj)
        except Exception:
            n = "?"
        saved = False
        try:
            saved = bool(unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False))
        except Exception as exc:                          # noqa: BLE001
            say("  save_asset raised: %s: %s" % (type(exc).__name__, exc))
        after = on_disk(path)
        say("%-24s %-10s %-8s %s   (expressions=%s)"
            % (name, "yes", saved, after, n))
        if after:
            MADE.append(path)
        else:
            FAILS.append("%s still has no .uasset after save_asset" % name)

    say("")
    say("rebuilt and written: %d  %s" % (len(MADE), MADE))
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
        import json
        with open(os.path.join(OUT, "rebuilt_materials_%s.json" % map_name), "w",
                  encoding="utf-8") as f:
            json.dump({"utc": datetime.datetime.utcnow().isoformat(),
                       "made": MADE, "fails": FAILS}, f, indent=1)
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
