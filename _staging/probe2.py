import unreal, json, os, glob

OUT_DIR = r"E:/GNight/Research/editor_probe"
os.makedirs(OUT_DIR, exist_ok=True)
report = {"findings": {}, "errors": []}

# ---- 0. asset registry POSITIVE CONTROL (an empty result is worthless without one) ----
ctl = {}
for p in ["/Game", "/Game/GN_Character", "/Game/GrandpaNight"]:
    try:
        a = unreal.EditorAssetLibrary.list_assets(p, recursive=True, include_folder=False)
        ctl[p] = {"count": len(a), "sample": sorted(a)[:12]}
    except Exception as e:
        ctl[p] = {"err": str(e)}
report["findings"]["asset_registry_control"] = ctl

# ---- 0b. filesystem ground truth for the uassets ----
fs = {}
root = r"E:/GNight/Content"
for dirpath, dirnames, filenames in os.walk(root):
    for fn in filenames:
        if fn.endswith(".uasset") or fn.endswith(".umap"):
            full = os.path.join(dirpath, fn)
            fs["/" + os.path.relpath(full, root).replace("\\", "/")] = os.path.getsize(full)
report["findings"]["content_files"] = fs

# ---- 0c. is GNSubtitleWidget actually IN the compiled DLL? (TEXT() is UTF-16 on Windows) ----
dll = r"E:/GNight/Binaries/Win64/UnrealEditor-GrandpaNight.dll"
dllinfo = {}
try:
    data = open(dll, "rb").read()
    dllinfo["size"] = len(data)
    for needle in ["GNSubtitleWidget", "SubtitleWidget", "TriggerDeath", "IsDead",
                   "SprintNoiseLoudnessMultiplier", "Stimulus", "Strength", "GNThreat", "GNGameUserSettings"]:
        dllinfo[needle + ":ascii"] = data.count(needle.encode("ascii"))
        dllinfo[needle + ":utf16"] = data.count(needle.encode("utf-16-le"))
except Exception as e:
    dllinfo["err"] = str(e)
report["findings"]["dll_symbol_scan"] = dllinfo

# ---- 1. SubtitleWidget class discovery, several strategies ----
sub = {}
for cand in ["SubtitleWidget", "GNSubtitleWidget"]:
    sub["hasattr:" + cand] = hasattr(unreal, cand)
for path in ["/Script/GrandpaNight.SubtitleWidget", "/Script/GrandpaNight.GNSubtitleWidget"]:
    try:
        sub["load_class:" + path] = str(unreal.load_class(None, path))
    except Exception as e:
        sub["load_class:" + path] = "err %s" % e
# any unreal attribute containing 'Subtitle'
try:
    sub["unreal_attrs_with_subtitle"] = [n for n in dir(unreal) if "subtitle" in n.lower()]
except Exception as e:
    sub["unreal_attrs_with_subtitle"] = "err %s" % e
report["findings"]["subtitle_widget"] = sub

# ---- 2. CDO reads ----
def rot3(r):
    return [round(r.pitch, 3), round(r.yaw, 3), round(r.roll, 3)]

def inspect(path):
    out = {"path": path}
    asset = None
    try:
        asset = unreal.EditorAssetLibrary.load_asset(path)
    except Exception as e:
        out["load_err"] = str(e)
    if asset is None:
        out["loaded"] = False
        return out
    out["loaded"] = True
    out["asset_class"] = asset.get_class().get_name()
    try:
        cdo = unreal.get_default_object(asset.generated_class())
    except Exception as e:
        out["cdo_err"] = str(e); return out
    if cdo is None:
        out["cdo"] = None; return out
    out["cdo_class"] = cdo.get_class().get_name()
    info = {}
    try:
        comps = cdo.get_components_by_class(unreal.SkeletalMeshComponent)
        info["mesh_count"] = len(comps)
        for m in comps:
            info["mesh_name"] = m.get_name()
            info["rel_rot"] = rot3(m.get_editor_property("relative_rotation"))
            rl = m.get_editor_property("relative_location")
            info["rel_loc"] = [round(rl.x, 3), round(rl.y, 3), round(rl.z, 3)]
            for k in ["animation_mode", "anim_class", "skeletal_mesh", "visibility_based_anim_tick_option"]:
                try:
                    v = m.get_editor_property(k)
                    info[k] = v.get_name() if hasattr(v, "get_name") else str(v)
                except Exception as e:
                    info[k] = "n/a"
    except Exception as e:
        info["mesh_err"] = str(e)
    try:
        caps = cdo.get_components_by_class(unreal.CapsuleComponent)
        if caps:
            info["capsule_half_height"] = round(caps[0].get_editor_property("capsule_half_height"), 3)
    except Exception as e:
        info["caps_err"] = str(e)
    try:
        mv = cdo.get_components_by_class(unreal.CharacterMovementComponent)
        if mv:
            for k in ["jump_z_velocity", "air_control", "gravity_scale", "max_walk_speed",
                      "crouched_half_height", "air_resistance"]:
                try:
                    info[k] = mv[0].get_editor_property(k)
                except Exception:
                    info[k] = "n/a"
    except Exception as e:
        info["mv_err"] = str(e)
    try:
        percs = cdo.get_components_by_class(unreal.AIPerceptionComponent)
        if percs:
            info["hearing_config"] = str(percs[0].get_editor_property("hearing_config"))
    except Exception as e:
        info["perc_err"] = str(e)
    for p in ["b_dead", "dead", "noise_loudness", "sprint_noise_loudness_multiplier",
              "walk_noise_loudness", "base_noise_loudness", "footstep_loudness",
              "crouch_noise_multiplier"]:
        try:
            info["prop:" + p] = str(cdo.get_editor_property(p))
        except Exception:
            pass
    out["info"] = info
    return out

for cand in ["/Game/GN_Character/BP_Threat", "/Game/GN_Character/BP_GrandpaNightCharacter",
             "/Game/GN_Character/BP_Character", "/Game/GN_Character/BP_PlayerCharacter",
             "/Game/GN_Character/BP_Player"]:
    key = "bp_threat" if "Threat" in cand else "bp_player"
    if key in report["findings"]:
        continue
    r = inspect(cand)
    if r.get("loaded"):
        report["findings"][key] = r

with open(os.path.join(OUT_DIR, "round2.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=True, default=str)
unreal.log("PROBE_ROUND2_DONE errors=%d" % len(report["errors"]))
for e in report["errors"]:
    unreal.log("PROBE_ERR " + str(e))
