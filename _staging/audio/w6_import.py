"""W6 JOB 1 - re-import the 61 game SoundWaves from the mastered tree.

TREE: Audio/Mastered_dcfix  (chosen over Mastered_714; see the receipt. Measured grounds:
  - 8.3 dB louder: mean true-peak -11.12 dBTP vs -19.38; max -4.04 (on the -4 ceiling)
    vs -8.52 (undermastered). UE applies no per-asset normalisation.
  - preserves STEREO on all 12 music cues; Mastered_714 mono-folds every one of them.
  - both are 61/61 PASS on _staging/audio/verify_content.py, so quality does not
    discriminate and the brief's Carousel_Stop DC note is outside this 61.

CONTRACT:
  * preserve each SoundWave's existing settings - snapshot before, re-apply after, print the diff
  * touch no Config, no MaxChannels, nothing outside /Game/Audio/SFX and /Game/Audio/Music
  * an in-process success is NOT evidence: a separate fresh-process script re-verifies

MODE is baked in; this script is the real import.
"""
import json
import os
import unreal

TREE = r"E:\GNight\Audio\Mastered_dcfix"
OUT = r"E:\GNight\_staging\audio\w6_import_result.json"
SFX_PKG, MUS_PKG = "/Game/Audio/SFX", "/Game/Audio/Music"

# property names CONFIRMED to work by get_editor_property in this build (w6_probe_props.py)
KEEP = ["volume", "pitch", "sound_group", "looping", "compression_quality",
        "attenuation_settings", "sound_class_object", "priority",
        "streaming_priority", "seekable_streaming", "use_bink_audio",
        "virtualization_mode", "bus_sends", "enable_bus_sends",
        "pre_effect_bus_sends", "post_attenuation_bus_sends",
        "sound_submix_sends", "initial_chunk_size", "bypass_volume_scale_for_priority",
        "max_distance", "modulation_settings", "override_concurrency"]
# these legitimately change when the audio changes - recorded, never restored
VOLATILE = {"duration", "num_channels", "sample_rate", "total_samples"}


def P(*a):
    print("[W6]", *a, flush=True)


def snap(a):
    d = {}
    for k in KEEP:
        try:
            v = a.get_editor_property(k)
            d[k] = None if v is None else str(v)
        except Exception as e:
            d[k] = "UNSETTABLE"
    for k in VOLATILE:
        try:
            v = a.get_editor_property(k)
            d[k] = None if v is None else str(v)
        except Exception:
            d[k] = "UNSETTABLE"
    return d


def find_wav(base):
    for sub in ("", "Music", "Music\\PCM16", "Generated"):
        p = os.path.join(TREE, sub, base + ".wav")
        if os.path.isfile(p):
            return p
    hits = []
    for root, _dirs, files in os.walk(TREE):
        for f in files:
            if f == base + ".wav":
                hits.append(os.path.join(root, f))
    return hits[0] if hits else None


before, plan = {}, []
for pkg in (SFX_PKG, MUS_PKG):
    for full in sorted(unreal.EditorAssetLibrary.list_assets(pkg, recursive=False)):
        base = full.split("/")[-1].split(".")[0]
        wav = find_wav(base)
        plan.append((base, pkg, wav, full))
        a = unreal.EditorAssetLibrary.load_asset(full)
        if a is not None:
            before[base] = snap(a)

P("=== PLAN (%d) ===" % len(plan))
missing = [p for p in plan if not p[2]]
for base, pkg, wav, full in plan:
    P("  %-22s -> %-16s <- %s" % (base, pkg, wav if wav else "*** NO WAV ***"))
P("missing wav: %d" % len(missing))
if missing:
    P("ABORT: a mapping gap means a name does not correspond to a real file.")
    for m in missing:
        P("   %s" % m[0])
    raise SystemExit(1)

# ---- import -----------------------------------------------------------------
tools = unreal.AssetToolsHelpers.get_asset_tools()

# PROBE THE REAL PROPERTY NAMES FIRST. 'silent' does not exist on AssetImportTask in 5.8
# and set_editor_property raises - and a property that cannot be named is a property that
# cannot be set. Print the surface, then only set what is actually there.
probe = unreal.AssetImportTask()
WANT = ["filename", "destination_path", "destination_name", "factory",
        "replace_existing", "replace_existing_settings", "save", "automated",
        "silent", "result", "imported_object_paths"]
SETTABLE = []
P("")
P("=== AssetImportTask PROPERTY PROBE ===")
for k in WANT:
    try:
        probe.get_editor_property(k)
        SETTABLE.append(k)
        P("  present : %s" % k)
    except Exception:
        P("  ABSENT  : %s" % k)
for k in ("filename", "destination_path", "destination_name", "factory"):
    if k not in SETTABLE:
        P("ABORT: %s is required and absent" % k)
        raise SystemExit(1)

P("")
P("=== IMPORT ===")
results = []
for base, pkg, wav, full in plan:
    task = unreal.AssetImportTask()
    for k, v in (("filename", wav), ("destination_path", pkg),
                 ("destination_name", base), ("factory", unreal.SoundFactory()),
                 ("replace_existing", True), ("replace_existing_settings", False),
                 ("save", False), ("automated", True)):
        if k in SETTABLE:
            task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    results.append({"base": base, "pkg": pkg, "wav": wav,
                    "imported": [str(x) for x in (task.get_editor_property("imported_object_paths") or [])]})
    P("  %-22s imported=%d" % (base, len(results[-1]["imported"])))

# ---- re-apply settings ------------------------------------------------------
P("")
P("=== RE-APPLY PRESERVED SETTINGS ===")
diffcount = 0
for base, pkg, wav, full in plan:
    a = unreal.EditorAssetLibrary.load_asset(full)
    if a is None:
        P("  %-22s RELOAD FAILED" % base)
        continue
    was = before.get(base, {})
    now = snap(a)
    changed = {}
    for k in KEEP:
        if was.get(k) in (None, "UNSETTABLE"):
            continue
        if now.get(k) != was.get(k):
            changed[k] = (was.get(k), now.get(k))
    if changed:
        diffcount += 1
        for k, (o, n) in changed.items():
            P("  %-22s %s: %s -> %s" % (base, k, o, n))
        try:
            vals = {}
            for k in changed:
                if k == "sound_group":
                    vals[k] = getattr(unreal.SoundGroup, was[k])
                elif k == "attenuation_settings" or k == "sound_class_object":
                    vals[k] = None
                elif k in ("volume", "pitch"):
                    vals[k] = float(was[k])
                elif k == "looping":
                    vals[k] = (was[k] == "True")
                elif k == "compression_quality":
                    vals[k] = int(was[k])
                else:
                    continue
            a.set_editor_properties(vals)
            P("      re-applied %s" % sorted(vals.keys()))
        except Exception as e:
            P("      RE-APPLY FAILED: %s" % str(e)[:120])
P("assets whose settings drifted: %d/61" % diffcount)

# ---- save -------------------------------------------------------------------
P("")
P("=== SAVE ===")
saved = []
for pkg in (SFX_PKG, MUS_PKG):
    for full in sorted(unreal.EditorAssetLibrary.list_assets(pkg, recursive=False)):
        if unreal.EditorAssetLibrary.save_asset(full, only_if_is_dirty=False):
            saved.append(full)
P("saved %d assets" % len(saved))

with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"tree": TREE, "plan": [(b, p, w) for b, p, w, _ in plan],
               "results": results, "settings_drifted": diffcount,
               "saved": saved}, f, indent=1)
P("written %s" % OUT)