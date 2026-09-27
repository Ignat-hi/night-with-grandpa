import unreal, json, os

OUT_DIR = r"E:/GNight/Research/editor_probe"
os.makedirs(OUT_DIR, exist_ok=True)
report = {"cvars": {}, "control": {}, "findings": {}, "errors": []}

# Programmatic live registry reads. These return the value straight from IConsoleManager,
# so nothing depends on console-command log verbosity.
def read_i(n):
    try:
        return unreal.SystemLibrary.get_console_variable_int_value(n)
    except Exception as e:
        return "err:%s" % e

def read_s(n):
    try:
        return unreal.SystemLibrary.get_console_variable_string_value(n)
    except Exception as e:
        return "err:%s" % e

def read_f(n):
    try:
        return unreal.SystemLibrary.get_console_variable_float_value(n)
    except Exception as e:
        return "err:%s" % e

def read_b(n):
    try:
        return unreal.SystemLibrary.get_console_variable_bool_value(n)
    except Exception as e:
        return "err:%s" % e

WANT = [
    "r.NGX.DLSS.Enable", "r.NGX.DLSS.Preset", "r.NGX.DLSSRR.Preset",
    "r.NGX.DLSS.DenoiserMode", "r.Streamline.DLSSG.Enable",
    "r.Streamline.DLSSG.FramesToGenerate", "r.AntiAliasingMethod",
    "r.Lumen.HardwareRayTracing", "r.RayTracing", "r.RayTracing.Shadows",
    "r.DynamicGlobalIlluminationMethod", "r.Nanite.ProjectEnabled",
    "r.Shadow.Virtual.Enable", "r.TemporalAA.Upscaler", "r.ScreenPercentage",
    "r.ScalabilityQuality", "r.ReflectionMethod", "r.Shadow.MaxResolution",
    "r.MSAA.CurLevel", "r.Shadow.Virtual.MaxPhysicalPages",
    "r.Streamline.DLSSG.FramesToGenerate", "r.NGX.DLSS.BuiltInDenoiserOverride",
]
for n in WANT:
    report["cvars"][n] = {"int": read_i(n), "str": read_s(n), "float": read_f(n), "bool": read_b(n)}

# POSITIVE CONTROL: these three are pinned by the device profile in the real editor.
# If they read 4 / 1 / 1 here, the config+device-profile chain applied in this context too,
# which is what makes the DLSS numbers above transferable.
report["control"] = {
    "r.AntiAliasingMethod_expect_4": read_i("r.AntiAliasingMethod"),
    "r.RayTracing_expect_1": read_i("r.RayTracing"),
    "r.Shadow.Virtual.Enable_expect_1": read_i("r.Shadow.Virtual.Enable"),
    "r.RayTracing.Shadows_expect_1": read_i("r.RayTracing.Shadows"),
    "r.Nanite.ProjectEnabled_expect_1": read_i("r.Nanite.ProjectEnabled"),
}

# Which cvars actually EXIST here (a getter returning a default does not prove existence,
# so probe the registry through the console too and record which names the manager knows).
try:
    unreal.SystemLibrary.execute_console_command(None, "cvarlist r.NGX.DLSS")
    unreal.SystemLibrary.execute_console_command(None, "cvarlist r.Streamline.DLSSG")
    report["note"] = "cvarlist issued; see log"
except Exception as e:
    report["errors"].append("cvarlist: %s" % e)

# subtitle widget + dll scan + content inventory (unchanged logic from probe2)
sub = {}
for cand in ["SubtitleWidget", "GNSubtitleWidget"]:
    sub["hasattr:" + cand] = hasattr(unreal, cand)
for p in ["/Script/GrandpaNight.SubtitleWidget", "/Script/GrandpaNight.GNSubtitleWidget"]:
    try:
        sub["load:" + p] = str(unreal.load_class(None, p))
    except Exception as e:
        sub["load:" + p] = "err %s" % e
try:
    sub["unreal_attrs_subtitle"] = [n for n in dir(unreal) if "subtitle" in n.lower()]
except Exception as e:
    sub["unreal_attrs_subtitle"] = "err"
report["findings"]["subtitle_widget"] = sub

dll = r"E:/GNight/Binaries/Win64/UnrealEditor-GrandpaNight.dll"
di = {}
try:
    data = open(dll, "rb").read()
    di["size"] = len(data)
    for needle in ["GNSubtitleWidget", "TriggerDeath", "IsDead", "SprintNoiseLoudnessMultiplier",
                   "Stimulus", "GNThreat", "GNGameUserSettings", "GNCharacter", "GNVoiceSubsystem"]:
        di[needle] = {"ascii": data.count(needle.encode("ascii")),
                      "utf16": data.count(needle.encode("utf-16-le"))}
except Exception as e:
    di["err"] = str(e)
report["findings"]["dll_symbol_scan"] = di

fs = {}
root = r"E:/GNight/Content"
for dirpath, dirnames, filenames in os.walk(root):
    for fn in filenames:
        if fn.endswith(".uasset") or fn.endswith(".umap"):
            full = os.path.join(dirpath, fn)
            fs["/" + os.path.relpath(full, root).replace("\\", "/")] = os.path.getsize(full)
report["findings"]["content_files"] = fs

try:
    ctl = {}
    for p in ["/Game", "/Game/GN_Character"]:
        a = unreal.EditorAssetLibrary.list_assets(p, recursive=True, include_folder=False)
        ctl[p] = {"count": len(a)}
    report["findings"]["asset_registry_control"] = ctl
except Exception as e:
    report["findings"]["asset_registry_control"] = "err %s" % e

with open(os.path.join(OUT_DIR, "round3.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=True, default=str)
unreal.log("PROBE_ROUND3_DONE errors=%d" % len(report["errors"]))
for e in report["errors"]:
    unreal.log("PROBE_ERR " + str(e))
