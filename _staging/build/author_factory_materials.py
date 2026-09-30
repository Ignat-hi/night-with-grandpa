# -*- coding: utf-8 -*-
r"""
author_factory_materials.py  --  UE 5.8 material family for L_FactoryNight.

The companion to  Research/factory_materials_2026-09-30.md  (the finding, the citations, the
licence table).  This file is the executable form of it.

WHAT IT DOES, in order:

    0  PREFLIGHT  -- measure the five factory .obj geometries off disk, verify that every
                     borrowed texture .uasset exists at its package path, cross-check the UV
                     scale against the measured mesh extents, and print the whole plan.
                     Runs in a STANDALONE python.  No `unreal` import, no ASSET written -- but
                     see RUN LOCATION: --dry-run does write the two report files, because
                     dump_reports() is on the dry path too.
    1  LOAD       -- load the borrowed texture .uassets READ-ONLY by full package path, and
                     MEASURE each one's real pixel size off the live UTexture2D.  There is no
                     import stage, and that is the point: every map this script uses is ALREADY
                     on disk as a .uasset, so the whole zip-glob / CRC / sRGB import surface --
                     the part of the sibling script that cost the most hours -- is absent by
                     construction.  See THE NO-IMPORT DECISION.
    2  MPC        -- MPC_FactoryWet, verified by read-back.
    3  MATERIALS  -- the three graphs, plus two opt-in extras behind --with-extras.
    3b VERIFY     -- INDEPENDENT read-back of the built graphs: every declared map has exactly
                     one live sampling node, with a non-null texture, and no texture is sampled
                     by two nodes.  This is what makes the doubled-node defect of 2026-09-29
                     impossible to ship silently.
    4  SLOTS      -- UStaticMesh::SetMaterial(0, M) on the five SM_Factory*_v2 mesh assets,
                     each verified by reading the object back.
    5  SENTINEL   -- RE-READ all 15 mesh assets the level references and count every slot that
                     still reads a /Engine/ material, None, or the `defaultMat` placeholder.
                     This is the check whose absence IS the defect.
    6  SAVE
    7  SELF-CHECK -- closing verdict, DERIVED from RESULT and printed with the counts it
                     checked.  Cannot report success while RESULT carries a failure.
    8  LEVEL PROBE -- OPT-IN, --with-level.  Opens L_FactoryNight, enumerates every
                     StaticMeshActor, prints the actor -> mesh -> material -> override table,
                     and with --clear-overrides nulls a per-actor override pointing at an
                     /Engine/ material.  Off by default.  See THE PER-ACTOR OVERRIDE PROBLEM.

RUN LOCATION
    Stages 1-8 need the `unreal` module -> inside the editor, or
        UnrealEditor.exe NightWithGrandpa.uproject \
            -ExecutePythonScript=E:/GNight/_staging/build/author_factory_materials.py --real
    Stage 0 (--dry-run) needs nothing and is the DEFAULT:
        E:\GNight\.tools\mp-venv\Scripts\python.exe \
            E:\GNight\_staging\build\author_factory_materials.py --dry-run
    --dry-run touches no .uasset and no .umap, but it DOES rewrite exactly two files:
        E:\GNight\_staging\build\factory_materials_report.txt
        E:\GNight\_staging\build\factory_materials_report.json
    because dump_reports() is on the dry path as well as on every real-stage exit.  The reports
    are the only evidence a dry run produces, so removing them would remove the receipt.  The
    dry run prints that file list on every run, before it starts.  A dry-run PASS means the
    geometry, the UV scale, the tables and the borrowed asset paths all agree.  It makes NO
    claim about any material slot: stages 4, 5 and 7 need the editor.

    MODE below is "DRY", NOT "REAL".  The sibling ingest_level_materials.py:170-176 runs with
    MODE = "REAL" because it was handed over expecting an immediate second run.  This file is
    NEW and another lane owns the engine, so the safe default is the only defensible one.

EXIT CODE -- what a caller may rely on
    Standalone (--dry-run, or --real from a python that has the `unreal` module):
        sys.exit(main(...)) is the process exit code.
        0 = verdict PASS
        1 = verdict FAIL (a self-check problem, a preflight failure, or a stage that refused to
            continue) -- and also the code SystemExit carries when require_editor() refuses to
            run without the `unreal` module
        2 = reserved, unused
        3 = an exception escaped the script itself; a FAIL verdict is still written to disk first
    Under `-ExecutePythonScript=` the exit code is NOT the script's.  Unreal runs the file and
    owns the process; SystemExit from inside the script does not become the editor's exit status,
    and a teardown fault after this file returns will hide any code it chose.  A caller therefore
    MUST NOT read the exit code of an editor-driven run.  Read, in this order:
        1. the last line of _staging/build/factory_materials_report.txt, which is
           `AUTHOR_FACTORY_MATERIALS VERDICT: PASS|FAIL ...`;
        2. RESULT["verdict"] in _staging/build/factory_materials_report.json.
    Both are written by finish(), on every exit path including the exception path, before this
    file returns control to Unreal.

THE API TRAPS THIS FILE INHERITS, AND WHAT IT DOES ABOUT EACH.
Measured facts are cited to the sibling, which measured them; this file re-measures what it can
and probes the rest rather than assuming.

  * TextureSampleParameter2D's coordinate input is `UVs` in 5.8, not the 4.x/5.0 `Coordinates`.
    ingest_level_materials.py:1873-1877 records the measurement: connect(out='',
    in='Coordinates') returns False and connect(out='', in='UVs') returns True.  This file
    hardcodes "UVs" as IN_NAME_TEXTURE and, on a link miss ONLY, falls back to the one-shot
    probe_pins() so the real names get printed once per session.  The probe is never on the
    healthy path, because it creates and deletes a scratch material and must not leave a new file
    in /Game.

  * connect_material_expressions returns a bare False on a pin-name miss, with NO diagnostic, and
    never says which names it looked for.  That silence is what blocked 14 PBR materials in the
    sibling and it reads exactly like "the build did not apply".  Two defences here: link() reads
    the node's real Inputs/Outputs arrays and tries those names (expr_pins), and every failure
    appends the FULL attempt list to Mat.errors.  A bare False is never swallowed.

  * set_properties `values` must be a JSON string and the call is all-or-nothing; array arguments
    get mangled on direct calls.  BOTH are traps of the MCP bridge, not of the `unreal` python
    module.  This file does not use the MCP bridge at all, and says so rather than pretending to
    defend against traps it cannot hit.  Everything here goes through the in-process `unreal`
    module, which takes real python objects and has neither problem.

  * UTextureFactory has no `srgb` property; the knob is ColorSpaceMode.  AND sRGB self-disables
    only for TC_Alpha / TC_Normalmap / TC_Masks / HDR -- TC_Grayscale is NOT in that list
    (Runtime/Engine/Private/Texture.cpp:772-778), so a grayscale map left on sRGB is
    gamma-crushed.  This file IMPORTS NOTHING, so it sets no compression settings at all.  What
    it does instead is REPORT the actual ColorSpaceMode of every borrowed texture it loads,
    because a wrong one is a real latent fault in an asset this file is forbidden to write.

  * UTiling/VTiling live on UMaterialExpressionTextureCoordinate, not on the texture and not on
    a material parameter (ingest_level_materials.py:81-85).  They are float UPROPERTYs and the
    5.8 python spelling is u_tiling / v_tiling, with utiling as a fallback.  This is the ONLY
    place a tile size can be set, so it is the only place tile_cm is consumed.

  * AssetTools.create_asset wants a factory INSTANCE.  Passing the class raises "Cannot nativize
    'MaterialFactoryNew' as 'Factory' (ObjectProperty)" (ingest_level_materials.py:2482-2484).

  * EditorAssetLibrary.delete_asset() leaves the object resident for the rest of the session and
    create_asset() then refuses the same name and returns None.  new_material() therefore REUSES
    an existing asset and empties its graph, and then VERIFIES the graph is actually empty by
    counting expressions before and after.  The sibling printed "(graph emptied)"
    unconditionally, outside the `if deleter is not None`, and a byte scan found two live
    sampling nodes sharing one texture in 13 of its 18 shipped materials, because the deleter had
    silently no-opped.  Unverified rebuilds are how that happened.  This file refuses to proceed
    on a dirty graph.

  * A success counter that sits inside a failure branch.  author_audio_zones.py:4450-4474 records
    the inversion: the counter and the success message sat inside `if not good:`, so four
    WORKING graphs reported four failures.  The graphs were correct; the verifier was lying, and a
    false FAIL sends you to re-fix working content.  This file's defence is structural rather
    than a code review: every counter is incremented ONLY in the branch where the engine
    confirmed the write, AND stage 3b and stage 5 re-derive their numbers from INDEPENDENT
    re-reads of the live objects.  If a counter and an independent read disagree, that is a FAIL
    and the script says so with both numbers printed.

  * Per-actor override_materials on a placed StaticMeshActor cannot be read without opening the
    level.  The sibling states this as a scope limit and does not claim to catch it
    (ingest_level_materials.py:3025-3034).  For the factory that limit is not academic -- see THE
    PER-ACTOR OVERRIDE PROBLEM -- so this file both states the limit AND ships the opt-in stage 8
    that can cross it.

THE PER-ACTOR OVERRIDE PROBLEM.  Read this before trusting any verdict from stages 4-5.
    Three measured facts, all from the 2026-09-30 session, in E:\GNight:
      1. Content\Art\Factory\SM_FactoryFloor_v2.uasset (78 620 B) references
         /Game/Art/Factory/defaultMat.  It does NOT reference WorldGridMaterial.  A byte scan of
         its ASCII string table returns exactly two package paths: itself and defaultMat.
      2. Content\Art\Factory\defaultMat.uasset is 9 337 B and contains ONE
         MaterialExpressionVectorParameter, zero TextureSample nodes and zero /Engine/
         dependencies.  It is a flat, single-parameter grey material -- a real placeholder, and
         NOT the engine's WorldGridMaterial.
      3. Saved\shots\factory_png\f20_along_s_wall.png shows the floor carrying a fine regular
         two-level GRID.  A VectorParameter placeholder draws no grid.  WorldGridMaterial does.
    (1) and (2) rule out the mesh asset as the source of the grid.  (3) shows a grid.  The only
    consistent reading is a PER-ACTOR override on a placed StaticMeshActor pointing at
    /Engine/EngineMaterials/WorldGridMaterial -- and the .umap's import table independently
    contains that exact path, which a package only imports if it references it.  Attributing it
    to a specific actor is UNVERIFIED from disk; it needs the level open.
    Consequence: `SetMaterial(0, M)` on the mesh asset is NECESSARY AND NOT SUFFICIENT for the
    floor.  Stage 4 does the write, stage 5 proves the write, and stage 8 is the only stage that
    can clear the override.  Until stage 8 runs, the floor's final appearance is UNVERIFIED, and
    the report says exactly that instead of claiming the floor is fixed.

THE NO-IMPORT DECISION.  Why there is no stage that imports textures.
    Every map this script uses already exists as a .uasset under /Game:
        /Game/Art/AC_Concrete002/T_Concrete002_{Color,Normal,Rough}
        /Game/Art/LevelMats/T/Bricks097/T_Bricks097_{Color,NormalDX,Roughness,AmbientOcclusion}
        /Game/Art/LevelMats/T/Rust004/T_Rust004_{Color,Metalness,NormalDX,Roughness}
    All were confirmed present on disk at their package paths on 2026-09-30, with byte sizes.
    The sibling's stage 1 exists to fetch CC0 zips, CRC-verify them, measure each JPEG's pixel
    size and pick the right ambientCG member name -- and the zip-member naming trap alone (the
    separator before the resolution block is an UNDERSCORE, so `-1K-JPG_` finds 0 of 5 entries in
    Asphalt002_1K-JPG.zip while `_1K-JPG_` finds all 5) cost real time.  None of that surface
    exists here.  A borrowed texture is loaded READ-ONLY by full package path and never written,
    which is also why this file's write scope can stay narrow.

UV AND TILE-SIZE FACTS.  Read, not assumed.
  * The factory geometry uses the SAME UV convention as the tower and the home.
    _staging/geo/gen_factory.py:17
        UV_SCALE = 0.01          # 1 UV unit == 1 m, and the meshes are authored in cm
    Cross-checked against the geometry itself, in preflight: SM_FactoryFloor.obj holds 13 824
    `vt` lines whose u spans -60.00000 .. +60.00000, i.e. 120 UV units, and the mesh's X extent
    is -6000 .. +6000 cm.  120 UV units x 100 cm/UV = 12 000 cm.  The two agree exactly, and
    preflight FAILS the run if they ever stop agreeing, because CM_PER_UV is the constant every
    tiling number in the plan is divided by.
  * The five meshes, measured from _staging/geo/*.obj on 2026-09-30:
        SM_FactoryFloor     13 824 verts   4 608 faces   12 000 x 5 x 12 000 cm
        SM_FactoryWall       1 260 verts     420 faces    12 000 x 76.83 x 900 cm
        SM_FactoryColumn       456 verts     152 faces        136 x 136 x 800 cm
        SM_FactoryMachine    1 080 verts     360 faces        400 x 209 x 354 cm
        SM_FactoryShelf        828 verts     276 faces        800 x 200 x 600 cm
    The floor really is a 120 m square slab, which is the measured reason the hall reads as "a
    vast uniform grey plane" in fac_overview.png and why it is the highest-value item.
  * The OBJ material group is `usemtl GN_Factory`, with a second malformed `usemtl group;` line.
    UE's importer turned that group into `defaultMat`, which is why the mesh asset's slot name is
    `defaultMat` and not `GN_Factory`.  Stage 4 reads the ACTUAL slot name off the asset and
    reports it; it does not assert the name it expected.

LICENCE.  Every texture named in BORROW below already lives in the project, imported under the
    existing CC0 1.0 dedication (ambientCG docs.ambientcg.com/license; Poly Haven
    polyhaven.com/license).  This file downloads nothing, purchases nothing, logs into nothing,
    and adds no new source.  The full per-asset table is in the report.

WRITES.  Two things, and both are deliberate:
    (a) NEW material assets and ONE new MPC, all under  /Game/Art/LevelMats/ :
            M_Factory_Floor, M_Factory_Wall, M_Factory_Machine,
            M_Factory_Column, M_Factory_Shelf   (the last two ONLY under --with-extras)
            MPC_FactoryWet
    (b) The material INTERFACE on slot 0 of FIVE MESH ASSETS under /Game/Art/Factory/ :
            SM_FactoryFloor_v2, SM_FactoryWall_v2, SM_FactoryMachine_v2,
            SM_FactoryColumn_v2, SM_FactoryShelf_v2
    (b) is the sibling's stage-5 behaviour applied to a third folder, and it is spelled out here
    because the sibling's own header does not: ingest_level_materials.py:117-120 claims
    "WRITES. Only /Game/Art/LevelMats/**", but its stage5_slots calls UStaticMesh::SetMaterial
    on /Game/Art/Tower/* and /Game/Art/Home/*, so that claim is inaccurate as written.  A write
    scope that understates itself is worse than a wide one, so both facts are on the record here.
    NOTHING ELSE.  No level is opened except under the opt-in --with-level.  No .umap is written
    unless --with-level --save-level is also given, and that is off by default.  No C++ is
    touched.  No UBT run.  No texture, no Poly Haven mesh and no existing material is modified.
    /Game/Art/Factory/defaultMat is READ, as the before-state, and NEVER written: it is the
    placeholder, and deleting or rewriting it is not this script's business.
"""

import argparse
import io
import json
import os
import re
import sys
import time
import traceback

# The report mixes ASCII with any Cyrillic quoted from the GDD.  The default Windows stdout is
# cp1252 and raises UnicodeEncodeError on the first non-ASCII character, which would abort a dry
# run halfway and hide the rest of the plan.  Fail soft instead.
for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ---------------------------------------------------------------------------
# 0.  PATHS
# ---------------------------------------------------------------------------

STAGING = r"E:\GNight"
GEO_OUT = os.path.join(STAGING, "_staging", "geo")
CONTENT_DISK = os.path.join(STAGING, "Content")

D_ROOT = "/Game/Art/LevelMats"
D_MAT = D_ROOT
D_MPC = D_ROOT

FACTORY_FOLDER = "/Game/Art/Factory"

REPORT_TXT = os.path.join(STAGING, "_staging", "build", "factory_materials_report.txt")
REPORT_JSON = os.path.join(STAGING, "_staging", "build", "factory_materials_report.json")

PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"

LEVEL_SHORT = "L_FactoryNight"

# Safe default.  See RUN LOCATION.
MODE = "DRY"

# TextureSampleParameter2D's coordinate input.  MEASURED on this build, not assumed.
IN_NAME_TEXTURE = "UVs"

# 1 UV unit = 1 metre, because the factory meshes are authored in cm (gen_factory.py:17) and
# measured to agree: SM_FactoryFloor.obj's u span is 120 units for a 12 000 cm mesh.
CM_PER_UV = 100.0

U = None
ROWS = []
WARNS = []
NOTES = []
FAILS = []
CAPS = {}
PROBE = {}
RESULT = {
    "preflight": {"ran": False, "geometries": [], "borrowed_present": [],
                  "borrowed_missing": [], "actor_census": {}},
    "load": {"ran": False, "textures": [], "colorspace": []},
    "materials": {"ran": False, "built": {}, "failed": [], "extras": False},
    "slots": {"ran": False, "meshes_expected": 0, "meshes_ok": 0, "meshes_failed": 0,
              "unfilled": [], "failures": [], "rows": []},
    "sentinel": {"ran": False, "meshes_read": 0, "slots_read": 0, "engine_slots": [],
                 "null_slots": [], "defaultmat_slots": [], "unreadable": []},
    "level_probe": {"ran": False, "actors": 0, "overrides": [], "cleared": []},
    "notes": [], "warnings": [], "failures": [], "unfilled": [], "verdict": {},
}

# WHY RESULT["unfilled"] IS A SEPARATE LIST AND STILL CANNOT LIE.
# A mesh whose slot write is refused must appear in a list the closing verdict reads, and it must
# be recorded by the SAME function that records the failure.  The sibling learned this the hard
# way: its stage 5 called fail() and `continue` on every failure path and NOT ONE of them
# appended to the list the closing check read, so two hard failures printed as "No slot was left
# on WorldGridMaterial.  Nothing was defaulted silently."
# (ingest_level_materials.py:781-801).  So: unfilled() is the only way a mesh is recorded as not
# filled, it records in BOTH the global and the stage-scoped list, and it calls fail() itself.
RESULT_UNFILLED_RULE = (
    "unfilled() is the ONLY way stage 4 records a mesh it could not fill.  Never call fail() and "
    "continue in stage 4 without it: the closing verdict reads RESULT['unfilled'], and a fail() "
    "that does not record there is invisible to the verdict.")

# ===========================================================================
# SAY / WARN / NOTE / FAIL
# ===========================================================================


def say(msg):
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


def unfilled(obj, why):
    """Record a mesh stage 4 could NOT fill, and why.  See RESULT_UNFILLED_RULE.

    Both lists are written, not one, so a preflight "no recipe" row can never be confused with a
    stage-4 miss.  Deduplicated, so a mesh that fails two checks is counted once in each list and
    listed twice in FAILS.  Calls fail() itself, so no caller can record a failure without also
    recording it as unfilled.
    """
    why = str(why)
    if obj not in RESULT["unfilled"]:
        RESULT["unfilled"].append(obj)
    if obj not in RESULT["slots"]["unfilled"]:
        RESULT["slots"]["unfilled"].append(obj)
    fail("%s: UNFILLED -- %s" % (obj, why))


# ============================================================================================
# THE BORROW TABLE -- read-only texture sets.  Every path was confirmed present on disk on
# 2026-09-30.  A set here is NEVER written.  There is no import stage, so a set that is missing
# is a hard preflight failure, not something to fetch.
# ============================================================================================
#
# The pixel sizes below were MEASURED on 2026-09-30 by reading the JPEG SOF marker out of the
# ambientCG zips in _staging/downloads/ambientcg/materials -- not copied from a table.  They are
# what drives the 2:1 albedo correction, and a 2:1 albedo treated as 1:1 stretches texels 2:1
# across the surface, which is visible and reads as "the material is wrong".
#
# Concrete002 has NO zip in the downloads tree (it was imported by ingest_assets.py from a
# different source), so its aspect is NOT measured.  Rather than guess, stage 1 measures the LIVE
# UTexture2D with BlueprintGetSizeX/Y, and stage 3b fails the run if the runtime measurement and
# this table disagree -- a re-import that changed the aspect would otherwise silently ship with
# the wrong correction baked into every tiling number.
BORROW = {
    "Concrete002": dict(
        folder="/Game/Art/AC_Concrete002",
        maps=("Color", "Normal", "Rough"),
        bytes_seen={"T_Concrete002_Color": 1273724,
                    "T_Concrete002_Normal": 2555231,
                    "T_Concrete002_Rough": 799329},
        source_px=None,
        measured_from="NOT MEASURED -- no zip in _staging/downloads/ambientcg/materials; the "
                      "runtime BlueprintGetSizeX/Y measurement is the authority",
        srgb_expect="Color=sRGB, Normal/Rough=LINEAR"),
    "Bricks097": dict(
        folder="/Game/Art/LevelMats/T/Bricks097",
        maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
        bytes_seen={"T_Bricks097_Color": 846474,
                    "T_Bricks097_NormalDX": 922214,
                    "T_Bricks097_Roughness": 399656,
                    "T_Bricks097_AmbientOcclusion": 368248},
        source_px=(1024, 512),
        measured_from="MEASURED from Bricks097_1K-JPG.zip (5 172 084 B): all six members are "
                      "1024 x 512",
        srgb_expect="Color=sRGB, NormalDX/Roughness/AO=LINEAR"),
    "Rust004": dict(
        folder="/Game/Art/LevelMats/T/Rust004",
        maps=("Color", "Metalness", "NormalDX", "Roughness"),
        bytes_seen={"T_Rust004_Color": 1276245,
                    "T_Rust004_Metalness": 336369,
                    "T_Rust004_NormalDX": 1984302,
                    "T_Rust004_Roughness": 562953},
        source_px=(1024, 1024),
        measured_from="MEASURED from Rust004_1K-JPG.zip (8 155 677 B): all six members are "
                      "1024 x 1024",
        srgb_expect="Color=sRGB, Metalness/NormalDX/Roughness=LINEAR"),
    "Plaster007": dict(
        folder="/Game/Art/LevelMats/T/Plaster007",
        maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
        bytes_seen={"T_Plaster007_Color": 1179170,
                    "T_Plaster007_NormalDX": 1824696,
                    "T_Plaster007_Roughness": 752866,
                    "T_Plaster007_AmbientOcclusion": 673267},
        source_px=(1024, 1024),
        measured_from="MEASURED from Plaster007_1K-JPG.zip (8 071 422 B): all six members are "
                      "1024 x 1024",
        srgb_expect="Color=sRGB, NormalDX/Roughness/AO=LINEAR"),
}

TEX_PREFIX = "T_"


def texture_asset_name(set_id, map_name):
    """`T_<set>_<map>` -- the ONE spelling of a borrowed texture asset name.

    The sibling's load-bearing rule, kept for one reason: `tex.get_name()` on an imported
    UTexture2D ALREADY returns T_Rust004_Color, so a literal "T_" prefix at the point of use
    produces <T_><T_>Rust004_Color, and a byte scan finds that doubled FName live in 13 of that
    script's 18 shipped materials (ingest_level_materials.py:179-250).  Here the map names in
    BORROW are the BARE ambientCG member names (Color, NormalDX -- not T_Color) and this function
    is the only place the prefix is applied.
    """
    sid = str(set_id or "")
    mapn = str(map_name or "")
    if not sid or not mapn:
        raise ValueError("texture_asset_name needs a set id AND a map name, got set=%r map=%r"
                         % (set_id, map_name))
    if sid.startswith(TEX_PREFIX) or mapn.startswith(TEX_PREFIX):
        raise ValueError(
            "set id / map name already carry the %r prefix: set=%r map=%r.  BORROW is keyed on "
            "the BARE member name (Rust004, Color -- not T_Rust004, T_Color).  Fix the table; this "
            "call site will not repair it for you." % (TEX_PREFIX, set_id, map_name))
    return "%s%s_%s" % (TEX_PREFIX, sid, mapn)


def texture_asset_path(set_id, map_name):
    """`<folder>/<name>` -- what unreal.load_asset() wants.  Not `<name>.<name>`."""
    b = BORROW[set_id]
    return "%s/%s" % (b["folder"], texture_asset_name(set_id, map_name))


def texture_disk_path(package_path):
    """`/Game/...` -> the file on disk, so preflight can check it EXISTS.

    This is what turns a borrowed asset that was never imported from a plausible line in a table
    into a fact on disk, which is the whole difference between a plan and a plan that works.
    """
    return os.path.join(CONTENT_DISK, package_path[len("/Game/"):].replace("/", os.sep) + ".uasset")


# ============================================================================================
# THE UV RULE
# ============================================================================================


def tiling_for_tile_cm(tile_cm, two_to_one=False):
    """UTiling/VTiling that makes one texture tile cover `tile_cm` of world.

    Because UV == metres (gen_factory.py:17, cross-checked by preflight against the measured mesh
    extents), one UV unit is one metre, so repeats-per-metre = 100 / tile_cm.  A 400 cm floor tile
    -> 0.25, i.e. 30 repeats across a 12 000 cm slab.  NOT 2.5.  The large-tiling-number
    intuition is wrong for these levels and is corrected here.
    """
    if tile_cm is None or float(tile_cm) <= 0.0:
        return None
    t = CM_PER_UV / float(tile_cm)
    au, av = (1.0, 0.5) if two_to_one else (1.0, 1.0)
    return (round(t * au, 4), round(t * av, 4))


def two_to_one_from(px):
    if not px:
        return False
    return (px[0] / float(px[1])) > 1.5


# ============================================================================================
# THE RECIPES -- three in the default run, two more behind --with-extras, plus the MPC
# ============================================================================================
#
# `metallic` is either "map" (drive MP_METALLIC from the texture) or a CONSTANT float.  A constant
# is the honest choice for PAINT: paint over iron is a dielectric, and a metalness map that reads
# bare corrosion is a lie about a painted machine.  This is the project's own established rule,
# from M_Home_Metal_Painted and M_Home_Roof in the sibling
# (ingest_level_materials.py:553-562, :504-510) and from MATERIAL_SPEC:3.2.
RECIPES = [
    # ---------------- 1. THE FLOOR -- highest value ---------------------------------------------
    dict(name="M_Factory_Floor", kind="pbr", set="Concrete002",
         maps=("Color", "Normal", "Rough"),
         tile_cm=400.0, wetness=0.55, tint=None, roughness=None, metallic=0.0, extra=False,
         why="THE HIGHEST-VALUE ITEM, and the measurement says so rather than the mood. "
             "SM_FactoryFloor.obj is 12 000 x 5 x 12 000 cm -- a 120 m square slab, 13 824 verts, "
             "4 608 faces -- so the hall's centre is one surface with no interior geometry, and in "
             "fac_overview.png it is exactly that: a vast uniform grey plane with content only at "
             "the perimeter. Its slot 0 currently reads /Game/Art/Factory/defaultMat, a 9 337 B "
             "placeholder holding ONE MaterialExpressionVectorParameter and zero texture samples, "
             "so the entire 120 m of the most-looked-at surface in the level has no detail to "
             "catch the 11 point lights. WHY Concrete002: it is the set this level already borrows "
             "on SM_concrete_road_barrier (via M_Concrete002_Ground), so the interior slab and the "
             "exterior barrier read as one concrete family instead of two unrelated greys, and it "
             "is a real cast-concrete scan rather than the Plaster007 substitute the sibling had "
             "to accept for M_Tower_Concrete. 400 cm tile -> UTiling 0.25, i.e. 30 repeats across "
             "the 12 000 cm slab and 2.56 px/cm on a 1024 albedo, the density M_Home_Courtyard "
             "already uses for an exterior read at 1-3 m. WETNESS 0.55, not 1.0: this is an "
             "interior slab under a leaking roof in a rain-soaked park, and 1.0 would read as a "
             "swimming pool. METALLIC 0.0 constant: concrete is a dielectric, and the set has no "
             "metalness member at all -- the three maps are Color, Normal and Rough -- so there is "
             "nothing to sample and a constant is the honest statement rather than an omission. "
             "GAP, STATED: Concrete002 has no AmbientOcclusion member, so MP_AMBIENT_OCCLUSION is "
             "left UNWIRED. AO is what makes a big flat slab sit in a room instead of floating on "
             "it, and its absence is this material's single largest remaining weakness. No cast-"
             "concrete SKU with an AO channel exists among the 15 ambientCG sets on disk."),
    # ---------------- 2. THE WALL ----------------------------------------------------------------
    dict(name="M_Factory_Wall", kind="pbr", set="Bricks097",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=300.0, wetness=0.45, tint=None, roughness=None, metallic=0.0, extra=False,
         why="THE WALL'S CURRENT STATE, ESTABLISHED, because the brief asked and because the answer "
             "decides whether this material is a replacement or a companion. SM_FactoryWall_v2 "
             "(.uasset 24 006 B) references defaultMat -- NOT any of the three ambientCG materials. "
             "It is 12 000 x 76.8 x 900 cm: a 120 m long, 9 m tall wall. Meanwhile the amber masonry "
             "WALL in f20_along_s_wall.png is a DIFFERENT actor: it is SM_modular_factory_facade "
             "(.uasset 3 441 415 B), which references four materials including the authored "
             "M_Tower_Concrete and M_Tower_Glass_Grime. So the level has no single wall material at "
             "all: the authored wall mesh is a flat placeholder and the visible wall is a Poly "
             "Haven facade wearing a material named after a different level. That naming lie is "
             "itself worth fixing, and it is why this material is authored rather than borrowed. "
             "WHY Bricks097: it is the only coursed masonry set among the 15, and coursing is the "
             "one thing this hall cannot do without -- a 9 m plane of jointless plaster reads as a "
             "smooth grey wall, which is what the facade currently does. 2:1 ALBEDO, MEASURED, so "
             "V is halved: all six members of Bricks097_1K-JPG.zip are 1024 x 512. 300 cm tile -> "
             "UTiling 0.3333, VTiling 0.1667, i.e. three tiles up a 900 cm wall. SUBSTITUTE, "
             "FLAGGED: at 300 cm per tile Bricks097's brick units read as large blocks, not "
             "bricks, which is the right scale for a 9 m factory wall and the wrong literal "
             "material. Read it as Soviet concrete-block coursing, which is what a 1979 leather "
             "works was lined with, and not as brick. WETNESS 0.45: interior, above the floor's "
             "water line, so less than the floor. This material is DELIBERATELY NOT the same as "
             "the facade's M_Tower_Concrete -- two different wall materials in one hall is correct "
             "(the hall's own lining vs a modular prefab panel) and matching them would flatten the "
             "room."),
    # ---------------- 3. THE MACHINES ------------------------------------------------------------
    dict(name="M_Factory_Machine", kind="pbr", set="Rust004",
         maps=("Color", "Metalness", "NormalDX", "Roughness"),
         tile_cm=100.0, wetness=0.25, tint=(0.58, 0.60, 0.56), roughness=0.62,
         metallic=0.15, expose_paint=True, extra=False,
         why="PAINTED INDUSTRIAL STEEL for the 12 machines (6 labelled SM_Machine_0..5 and 6 "
             "labelled SM_Machine_B0..B5 -- two bays, counted from the .umap name table). The mesh "
             "is 400 x 209 x 354 cm, so a 100 cm tile gives four tiles across its long face and "
             "keeps Rust004's pitting legible on a panel that will be read at 1-2 m in a chase. "
             "WHY Rust004 and not MetalPlates006: both have a real metalness map, and "
             "MetalPlates006 is ALREADY on seven of the level's Poly Haven meshes (the ducts, the "
             "crane, the sconce, the shutter door, the wall lamp), so using it here would merge "
             "the machines into the same material as the ventilation and make the bay read as one "
             "mass. Rust004 gives the machines a family of their own that the props do not share. "
             "METALLIC 0.15 CONSTANT, and this is the load-bearing choice: the brief says PAINTED, "
             "paint over iron is a dielectric, so driving MP_METALLIC from a map that reads bare "
             "corrosion would be a lie about the surface. This is the project's own rule -- see "
             "M_Home_Metal_Painted and M_Home_Roof, and MATERIAL_SPEC:3.2's 'rust is a dielectric, "
             "this is the whole point'. The Metalness map is still sampled and the roughness still "
             "comes from the map, so the pitting survives; only the metal/dielectric decision is "
             "overridden. TINT (0.58, 0.60, 0.56) is a desaturated cool grey-green -- Soviet "
             "machine paint, the same albedo family as M_Home_Roof's algae-stained asbestos. "
             "ROUGHNESS 0.62 is a RoughBias on top of the map, because forty years of shop grime "
             "is rougher than a clean scan. expose_paint publishes PaintTint as a VectorParameter "
             "so the two bays can take different colours through INSTANCES rather than two shader "
             "permutation sets -- a dirty ochre for bay A and a faded blue-grey for bay B is one "
             "parameter apart."),
    # ---------------- OPT-IN EXTRAS ---------------------------------------------------------------
    dict(name="M_Factory_Column", kind="pbr", set="Plaster007",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=200.0, wetness=0.40, tint=None, roughness=None, metallic=0.0, extra=True,
         why="OPT-IN, OFF BY DEFAULT, because the brief asked for three and this is a fourth. "
             "Recorded so the gap is a KNOWN gap with a recipe against it rather than an "
             "oversight. Four structural columns (SM_Pillar_0..3), 136 x 136 x 800 cm, on the "
             "same defaultMat placeholder -- so with extras off, stage 4 RECORDS THAT AS A "
             "FAILURE rather than a skip, because a silent skip would leave the placeholder in "
             "place while printing a clean verdict. Plaster007 is a SUBSTITUTE, flagged: no "
             "cast-concrete SKU with an AO channel exists among the 15 sets on disk, and "
             "Plaster007 is the joint-free fine-grain set the sibling already used for "
             "M_Tower_Concrete on the same grounds. 1:1 albedo, MEASURED from "
             "Plaster007_1K-JPG.zip (all six 1024 x 1024), so no aspect correction. 200 cm tile "
             "on a 136 cm column puts the grain finer than the section it sits on, which is how a "
             "fair-faced concrete column reads."),
    dict(name="M_Factory_Shelf", kind="pbr", set="Rust004",
         maps=("Color", "Metalness", "NormalDX", "Roughness"),
         tile_cm=80.0, wetness=0.20, tint=(0.50, 0.47, 0.42), roughness=0.70,
         metallic=0.10, expose_paint=True, extra=True,
         why="OPT-IN, OFF BY DEFAULT, same reason. Four shelving units (SM_Shelf_NW, SM_Shelf_SE, "
             "SM_Shelf_B0, SM_Shelf_B1), 800 x 200 x 600 cm, also on defaultMat. Same reasoning as "
             "M_Factory_Machine -- Rust004 at a FINER 80 cm tile than the machines' 100 cm, so a "
             "shelf and a machine are visibly different objects rather than one material at two "
             "scales -- and the same dielectric constant 0.10 for paint over steel, one step below "
             "the machines because shelving in a leather works is greyer and less maintained than "
             "the machines. A warmer, browner tint: raw rust-brown under the sodium light rather "
             "than machine green."),
    # ---------------- THE MPC -----------------------------------------------------------------------
    dict(name="MPC_FactoryWet", kind="mpc", set=None, maps=(), tile_cm=None,
         wetness=0.75, extra=False,
         why="ONE scalar, `Wetness`, default 0.75. WHY A NEW MPC AND NOT MPC_TowerWet: reusing the "
             "tower's collection would be the same cross-level naming lie as M_Tower_Concrete "
             "sitting on a factory facade, and it would make it impossible to dial the factory's "
             "water level without moving the tower's. MPC_TowerWet (1 986 B) exists and is left "
             "untouched. The collection is created BEFORE the materials, because a "
             "MaterialExpressionCollectionParameter whose `collection` is null compiles and "
             "evaluates to a constant, which looks like a working wetness control and is not one. "
             "Stage 2 therefore reads the collection back (verify_mpc) and stage 3b checks every "
             "graph's MPC node actually points at it. WHY 0.75: the captures and the brief agree "
             "the floor is the wettest surface and the walls the driest, and the per-material "
             "Wetness scalars (0.55 / 0.45 / 0.25) multiply against this, so the product is the "
             "real authored number and this is just the global dial. Wet = ScalarParameter(material) "
             "x CollectionParameter(this MPC), the same chain the sibling uses, and never a "
             "Substrate layer blend -- r.Substrate.EnableLayerSupport=False "
             "(Config/DefaultEngine.ini:204)."),
]

DEFAULT_RECIPES = [r for r in RECIPES if r["kind"] != "mpc" and not r.get("extra")]
EXTRA_RECIPES = [r for r in RECIPES if r["kind"] != "mpc" and r.get("extra")]
MPC_RECIPE = [r for r in RECIPES if r["kind"] == "mpc"][0]
MPC_NAME = MPC_RECIPE["name"]
MPC_PARAM = "Wetness"

# Wetness targets, verbatim from the sibling's WET_DEFAULTS (ingest_level_materials.py:420-436) so
# the two families behave identically under the same global dial: roughness 0.72 -> 0.18, base
# colour x1.0 -> x0.55, normal x1.0 -> x0.40, tint toward (0.06, 0.055, 0.045) -- COLD wet,
# because the art direction permits only sodium orange and kiosk red and a warm wet tint would
# invent a third.
WET_DEFAULTS = {
    "rough_dry": 1.00,
    "rough_wet": 0.18,
    "norm_dry": 1.00,
    "norm_wet": 0.40,
    "dark_dry": 1.00,
    "dark_wet": 0.55,
    "tint": (0.06, 0.055, 0.045),
}

# ============================================================================================
# THE SLOT TABLE -- the five Factory mesh assets, and the before-state measured on disk
# ============================================================================================
#
# (mesh asset, package folder, authored OBJ usemtl group, .uasset bytes seen, before-state)
#
# The `before` column is MEASURED, not assumed: it is what a byte scan of the .uasset's package
# string table returned on 2026-09-30.  All five read defaultMat and NOTHING ELSE -- no /Engine/
# path appears in any of the five.  That single table IS the finding, and it is why the five --
# and not the ten Poly Haven meshes -- are this script's write target.
SLOTS = [
    ("SM_FactoryFloor_v2",   FACTORY_FOLDER, "GN_Factory", 78620, "/Game/Art/Factory/defaultMat"),
    ("SM_FactoryWall_v2",    FACTORY_FOLDER, "GN_Factory", 24006, "/Game/Art/Factory/defaultMat"),
    ("SM_FactoryMachine_v2", FACTORY_FOLDER, "GN_Factory", 24777, "/Game/Art/Factory/defaultMat"),
    ("SM_FactoryColumn_v2",  FACTORY_FOLDER, "GN_Factory", 19664, "/Game/Art/Factory/defaultMat"),
    ("SM_FactoryShelf_v2",   FACTORY_FOLDER, "GN_Factory", 25243, "/Game/Art/Factory/defaultMat"),
]

DEFAULT_SLOT = "/Game/Art/Factory/defaultMat"

ASSIGN = {
    "SM_FactoryFloor_v2": "M_Factory_Floor",
    "SM_FactoryWall_v2": "M_Factory_Wall",
    "SM_FactoryMachine_v2": "M_Factory_Machine",
    "SM_FactoryColumn_v2": "M_Factory_Column",
    "SM_FactoryShelf_v2": "M_Factory_Shelf",
}

# The 15 mesh assets L_FactoryNight actually references, measured out of the .umap's package
# string table on 2026-09-30, each with the materials its OWN .uasset references.  Only the Factory
# five are written; the other ten are the sentinel's read-only scope, and they are recorded here
# because the sentinel has to know what "correct" looks like before it can count the exceptions.
# The ten Poly Haven meshes already carry a slice of the authored family, which CORRECTS the audit
# claim that the level "uses only 3 materials" -- see the report.
SENTINEL_MESHES = [
    ("/Game/Art/Factory/SM_FactoryFloor_v2",         ["/Game/Art/Factory/defaultMat"], 78620),
    ("/Game/Art/Factory/SM_FactoryWall_v2",          ["/Game/Art/Factory/defaultMat"], 24006),
    ("/Game/Art/Factory/SM_FactoryMachine_v2",       ["/Game/Art/Factory/defaultMat"], 24777),
    ("/Game/Art/Factory/SM_FactoryColumn_v2",        ["/Game/Art/Factory/defaultMat"], 19664),
    ("/Game/Art/Factory/SM_FactoryShelf_v2",         ["/Game/Art/Factory/defaultMat"], 25243),
    ("/Game/Art/PH_Industrial/SM_industrial_caged_sconce",
     ["/Game/Art/AC_MetalPlates006/M_MetalPlates006"], 867236),
    ("/Game/Art/PH_Industrial/SM_modular_airduct_rectangular_01",
     ["/Game/Art/AC_MetalPlates006/M_MetalPlates006"], 1183325),
    ("/Game/Art/PH_Industrial/SM_modular_factory_facade",
     ["/Game/Art/AC_MetalPlates006/M_MetalPlates006", "/Game/Art/LevelMats/M_Tower_Concrete",
      "/Game/Art/LevelMats/M_Tower_Glass_Grime", "/Game/Art/LevelMats/M_Home_Metal",
      "/Game/Art/LevelMats/M_Home_Well"], 3441415),
    ("/Game/Art/PH_Industrial/SM_overhead_crane",
     ["/Game/Art/AC_MetalPlates006/M_MetalPlates006"], 3642269),
    ("/Game/Art/PH_Industrial/SM_rollershutter_door",
     ["/Game/Art/AC_MetalPlates006/M_MetalPlates006", "/Game/Art/LevelMats/M_Home_Metal_Painted"],
     45478),
    ("/Game/Art/PH_Industrial/SM_wooden_ladder",
     ["/Game/Art/LevelMats/M_Home_Wood"], 286953),
    ("/Game/Art/PH_Props/SM_Barrel_01",
     ["/Game/Art/LevelMats/M_Home_Metal"], 107536),
    ("/Game/Art/PH_Props/SM_concrete_road_barrier",
     ["/Game/Art/AC_Concrete002/M_Concrete002_Ground"], 3104847),
    ("/Game/Art/PH_Props/SM_industrial_wall_lamp",
     ["/Game/Art/AC_MetalPlates006/M_MetalPlates006", "/Game/Art/LevelMats/M_Tower_Glass_Grime"],
     191938),
    ("/Game/Art/PH_Props/SM_large_iron_gate",
     ["/Game/Art/LevelMats/M_Home_Metal"], 1202401),
]

# The level's 82 SM_* tokens split exactly 15 mesh assets + 67 actor labels, measured from the
# .umap name table.  The actor census is printed by preflight so the plan can state how many
# instances of each of the five meshes the write is expected to fix.
ACTOR_CENSUS_EXPECTED = [
    ("SM_Duct", 25, "-> SM_modular_airduct_rectangular_01, already on M_MetalPlates006"),
    ("SM_Ceiling", 13, "-> WHICH MESH IS UNVERIFIED; no dedicated ceiling mesh exists among the 15"),
    ("SM_Machine", 6, "-> SM_FactoryMachine_v2 x6"),
    ("SM_Machine_B", 6, "-> SM_FactoryMachine_v2 x6  (the second bay)"),
    ("SM_Barrel", 5, "-> SM_Barrel_01, already on M_Home_Metal"),
    ("SM_Wall", 4, "-> SM_FactoryWall_v2 x4  (or SM_modular_factory_facade; UNVERIFIED)"),
    ("SM_Pillar", 4, "-> SM_FactoryColumn_v2 x4  (an extras-only material)"),
    ("SM_Shelf", 4, "-> SM_FactoryShelf_v2 x4  (an extras-only material)"),
]


# ============================================================================================
# STAGE 0 -- PREFLIGHT.  Pure stdlib.  NO `unreal`, NO asset written.
# ============================================================================================


def measure_obj(obj_name):
    """Vertex/face count and the AABB of one of the five factory .obj files, off disk.

    This is not decoration.  Every tile_cm in RECIPES is a claim about how many centimetres one
    texture tile covers, and the only way to check that claim has a scale is to measure the
    surface it lands on.  A 400 cm tile on the 12 000 cm slab is 30 repeats; the same tile on the
    400 cm machine is 1 repeat, and the second is a defect.
    """
    path = os.path.join(GEO_OUT, obj_name + ".obj")
    if not os.path.isfile(path):
        return None
    try:
        with io.open(path, "r", errors="replace") as fh:
            t = fh.read()
    except Exception as exc:
        warn("could not read %s: %s" % (path, exc))
        return None
    vs = re.findall(r"(?m)^v\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)", t)
    us = re.findall(r"(?m)^vt\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)", t)
    faces = len(re.findall(r"(?m)^f ", t))
    usemtl = sorted(set(x.strip() for x in re.findall(r"usemtl\s+(.+)", t)))
    if not vs:
        return None
    X = [float(v[0]) for v in vs]
    Y = [float(v[1]) for v in vs]
    Z = [float(v[2]) for v in vs]
    Uu = [float(v[0]) for v in us] or [0.0]
    Vv = [float(v[1]) for v in us] or [0.0]
    half = max(max(abs(min(X)), abs(max(X))), max(abs(min(Y)), abs(max(Y))),
               max(abs(min(Z)), abs(max(Z))))
    return {
        "obj": obj_name, "path": path, "bytes": os.path.getsize(path),
        "verts": len(vs), "faces": faces, "uv_pairs": len(us),
        "x_cm": [min(X), max(X)], "y_cm": [min(Y), max(Y)], "z_cm": [min(Z), max(Z)],
        "size_cm": [max(X) - min(X), max(Y) - min(Y), max(Z) - min(Z)],
        "u_range": [min(Uu), max(Uu)], "v_range": [min(Vv), max(Vv)],
        "u_span": max(Uu) - min(Uu), "v_span": max(Vv) - min(Vv),
        # THE SOUND EXTENT COMPARISON.  `geo_half_cm` is the largest absolute world coordinate,
        # i.e. the largest half-extent from the origin.  `uv_extent_cm` is the largest absolute UV
        # coordinate times CM_PER_UV.  If UV == metres then these are EQUAL, whatever the axis
        # layout, because a UV can never name a distance the geometry does not have.
        "geo_half_cm": half,
        "uv_extent_cm": max(max(abs(min(Uu)), abs(max(Uu))),
                            max(abs(min(Vv)), abs(max(Vv)))) * CM_PER_UV,
        "usemtl": usemtl,
    }


def preflight(with_extras):
    say("")
    say("=" * 78)
    say("STAGE 0  PREFLIGHT  --  geometry, UV scale, borrowed assets, actor census.  No writes.")
    say("=" * 78)
    say("")
    RESULT["preflight"]["ran"] = True
    pf = RESULT["preflight"]

    # ---- A. the five geometries, and the UV cross-check ---------------------------------------
    say("  A.  THE FIVE FACTORY GEOMETRIES  (measured from _staging/geo/*.obj, not assumed)")
    say("      %-19s %6s %6s  %-26s %10s" % ("obj", "verts", "faces", "size X x Y x Z (cm)",
                                            "uv extent"))
    for mesh, _folder, authored_grp, _nbytes, _before in SLOTS:
        stem = mesh[:-3] if mesh.endswith("_v2") else mesh
        g = measure_obj(stem) or measure_obj(mesh)
        if g is None:
            unfilled(mesh, "no readable .obj at _staging/geo/%s[.obj] -- the geometry cannot be "
                           "measured, so the tile_cm in its recipe is unbacked" % stem)
            continue
        pf["geometries"].append(g)
        say("      %-19s %6d %6d  %-26s %10.0f cm"
            % (g["obj"], g["verts"], g["faces"],
               "%d x %d x %d" % (g["size_cm"][0], g["size_cm"][1], g["size_cm"][2]),
               g["uv_extent_cm"]))
        say("          usemtl groups on disk: %s" % (", ".join(g["usemtl"]) or "<none>"))
        # THE UV SCALE CROSS-CHECK, in the only form that is sound for this geometry.
        #
        # The first version of this check compared u_span x 100 against the LONGEST WORLD AXIS and
        # FAILED SM_FactoryMachine (554 cm of UV for a 400 cm mesh) -- a FALSE FAILURE that would
        # have blocked a correct run, which is the dangerous half of the author_audio_zones.py
        # inversion.  The geometry was right and the check was wrong, and the reason is in the OBJ
        # header: "Z-up on write (positions and normals both swap components 1<->2)".  The UVs are
        # computed per triangle by gen_factory.py:20-30 from whichever two axes the face normal
        # leaves out, so on a closed box the u and v ranges are a UNION over faces, not any one
        # axis.  The machine's u max is 3.540, which is exactly its 354 cm height, and its u min is
        # -2.000, its 200 cm X half-extent: the union of two different faces' axes.
        #
        # The sound invariant needs no assumption about axes at all: a UV coordinate can never name
        # a distance the geometry does not have, so max|uv| x CM_PER_UV must EQUAL the largest
        # absolute world coordinate.  Measured, it is exact on all five -- 6000, 6000, 354, 800 and
        # 600 cm -- which is the actual proof that CM_PER_UV = 100 is right for this level.
        geo, uv = g["geo_half_cm"], g["uv_extent_cm"]
        if geo <= 0:
            fail("%s: the mesh has no extent, so the UV cross-check cannot run" % mesh)
        else:
            ratio = uv / geo
            verdict = "EQUAL -- CM_PER_UV=%.0f confirmed" % CM_PER_UV if abs(ratio - 1.0) < 0.02 \
                else ("uv %s the geometry by %.0f%%" % ("STRETCHED past" if ratio > 1 else
                                                       "compressed inside",
                                                       abs(ratio - 1.0) * 100))
            say("          UV cross-check: max|uv| x %.0f = %.0f cm vs largest world coordinate "
                "%.0f cm  ->  %s" % (CM_PER_UV, uv, geo, verdict))
            if ratio > 1.02:
                fail("%s: the UVs claim %.0f cm of surface but the mesh's largest coordinate is "
                     "%.0f cm, so the texture is stretched past the geometry -- CM_PER_UV=%.0f is "
                     "wrong for this level and every tiling number derived from it is wrong too.  "
                     "Do not run --real." % (mesh, uv, geo, CM_PER_UV))
            elif ratio < 0.5:
                fail("%s: the UVs only reach %.0f cm against a %.0f cm mesh, so the texture is "
                     "compressed to under half scale and every tile_cm in the plan is wrong by more "
                     "than 2x.  Do not run --real." % (mesh, uv, geo))
        if g["usemtl"] and authored_grp not in g["usemtl"]:
            note("%s: the OBJ's usemtl group is %s but SLOTS expects %r -- stage 4 reads the real "
                 "slot name off the asset and reports it, it does not assert this"
                 % (mesh, ", ".join(g["usemtl"]), authored_grp))

    # ---- B. every borrowed texture must exist at its package path ----------------------------
    say("")
    say("  B.  BORROWED TEXTURES  --  READ-ONLY, and every one must already exist on disk.")
    say("      There is no import stage.  A missing map here is a hard failure, not a fetch.")
    n_ok = 0
    for key, b in BORROW.items():
        for mapn in b["maps"]:
            pkg = texture_asset_path(key, mapn)
            disk = texture_disk_path(pkg)
            if os.path.isfile(disk):
                size = os.path.getsize(disk)
                n_ok += 1
                pf["borrowed_present"].append({"package": pkg, "bytes": size})
                flag = ""
                seen = b["bytes_seen"].get(texture_asset_name(key, mapn))
                if seen is not None and abs(seen - size) > 4096:
                    flag = "  <-- SIZE CHANGED since 2026-09-30 (%d)" % seen
                    warn("%s is %d B on disk, was %d B on 2026-09-30 -- it was re-imported, so the "
                         "aspect in BORROW may be stale and stage 1 will re-measure it"
                         % (pkg, size, seen))
                say("      OK   %-62s %9d B%s" % (pkg, size, flag))
            else:
                pf["borrowed_missing"].append({"package": pkg, "expected_disk": disk})
                fail("borrowed texture %s is NOT on disk (%s) -- this script does not import, so "
                     "the recipe that needs it cannot be built" % (pkg, disk))
        px = b.get("source_px")
        say("      aspect %-12s %s"
            % (key, ("source %d x %d  ->  %s  [%s]"
                     % (px[0], px[1], "2:1, V HALVED" if two_to_one_from(px) else "1:1, no "
                        "correction", b["measured_from"])) if px else b["measured_from"]))
    say("")
    say("      %d borrowed texture assets present, %d missing.  sRGB is NOT set by this script (it "
        "imports nothing); stage 1 REPORTS each asset's actual ColorSpaceMode instead." % (n_ok,
                                                                                         len(
                                                                                             pf[
                                                                                                 "borrowed_missing"])))

    # ---- C. the actor census -----------------------------------------------------------------
    say("")
    say("  C.  ACTOR CENSUS  --  L_FactoryNight's 82 SM_* tokens: 15 mesh assets + 67 actor labels")
    say("      The write is on the MESH, so every instance of those five meshes is fixed by the")
    say("      same call.  This table is how many of the level's 67 actors that reaches.")
    say("      %-16s %5s   %s" % ("label prefix", "count", "what the write reaches"))
    for pref, cnt, tgt in ACTOR_CENSUS_EXPECTED:
        say("      %-16s %5d   %s" % (pref, cnt, tgt))
        pf["actor_census"][pref] = {"count": cnt, "reaches": tgt, "verified": False}
    say("      %-16s %5d   -> the 120 m slab this whole script exists for" % ("SM_FactoryFloor", 1))
    pf["actor_census"]["SM_FactoryFloor"] = {"count": 1, "reaches": "SM_FactoryFloor_v2",
                                             "verified": False}
    say("")
    say("      CAVEAT, STATED NOT IMPLIED: the actor -> mesh mapping above is a READING of the name")
    say("      table, not a measurement.  Only an editor that opens the level can resolve which of")
    say("      the 15 mesh assets each of the 67 actors actually instances, and stage 8 (--with-level)")
    say("      is what does it.  Until then these counts are UNVERIFIED.")

    # ---- D. the plan -------------------------------------------------------------------------
    say("")
    say("  D.  THE PLAN  --  %d material(s) by default%s"
        % (len(DEFAULT_RECIPES),
           ", plus %d extras under --with-extras" % len(EXTRA_RECIPES) if with_extras else
           "  (%d more recipes exist behind --with-extras)" % len(EXTRA_RECIPES)))
    say("      %-20s %-12s %-42s %8s %16s %6s" % ("material", "set", "maps", "tile_cm",
                                                  "UTiling/VTiling", "wet"))
    for r in DEFAULT_RECIPES + (EXTRA_RECIPES if with_extras else []):
        two = two_to_one_from(BORROW[r["set"]].get("source_px"))
        tv = tiling_for_tile_cm(r["tile_cm"], two)
        say("      %-20s %-12s %-42s %8.0f %16s %6.2f"
            % (r["name"], r["set"], ",".join(r["maps"]) or "-", r["tile_cm"],
               "%s / %s" % (tv[0], tv[1]), r["wetness"]))
        say("         maps live in %s   (read-only)" % BORROW[r["set"]]["folder"])
    say("")
    say("      wetness chain: Wet = ScalarParameter(per material) x CollectionParameter(%s.%s,"
        % (MPC_NAME, MPC_PARAM))
    say("      default %.2f).  No Substrate layer blend -- r.Substrate.EnableLayerSupport=False."
        % MPC_RECIPE["wetness"])
    say("")
    say("      slot writes, %d mesh assets under %s:" % (len(SLOTS), FACTORY_FOLDER))
    for mesh, _f, _g, nbytes, before in SLOTS:
        mat = ASSIGN.get(mesh)
        tag = "" if mat in dict((x["name"], x) for x in RECIPES) else "  [NO RECIPE]"
        say("        %-22s %8d B  %-34s -> %s%s"
            % (mesh, nbytes, before, mat, tag))

    healthy = not pf["borrowed_missing"] and not RESULT["unfilled"]
    return healthy


# ============================================================================================
# STAGES 1-8  --  the `unreal` half
# ============================================================================================


class GraphError(RuntimeError):
    pass


def require_editor():
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "author_factory_materials.py needs the `unreal` module for stages 1-8.\n"
            "  * stages 1-8  run INSIDE the editor:\n"
            "        UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject \\\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/"
            "author_factory_materials.py --real\n"
            "  * stage 0 only runs standalone:\n"
            "        %s E:\\GNight\\_staging\\build\\author_factory_materials.py --dry-run\n"
            "  NOTHING HAS BEEN WRITTEN." % PY_STANDALONE)
    U = _u
    return U


def probe(name, *dotted):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING, returns None on absence.

    Never raises: a probe failure is a report line, not a traceback.  Mirrors the sibling
    (ingest_level_materials.py:1649-1665) and is why this script can be run against a build whose
    Python surface has drifted without taking the editor down with it.
    """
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


def need(name, obj):
    if obj is None:
        raise GraphError("required API missing: %s.  See the CAPABILITY REPORT.  Do not work "
                         "around this by guessing -- the engine surface changed." % name)
    return obj


def _norm_enum(s):
    """Collapse an enum name to a comparison key: no underscores, no case, no namespace dots."""
    return "".join(ch for ch in s if ch.isalnum()).lower()


def enum_of(holder_name, *candidates):
    """Resolve an enum member by trying several python spellings, then a NORMALISED pass.

    UE python strips a leading 'b', lowercases the first char, and strips a shared enum prefix, so
    the spelling is version-sensitive: the 5.8 bindings spell TextureGroup as WORLD_NORMAL_MAP
    where the 4.x/5.0 source spells it TEXTUREGROUP_WorldNormalMap -- same member, different python
    name.  A hardcoded list of spellings can only ever be right for the build it was written
    against, so the real attribute list is walked and compared with case and underscores removed,
    and the resolved name is logged so the next run is auditable.
    """
    holder = probe(holder_name, holder_name)
    need(holder_name, holder)
    for c in candidates:
        if hasattr(holder, c):
            return getattr(holder, c)
    keys = set(_norm_enum(c) for c in candidates)
    try:
        available = [a for a in dir(holder) if not a.startswith("_")]
    except Exception:
        available = []
    hits = [a for a in available if _norm_enum(a) in keys]
    if len(hits) == 1:
        say("  NOTE  unreal.%s: %s resolved to %r by normalised match"
            % (holder_name, "/".join(candidates[:2]), hits[0]))
        return getattr(holder, hits[0])
    if len(hits) > 1:
        hits.sort(key=lambda a: (len(a), a))
        warn("unreal.%s: %s matched %d attributes (%s); taking %r"
             % (holder_name, "/".join(candidates[:2]), len(hits), ", ".join(hits[:6]), hits[0]))
        return getattr(holder, hits[0])
    raise GraphError("cannot resolve any of %s from unreal.%s -- the enum exposes %d attributes, "
                     "none of which normalise to a match (e.g. %s).  Inspect it and add the "
                     "correct spelling."
                     % (list(candidates), holder_name, len(available), ", ".join(available[:12])))


def setp(obj, prop, value, owner=""):
    """Set a UObject/USTRUCT property, attribute first then set_editor_property.  Never silent.

    The last exception is carried into the warning: "could not be set" with no reason is what made
    Constant3Vector.constant and Fresnel.base_reflectance sit in the sibling's log as unexplained
    WARNs on nodes that shipped at their defaults.
    """
    last = None
    for attempt in (lambda: setattr(obj, prop, value),
                    lambda: obj.set_editor_property(prop, value)):
        try:
            attempt()
            return True
        except Exception as exc:
            last = "%s: %s" % (type(exc).__name__, exc)
    warn("%s.%s = %r -> could not be set (attribute and set_editor_property both refused; last "
         "error %s)" % (owner or "?", prop, value, last))
    return False


def setp_any(obj, prop, values, owner=""):
    """Try several value encodings for one property and use the first the engine accepts.

    Two engine type changes made single-valued setp silently fail in the sibling:
    UMaterialExpressionFresnel::BaseReflectance is an FVector in 5.1+, not a float, and
    UMaterialExpressionConstant3Vector::Constant is an FLinearColor in some 5.x builds and an
    FVector in others.  Both were WARNs that never aborted, so the nodes shipped at their defaults.
    Trying encodings in order fixes the root cause rather than special-casing two call sites.
    """
    for v in values:
        if setp(obj, prop, v, owner):
            return True
    return False


def find_property(obj, candidates):
    """Return the first candidate name the object exposes as a property, else None.

    UObject.get_editor_property RAISES for an unknown name rather than returning None, and setattr
    on a UObject is not a reliable existence test, so a candidate is accepted only after
    get_editor_property has SUCCEEDED on it.  This is what turns "the property is spelled wrong"
    into a discoverable fact instead of a stack of WARNs.
    """
    for c in candidates:
        try:
            obj.get_editor_property(c)
            return c
        except Exception:
            continue
    return None


def vec4(r, g, b, a=1.0):
    return U.LinearColor(float(r), float(g), float(b), float(a))


def expr_pins(expr, prop):
    """Best-effort list of the pin names a UMaterialExpression exposes under `prop`.

    connect_material_expressions returns a bare False when it cannot find a named input, and the
    engine does not say which names it looked for.  This reads the Inputs / Outputs arrays off the
    node so the real names land in the report.  Returns None when the build does not expose the
    array, and the caller then falls back to trying candidates blind.
    """
    try:
        arr = expr.get_editor_property(prop)
    except Exception:
        return None
    names = []
    for pin in (arr or []):
        for key in ("input_name", "output_name", "name"):
            try:
                n = pin.get_editor_property(key)
                if n is not None:
                    names.append(str(n))
                    break
            except Exception:
                continue
    return names


def probe_pins():
    """ONE-SHOT diagnostic: what does 5.8 call the pins, and which connect works?

    connect_material_expressions() returns a bare False on a pin-name miss and says nothing about
    what it looked for, so guessing cost the sibling several full runs.  This builds one scratch
    material, makes a TextureCoordinate and a TextureSampleParameter2D, and prints the real
    property surface plus a matrix of (output, input) attempts.  The scratch asset is deleted
    afterwards.  Cached in PROBE so it runs once per session, not once per material.

    NEVER on the healthy path: it creates and deletes an asset in D_MAT, and a leftover would be a
    new file in /Game that this script's write scope does not mention.
    """
    if PROBE.get("done"):
        return PROBE
    PROBE["done"] = True
    say("")
    say("  --- PIN PROBE (one-shot) ---")
    lib = U.MaterialEditingLibrary
    scratch = None
    try:
        f = U.MaterialFactoryNew()
        scratch = U.AssetToolsHelpers.get_asset_tools().create_asset(
            "_GN_ProbeFactory", D_MAT, None, f)
        if scratch is None:
            say("  PIN PROBE  could not create the scratch material")
            return PROBE
        tc = lib.create_material_expression(scratch, U.MaterialExpressionTextureCoordinate, -400, 0)
        ts = lib.create_material_expression(
            scratch, U.MaterialExpressionTextureSampleParameter2D, -100, 0)
        say("  PIN PROBE  tc=%s  ts=%s" % (tc, ts))
        for label, node in (("TextureCoordinate", tc), ("TextureSampleParameter2D", ts)):
            if node is None:
                continue
            try:
                names = [a for a in dir(node) if not a.startswith("_")]
            except Exception as exc:
                names = ["<dir failed: %s>" % exc]
            say("  PIN PROBE  %s attrs: %s" % (label, ", ".join(names)))
            for prop in ("inputs", "outputs", "input_name", "output_name", "const_coordinate"):
                try:
                    v = node.get_editor_property(prop)
                    say("  PIN PROBE  %s.%s = %r" % (label, prop, v))
                except Exception as exc:
                    say("  PIN PROBE  %s.%s -> RAISES %s: %s"
                        % (label, prop, type(exc).__name__, exc))
        if tc is not None and ts is not None:
            for oname in ("", "UV", "uv0", "Result"):
                for iname in (IN_NAME_TEXTURE, "Coordinates", "coords", "Tex"):
                    try:
                        ok = lib.connect_material_expressions(tc, oname, ts, iname)
                    except Exception as exc:
                        ok = "raised %s" % type(exc).__name__
                    say("  PIN PROBE  connect(out=%r, in=%r) -> %r" % (oname, iname, ok))
                    if ok is True:
                        PROBE["texture_link"] = (oname, iname)
                        return PROBE
    except Exception as exc:
        say("  PIN PROBE  raised %s: %s" % (type(exc).__name__, exc))
    finally:
        if scratch is not None:
            try:
                U.EditorAssetLibrary.delete_asset(scratch.get_path_name())
                say("  PIN PROBE  scratch material deleted")
            except Exception as exc:
                say("  PIN PROBE  scratch delete failed: %s" % exc)
    return PROBE


class Mat(object):
    """A thin wrapper over MaterialEditingLibrary, with node bookkeeping and a failure list.

    Every verb returns the new node or None, records the failure, and keeps going: a material that
    is half-wired is REPORTED, not silently shipped, and stage 4 refuses to write a slot for any
    material that carries an error.  `samples` records (parameter_name, texture_path) for every
    sampling node the graph really got, and stage 3b checks that list against the live asset.
    """

    def __init__(self, asset):
        self.asset = asset
        self.lib = need("MaterialEditingLibrary",
                        probe("MaterialEditingLibrary", "MaterialEditingLibrary"))
        self.nodes = 0
        self.errors = []
        self.samples = []

    def _mk(self, cls_name, x, y, **props):
        cls = probe("expr_" + cls_name, "MaterialExpression" + cls_name)
        if cls is None:
            self.errors.append("unreal.MaterialExpression%s is MISSING" % cls_name)
            return None
        try:
            n = self.lib.create_material_expression(self.asset, cls, int(x), int(y))
        except Exception as exc:
            self.errors.append("create_material_expression(%s) raised %s: %s"
                               % (cls_name, type(exc).__name__, exc))
            return None
        if n is None:
            self.errors.append("create_material_expression(%s) returned None" % cls_name)
            return None
        for k, v in props.items():
            if not setp(n, k, v, cls_name):
                self.errors.append("%s.%s = %r could not be set" % (cls_name, k, v))
        self.nodes += 1
        return n

    def texcoord(self, u, v, x=-1500, y=0):
        n = self._mk("TextureCoordinate", x, y)
        if n is None:
            return None
        # UTiling / VTiling are float UPROPERTYs on the node
        # (MaterialExpressionTextureCoordinate.h:22-26).  They are NOT import settings and NOT
        # material parameters -- this is the only place a tile size can be set.
        if not setp(n, "u_tiling", float(u), "TextureCoordinate"):
            setp(n, "utiling", float(u), "TextureCoordinate")
        setp(n, "v_tiling", float(v), "TextureCoordinate")
        setp(n, "coordinate_index", 0, "TextureCoordinate")
        return n

    def sample(self, tex, tc, x=-1200, y=0, group="PBR", name=""):
        n = self._mk("TextureSampleParameter2D", x, y)
        if n is None:
            return None
        if tex is None:
            # A sample node with a null texture samples the engine default, which looks like a real
            # material and hides the fault.  REFUSE it, loudly.
            self.errors.append("TextureSampleParameter2D %r has no texture: the borrow table's map "
                               "is absent or the asset did not load" % (name or "<unnamed>"))
            return None
        setp(n, "texture", tex, "TextureSampleParameter2D")
        # The parameter name is a LABEL, not a second asset name.  tex.get_name() already returns
        # T_Rust004_Color, so a literal "T_" prefix here produces <T_><T_>Rust004_Color -- the
        # FName a byte scan finds live in 13 of the sibling's 18 shipped materials.  It is used
        # verbatim, and a doubled prefix is a hard error.
        obj_name = str(tex.get_name())
        if obj_name.startswith(TEX_PREFIX + TEX_PREFIX):
            self.errors.append("borrowed texture is named %r, a doubled %r prefix -- the package "
                               "on disk is stale" % (obj_name, TEX_PREFIX))
            return None
        label = name or obj_name
        setp(n, "parameter_name", label, "TextureSampleParameter2D")
        setp(n, "group", group, "TextureSampleParameter2D")
        setp(n, "const_coordinate", 0, "TextureSampleParameter2D")
        if tc is None:
            self.errors.append("%s has no TextureCoordinate to read UVs from -- it would fall "
                               "back to the node's own default coordinate and every tiling number "
                               "in the plan would be silently discarded" % label)
            return None
        if not self.link(tc, "", n, IN_NAME_TEXTURE):
            probe_pins()
            pin = PROBE.get("texture_link")
            if pin is not None and pin[1] != IN_NAME_TEXTURE:
                o, i = pin
                if self.link(tc, o, n, i):
                    self.errors = [e for e in self.errors
                                   if "could not wire TextureCoordinate" not in e]
                    self.samples.append((label, str(tex.get_path_name())))
                    return n
            self.errors.append("could not wire TextureCoordinate -> %s for %s"
                               % (IN_NAME_TEXTURE, label))
            return None
        self.samples.append((label, str(tex.get_path_name())))
        return n

    def scalar(self, name, default, x=-1200, y=400, group="Wetness"):
        n = self._mk("ScalarParameter", x, y)
        if n is None:
            return None
        setp(n, "parameter_name", name, "ScalarParameter")
        setp(n, "default_value", float(default), "ScalarParameter")
        setp(n, "group", group, "ScalarParameter")
        return n

    def vector(self, name, rgb, x=-1200, y=600, group="Paint"):
        n = self._mk("VectorParameter", x, y)
        if n is None:
            return None
        setp(n, "parameter_name", name, "VectorParameter")
        setp(n, "default_value", vec4(*rgb), "VectorParameter")
        setp(n, "group", group, "VectorParameter")
        return n

    def const3(self, rgb, x=-1200, y=800):
        n = self._mk("Constant3Vector", x, y)
        if n is None:
            return None
        r_, g_, b_ = float(rgb[0]), float(rgb[1]), float(rgb[2])
        # 5.8 rejects a Vector for Constant3Vector.Constant -- "Failed to convert type 'Vector' to
        # property 'Constant' (StructProperty)".  The member is an FLinearColor in this build, so
        # that is tried first and Vector stays as the fallback.
        if not setp_any(n, "constant", [U.LinearColor(r_, g_, b_, 1.0), U.Vector(r_, g_, b_)],
                        "Constant3Vector"):
            self.errors.append("Constant3Vector.constant could not be set to (%s, %s, %s); the "
                               "node keeps its default" % (r_, g_, b_))
        return n

    def const1(self, v, x=-1200, y=900):
        n = self._mk("Constant", x, y)
        if n is None:
            return None
        setp(n, "r", float(v), "Constant")
        return n

    def mul(self, a, b, x=-900, y=0):
        n = self._mk("Multiply", x, y)
        if n is None:
            return None
        if a is not None:
            self.link(a, "", n, "A")
        if b is not None:
            self.link(b, "", n, "B")
        return n

    def lerp(self, a, b, alpha, x=-900, y=0):
        n = self._mk("LinearInterpolate", x, y)
        if n is None:
            return None
        if a is not None:
            self.link(a, "", n, "A")
        if b is not None:
            self.link(b, "", n, "B")
        if alpha is not None:
            self.link(alpha, "", n, "Alpha")
        return n

    def add(self, a, b, x=-900, y=0):
        n = self._mk("Add", x, y)
        if n is None:
            return None
        if a is not None:
            self.link(a, "", n, "A")
        if b is not None:
            self.link(b, "", n, "B")
        return n

    def mpc(self, collection, param, x=-1200, y=1300):
        n = self._mk("CollectionParameter", x, y)
        if n is None:
            return None
        setp(n, "collection", collection, "CollectionParameter")
        setp(n, "parameter_name", param, "CollectionParameter")
        setp(n, "group", "Wetness", "CollectionParameter")
        return n

    def link(self, src, out_name, dst, in_name):
        if src is None or dst is None:
            self.errors.append("link %s.%s -> %s.%s has a None endpoint"
                               % (src, out_name, dst, in_name))
            return False
        # connect_material_expressions matches pins by NAME and returns a bare False on a miss,
        # with no hint about what it wanted.  The node's real pin list is read and tried, and a
        # failure records the FULL attempt list -- a bare False is never swallowed.
        attempts = [(out_name or "", in_name)]
        src_pins = expr_pins(src, "outputs")
        dst_pins = expr_pins(dst, "inputs")
        if dst_pins:
            for alt in dst_pins:
                if alt != in_name:
                    attempts.append((out_name or "", alt))
        if src_pins:
            for so in src_pins:
                for o2, i2 in list(attempts):
                    if o2 == (out_name or ""):
                        attempts.append((so, i2))
        last_exc = None
        for o, i in attempts:
            try:
                ok = self.lib.connect_material_expressions(src, o, dst, i)
            except Exception as exc:
                last_exc = "%s: %s" % (type(exc).__name__, exc)
                continue
            if ok:
                if (o, i) != (out_name or "", in_name):
                    note("link pin names: -> %s is really %r -> %r (the documented %r name did "
                         "not resolve)" % (in_name, o, i, in_name))
                return True
        self.errors.append(
            "connect_material_expressions(%s -> %s.%s) returned False; tried %s%s"
            % (src.get_class().get_name(), dst.get_class().get_name(), in_name, attempts,
               (" last error %s" % last_exc) if last_exc else ""))
        return False

    def to_prop(self, src, prop):
        if src is None:
            self.errors.append("to_prop(%s) has a None source" % (prop,))
            return False
        try:
            ok = self.lib.connect_material_property(src, "", prop)
        except Exception as exc:
            self.errors.append("connect_material_property(%s) raised %s: %s"
                               % (prop, type(exc).__name__, exc))
            return False
        if not ok:
            self.errors.append("connect_material_property(%s) returned False" % prop)
        return bool(ok)

    def finish(self):
        try:
            self.lib.recompile_material(self.asset)
        except Exception as exc:
            self.errors.append("recompile_material raised %s: %s" % (type(exc).__name__, exc))
        try:
            self.lib.layout_material_expressions(self.asset)
        except Exception:
            pass
        return not self.errors


def new_material(name, blend="opaque", unlit=False, two_sided=False):
    """Create an empty UMaterial at D_MAT with its render settings, wiping any previous graph.

    An existing material of this name is REUSED and its graph emptied, not deleted and recreated.
    EditorAssetLibrary.delete_asset() leaves the object resident for the rest of the session and
    AssetTools.create_asset() then refuses the same name and returns None.  The graph is emptied
    and then VERIFIED, because the sibling printed "(graph emptied)" unconditionally -- outside the
    `if deleter is not None` -- and a byte scan of M_Home_Roof.uasset then found TWO live sampling
    nodes for the same albedo, which is only possible if a previous run's nodes survived.  A dirty
    graph is a hard error here, not a warning.
    """
    tools = need("AssetToolsHelpers",
                 probe("AssetToolsHelpers", "AssetToolsHelpers")).get_asset_tools()
    asset_path = "%s/%s" % (D_MAT, name)
    asset = None
    if U.EditorAssetLibrary.does_asset_exist(asset_path):
        asset = U.load_asset(asset_path)
        if asset is not None:
            say("  reusing the existing %s" % name)
            before = None
            counter = probe("MaterialEditingLibrary.get_num_material_expressions",
                            "MaterialEditingLibrary", "get_num_material_expressions")
            if counter is not None:
                try:
                    before = int(counter(asset))
                except Exception:
                    before = None
            deleter = probe("MaterialEditingLibrary.delete_all_material_expressions",
                            "MaterialEditingLibrary", "delete_all_material_expressions")
            if deleter is not None:
                try:
                    deleter(asset)
                except Exception as exc:
                    warn("%s: delete_all_material_expressions raised %s: %s"
                         % (name, type(exc).__name__, exc))
            if before:
                after = int(counter(asset)) if counter is not None else None
                say("     graph emptied: %d expressions before, %s after"
                    % (before, "unknown" if after is None else after))
                if after:
                    lister = probe("MaterialEditingLibrary.get_material_expressions",
                                   "MaterialEditingLibrary", "get_material_expressions")
                    one = probe("MaterialEditingLibrary.delete_material_expression",
                                "MaterialEditingLibrary", "delete_material_expression")
                    if lister is not None and one is not None:
                        for e in list(lister(asset)):
                            try:
                                one(asset, e)
                            except Exception as exc:
                                warn("%s: delete_material_expression raised %s: %s"
                                     % (name, type(exc).__name__, exc))
                        left = int(counter(asset)) if counter is not None else None
                        say("     per-node removal: %s expressions left%s"
                            % ("unknown" if left is None else left,
                               "  <-- ABORTING, the graph is NOT clean" if left else ""))
                        if left:
                            raise GraphError(
                                "%d material expressions survived both the bulk and the per-node "
                                "delete, so the rebuilt graph would hold the OLD nodes alongside "
                                "the new ones.  Delete %s in the editor first -- do not ship it."
                                % (left, name))
                    else:
                        raise GraphError(
                            "%d material expressions survived delete_all_material_expressions and "
                            "this build exposes no per-node delete.  Delete %s in the editor "
                            "first." % (after, name))
            else:
                say("     graph emptied: no expression count available on this build; the bulk "
                    "deleter was %s"
                    % ("called" if deleter is not None
                       else "NOT BOUND -- CLEAN GRAPH UNVERIFIED, treat as suspect"))
        else:
            warn("%s exists on disk but did not load; creating a new one" % asset_path)
            asset = None
    if asset is None:
        # AssetTools.create_asset wants a factory INSTANCE.  Handing it the class raises "Cannot
        # nativize 'MaterialFactoryNew' as 'Factory' (ObjectProperty)".
        factory = need("MaterialFactoryNew",
                       probe("MaterialFactoryNew", "MaterialFactoryNew"))()
        asset = tools.create_asset(name, D_MAT, None, factory)
        if asset is None:
            raise GraphError("create_asset(%s) returned None" % name)
    eb = enum_of("BlendMode", "BLEND_OPAQUE", "OPAQUE", "blend_opaque")
    if blend == "translucent":
        eb = enum_of("BlendMode", "BLEND_TRANSLUCENT", "TRANSLUCENT", "blend_translucent")
    setp(asset, "blend_mode", eb, name)
    if unlit:
        sm = enum_of("MaterialShadingModel", "MSM_UNLIT", "UNLIT", "msm_unlit")
        setp(asset, "shading_model", sm, name)
        setp(asset, "translucency_lighting_mode",
             enum_of("TranslucencyLightingMode", "TLM_SURFACE", "SURFACE", "tlm_surface"), name)
    setp(asset, "two_sided", bool(two_sided), name)
    setp(asset, "material_domain",
         enum_of("MaterialDomain", "MD_SURFACE", "SURFACE", "md_surface"), name)
    setp(asset, "opacity_mask_clip_value", 0.3333, name)
    # Nanite is on project-wide (DefaultEngine.ini:111); set the per-material flag if the build
    # exposes it, and RECORD if it does not rather than assuming.  find_property is used rather
    # than hasattr because get_editor_property RAISES on an unknown name, which is the only
    # reliable existence test on a UObject.
    nanite_prop = find_property(asset, ("used_with_nanite", "bUsedWithNanite"))
    if nanite_prop is not None:
        setp(asset, nanite_prop, True, name)
    else:
        note("%s: this build's UMaterial exposes no used-with-nanite property; Nanite usage is "
             "taken from the project default" % name)
    return asset


def build_pbr(m, r, tex, mpc_asset, u, v):
    """The standard graph.  Wetness is scalar parameters on ONE graph, never a layer blend.

    r.Substrate.EnableLayerSupport=False (Config/DefaultEngine.ini:204) is non-negotiable, so the
    four lerps are explicit Lerp / Multiply nodes.  The four targets are the sibling's, verbatim:
    roughness -> 0.18, base colour x0.55, normal x0.40, tint toward (0.06, 0.055, 0.045).
    """
    tc = m.texcoord(u, v)
    # Only sample the maps THIS recipe declares.  A recipe without a Metalness map must not ask for
    # one: a null-texture sample is refused, and that refusal is real information, not noise.
    col = m.sample(tex.get("Color"), tc, -1200, -200, "PBR", name="Albedo")
    nrm = m.sample(tex.get("NormalDX") or tex.get("Normal"), tc, -1200, 0, "PBR", name="Normal")
    rgh = m.sample(tex.get("Roughness") or tex.get("Rough"), tc, -1200, 200, "PBR",
                   name="Roughness")
    met = (m.sample(tex.get("Metalness"), tc, -1200, 400, "PBR", name="Metalness")
           if tex.get("Metalness") is not None else None)
    ao = (m.sample(tex.get("AmbientOcclusion"), tc, -1200, 600, "PBR", name="AO")
          if tex.get("AmbientOcclusion") is not None else None)

    # -- wetness:  Wet = ScalarParameter(mat) * CollectionParameter(global MPC) ------------------
    wet_mat = m.scalar("Wetness", r.get("wetness", 0.0), -1500, 1500, "Wetness")
    wet_mpc = m.mpc(mpc_asset, MPC_PARAM, -1500, 1700) if mpc_asset else None
    if mpc_asset is None:
        note("%s: built WITHOUT %s, so wetness is the material's scalar alone and the global dial "
             "does not reach it" % (r["name"], MPC_NAME))
    wet = m.mul(wet_mat, wet_mpc, -1300, 1600) if wet_mpc is not None else wet_mat

    # -- BaseColour:  albedo * Lerp(1, 0.55, Wet)   then   Lerp(that, WetTint, Wet) ---------------
    base = col
    if r.get("tint"):
        tint = m.vector("PaintTint", r["tint"], -1200, -400, "Paint")
        base = m.mul(col, tint, -900, -300)
    dark = m.lerp(m.const3((1.0, 1.0, 1.0), -1100, -600),
                  m.const3((WET_DEFAULTS["dark_wet"],) * 3, -1100, -500), wet, -900, -500)
    base_dark = m.mul(base, dark, -700, -300)
    wet_tint = m.const3(WET_DEFAULTS["tint"], -900, -700)
    base_final = m.lerp(base_dark, wet_tint, wet, -500, -300)
    m.to_prop(base_final, U.MaterialProperty.MP_BASE_COLOR)

    # -- Normal: Lerp((0.5,0.5,1), N, Lerp(1, 0.40, Wet)) -- the correct way to attenuate a
    #    tangent-space normal into MP_Normal, three nodes, no NormalStrength pin needed.
    flat = m.const3((0.5, 0.5, 1.0), -900, 100)
    nstr = m.lerp(m.const1(WET_DEFAULTS["norm_dry"], -1100, 0),
                  m.const1(WET_DEFAULTS["norm_wet"], -1100, 100), wet, -700, 0)
    n_final = m.lerp(flat, nrm, nstr, -500, 0)
    m.to_prop(n_final, U.MaterialProperty.MP_NORMAL)

    # -- Roughness: Lerp(roughness map, 0.18, Wet), plus any per-material bias ---------------------
    r_out = rgh
    if r.get("roughness") is not None:
        rb = m.scalar("RoughBias", r["roughness"], -1200, 300, "Surface")
        r_out = m.add(rgh, rb, -700, 200)
    r_final = m.lerp(r_out, m.const1(WET_DEFAULTS["rough_wet"], -700, 400), wet, -500, 200)
    m.to_prop(r_final, U.MaterialProperty.MP_ROUGHNESS)

    # -- Metallic: from the map, or a CONSTANT.  A metalness map that reads rust is a lie about
    #    paint, and paint over iron is a dielectric -- MATERIAL_SPEC:3.2.
    if r.get("metallic") == "map" and met is not None:
        m.to_prop(met, U.MaterialProperty.MP_METALLIC)
    elif r.get("metallic") is not None:
        mm = m.scalar("Metallic", r["metallic"], -900, 500, "Surface")
        m.to_prop(mm, U.MaterialProperty.MP_METALLIC)

    if ao is not None:
        m.to_prop(m.mul(ao, m.const1(1.0, -900, 700), -700, 700), U.MaterialProperty.MP_AMBIENT_OCCLUSION)
    else:
        note("%s: %s has no AmbientOcclusion member, so MP_AMBIENT_OCCLUSION is left UNWIRED.  On "
             "a large flat surface that is the difference between a slab that sits in the room and "
             "one that floats on it -- recorded as a gap, not silently accepted."
             % (r["name"], r["set"]))

    if r.get("expose_paint"):
        note("%s: PaintTint is published as a VectorParameter so per-surface variants are INSTANCES "
             "off one shader permutation set rather than two materials." % r["name"])
    return tc


# ============================================================================================
# STAGE 1 -- LOAD the borrowed textures, MEASURED
# ============================================================================================


def measure_runtime_size(tex):
    """The LIVE pixel size of a UTexture2D, via BlueprintGetSizeX / GetSizeY.

    This is the authority on the 2:1 aspect, over the table in BORROW, because the table records a
    zip that may have been re-imported since.  A disagreement between them is a FAIL, not a note.
    """
    w = h = None
    for prop in ("blueprint_get_size_x", "blueprint_get_size_y"):
        fn = probe("Texture." + prop, "Texture", prop)
        if fn is None:
            continue
        try:
            v = int(fn(tex))
        except Exception as exc:
            warn("Texture.%s(%s) raised %s: %s" % (prop, tex.get_name(), type(exc).__name__, exc))
            continue
        if prop.endswith("x"):
            w = v
        else:
            h = v
    if w is None or h is None:
        return None
    return (w, h)


def stage1_load():
    say("")
    say("=" * 78)
    say("STAGE 1  LOAD  --  borrowed textures, READ-ONLY, with their MEASURED size")
    say("=" * 78)
    say("")
    RESULT["load"]["ran"] = True
    loaded = {}
    for key, b in BORROW.items():
        loaded[key] = {}
        measured = None
        for mapn in b["maps"]:
            pkg = texture_asset_path(key, mapn)
            if not U.EditorAssetLibrary.does_asset_exist(pkg):
                fail("borrowed texture %s does not exist in this editor session -- preflight found "
                     "it on disk, so the editor is looking at a stale asset registry" % pkg)
                continue
            tex = U.load_asset(pkg)
            if tex is None:
                fail("load_asset(%s) returned None" % pkg)
                continue
            size = measure_runtime_size(tex)
            if mapn == b["maps"][0] and size is not None:
                measured = size
            # Report the actual colour space rather than setting it: this file may not write a
            # borrowed texture, and a grayscale map left on sRGB gets gamma-crushed
            # (Texture.cpp:772-778 -- TC_Grayscale is NOT in the self-disable list, so it must be
            # pinned by hand or it is wrong by default).
            csm = None
            try:
                csm = str(tex.get_editor_property("color_space_mode"))
            except Exception:
                csm = "<no color_space_mode property on this build>"
            loaded[key][mapn] = tex
            RESULT["load"]["textures"].append(
                {"set": key, "map": mapn, "package": pkg, "px": size, "color_space": csm})
            RESULT["load"]["colorspace"].append({"package": pkg, "color_space": csm,
                                                 "expect": b["srgb_expect"]})
            say("  %-62s px=%-12s colorspace=%s" % (pkg, str(size), csm))
            if mapn != "Color" and csm and "LINEAR" not in csm.upper():
                warn("%s is a NON-COLOR map reading ColorSpaceMode=%s.  sRGB self-disables only for "
                     "TC_Alpha / TC_Normalmap / TC_Masks / HDR -- TC_Grayscale is NOT in that list "
                     "-- so a grayscale roughness / normal / metalness map on sRGB is "
                     "gamma-crushed.  This script may NOT write a borrowed texture; pin it by hand "
                     "or re-import it with ColorSpaceMode=LINEAR." % (pkg, csm))
        tab = b.get("source_px")
        if measured and tab:
            if two_to_one_from(measured) != two_to_one_from(tab):
                fail("%s: the dry-run table says %s but the live texture measures %s -- the source "
                     "was re-imported, so the aspect correction in RECIPES is now wrong.  Fix "
                     "BORROW[%r]['source_px'] to %s."
                     % (key, "2:1" if two_to_one_from(tab) else "1:1",
                        "2:1" if two_to_one_from(measured) else "1:1", key, str(measured)))
            else:
                say("  %-12s runtime %dx%d agrees with the dry-run table -> %s"
                    % (key, measured[0], measured[1],
                       "V HALVED" if two_to_one_from(measured) else "no correction"))
        elif measured:
            say("  %-12s runtime %dx%d -> %s  (this is the measurement the dry run could not make)"
                % (key, measured[0], measured[1],
                   "V HALVED" if two_to_one_from(measured) else "no correction"))
            b["runtime_px"] = measured
    if not any(loaded.values()):
        fail("stage 1 loaded no textures at all -- stages 3-5 have nothing to build from")
    return loaded


def two_to_one_for(key):
    """2:1 or not, from the RUNTIME measurement when there is one, else the dry-run table."""
    b = BORROW[key]
    px = b.get("runtime_px") or b.get("source_px")
    if not px:
        note("%s: neither a runtime nor a table pixel size, so NO aspect correction is applied.  If "
             "the albedo turns out to be 2:1 the texels are stretched 2:1 across the surface."
             % key)
        return False
    return two_to_one_from(px)


# ============================================================================================
# STAGE 2 -- the MPC
# ============================================================================================


def stage2_mpc():
    say("")
    say("=" * 78)
    say("STAGE 2  MPC  --  %s" % MPC_NAME)
    say("=" * 78)
    say("")
    path = "%s/%s" % (D_MPC, MPC_NAME)
    col = None
    if U.EditorAssetLibrary.does_asset_exist(path):
        col = U.load_asset(path)
        say("  reusing the existing %s" % MPC_NAME)
    if col is None:
        factory = need("MaterialLibraryFactory",
                       probe("MaterialLibraryFactory", "MaterialLibraryFactory"))()
        col = U.AssetToolsHelpers.get_asset_tools().create_asset(
            MPC_NAME, D_MPC, None, factory)
        if col is None:
            fail("create_asset(%s) returned None -- the materials will be built with scalar "
                 "wetness only and the global dial will not reach them" % path)
            return None
    sp = U.ScalarParameter()
    setp(sp, "parameter_name", MPC_PARAM, "ScalarParameter")
    setp(sp, "default_value", float(MPC_RECIPE["wetness"]), "ScalarParameter")
    # setp_any, not setp: a TArray<FScalarParameter> handed to set_editor_property can refuse the
    # python list on some builds, and a refusal here means an EMPTY collection that still compiles.
    if not setp_any(col, "scalar_parameters", [[sp], (sp,)], MPC_NAME):
        fail("could not set %s.scalar_parameters -- the collection is left without %s and every "
             "graph that references it will evaluate a constant" % (MPC_NAME, MPC_PARAM))
        return None
    return verify_mpc(col)


def verify_mpc(col):
    """Read the collection BACK and prove the scalar is really in it.

    A MaterialExpressionCollectionParameter whose `collection` is null compiles and evaluates to a
    constant, which looks exactly like a working wetness control and is not one.  So the write is
    verified here, before any graph references it.
    """
    try:
        arr = col.get_editor_property("scalar_parameters")
    except Exception as exc:
        fail("could not read back %s.scalar_parameters: %s" % (MPC_NAME, exc))
        return None
    names = []
    for p in (arr or []):
        try:
            names.append((str(p.get_editor_property("parameter_name")),
                          float(p.get_editor_property("default_value"))))
        except Exception:
            names.append(("<unreadable>", None))
    say("  %s read back: %s" % (MPC_NAME, ", ".join("%s=%s" % (n, v) for n, v in names) or
                                "<EMPTY -- the collection has no scalar>"))
    if MPC_PARAM not in [n for n, _v in names]:
        fail("%s does not contain a scalar named %r after the write, so the wetness chain in every "
             "material is a constant" % (MPC_NAME, MPC_PARAM))
        return None
    return col


# ============================================================================================
# STAGE 3 / 3b -- the materials, and an INDEPENDENT read-back of them
# ============================================================================================


def stage3_materials(loaded, mpc_asset, with_extras):
    say("")
    say("=" * 78)
    say("STAGE 3  MATERIALS  --  %d graph(s)" % (len(DEFAULT_RECIPES) +
                                                  (len(EXTRA_RECIPES) if with_extras else 0)))
    say("=" * 78)
    say("")
    RESULT["materials"]["ran"] = True
    RESULT["materials"]["extras"] = bool(with_extras)
    built = {}
    known = dict((r["name"], r) for r in RECIPES if r["kind"] != "mpc")
    for r in DEFAULT_RECIPES + (EXTRA_RECIPES if with_extras else []):
        say("  --- %s  (set %s) ---" % (r["name"], r["set"]))
        try:
            asset = new_material(r["name"], blend="opaque")
        except GraphError as exc:
            fail("%s: %s" % (r["name"], exc))
            RESULT["materials"]["failed"].append(r["name"])
            continue
        m = Mat(asset)
        two = two_to_one_for(r["set"])
        tv = tiling_for_tile_cm(r["tile_cm"], two)
        say("     tile %.0f cm -> UTiling=%.4f VTiling=%.4f%s"
            % (r["tile_cm"], tv[0], tv[1],
               "   (V halved: the %s albedo is 2:1)" % r["set"] if two else ""))
        # A recipe must not silently get fewer maps than it declares: a missing map is a failure,
        # not a smaller material.
        short = [mp for mp in r["maps"] if loaded.get(r["set"], {}).get(mp) is None]
        if short:
            fail("%s: %s declares %s but %s did not load.  Building a material with fewer maps "
                 "than its recipe is a silent downgrade, so this is refused."
                 % (r["name"], r["set"], ",".join(r["maps"]), ",".join(short)))
            RESULT["materials"]["failed"].append(r["name"])
            continue
        try:
            build_pbr(m, r, loaded[r["set"]], mpc_asset, tv[0], tv[1])
        except GraphError as exc:
            fail("%s: %s" % (r["name"], exc))
            RESULT["materials"]["failed"].append(r["name"])
            continue
        if m.errors:
            for e in m.errors:
                fail("%s: %s" % (r["name"], e))
            RESULT["materials"]["failed"].append(r["name"])
            say("     graph has %d error(s); NOT counted as built" % len(m.errors))
            continue
        m.finish()
        if m.errors:
            for e in m.errors:
                fail("%s (after finish): %s" % (r["name"], e))
            RESULT["materials"]["failed"].append(r["name"])
            continue
        # Counter incremented HERE, in the branch where the engine confirmed every write and
        # Mat.errors is empty -- and nowhere else.
        built[r["name"]] = asset
        RESULT["materials"]["built"][r["name"]] = {
            "set": r["set"], "maps": list(r["maps"]), "tile_cm": r["tile_cm"],
            "u_tiling": tv[0], "v_tiling": tv[1], "two_to_one": bool(two),
            "wetness": r["wetness"], "metallic": r.get("metallic"),
            "extra": bool(r.get("extra")), "nodes": m.nodes,
            "samples": [{"parameter": p, "texture": t} for p, t in m.samples],
        }
        say("     built: %d nodes, %d texture samples: %s"
            % (m.nodes, len(m.samples),
               ", ".join("%s<-%s" % (p, t.rsplit("/", 1)[-1]) for p, t in m.samples)))
    if not built:
        fail("stage 3 built no materials at all")
    return built


def verify_materials(built):
    """STAGE 3b.  INDEPENDENT read-back of the built graphs.

    This does NOT consult RESULT["materials"]["built"] for its verdict.  It walks the live UMaterial
    objects and counts what is really in them, then cross-checks against what stage 3 recorded.  A
    counter and an independent read that disagree is a FAIL, with both numbers printed.  That is
    the author_audio_zones.py inversion turned into a check that can CATCH it, rather than a rule
    that hopes nobody reintroduces it.

    The three defects it is built to make unshippable:
      * a sampling node with a NULL texture, which samples the engine default and looks real;
      * two sampling nodes sharing one texture under different names -- the <T_><T_> doubling that
        shipped in 13 of the sibling's 18 materials;
      * a declared map with no live sampling node, i.e. a recipe quietly downgraded.
    """
    say("")
    say("=" * 78)
    say("STAGE 3b  MATERIAL READ-BACK  --  independent of stage 3's own bookkeeping")
    say("=" * 78)
    say("")
    lister = probe("MaterialEditingLibrary.get_material_expressions",
                   "MaterialEditingLibrary", "get_material_expressions")
    counter = probe("MaterialEditingLibrary.get_num_material_expressions",
                    "MaterialEditingLibrary", "get_num_material_expressions")
    if lister is None or counter is None:
        warn("stage 3b: this build exposes no get_material_expressions / "
             "get_num_material_expressions, so the graphs are UNVERIFIED rather than cleared")
        return True
    for name in sorted(RESULT["materials"]["built"]):
        asset = built.get(name)
        if asset is None:
            fail("stage 3b: %s is in RESULT['materials']['built'] but not in the live map" % name)
            continue
        try:
            exprs = list(lister(asset))
        except Exception as exc:
            fail("stage 3b: get_material_expressions(%s) raised %s: %s"
                 % (name, type(exc).__name__, exc))
            continue
        try:
            n = int(counter(asset))
        except Exception:
            n = len(exprs)
        if n != len(exprs):
            warn("stage 3b: %s get_num_material_expressions says %d but the list has %d -- one of "
                 "the two entry points is lying; the list is trusted here" % (name, n, len(exprs)))
        samples = []
        for e in exprs:
            try:
                if e.get_class().get_name() != "MaterialExpressionTextureSampleParameter2D":
                    continue
            except Exception:
                continue
            t = pn = None
            try:
                t = e.get_editor_property("texture")
            except Exception:
                pass
            try:
                pn = str(e.get_editor_property("parameter_name"))
            except Exception:
                pass
            samples.append((pn, str(t.get_path_name()) if t is not None else None))
        want = dict((s["parameter"], s["texture"])
                    for s in RESULT["materials"]["built"][name]["samples"])
        got = dict(samples)
        nulls = [pn for pn, t in samples if t is None]
        dupes = sorted(set(pn for pn, _t in samples
                           if sum(1 for q, _u in samples if q == pn) > 1))
        shared = {}
        for pn, t in samples:
            if t is not None:
                shared.setdefault(t, []).append(pn)
        shared_bad = [t for t, pns in shared.items() if len(pns) > 1]
        say("  %-22s %3d expressions, %d sampling node(s)" % (name, len(exprs), len(samples)))
        say("      %s" % ", ".join("%s<-%s" % (pn, (t or "NULL").rsplit("/", 1)[-1])
                                  for pn, t in samples))
        if got != want:
            fail("stage 3b: %s has %s but stage 3 recorded %s -- the graph and the plan disagree, so "
                 "the plan is wrong or the write silently changed" % (name, got, want))
        if nulls:
            fail("stage 3b: %s has a sampling node with a NULL texture (%s) -- it samples the engine "
                 "default and looks like a real material" % (name, ", ".join(map(str, nulls))))
        if dupes:
            fail("stage 3b: %s has duplicate sampling parameter names: %s" % (name, ", ".join(dupes)))
        if shared_bad:
            fail("stage 3b: %s has %d texture(s) sampled by more than one node (%s) -- that is the "
                 "doubled-node defect that shipped in 13 of the sibling's materials"
                 % (name, len(shared_bad),
                    "; ".join("%s -> %s" % (t.rsplit("/", 1)[-1], ", ".join(shared[t]))
                              for t in shared_bad)))
    return not RESULT["materials"]["failed"]


# ============================================================================================
# STAGE 4 -- the slot write, on the MESH not the actor
# ============================================================================================


def stage4_slots(built):
    say("")
    say("=" * 78)
    say("STAGE 4  SLOTS  --  StaticMesh.set_material(0, M) on %d mesh assets" % len(SLOTS))
    say("=" * 78)
    say("")
    say("  The fix is on the MESH, not the actor.  Writing slot 0 repairs the asset, so the level")
    say("  needs no override_materials and no re-save, and every instance of these five meshes is")
    say("  fixed by the same call.  BUT SEE THE HEADER: the floor demonstrably renders on a grid")
    say("  its own asset does not carry, so a per-actor override is in play somewhere and this")
    say("  stage alone does not clear it.  Stage 8 is what can.")
    say("")
    s4 = RESULT["slots"]
    s4["ran"] = True
    s4["meshes_expected"] = len(SLOTS)
    ok = bad = 0
    known = dict((r["name"], r) for r in RECIPES if r["kind"] != "mpc")
    for mesh, folder, authored_grp, _nbytes, before_expected in SLOTS:
        mat_name = ASSIGN.get(mesh)
        pkg = "%s/%s" % (folder, mesh)
        row = {"mesh": mesh, "package": pkg, "material": mat_name,
               "material_before_expected": before_expected}
        s4["rows"].append(row)
        if mat_name is None or mat_name not in known:
            unfilled(mesh, "no recipe assigns a material to it (ASSIGN has %r)" % (mat_name,))
            bad += 1
            continue
        if known[mat_name].get("extra") and not RESULT["materials"]["extras"]:
            # THE BRANCH THAT MUST NOT BE SILENT.  An extra material that was not built leaves the
            # mesh on the placeholder, which is the exact state this script exists to remove, so it
            # is a recorded FAILURE and not a skip.  A skip would leave the placeholder in place
            # while printing a clean verdict -- the shape of every false all-clear in this project.
            unfilled(mesh, "%s is an --with-extras material and extras are OFF, so this mesh keeps "
                           "%s, a flat VectorParameter placeholder.  Re-run with --with-extras, or "
                           "accept it deliberately." % (mat_name, DEFAULT_SLOT))
            bad += 1
            continue
        mat = built.get(mat_name)
        if mat is None:
            unfilled(mesh, "%s was not built (see the FAIL above) -- the mesh keeps %s"
                     % (mat_name, DEFAULT_SLOT))
            bad += 1
            continue
        if not U.EditorAssetLibrary.does_asset_exist(pkg):
            unfilled(mesh, "no .uasset at %s -- the mesh asset does not exist in this session, so "
                           "its slot 0 still reads whatever it shipped with" % pkg)
            bad += 1
            continue
        sm = U.load_asset(pkg)
        if sm is None:
            unfilled(mesh, "load_asset(%s) returned None" % pkg)
            bad += 1
            continue
        # Read the CURRENT slot 0 before touching it, so the report shows the transition and a
        # surprise before-state is visible rather than overwritten without a trace.
        try:
            before = sm.get_editor_property("static_materials")
            before_name = str(before[0].get_editor_property("material_slot_name")) if before else None
            before_mat = before[0].get_editor_property("material_interface") if before else None
            before_path = str(before_mat.get_path_name()) if before_mat is not None else None
        except Exception as exc:
            warn("%s: could not read static_materials before the write: %s" % (mesh, exc))
            before_name, before_path = None, None
        row["slot_name"] = before_name
        row["material_before"] = before_path
        if before_name is not None and before_name != authored_grp:
            note("%s: slot 0 is named %r while the OBJ's usemtl group was %r -- expected: UE's "
                 "importer turned that group into defaultMat.  The slot NAME is left as found; only "
                 "the material interface is written." % (mesh, before_name, authored_grp))
        if before_path and before_path.startswith("/Engine/"):
            warn("%s: slot 0 already reads %s -- the MESH ASSET itself is on an /Engine/ material, "
                 "which the 2026-09-30 disk scan did not predict" % (mesh, before_path))
        try:
            # UStaticMesh::SetMaterial is UFUNCTION(BlueprintCallable) under WITH_EDITOR
            # (Engine/Classes/Engine/StaticMesh.h, "Sets a Material given a Material Index").
            sm.set_material(0, mat)
        except Exception as exc:
            unfilled(mesh, "set_material(0, ...) raised %s: %s" % (type(exc).__name__, exc))
            bad += 1
            continue
        # READ BACK OFF THE OBJECT.  `ok` is incremented HERE and nowhere else.
        try:
            after = sm.get_editor_property("static_materials")
            after_mat = after[0].get_editor_property("material_interface") if after else None
            after_path = str(after_mat.get_path_name()) if after_mat is not None else None
        except Exception as exc:
            unfilled(mesh, "could not read static_materials back: %s" % exc)
            bad += 1
            continue
        row["material_after"] = after_path
        if after_path is None:
            unfilled(mesh, "set_material(0) did not take -- the readback is None, which renders as "
                           "the engine default")
            bad += 1
            continue
        if after_path != str(mat.get_path_name()):
            unfilled(mesh, "readback is %s, expected %s" % (after_path, mat.get_path_name()))
            bad += 1
            continue
        ok += 1
        say("  %-22s %-12s %-14s -> %s"
            % (mesh, (before_name or "?")[:12], (before_path or "?").rsplit("/", 1)[-1], after_path))
    s4["meshes_ok"] = ok
    s4["meshes_failed"] = bad
    _names = set(m[0] for m in SLOTS)
    s4["failures"] = [f for f in FAILS if str(f).split(":", 1)[0].strip() in _names]
    say("")
    say("  stage 4: %d/%d mesh slots written and read back, %d left unfilled"
        % (ok, len(SLOTS), len(s4["unfilled"])))
    if bad:
        fail("stage 4 had %d failure(s) on %d mesh(es): %s"
             % (bad, len(s4["unfilled"]), ", ".join(s4["unfilled"]) or "<none recorded>"))
    return bad == 0


# ============================================================================================
# STAGE 5 -- the sentinel.  Re-reads the assets; shares no bookkeeping with stage 4.
# ============================================================================================


def check_no_placeholder_materials():
    """STAGE 5.  Count, by RE-READING the mesh assets, every slot that still reads a /Engine/
    material, None, or the `defaultMat` placeholder.

    This is the check whose absence IS the defect.  Stage 4 verified its own writes by reading the
    object back in the same session, and preflight verified its tables against files on disk, but
    nothing asked the question "does any slot still read the placeholder" -- which is exactly the
    question the captures were answering.  A stage that only checks what it just wrote cannot catch
    a mesh it never wrote.

    SCOPE, stated plainly rather than faked.  This reads the MESH ASSETS, because that is where the
    slot reference lives: FStaticMaterial::MaterialInterface on the UStaticMesh, the same property
    stage 4 writes and the same one a placed actor resolves through when it carries no
    override_materials.  It CANNOT see per-actor override_materials on a placed StaticMeshActor:
    reading those means opening the .umap, which this script's standing contract forbids by default.
    For the factory floor that limit is a known, demonstrated gap, not a formality -- see the
    header.  Stage 8 is the stage that can cross it.
    """
    say("")
    say("=" * 78)
    say("STAGE 5  SENTINEL  --  does any slot still read /Engine/, None, or defaultMat?")
    say("=" * 78)
    say("")
    say("  Scope: the MESH ASSETS' FStaticMaterial slots.  Per-actor override_materials on a placed")
    say("  StaticMeshActor is NOT in scope, and for this level it is not a formality: the floor's own")
    say("  asset reads defaultMat while the render shows a grid, so an override exists somewhere.")
    say("  Until stage 8 runs, the floor's final appearance is UNVERIFIED.")
    say("")
    s = RESULT["sentinel"]
    s["ran"] = True
    n_read = n_slots = 0
    for pkg, _expected, _nbytes in SENTINEL_MESHES:
        name = pkg.rsplit("/", 1)[-1]
        if not U.EditorAssetLibrary.does_asset_exist(pkg):
            s["unreadable"].append({"mesh": pkg, "why": "no .uasset in this session"})
            say("  %-40s NOT READ  -- no .uasset" % name)
            continue
        try:
            sm = U.load_asset(pkg)
            slots = sm.get_editor_property("static_materials") if sm is not None else None
        except Exception as exc:
            s["unreadable"].append({"mesh": pkg, "why": "%s: %s" % (type(exc).__name__, exc)})
            say("  %-40s NOT READ  -- %s: %s" % (name, type(exc).__name__, exc))
            continue
        if not slots:
            s["unreadable"].append({"mesh": pkg, "why": "static_materials is empty or None"})
            say("  %-40s NOT READ  -- static_materials is empty" % name)
            continue
        n_read += 1
        for idx, smat in enumerate(slots):
            n_slots += 1
            try:
                mi = smat.get_editor_property("material_interface")
            except Exception as exc:
                s["unreadable"].append({"mesh": pkg, "slot": idx,
                                        "why": "material_interface raised %s: %s"
                                               % (type(exc).__name__, exc)})
                continue
            p = str(mi.get_path_name()) if mi is not None else None
            if p is None:
                s["null_slots"].append({"mesh": pkg, "slot": idx})
                say("  %-40s slot %d  NULL  <-- renders as the engine default" % (name, idx))
                continue
            if p.startswith("/Engine/"):
                s["engine_slots"].append({"mesh": pkg, "slot": idx, "material": p})
                say("  %-40s slot %d  /Engine/  %s   <-- THIS IS THE DEFECT"
                    % (name, idx, p))
                continue
            if p == DEFAULT_SLOT:
                s["defaultmat_slots"].append({"mesh": pkg, "slot": idx})
                say("  %-40s slot %d  defaultMat  <-- still the flat placeholder" % (name, idx))
                continue
            say("  %-40s slot %d  %s" % (name, idx, p))
    s["meshes_read"] = n_read
    s["slots_read"] = n_slots
    say("")
    say("  read %d of %d mesh assets, %d material slots in total"
        % (n_read, len(SENTINEL_MESHES), n_slots))
    say("  slots on a /Engine/ material .. %d %s"
        % (len(s["engine_slots"]), "  <-- FAIL" if s["engine_slots"] else "(none)"))
    say("  slots reading None ............. %d %s"
        % (len(s["null_slots"]), "  <-- FAIL" if s["null_slots"] else "(none)"))
    say("  slots on defaultMat ........... %d %s"
        % (len(s["defaultmat_slots"]),
           "  <-- the defect, unfixed" if s["defaultmat_slots"] else "(none)"))
    say("  meshes that could not be read .. %d %s"
        % (len(s["unreadable"]), "  <-- NOT CLEARED" if s["unreadable"] else "(none)"))
    for e in s["engine_slots"]:
        unfilled(e["mesh"].rsplit("/", 1)[-1],
                 "sentinel: slot %d reads the engine material %s" % (e["slot"], e["material"]))
    for e in s["null_slots"]:
        unfilled(e["mesh"].rsplit("/", 1)[-1], "sentinel: slot %d reads None" % e["slot"])
    if s["defaultmat_slots"]:
        # A FAIL, not a warning.  defaultMat is a 9 337 B placeholder holding one VectorParameter
        # and no texture samples; a slot on it IS the defect this script exists to fix, so a run
        # that leaves one must not print a clean verdict.
        names = sorted(set(e["mesh"].rsplit("/", 1)[-1] for e in s["defaultmat_slots"]))
        fail("stage 5 found %d slot(s) still on %s (%s) -- those surfaces render as a flat "
             "VectorParameter grey, which is the defect this script exists to remove"
             % (len(s["defaultmat_slots"]), DEFAULT_SLOT, ", ".join(names)))
    if s["engine_slots"] or s["null_slots"]:
        fail("stage 5 found %d slot(s) on a /Engine/ or null material"
             % (len(s["engine_slots"]) + len(s["null_slots"])))
    if s["unreadable"]:
        warn("stage 5 could not read %d mesh asset(s); their slots are UNVERIFIED, not cleared: %s"
             % (len(s["unreadable"]),
                ", ".join(e["mesh"].rsplit("/", 1)[-1] for e in s["unreadable"][:6])))
    return len(s["engine_slots"]) + len(s["null_slots"]) + len(s["defaultmat_slots"])


def stage6_save():
    say("")
    say("=" * 78)
    say("STAGE 6  SAVE")
    say("=" * 78)
    try:
        n = U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        say("  save_dirty_packages -> %s" % n)
    except Exception as exc:
        warn("save_dirty_packages raised %s: %s -- use File > Save All" % (type(exc).__name__, exc))


# ============================================================================================
# STAGE 8 -- the OPT-IN level probe.  Off by default.  The only stage that opens a level.
# ============================================================================================


def stage8_level_probe(clear_overrides, save_level):
    """The per-actor override census -- the measurement preflight could only guess at.

    DEFAULT OFF.  Opening a level is expensive, it is a shared-resource operation, and this
    script's contract otherwise touches no .umap.  With --with-level it enumerates every
    StaticMeshActor in L_FactoryNight and prints the actor -> mesh -> slot -> override table.
    With --clear-overrides it NULLS an override that points at an /Engine/ material, which is the
    one write that can fix the floor, because the floor's own asset is not what is on screen.

    Every clear is READ BACK, and a clear that does not take is a FAIL, not a skip.
    """
    say("")
    say("=" * 78)
    say("STAGE 8  LEVEL PROBE  --  L_FactoryNight, OPT-IN, the per-actor override census")
    say("=" * 78)
    say("")
    lp = RESULT["level_probe"]
    lp["ran"] = True
    smc_cls = probe("StaticMeshComponent", "StaticMeshComponent")
    if smc_cls is None:
        fail("stage 8: this build exposes no StaticMeshComponent, so the override census cannot "
             "run -- the per-actor overrides stay UNVERIFIED")
        return False
    loader = probe("EditorLoadingAndSavingUtils", "EditorLoadingAndSavingUtils")
    if loader is None:
        fail("stage 8: this build exposes no EditorLoadingAndSavingUtils, so the level cannot be "
             "opened from here -- the per-actor overrides stay UNVERIFIED")
        return False
    try:
        lvl = loader.load_map(LEVEL_SHORT)
    except Exception as exc:
        fail("stage 8: load_map(%s) raised %s: %s" % (LEVEL_SHORT, type(exc).__name__, exc))
        return False
    if lvl is None:
        fail("stage 8: load_map(%s) returned None" % LEVEL_SHORT)
        return False
    say("  level loaded: %s" % lvl.get_path_name())
    getter = probe("EditorLevelLibrary.get_all_level_actors", "EditorLevelLibrary",
                   "get_all_level_actors")
    if getter is None:
        getter = probe("UnrealEditorSubsystem.get_all_level_actors", "UnrealEditorSubsystem",
                       "get_all_level_actors")
    if getter is None:
        warn("stage 8: no get_all_level_actors on this build -- the per-actor census is UNVERIFIED")
        return False
    actors = []
    for a in getter():
        try:
            if a.get_class().get_name() == "StaticMeshActor":
                actors.append(a)
        except Exception:
            continue
    lp["actors"] = len(actors)
    say("  %d StaticMeshActor(s) in the level" % len(actors))
    say("")
    say("  %-26s %-38s %-34s %s" % ("actor", "mesh", "slot 0 material", "override"))
    for a in actors:
        try:
            comps = a.get_components_by_class(smc_cls)
            comp = comps[0] if comps else None
            if comp is None:
                continue
            sm = comp.get_editor_property("static_mesh")
            sm_path = str(sm.get_path_name()) if sm is not None else "<null>"
            ov = comp.get_editor_property("override_materials")
            ov_list = [str(x.get_path_name()) if x is not None else "None" for x in (ov or [])]
            asset = sm.get_editor_property("static_materials") if sm is not None else []
            slot0 = str(asset[0].get_editor_property("material_interface").get_path_name()) \
                if asset else "<no slots>"
        except Exception as exc:
            say("  %-26s <UNREADABLE: %s: %s>" % (str(a.get_name())[:26], type(exc).__name__, exc))
            continue
        try:
            alabel = str(a.get_actor_label())
        except Exception:
            alabel = str(a.get_name())
        say("  %-26s %-38s %-34s %s"
            % (alabel[:26], sm_path.rsplit("/", 1)[-1], slot0.rsplit("/", 1)[-1],
               ", ".join(ov_list) if ov_list else "-"))
        engine_ov = [i for i, p in enumerate(ov_list) if p.startswith("/Engine/")]
        if ov_list and any(p != "None" for p in ov_list):
            lp["overrides"].append({"actor": alabel, "mesh": sm_path,
                                    "overrides": list(ov_list)})
            if engine_ov:
                say("      ^ PER-ACTOR OVERRIDE ON AN /Engine/ MATERIAL -- this actor, not its "
                    "mesh asset, is what you see on screen")
                if clear_overrides:
                    new = list(ov)
                    for i in range(len(new)):
                        new[i] = None
                    try:
                        comp.set_editor_property("override_materials", new)
                        back = comp.get_editor_property("override_materials")
                        back_list = [str(x.get_path_name()) if x is not None else "None"
                                     for x in (back or [])]
                        if any(p.startswith("/Engine/") for p in back_list):
                            fail("stage 8: cleared the override on %s but the readback still shows "
                                 "%s" % (alabel, back_list))
                        else:
                            lp["cleared"].append(alabel)
                            say("      CLEARED and read back: %s" % back_list)
                    except Exception as exc:
                        fail("stage 8: set override_materials on %s raised %s: %s"
                             % (alabel, type(exc).__name__, exc))
    say("")
    say("  actors with ANY override: %d   /Engine/ overrides cleared: %d"
        % (len(lp["overrides"]), len(lp["cleared"])))
    if lp["overrides"] and not clear_overrides:
        warn("stage 8 found %d actor(s) carrying an override but --clear-overrides was not given, "
             "so nothing was changed.  Those actors may still show a material their mesh asset no "
             "longer has." % len(lp["overrides"]))
    if save_level:
        RESULT["level_probe"]["level_saved"] = True
        stage6_save()
    else:
        RESULT["level_probe"]["level_saved"] = False
        say("  --save-level was NOT given, so the .umap on disk is unchanged.  The in-memory clears")
        say("  above are discarded when the editor closes -- re-run with --save-level to keep them.")
    return True


# ============================================================================================
# STAGE 7 -- the closing self-check
# ============================================================================================


def closing_selfcheck(with_level):
    """Return (ok, reason).  Prints the counts it checked, and never a bare reassurance."""
    say("")
    say("=" * 78)
    say("STAGE 7  CLOSING SELF-CHECK  --  derived from RESULT, with the counts it checked")
    say("=" * 78)
    say("")
    problems = []
    s3, s4, sn = RESULT["materials"], RESULT["slots"], RESULT["sentinel"]

    # --- A. did the material stage run at all -------------------------------------------------
    if not s3["ran"]:
        problems.append("stage 3 did NOT run -- no material was authored, so no slot verdict "
                        "exists")
        say("  A. materials ............................. NOT RUN -> slots UNVERIFIED")
    else:
        say("  A. materials built ...................... %d  %s"
            % (len(s3["built"]), ", ".join(sorted(s3["built"]))))
        say("     materials failed ..................... %d  %s"
            % (len(s3["failed"]), ", ".join(s3["failed"])))
        if s3["failed"]:
            problems.append("%d material(s) failed: %s" % (len(s3["failed"]), ", ".join(s3["failed"])))
        extras_wanted = [r["name"] for r in EXTRA_RECIPES]
        extras_built = [n for n in extras_wanted if n in s3["built"]]
        say("     extras requested by --with-extras ... %s"
            % (", ".join(extras_wanted) if s3["extras"] else "no (off by default)"))
        if s3["extras"] and len(extras_built) != len(extras_wanted):
            problems.append("--with-extras was asked for but only %d of %d extras were built"
                            % (len(extras_built), len(extras_wanted)))

    # --- B. did the slot stage run ------------------------------------------------------------
    if not s4["ran"]:
        problems.append("stage 4 did NOT run (--skip-slots, or stage 3 failed) -- every material "
                        "slot in this level is UNVERIFIED by this run")
        say("  B. slot stage ........................... NOT RUN -> slots UNVERIFIED")
    else:
        say("  B. mesh slots written and read back ...... %d of %d expected"
            % (s4["meshes_ok"], s4["meshes_expected"]))
        if s4["meshes_ok"] != s4["meshes_expected"]:
            problems.append("stage 4 wrote %d of %d mesh slots"
                            % (s4["meshes_ok"], s4["meshes_expected"]))
        say("     stage-4 failures recorded ............. %d" % len(s4["failures"]))
        if s4["failures"]:
            problems.append("%d stage-4 failure(s) recorded" % len(s4["failures"]))
        say("     meshes left UNFILLED .................. %d  %s"
            % (len(s4["unfilled"]), (", ".join(s4["unfilled"])) if s4["unfilled"] else ""))
        if s4["unfilled"]:
            problems.append("%d mesh(es) left unfilled by stage 4: %s"
                            % (len(s4["unfilled"]), ", ".join(s4["unfilled"])))

    # --- C. the sentinel ----------------------------------------------------------------------
    if not sn["ran"]:
        problems.append("stage 5 (the sentinel) did NOT run -- no slot was checked against the "
                        "engine default or the placeholder, which is the check that would catch "
                        "this level's actual defect")
        say("  C. sentinel ............................. NOT RUN -> no slot checked")
    else:
        say("  C. sentinel: mesh assets read ........... %d of %d" % (sn["meshes_read"],
                                                                      len(SENTINEL_MESHES)))
        say("     material slots read .................. %d" % sn["slots_read"])
        say("     slots on a /Engine/ material ......... %d  %s"
            % (len(sn["engine_slots"]),
               ("<-- FAIL: " + ", ".join("%s[%d]" % (e["mesh"].rsplit("/", 1)[-1], e["slot"])
                                         for e in sn["engine_slots"])) if sn["engine_slots"]
               else "(none)"))
        say("     slots reading None ................... %d  %s"
            % (len(sn["null_slots"]), "<-- FAIL" if sn["null_slots"] else "(none)"))
        say("     slots on defaultMat ................. %d  %s"
            % (len(sn["defaultmat_slots"]), "<-- FAIL" if sn["defaultmat_slots"] else "(none)"))
        say("     meshes unreadable .................... %d  %s"
            % (len(sn["unreadable"]), "-> UNVERIFIED, not cleared" if sn["unreadable"]
               else "(none)"))
        if sn["engine_slots"] or sn["null_slots"] or sn["defaultmat_slots"]:
            problems.append("sentinel found %d bad slot(s): %d /Engine/, %d null, %d defaultMat"
                            % (len(sn["engine_slots"]) + len(sn["null_slots"])
                               + len(sn["defaultmat_slots"]), len(sn["engine_slots"]),
                               len(sn["null_slots"]), len(sn["defaultmat_slots"])))
        if sn["meshes_read"] != len(SENTINEL_MESHES):
            problems.append("sentinel read %d of %d mesh assets, so %d are UNVERIFIED"
                            % (sn["meshes_read"], len(SENTINEL_MESHES),
                               len(SENTINEL_MESHES) - sn["meshes_read"]))
        if sn["unreadable"]:
            problems.append("sentinel could not read %d mesh asset(s)" % len(sn["unreadable"]))

    # --- D. the level probe, and the one thing that CANNOT be verified without it -------------
    lp = RESULT["level_probe"]
    say("")
    say("  D. per-actor override probe .............. %s"
        % ("ran: %d actors, %d with overrides, %d cleared" % (lp["actors"], len(lp["overrides"]),
                                                              len(lp["cleared"]))
           if lp["ran"] else "NOT RUN (--with-level was not given)"))
    if not lp["ran"]:
        # This is a NOTE, not a failure, and the difference is deliberate.  A missing measurement
        # is not a broken one.  But it is also not a clearance, so the final success line below is
        # qualified rather than dropped -- the floor's on-screen appearance is UNVERIFIED until
        # this stage runs, and the report must say so where a caller will actually read it.
        say("     NOT A FAILURE, but NOT A CLEARANCE EITHER.  The floor's own asset does not carry")
        say("     the grid the capture shows, so a per-actor override to WorldGridMaterial is")
        say("     inferred but UNVERIFIED.  Run with --with-level --clear-overrides --save-level.")
    else:
        if lp["overrides"] and not lp["cleared"]:
            problems.append("stage 8 found %d actor override(s) and cleared none"
                            % len(lp["overrides"]))
        if with_level and not lp.get("level_saved"):
            say("     NOTE: the .umap was NOT saved, so any clear above is discarded on close.")

    # --- E. the combined lists, and the counts behind any success -----------------------------
    say("")
    say("  E. RESULT['unfilled'] .................... %d  %s"
        % (len(RESULT["unfilled"]), (", ".join(RESULT["unfilled"])) if RESULT["unfilled"] else ""))
    if RESULT["unfilled"]:
        problems.append("%d mesh(es) in RESULT['unfilled']: %s"
                        % (len(RESULT["unfilled"]), ", ".join(RESULT["unfilled"])))
    say("     global FAIL lines ..................... %d" % len(FAILS))
    say("     global WARN lines ..................... %d" % len(WARNS))
    if FAILS:
        problems.append("%d recorded failure(s) in total" % len(FAILS))

    # --- F. the only success statement this file is allowed to make --------------------------
    say("")
    if not problems:
        say("  %d of %d mesh assets now read a real material in slot 0, verified by re-reading the"
            % (s4["meshes_ok"], s4["meshes_expected"]))
        say("  asset rather than by this script's own bookkeeping; the sentinel independently read")
        say("  %d of %d mesh assets and %d material slots, and found 0 /Engine/, 0 null and"
            % (sn["meshes_read"], len(SENTINEL_MESHES), sn["slots_read"]))
        say("  0 defaultMat.")
        if not lp["ran"]:
            say("")
            say("  QUALIFIED, and the qualification is part of the verdict: this run did NOT open")
            say("  the level, so it did NOT see any per-actor override_materials.  The floor's")
            say("  ON-SCREEN appearance is UNVERIFIED even though its mesh asset is now correct.")
        return True, ("stage 4 wrote %d/%d mesh slots, sentinel read %d/%d mesh assets and %d "
                      "slots, 0 /Engine/, 0 null, 0 defaultMat, 0 unfilled, 0 failures%s"
                      % (s4["meshes_ok"], s4["meshes_expected"], sn["meshes_read"],
                         len(SENTINEL_MESHES), sn["slots_read"],
                         "" if lp["ran"] else "; per-actor overrides UNVERIFIED (no --with-level)"))
    say("  SELF-CHECK FAILED on %d item(s):" % len(problems))
    for p in problems:
        say("    - %s" % p)
    return False, "self-check FAILED on %d item(s): %s" % (len(problems), "; ".join(problems[:4]))


# ============================================================================================
# THE VERDICT IS WRITTEN TO DISK ON EVERY EXIT PATH
# ============================================================================================


def dump_reports():
    try:
        with io.open(REPORT_TXT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(ROWS) + "\n")
    except Exception:
        pass
    try:
        with io.open(REPORT_JSON, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(RESULT, indent=2, default=str, sort_keys=False))
            fh.write("\n")
    except Exception:
        pass


def finish(exit_code, verdict_reason, elapsed, mode):
    """Write the verdict into ROWS and RESULT, then the two report files, then return exit_code.

    The verdict is written to DISK before this function returns, on every exit path including the
    unhandled-exception path.  That is the whole point: under -ExecutePythonScript= the process
    exit code is the editor's, not this file's, and a teardown fault after this script returns will
    hide any code it chose.  A caller that reads factory_materials_report.txt cannot be fooled by
    a crash in the host's teardown.

    The last line of the .txt is `AUTHOR_FACTORY_MATERIALS VERDICT: PASS|FAIL ...` and is
    machine-greppable.  RESULT["verdict"] in the .json carries the same fields.
    """
    v = RESULT["verdict"]
    v["pass"] = exit_code == 0
    v["exit_code"] = exit_code
    v["mode"] = mode
    v["reason"] = verdict_reason
    v["failures"] = len(FAILS)
    v["warnings"] = len(WARNS)
    v["unfilled"] = list(RESULT["unfilled"])
    v["engine_slots"] = len(RESULT["sentinel"]["engine_slots"])
    v["null_slots"] = len(RESULT["sentinel"]["null_slots"])
    v["defaultmat_slots"] = len(RESULT["sentinel"]["defaultmat_slots"])
    v["sentinel_ran"] = bool(RESULT["sentinel"]["ran"])
    v["sentinel_meshes_read"] = RESULT["sentinel"]["meshes_read"]
    v["sentinel_slots_read"] = RESULT["sentinel"]["slots_read"]
    v["stage4_ran"] = bool(RESULT["slots"]["ran"])
    v["stage4_meshes_ok"] = RESULT["slots"]["meshes_ok"]
    v["stage4_meshes_expected"] = RESULT["slots"]["meshes_expected"]
    v["materials_built"] = sorted(RESULT["materials"]["built"])
    v["materials_failed"] = list(RESULT["materials"]["failed"])
    v["extras"] = bool(RESULT["materials"]["extras"])
    v["level_probe_ran"] = bool(RESULT["level_probe"]["ran"])
    v["level_overrides_found"] = len(RESULT["level_probe"]["overrides"])
    v["level_overrides_cleared"] = len(RESULT["level_probe"]["cleared"])
    v["per_actor_overrides_verified"] = bool(RESULT["level_probe"]["ran"])
    v["meshes_total"] = len(SLOTS)
    v["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if elapsed is not None:
        v["elapsed_s"] = round(elapsed, 1)
    say("")
    say("AUTHOR_FACTORY_MATERIALS VERDICT: %s  mode=%s exit=%d failures=%d unfilled=%d "
        "engine_slots=%d defaultmat_slots=%d -- %s"
        % ("PASS" if exit_code == 0 else "FAIL", mode, exit_code, len(FAILS),
           len(RESULT["unfilled"]), len(RESULT["sentinel"]["engine_slots"]),
           len(RESULT["sentinel"]["defaultmat_slots"]), verdict_reason))
    say("")
    say("  This line is the verdict.  A caller MUST NOT use the exit code of an editor-driven run:")
    say("  under -ExecutePythonScript= the exit status is Unreal's, and a host teardown fault after")
    say("  this script returns will hide any code this file chose.  Grep this line instead.")
    dump_reports()
    return exit_code


# ============================================================================================
# MAIN
# ============================================================================================


def main(argv):
    ap = argparse.ArgumentParser(
        description="Material family for L_FactoryNight.  Stage 0 is standalone; stages 1-8 need "
                    "the Unreal editor's Python.",
        add_help=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="stage 0 only: verify the geometry, the UV scale, the borrowed asset "
                         "paths and print the plan.  Touches no .uasset, no .umap and no Config, "
                         "but it DOES rewrite the two report files.")
    ap.add_argument("--real", action="store_true",
                    help="run inside the editor.  Required for every write; --dry-run outranks it.")
    ap.add_argument("--with-extras", action="store_true",
                    help="also author M_Factory_Column and M_Factory_Shelf and repoint those two "
                         "meshes.  Without it, stage 4 records those two meshes as UNFILLED on "
                         "purpose -- a placeholder left in place silently is the failure mode "
                         "this file exists to prevent.")
    ap.add_argument("--with-level", action="store_true",
                    help="OPT-IN.  Open L_FactoryNight and run the per-actor override census.  This "
                         "is the ONLY stage that opens a level and the only one that can see an "
                         "override_materials, which the floor demonstrably has.")
    ap.add_argument("--clear-overrides", action="store_true",
                    help="with --with-level: null a per-actor override pointing at an /Engine/ "
                         "material, and read the clear back.  Still needs --save-level to persist.")
    ap.add_argument("--save-level", action="store_true",
                    help="with --with-level: save the .umap.  OFF by default; without it the .umap "
                         "on disk is unchanged and any cleared override is discarded on close.")
    args = ap.parse_args(argv)

    t0 = time.time()
    say("=" * 78)
    say("AUTHOR_FACTORY_MATERIALS  --  L_FactoryNight material family")
    say("=" * 78)
    say("  target level   : L_FactoryNight  (263 119 B, 15 mesh assets, 67 StaticMeshActors)")
    say("  new assets     : %d material(s) + 1 MPC, all under %s" % (len(DEFAULT_RECIPES),
                                                                     D_ROOT))
    say("  slot writes    : %d mesh assets under %s" % (len(SLOTS), FACTORY_FOLDER))
    say("  borrowed maps  : %d existing .uasset textures, READ-ONLY, no import stage"
        % sum(len(b["maps"]) for b in BORROW.values()))
    say("  dry run rewrites exactly these two files, and nothing else:")
    say("    %s" % REPORT_TXT)
    say("    %s" % REPORT_JSON)
    say("")

    if args.clear_overrides and not args.with_level:
        warn("--clear-overrides was given without --with-level, so it does nothing: clearing an "
             "override requires the level open.  Add --with-level.")
    if args.save_level and not args.with_level:
        warn("--save-level was given without --with-level, so it does nothing: no .umap is open.  "
             "Add --with-level.")
    if args.with_extras:
        say("  --with-extras : ON, so %d materials will be authored (not 3)."
            % (len(DEFAULT_RECIPES) + len(EXTRA_RECIPES)))
    else:
        say("  --with-extras : OFF.  M_Factory_Column and M_Factory_Shelf will NOT be built, and")
        say("                  their two meshes will be recorded as UNFILLED -- deliberately, not")
        say("                  silently.  They keep the flat placeholder until you ask for them.")
    say("")

    # preflight's return is a NARROW hint (no missing borrow, no unfilled mesh), recorded for the
    # report.  It is deliberately NOT the gate -- see the FAILS-based gate below and the note there.
    RESULT["preflight"]["healthy_hint"] = bool(preflight(args.with_extras))

    if args.dry_run or not args.real:
        say("")
        say("=" * 78)
        say("DRY RUN  --  no .uasset, no .umap and no Config is touched.")
        say("=" * 78)
        say("")
        say("  It rewrites the two report files listed above.  It makes NO claim about any material")
        say("  slot: stages 4, 5, 3b and 7 all need the editor.")
        say("")
        if FAILS:
            # THE INVERTED-VERIFIER TRAP, in the exact shape author_audio_zones.py:4450-4474
            # documents, and the first version of this file HAD IT.  The gate below used to read
            # preflight's own `healthy` return, which is derived from the two narrow lists
            # (borrowed_missing, unfilled).  A FAIL raised by any other check -- the UV
            # cross-check, say -- lands in FAILS and in NEITHER list, so the gate passed and the
            # run printed:
            #     VERDICT: PASS  mode=DRY exit=0 failures=1 -- dry run: 0 warning(s), 0 failures
            # A PASS and a recorded FAILURE in the same line, from a run that had just refused to
            # certify the geometry.  That is worse than no check: it converts a loud failure into
            # a false all-clear, and it is the single most-copied bug shape in this project.
            #
            # The fix is not a code review, it is the gate's own shape: the verdict is derived
            # from FAILS -- the one list every fail() in this file is obliged to reach -- and never
            # from a preflight-local convenience return.  `healthy` is kept only as a hint.
            say("*** %d FAILURE(S) recorded during preflight -- do NOT run --real ***" % len(FAILS))
            for f in FAILS:
                say("      - %s" % f)
            return finish(1, verdict_reason="dry run: %d preflight failure(s) (FAILS is non-empty); "
                                           "no slot verdict -- stages 3b/4/5 need the editor"
                           % len(FAILS),
                          elapsed=time.time() - t0, mode="DRY")
        say("Next: hand the editor lane this command, and nothing else will touch the project")
        say("  UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject `")
        say("    -ExecutePythonScript=E:/GNight/_staging/build/author_factory_materials.py --real")
        if args.with_extras:
            say("  (add --with-extras to also author the two pillar and shelf materials)")
        if not args.with_level:
            say("  (add --with-level --clear-overrides --save-level to reach the per-actor")
            say("   overrides -- the floor is NOT fully fixed by the mesh-asset write alone)")
        return finish(0, verdict_reason="dry run: 0 failure(s), %d warning(s); no slot verdict "
                                       "-- stages 3b/4/5 need the editor" % len(WARNS),
                      elapsed=time.time() - t0, mode="DRY")

    # ---------------- real run ----------------
    require_editor()
    n_mats = len(DEFAULT_RECIPES) + (len(EXTRA_RECIPES) if args.with_extras else 0)
    say("")
    say("=" * 78)
    say("RUNNING INSIDE THE EDITOR  --  writes %d material asset(s) + 1 MPC, and the material slot"
        % n_mats)
    say("on %d mesh assets.  No level is opened unless --with-level." % len(SLOTS))
    say("=" * 78)
    if FAILS:
        # Same rule as the dry path: the gate reads FAILS, never preflight's local return value.
        fail("preflight reported %d failure(s) -- the real run is REFUSED, because a plan whose "
             "geometry or borrowed assets did not check out would ship materials built from "
             "nothing" % len(FAILS))
        return finish(1, verdict_reason="preflight failed (%d FAIL line(s)); no stage ran, nothing "
                                       "written" % len(FAILS),
                      elapsed=time.time() - t0, mode="REAL")
    loaded = stage1_load()
    mpc = stage2_mpc()
    built = stage3_materials(loaded, mpc, args.with_extras)
    ok3b = verify_materials(built)
    if ok3b and built:
        stage4_slots(built)
        # 5 runs IMMEDIATELY after 4 and BEFORE the save, so a slot that did not take is caught
        # while the fix is still in memory.  It reads the meshes, so it is independent of
        # anything stage 4 recorded.
        check_no_placeholder_materials()
    else:
        fail("stage 3/3b failed; stage 4 skipped so no mesh is repointed at a bad material")
        note("the sentinel is NOT run either, because stage 4 never touched a mesh.  The closing")
        note("verdict will report the slots as UNVERIFIED, not clear.")
    stage6_save()
    if args.with_level:
        stage8_level_probe(args.clear_overrides, args.save_level)
    else:
        say("")
        say("STAGE 8  NOT RUN (no --with-level).  The per-actor overrides are UNVERIFIED.")
    say("")
    say("CAPABILITY REPORT")
    for k in sorted(CAPS):
        say("  %-38s %-8s %s" % (k, CAPS[k][0], CAPS[k][1]))
    say("")
    say("REAL RUN FINISHED  --  %.1f s, %d warnings, %d recorded failures"
        % (time.time() - t0, len(WARNS), len(FAILS)))
    ok, why = closing_selfcheck(args.with_level)
    return finish(0 if ok else 1, verdict_reason=why, elapsed=time.time() - t0, mode="REAL")


if __name__ == "__main__":
    _argv = sys.argv[1:]
    try:
        _code = main(_argv)
    except SystemExit as exc:
        # require_editor() raises SystemExit with the usage text when the `unreal` module is
        # missing.  That path writes no report at all, so a caller reading only the report would
        # find the PREVIOUS run's verdict instead.  Write a FAIL verdict of our own, then
        # propagate.
        _rc = exc.code if isinstance(exc.code, int) else 1
        try:
            finish(_rc, verdict_reason="SystemExit before the run finished (see the message above)",
                   elapsed=None, mode="REAL" if U is not None else "DRY")
        except Exception:
            pass
        raise
    except Exception:
        traceback.print_exc()
        # An unexpected exception still has to leave a verdict on disk: a caller reading only the
        # report must never find the previous run's PASS sitting there.
        try:
            finish(3, verdict_reason="unhandled exception; see the traceback above",
                   elapsed=None, mode="REAL" if U is not None else "DRY")
        except Exception:
            pass
        sys.exit(3)
    sys.exit(_code)
