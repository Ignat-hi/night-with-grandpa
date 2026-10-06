"""W6 JOB 1 step 0 - READ-ONLY census of the 61 SoundWaves and the Python API surface.

Nothing is written. This exists to answer two questions before any import:
  1. Does the API I need exist in 5.8 Python (SoundFactory? AssetImportTask fields?)
  2. What settings do the 61 SoundWaves currently carry, so the import can preserve them?

Prints [W6] lines only.
"""
import json
import os
import unreal

OUT = r"E:\GNight\_staging\audio\w6_census_before.json"
SFX_DIR = "/Game/Audio/SFX"
MUS_DIR = "/Game/Audio/Music"


def P(*a):
    print("[W6]", *a, flush=True)


# ---- 1. API surface -------------------------------------------------------
P("=== API SURFACE ===")
P("SoundFactory exists:", hasattr(unreal, "SoundFactory"))
P("AssetImportTask exists:", hasattr(unreal, "AssetImportTask"))
for n in ("import_asset_tasks", "import_asset", "create_asset"):
    P("AssetToolsHelpers.get_asset_tools().%s:" % n,
      hasattr(unreal.AssetToolsHelpers.get_asset_tools(), n))

sw_cls = unreal.SoundWave
props = []
for p in ("sound_group", "submix_sends", "volume", "pitch", "b_looping",
          "looping", "attenuation_settings", "sound_class_object",
          "b_enable_compression", "compression_quality", "duration",
          "sound_wave_settings", "b_is_music", "set_sound_group"):
    props.append((p, hasattr(sw_cls, p)))
P("SoundWave property availability:")
for name, ok in props:
    P("    %-24s %s" % (name, ok))

# ---- 2. the 61 assets -----------------------------------------------------
def snap(asset_path):
    a = unreal.EditorAssetLibrary.load_asset(asset_path)
    if a is None:
        return {"asset": asset_path, "loaded": False}
    d = {"asset": asset_path, "loaded": True, "class": a.get_class().get_name()}
    for p in ("volume", "pitch", "b_looping", "b_enable_compression",
              "compression_quality", "b_is_music"):
        try:
            d[p] = str(a.get_editor_property(p))
        except Exception as e:
            d[p] = "ERR:%s" % e
    try:
        sg = a.get_editor_property("sound_group")
        d["sound_group"] = sg.get_name() if sg else None
    except Exception as e:
        d["sound_group"] = "ERR:%s" % e
    try:
        d["submix_sends"] = [s.get_name() for s in a.get_editor_property("submix_sends")]
    except Exception as e:
        d["submix_sends"] = "ERR:%s" % e
    try:
        at = a.get_editor_property("attenuation_settings")
        d["attenuation"] = at.get_editor_property("attenuation_shape") if at else None
    except Exception as e:
        d["attenuation"] = "ERR:%s" % e
    try:
        d["num_channels"] = a.get_editor_property("num_channels")
    except Exception:
        pass
    try:
        d["duration"] = a.get_editor_property("duration")
    except Exception:
        pass
    return d


rows = []
P("")
P("=== ASSET CENSUS ===")
for d in (SFX_DIR, MUS_DIR):
    names = unreal.EditorAssetLibrary.list_assets(d, recursive=False)
    P("%s -> %d assets" % (d, len(names)))
    for full in sorted(names):
        rows.append(snap(full))

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)

loaded = sum(1 for r in rows if r.get("loaded"))
P("CENSUS: %d/%d loaded" % (loaded, len(rows)))
sg = sum(1 for r in rows if r.get("sound_group"))
at = sum(1 for r in rows if r.get("attenuation"))
P("with sound_group set: %d   with attenuation set: %d" % (sg, at))
for r in rows[:4] + rows[-4:]:
    P("  %-46s vol=%s pitch=%s loop=%s sg=%s at=%s"
      % (r["asset"], r.get("volume"), r.get("pitch"), r.get("b_looping"),
         r.get("sound_group"), r.get("attenuation")))
P("written %s" % OUT)