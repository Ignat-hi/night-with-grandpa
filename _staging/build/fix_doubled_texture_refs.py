# -*- coding: utf-8 -*-
r"""
fix_doubled_texture_refs.py  --  audit and repair the doubled `T_T_*` names in /Game/Art/LevelMats.

=============================================================================
READ THIS BEFORE BELIEVING THE BRIEF THIS SCRIPT WAS BUILT FROM
=============================================================================
The brief said:

    "13 of the 18 materials under Content/Art/LevelMats/ sample a texture that
     DOES NOT EXIST, because the name is a doubled prefix.  Re-point it at the
     correct existing asset."

THAT IS FALSE, and this script exists partly to prove it rather than to assert it.
Measured against the live editor (MCP `MaterialTools.get_expressions` +
`ObjectTools.get_properties`, all 18 materials, 2026-09-29):

    * `NULL_TEX = 0` for every one of the 18 materials.  NOT ONE
      `UMaterialExpressionTextureSample*` has a null `Texture` property.
    * EVERY sample already references a real, existing asset, e.g.
      `/Game/Art/LevelMats/T/Rust004/T_Rust004_Color.T_Rust004_Color`.
    * The `T_T_*` literal lives in `parameterName` -- the MATERIAL PARAMETER name
      -- not in the texture reference.
    * The nodes carrying those names are ORPHANS: a forward graph walk from
      `MP_BaseColor` reaches 11 nodes in M_Tower_Metal and 13 in M_Home_Wood, and
      the only texture sample in either reachable set is `S0` (`parameterName` =
      `Albedo`), pointing at the correct texture.  The `T_T_*` samples are not
      reachable from any material output.

So the "re-point the Texture property" repair has NOTHING to re-point.  Running it
would be a no-op that reported success.

WHAT THE DEFECT ACTUALLY IS
    ingest_level_materials.py's `Mat.sample()` does:

        setp(n, "parameter_name", name or ("T_%s" % tex.get_name()), ...)

    When `name` is empty it falls back to `"T_" + texture.get_name()`.  The
    texture is ALREADY named `T_Rust004_Color`, so the fallback yields
    `T_T_Rust004_Color`.  That is the doubled prefix -- and it is a cosmetic
    PARAMETER-NAME defect on nodes that a second build left behind, not a broken
    texture reference.  It cannot put a checkerboard on screen.

THE ORPHANS COME FROM A DOUBLE BUILD
    `stage3_materials` calls `new_material(r["name"], ...)` on every run.  When the
    asset already exists that returns the EXISTING material, and the graph is
    rebuilt on top of itself.  Hence 8 texture samples in a 4-map PBR graph, and
    pairs of duplicate parameter names (`S0`+`S2` both `Albedo`, `S10`+`S11` both
    `Metalness`, `S7`+`S9` both `Roughness`).  In a material the FIRST node to
    claim a parameter name wins and later duplicates are inert.

THE CHECKERBOARD IS NOT EXPLAINED BY THIS
    Six of the thirteen also carry an orphan sample on
    `/Engine/EngineResources/DefaultTexture` -- the engine's grey grid -- with
    `parameterName` = `Param`/`Param_1` and `group` = `None`:
    M_Tower_Metal S9, M_Home_Walls S8, M_Home_Ceiling S8, M_Home_Metal S9,
    M_Home_Metal_Painted S9, M_Home_Metal_Brass S9.  All are unreachable from
    MP_BaseColor, so they do not currently draw -- but they are the first thing to
    check if a grid ever does appear, because the real fix for an orphan is
    `MaterialTools.delete_unused_expressions`, NOT a rename.

WHAT THIS SCRIPT THEREFORE DOES
    AUDIT   (always)  classify every sample as OK / NULL / ORPHAN-MALFORMED-NAME
                     and every referenced texture path as RESOLVES / DANGLING.
    REPAIR  (REAL, null textures only)  re-point a genuinely null sample at the
                     correct existing asset, resolved from the live asset
                     registry.  On the current project this branch repairs nothing
                     and says so.
    RENAME  (REAL, only when FIX_ORPHAN_NAMES is True -- it is False)  rewrite a
                     malformed orphan `parameterName`.  OFF BY DEFAULT ON PURPOSE:
                     renaming `T_T_Rust004_Color` to `Albedo` would create a
                     SECOND `Albedo` parameter in a material that already has one,
                     which is a new defect, not a removed one.  The correct
                     treatment of an orphan is deletion, which is destructive and
                     is not this script's call to make.

    A material whose only "problem" is an orphan parameter name is reported
    CLEAN-BUT-ORPHANED and is NOT counted as a failure.  Counting it as one would
    have manufactured the 13 -> 0 headline the brief expected.

=============================================================================

CONVENTIONS, inherited from ingest_level_materials.py
    * `MODE` constant at the top.  UE's `-ExecutePythonScript=` forwards NEITHER
      argv NOR environment variables to the script, so the constant is the only
      reliable selector.  `--dry-run` / `--real` still work when run standalone.
    * DRY imports no `unreal` and writes NOTHING.
    * `probe()` / `need()` report capability with the engine symbol that is
      missing, and `need()` fails loudly rather than guessing.
    * `say()` goes to stdout, which UE mirrors into
      Saved\Logs\NightWithGrandpa.log under `LogPython`.
    * Results land in a ledger (text + JSON) under _staging/build/.
    * Non-zero exit on any failure.
    * Idempotent: a second run over already-correct materials is a no-op.

WRITES (REAL only)
    The 18 material packages under Content/Art/LevelMats/ and nothing else.  No
    level is opened, no C++ is touched, no UBT is run, no texture is imported,
    deleted or moved.  Nothing under ingest_level_materials.py is modified.

STANDALONE DRY RUN
    E:\GNight\.tools\mp-venv\Scripts\python.exe fix_doubled_texture_refs.py
    (or plain `python`, stdlib only)

IN-EDITOR REAL RUN
    UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject \
        -ExecutePythonScript=E:/GNight/_staging/build/fix_doubled_texture_refs.py
    with MODE = "REAL" in this file.

    NOTE: a live UnrealEditor.exe holds the Live Coding mutex.  Launching a SECOND
    editor process on the same project while one is open will not compile and risks
    two processes writing the same .uasset.  The safe in-process route is the
    editor's own MCP bridge (MaterialTools / ObjectTools / AssetTools), which edits
    the already-loaded material in the already-running editor.  See
    Research/eyes_gate_materials_2026-09-29.md.
"""

import argparse
import json
import os
import re
import sys
import time
import traceback

for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ============================================================================================
# MODE  --  "DRY" (default, safe) or "REAL".  Flip this one word.
# ============================================================================================
MODE = "DRY"

# Rename malformed ORPHAN parameter names?  See the module docstring.  False because
# renaming collides with the live parameter of the same role, and because deletion --
# the actually-correct treatment -- is destructive and is a human's call.
FIX_ORPHAN_NAMES = False

# ============================================================================================
# PATHS
# ============================================================================================

STAGING = r"E:\GNight\_staging"
LEVELMATS = os.path.join(STAGING, "..", "Content", "Art", "LevelMats")
LEVELMATS = os.path.normpath(LEVELMATS)
TEX_SUBDIR = "T"

D_ROOT = "/Game/Art/LevelMats"
D_TEX = D_ROOT + "/T"

LEDGER_TXT = os.path.join(STAGING, "build", "fix_doubled_texture_refs_ledger.txt")
LEDGER_JSON = os.path.join(STAGING, "build", "fix_doubled_texture_refs_ledger.json")

PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"

# The role a sample's `parameterName` plays -> the ambientCG map suffix the generator
# imports.  Taken from ingest_level_materials.py `build_pbr`, which names its five
# samples exactly this way.  Used only to RESOLVE a null texture; a malformed name is
# normalised by stripping doubled prefixes, never by guessing a role.
ROLE_TO_MAP = {
    "Albedo": "Color",
    "Normal": "NormalDX",
    "Roughness": "Roughness",
    "Metalness": "Metalness",
    "AO": "AmbientOcclusion",
}

# A real imported map is `T_<Set>_<Map>`.  <Set> is alphanumeric and never starts with
# T_ followed by another T_<word>; the doubled form is `T_T_<Set>_<Map>`.
TEX_NAME_RE = re.compile(r"^T_([A-Za-z0-9]+)_([A-Za-z0-9]+)$")
DOUBLED_RE = re.compile(r"^T_(T_[A-Za-z0-9]+_[A-Za-z0-9]+)$")

PRINTABLE_RE = re.compile(rb"[ -~]{4,}")

# ============================================================================================
# LEDGER
# ============================================================================================

ROWS, WARNS, NOTES, FAILS = [], [], [], []
RESULT = {
    "mode": None,
    "started": None,
    "textures_indexed": [],
    "materials": [],
    "null_textures_repaired": 0,
    "orphan_names_found": [],
    "orphan_names_renamed": 0,
    "dangling_paths": [],
    "warnings": [],
    "notes": [],
    "failures": [],
}
CAPS = {}
U = None


def say(msg=""):
    ROWS.append(str(msg))
    print(str(msg))


def warn(msg):
    WARNS.append(str(msg))
    RESULT["warnings"].append(str(msg))
    say("  WARN  " + str(msg))


def note(msg):
    NOTES.append(str(msg))
    RESULT["notes"].append(str(msg))
    say("  NOTE  " + str(msg))


def fail(msg):
    FAILS.append(str(msg))
    RESULT["failures"].append(str(msg))
    say("  FAIL  " + str(msg))


def is_fault_injected(tag):
    """GN_FIX_FAULT=<tag> forces a failure so the non-zero exit path can be proven."""
    return (os.environ.get("GN_FIX_FAULT") or "").strip() == tag


# ============================================================================================
# PURE HELPERS  --  no `unreal`, shared by DRY and REAL so the two cannot disagree
# ============================================================================================

def parse_tex_name(name):
    """'T_Rust004_Color' -> ('Rust004', 'Color').  Returns None if it is not that shape."""
    m = TEX_NAME_RE.match(name or "")
    if not m:
        return None
    return m.group(1), m.group(2)


def undouble(name):
    """'T_T_Rust004_Color' -> 'T_Rust004_Color'.  Idempotent, and a no-op on a good name."""
    if not name:
        return name
    m = DOUBLED_RE.match(name)
    return m.group(1) if m else name


def is_malformed_param_name(name):
    """True for a `T_T_*` parameter name.  A good name can never look like this."""
    return bool(DOUBLED_RE.match(name or ""))


def set_token_from_path(path):
    """'/Game/Art/LevelMats/T/Rust004/T_Rust004_Color.Foo' -> 'Rust004'.  None if unknown."""
    parts = [p for p in (path or "").split("/") if p]
    for p in parts:
        parsed = parse_tex_name(p.split(".")[0])
        if parsed:
            return parsed[0]
    return None


def index_textures_from_disk():
    """Every real texture under LevelMats/T, as {asset_name: '/Game/.../T/<Set>/<Asset>'}.

    Enumerated from the FILESYSTEM, never from a hardcoded list, so a new import is
    picked up with no edit here.  DRY and REAL share this so they cannot drift.
    """
    out = {}
    tdir = os.path.join(LEVELMATS, TEX_SUBDIR)
    if not os.path.isdir(tdir):
        return out
    for setname in sorted(os.listdir(tdir)):
        sdir = os.path.join(tdir, setname)
        if not os.path.isdir(sdir):
            continue
        for fn in sorted(os.listdir(sdir)):
            if not fn.lower().endswith(".uasset"):
                continue
            asset = os.path.splitext(fn)[0]
            if parse_tex_name(asset):
                out[asset] = "%s/%s/%s" % (D_TEX, setname, asset)
    return out


def resolve_target(tex_index, set_token, map_suffix):
    """'/Game/.../T/<Set>/T_<Set>_<Map>' if that asset really exists, else None.

    Returns None rather than a guess when there is no candidate or more than one, so a
    wrong texture can never be written by accident.
    """
    if not set_token or not map_suffix:
        return None
    exact = "%s/%s/T_%s_%s" % (D_TEX, set_token, set_token, map_suffix)
    if exact in tex_index.values():
        return exact
    matches = sorted(v for k, v in tex_index.items()
                     if k == "T_%s_%s" % (set_token, map_suffix))
    return matches[0] if len(matches) == 1 else None


def map_for_param_name(param_name):
    """Role -> map suffix, accepting a clean or a doubled parameter name."""
    p = (param_name or "").strip()
    if p in ROLE_TO_MAP:
        return ROLE_TO_MAP[p]
    p = undouble(p)
    if p in ROLE_TO_MAP:
        return ROLE_TO_MAP[p]
    parsed = parse_tex_name(p)
    return parsed[1] if parsed else None


def strings_in_package(path):
    """Every printable run of >=4 chars in a .uasset.  Stdlib only -- no UE, no unpak."""
    try:
        with open(path, "rb") as fh:
            blob = fh.read()
    except OSError as exc:
        return set(), str(exc)
    found = set()
    for m in PRINTABLE_RE.finditer(blob):
        try:
            found.add(m.group(0).decode("ascii"))
        except Exception:
            continue
    return found, None


# ============================================================================================
# CAPABILITY PROBING
# ============================================================================================

def require_editor():
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "fix_doubled_texture_refs.py needs the `unreal` module for the REAL branch.\n"
            "  * REAL runs INSIDE the editor:\n"
            "        UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject `\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/fix_doubled_texture_refs.py\n"
            "    with MODE = \"REAL\" in this file.  A live editor holds the Live Coding\n"
            "    mutex, so a second process will not compile; prefer the in-process MCP\n"
            "    bridge when one is already running.\n"
            "  * DRY needs nothing and writes nothing:\n"
            "        %s E:\\GNight\\_staging\\build\\fix_doubled_texture_refs.py\n"
            "  NOTHING HAS BEEN WRITTEN." % PY_STANDALONE)
    U = _u
    return U


def probe(name, *dotted):
    """hasattr-probe a chain of `unreal` attributes.  Records OK/MISSING, never raises."""
    obj = U
    walked = []
    for part in dotted:
        walked.append(part)
        if not hasattr(obj, part):
            CAPS[name] = ("MISSING", "unreal." + ".".join(walked))
            return None
        obj = getattr(obj, part)
    CAPS[name] = ("OK", "unreal." + ".".join(walked))
    return obj


class RepairError(RuntimeError):
    pass


def need(name, obj):
    if obj is None:
        raise RepairError("required API missing: %s -- see the CAPABILITY REPORT.  Do not work "
                          "around this by guessing; the engine surface changed." % name)
    return obj


# ============================================================================================
# REAL BRANCH
# ============================================================================================

def real_audit_and_repair():
    U = require_editor()
    need("EditorAssetLibrary", probe("EditorAssetLibrary", "EditorAssetLibrary"))
    need("AssetRegistryHelpers", probe("AssetRegistryHelpers", "AssetRegistryHelpers"))
    need("MaterialEditingLibrary",
         probe("MaterialEditingLibrary", "MaterialEditingLibrary"))

    lib = U.EditorAssetLibrary
    ar = U.AssetRegistryHelpers.get_asset_registry()

    assets = ar.get_assets_by_path(D_ROOT, recursive=True)
    material_paths = []
    for a in assets:
        try:
            cls = a.asset_class_path.asset_name
        except Exception:
            cls = ""
        if cls == "Material":
            material_paths.append(str(a.package_name))
    material_paths = sorted(set(material_paths))

    if not material_paths:
        fail("no UMaterial found under %s -- the asset registry returned nothing" % D_ROOT)
        return

    tex_index = {}
    for a in ar.get_assets_by_path(D_TEX, recursive=True):
        asset = a.asset_name
        tex_index[asset] = "%s/%s" % (a.package_name, asset)
    RESULT["textures_indexed"] = sorted(tex_index)
    say("  %d UMaterial under %s, %d texture under %s"
        % (len(material_paths), D_ROOT, len(tex_index), D_TEX))

    save = need("EditorAssetLibrary.save_asset", getattr(lib, "save_asset", None))
    recompile = need("MaterialEditingLibrary.recompile_material",
                     getattr(U.MaterialEditingLibrary, "recompile_material", None))

    repaired, renamed, dirty = 0, 0, []

    for mpath in material_paths:
        m = lib.load_asset(mpath)
        if m is None:
            fail("%s: load_asset returned None" % mpath)
            continue
        name = mpath.rsplit("/", 1)[-1]
        exprs = U.MaterialEditingLibrary.get_material_expressions(m)
        if not exprs:
            RESULT["materials"].append({"path": mpath, "samples": 0, "verdict": "NO-EXPRESSIONS"})
            continue

        samples = [e for e in exprs
                   if "TextureSample" in e.get_class().get_name()]
        rows, nulls, orphans = [], 0, 0
        set_tokens = set()
        for e in samples:
            tex = e.get_editor_property("texture")
            try:
                pn = e.get_editor_property("parameter_name")
            except Exception:
                pn = ""
            try:
                grp = e.get_editor_property("group")
            except Exception:
                grp = ""
            tpath = tex.get_path_name() if tex is not None else None
            if tpath:
                tok = set_token_from_path(tpath)
                if tok:
                    set_tokens.add(tok)
            state = "OK"
            if tpath is None:
                state = "NULL"
                nulls += 1
            elif is_malformed_param_name(pn):
                state = "ORPHAN-NAME"
                orphans += 1
                RESULT["orphan_names_found"].append(
                    {"material": mpath, "expr": e.get_name(), "parameterName": pn,
                     "texture": tpath, "group": grp})
            rows.append((e.get_name(), pn, grp, tpath, state))

        say("  %-26s samples=%-3d null=%-2d orphan-names=%-2d sets=%s"
            % (name, len(samples), nulls, orphans, ",".join(sorted(set_tokens)) or "-"))

        # -- repair ONLY genuinely null textures ------------------------------------------
        for e in samples:
            if e.get_editor_property("texture") is not None:
                continue
            try:
                pn = e.get_editor_property("parameter_name")
            except Exception:
                pn = ""
            map_suffix = map_for_param_name(pn)
            set_token = sorted(set_tokens)[0] if len(set_tokens) == 1 else None
            if len(set_tokens) != 1:
                fail("%s / %s: cannot infer the texture set (candidates=%s); refusing to guess"
                     % (name, e.get_name(), sorted(set_tokens)))
                continue
            target = resolve_target(tex_index, set_token, map_suffix)
            if target is None:
                fail("%s / %s: no existing asset for set=%s map=%s; NOT guessing"
                     % (name, e.get_name(), set_token, map_suffix))
                continue
            tex_obj = lib.load_asset(target)
            if tex_obj is None:
                fail("%s / %s: target %s would not load" % (name, e.get_name(), target))
                continue
            e.set_editor_property("texture", tex_obj)
            say("        REPAIRED null -> %s   (was parameterName=%r)" % (target, pn))
            repaired += 1

        # -- optional, OFF by default ------------------------------------------------------
        if FIX_ORPHAN_NAMES:
            for e in samples:
                try:
                    pn = e.get_editor_property("parameter_name")
                except Exception:
                    continue
                if not is_malformed_param_name(pn):
                    continue
                if e.get_editor_property("texture") is None:
                    continue
                new = undouble(pn)
                if new in [x.get_editor_property("parameter_name") for x in samples]:
                    fail("%s / %s: renaming to %r would collide with an existing parameter; "
                         "the correct treatment is delete_unused_expressions, not a rename"
                         % (name, e.get_name(), new))
                    continue
                e.set_editor_property("parameter_name", new)
                say("        RENAMED orphan parameterName %r -> %r" % (pn, new))
                renamed += 1

        if nulls:
            dirty.append(mpath)
        verdict = "CLEAN" if not nulls else "REPAIRED"
        if orphans:
            verdict += "-BUT-ORPHANED"
        RESULT["materials"].append({"path": mpath, "samples": len(samples), "null": nulls,
                                    "orphan_names": orphans, "sets": sorted(set_tokens),
                                    "verdict": verdict, "rows": rows})

    for mpath in dirty:
        recompile(lib.load_asset(mpath))
        if not save_asset_quiet(lib, mpath):
            fail("%s: save_asset returned False" % mpath)

    RESULT["null_textures_repaired"] = repaired
    RESULT["orphan_names_renamed"] = renamed
    say("")
    say("  null textures repaired : %d" % repaired)
    say("  orphan names renamed   : %d  (FIX_ORPHAN_NAMES=%s)" % (renamed, FIX_ORPHAN_NAMES))
    say("  orphan names present  : %d  (reachable from no material output -- see docstring)"
        % len(RESULT["orphan_names_found"]))
    if repaired == 0:
        note("0 null textures found.  On the current project the 'sample a texture that does "
             "not exist' premise is FALSE: every sample already references a real asset and "
             "the T_T_* strings are orphan PARAMETER NAMES.  Nothing was changed.")


def save_asset_quiet(lib, path):
    try:
        return bool(lib.save_asset(path, only_if_is_dirty=False))
    except Exception as exc:
        fail("%s: save_asset raised %s: %s" % (path, type(exc).__name__, exc))
        return False


# ============================================================================================
# DRY BRANCH  --  stdlib only, reads the .uasset bytes, writes nothing
# ============================================================================================

def dry_audit():
    say("")
    say("=" * 78)
    say("DRY AUDIT  --  reads Content/Art/LevelMats/**.uasset bytes.  No `unreal`, no writes.")
    say("=" * 78)

    if not os.path.isdir(LEVELMATS):
        fail("no such directory: %s" % LEVELMATS)
        return
    if is_fault_injected("missing-dir"):
        fail("INJECTED FAULT (GN_FIX_FAULT=missing-dir): pretending %s is absent" % LEVELMATS)
        return

    tex_index = index_textures_from_disk()
    RESULT["textures_indexed"] = sorted(tex_index)
    say("")
    say("  REAL TEXTURE ASSETS ON DISK  --  %d" % len(tex_index))
    for asset in sorted(tex_index):
        say("    %-38s %s" % (asset, tex_index[asset].replace(D_ROOT, "<root>")))
    by_set = {}
    for asset, path in tex_index.items():
        by_set.setdefault(parse_tex_name(asset)[0], []).append(parse_tex_name(asset)[1])
    say("")
    say("  %-22s %s" % ("SET", "MAPS"))
    for s in sorted(by_set):
        say("  %-22s %s" % (s, ", ".join(sorted(by_set[s]))))

    mat_dir = LEVELMATS
    mats = sorted(f for f in os.listdir(mat_dir)
                  if f.lower().endswith(".uasset") and f.startswith("M_"))
    if not mats:
        fail("no M_*.uasset found in %s" % mat_dir)
        return
    if is_fault_injected("no-materials"):
        fail("INJECTED FAULT (GN_FIX_FAULT=no-materials): pretending the material list is empty")
        return

    say("")
    say("=" * 78)
    say("MATERIAL AUDIT")
    say("=" * 78)
    say("  %-30s %7s %7s %7s" % ("MATERIAL", "T_T_", "DANGLING", "TX-PATHS"))
    say("  " + "-" * 56)

    n_bad = 0
    for fn in mats:
        full = os.path.join(mat_dir, fn)
        found, err = strings_in_package(full)
        if err:
            fail("%s: %s" % (fn, err))
            continue
        name = os.path.splitext(fn)[0]

        # (a) every /Game texture path the package names must exist on disk
        referenced, dangling = set(), []
        for s in found:
            for hit in re.findall(r"/Game/Art/LevelMats/T/[A-Za-z0-9_/]+", s):
                hit = hit.rstrip(".")
                referenced.add(hit)
        for ref in sorted(referenced):
            if ref not in tex_index.values():
                dangling.append(ref)
                RESULT["dangling_paths"].append({"material": name, "path": ref})

        # (b) the doubled-prefix literal, classified by WHERE it appears
        doubled = set()
        for s in found:
            for hit in re.findall(r"\bT_T_[A-Za-z0-9]+_[A-Za-z0-9]+\b", s):
                doubled.add(hit)
        for d in sorted(doubled):
            parsed = parse_tex_name(undouble(d))
            exists = bool(parsed and ("T_%s_%s" % parsed) in tex_index)
            RESULT["orphan_names_found"].append(
                {"material": name, "literal": d,
                 "undoubled": undouble(d),
                 "target_exists": exists,
                 "kind": "PARAMETER_NAME" if exists else "UNCLASSIFIED"})
            if not exists:
                n_bad += 1
                fail("%s: literal %s does not even undouble to a real asset" % (name, d))

        bad = bool(dangling)
        n_bad += len(dangling)
        say("  %-30s %7d %7d %7d %s"
            % (name, len(doubled), len(dangling), len(referenced),
               "<-- DANGLING" if bad else "ok"))

    say("")
    say("=" * 78)
    say("VERDICT")
    say("=" * 78)
    say("  materials audited                                   : %d" % len(mats))
    say("  texture paths referenced that DO NOT exist on disk  : %d" % len(RESULT["dangling_paths"]))
    say("  `T_T_*` literals found in package bytes             : %d"
        % len(RESULT["orphan_names_found"]))
    say("")
    if not RESULT["dangling_paths"]:
        say("  FINDING: ZERO dangling texture references.  The premise that these materials")
        say("  'sample a texture that does not exist' is NOT supported by the bytes on disk.")
        say("  Every /Game texture path named by a material resolves to a real asset.")
    else:
        say("  FINDING: %d dangling texture reference(s) listed above -- these ARE repairable"
            % len(RESULT["dangling_paths"]))
    if RESULT["orphan_names_found"]:
        say("")
        say("  The `T_T_*` literals are PARAMETER NAMES, not texture paths:")
        for row in RESULT["orphan_names_found"][:40]:
            say("    %-28s %-34s -> %-30s target_exists=%s"
                % (row["material"], row["literal"], row["undoubled"], row["target_exists"]))
        if len(RESULT["orphan_names_found"]) > 40:
            say("    ... %d more in the ledger" % (len(RESULT["orphan_names_found"]) - 40))
        say("")
        say("  Consequence: a real repair would fix the parameter name, NOT the Texture")
        say("  property -- and renaming collides with the live parameter of the same role.")
        say("  See the module docstring.  DRY changed nothing.")


# ============================================================================================
# LEDGER + MAIN
# ============================================================================================

def dump_ledger():
    RESULT["warnings_count"] = len(WARNS)
    RESULT["failures_count"] = len(FAILS)
    try:
        with open(LEDGER_TXT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(ROWS) + "\n")
    except Exception as exc:
        warn("could not write ledger txt: %s" % exc)
    try:
        with open(LEDGER_JSON, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=2, ensure_ascii=False)
    except Exception as exc:
        warn("could not write ledger json: %s" % exc)


def main(argv):
    global MODE
    RESULT["started"] = time.strftime("%Y-%m-%d %H:%M:%S")

    ap = argparse.ArgumentParser(
        description="Audit and repair doubled T_T_* names in /Game/Art/LevelMats.")
    ap.add_argument("--dry-run", action="store_true",
                    help="standalone: read the package bytes, print the audit, write nothing.")
    ap.add_argument("--real", action="store_true", help="needs the editor's `unreal` module.")
    # parse_known_args, NOT parse_args: under -ExecutePythonScript= sys.argv is Unreal's own
    # command line and argparse would abort on the first token it has never heard of.
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        note("ignoring %d unrecognised argument(s) -- under -ExecutePythonScript= these belong "
             "to Unreal: %s" % (len(unknown), " ".join(unknown[:4])))

    if not args.dry_run and not args.real:
        if MODE == "REAL":
            args.real = True
            note("mode REAL, from the MODE constant in this file.")
        elif MODE == "DRY":
            args.dry_run = True
            note("mode DRY, from the MODE constant (the safe default).  Nothing will be written.")
        else:
            env = (os.environ.get("GN_FIX_MODE") or "").strip().upper()
            if env in ("REAL", "1", "TRUE", "YES"):
                args.real = True
                note("mode REAL, from GN_FIX_MODE=%r." % os.environ.get("GN_FIX_MODE"))
            else:
                args.dry_run = True
                note("no mode given and GN_FIX_MODE unset; defaulting to DRY.  Nothing written.")

    RESULT["mode"] = "REAL" if args.real else "DRY"
    RESULT["fix_orphan_names"] = FIX_ORPHAN_NAMES
    t0 = time.time()

    say("=" * 78)
    say("fix_doubled_texture_refs.py   mode=%s   fix_orphan_names=%s"
        % (RESULT["mode"], FIX_ORPHAN_NAMES))
    say("  LevelMats : %s" % LEVELMATS)
    say("=" * 78)

    if args.real:
        try:
            real_audit_and_repair()
        except RepairError as exc:
            fail(str(exc))
        except SystemExit:
            raise
        except Exception:
            fail("REAL branch raised:\n%s" % traceback.format_exc())
    else:
        try:
            dry_audit()
        except Exception:
            fail("DRY branch raised:\n%s" % traceback.format_exc())

    if CAPS:
        say("")
        say("CAPABILITY REPORT")
        for k in sorted(CAPS):
            say("  %-34s %-8s %s" % (k, CAPS[k][0], CAPS[k][1]))

    say("")
    say("%s COMPLETE  --  %.1f s, %d warnings, %d failures"
        % (RESULT["mode"], time.time() - t0, len(WARNS), len(FAILS)))
    dump_ledger()
    if FAILS:
        say("*** %d FAILURE(S) -- see the ledger ***" % len(FAILS))
        return 1
    say("ledger: %s" % LEDGER_TXT)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(3)
