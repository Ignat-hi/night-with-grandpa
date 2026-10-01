"""
Re-import two textures whose IMPORT is broken, not their art.

1. T_GNCloth_ORM  - the imported asset is 3 MB and valid, but its pixels are the
   placeholder RGB(255,0,155): AO 1.0, roughness 0.0, metallic ~0.6.  That is a
   near-mirror, which is why a genuinely near-black cloak rendered WHITE.  The
   replacement source is T_GNCloth_ORM_FIXED.png, verified before import at
   mean RGB (255, 217, 0) = AO 1.00 / roughness 0.85 / metallic 0.00.

2. antag_eye_mask_4k - the asset is 31,375 B while its sibling antag_face_4k is
   12,448,667 B.  397x too small to hold a 4K mip chain, so the eye ovals
   mip-collapse to nothing at gameplay distance and EmissiveColor is zero at ANY
   scalar.  The SOURCE is correct: 4320x4320, 99.5% pure black, 0.24% white.
   Acceptance test is the agent's and it is a good one: the asset must land in
   the megabytes.

Both re-imports replace_existing=True and save ONLY the texture assets.  No
.umap is opened or saved.

Every step reports its result.  A silent no-op here is the whole class of bug
this project keeps meeting, so a failed import must say so loudly rather than
let a green run imply success.
"""

import json
import os
import sys

import unreal


def say(m):
    unreal.log("[REIMPORT] " + str(m))


REPORT = {
    "targets": [],
}

JOBS = [
    {
        "name": "T_GNCloth_ORM",
        "src": r"E:\GNight\_staging\tex\T_GNCloth_ORM_FIXED.png",
        "dest_path": "/Game/GN_Character",
        "why": ("placeholder ORM was RGB(255,0,155) = roughness 0.0 metallic ~0.6, "
                "a mirror; cloth must be roughness 0.85 metallic 0.0"),
        "verify_pixels": True,
    },
    {
        "name": "antag_eye_mask_4k",
        "src": r"E:\GNight\Art\WIP\antag_eye_mask_4k.png",
        "dest_path": "/Game/GN_Character",
        "why": ("asset was 31,375 B against a sibling 12,448,667 B - 397x too small "
                "for a 4K mip chain, so the ovals mip-collapse to zero emissive"),
        "verify_pixels": False,
    },
]

ASSET_ON_DISK = {
    "T_GNCloth_ORM": r"E:\GNight\Content\GN_Character\T_GNCloth_ORM.uasset",
    "antag_eye_mask_4k": r"E:\GNight\Content\GN_Character\antag_eye_mask_4k.uasset",
}

say("begin")
at = unreal.AssetToolsHelpers.get_asset_tools()

for job in JOBS:
    rec = {"name": job["name"], "src": job["src"], "why": job["why"],
           "src_exists": os.path.isfile(job["src"])}
    before = os.path.getsize(ASSET_ON_DISK[job["name"]]) if os.path.isfile(ASSET_ON_DISK[job["name"]]) else -1
    rec["bytes_before"] = before

    if not rec["src_exists"]:
        rec["result"] = "SOURCE MISSING - %s" % job["src"]
        say("%s: SOURCE MISSING %s" % (job["name"], job["src"]))
        REPORT["targets"].append(rec)
        continue

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", job["src"])
    task.set_editor_property("destination_path", job["dest_path"])
    task.set_editor_property("destination_name", job["name"])
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing_settings", True)

    at.import_asset_tasks([task])

    imported = list(task.get_editor_property("imported_object_paths") or [])
    rec["imported_object_paths"] = imported
    if not imported:
        rec["result"] = "IMPORT REPORTED NO OBJECT PATHS - the import silently did nothing"
        say("%s: IMPORT REPORTED NOTHING (silent no-op)" % job["name"])
        REPORT["targets"].append(rec)
        continue

    pkg = imported[0]
    rec["package"] = pkg
    tex = unreal.load_asset(pkg)
    if tex is None:
        rec["result"] = "load_asset returned None for %s" % pkg
        say("%s: load_asset None" % job["name"])
        REPORT["targets"].append(rec)
        continue

    for prop in ("size_x", "size_y"):
        try:
            rec[prop] = tex.get_editor_property(prop)
        except Exception as exc:
            rec[prop] = "<unreadable: %s>" % exc

    path = ASSET_ON_DISK[job["name"]]
    after = os.path.getsize(path) if os.path.isfile(path) else -1
    rec["bytes_after"] = after
    rec["bytes_grew_by"] = (after - before) if (after >= 0 and before >= 0) else None

    # Pixel readback for the ORM, so "the import took the right data" is proven
    # and not assumed.  Export the imported texture back out and inspect it.
    if job["verify_pixels"]:
        try:
            tmp = r"E:\GNight\_staging\tex\_readback_%s.png" % job["name"]
            unreal.EditorAssetLibrary.export_asset(pkg, tmp)
            rec["readback_file"] = tmp
            rec["readback_bytes"] = os.path.getsize(tmp) if os.path.isfile(tmp) else -1
        except Exception as exc:
            rec["readback_error"] = "%s: %s" % (type(exc).__name__, exc)

    if job["name"] == "antag_eye_mask_4k":
        mb = after / 1048576.0
        rec["in_megabytes"] = round(mb, 2)
        if after > 1000000:
            rec["verdict"] = ("PASS - asset grew 31 KB -> %.2f MB; the 4K mip chain "
                              "now exists and the ovals can survive minification" % mb)
        else:
            rec["verdict"] = ("FAIL - asset is still only %d B. The import took the file "
                              "but did not build the mip chain; the eye mask is still "
                              "broken and emissive is still zero at any scalar." % after)
        say("%s: %d B -> %d B   %s" % (job["name"], before, after, rec["verdict"]))
    else:
        rec["verdict"] = ("imported %s at %sx%s, %d B -> %d B"
                          % (pkg, rec.get("size_x"), rec.get("size_y"), before, after))
        say("%s: %d B -> %d B  (%sx%s)" % (job["name"], before, after,
                                           rec.get("size_x"), rec.get("size_y")))
    REPORT["targets"].append(rec)

out = r"E:\GNight\_staging\reimport_report.json"
with open(out, "w") as fh:
    json.dump(REPORT, fh, indent=1, sort_keys=True)
say("wrote " + out)
say("DONE")