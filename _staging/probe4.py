import unreal, json, os

OUT_DIR = r"E:/GNight/Research/editor_probe"
os.makedirs(OUT_DIR, exist_ok=True)
report = {"cvar_write_test": {}, "findings": {}, "errors": []}

def read_i(n):
    try:
        return unreal.SystemLibrary.get_console_variable_int_value(n)
    except Exception as e:
        return "err:%s" % e

# ---- functional test: is r.Lumen.HardwareRayTracing settable at runtime? (not ECVF_ReadOnly) ----
try:
    before = read_i("r.Lumen.HardwareRayTracing")
    unreal.SystemLibrary.execute_console_command(None, "r.Lumen.HardwareRayTracing 0")
    after0 = read_i("r.Lumen.HardwareRayTracing")
    unreal.SystemLibrary.execute_console_command(None, "r.Lumen.HardwareRayTracing 1")
    after1 = read_i("r.Lumen.HardwareRayTracing")
    report["cvar_write_test"]["r.Lumen.HardwareRayTracing"] = {
        "before": before, "after_set_0": after0, "after_restore_1": after1,
        "writable": (after0 == 0)}
except Exception as e:
    report["cvar_write_test"]["err"] = str(e)

def rot3(r):
    return [round(r.pitch, 3), round(r.yaw, 3), round(r.roll, 3)]

def describe(cdo, label):
    info = {"label": label}
    if cdo is None:
        info["cdo"] = None
        return info
    info["cdo_class"] = cdo.get_class().get_name()
    try:
        comps = cdo.get_components_by_class(unreal.SkeletalMeshComponent)
        info["mesh_count"] = len(comps)
        for m in comps:
            info["mesh_name"] = m.get_name()
            info["rel_rot"] = rot3(m.get_editor_property("relative_rotation"))
            rl = m.get_editor_property("relative_location")
            info["rel_loc"] = [round(rl.x, 3), round(rl.y, 3), round(rl.z, 3)]
            for k in ["animation_mode", "anim_class", "skeletal_mesh", "pause_animation",
                      "visibility_based_anim_tick_option"]:
                try:
                    v = m.get_editor_property(k)
                    info[k] = v.get_name() if hasattr(v, "get_name") else str(v)
                except Exception:
                    info[k] = "n/a"
    except Exception as e:
        info["mesh_err"] = str(e)
    try:
        caps = cdo.get_components_by_class(unreal.CapsuleComponent)
        if caps:
            info["capsule_half_height"] = round(caps[0].get_editor_property("capsule_half_height"), 3)
            info["capsule_radius"] = round(caps[0].get_editor_property("capsule_radius"), 3)
    except Exception as e:
        info["caps_err"] = str(e)
    try:
        mv = cdo.get_components_by_class(unreal.CharacterMovementComponent)
        if mv:
            for k in ["jump_z_velocity", "air_control", "gravity_scale", "max_walk_speed",
                      "max_walk_speed_crouched", "crouched_half_height", "air_resistance",
                      "max_jump_height", "jump_max_count"]:
                try:
                    info[k] = mv[0].get_editor_property(k)
                except Exception:
                    info[k] = "n/a"
    except Exception as e:
        info["mv_err"] = str(e)
    try:
        percs = cdo.get_components_by_class(unreal.AIPerceptionComponent)
        info["perception_count"] = len(percs)
        if percs:
            info["hearing_config"] = str(percs[0].get_editor_property("hearing_config"))
            for sense in ["hearing_config"]:
                pass
    except Exception as e:
        info["perc_err"] = str(e)
    # GN-specific UPROPERTYs (try many spellings; only report ones that resolve)
    found = {}
    for p in ["b_dead", "bDead", "dead", "noise_loudness", "NoiseLoudness",
              "sprint_noise_loudness_multiplier", "SprintNoiseLoudnessMultiplier",
              "walk_noise_loudness", "base_noise_loudness", "footstep_loudness",
              "crouch_noise_multiplier", "landing_loudness", "hearing_range"]:
        try:
            found[p] = str(cdo.get_editor_property(p))
        except Exception:
            pass
    info["gn_props"] = found
    # list every property containing 'dead' or 'loud' via the class's property list
    try:
        names = [n for n in dir(cdo) if ("dead" in n.lower() or "loud" in n.lower())]
        info["dir_hits"] = names
    except Exception as e:
        info["dir_err"] = str(e)
    return info

# ---- BP_Threat CDO (moonwalk + anim mode) ----
try:
    a = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/BP_Threat")
    report["findings"]["bp_threat_asset"] = {"loaded": a is not None,
                                             "cls": a.get_class().get_name() if a else None}
    if a:
        report["findings"]["bp_threat_cdo"] = describe(
            unreal.get_default_object(a.generated_class()), "BP_Threat CDO")
except Exception as e:
    report["errors"].append("bp_threat: %s" % e)

# ---- native GNCharacter / GNThreat CDOs ----
for cname in ["GNCharacter", "GNThreat", "GNGameUserSettings", "GNSubtitleWidget"]:
    try:
        cls = getattr(unreal, cname, None)
        entry = {"python_class": str(cls)}
        if cls is not None:
            try:
                cdo = unreal.get_default_object(cls)
                if cname in ("GNCharacter", "GNThreat"):
                    entry["cdo"] = describe(cdo, cname + " native CDO")
                else:
                    entry["cdo_present"] = cdo is not None
            except Exception as e:
                entry["cdo_err"] = str(e)
        report["findings"][cname] = entry
    except Exception as e:
        report["errors"].append("%s: %s" % (cname, e))

# ---- GameMode: HUDClass + player pawn class (for the subtitle question) ----
gm = {}
try:
    for p in ["/Game/GrandpaNight/BP_GrandpaNightGameMode", "/Script/GrandpaNight.GrandpaNightGameMode"]:
        try:
            a = unreal.EditorAssetLibrary.load_asset(p) if p.startswith("/Game") else unreal.load_object(None, p)
            if a is not None:
                gm[p] = {"loaded": True, "cls": a.get_class().get_name()}
                try:
                    g = a.generated_class() if hasattr(a, "generated_class") else a
                    cdo = unreal.get_default_object(g)
                    gm[p]["hud_class"] = str(cdo.get_editor_property("hud_class"))
                    gm[p]["player_controller_class"] = str(cdo.get_editor_property("player_controller_class"))
                    gm[p]["default_pawn_class"] = str(cdo.get_editor_property("default_pawn_class"))
                except Exception as e:
                    gm[p]["prop_err"] = str(e)
                break
        except Exception as e:
            gm[p] = "err %s" % e
except Exception as e:
    report["errors"].append("gamemode: %s" % e)
report["findings"]["gamemode"] = gm

# ---- is there ANY AHUD subclass / UUserWidget blueprint in the project? ----
try:
    all_assets = unreal.EditorAssetLibrary.list_assets("/Game", recursive=True, include_folder=False)
    report["findings"]["all_assets"] = sorted(all_assets)
except Exception as e:
    report["errors"].append("all_assets: %s" % e)

# ---- maps on disk ----
maps = []
for dirpath, dirnames, filenames in os.walk(r"E:/GNight/Content"):
    for fn in filenames:
        if fn.endswith(".umap"):
            maps.append(os.path.join(dirpath, fn).replace("\\", "/"))
report["findings"]["maps"] = sorted(maps)

with open(os.path.join(OUT_DIR, "round4.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=True, default=str)
unreal.log("PROBE_ROUND4_DONE errors=%d" % len(report["errors"]))
for e in report["errors"]:
    unreal.log("PROBE_ERR " + str(e))
