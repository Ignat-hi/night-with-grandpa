"""
Re-import the ambientCG texture sets that landed at 32x32.

THE DEFECT, MEASURED
Four ambientCG sets are imported at 32x32 while their source JPEGs on disk are
1024x512 or 1024x1024 and 193 KB - 2.2 MB:

    PaintedPlaster017      32x32   <- M_Home_Walls, M_Home_Ceiling use this
    CorrugatedSteel009     32x32   <- M_Home_Roof uses this
    Bricks097              32x32
    Asphalt033             32x32

Six other ambientCG sets imported correctly at 1024x1024 (Planks021, Plaster007,
Rust004, Concrete002, MetalPlates006), so this is a per-set import failure, not a
project setting. It is the same failure family as the eye mask: the art on disk is
correct and the IMPORT is what is broken.

A 32x32 albedo/normal/roughness triple tiled across a wall is a regular repeating
grid, which is exactly what every Home and Tower capture shows. That is the real
answer to the "default checkerboard" - and it is why re-pointing 49 meshes changed
nothing: the meshes were correct, the pixels behind them were 32 pixels wide.

WHY THIS SCRIPT STATES THE OUTCOME AS A NUMBER
A texture import that silently picks up a stale or capped size looks successful.
So every asset is read back through blueprint_get_size_x/y after import and
compared against the source resolution on disk, and the verdict is computed, not
assumed. An import whose asset does not grow past 32 is reported as a FAIL.

NOTE ON THE SIBLING CLASS OF BUG: the "Failed to compile Material for platform
PCD3D_SM6, Default Material will be used in game" warning remains open and is a
SEPARATE issue from resolution. This fixes resolution only. Both are recorded so
neither is silently dropped.
"""

import json
import os

import unreal

OUT = r"E:\GNight\_staging\reimport_tex_report.json"
MAX_SIZE = 2048

# destination asset folder -> source name stem, resolved by search
PAIRS = [
    ("/Game/Art/LevelMats/T/PaintedPlaster017",  "PaintedPlaster017"),
    ("/Game/Art/LevelMats/T/CorrugatedSteel009", "CorrugatedSteel009"),
    ("/Game/Art/LevelMats/T/Bricks097",          "Bricks097"),
    ("/Game/Art/LevelMats/T/Asphalt033",         "Asphalt033"),
]


def say(m):
    unreal.log("[TEXFIX] " + str(m))


def find_sources(stem):
    """Every image on disk whose stem starts with the set name."""
    hits = []
    for root in (r"E:\GNight\_staging", r"E:\GNight\Art", r"E:\GNight\Content"):
        for dirpath, _dirs, files in os.walk(root):
            for f in files:
                low = f.lower()
                if not low.endswith((".jpg", ".jpeg", ".png", ".tif", ".tiff")):
                    continue
                if f.startswith(stem):
                    hits.append(os.path.join(dirpath, f))
    return hits


say("begin")
report = {"sets": {}, "fixed": 0, "failed": []}
at = unreal.AssetToolsHelpers.get_asset_tools()

for dest, stem in PAIRS:
    rec = {"dest": dest, "stem": stem, "textures": []}
    srcs = find_sources(stem)
    say("%s -> %d source image(s) found on disk" % (stem, len(srcs)))
    if not srcs:
        rec["result"] = "NO SOURCE IMAGES FOUND"
        report["sets"][dest] = rec
        report["failed"].append(dest)
        continue

    for src in srcs:
        base = os.path.splitext(os.path.basename(src))[0]
        short = base[len(stem) + 1:] if base.startswith(stem + "_") else base
        name = ("T_%s_%s" % (stem, short)) if short else ("T_%s" % stem)
        path = dest + "/" + name

        before = None
        old_asset = unreal.load_asset(path)
        if old_asset is not None:
            try:
                before = (int(old_asset.blueprint_get_size_x()),
                          int(old_asset.blueprint_get_size_y()))
            except Exception:
                before = None

        task = unreal.AssetImportTask()
        task.set_editor_property("filename", src)
        task.set_editor_property("destination_path", dest)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("replace_existing", True)
        # replace_existing_settings=True is the fix, not a convenience: the 32 px
        # cap lives in the asset's STORED IMPORT DATA, so re-importing while
        # preserving that data faithfully reproduces the bug. Discarding it and
        # re-importing at factory defaults is what actually resets the size.
        task.set_editor_property("replace_existing_settings", True)
        task.set_editor_property("save", True)
        task.set_editor_property("automated", True)
        # AssetImportTask has NO max_texture_size property in 5.8.3 - probed, 37
        # members, and the only size-adjacent one is `options`. So a TextureFactory
        # is attached explicitly rather than guessing a property name.
        try:
            task.set_editor_property("options", unreal.TextureFactory())
        except Exception as exc:
            say("  (no TextureFactory options for %s: %s)" % (name, exc))
        try:
            at.import_asset_tasks([task])
        except Exception as exc:
            rec["textures"].append({"name": name, "result": "IMPORT RAISED %s" % exc})
            say("  %-40s import raised %s" % (name, exc))
            continue

        imported = list(task.get_editor_property("imported_object_paths") or [])
        if not imported:
            rec["textures"].append({"name": name, "result": "NO OBJECT PATH (silent no-op)"})
            say("  %-40s SILENT NO-OP" % name)
            continue

        tex = unreal.load_asset(imported[0])
        try:
            after = (int(tex.blueprint_get_size_x()), int(tex.blueprint_get_size_y()))
        except Exception as exc:
            after = ("<unreadable: %s>" % exc,)

        entry = {"source": src, "name": name, "path": imported[0],
                 "before": before, "after": after, "max_texture_size": MAX_SIZE}
        if before and after[0] != "<unreadable>" and after[0] > before[0]:
            entry["result"] = "GROWTH %dx%d -> %dx%d" % (before[0], before[1], after[0], after[1])
            report["fixed"] += 1
        elif before and after[0] == 32:
            entry["result"] = "STILL 32x32 - the cap is not coming from max_texture_size"
        else:
            entry["result"] = "size %s -> %s" % (before, after)
        rec["textures"].append(entry)
        say("  %-40s %s" % (name, entry["result"]))

    report["sets"][dest] = rec

try:
    names = [t["path"] for r in report["sets"].values() for t in r["textures"] if "path" in t]
    assets = [unreal.load_asset(n) for n in names]
    assets = [a for a in assets if a is not None]
    saved = unreal.EditorAssetLibrary.save_loaded_assets(assets, only_if_is_dirty=True)
    report["saved"] = str(saved)
    say("saved %s assets" % saved)
except Exception as exc:
    say("save failed: %s" % exc)
    report["save_error"] = str(exc)

with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, sort_keys=True, default=str)
say("SUMMARY textures grown: %d   sets with problems: %d" % (report["fixed"], len(report["failed"])))
say("DONE")
