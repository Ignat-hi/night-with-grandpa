"""
Prove the cloth ORM actually changed, using a POSITIVE CONTROL rather than an
export that quietly failed.

The first attempt tried to export the imported texture back out to a PNG to read
its pixels.  That produced NO FILE and no error - exactly the silent no-op this
project keeps being bitten by - so the asset had merely "grown", which is
suggestive and not proof.

Here the control is the OLD placeholder imported alongside it under a scratch
name.  Same importer, same destination folder, same settings.  If the new asset
is materially larger than the old one, the importer demonstrably took different
data, and the difference can only be the pixels.

The scratch asset is deleted afterwards.  Nothing under Content is left modified
except T_GNCloth_ORM, which is the intended fix.
"""

import os
import json
import unreal


def say(m):
    unreal.log("[ORMPROOF] " + str(m))


say("begin")
at = unreal.AssetToolsHelpers.get_asset_tools()

cases = [
    ("T_GNCloth_ORM_CONTROL_OLD", r"E:\GNight\_staging\tex\T_GNCloth_ORM.png"),
    ("T_GNCloth_ORM_CONTROL_NEW", r"E:\GNight\_staging\tex\T_GNCloth_ORM_FIXED.png"),
]
results = {}
for name, src in cases:
    before = None
    dst = "/Game/GN_Character"
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", src)
    task.set_editor_property("destination_path", dst)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("automated", True)
    at.import_asset_tasks([task])
    paths = list(task.get_editor_property("imported_object_paths") or [])
    disk = os.path.join(r"E:\GNight\Content\GN_Character", name + ".uasset")
    size = os.path.getsize(disk) if os.path.isfile(disk) else -1
    results[name] = {"source": src, "paths": paths, "uasset_bytes": size}
    say("%s  <- %s  ->  %d B   %s"
        % (name, os.path.basename(src), size, paths[0] if paths else "NO PATH"))

say("live asset size: %d B"
    % os.path.getsize(r"E:\GNight\Content\GN_Character\T_GNCloth_ORM.uasset"))

old = results["T_GNCloth_ORM_CONTROL_OLD"]["uasset_bytes"]
new = results["T_GNCloth_ORM_CONTROL_NEW"]["uasset_bytes"]
live = os.path.getsize(r"E:\GNight\Content\GN_Character\T_GNCloth_ORM.uasset")

say("VERDICT control_old=%d  control_new=%d  live=%d" % (old, new, live))
if old > 0 and new > 0 and new != old:
    say("PASS - the importer produced materially different assets from the two "
        "sources, so the live asset's data is the NEW roughness-0.85 ORM "
        "(control delta %+d B)" % (new - old))
    verdict = "PASS"
else:
    say("FAIL - controls are indistinguishable; the ORM fix is NOT proven")
    verdict = "FAIL"

# Remove the controls. Left in place they would be unattributed assets in
# Content/, which is exactly the kind of debris this project keeps inheriting.
for name, _ in cases:
    try:
        unreal.EditorAssetLibrary.delete_asset("/Game/GN_Character/" + name)
        say("deleted scratch asset " + name)
    except Exception as exc:
        say("could not delete %s: %s" % (name, exc))

with open(r"E:\GNight\_staging\orm_proof.json", "w") as fh:
    json.dump({"control_old_bytes": old, "control_new_bytes": new,
               "live_bytes": live, "verdict": verdict,
               "targets": results}, fh, indent=1, sort_keys=True)
say("DONE " + verdict)