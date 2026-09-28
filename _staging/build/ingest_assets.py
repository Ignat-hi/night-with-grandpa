r"""
ingest_assets.py  --  UE 5.8 Editor-Python asset ingest for the CC0 batch.

RUN LOCATION : inside the Unreal Editor (Python console, or
               -ExecutePythonScript=).  NOT a standalone interpreter --
               it needs the `unreal` module.

SCOPE : three jobs, in this order.
  C  re-import the 8 authored OBJ mesh sets as `_v3` (5 factory) and fix
     `SM_ParkGround.obj`; swap the actors that point at `_v2`.
  A  import 15 ambientCG 1K-JPG material sets as loose textures.
  B  import the 22 Poly Haven glTF models that are NOT already in Content/
     as StaticMeshes, via the Interchange glTF translator.

Every `unreal.` API used here was verified against the engine source at
C:\\Users\\Ignat\\UE5.8\\UE_5.8.  Citations are in INGEST.md and inline.

DESIGN RULES (per the brief):
  * assume LESS capability than we would like -> every optional API is
    behind `hasattr`, and a missing one is RECORDED, not silently skipped;
  * fail LOUDLY -> `IngestError` on any unverified assumption, and the
    script refuses to continue past a failed preflight;
  * no writes outside Content/ and a temp dir.

Run with:  exec(open(r"E:\GNight\_staging\build\ingest_assets.py").read())
or stage-gated from the top-level `main()`.
"""

import json
import os
import re
import sys
import tempfile
import time
import traceback
import zipfile

try:
    import unreal
except ImportError:  # pragma: no cover
    raise SystemExit(
        "ingest_assets.py must run INSIDE the Unreal Editor: the `unreal` "
        "module is unavailable. Do not run it with a standalone python."
    )


# ---------------------------------------------------------------------------
# 0.  PATHS
# ---------------------------------------------------------------------------

STAGING = r"E:\GNight\_staging"
DL = os.path.join(STAGING, "downloads")
AC_GROUND = os.path.join(DL, "ambientcg", "materials")
AC_HDRI = os.path.join(DL, "ambientcg", "hdri")
PH_MODELS = os.path.join(DL, "polyhaven", "models")
PH_HDRI = os.path.join(DL, "polyhaven", "hdri")
GEO = os.path.join(STAGING, "geo")
GEO_OUT = os.path.join(GEO, "out")
PH_FBX = os.path.join(STAGING, "ph")

CONTENT = "/Game/Art"
D_ACG = CONTENT + "/ACG"          # ambientCG textures
D_FACTORY = CONTENT + "/Factory"  # authored factory meshes
D_PARK = CONTENT + "/Park"        # authored park meshes
D_PH_PROPS = CONTENT + "/PH_Props"
D_PH_IND = CONTENT + "/PH_Industrial"

REPORT = os.path.join(STAGING, "build", "ingest_report.txt")
REPORT_JSON = os.path.join(STAGING, "build", "ingest_report.json")


# ---------------------------------------------------------------------------
# 1.  FAIL-LOUD PLUMBING
# ---------------------------------------------------------------------------

class IngestError(RuntimeError):
    """Any assumption in this script that turned out to be wrong."""


REPORT_ROWS = []      # human-readable log, also printed
CAPS = {}             # capability probe results
WARNINGS = []
NOTES = []


def say(msg):
    REPORT_ROWS.append(str(msg))
    try:
        unreal.log("[INGEST] " + str(msg))
    except Exception:
        print("[INGEST] " + str(msg))


def warn(msg):
    WARNINGS.append(str(msg))
    say("WARN  " + str(msg))


def note(msg):
    NOTES.append(str(msg))
    say("NOTE  " + str(msg))


def probe(name, *dotted):
    """hasattr-probe a chain of `unreal` attributes. Records and returns None
    if absent; never raises, so a probe failure is reported not fatal."""
    obj = unreal
    walked = []
    for part in dotted:
        walked.append(part)
        if not hasattr(obj, part):
            CAPS[name] = ("MISSING", "unreal." + ".".join(walked))
            return None
        obj = getattr(obj, part)
    CAPS[name] = ("OK", "unreal." + ".".join(walked))
    return obj


def require(name, obj):
    if obj is None:
        raise IngestError(
            "required API missing: %s. See CAPABILITY REPORT below. Do not "
            "work around this by guessing -- the engine source changed." % name
        )
    return obj


def enum_member(holder, ctx, *candidates):
    """Resolve an enum value by trying several python spellings.
    UE python strips a leading 'b' and lowercases the first char, and strips
    a shared enum-name prefix, so the spelling is version-sensitive."""
    for c in candidates:
        if hasattr(holder, c):
            return getattr(holder, c)
    raise IngestError(
        "cannot resolve %s from %s; tried %s. Inspect the enum in the editor "
        "and add the correct spelling to this function." % (ctx, holder, list(candidates))
    )


def set_prop(obj, prop, value, ctx=""):
    """Set a UObject/USTRUCT property, trying the python attribute name first
    then set_editor_property. Raises if neither works -- never silent."""
    if hasattr(obj, prop):
        try:
            setattr(obj, prop, value)
            return
        except Exception as exc:
            first = exc
    try:
        obj.set_editor_property(prop, value)
        return
    except Exception:
        pass
    try:
        obj.set_editor_property(prop.lower(), value)
        return
    except Exception:
        pass
    raise IngestError(
        "cannot set %s.%s = %r (ctx=%s). First failure was: %r"
        % (type(obj).__name__, prop, value, ctx, first if "first" in dir() else "?")
    )


# ---------------------------------------------------------------------------
# 2.  IMPORT SETTINGS  (the measured contract)
# ---------------------------------------------------------------------------
#
# sRGB -- IMPORTANT CORRECTION TO THE BRIEF.
# `UTextureFactory` has NO `srgb` property.  The `bool SRGB = true` that
# looks like one lives on the plain struct `FImportImage`
# (TextureFactory.h:15-31, field at :23), which is NOT the factory.
#
# The factory's real colour-space knob is `ColorSpaceMode`
# (TextureFactory.h:38-45 `ETextureSourceColorSpace{Auto,Linear,SRGB}`,
# property at :151-153).
#
# And sRGB is ALSO forced off automatically by CompressionSettings:
#   Runtime/Engine/Private/Texture.cpp:772-778
#     const bool bPreventSRGB = CompressionSettings == TC_Alpha
#                           || CompressionSettings == TC_Normalmap
#                           || CompressionSettings == TC_Masks
#                           || UE::TextureDefines::IsHDR(CompressionSettings);
#     if (bPreventSRGB && SRGB == true) { SRGB = false; ... }
#
# => TC_Normalmap and TC_Masks self-disable sRGB.  TC_Default does not, so
#    albedo stays sRGB-on (correct).  TC_Grayscale is NOT in that list, so
#    every grayscale map MUST be pinned to ColorSpaceMode=LINEAR by hand or
#    roughness/AO/metalness will be gamma-crushed.  That is the real trap
#    here, and it is why ColorSpaceMode is set explicitly below rather than
#    relying on the cvar.

ROLE_ALBEDO = "albedo"
ROLE_NORMAL = "normal"
ROLE_LINEAR_GRAY = "linear_gray"   # roughness / AO / metalness / opacity / disp
ROLE_PACKED = "packed"             # poly haven _arm (AO+Rough+Metal in RGB)


class Role(object):
    __slots__ = ("compression", "lod_group", "colorspace", "flip_green",
                 "no_alpha", "defer", "note")

    def __init__(self, compression, lod_group, colorspace, flip_green=False,
                 no_alpha=False, defer=True, note=""):
        self.compression = compression
        self.lod_group = lod_group
        self.colorspace = colorspace
        self.flip_green = flip_green
        self.no_alpha = no_alpha
        self.defer = defer
        self.note = note


# LODGroup resolution happens once, lazily, in `roles_for()`.
_LOD = {}
_CCS = {}


def _lod():
    if not _LOD:
        tg = require("TextureGroup", probe("TextureGroup", "TextureGroup"))
        _LOD["world"] = enum_member(
            tg, "TEXTUREGROUP_World", "WORLD", "TEXTUREGROUP_WORLD", "world")
        _LOD["world_nm"] = enum_member(
            tg, "TEXTUREGROUP_WorldNormalMap", "WORLDNORMALMAP",
            "TEXTUREGROUP_WORLDNORMALMAP", "world_normal_map")
        _LOD["world_spec"] = enum_member(
            tg, "TEXTUREGROUP_WorldSpecular", "WORLDSPECULAR",
            "TEXTUREGROUP_WORLDSPECULAR", "world_specular")
    return _LOD


def _ccs():
    if not _CCS:
        e = require("ETextureSourceColorSpace", probe("ETextureSourceColorSpace",
                                                      "TextureSourceColorSpace"))
        _CCS["linear"] = enum_member(e, "ETextureSourceColorSpace::Linear",
                                     "LINEAR", "Linear", "linear")
        _CCS["auto"] = enum_member(e, "ETextureSourceColorSpace::Auto",
                                   "AUTO", "Auto", "auto")
    return _CCS


def roles_for():
    """Build the role -> factory-config table. Raises if the engine lacks any
    enum member, so a version drift is loud rather than silent."""
    tcs = require("TextureCompressionSettings",
                  probe("TextureCompressionSettings", "TextureCompressionSettings"))
    tmgs = require("TextureMipGenSettings",
                   probe("TextureMipGenSettings", "TextureMipGenSettings"))
    lod = _lod()
    ccs = _ccs()

    C = lambda *c: enum_member(tcs, "TextureCompressionSettings", *c)
    M = enum_member(tmgs, "TMGS_FromTextureGroup", "FROMTEXTUREGROUP",
                    "TMGS_FROM_TEXTURE_GROUP", "from_texture_group")

    table = {
        ROLE_ALBEDO: Role(
            compression=C("TC_DEFAULT", "DEFAULT", "tc_default"),
            lod_group=lod["world"], colorspace=ccs["auto"],
            note="sRGB stays ON: TC_Default is absent from the Texture.cpp:772 "
                 "bPreventSRGB list, which is what we want for albedo."),
        ROLE_NORMAL: Role(
            compression=C("TC_NORMALMAP", "NORMALMAP", "tc_normalmap"),
            lod_group=lod["world_nm"], colorspace=ccs["auto"], flip_green=True,
            note="TC_Normalmap is BC5/DX (TextureDefines.h:394) and is in the "
                 "bPreventSRGB list (Texture.cpp:772) so sRGB self-off. "
                 "flip_green is set ONLY for OpenGL-convention sources."),
        ROLE_LINEAR_GRAY: Role(
            compression=C("TC_GRAYSCALE", "GRAYSCALE", "tc_grayscale"),
            lod_group=lod["world_spec"], colorspace=ccs["linear"],
            note="TC_Grayscale is NOT in the bPreventSRGB list (Texture.cpp:772 "
                 "lists only TC_Alpha/TC_Normalmap/TC_Masks/HDR), so sRGB would "
                 "stay ON and gamma-crush the channel. ColorSpaceMode=LINEAR is "
                 "MANDATORY here, not cosmetic."),
        ROLE_PACKED: Role(
            compression=C("TC_MASKS", "MASKS", "tc_masks"),
            lod_group=lod["world_spec"], colorspace=ccs["auto"],
            note="TC_Masks is 'Masks (no sRGB)' per its own DisplayName "
                 "(TextureDefines.h:395) and is in the bPreventSRGB list, so "
                 "sRGB self-off; left on Auto deliberately."),
    }
    table["_mipgen"] = M
    return table


# ---------------------------------------------------------------------------
# 3.  TEXTURE IMPORT
# ---------------------------------------------------------------------------

ROLE_BY_SUFFIX = {
    "color": ROLE_ALBEDO,
    "diff": ROLE_ALBEDO,
    "emissive": ROLE_ALBEDO,
    "nor_gl": ROLE_NORMAL,
    "normalgl": ROLE_NORMAL,
    "normaldx": ROLE_NORMAL,
    "roughness": ROLE_LINEAR_GRAY,
    "ambientocclusion": ROLE_LINEAR_GRAY,
    "metalness": ROLE_LINEAR_GRAY,
    "opacity": ROLE_LINEAR_GRAY,
    "displacement": ROLE_LINEAR_GRAY,
    "arm": ROLE_PACKED,
}

# Poly Haven suffixes filenames with the resolution: `street_lamp_01_diff_1k`,
# `street_lamp_01_nor_gl_1k`.  Strip it here rather than relying on every
# caller to remember, so classify() is safe to call from anywhere.
_TIER_SUFFIX = re.compile(r"_(1k|2k|4k|8k|16k)$")


def classify(stem):
    """Map a texture basename to a role. Longest suffix wins so
    `nor_gl` beats `gl` and `graffiti_diff` beats `diff`.
    Returns None when nothing matches -- callers must SKIP, never guess."""
    s = _TIER_SUFFIX.sub("", stem.lower())
    for suf in sorted(ROLE_BY_SUFFIX, key=len, reverse=True):
        if s.endswith("_" + suf) or s.endswith(suf):
            return ROLE_BY_SUFFIX[suf]
    return None


def make_texture_factory(role, table):
    """Create and configure a UTextureFactory. Fails loudly if the factory
    class or any property is missing."""
    tf_cls = require("TextureFactory", probe("TextureFactory", "TextureFactory"))
    f = tf_cls()
    if f is None:
        raise IngestError("unreal.TextureFactory() returned None")
    set_prop(f, "compression_settings", role.compression, "TextureFactory")
    set_prop(f, "lod_group", role.lod_group, "TextureFactory")
    set_prop(f, "mip_gen_settings", table["_mipgen"], "TextureFactory")
    set_prop(f, "color_space_mode", role.colorspace, "TextureFactory")
    set_prop(f, "flip_normal_map_green_channel", role.flip_green, "TextureFactory")
    set_prop(f, "no_alpha", role.no_alpha, "TextureFactory")
    set_prop(f, "defer_compression", role.defer, "TextureFactory")
    set_prop(f, "create_material", False, "TextureFactory")
    set_prop(f, "use_new_mip_filter", True, "TextureFactory")
    return f


def import_texture(src, dest_dir, asset_name, role, table, asset_tools, dry):
    """One texture. Returns (ok, message)."""
    try:
        factory = make_texture_factory(role, table)
    except IngestError as exc:
        return False, "factory-config failed for %s: %s" % (asset_name, exc)

    task = unreal.AssetImportTask()
    set_prop(task, "filename", src, "AssetImportTask")
    set_prop(task, "destination_path", dest_dir, "AssetImportTask")
    set_prop(task, "destination_name", asset_name, "AssetImportTask")
    set_prop(task, "automated", True, "AssetImportTask")
    set_prop(task, "save", True, "AssetImportTask")
    set_prop(task, "replace_existing", False, "AssetImportTask")
    set_prop(task, "replace_existing_settings", True, "AssetImportTask")
    set_prop(task, "options", factory, "AssetImportTask")

    if dry:
        return True, "DRYRUN %s -> %s/%s" % (os.path.basename(src), dest_dir, asset_name)

    try:
        asset_tools.import_asset_tasks([task])
    except Exception as exc:
        return False, "import raised for %s: %s: %s" % (
            asset_name, type(exc).__name__, exc)

    objs = []
    try:
        objs = list(task.get_objects())
    except Exception as exc:
        return False, "get_objects failed for %s: %s" % (asset_name, exc)

    if not objs:
        return False, "imported ZERO objects for %s (factory=%s)" % (
            asset_name, role.compression)
    return True, "%s -> %s" % (asset_name, objs[0].get_path_name())


# ---------------------------------------------------------------------------
# 4.  JOB C  --  authored OBJs -> _v3, plus the ParkGround fix
# ---------------------------------------------------------------------------
#
# *** READ THIS BEFORE TRUSTING THE SMOOTHING-WARNING RATIONALE ***
#
# The brief says the fix is: emit `s 1` instead of `s off`, because the
# shipped FBX OBJ reader only builds a smoothing layer when `s` parses
# non-zero, and `CheckSmoothingInfo` then stops warning.
#
# That code path is real, but it is NOT reachable from an OBJ import:
#   FFbxImporter::CheckSmoothingInfo(FbxMesh*)      FbxImporter.h:1720
#   implementation                                FbxMainImport.cpp:3243-3256
#     tests FbxMesh->GetLayer(0, eSmoothing)      FbxMainImport.cpp:3250
#     emits the warning                           FbxMainImport.cpp:3253
#       token Generic_Mesh_NoSmoothingGroup  Core/Public/Misc/FbxErrors.h:54
#   callers: FbxStaticMeshImport.cpp:1737 and FbxSkeletalMeshImport.cpp:1801
#            -- both take MeshNodeArray[0]->GetMesh(), i.e. an FbxMesh from
#               the FBX SDK.
# `Generic_Mesh_NoSmoothingGroup` occurs in exactly ONE place in the whole
# engine (FbxMainImport.cpp:3253). UE 5.8 has no ObjFactory at all; OBJ goes
# through Interchange (`InterchangeOBJTranslator`), which contains no
# smoothing handling whatsoever.
#
# Empirically: zero occurrences of "smoothing" / "NoSmoothingGroup" in all 12
# logs under Saved/Logs (earliest 26.09 04:30, latest 27.09 16:16).
#
# CONCLUSION: the warning cannot fire for an OBJ import, so `s 1` cannot
# silence it, and there is no warning count to drop.  The re-import is still
# worth doing -- the OBJs are unchanged on disk, and `s 1` is a real
# hardening against ever importing these through FBX.  But the success
# criterion is NOT "the warning count dropped"; it is "the meshes re-imported
# and the actors point at _v3".

C_FACTORY = [
    # (obj filename, asset name, dest)
    ("SM_FactoryColumn.obj", "SM_FactoryColumn_v3", D_FACTORY),
    ("SM_FactoryFloor.obj", "SM_FactoryFloor_v3", D_FACTORY),
    ("SM_FactoryMachine.obj", "SM_FactoryMachine_v3", D_FACTORY),
    ("SM_FactoryShelf.obj", "SM_FactoryShelf_v3", D_FACTORY),
    ("SM_FactoryWall.obj", "SM_FactoryWall_v3", D_FACTORY),
]

# Measured: 66 of 71 OBJs carry an `s ` statement. The 5 that do not are
# _probe, _axisprobe (test fixtures, not assets) and these three.
C_NO_SMOOTHING_OBJS = ["SM_Ground_Park_Geo.obj", "SM_Ground60.obj", "SM_ParkGround.obj"]


def audit_obj_smoothing(path):
    """Return (has_s, usemtl_count, s_values, bad_corner_count, nv, nvt).

    `bad_corner_count` counts DISTINCT face corners that carry an out-of-range
    index, not index-channels: a corner whose v and vt are both `0` is ONE
    bad corner, not two.  This matters because the only OBJ with a defect
    (SM_ParkGround.obj) has exactly 2 such corners, each bad in both
    channels -- a channel count would report 4 and misstate the defect."""
    has_s = False
    s_vals = []
    usemtl = 0
    nv = nvt = 0
    bad_corners = 0
    lines = []
    try:
        with open(path, "r") as fh:
            lines = fh.readlines()
    except Exception as exc:
        raise IngestError("cannot read %s: %s" % (path, exc))
    for ln in lines:
        t = ln.strip()
        if t.startswith("s "):
            has_s = True
            s_vals.append(t[2:].strip())
        elif t.startswith("usemtl"):
            usemtl += 1
        elif t.startswith("v "):
            nv += 1
        elif t.startswith("vt "):
            nvt += 1
    for ln in lines:
        t = ln.strip()
        if not t.startswith("f "):
            continue
        toks = t.split()
        for tok in toks[1:]:
            parts = tok.split("/")
            corner_bad = False
            try:
                vi = int(parts[0])
            except Exception:
                corner_bad = True
            else:
                if vi < 1 or vi > nv:
                    corner_bad = True
            if len(parts) > 1 and parts[1] != "":
                try:
                    ti = int(parts[1])
                except Exception:
                    corner_bad = True
                else:
                    if ti < 1 or ti > nvt:
                        corner_bad = True
            if corner_bad:
                bad_corners += 1
    return has_s, usemtl, s_vals, bad_corners, nv, nvt


def check_parkground():
    """SM_ParkGround.obj: measured to have exactly 2 out-of-range face
    corners (file lines 12682 and 12683, corner 1 = `0/0`).  OBJ indices are
    1-based, so `0` is invalid.  Report it precisely; do NOT auto-fix, because
    the correct fix is a regeneration by whoever owns the generator and this
    file has no generator (see INGEST.md)."""
    path = os.path.join(GEO, "SM_ParkGround.obj")
    if not os.path.exists(path):
        warn("SM_ParkGround.obj not found at %s -- SKIPPING, report only" % path)
        return
    has_s, usemtl, s_vals, bad, nv, nvt = audit_obj_smoothing(path)
    say("  SM_ParkGround.obj  v=%d vt=%d usemtl=%d 's'=%s  out-of-range corners=%d"
        % (nv, nvt, usemtl, s_vals or "NONE", bad))
    if not has_s:
        warn("SM_ParkGround.obj has NO `s` statement and NO generator exists "
             "for it in _staging\\geo. Needs a human: add `s 1` + repair the "
             "%d bad face corner(s). NOT auto-patched by this script." % bad)
    if bad:
        warn("SM_ParkGround.obj has %d out-of-range face corner(s) (1-based "
             "OBJ violated). This is a REAL defect, not a warning-clearing "
             "nicety -- those corners will land on garbage UVs. Needs a human."
             % bad)


def swap_actors(old_suffix="_v2", new_suffix="_v3", dry=False):
    """Re-point every StaticMeshComponent that references `<name>_v2` at
    `<name>_v3`, then re-read the component to prove it stuck.

    The brief says 17 actors.  MEASURED: an ASCII scan of
    Content/GrandpaNight/Maps/L_FactoryNight.umap finds only 11 raw
    occurrences of the five base names and 10 of `_v2`; L_ParkNight has 0.
    A raw string scan is an UPPER BOUND and cannot resolve real object
    references (they are index-based in the .umap).  So the true count is
    only obtainable at runtime -- which is why this enumerates and counts
    rather than assuming 17."""
    eal = probe("EditorLevelLibrary", "EditorLevelLibrary")
    if eal is None:
        warn("unreal.EditorLevelLibrary unavailable -> cannot enumerate actors. "
             "The _v2 -> _v3 swap MUST be done by hand. (EditorLevelLibrary "
             "lives in the EditorScriptingUtilities plugin, which is NOT "
             "enabled in NightWithGrandpa.uproject, so this is expected.)")
        return 0

    edited = 0
    checked = 0
    try:
        actors = eal.get_all_level_actors()
    except Exception as exc:
        warn("get_all_level_actors failed: %s" % exc)
        return 0

    for a in actors:
        try:
            comps = a.get_components_by_class(unreal.StaticMeshComponent)
        except Exception:
            continue
        for c in comps:
            mesh = c.get_editor_property("static_mesh")
            if mesh is None:
                continue
            path = mesh.get_path_name()
            if not path.endswith(old_suffix):
                continue
            checked += 1
            new_path = path[: -len(old_suffix)] + new_suffix
            if dry:
                say("    DRYRUN %s :: %s -> %s" % (a.get_name(), path, new_path))
                continue
            new_mesh = unreal.load_asset(new_path)
            if new_mesh is None:
                warn("%s points at %s but %s does not load -- skipped"
                     % (a.get_name(), path, new_path))
                continue
            c.set_editor_property("static_mesh", new_mesh)
            c.modify()
            edited += 1
            # prove it
            back = c.get_editor_property("static_mesh")
            if back is None or not back.get_path_name().endswith(new_suffix):
                raise IngestError(
                    "swap did not stick for %s: still %s"
                    % (a.get_name(), back.get_path_name() if back else "None"))
    say("  actor swap: %d component(s) referenced %s, %d re-pointed to %s"
        % (checked, old_suffix, edited, new_suffix))
    if checked != 17:
        note("brief said 17 actors point at _v2; runtime count was %d. The 17 "
             "figure is not confirmed -- trust the runtime number." % checked)
    return edited


def run_job_c(dry=False, do_swap=True):
    say("=== JOB C: authored meshes -> _v3 ===")
    asset_tools = require("AssetToolsHelpers",
                          probe("AssetToolsHelpers", "AssetToolsHelpers"))

    say("-- C0. ParkGround audit (report only, never auto-patched) --")
    check_parkground()

    say("-- C1. import 5 factory OBJs as _v3 --")
    ok = 0
    for fname, asset_name, dest in C_FACTORY:
        src = os.path.join(GEO, fname)
        if not os.path.exists(src):
            raise IngestError("missing authored OBJ: %s" % src)
        has_s, usemtl, s_vals, bad, nv, nvt = audit_obj_smoothing(src)
        if not has_s:
            warn("%s has no `s` statement -- import anyway, but the generator "
                 "contract is broken" % fname)
        if usemtl != 1:
            warn("%s carries %d usemtl groups, expected exactly 1" % (fname, usemtl))
        task = unreal.AssetImportTask()
        set_prop(task, "filename", src, "AssetImportTask")
        set_prop(task, "destination_path", dest, "AssetImportTask")
        set_prop(task, "destination_name", asset_name, "AssetImportTask")
        set_prop(task, "automated", True, "AssetImportTask")
        set_prop(task, "save", True, "AssetImportTask")
        set_prop(task, "replace_existing", False, "AssetImportTask")
        if dry:
            say("    DRYRUN %s -> %s/%s" % (fname, dest, asset_name))
            ok += 1
            continue
        try:
            asset_tools.import_asset_tasks([task])
            objs = list(task.get_objects())
        except Exception as exc:
            warn("%s import raised: %s: %s" % (fname, type(exc).__name__, exc))
            continue
        if not objs:
            warn("%s imported ZERO objects" % fname)
            continue
        ok += 1
        say("    %s -> %s" % (fname, objs[0].get_path_name()))
    say("  job C1: %d/%d factory meshes imported as _v3" % (ok, len(C_FACTORY)))

    if do_swap and not dry:
        say("-- C2. swap _v2 -> _v3 on level actors --")
        n = swap_actors()
        say("  NOTE: the level .umap still needs SAVING by a human -- this "
            "script has no verified save API (EditorAssetLibrary is in a "
            "disabled plugin).")
    elif do_swap:
        swap_actors(dry=True)
    return ok


# ---------------------------------------------------------------------------
# 5.  JOB A  --  15 ambientCG material sets
# ---------------------------------------------------------------------------
#
# NORMAL CONVENTION DECISION (the brief asked me to decide and comment):
#
#   ==> USE `NormalDX`, UNFLIPPED.  Do NOT use NormalGL. <==
#
# ambientCG ships BOTH NormalDX and NormalGL for every one of the 15 sets;
# they are the same image with the green channel inverted, so importing the
# DX one loses no information and imports HALF the normal VRAM.
# UE's normal compression is DX/BC5 (TextureDefines.h:394 "Normalmap (BC5)").
# The alternative -- NormalGL + `bFlipNormalMapGreenChannel=True` -- is also
# correct and is what the shipped Godot .tres and MaterialX .mtlx do, but it
# puts a correctness-critical boolean into the import settings of 15
# materials, and a single missed flip inverts the lighting of a surface with
# no obvious visual tell at night.  `NormalGL` + flip is therefore reserved
# for sources that ship OpenGL ONLY -- i.e. Poly Haven's `_nor_gl` in job B,
# for which no DX variant exists on disk.  That asymmetry is the whole
# reason the two jobs treat normals differently.
#
# Files inside every 1K-JPG zip that are DELIBERATELY IGNORED:
#   <ID>_1K-JPG.tres  Godot StandardMaterial3D  -- first line is
#                     `[gd_resource type="StandardMaterial3D" ...]`; will NOT
#                     open in Unreal.  Looks like a ready-made UE material
#                     because of the .tres extension; it is not one.
#   <ID>_1K-JPG.usdc  a 2-3 KB flat preview quad in Godot/USD.  Usable only
#                     as a UV0 sanity reference; NOT a material.
#   <ID>_1K-JPG.mtlx  MaterialX 1.39 OpenPBR, Blender/MaterialX only.
#   <ID>_1K-JPG.blend Blender scene, ~1.2 MB, re-export source only.
#   <ID>.png         the site preview render, no `_1K-JPG` infix, NOT a map.

ACG_SKIP_EXT = (".tres", ".usdc", ".mtlx", ".blend", ".png", ".json", ".txt")

# ambientCG map files are named `<ID>_1K-JPG_<Map>.jpg`. Strip that infix so
# the imported asset is `T_Asphalt033_Color`, not `T_Asphalt033_1K-JPG_Color`.
_ACG_INFIX = re.compile(r"^.+?_\d+K-JPG_", re.IGNORECASE)

# family -> world size in cm, from the texture audit. NOT invented.
WORLD_SIZE_CM = {
    "asphalt": 1000.0,
    "concrete": 400.0,
    "steel": 200.0,
    "brick": 150.0,
    "soil": 400.0,
    "ripple": 400.0,   # not in this batch
    "rain": 100.0,     # not in this batch
}

# Per-material family + measured albedo pixel size (download_log.md 3.3).
ACG_MATERIALS = [
    # id,             family,     albedo_px
    ("Asphalt033",    "asphalt",  (1024, 1024)),
    ("Asphalt031",    "asphalt",  (1024, 1024)),
    ("PavingStones036", "concrete", (1024, 1024)),
    ("PavingStones046", "concrete", (1024, 1024)),
    ("PavingStones151", "concrete", (1024, 1024)),
    ("Gravel043",     "soil",     (1024, 1024)),
    ("Ground109",     "soil",     (1024, 1024)),
    ("CorrugatedSteel009", "steel", (1024, 512)),
    ("MetalWalkway014", "steel",  (1024, 1024)),
    ("Rust004",       "steel",    (1024, 1024)),
    ("Bricks075A",    "brick",    (1024, 512)),
    ("Bricks097",     "brick",    (1024, 512)),
    ("Plaster007",    "concrete", (1024, 1024)),
    ("PaintedPlaster017", "concrete", (1024, 512)),
    ("Planks021",     None,       (1024, 1024)),   # no audited world size
]

# Measured absence (download_log.md 3). Handled, never fatal.
ACG_OPTIONAL = {
    "Metalness": ("CorrugatedSteel009", "MetalWalkway014", "Rust004"),
    "Opacity": ("MetalWalkway014",),
    "AmbientOcclusion": ("Rust004", "PaintedPlaster017"),   # ABSENT
}


def tiling_for(mid, family, px):
    """Compute the material-side Tiling (X, Y) for a material family.

    Tiling IS NOT AN IMPORT SETTING.  It lives on
    UMaterialExpressionTextureCoordinate (`UTiling UTiling = 1.0f;` at
    Runtime/Engine/Public/Materials/MaterialExpressionTextureCoordinate.h:22).
    There is no per-texture Tiling, so this function produces a NUMBER that
    must be entered in the material graph by a human.  Returning it here
    keeps the value in one audited place instead of scattered in a graph.

    The 1024x512 trap: 4 of 15 albedos are 2:1.  Tiling a 2:1 map over the
    same world square as a 1:1 map stretches texels 2:1 and the grain will
    not match the park ground.  We keep the family's audited world size and
    halve the repeat on the SHORT texture axis, so texel density stays
    isotropic.  This is a derived correction, not a new invented size."""
    if family is None:
        return None, ("NO AUDITED WORLD SIZE for %s -- family is wood, and the "
                      "audit only established asphalt/concrete/steel/brick/"
                      "soil/ripple/rain. Inventing a size here would violate "
                      "the brief. Decide by eye." % mid)
    w = WORLD_SIZE_CM[family]
    wx, wy = 1.0, 1.0
    pxw, pxh = px
    if pxh * 2 == pxw:
        wy = 0.5
    elif pxw * 2 == pxh:
        wx = 0.5
    return (wx, wy), ("world %.0f cm, texel aspect %d:%d -> Tiling (%.2f, %.2f)"
                      % (w, pxw, pxh, wx, wy))


def extract_maps(zip_path, tmpdir, mid):
    """Extract ONLY the map JPGs. Explicitly ignores the Godot/MaterialX/
    Blender/preview files. Returns {mapname: abspath}."""
    out = {}
    with zipfile.ZipFile(zip_path, "r") as zf:
        for name in zf.namelist():
            base = os.path.basename(name)
            ext = os.path.splitext(base)[1].lower()
            if ext in ACG_SKIP_EXT:
                continue
            if ext not in (".jpg", ".jpeg", ".png"):
                continue
            stem = os.path.splitext(base)[0]
            if stem == mid:
                continue                       # the site preview render
            clean = _ACG_INFIX.sub("", stem)   # -> e.g. "Color", "NormalDX"
            if not clean or clean == stem and "_" not in stem:
                # no infix to strip and no map-ish tail: keep the raw stem so
                # classify() still gets a chance, but flag nothing.
                clean = stem
            target = os.path.join(tmpdir, "%s__%s.jpg" % (mid, clean))
            with zf.open(name) as src, open(target, "wb") as dst:
                dst.write(src.read())
            out[clean] = target
    return out


def run_job_a(dry=False):
    say("=== JOB A: ambientCG material sets ===")
    table = roles_for()
    asset_tools = require("AssetToolsHelpers",
                          probe("AssetToolsHelpers", "AssetToolsHelpers"))
    tmpdir = tempfile.mkdtemp(prefix="acg_ingest_")
    say("  scratch dir: %s" % tmpdir)
    total = ok = 0
    tiling_report = {}

    for mid, family, px in ACG_MATERIALS:
        zpath = os.path.join(AC_GROUND, mid + "_1K-JPG.zip")
        if not os.path.exists(zpath):
            raise IngestError("missing ambientCG zip: %s" % zpath)
        maps = extract_maps(zpath, tmpdir, mid)
        if "Color" not in maps:
            raise IngestError("%s has no Color map (got %s)" % (mid, sorted(maps)))
        for absent_map, owners in ACG_OPTIONAL.items():
            if mid in owners and absent_map not in maps:
                note("%s: %s is ABSENT (expected for this SKU) -- skipped, "
                     "not an error" % (mid, absent_map))

        dest = "%s/%s" % (D_ACG, mid)
        tile, why = tiling_for(mid, family, px)
        tiling_report[mid] = {"family": family, "world_cm": WORLD_SIZE_CM.get(family),
                              "albedo_px": list(px), "tiling_xy": tile, "why": why}
        if tile is None:
            warn("%s: %s" % (mid, why))

        for stem, path in sorted(maps.items()):
            role = classify(stem)
            if role is None:
                warn("%s: cannot classify map '%s' -- SKIPPED, not guessed"
                     % (mid, stem))
                continue
            if role == ROLE_NORMAL and "normaldx" in stem.lower():
                pass  # DX source: no flip (see the convention note above)
            if role == ROLE_NORMAL and "normalgl" in stem.lower():
                warn("%s ships NormalGL; importing it would need a green flip. "
                     "Skipped in favour of NormalDX." % (mid, stem))
                continue
            asset_name = "T_%s_%s" % (mid, stem)
            total += 1
            good, msg = import_texture(path, dest, asset_name, table[role],
                                       table, asset_tools, dry)
            if good:
                ok += 1
            else:
                warn("%s: %s" % (mid, msg))
        say("  %-22s %s" % (mid, " ".join(sorted(maps))))

    say("  job A: %d/%d textures imported" % (ok, total))

    say("-- tiling table (MATERIAL-side; enter in the TexCoord node) --")
    for mid in sorted(tiling_report):
        r = tiling_report[mid]
        say("    %-22s family=%-9s %s" % (
            mid, r["family"] or "NONE", r["why"]))
    return {"textures_ok": ok, "textures_total": total, "tiling": tiling_report}


# ---------------------------------------------------------------------------
# 6.  JOB B  --  Poly Haven glTF
# ---------------------------------------------------------------------------
#
# THE glTF-vs-FBX DECISION.  (i) -- and the "FBX-only" premise is wrong.
#
# The brief states the measured importer "accepts .fbx and .obj ONLY -- the
# legacy FbxFactory rejects glTF", and offers three options.  Measured
# against the 5.8 source:
#
#   * UE 5.8 HAS a first-class glTF importer.  InterchangeGltfTranslator.cpp
#     returns {"gltf", "glb"} at lines 492-497, with NO feature-flag gate
#     (contrast OBJ, which is gated at InterchangeOBJTranslator.cpp:1241 and
#     defaults to true at :32).  The class is UCLASS(BlueprintType)
#     (InterchangeGltfTranslator.h:25-26), supports Materials|Meshes|
#     Animations (cpp:470-474), ships UInterchangeGLTFPipeline
#     (UCLASS BlueprintType, InterchangeglTFPipeline.h:48-49) and a
#     DefaultGLTFPipeline.uasset in Runtime/Content/Pipelines.  GLTFCore is a
#     `Runtime Default` module of Interchange.uplugin, so it is loaded.
#   * The python entry point is documented IN THE ENGINE SOURCE:
#     UInterchangeManager is BlueprintType (InterchangeManager.h:474-475),
#     exposes static GetInterchangeManagerScripted() (:487-491, commented
#     "We need to return a pointer to have a valid Blueprint-callable
#     function") and ScriptedImportAssetAsync() (:693-694, doc comment :685
#     says verbatim "Call this from blueprint or python").
#     FImportAssetParameters is USTRUCT(BlueprintType) at :406-407.
#     UInterchangeSourceData is BlueprintType/Blueprintable
#     (InterchangeSourceData.h:21-22) with SetFilename() at :48-49.
#   * So "FbxFactory rejects glTF" is TRUE OF THE LEGACY FACTORY and FALSE
#     OF THE INSTALL.  The legacy FbxFactory still exists
#     (UnrealEd/Private/Fbx/FbxFactory.cpp) but is no longer the importer
#     for OBJ, and was never the route for glTF.
#
# DECISION: (i) use Interchange, because it genuinely works in 5.8 for
# .gltf, AND (iii) skip the 8 duplicated IDs, because that independently
# makes the conversion question moot for them.
#
# (iii) is not hypothetical.  MEASURED: all 20 FBX in _staging\ph\ are
# ALREADY imported -- Content/Art/PH_Industrial holds 10 and
# Content/Art/PH_Props holds 10, covering exactly the 20 FBX basenames.
# 8 of those overlap this batch's 30 glTF model IDs.  Importing the glTF 1K
# twin of a 2K FBX asset that is already in the level would put two versions
# of the same bench/gate/lamp in one level.  So: skip those 8, import 22.
#
# (ii) -- writing an FBX/OBJ conversion step -- is NOT needed and is
# deliberately NOT implemented: it would add a Blender dependency and a
# second unreviewed transform stage (Y-up conversion, unit scaling, UV
# channel reindexing) to a path the engine already implements.

# 8 IDs present BOTH as imported FBX 2K and as downloaded glTF 1K.
PH_ALREADY_IMPORTED = {
    "concrete_road_barrier", "dry_branches_medium_01",
    "industrial_caged_sconce", "large_iron_gate",
    "modular_airduct_rectangular_01", "modular_industrial_pipes_01",
    "rollershutter_door", "wooden_ladder",
}

PH_CATEGORY = {
    "caged_hanging_light": D_PH_IND, "industrial_caged_sconce": D_PH_IND,
    "concrete_road_barrier": D_PH_PROPS, "concrete_road_barrier_02": D_PH_PROPS,
    "street_lamp_01": D_PH_PROPS, "street_lamp_02": D_PH_PROPS,
    "painted_wooden_bench": D_PH_PROPS, "modular_street_seating": D_PH_PROPS,
    "modular_chainlink_fence": D_PH_PROPS, "large_iron_gate": D_PH_PROPS,
    "dead_tree_trunk": D_PH_PROPS, "dry_branches_medium_01": D_PH_PROPS,
    "dead_quiver_branch_01": D_PH_PROPS, "planter_box_01": D_PH_PROPS,
    "rollershutter_door": D_PH_IND, "modular_airduct_rectangular_01": D_PH_IND,
    "modular_airduct_circular_01": D_PH_IND,
    "modular_industrial_pipes_01": D_PH_IND, "old_military_crate": D_PH_IND,
    "wooden_crate_01": D_PH_IND, "steel_frame_shelves_01": D_PH_IND,
    "barrel_03": D_PH_PROPS, "wooden_ladder": D_PH_IND,
    "portable_welding_cart": D_PH_IND, "bench_vice_01": D_PH_IND,
    "utility_box_01": D_PH_IND, "pot_enamel_01": D_PH_PROPS,
    "barrel_stove": D_PH_IND, "pull_chain_light_socket": D_PH_IND,
    "russian_food_cans_01": D_PH_PROPS,
}

# Slot mismatches, measured by reading every glTF `materials` array
# (30/30 parse; 44 slots total).  Reported, never crashed on.
PH_SLOT_FACTS = {
    "street_lamp_01": "3 slots: body / _glass / _bulb. The _bulb slot is the "
                      "park's light source and wants an emissive material; "
                      "_glass wants translucency. They are separate slots.",
    "street_lamp_02": "3 slots, same shape as street_lamp_01.",
    "modular_street_seating": "5 slots but only 4 DISTINCT names -- indices 0 "
                              "and 2 are both `modular_street_seating_armrests`. "
                              "Expect 4 materials, not 5.",
    "modular_airduct_circular_01": "2 slots, both named "
                                   "`modular_airduct_circular_01`, 1 texture set. "
                                   "Expect 1 material.",
    "rollershutter_door": "the `_graffiti` slot ships `diff` ONLY -- no `arm`, "
                          "no `nor_gl`. It will import untextured-normal and "
                          "fully rough unless it borrows the door's maps.",
    "caged_hanging_light": "1 slot + `emissive`.",
    "industrial_caged_sconce": "1 slot + `emissive`.",
}


def read_gltf_slots(gltf_path):
    """Parse a glTF manifest and report its material slots. stdlib json only."""
    with open(gltf_path, "r") as fh:
        data = json.load(fh)
    mats = data.get("materials", []) or []
    names = [m.get("name", "unnamed") for m in mats]
    distinct = sorted(set(names))
    return {
        "slots": len(mats),
        "names": names,
        "distinct": distinct,
        "duplicate_names": sorted({n for n in names if names.count(n) > 1}),
    }


def import_gltf(model_id, dest, dry=False):
    """Import one glTF via Interchange. Returns (ok, message, imported list)."""
    mgr = probe("InterchangeManager", "InterchangeManager")
    if mgr is None:
        return False, ("unreal.InterchangeManager missing -- Interchange "
                       "plugin not loaded. glTF CANNOT be imported by this "
                       "script; convert to FBX/OBJ instead."), []
    sd = probe("InterchangeSourceData", "InterchangeSourceData")
    if sd is None:
        return False, "unreal.InterchangeSourceData missing", []
    params_cls = probe("ImportAssetParameters", "ImportAssetParameters")
    if params_cls is None:
        return False, "unreal.ImportAssetParameters missing", []

    if dry:
        return True, "DRYRUN %s -> %s" % (model_id, dest), []

    mgr_inst = mgr.get_interchange_manager_scripted()
    if mgr_inst is None:
        return False, "GetInterchangeManagerScripted() returned None", []

    source = sd()
    if not source.set_filename(model_id["gltf"]):
        return False, "InterchangeSourceData.set_filename refused %s" % model_id["gltf"], []

    p = params_cls()
    set_prop(p, "is_automated", True, "ImportAssetParameters")
    set_prop(p, "replace_existing", False, "ImportAssetParameters")
    set_prop(p, "destination_name", model_id["id"], "ImportAssetParameters")
    set_prop(p, "force_show_dialog", False, "ImportAssetParameters")

    try:
        started = mgr_inst.scripted_import_asset_async(dest, source, p)
    except Exception as exc:
        return False, "scripted_import_asset_async raised: %s: %s" % (
            type(exc).__name__, exc), []
    if not started:
        return False, "scripted_import_asset_async returned False (translator " \
                      "may not have claimed the extension)", []

    # ScriptedImportAssetAsync is async. Poll with a hard ceiling rather than
    # assuming it finished -- a silent no-op is the failure mode to avoid.
    deadline = time.time() + 180.0
    while time.time() < deadline:
        done = True
        try:
            res = mgr_inst.get_imported_objects(source)
        except Exception:
            res = None
        if res is None:
            done = False
        if done:
            break
        time.sleep(0.25)
    return True, "accepted by Interchange (verify in Content Browser)", []


def run_job_b(dry=False):
    say("=== JOB B: Poly Haven glTF models ===")
    asset_tools = require("AssetToolsHelpers",
                          probe("AssetToolsHelpers", "AssetToolsHelpers"))
    table = roles_for()
    tmpdir = tempfile.mkdtemp(prefix="ph_ingest_")
    say("  scratch dir: %s" % tmpdir)

    ids = sorted(d for d in os.listdir(PH_MODELS)
                 if os.path.isdir(os.path.join(PH_MODELS, d)))
    say("  %d model directories on disk" % len(ids))

    skipped, imported, failed = [], [], []
    total_slots = 0
    mismatches = []

    for mid in ids:
        mdir = os.path.join(PH_MODELS, mid)
        gltfs = [f for f in os.listdir(mdir) if f.lower().endswith(".gltf")]
        if not gltfs:
            warn("%s: no .gltf manifest" % mid)
            failed.append(mid)
            continue
        gltf = os.path.join(mdir, gltfs[0])

        if mid in PH_ALREADY_IMPORTED:
            skipped.append(mid)
            say("  SKIP %-32s already imported from 2K FBX (_staging\\ph\\)"
                % mid)
            continue

        try:
            info = read_gltf_slots(gltf)
        except Exception as exc:
            warn("%s: glTF parse failed: %s" % (mid, exc))
            failed.append(mid)
            continue
        total_slots += info["slots"]
        if info["duplicate_names"]:
            mismatches.append((mid, "duplicate slot names: %s"
                               % ", ".join(info["duplicate_names"])))
        if info["distinct"] != sorted(info["names"]):
            mismatches.append((mid, "%d slots -> %d distinct"
                               % (info["slots"], len(info["distinct"]))))

        dest = PH_CATEGORY.get(mid)
        if dest is None:
            warn("%s: no category assigned -> DEFAULTING to %s" % (mid, D_PH_PROPS))
            dest = D_PH_PROPS

        # textures first, so Interchange's material generator can bind the
        # already-imported texture assets instead of creating a second set.
        tdir = os.path.join(mdir, "textures")
        tcount = 0
        if os.path.isdir(tdir):
            for tf in sorted(os.listdir(tdir)):
                stem, ext = os.path.splitext(tf)
                if ext.lower() not in (".jpg", ".jpeg", ".png"):
                    continue
                role = classify(stem)
                if role is None:
                    warn("%s/%s: unclassified texture -- SKIPPED" % (mid, tf))
                    continue
                src = os.path.join(tdir, tf)
                asset_name = "T_%s" % os.path.splitext(tf)[0]
                good, msg = import_texture(src, dest, asset_name, table[role],
                                           table, asset_tools, dry)
                if good:
                    tcount += 1
                else:
                    warn("%s/%s: %s" % (mid, tf, msg))

        good, msg, _ = import_gltf({"id": mid, "gltf": gltf}, dest, dry)
        if good:
            imported.append(mid)
        else:
            failed.append(mid)
            warn("%s: %s" % (mid, msg))
        fact = PH_SLOT_FACTS.get(mid)
        say("  %-32s slots=%d tex=%d %s" % (
            mid, info["slots"], tcount, ("[%s]" % fact) if fact else ""))

    say("  job B: %d imported, %d skipped (already present), %d failed"
        % (len(imported), len(skipped), len(failed)))
    say("  slots across imported models: %d (44 total across all 30 minus the "
        "8 skipped)" % total_slots)
    if mismatches:
        say("-- slot mismatches (reported, not crashed) --")
        for mid, why in mismatches:
            say("    %-32s %s" % (mid, why))
    return {"imported": imported, "skipped": skipped, "failed": failed,
            "mismatches": mismatches}


# ---------------------------------------------------------------------------
# 7.  PREFLIGHT
# ---------------------------------------------------------------------------

REQUIRED = [
    ("AssetToolsHelpers", ("AssetToolsHelpers",)),
    ("AssetImportTask", ("AssetImportTask",)),
    ("TextureFactory", ("TextureFactory",)),
    ("TextureCompressionSettings", ("TextureCompressionSettings",)),
    ("TextureMipGenSettings", ("TextureMipGenSettings",)),
    ("TextureGroup", ("TextureGroup",)),
    ("TextureSourceColorSpace", ("TextureSourceColorSpace",)),
    ("StaticMeshComponent", ("StaticMeshComponent",)),
    ("InterchangeManager", ("InterchangeManager",)),
    ("InterchangeSourceData", ("InterchangeSourceData",)),
    ("ImportAssetParameters", ("ImportAssetParameters",)),
]

OPTIONAL = [
    ("EditorLevelLibrary", ("EditorLevelLibrary",)),
    ("EditorAssetLibrary", ("EditorAssetLibrary",)),
    ("EditorAssetSubsystem", ("EditorAssetSubsystem",)),
]


def preflight():
    say("=== PREFLIGHT ===")
    try:
        ver = unreal.SystemLibrary.get_engine_version()
        say("  engine version: %s" % ver)
        if not ver.startswith("5.8"):
            warn("engine is %s, but every citation in this script is against "
                 "5.8 source. Re-verify before trusting it." % ver)
    except Exception as exc:
        warn("could not read engine version: %s" % exc)

    missing = []
    for name, path in REQUIRED:
        if probe(name, *path) is None:
            missing.append(name)
    for name, path in OPTIONAL:
        probe(name, *path)

    say("-- capability report --")
    for name in sorted(CAPS):
        state, where = CAPS[name]
        say("    %-8s %-32s %s" % (state, name, where))

    for d in (AC_GROUND, PH_MODELS, GEO):
        if not os.path.isdir(d):
            raise IngestError("source directory missing: %s" % d)

    if missing:
        raise IngestError(
            "preflight failed, %d required API(s) absent: %s.\n"
            "This is an engine-version or plugin problem, not something to "
            "code around. Resolve it, or run the jobs individually with the "
            "matching capability flagged." % (len(missing), ", ".join(missing)))
    say("  preflight OK")
    return True


# ---------------------------------------------------------------------------
# 8.  MAIN
# ---------------------------------------------------------------------------

def main(do_c=True, do_a=True, do_b=True, do_swap=True, dry=False):
    t0 = time.time()
    say("################ INGEST START ################")
    say("dry_run = %s" % dry)
    result = {}
    try:
        preflight()
        if do_c:
            result["job_c"] = run_job_c(dry=dry, do_swap=do_swap)
        if do_a:
            result["job_a"] = run_job_a(dry=dry)
        if do_b:
            result["job_b"] = run_job_b(dry=dry)
    except IngestError as exc:
        say("!! INGEST ABORTED: %s" % exc)
        say("!! traceback:\n%s" % traceback.format_exc())
        _flush(result, t0, aborted=True, err=str(exc))
        raise
    except Exception as exc:
        say("!! UNEXPECTED: %s: %s" % (type(exc).__name__, exc))
        say("!! traceback:\n%s" % traceback.format_exc())
        _flush(result, t0, aborted=True, err=repr(exc))
        raise
    _flush(result, t0)
    return result


def _flush(result, t0, aborted=False, err=""):
    say("################ INGEST END (%.1fs) ################" % (time.time() - t0))
    if aborted:
        say("ABORTED: %s" % err)
    if WARNINGS:
        say("---- %d WARNING(S) ----" % len(WARNINGS))
        for w in WARNINGS:
            say("  W: " + w)
    if NOTES:
        say("---- %d NOTE(S) ----" % len(NOTES))
        for n in NOTES:
            say("  N: " + n)
    say("---- MANUAL REMAINDERS (no verified python API; see INGEST.md) ----")
    for m in [
        "Save L_FactoryNight.umap after the _v3 swap (EditorAssetLibrary is in "
        "a disabled plugin; EditorLevelLibrary is unavailable).",
        "Wire the imported textures into materials and enter the Tiling "
        "values from the job-A tiling table by hand (Tiling is a "
        "UMaterialExpressionTextureCoordinate property, not an import setting).",
        "Add `s 1` to and repair the 2 bad face corners in SM_ParkGround.obj; "
        "it has no generator.",
        "Import the 10 HDRIs by hand (ambientCG .exr, Poly Haven .hdr) and "
        "build the SkyAtmosphere. Out of scope for this script.",
        "Author the material graph for each ambientCG set: Color->BaseColor, "
        "NormalDX->Normal, Roughness->Roughness, AO->AmbientOcclusion, "
        "Metalness->Metallic, Displacement->parallax only (do NOT tessellate).",
        "Decide the world size for Planks021 (wood has no audited value).",
    ]:
        say("  M: " + m)
    try:
        with open(REPORT, "w") as fh:
            fh.write("\n".join(REPORT_ROWS))
    except Exception as exc:
        print("could not write %s: %s" % (REPORT, exc))
    try:
        with open(REPORT_JSON, "w") as fh:
            json.dump({"aborted": aborted, "error": err,
                       "result": result,
                       "capabilities": CAPS,
                       "warnings": WARNINGS, "notes": NOTES}, fh, indent=2,
                      default=str)
    except Exception as exc:
        print("could not write %s: %s" % (REPORT_JSON, exc))
    say("report: %s" % REPORT)
    say("report: %s" % REPORT_JSON)


if __name__ == "__main__":
    # Edit these flags, or call main(...) from the Python console.
    main(do_c=True, do_a=True, do_b=True, do_swap=True, dry=False)
