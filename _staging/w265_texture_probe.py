"""w265: what the cloth material ACTUALLY samples -- the pixels, not the filename.

WHY. w258's graph audit reports that GN_Cloth binds `T_GNCloth_BaseColor_Dark` for base colour and
`T_GNCloth_Normal` for normal, and that `ambient_occlusion` is unconnected even though the ORM map
carries AO in R. It also shows the material is now metallic <- B / roughness <- G (the w259 fix).

What it cannot say is whether those two texture assets carry any detail. On disk, the file that
looks like their source family is a near-constant fill (luminance range 6.6 of 255, detail energy
0.182), while the 2048 JPG of the same garment has 85x that energy. Naming is not evidence, and the
whole "the cape reads as a flat pale slab" question turns on which one the shader samples.

So this reads it out of the engine: import-data filenames (what the asset was made from), the
texture's own dimensions and compression, and a TGA/PNG export of the pixels so the detail can be
measured on the exact bytes that reach the material.

Read-only. Writes _staging/w265_texture_probe.json and files under _staging/tex/exported/.
"""
import json
import os

import unreal

OUT = r"E:\GNight\_staging\w265_texture_probe.json"
EXPORT_DIR = r"E:\GNight\_staging\tex\exported"
PREFIXES = ("T_GN",)

S = {"assets": {}, "export_ok": [], "export_files": [], "errors": [], "sentinel": True}


def L(m):
    unreal.log("[w265] " + str(m))


def val(obj, prop, default="ERR"):
    """Read an editor property or a zero-arg getter, without letting one bad property abort."""
    try:
        v = getattr(obj, prop, None)
        if v is None and hasattr(obj, "get_editor_property"):
            v = obj.get_editor_property(prop)
        if callable(v):
            v = v()
        if isinstance(v, (int, float, bool, str)):
            return v
        return str(v)
    except Exception as e:
        return "%s: %s" % (default, str(e)[:80])


try:
    os.makedirs(EXPORT_DIR, exist_ok=True)
except Exception as e:
    S["errors"].append("mkdir: " + str(e)[:120])

ar = unreal.AssetRegistryHelpers.get_asset_registry()
try:
    found = ar.get_assets_by_path("/Game/GN_Character", recursive=True)
except Exception as e:
    found = []
    S["errors"].append("registry: " + str(e)[:160])

names = []
for ad in found:
    n = str(ad.asset_name)
    if n.startswith(PREFIXES):
        names.append(n)
S["registry_names"] = sorted(names)
L("T_GN* assets in /Game/GN_Character: %d" % len(names))

tools = unreal.AssetToolsHelpers.get_asset_tools()

for n in sorted(names):
    path = "/Game/GN_Character/" + n
    d = {"path": path}
    try:
        t = unreal.EditorAssetLibrary.load_asset(path)
    except Exception as e:
        t = None
        d["load_error"] = str(e)[:160]
    if t is None:
        d["error"] = "load returned None"
        S["assets"][n] = d
        continue
    d["class"] = val(t, "get_class")
    d["size_x"] = val(t, "blueprint_get_size_x")
    d["size_y"] = val(t, "blueprint_get_size_y")
    d["compression"] = val(t, "compression_settings")
    d["compression_no_alpha"] = val(t, "compression_no_alpha")
    d["srgb"] = val(t, "srgb")
    d["lod_group"] = val(t, "lod_group")
    d["lod_bias"] = val(t, "lod_bias")
    d["never_stream"] = val(t, "never_stream")
    d["virtual_texture_streaming"] = val(t, "virtual_texture_streaming")
    try:
        aid = t.get_editor_property("asset_import_data")
        if aid is None:
            d["import_data"] = None
        else:
            first = aid.get_first_filename() if hasattr(aid, "get_first_filename") else None
            cnt = aid.get_filename_count() if hasattr(aid, "get_filename_count") else 0
            d["import_data"] = {
                "first": str(first),
                "count": int(cnt),
                "all": [str(aid.get_filename(i)) for i in range(int(cnt))],
            }
    except Exception as e:
        d["import_data"] = "ERR: " + str(e)[:120]

    # Export the pixels so the exact bytes the shader samples can be measured on disk.
    try:
        base = os.path.join(EXPORT_DIR, n)
        task = unreal.AssetExportTask()
        task.set_editor_property("object", t)
        task.set_editor_property("filename", base)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_identical", True)
        task.set_editor_property("prompt", False)
        task.set_editor_property("use_file_archive", False)
        ok = tools.export_asset_tasks([task])
        d["export_returned"] = str(ok)
        S["export_ok"].append({"asset": n, "ret": str(ok)})
    except Exception as e:
        d["export_error"] = str(e)[:200]
        S["errors"].append("export %s: %s" % (n, str(e)[:160]))

    S["assets"][n] = d
    L("%-34s %sx%s %s import=%s" % (n, d.get("size_x"), d.get("size_y"), d.get("compression"),
                                    (d.get("import_data") or {}).get("first") if isinstance(d.get("import_data"), dict) else d.get("import_data")))

try:
    for f in sorted(os.listdir(EXPORT_DIR)):
        S["export_files"].append({"name": f, "bytes": os.path.getsize(os.path.join(EXPORT_DIR, f))})
except Exception as e:
    S["errors"].append("listdir: " + str(e)[:120])

with open(OUT, "w") as fh:
    fh.write(json.dumps(S, indent=1, default=str))
L("wrote %s" % OUT)
