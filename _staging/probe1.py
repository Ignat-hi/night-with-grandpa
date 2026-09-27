import unreal, json, os, glob, time

OUT_DIR = r"E:/GNight/Research/editor_probe"
os.makedirs(OUT_DIR, exist_ok=True)

report = {"cvars": {}, "log_delta": "", "findings": {}, "errors": []}

# ---- locate the active log file (commandlet writes its own) ----
def newest_log():
    d = unreal.Paths.project_log_dir().replace("\\", "/")
    cands = glob.glob(os.path.join(d, "*.log"))
    if not cands:
        return None
    return max(cands, key=os.path.getmtime)

LOG = newest_log()
report["log_file"] = LOG

def logsize():
    try:
        return os.path.getsize(LOG)
    except Exception:
        return 0

# ---------- 1. LIVE CVAR REGISTRY ----------
# Bare cvar names and `cvarlist <filter>` are executed by the console manager against the
# real IConsoleManager registry, and print value + SetBy priority. That is the same
# registry SearchCVars reads; the log is only the transport.
WANT = [
    "r.NGX.DLSS.Enable", "r.NGX.DLSS.Preset", "r.NGX.DLSSRR.Preset",
    "r.NGX.DLSS.DenoiserMode", "r.Streamline.DLSSG.Enable",
    "r.Streamline.DLSSG.FramesToGenerate", "r.AntiAliasingMethod",
    "r.Lumen.HardwareRayTracing", "r.RayTracing", "r.RayTracing.Shadows",
    "r.DynamicGlobalIlluminationMethod", "r.Nanite.ProjectEnabled",
    "r.Shadow.Virtual.Enable", "r.TemporalAA.Upscaler", "r.ScreenPercentage",
]
mark = logsize()
for c in WANT:
    try:
        unreal.SystemLibrary.execute_console_command(None, c)
    except Exception as e:
        report["errors"].append("bare %s: %s" % (c, e))
for f in ["r.NGX.DLSS", "r.Streamline.DLSSG", "r.Lumen.Hardware", "r.AntiAliasing"]:
    try:
        unreal.SystemLibrary.execute_console_command(None, "cvarlist " + f)
    except Exception as e:
        report["errors"].append("cvarlist %s: %s" % (c, e))
end = logsize()
report["log_delta_bytes"] = end - mark
if LOG and end > mark:
    with open(LOG, "r", encoding="utf-8", errors="replace") as f:
        f.seek(mark)
        report["log_delta"] = f.read()

# ---------- 2. python cvar API introspection ----------
try:
    report["findings"]["unreal_cvar_api"] = [n for n in dir(unreal) if ("cvar" in n.lower() or "console" in n.lower())]
    report["findings"]["systemlibrary_api"] = [n for n in dir(unreal.SystemLibrary) if ("cvar" in n.lower() or "console" in n.lower())]
except Exception as e:
    report["errors"].append("introspect: %s" % e)

# ---------- 3. Subtitle widget class in the binary? ----------
sub = {}
for cand in ["SubtitleWidget", "GNSubtitleWidget", "SubtitleWidgetBase"]:
    try:
        sub[cand] = hasattr(unreal, cand)
    except Exception as e:
        sub[cand] = "err %s" % e
for path in ["/Script/GrandpaNight.SubtitleWidget", "/Script/GrandpaNight.GNSubtitleWidget"]:
    try:
        sub["load:" + path] = str(unreal.load_class(None, path))
    except Exception as e:
        sub["load:" + path] = "err %s" % e
report["findings"]["subtitle_widget"] = sub

# ---------- 4. asset inventory ----------
try:
    ap = unreal.EditorAssetLibrary.list_assets("/Game/GN_Character", recursive=True, include_folder=False)
    report["findings"]["gn_character_assets"] = sorted(ap)
except Exception as e:
    report["errors"].append("list_assets: %s" % e)

# ---------- 5. CDO reads: moonwalk / hearing / jump ----------
def rot3(r):
    return [round(r.pitch, 3), round(r.yaw, 3), round(r.roll, 3)]

def inspect(path):
    out = {"path": path}
    try:
        asset = unreal.EditorAssetLibrary.load_asset(path)
    except Exception as e:
        out["load_err"] = str(e); return out
    if asset is None:
        out["loaded"] = False; return out
    out["loaded"] = True
    out["asset_class"] = asset.get_class().get_name()
    try:
        cdo = unreal.get_default_object(asset.generated_class())
    except Exception as e:
        out["cdo_err"] = str(e); return out
    if cdo is None:
        out["cdo"] = None; return out
    out["cdo_class"] = cdo.get_class().get_name()
    out["is_actor"] = isinstance(cdo, unreal.Actor)
    if not out["is_actor"]:
        return out
    info = {}
    try:
        comps = cdo.get_components_by_class(unreal.SkeletalMeshComponent)
        info["mesh_count"] = len(comps)
        for m in comps:
            info["mesh_name"] = m.get_name()
            info["rel_rot"] = rot3(m.get_editor_property("relative_rotation"))
            info["rel_loc"] = [round(m.get_editor_property("relative_location").x, 3),
                               round(m.get_editor_property("relative_location").y, 3),
                               round(m.get_editor_property("relative_location").z, 3)]
            try:
                info["anim_mode"] = str(m.get_editor_property("animation_mode"))
            except Exception as e:
                info["anim_mode"] = "err"
            try:
                ac = m.get_editor_property("anim_class")
                info["anim_class"] = ac.get_name() if ac else None
            except Exception as e:
                info["anim_class"] = "err"
            try:
                info["skel_mesh"] = (m.get_editor_property("skeletal_mesh").get_name()
                                     if m.get_editor_property("skeletal_mesh") else None)
            except Exception as e:
                info["skel_mesh"] = "err"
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
                      "max_walk_speed_crouched", "crouched_half_height", "air_resistance"]:
                try:
                    info[k] = mv[0].get_editor_property(k)
                except Exception as e:
                    info[k] = "n/a"
    except Exception as e:
        info["mv_err"] = str(e)
    try:
        percs = cdo.get_components_by_class(unreal.AIPerceptionComponent)
        if percs:
            hc = percs[0].get_editor_property("hearing_config")
            info["hearing_config_str"] = str(hc)
    except Exception as e:
        info["perc_err"] = str(e)
    # GN-specific props
    for p in ["b_dead", "dead", "noise_loudness", "sprint_noise_loudness_multiplier",
              "walk_noise_loudness", "base_noise_loudness", "footstep_loudness"]:
        try:
            info["prop:" + p] = str(cdo.get_editor_property(p))
        except Exception:
            pass
    out["info"] = info
    return out

report["findings"]["bp_threat"] = inspect("/Game/GN_Character/BP_Threat")
for alt in ["/Game/GN_Character/BP_GrandpaNightCharacter", "/Game/GN_Character/BP_Character",
            "/Game/GN_Character/BP_PlayerCharacter"]:
    r = inspect(alt)
    if r.get("loaded"):
        report["findings"]["bp_player"] = r
        break

with open(os.path.join(OUT_DIR, "round1.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=True, default=str)
unreal.log("PROBE_ROUND1_DONE errors=%d delta=%s" % (len(report["errors"]), report["log_delta_bytes"]))
for e in report["errors"]:
    unreal.log("PROBE_ERR " + str(e))
