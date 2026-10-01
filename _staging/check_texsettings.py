"""
The discriminator: materials that SAMPLE TEXTURES fail to compile for PCD3D_SM6,
and procedural materials compile fine.

ESTABLISHED, in order
- 14 materials report "Failed to compile Material for platform PCD3D_SM6, Default
  Material will be used in game", reproducibly, on every Home render.
- Their graphs are rich (20-29 expressions), their texture parameters resolve, and
  none is unbound.
- Every one of them contains a MaterialExpressionCollectionParameter asking
  MPC_TowerWet for 'Wetness'. MPC_TowerWet DOES define Wetness, and the control
  M_Concrete002_Ground has ZERO collection parameters and still fails - so the
  collection is not it.
- M_Park_Bark, M_Park_Conifer and M_Park_Shrub NEVER fail. A name-table scan shows
  they reference NO TEXTURES WHATSOEVER - they are procedural.
- M_Home_Walls and its 13 siblings DO reference textures, every one from
  Art/LevelMats/T/... or Art/AC_Concrete002/..., i.e. the ambientCG sets.

So the discriminator is texture sampling. AGENTS.md also records a PREVIOUS bug of
exactly this family: "T_Asphalt002_* and T_Concrete002_* were TMGS_NoMipmaps
(2 on TC_EditorIcon) -> all now TMGS_FromTextureGroup". TC_EditorIcon is not a
valid runtime compression for SM6. If the rest of the ambientCG sets still carry it,
these materials cannot compile - and no amount of re-pointing will help.

THIS SCRIPT READS THE SETTINGS, ON EVERY TEXTURE OF EVERY SET, AND COUNTS THEM,
because "some of them are wrong" and "all of them are wrong" are different fixes.
"""

import collections
import json

import unreal

OUT = r"E:\GNight\_staging\texsettings_report.json"

SETS = [
    "/Game/Art/LevelMats/T/PaintedPlaster017/",
    "/Game/Art/LevelMats/T/Planks021/",
    "/Game/Art/LevelMats/T/CorrugatedSteel009/",
    "/Game/Art/LevelMats/T/Plaster007/",
    "/Game/Art/LevelMats/T/Bricks097/",
    "/Game/Art/LevelMats/T/Rust004/",
    "/Game/Art/LevelMats/T/Asphalt033/",
    "/Game/Art/AC_Concrete002/",
    "/Game/Art/AC_MetalPlates006/",
]
PROPS = ["compression_settings", "srgb", "mip_gen_settings", "filter",
         "never_stream", "virtual_texture_streaming", "power_of_two_mode", "lod_group"]


def say(m):
    unreal.log("[TEXSET] " + str(m))


def probe(path):
    t = unreal.load_asset(path)
    if t is None:
        return None
    rec = {"class": t.get_class().get_name()}
    for p in PROPS:
        try:
            rec[p] = str(t.get_editor_property(p))
        except Exception:
            rec[p] = "<unreadable>"
    try:
        rec["size_x"] = int(t.blueprint_get_size_x())
        rec["size_y"] = int(t.blueprint_get_size_y())
    except Exception:
        rec["size_x"] = rec["size_y"] = -1
    return rec


say("begin")
report = {"textures": {}, "by_compression": {}, "by_mip": {}, "sets": {}}

for folder in SETS:
    names = []
    try:
        found = unreal.EditorAssetLibrary.list_assets(folder, recursive=False) or []
    except Exception as exc:
        say("could not list %s: %s" % (folder, exc))
        found = []
    for ap in found:
        if not ap.endswith(".uasset") or "/T/" not in ap.upper():
            pass
        rec = probe(ap)
        if rec is None:
            say("  %-46s DID NOT LOAD" % ap.split("/")[-1])
            continue
        report["textures"][ap] = rec
        names.append(ap.split("/")[-1])
        c = rec["compression_settings"]
        m = rec["mip_gen_settings"]
        report["by_compression"][c] = report["by_compression"].get(c, 0) + 1
        report["by_mip"][m] = report["by_mip"].get(m, 0) + 1
        say("  %-42s comp=%-24s srgb=%-6s mip=%-20s %sx%s"
            % (ap.split("/")[-1][:42], c, rec["srgb"], m,
               rec["size_x"], rec["size_y"]))
    report["sets"][folder] = names

say("")
say("=== COMPRESSION SETTINGS IN USE (this is the suspected cause) ===")
for k, v in sorted(report["by_compression"].items(), key=lambda kv: -kv[1]):
    say("  %-28s %d texture(s)" % (k, v))
say("")
say("=== MIP GEN SETTINGS IN USE ===")
for k, v in sorted(report["by_mip"].items(), key=lambda kv: -kv[1]):
    say("  %-28s %d texture(s)" % (k, v))

# The specific thing AGENTS.md says was a bug before. Count it explicitly rather
# than hoping it shows up in a sorted list.
editor_icon = [p for p, r in report["textures"].items()
               if "EditorIcon" in str(r.get("compression_settings"))]
no_mips = [p for p, r in report["textures"].items()
           if "NoMipmaps" in str(r.get("mip_gen_settings"))]
report["editor_icon_textures"] = editor_icon
report["no_mipmap_textures"] = no_mips
say("")
say("TC_EditorIcon compression : %d texture(s)" % len(editor_icon))
for p in editor_icon[:12]:
    say("    %s" % p)
say("TMGS_NoMipmaps            : %d texture(s)" % len(no_mips))
for p in no_mips[:12]:
    say("    %s" % p)

try:
    opts = [e for e in dir(unreal.TextureCompressionSettings)
            if not e.startswith("_") and e[:1].isupper()]
    report["compression_enum"] = opts
except Exception:
    pass

with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, sort_keys=True, default=str)
say("probed %d textures -> %s" % (len(report["textures"]), OUT))
say("DONE")
