"""W6 JOB 1.4/1.5 - FRESH-PROCESS verification that the 61 SoundWaves now hold the MASTERED audio.

Why this is a separate script and a separate process: an in-process import success is not
evidence. This runs after the editor has been killed and relaunched, so nothing here can be
carried over in memory from the import.

Why metadata is NOT enough: the mastered files and the originals have IDENTICAL durations and
channel counts (measured: music total 596.12 s in all three trees). So duration/num_channels
cannot tell you which master an asset holds. The only thing that can is the audio itself.

Method: export each SoundWave's embedded PCM through the engine's own exporter, then analyse
the exported files outside the editor with the project's own verify_content.py checks AND a
waveform-envelope correlation against both candidate trees. The asset's source is only called
the mastered tree if the correlation prefers dcfix over the original for that asset.
"""
import json
import os
import unreal

DEST = r"E:\GNight\_staging\audio\exported_after_import"
MANIFEST = r"E:\GNight\_staging\audio\w6_export_manifest.json"


def P(*a):
    print("[W6]", *a, flush=True)


if os.path.isdir(DEST):
    for f in os.listdir(DEST):
        os.remove(os.path.join(DEST, f))
else:
    os.makedirs(DEST, exist_ok=True)
P("export dir ready: %s" % DEST)

tools = unreal.AssetToolsHelpers.get_asset_tools()
P("AssetTools.export_assets present: %s"
  % hasattr(tools, "export_assets"))
P("ExportFormatSelection present: %s"
  % hasattr(unreal, "ExportFormatSelection"))

names = []
for pkg in ("/Game/Audio/SFX", "/Game/Audio/Music"):
    names += sorted(unreal.EditorAssetLibrary.list_assets(pkg, recursive=False))
P("assets to export: %d" % len(names))

man = []
for i, full in enumerate(names, 1):
    base = full.split("/")[-1].split(".")[0]
    obj = unreal.EditorAssetLibrary.load_asset(full)
    if obj is None:
        man.append({"asset": full, "base": base, "exists": False,
                    "err": "asset did not load"})
        continue
    task = unreal.AssetExportTask()
    # 'object' must be a real UObject; handing it the asset PATH STRING fails to convert.
    for k, v in (("object", obj),
                 ("filename", os.path.join(DEST, base + ".wav")),
                 ("automated", True), ("prompt", False),
                 ("replace_identical", True), ("write_empty_files", False)):
        try:
            task.set_editor_property(k, v)
        except Exception as e:
            P("  task prop %s absent: %s" % (k, str(e)[:60]))
    try:
        # Signature is ExportAssets(assets_to_export, export_path): a list of ASSET OBJECTS,
        # not a list of AssetExportTask. Both arguments are required.
        tools.export_assets([obj], DEST)
        man.append({"asset": full, "base": base,
                    "out": os.path.join(DEST, base + ".wav"),
                    "exists": os.path.isfile(os.path.join(DEST, base + ".wav"))})
    except Exception as e:
        man.append({"asset": full, "base": base, "exists": False,
                    "err": str(e)[:120]})
    if i % 10 == 0:
        P("  %d/%d" % (i, len(names)))

ok = sum(1 for m in man if m.get("exists"))
P("EXPORTED: %d/%d produced a file on disk" % (ok, len(man)))
P("files now in %s: %s" % (DEST, sorted(os.listdir(DEST))[:8]))
for m in man:
    if not m.get("exists"):
        P("   NO FILE: %s %s" % (m["base"], m.get("err", "")))

with open(MANIFEST, "w", encoding="utf-8") as f:
    json.dump(man, f, indent=1)
P("written %s" % MANIFEST)