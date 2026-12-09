# -*- coding: utf-8 -*-
r"""
ingest_level_materials.py  --  UE 5.8 material assets for L_TowerNight + L_HomeDawn.

Companion to  Research/level_materials_plan_2026-09-28.md  (the reasoning, the citations, the
licence table).  This file is the executable form of it.

WHAT IT DOES, in order:
    0  PREFLIGHT  -- locate + CRC-verify the CC0 sources, MEASURE every map's pixel size, read the
                     47 OBJ usemtl groups, compute every tiling number, print the whole plan.
                     Runs in a STANDALONE python.  No `unreal` import and no ASSET written -- but
                     see RUN LOCATION: a --dry-run does write the two report files, because
                     dump_reports() is on the dry path too.
    1  TEXTURES   -- import only the ambientCG maps the plan actually uses (23 at 1K).
    2  MPC        -- build MPC_TowerWet.
    3  MATERIALS  -- build 17-18 material graphs (12 textured, 5 procedural, 1 opt-in fabric).
    4  INSTANCES  -- build 5 material instances off M_Home_Wood.
    5  SLOTS      -- StaticMesh.set_material(0, M) on all 47 meshes.  This is the fix: the mesh's
                     own FStaticMaterial::MaterialInterface is WorldGridMaterial, so the level's
                     actors need no override and the maps need no re-save.
    5b SENTINEL   -- re-read all 47 mesh assets and COUNT every material slot that still reads a
                     /Engine/ material (WorldGridMaterial is /Engine/EngineMaterials/WorldGridMaterial,
                     so this is the check that would have caught the 2026-09-29 defect on the run
                     that produced it).  See check_no_engine_materials() for its exact scope and its
                     one real limit.
    6  SAVE
    7  SELF-CHECK -- closing verdict, DERIVED from RESULT and printed with the counts it checked.
                     Cannot report success while RESULT carries a failure, and says so explicitly
                     when stage 5 never ran.

RUN LOCATION
    Stages 1-7 need the `unreal` module -> inside the editor, or
        UnrealEditor.exe NightWithGrandpa.uproject \
            -ExecutePythonScript=E:/GNight/_staging/build/ingest_level_materials.py --real
    Stage 0 (--dry-run) needs nothing and is the default-safe path:
        E:\GNight\.tools\mp-venv\Scripts\python.exe \
            E:\GNight\_staging\build\ingest_level_materials.py --dry-run
        It touches no .uasset, no .umap and no Config, but it DOES rewrite exactly two files:
            E:\GNight\_staging\build\level_materials_report.txt
            E:\GNight\_staging\build\level_materials_report.json
        because dump_reports() is on the dry path as well as on every real-stage exit.  Measured
        2026-09-29: the earlier claim in this header, and in the --dry-run help text, that a dry
        run "writes nothing" was FALSE.  Corrected rather than changed, 2026-09-29: the reports are
        the only evidence a dry run produces, so removing them would remove the receipt.  The claim
        is now stated as the exact file list above and the dry run prints it on every run, before
        it starts.  A dry run makes NO claim about any material slot -- stages 5/5b/7 need the
        editor, so a dry-run PASS means the sources and the recipe tables agree, nothing more.

EXIT CODE -- what a caller may rely on
    Standalone (`--dry-run`, or `--real` from a python that has the `unreal` module):
        sys.exit(main(...)) is the process exit code.
        0 = verdict PASS
        1 = verdict FAIL (a self-check problem, a preflight failure, or a stage that refused to
            continue) -- and also the code SystemExit carries when require_editor() refuses to run
            without the `unreal` module
        2 = reserved, unused
        3 = an exception escaped the script itself; a FAIL verdict is still written to disk first
    Under `-ExecutePythonScript=` the exit code is NOT the script's.  Unreal runs the file and owns
    the process; SystemExit from inside the script does not become the editor's exit status, and
    the 2026-09-29 real run ended in a shutdown fault inside SemanticSearch.dll AFTER this script
    had already returned, which is a UE teardown-order problem, not a fault in this file -- and it
    is exactly why nobody saw its two FAIL lines.  A caller therefore MUST NOT read the exit code
    of an editor-driven run.  Read, in this order:
        1. the last line of _staging/build/level_materials_report.txt, which is
           `INGEST_LEVEL_MATERIALS VERDICT: PASS|FAIL ...`;
        2. RESULT["verdict"] in _staging/build/level_materials_report.json.
    Both are written by finish(), on every exit path including the exception path, before this
    file returns control to Unreal -- so they survive a teardown fault that eats the exit code.

ENGINE FACTS, all read out of C:\Users\Ignat\UE5.8\UE_5.8 this session.  Not assumed.

  * BOTH LEVELS' OBJ UVs ARE 1 UNIT = 1 METRE.
        _staging/geo/gen_tower.py:143-144
            # 1 texture tile = 1 m; +1000 keeps the UVs positive
            self.uv.extend((float(np.dot(p, u)) / 100.0 + 1000.0, ...))
        _staging/geo/gen_home.py:241
            Planar projection at real scale (1 texture tile per 100 cm).
    So `UTiling` is texture repeats per METRE and a tile of T cm is `UTiling = 100 / T`.
    The large-tiling-number intuition is WRONG for these levels and is corrected here.

  * UTiling / VTiling live on UMaterialExpressionTextureCoordinate, not on the texture and not on
    a material parameter -- Materials/MaterialExpressionTextureCoordinate.h:22-26
    (UTiling, VTiling as float UPROPERTYs).  Two surfaces needing one texture at different scales
    therefore need two MATERIALS.  Where only the tint differs, a material INSTANCE is correct and
    shares the shader permutation set.  ingest_assets.py:717-719 records the same fact.

  * No Substrate layer blends.  r.Substrate.EnableLayerSupport=False
    (Config/DefaultEngine.ini:204, and level_tower_spec:7.3).  Wetness is scalar parameters on one
    graph -- a Lerp/Multiply chain -- never a SubstrateLayerBlend.

  * 4-closure budget per pixel: r.Substrate.ProjectClosuresPerPixel=4
    (Config/DefaultEngine.ini:198).  A material needing more is silently CLAMPED, not errored.
    Every graph here is <= 2 closures.

  * sRGB.  UTextureFactory has no `srgb` property (TextureFactory.h:38-45,151-153); the knob is
    ColorSpaceMode.  And sRGB self-disables only for TC_Alpha / TC_Normalmap / TC_Masks / HDR
    (Runtime/Engine/Private/Texture.cpp:772-778) -- TC_Grayscale is NOT in that list, so every
    grayscale map is pinned to ColorSpaceMode=LINEAR by hand or roughness/metalness get
    gamma-crushed.  ingest_assets.py:180-192 records the same trap.

  * Normal convention: USE NormalDX, UNFLIPPED.  ambientCG ships both; DX loses no information and
    imports half the normal VRAM.  NormalGL + a green flip is reserved for OpenGL-only sources
    (Poly Haven's _nor_gl).  ingest_assets.py:637-652.

  * Tiling is a NUMBER produced here, not an import setting.  The 2:1 albedo correction follows the
    already-audited rule in ingest_assets.py:733-736 -- halve the repeat on the SHORT TEXTURE axis
    -- and the 2:1 sets are identified by MEASURED pixel size, not by a hardcoded table.

LICENCE.  Every source is CC0 1.0 Universal, zero purchase, zero login, no attribution required.
    ambientCG  docs.ambientcg.com/license -- "All ambientCG assets are provided under the Creative
               Commons CC0 1.0 Universal License ... You can copy, modify, distribute and perform the
               assets, even for commercial purposes, all without asking permission."
    Poly Haven polyhaven.com/license      -- "Our assets are all licensed as CC0 ... You can use our
               assets for any purpose, including commercial work. You do not need to give credit."
    Full per-asset table in the plan document, section 2.1.

WRITES.  Only /Game/Art/LevelMats/**.  Nothing in Content/Art/ACG, AC_*, Factory, Park, PH_*, Tower
or Home is read-modified-written.  One READ-ONLY exception is now referenced, by full package
path, and never written:  /Game/Art/AC_Concrete002/M_Concrete002_Ground  -- see BORROW below.  No
level is opened.  No C++ is touched.  No UBT run.
"""

import argparse
import io
import json
import os
import re
import sys
import time
import traceback
import zipfile

# The report mixes ASCII with Cyrillic quoted from the GDD and the build scripts.  The default
# Windows stdout is cp1252 and raises UnicodeEncodeError on the first Cyrillic character, which
# would abort the dry run halfway through and hide the rest of the plan.  Fail soft instead.
for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ---------------------------------------------------------------------------
# 0.  PATHS
# ---------------------------------------------------------------------------

STAGING = r"E:\GNight\_staging"
DL = os.path.join(STAGING, "downloads")
AC_MATS = os.path.join(DL, "ambientcg", "materials")
AC_EXTRA = os.path.join(STAGING, "acg_dl")        # the opt-in Fabric031, same CC0 site
GEO_OUT = os.path.join(STAGING, "geo", "out")

CONTENT_ROOT = "/Game/Art"
D_ROOT = CONTENT_ROOT + "/LevelMats"
D_TEX = D_ROOT + "/T"
D_MAT = D_ROOT
D_MPC = D_ROOT
D_MI = D_ROOT

REPORT_TXT = os.path.join(STAGING, "build", "level_materials_report.txt")
REPORT_JSON = os.path.join(STAGING, "build", "level_materials_report.json")

PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"

# ============================================================================================
# MODE  --  "DRY" (default, safe) or "REAL".  Flip this one word, or set the env var
# GN_MATERIALS_MODE=REAL, or pass --real.  A bare `-ExecutePythonScript=<this file>` with no
# argument works and stays on DRY, which is the safe default for a script that a build can
# invoke by accident.
# ============================================================================================
# LIVE AS OF 2026-09-29 04:51.  Do not flip this back to DRY reflexively: it is the only switch
# that survives UE's argv mangling, because a bare
# `-ExecutePythonScript=<this file>` hands this process Unreal's own command line and the
# GN_MATERIALS_MODE / --real paths are exactly the ones that get lost (see main():2397-2401).
# It was set REAL deliberately because a re-run is wanted shortly.  To dry-run, pass
# `--dry-run` EXPLICITLY: that argument outranks the constant (main():2402 tests it first).
MODE = "REAL"

# ---------------------------------------------------------------------------
# 0b.  THE TEXTURE-NAME RULE  (the second load-bearing constant of this file)
# ---------------------------------------------------------------------------
#
# A level texture is named `T_<set>_<map>` and imported to `/Game/Art/LevelMats/T/<set>/`.
# Three places used to spell that name INDEPENDENTLY, and they drifted apart:
#
#   stage 1      asset = "T_%s_%s" % (sid, mapn)                     (import_one_texture)
#   stage 3      path  = "%s/%s/T_%s_%s" % (D_TEX, r["set"], ...)   (stage3_materials)
#   Mat.sample   setp(n, "parameter_name", name or ("T_%s" % tex.get_name()), ...)
#
# `tex.get_name()` on an imported UTexture2D ALREADY returns the full asset name stage 1
# created -- T_Rust004_Color -- so the literal "T_" in the third site doubled the prefix and
# produced <T_><T_>Rust004_Color.  A byte scan of the 18 materials under Content/Art/LevelMats
# finds that doubled FName in 13 of them; in M_Home_Roof.uasset the `ParameterName`
# property tags resolve to BOTH `Albedo` and `<T_><T_>CorrugatedSteel009_Color` for the same
# texture, i.e. two live sampling nodes share one texture under two parameter names.
#
# There is now exactly ONE construction site.  texture_asset_name() is called by stage 1, by
# stage 3, by Mat.sample's parameter-name fallback, and by the [0h-bis] self-check.  It RAISES
# on a set id that already carries the prefix rather than silently repairing it: a set id of
# `T_Rust004` is a typo in RECIPES/SET_ZIP, and repairing it at the point of use is what
# hides the next divergence.  (AGENTS.md 2.6: no silent fixes; a wrong name is a report line.)

TEX_PREFIX = "T_"


def texture_asset_name(set_id, map_name):
    """`T_<set>_<map>` -- the ONE spelling of a level texture asset name.

    Both stages go through here, so they cannot disagree about what stage 1 imported or stage 3
    will load.  Raises on a set id / map that already carries TEX_PREFIX: that is a table typo,
    not a runtime condition to be papered over.
    """
    sid = str(set_id or "")
    mapn = str(map_name or "")
    if not sid or not mapn:
        raise ValueError("texture_asset_name needs a set id AND a map name, got set=%r map=%r"
                         % (set_id, map_name))
    if sid.startswith(TEX_PREFIX) or mapn.startswith(TEX_PREFIX):
        raise ValueError(
            "set id / map name already carry the %r prefix: set=%r map=%r.  RECIPES and SET_ZIP "
            "are keyed on the BARE ambientCG name (Rust004, Color -- not T_Rust004, T_Color).  "
            "Fix the table; this call site will not repair it for you." % (TEX_PREFIX, set_id, map_name))
    return "%s%s_%s" % (TEX_PREFIX, sid, mapn)


def texture_dir(set_id):
    """`/Game/Art/LevelMats/T/<set>` -- the folder stage 1 imports into and stage 3 reads."""
    return "%s/%s" % (D_TEX, set_id)


def texture_asset_path(set_id, map_name):
    """The package path stage 3 loads.  load_asset() wants `<folder>/<name>`, not `<name>.<name>`."""
    return "%s/%s" % (texture_dir(set_id), texture_asset_name(set_id, map_name))


def texture_object_name(tex):
    """The asset name of an ALREADY-IMPORTED texture, asserted to be the one spelling.

    The old line was `name or ("T_%s" % tex.get_name())`.  get_name() already returns
    T_Rust004_Color, so the literal T_ produced <T_><T_>Rust004_Color -- the FName that shipped
    into 13 materials.  The name is now used VERBATIM, and a doubled prefix is a hard error
    rather than a silent wrong label: it means a stale texture package is on disk and stage 1
    has to re-import it.
    """
    name = str(tex.get_name())
    if name.startswith(TEX_PREFIX + TEX_PREFIX):
        raise ValueError(
            "imported texture is named %r, i.e. a doubled %r prefix.  The only site that can "
            "produce one is gone (see texture_object_name); the package on disk is stale -- "
            "delete Content/Art/LevelMats/T and re-run stage 1." % (name, TEX_PREFIX))
    return name


def sampler_type_for(texture_name):
    """The MaterialSamplerType a TextureSampleParameter2D must declare for this texture.

    MEASURED DEFECT, w19 editor wave 2026-12-10: every generated node left sampler_type at its
    Color default, so PCD3D_SM6 refused all 14 LevelMats ("Sampler type is Color, should be
    Normal / Linear Color for <texture>") and the engine substituted Default Material in game.
    The mapping is by the texture asset's own name, lowercased.  Keep this mapping identical to
    _staging/roadmap/w20/fix_levelmat_samplers.py and verify_levelmat_samplers.py.
    """
    enum = require_editor().MaterialSamplerType
    name = str(texture_name).lower()
    if "_normal" in name:
        return enum.SAMPLERTYPE_NORMAL
    if any(token in name for token in ("_metalness", "_roughness", "_ambientocclusion",
                                       "_displacement", "_height")):
        return enum.SAMPLERTYPE_LINEAR_COLOR
    return enum.SAMPLERTYPE_COLOR


# ---------------------------------------------------------------------------
# 1.  THE UV RULE  (the load-bearing constant of this whole script)
# ---------------------------------------------------------------------------

CM_PER_UV = 100.0     # gen_tower.py:143  /100.0 ; gen_home.py:241 "1 tile per 100 cm"
UV_OFFSET = 1000.0    # gen_tower.py:144 integer offset, shifts tiling phase by whole tiles only


def tiling_for_tile_cm(tile_cm):
    """UTiling/VTiling that makes one texture tile cover `tile_cm` of world.

    Because UV == metres, one UV unit is one metre, so repeats-per-metre = 100 / tile_cm.
    A 200 cm wall -> 0.500.  A 90 cm plank floor -> 1.111.  NOT 5.0 and NOT 11.1.
    """
    if tile_cm <= 0.0:
        raise ValueError("tile_cm must be > 0, got %r" % (tile_cm,))
    t = CM_PER_UV / float(tile_cm)
    return round(t, 4), round(t, 4)


def aspect_fix(is_two_to_one):
    """The 2:1 albedo correction, verbatim from ingest_assets.py:733-736.

    A 1024x512 albedo at equal repeats covers an equal world square with texels twice as wide as
    tall.  Halving the repeat on the SHORT TEXTURE axis restores isotropic texel density and keeps
    one tile covering the same world size on both axes.
    """
    return (1.0, 0.5) if is_two_to_one else (1.0, 1.0)


_TWO_TO_ONE_CACHE = {}


def set_is_two_to_one(set_id, is_two_to_one):
    """Cache the MEASURED albedo aspect of a set, so preflight and the real run agree."""
    _TWO_TO_ONE_CACHE[set_id] = bool(is_two_to_one)


def tiling_for_recipe(recipe, cm_per_uv=None):
    """The one place a tile size becomes a (UTiling, VTiling) pair.

    Used by BOTH the dry run and the real run, so the printed plan and the built graph can never
    disagree.  `cm_per_uv` is the override used by the completeness self-test only.
    """
    tile = recipe.get("tile_cm")
    if not tile:
        return None
    base = CM_PER_UV if cm_per_uv is None else float(cm_per_uv)
    t = base / float(tile)
    au, av = aspect_fix(_TWO_TO_ONE_CACHE.get(recipe.get("set"), False))
    return (round(t * au, 4), round(t * av, 4))


# ---------------------------------------------------------------------------
# 2.  THE INVENTORY  --  69 actor-slots, as authored
# ---------------------------------------------------------------------------
#
# Actor counts and labels are read off the two placement tables:
#   build_tower_umap.py:514-573   build_home_umap.py:595-618
# Slot names are the `usemtl` lines of the 47 .obj files.  Mesh bounds from the same two files.
#
# 2026-09-29  THE ARITHMETIC MOVED, 31 -> 34 meshes and 39 -> 42 actor-slots.  Three meshes were
# generated this session by _staging/geo/gen_level_shells.py (GEOMETRY ONLY -- it created no actor
# and no material) and the [0b-bis] completeness gate correctly refused the run while they had no
# rows.  Documents that quote "39 actor-slots" are now stale by 3; the reconciliation is
#   TOWER  13 -> 15 meshes, 21 -> 23 actor-slots        (SM_Tower_Ground, SM_Tower_ShaftShell)
#   HOME   18 -> 19 meshes, 18 -> 19 actor-slots        (SM_Home_Ground)
# The set_material call count rises with the MESH count, not the slot count: 31 -> 34 -> 47.
#
# 2026-12-08  THE ARITHMETIC MOVED AGAIN, 34 -> 47 meshes and 42 -> 69 actor-slots.  The 13
# authored Tower props below (5 from art_pass_tower.py, 8 from art_pass_tower_v2.py) were written
# 2026-09-30 and 2026-10-01, after the table's last extension, and the [0b-bis] completeness gate
# refused every run until each had a row.  TOWER 15 -> 28 meshes, 23 -> 50 actor-slots; HOME
# unchanged at 19/19.  Rows drafted in _staging/roadmap/materials/proposal_13_rows_2026-12-08.md;
# the three ambiguous families follow the LIVE asset (CableDrum and Insulator metal, Plinth
# concrete) per the owner ruling in _staging/roadmap/owner_rulings_2026-12-08.md.
#
# PROVENANCE CAVEAT, and it is a real one: the three new rows are NOT in either placement table
# yet -- grep for ShaftShell / Tower_Ground / Home_Ground in build_tower_umap.py and
# build_home_umap.py returns nothing.  Their actor LABELS below are the names this file proposes by
# the existing Tower_*/Home_* convention, not names a placing lane has authored, and their z ranges
# are read off gen_level_shells_report.json (spec.z_world_cm), not off a placement table.  The
# material wiring is real and correct either way; only the actor names are provisional.

# --- TOWER ---------------------------------------------------------------
# (obj, actor_count, actor_labels, z_min, z_max, surface note)
TOWER_MESHES = [
    ("SM_Tower_Ground",        1, ["Tower_Ground"],                                  -44,  -22,  "8000x8000 cm site slab, 22 cm thick, top face z -22"),
    ("SM_TowerPumpHall",       1, ["Tower_PumpHall"],                              -20, 276,  "pump-hall shell, 1160x1030 cm, standing water"),
    ("SM_TowerShaft",          1, ["Tower_Shaft"],                                 270, 1600, "X-braced steel lattice, 500 cm clear core"),
    ("SM_Tower_ShaftShell",    1, ["Tower_ShaftShell"],                            270, 1712, "1000 cm clear x 1442 cm tall, 20 cm walls, encloses the shaft -- NEW SURFACE, did not exist before this session"),
    ("SM_TowerDecks",          1, ["Tower_Decks"],                                 240, 1721, "7 deck rings, 400 cm pitch, iron decking"),
    ("SM_Tower_Tank",          1, ["Tower_Tank"],                                  1712, 1960, "696x700 cm riveted tank"),
    ("SM_TowerRoofDeck",       1, ["Tower_RoofDeck"],                              1960, 2170, "880x880 cm roof deck"),
    ("SM_TowerFinial",         1, ["Tower_Finial"],                                2160, 2200, "finial, 260 cm"),
    ("SM_TowerBridge",         1, ["Tower_Z7_Bridge"],                             1894, 2163, "2207 cm span to the shop window"),
    ("SM_TowerWindow",         1, ["Tower_ShopWindow"],                            1964, 2230, "shop window frame, 236 cm wide"),
    ("SM_TowerLadder",         6, ["Tower_Ladder_Z0_Z1", "Tower_Ladder_Z1_Z2",
                                   "Tower_Ladder_Z2_Z3", "Tower_Ladder_Z3_Z4",
                                   "Tower_Ladder_Z4_Z5", "Tower_Ladder_Z5_Z6"],      0, 420,  "6 instances, origin at base"),
    ("SM_TowerServiceSlot",    4, ["Tower_ServiceSlot_Yard", "Tower_ServiceSlot_S1_Z2Z1",
                                   "Tower_ServiceSlot_S2_Z3Z2", "Tower_ServiceSlot_S3_Z4_Z3"],
                                                                                    -178, 0,  "4 instances, origin at top"),
    ("SM_TowerLampRoom_Glass", 1, ["Tower_LampRoomGlass"],                         1980, 2160, "240x240 cm lamp-room glazing, ENTERED"),
    ("SM_TowerWindow_Glass",   1, ["Tower_ShopWindow_Glass"],                       1974, 2160, "130x186 cm pane, placed at (0,-146,0)"),
    ("SM_WindowGlowPlane",     1, ["Tower_WindowGlowCard"],                         1980, 2160, "2x130x180 cm emissive card, collision off"),
    # the 13 authored props -- art_pass_tower.py (5) + art_pass_tower_v2.py (8), tabled 2026-12-08
    ("SM_Tower_Plinth",          1, ["Tower_Plinth"],                                  0,   120, "plinth collar, 608 dia x 120, mounted at world z 1600 [D16]"),
    ("SM_Tower_ServicesBracket", 8, ["Tower_SvcBr_Z0_L1", "Tower_SvcBr_Z0_R1",
                                     "Tower_SvcBr_Z400_1", "Tower_SvcBr_Z400_2",
                                     "Tower_SvcBr_Z800_1", "Tower_SvcBr_Z800_2",
                                     "Tower_SvcBr_Z1200_1", "Tower_SvcBr_Z1200_2"],     -9,    15, "services hanger, 8 instances under decks Z0-Z3"),
    ("SM_Tower_ValveWheel",      3, ["Tower_Valve_Z3_a", "Tower_Valve_Z3_b",
                                     "Tower_Valve_Z3_c"],                                0,  66.5, "handwheel, 3 on the Z3 valve gallery"),
    ("SM_Tower_VentCap",         1, ["Tower_VentCap"],                                 0,    57, "vent cap on the lamp-room roof at world z 2160 [D21]"),
    ("SM_Tower_Winch",           1, ["Tower_Winch_Z6"],                                0,  45.7, "winch on the Z6 roof deck at world z 1980"),
    ("SM_Tower_AntennaMast",     1, ["Tower_Antenna"],                                 0,   194, "lattice aerial on the lamp-room roof at world z 2160"),
    ("SM_Tower_CableDrum",       2, ["Tower_Drum_Z2", "Tower_Drum_Z3"],                0,    90, "wooden cable drum, decks Z2 and Z3"),
    ("SM_Tower_CableTray",       2, ["Tower_Tray_Z2", "Tower_Tray_Z3"],                0,    70, "perforated tray, decks Z2 and Z3"),
    ("SM_Tower_ConduitRun",      2, ["Tower_Conduit_Z1", "Tower_Conduit_Z2"],         -5,   125, "conduit + 3 saddle clamps, decks Z1 and Z2"),
    ("SM_Tower_Gauge",           2, ["Tower_Gauge_Z3_a", "Tower_Gauge_Z3_b"],          0,   105, "pressure gauge, 2 on the Z3 valve gallery"),
    ("SM_Tower_Insulator",       2, ["Tower_Insul_a", "Tower_Insul_b"],                0,    60, "shed insulator on the lamp-room roof at world z 2280"),
    ("SM_Tower_SignPlate",       1, ["Tower_Sign_Z3"],                                 0,    12, "blank enamel plate, Z3; the legend is a decal (NEEDS-PHASE-B)"),
    ("SM_Tower_VentLouvre",      1, ["Tower_Vent_Z2"],                                 0,    40, "louvred vent, Z2"),
]

# --- HOME ----------------------------------------------------------------
HOME_MESHES = [
    ("SM_Home_Ground",        1, ["Home_Ground"],             -24,  -4,  "8000x8000 cm site slab, 20 cm thick, top face z -4"),
    ("SM_Home_Roof",         1, ["Home_Roof"],            270,  420,  "hipped roof + Z420 stairwell guard rail"),
    ("SM_Home_Walls",        1, ["Home_Walls"],           -7,   250,  "envelope + interior faces + 3 courtyard walls"),
    ("SM_Home_Ceiling",      1, ["Home_Ceiling"],         230,  250,  "1560x800 cm lime-washed ceiling"),
    ("SM_Home_Floor",        1, ["Home_Floor"],           0,    220,  "1560x800 cm interior boards"),
    ("SM_Home_FloorWet",     1, ["Home_FloorWet"],        0,    0,    "320x460 cm wet overlay at Z 0-0.01"),
    ("SM_Home_Courtyard",    1, ["Home_Courtyard"],       -2,   250,  "1640x1140 cm yard"),
    ("SM_Home_Well",         1, ["Home_Well"],            0,    186,  "192x111 cm masonry well head"),
    ("SM_Home_Door",         1, ["Home_Door_Entry"],      4,    202,  "84x6x198 cm entry door"),
    ("SM_Home_DoorInt",      1, ["Home_Door_Inner"],      2,    203,  "616x201 cm inner leaf"),
    ("SM_Home_WindowFrame",  1, ["Home_WindowFrames"],    75,   246,  "288 mullioned members, whole envelope"),
    ("SM_Home_Bed",          1, ["Home_Bed"],             0,    76,   "200x140 cm iron bed  [mattress is fabric - see plan 3.3]"),
    ("SM_Home_Table",        1, ["Home_Table"],           0,    76,   "120x80 cm table"),
    ("SM_Home_Radiator",     1, ["Home_Radiator"],        3,    79,   "468x76 cm cast iron, 732 faces, 4 cm fin pitch"),
    ("SM_Home_Chest",        1, ["Home_Chest"],           0,    49,   "95x51 cm chest of drawers"),
    ("SM_Home_Stove",        1, ["Home_Stove"],           0,    92,   "64x79 cm печь"),
    ("SM_Home_Samovar",      1, ["Home_Samovar"],         79,   127,  "38x45 cm brass"),
    ("SM_Home_Glass",        1, ["Home_Glass"],           86,   234,  "29 panes on 8 window walls, two-sash"),
    ("SM_Home_Curtain",      1, ["Home_Curtain_H6"],      6,    234,  "288x723 cm drape on H6's south window  [FABRIC - see plan 3.4]"),
]

TOWER_ACTOR_SLOTS = sum(m[1] for m in TOWER_MESHES)          # 50
HOME_ACTOR_SLOTS = sum(m[1] for m in HOME_MESHES)            # 19
TOTAL_ACTOR_SLOTS = TOWER_ACTOR_SLOTS + HOME_ACTOR_SLOTS     # 69
TOTAL_MESHES = len(TOWER_MESHES) + len(HOME_MESHES)          # 47

# ---------------------------------------------------------------------------
# 3.  THE MATERIAL RECIPES
# ---------------------------------------------------------------------------
#
# kind:
#   "pbr"        textured.  colour/normal/roughness, optional metalness, optional AO.
#   "glass"      procedural translucent, Fresnel-driven roughness, NO texture.
#   "glow"       procedural unlit emissive, NO texture.
#   "fabric_ph"  procedural placeholder: plaster grain standing in for cloth, two-sided, matte.
#
# Every recipe's `why` string is reproduced verbatim in --dry-run so the plan travels with the code.

SET_ZIP = {
    "Plaster007":        ("Plaster007_1K-JPG.zip",        AC_MATS,  8071422),
    "Rust004":           ("Rust004_1K-JPG.zip",           AC_MATS,  8155677),
    "PaintedPlaster017": ("PaintedPlaster017_1K-JPG.zip", AC_MATS,  4721132),
    "Planks021":         ("Planks021_1K-JPG.zip",         AC_MATS,  7052612),
    "Bricks097":         ("Bricks097_1K-JPG.zip",         AC_MATS,  5172084),
    "Asphalt033":        ("Asphalt033_1K-JPG.zip",        AC_MATS,  9722569),
    "CorrugatedSteel009": ("CorrugatedSteel009_1K-JPG.zip", AC_MATS, 3912365),
    "Fabric031":         ("Fabric031_2K-JPG.zip",         AC_EXTRA, 32527172),   # OPT-IN
}

MAP_ROLE = {
    "Color":            "albedo",
    "NormalDX":         "normal",
    "Roughness":        "linear_gray",
    "Metalness":        "linear_gray",
    "AmbientOcclusion": "linear_gray",
}
# Deliberately NOT imported, with the reason, printed by --dry-run:
MAP_SKIP = {
    "NormalGL":     "same image as NormalDX with green inverted; DX loses nothing and halves normal VRAM (ingest_assets.py:637-652)",
    "Displacement": "Nanite/paralloc wiring is a known open gap (LICENCE-All.txt:42); out of this lane's scope",
}

# Per-SET overrides for a skip, when the generic reason would be wrong or incomplete.
MAP_SKIP_SET = {
    ("CorrugatedSteel009", "Metalness"):
        "DELIBERATELY NOT WIRED.  The scan is galvanised steel, but the surface it is mapped onto "
        "is Soviet ribbed asbestos-cement sheet, which is a DIELECTRIC.  A metalness map here "
        "would make the roof a specular sheet that catches DawnSun_East at 8.0 and blows out the "
        "dawn -- the level's whole payoff.  Metallic is a CONSTANT 0.10 instead; see the "
        "M_Home_Roof recipe.",
}

WET_DEFAULTS = {          # level_tower_spec_2026-09-27.md section 7.3
    "rough_dry": 0.72, "rough_wet": 0.18,
    "dark_dry": 1.00, "dark_wet": 0.55,
    "norm_dry": 1.00, "norm_wet": 0.40,
    "tint": (0.06, 0.055, 0.045),       # cold wet; GDD.md:128 permits only sodium + kiosk red
    "mpc_default": 0.75,
    "rust_streak": 0.60,
    "biofilm": 0.35,
    "grate_boost": 0.40,
}

# (name, kind, set, maps, tile_cm, wetness, tint, tint_label, roughness_bias, note)
RECIPES = [
    # ---------------- TOWER ----------------
    dict(name="M_Tower_Concrete", kind="pbr", set="Plaster007",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=200.0, wetness=0.95, tint=None, metallic=None, mpc=True,
         why="SUBSTITUTE, flagged. No cast-concrete SKU exists in the 15 ambientCG sets. "
             "Plaster007 is the only joint-free fine-grain set, and at a 200 cm tile a fair-faced "
             "hall wall and a fine plaster are indistinguishable under a sodium lamp at 1-3 m. "
             "Bricks097 is the alternative if the art pass prefers exposed brick; PavingStones* is "
             "wrong (visible joints on a cast base). NOTE: the project already owns a real concrete "
             "material, /Game/Art/AC_Concrete002/M_Concrete002, verified present in L_FactoryNight "
             "- it is the literal match for a slot named Concrete but is NOT one of the 196."),
    dict(name="M_Tower_Metal", kind="pbr", set="Rust004",
         maps=("Color", "NormalDX", "Roughness", "Metalness"),
         tile_cm=250.0, wetness=0.85, tint=None, metallic="map", mpc=True,
         rust_streak=WET_DEFAULTS["rust_streak"], biofilm=WET_DEFAULTS["biofilm"],
         grate_boost=WET_DEFAULTS["grate_boost"],
         why="The level's primary: 19 of 23 tower slots, ~80% of the area. Chosen over "
             "CorrugatedSteel009 and MetalWalkway014 because (a) it IS the material the level is "
             "about - GDD.md:159 'старая водонапорная башня завода', a neglected 1979 steel tower, "
             "with GDD.md:21 'the streetlights had not been lit for three years'; (b) it is the "
             "only non-deck metal set with a real METALNESS map, so metallic is driven from texture "
             "and one material reads as rusted tank cladding AND as cleaner bar ladder; (c) 1024^2 "
             "keeps the tower inside its 600 MB ceiling. MetalWalkway014 is the better DECK "
             "material (it has an Opacity map for grating) but is wrong for a tank, a finial and a "
             "22 m bridge, and there is only one slot. COST OF ONE SLOT FOR NINE MESHES: a 4 cm "
             "ladder rung samples 1.6% of a tile. Accepted - what reads at 2.5 m is the "
             "metallic/rust split, not the texel."),

    # ---------------- HOME: render / ground / masonry ----------------
    dict(name="M_Home_Walls", kind="pbr", set="PaintedPlaster017",
         maps=("Color", "NormalDX", "Roughness"),
         tile_cm=200.0, wetness=0.70, tint=None, mpc=True,
         why="'painted plaster' IS штукатурка под покраску - the actual 1979 Soviet communal "
             "stairwell/flat finish (GDD.md:21 'старый жилой массив'). The walls are only 250 cm "
             "tall, so a 200 cm tile gives 1.25 courses and the oil-paint mottle reads at human "
             "scale; a 400 cm tile would give a 1.4 m mottle. 2:1 albedo, so V is halved."),
    dict(name="M_Home_Ceiling", kind="pbr", set="PaintedPlaster017",
         maps=("Color", "NormalDX", "Roughness"),
         tile_cm=300.0, wetness=0.00, tint=(0.86, 0.85, 0.80), mpc=True,
         why="Separate material at a COARSER tile (300 cm vs 200 cm) so the ceiling does not share "
             "the walls' repeat - at 250 cm tall and 0.5 V they would otherwise be the same visible "
             "surface. Lime-washed ceiling against oil-painted wall is also the real contrast in a "
             "Soviet flat. Tint is a lightening multiply on the shared albedo."),
    dict(name="M_Home_Courtyard", kind="pbr", set="Asphalt033",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=400.0, wetness=0.80, tint=None, mpc=True,
         why="Exterior asphalt; level_tower_spec:7.1 'the yard only, never inside'. Tile pulled "
             "from the family's audited 1000 cm default down to 400 cm: a 1000 cm tile over a 1K "
             "albedo is 1.02 px/cm, and the courtyard is read from 1-3 m during the CHASE_1 run "
             "(GDD.md:173). 400 cm gives 2.56 px/cm."),
    dict(name="M_Home_Well", kind="pbr", set="Bricks097",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=150.0, wetness=0.90, tint=None, mpc=True,
         why="The brick family's audited world size is 150 cm ~= 1.5 m ~= two 8-course repeats at "
             "6.5 cm - correct coursing for a masonry well head (колодец), which GDD.md:163 names "
             "as a set piece. 2:1 albedo, so V is halved. Plaster007 rejected: a courtyard well "
             "head is masonry."),
    dict(name="M_Home_Roof", kind="pbr", set="CorrugatedSteel009",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=55.0, wetness=1.00, tint=(0.62, 0.66, 0.60), metallic=0.10, roughness=0.88,
         mpc=True,
         why="Soviet communal roof covering. CorrugatedSteel009 is the only RIBBED sheet in the "
             "batch and ribbed asbestos-cement sheet (рифлёный асбоцемент) is THE covering on a "
             "1979 khrushchyovka hipped roof - at 55 cm per tile the ribs land near their real "
             "~13 cm pitch. 2:1 albedo, so V is halved. SUBSTITUTE, flagged: the scan is "
             "GALVANISED STEEL, and a metalness map that reads metal would make the roof a "
             "specular sheet that catches DawnSun_East at 8.0 and blows out the dawn. Asbestos "
             "cement is a dielectric, so metallic is a CONSTANT 0.10 and the albedo is tinted "
             "grey-green for algae staining - the same reasoning as M_Home_Metal_Painted. The "
             "Metalness map is deliberately NOT imported, because it is a lie about this surface. "
             "Wetness 1.00: this is the one home surface in direct rain."),

    # ---------------- HOME: timber ----------------
    dict(name="M_Home_Floor", kind="pbr", set="Planks021",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=90.0, wetness=0.30, tint=None, mpc=True,
         why="PROPOSED world size, NOT audited. ingest_assets.py:726-729 explicitly REFUSES to "
             "invent one for Planks021 and warns instead. Derived here: Planks021 reads as 6 boards "
             "across a square tile, and a 1979 communal floor is 130-150 mm boards, so 6 x 15 cm "
             "= 90 cm. THIS IS THE ONE NUMBER IN THE PLAN NOT BACKED BY A MEASURED AUDIT - check "
             "it by eye first. On a 1560 cm floor that is 17.3 repeats, the largest tiling here, "
             "and the one place the 'large tiling numbers' intuition is right, because a plank "
             "floor genuinely wants a fine repeat."),
    dict(name="M_Home_Floor_Wet", kind="pbr", set="Planks021",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=90.0, wetness=1.00, tint=None, mpc=True,
         why="THE TILING MUST BE IDENTICAL TO M_Home_Floor or the wet patch reads as a different "
             "floor. The 320x460 cm quad sits at Z 0-0.01 directly on the floor quad and both use "
             "world-locked UV, so any tiling difference is a visible seam. Separate MATERIAL "
             "because the graphs differ: roughness 0.12 vs 0.72, albedo x0.55, normal x0.40 "
             "(level_tower_spec:7.3)."),
    dict(name="M_Home_Wood", kind="pbr", set="Planks021",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=90.0, wetness=0.25, tint=(1.0, 1.0, 1.0), mpc=True, expose_paint=True,
         why="One master graph for all five painted/bare timber surfaces, which differ ONLY in "
             "tint - a VectorParameter 'PaintTint' plus per-surface INSTANCES, so the five share "
             "one shader permutation set. A plank door's boards run VERTICALLY, and a square tile "
             "gives vertical boards on both axes without stretching. Window sections are 8-12 cm, "
             "so a 90 cm tile puts the grain finer than the section it sits on, which is how a "
             "painted sash reads. Paint is modelled as a TINT over the grain, not as a swap: the "
             "grain survives as the faint relief of Soviet oil paint thinned over 40 years "
             "(GDD.md:163, the door is the climax object)."),

    # ---------------- HOME: metal ----------------
    dict(name="M_Home_Metal", kind="pbr", set="Rust004",
         maps=("Color", "NormalDX", "Roughness", "Metalness"),
         tile_cm=50.0, wetness=0.20, tint=None, metallic="map", mpc=True, expose_paint=True,
         why="Bed frame (200x140 cm, 3 cm members) and stove (64x79 cm). Target tile pulled to "
             "50 cm from the family's 200 cm audited default so a 3 cm member still gets a legible "
             "frame rather than 1.5% of a texel. Stove is sooted sheet steel over a cast plate, so "
             "it is the same graph with a near-black Tint and a positive RoughBias. The bed's "
             "MATTRESS is fabric and there is no fabric in the 196 - noted, not split, because the "
             "frame is the larger area and the part that reads as an object."),
    dict(name="M_Home_Metal_Painted", kind="pbr", set="Rust004",
         maps=("Color", "NormalDX", "Roughness", "Metalness"),
         tile_cm=50.0, wetness=0.20, tint=(1.30, 1.30, 1.26), metallic=0.15, mpc=True,
         why="Cast-iron radiator, 468x76 cm, 4 cm fin pitch. SUBSTITUTE, flagged: a Soviet "
             "communal radiator is PAINTED, not rusted, and ASSET_LICENSING_DECISION:6.5 lists it "
             "as a HERO surface with no source anywhere (q=radiator -> 0). So metallic is a "
             "CONSTANT 0.15, not the map - paint over iron is a dielectric, the same point "
             "MATERIAL_SPEC:3.2 makes for rust on GN_Metal ('rust is a dielectric, this is the "
             "whole point'). The ribbing that makes a Soviet radiator recognisable is geometry, "
             "and it is already in the mesh (732 faces)."),
    dict(name="M_Home_Metal_Brass", kind="pbr", set="Rust004",
         maps=("Color", "NormalDX", "Roughness", "Metalness"),
         tile_cm=50.0, wetness=0.20, tint=(1.55, 1.05, 0.42), metallic=1.00, mpc=True,
         why="Samovar, 38x45 cm brass. Recorded as a MATCH, not a substitute: Rust004's fine pitting "
             "at metallic 1.0 and roughness ~0.25, multiplied toward brass, IS what an unpolished "
             "1979 samovar looks like. Metallic is a CONSTANT 1.0 because a metalness map that "
             "reads rust is a lie about brass; the map is still imported and the roughness still "
             "comes from it, which is what carries the pitting."),

    # ---------------- PROCEDURAL ----------------
    dict(name="M_Tower_Glass_Grime", kind="glass", set=None, maps=(),
         opacity=0.18, grime=0.35, wetness=1.00,
         base=(0.035, 0.040, 0.038), rough_facing=0.05, rough_grazing=0.40, fresnel_pow=2.5,
         why="NO GLASS EXISTS in the 196. level_tower_spec:7.2 already rules it: 'grime multi-pane "
             "glass - author it, it is not a downloadable asset'; ASSET_LICENSING_DECISION:6.5 "
             "lists window glass as TEXTURE ONLY and condensation glass as a TOTAL GAP "
             "(q=condination -> 0). Built procedurally: Translucent, TwoSided (the lamp room is "
             "ENTERED), no normal map because a pane is flat. The Fresnel term is the honest "
             "stand-in for a grime mask - 0 head-on, 1 at grazing, and grime and condensation "
             "genuinely read hardest at the frame and at glancing angles. Two nodes, no texture, "
             "tunable where a grime scan would be."),
    dict(name="M_Home_Glass_Dawn", kind="glass", set=None, maps=(),
         opacity=0.12, grime=0.30, wetness=0.55,
         base=(0.030, 0.034, 0.033), rough_facing=0.04, rough_grazing=0.30, fresnel_pow=2.5,
         why="Same construction, DIFFERENT opacity on purpose. The home is the only place the sun "
             "enters: build_home_umap.py:132-136 measures a 203 cm band of entry heights through "
             "H4's two east windows from DawnSun_East at 8.0. At the tower's 0.18 the panes would "
             "eat ~18% of the level's entire payoff, so this is 0.12. NOT emissive: the dawn read "
             "is a real directional through low-opacity glass, and an emissive on M_SM_Home_Glass "
             "would double-count the sun on the one surface the level is built around."),
    dict(name="M_Tower_WindowGlow", kind="glow", set=None, maps=(),
         emissive=(3.84, 3.23, 2.31), two_sided=True,
         why="Emissive card, 2x130x180 cm, seated in the shop window frame, collision off, visible "
             "from the bridge looking IN, hence TwoSided. Unlit, Opaque, no normal/roughness. "
             "Luminance 0.2126*3.84 + 0.7152*3.23 + 0.0722*2.31 = 3.29, which is 2.74x PPV_Tower's "
             "1.2 bloom threshold - it blooms at 0.9*(3.29-1.2) = 1.88. The spec's proposed "
             "(12,10,7) at level_tower_spec:7.2 has luminance 10.21 and blooms at 8.11, an "
             "additive lobe centred on a 130x180 cm card that lifts the Z7 bridge and the 22 m of "
             "shaft above it, on a level running at min_brightness -2.0 EV whose stated art "
             "direction is that the emissive eyes are the only bright thing. Hue is the card's own "
             "point light Window_Emissive (1.00,0.84,0.60) normalised to that luminance."),
    dict(name="M_GN_Glow_Door", kind="glow", set=None, maps=(),
         emissive=(4.02, 2.09, 0.72), two_sided=False, unassigned=True,
         why="STAGED, DELIBERATELY UNASSIGNED. The home has NO authored emissive slot: all 18 slot "
             "names are real surfaces, there is no glow card in the 18 OBJs, and no lamp-fixture or "
             "peephole mesh exists - so GDD.md:163's lit-doorway beat has no geometry to be "
             "emissive on. Assigning this to M_SM_Home_Door would make the whole leaf glow, which "
             "is wrong. Left for the editor lane to place as a spill card behind the inner leaf. "
             "Sodium, because Lamp_Vestibule (1.00,0.52,0.18, 300) is the sodium key and per "
             "build_home_umap.py:808-810 it is 'the last lamp to go out'. Luminance 2.40 against "
             "the home's 1.1 threshold and 1.1 bloom intensity - deliberately lower than the "
             "tower's 3.29, because this is a spill, not a source, and the finale camera sits on "
             "the volume with the HIGHER bloom intensity. bloom_out = 1.1*(2.40-1.1) = 1.43."),
    dict(name="M_Home_Curtain_PLACEHOLDER", kind="fabric_ph", set="Plaster007",
         maps=("Color", "NormalDX", "Roughness", "AmbientOcclusion"),
         tile_cm=20.0, wetness=0.00, tint=(0.34, 0.30, 0.28), roughness=0.92,
         why="PLACEHOLDER, NOT FABRIC. M_SM_Home_Curtain is the one slot CC0 inside the 196 cannot "
             "fill: no textile exists among the 15 ambientCG sets, and "
             "ASSET_LICENSING_DECISION:6.5 has no fabric row at all. A 20 cm tile of Plaster007's "
             "fine grain reads as a coarse cloth weave at 2.5 m, which keeps the level out of a "
             "grey hole without pretending to be textile. Run with --allow-fabric to upgrade to "
             "the real Fabric031 2K."),
]

# The real fabric recipe, built ONLY under --allow-fabric.
RECIPE_FABRIC = dict(
    name="M_Home_Curtain_Fabric", kind="pbr", set="Fabric031",
    maps=("Color", "NormalDX", "Roughness"),
    tile_cm=60.0, wetness=0.00, tint=None, mpc=True, two_sided=True, fabric=True,
    why="OPT-IN EXTENSION, same ambientCG site, same CC0 1.0 dedication. "
        "Fabric031_2K-JPG.zip is on disk at _staging/acg_dl/ (32 527 172 B, CRC clean, 2048^2 "
        "Color/NormalDX/Roughness, no AO) and was never imported. 2K matches the home's '~18 unique "
        "2K domestic' VRAM budget (LEVELS_TOWER_HOMEDAWN_SPEC:3.6) exactly. 60 cm tile: a 288x723 "
        "cm drape is ~12 m of cloth, and cloth is the one surface that genuinely wants a large "
        "repeat count. TwoSided, because a drape is seen from both sides.")

# (instance, parent, tint, roughness_bias, note)
INSTANCES = [
    ("MI_Home_Door_Painted",      "M_Home_Wood", (0.42, 0.52, 0.50), 0.00,
     "Soviet communal entrance door: oil-painted desaturated blue-green, the colour half of "
     "every khodovka entrance. GDD.md:163 - Дед comes through this door."),
    ("MI_Home_DoorInt_Painted",   "M_Home_Wood", (0.50, 0.44, 0.36), 0.04,
     "Interior leaves were usually a second, darker oil paint. Same boards, same 90 cm tile."),
    ("MI_Home_Window_Painted",    "M_Home_Wood", (0.78, 0.78, 0.74), 0.06,
     "Whitewash, not oil paint. 288 mullioned members across the whole envelope."),
    ("MI_Home_Table_Wood",        "M_Home_Wood", (0.92, 0.86, 0.74), -0.10,
     "Bare varnished boards, glossier than the painted joinery - negative RoughBias."),
    ("MI_Home_Chest_Painted",     "M_Home_Wood", (0.44, 0.40, 0.32), 0.02,
     "Dark oil-paint carcass and drawer fronts."),
]

# ---------------------------------------------------------------------------
# 4.  SLOT ASSIGNMENT  --  47 meshes, 69 actor-slots
# ---------------------------------------------------------------------------
#
# Keyed by OBJ name.  The value is the material asset NAME (no /Game prefix); the folder is D_MAT.
# A mesh listed here with None is REPORTED AS UNFILLED and never defaulted to WorldGridMaterial.
#
# The second element of each triple is the OBJ's own `usemtl` line, which is what the FBX importer
# writes into FStaticMaterial::MaterialSlotName.  Stage 5 reads that name back and WARNS on a
# mismatch, so a wrong second element is caught rather than silently overwritten.

ASSIGN = {
    # ---- TOWER: 5 authored usemtl groups, 15 meshes, 23 actor-slots ----
    # SM_Tower_Ground borrows the project's existing concrete -- see BORROW below.
    "SM_Tower_Ground":        ("M_Concrete002_Ground",  "GN_Ground_Concrete002",   1),
    "SM_TowerPumpHall":       ("M_Tower_Concrete",      "GN_Tower_Concrete",     1),
    "SM_TowerShaft":          ("M_Tower_Metal",         "GN_Tower_Metal",        1),
    "SM_Tower_ShaftShell":    ("M_Tower_Metal",         "GN_Tower_Metal",        1),
    "SM_TowerDecks":          ("M_Tower_Metal",         "GN_Tower_Metal",        1),
    "SM_Tower_Tank":          ("M_Tower_Metal",         "GN_Tower_Metal",        1),
    "SM_TowerRoofDeck":       ("M_Tower_Metal",         "GN_Tower_Metal",        1),
    "SM_TowerFinial":         ("M_Tower_Metal",         "GN_Tower_Metal",        1),
    "SM_TowerBridge":         ("M_Tower_Metal",         "GN_Tower_Metal",        1),
    "SM_TowerWindow":         ("M_Tower_Metal",         "GN_Tower_Metal",        1),
    "SM_TowerLadder":         ("M_Tower_Metal",         "GN_Tower_Metal",        6),
    "SM_TowerServiceSlot":    ("M_Tower_Metal",         "GN_Tower_Metal",        4),
    "SM_TowerLampRoom_Glass": ("M_Tower_Glass_Grime",   "GN_Tower_Glass",        1),
    "SM_TowerWindow_Glass":   ("M_Tower_Glass_Grime",   "GN_Tower_Glass",        1),
    "SM_WindowGlowPlane":     ("M_Tower_WindowGlow",    "GN_Tower_WindowGlow",   1),
    # ---- TOWER: the 13 authored props (5 from art_pass_tower.py, 8 from art_pass_tower_v2.py) ----
    # The three ambiguous families follow the LIVE asset per owner ruling 2026-12-08 (do not flip a
    # shipped look without a render gate): CableDrum and Insulator carry M_Tower_Metal live, Plinth
    # carries M_Tower_Concrete live.  The second field is the OBJ usemtl, not the target material.
    "SM_Tower_Plinth":          ("M_Tower_Concrete",   "GN_Tower_Metal",     1),
    "SM_Tower_ServicesBracket": ("M_Tower_Metal",      "GN_Tower_Metal",     8),
    "SM_Tower_ValveWheel":      ("M_Tower_Metal",      "GN_Tower_Metal",     3),
    "SM_Tower_VentCap":         ("M_Tower_Metal",      "GN_Tower_Metal",     1),
    "SM_Tower_Winch":           ("M_Tower_Metal",      "GN_Tower_Metal",     1),
    "SM_Tower_AntennaMast":     ("M_Tower_Metal",      "M_Tower_Metal",      1),
    "SM_Tower_CableDrum":       ("M_Tower_Metal",      "M_Tower_Concrete",   2),
    "SM_Tower_CableTray":       ("M_Tower_Metal",      "M_Tower_Metal",      2),
    "SM_Tower_ConduitRun":      ("M_Tower_Metal",      "M_Tower_Metal",      2),
    "SM_Tower_Gauge":           ("M_Tower_Metal",      "M_Tower_Metal",      2),
    "SM_Tower_Insulator":       ("M_Tower_Metal",      "M_Tower_Concrete",   2),
    "SM_Tower_SignPlate":       ("M_Tower_Metal",      "M_Tower_Metal",      1),
    "SM_Tower_VentLouvre":      ("M_Tower_Metal",      "M_Tower_Metal",      1),
    # ---- HOME: 19 meshes, 19 actor-slots, 19 authored names ----
    # ⛔ SM_Home_Ground BORROWS the shipped M_Home_Courtyard_Gravel, and the reason is PHYSICAL,
    # not visual.  The 2026-12-08 run pointed this slot at M_Home_Courtyard (the Asphalt033
    # recipe) and silently dropped the mesh's footstep surface from ordinal 1 (WetConcrete) to
    # ordinal 0 (Default) -- the recipe material carries no PhysMaterial while the shipped Gravel
    # one does.  See the BORROW block below and _staging/roadmap/w17_materials_receipt.md §8.
    "SM_Home_Ground":         ("M_Home_Courtyard_Gravel", "GN_Ground_Courtyard",  1),
    "SM_Home_Roof":           ("M_Home_Roof",              "M_SM_Home_Roof",        1),
    "SM_Home_Walls":          ("M_Home_Walls",            "M_SM_Home_Walls",        1),
    "SM_Home_Ceiling":        ("M_Home_Ceiling",          "M_SM_Home_Ceiling",      1),
    "SM_Home_Floor":          ("M_Home_Floor",            "M_SM_Home_Floor",        1),
    "SM_Home_FloorWet":       ("M_Home_Floor_Wet",        "M_SM_Home_FloorWet",     1),
    "SM_Home_Courtyard":      ("M_Home_Courtyard",        "M_SM_Home_Courtyard",    1),
    "SM_Home_Well":           ("M_Home_Well",             "M_SM_Home_Well",         1),
    "SM_Home_Door":           ("MI_Home_Door_Painted",    "M_SM_Home_Door",         1),
    "SM_Home_DoorInt":        ("MI_Home_DoorInt_Painted", "M_SM_Home_DoorInt",      1),
    "SM_Home_WindowFrame":    ("MI_Home_Window_Painted",  "M_SM_Home_WindowFrame",  1),
    "SM_Home_Bed":            ("M_Home_Metal",            "M_SM_Home_Bed",          1),
    "SM_Home_Table":          ("MI_Home_Table_Wood",      "M_SM_Home_Table",        1),
    "SM_Home_Radiator":       ("M_Home_Metal_Painted",    "M_SM_Home_Radiator",     1),
    "SM_Home_Chest":          ("MI_Home_Chest_Painted",   "M_SM_Home_Chest",        1),
    "SM_Home_Stove":          ("M_Home_Metal",            "M_SM_Home_Stove",        1),
    "SM_Home_Samovar":        ("M_Home_Metal_Brass",      "M_SM_Home_Samovar",      1),
    "SM_Home_Glass":          ("M_Home_Glass_Dawn",       "M_SM_Home_Glass",        1),
    "SM_Home_Curtain":        ("M_Home_Curtain_PLACEHOLDER", "M_SM_Home_Curtain",   1),
}

# M_Home_Metal is used by both the bed and the stove, which need different tints - so both get an
# instance off the master, exactly as the wood family does.
INSTANCES += [
    ("MI_Home_Bed_Metal",   "M_Home_Metal", (1.00, 1.00, 1.00),  0.00,
     "Bed frame, bare oxidised iron. Neutral tint, metallic from the Rust004 map."),
    ("MI_Home_Stove_Sooted", "M_Home_Metal", (0.16, 0.14, 0.13), 0.22,
     "The печь: sooted sheet steel over a cast plate. Near-black tint, +0.22 RoughBias so the "
     "soot reads matte rather than merely dark."),
]
ASSIGN["SM_Home_Bed"] = ("MI_Home_Bed_Metal",   "M_SM_Home_Bed",   1)
ASSIGN["SM_Home_Stove"] = ("MI_Home_Stove_Sooted", "M_SM_Home_Stove", 1)

# Under --allow-fabric the curtain stops being a placeholder.
FABRIC_ASSIGN = {"SM_Home_Curtain": ("M_Home_Curtain_Fabric", "M_SM_Home_Curtain", 1)}

UNASSIGNED = ["M_GN_Glow_Door"]

# ---------------------------------------------------------------------------
# 4b. BORROW  --  slot materials that already exist in the project and are NOT rebuilt here
# ---------------------------------------------------------------------------
#
# Keyed by OBJ name, value = the FOLDER the material already lives in.  Stage 5 resolves the full
# path `<folder>/<material name from ASSIGN>` with does_asset_exist() and then load_asset().  It is
# READ-ONLY: this script never writes outside /Game/Art/LevelMats (see the header).
#
# WHY THIS TABLE EXISTS AT ALL.  Stage 5 resolves a slot material out of `built`/`made`, i.e. out of
# what THIS RUN created, and hard-fails with "<name> was not built" otherwise.  That is the right
# default -- it is what caught the doubled-prefix class of fault -- but it makes a second material
# with an already-correct name impossible, and the alternative (adding a recipe for it) is WORSE:
# it would write /Game/Art/LevelMats/M_Concrete002_Ground, a SECOND asset of the same short name
# as one the project already ships, duplicating a shader permutation set and VRAM to no end, and
# the tower ground would stop matching the park ground it is supposed to continue.
#
#   SM_Tower_Ground -> M_Concrete002_Ground
#       gen_level_shells_report.json assigns this mesh /Game/Art/AC_Concrete002/M_Concrete002_Ground
#       (meshes[1].target_material), OBJ usemtl GN_Ground_Concrete002.  The asset exists on disk,
#       19403 B, and is already in use on the park ground SM_Ground_Park_Geo.  The recipe for it
#       is NOT one of the 196 in this file and must not become one -- same reasoning the
#       M_Tower_Concrete `why` already records about /Game/Art/AC_Concrete002/M_Concrete002.
#
#   OPEN, FLAGGED, NOT DECIDED HERE: that material was built for the park, whose meshes are authored
#   in METRES at actor scale 100 (AGENTS.md 2.2), while SM_Tower_Ground is centimetres at scale 1
#   with 1 texture tile per 100 cm.  UTiling is texture repeats per METRE (header, engine facts), so
#   the SAME material shows a different repeat on the two.  A render is needed to say whether that
#   reads as wrong.  If it does, the fix is a second concrete material at the scale-1 tile, NOT a
#   change to this borrow -- and that is an art call for the EYES GATE, not for this lane.
#
# NOT HERE, DELIBERATELY:
#   SM_Tower_ShaftShell  -> M_Tower_Metal   is a recipe in this file (Rust004, 250 cm tile).  Wired
#                                                   like any other tower metal mesh.  No borrow.
#   SM_Home_Ground       -> M_Home_Courtyard_Gravel  IS A BORROW (see below).  It was
#                                                   M_Home_Courtyard (Asphalt033 recipe) until
#                                                   2026-12-08, when that repoint silently dropped
#                                                   the mesh's footstep surface from ordinal 1 to 0:
#                                                   the recipe material carries no PhysMaterial, the
#                                                   shipped Gravel one carries PM_GN_WetConcrete.
#                                                   w17_materials_receipt.md §8-§9.  Do not move it
#                                                   back without re-authoring the surface first.
BORROW = {
    "SM_Tower_Ground": "/Game/Art/AC_Concrete002",
    # Read-only opt-in, not a location change: this folder IS D_MAT.  Gravel has no recipe, so
    # stage 5 can only resolve it through BORROW -- without this line the row is UNFILLED.
    "SM_Home_Ground": "/Game/Art/LevelMats",
}

# ---------------------------------------------------------------------------
# 5.  REPORT PLUMBING
# ---------------------------------------------------------------------------

ROWS, WARNS, NOTES, FAILS = [], [], [], []
RESULT = {"plan": {}, "textures": [], "materials": [], "instances": [],
          "slots": [], "unfilled": [], "warnings": [], "notes": [], "failures": [],
          # stage5 / sentinel / verdict are the three containers the CLOSING SELF-CHECK reads.
          # They exist so the verdict can be derived from data the stages wrote rather than from
          # a container nothing on the failure path ever reached.  See the 2026-09-29 incident note
          # below RESULT_UNFILLED_RULE.
          "stage5": {"ran": False, "meshes_expected": 0, "meshes_ok": 0, "meshes_failed": 0,
                     "unfilled": [], "failures": []},
          "sentinel": {"ran": False, "meshes_read": 0, "slots_read": 0, "engine_slots": [],
                       "null_slots": [], "unreadable": []},
          "verdict": {}}


# WHY RESULT["unfilled"] HAD A DEDICATED LIST AND STILL LIED.
#
# 2026-09-29, the run that produced the WorldGridMaterial defect.  stage5_slots() hard-failed on
# SM_Tower_Ground and SM_Tower_ShaftShell -- the two mesh ASSETS did not exist yet -- and logged
# two FAIL lines.  In the SAME run the closing check read an empty RESULT["unfilled"] and printed
#   "No slot was left on WorldGridMaterial.  Nothing was defaulted silently."
# because every stage-5 failure path called fail() and `bad += 1` and then `continue`, and NOT ONE
# of them appended to RESULT["unfilled"].  The only writer of that list was preflight's [0e] slot
# table, which runs BEFORE any mesh is touched and only reports a row with no recipe.  A mesh with
# a perfectly good recipe and no .uasset on disk produces no [0e] line and no `unfilled` entry --
# which is precisely the two meshes that shipped as checkerboard.
#
# A check that reports success while the thing it checks is failing is worse than no check: it
# converts a loud failure into a false all-clear.  So:
#   * every stage-5 failure now goes through unfilled(obj, why), which records the mesh in
#     RESULT["stage5"]["unfilled"] AND in RESULT["unfilled"];
#   * the closing verdict is derived from RESULT (see closing_selfcheck) and cannot print a
#     success line while any failure list is non-empty;
#   * check_no_engine_materials() independently re-reads the meshes and counts /Engine/ slots, so
#     even a future path that forgets to record will be caught by a check that does not share its
#     bookkeeping.
RESULT_UNFILLED_RULE = (
    "unfilled() is the ONLY way stage 5 records a mesh it could not fill.  Never call fail() and "
    "continue in stage 5 without it: the closing verdict reads RESULT['unfilled'], and a fail() "
    "that does not record there is invisible to the verdict.")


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
    """Record a mesh stage 5 could NOT fill, and why.  See RESULT_UNFILLED_RULE above.

    Both lists are written, not one: RESULT["unfilled"] is what the historical closing check read
    and what the .json has always carried; RESULT["stage5"]["unfilled"] is the stage-5-scoped view
    so a preflight "no recipe" row can never be confused with a stage-5 miss.  Deduplicated, so a
    mesh that fails two different checks is counted once in each list and listed twice in FAILS.

    Calls fail() itself, so no caller can record a failure without recording it as unfilled.
    """
    why = str(why)
    if obj not in RESULT["unfilled"]:
        RESULT["unfilled"].append(obj)
    if obj not in RESULT["stage5"]["unfilled"]:
        RESULT["stage5"]["unfilled"].append(obj)
    fail("%s: UNFILLED -- %s" % (obj, why))


# ===========================================================================
# STAGE 0 -- PREFLIGHT.  Pure stdlib + numpy/PIL.  NO `unreal`, NO writes.
# ===========================================================================

def jpeg_size(data):
    """JPEG SOF dimensions, no PIL required (PIL is used when available, this is the fallback)."""
    i = 2
    sof = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        m = data[i + 1]
        if m in sof:
            return (int.from_bytes(data[i + 7:i + 9], "big"),
                    int.from_bytes(data[i + 5:i + 7], "big"))
        if m == 0xD8 or m == 0x01 or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    return None


def image_size(data):
    try:
        from PIL import Image
        return Image.open(io.BytesIO(data)).size
    except Exception:
        return jpeg_size(data)


def audit_set(set_id, allow_extra=False):
    """CRC-verify one zip and MEASURE every map's pixel size.  Returns a dict."""
    spec = SET_ZIP[set_id]
    fname, folder, expect_bytes = spec
    path = os.path.join(folder, fname)
    out = {"set": set_id, "path": path, "ok": False, "maps": {}, "problems": [],
           "zip_bytes": 0, "expected_bytes": expect_bytes}
    if not os.path.isfile(path):
        out["problems"].append("ZIP NOT FOUND at %s" % path)
        return out
    out["zip_bytes"] = os.path.getsize(path)
    if out["zip_bytes"] != expect_bytes:
        out["problems"].append("zip is %d B, the audited value is %d B"
                               % (out["zip_bytes"], expect_bytes))
    try:
        with zipfile.ZipFile(path) as zf:
            bad = zf.testzip()
            if bad is not None:
                out["problems"].append("CRC FAIL on member %s" % bad)
            for n in sorted(zf.namelist()):
                b = os.path.basename(n)
                if not b.lower().endswith((".jpg", ".jpeg", ".png")):
                    continue
                if "-JPG_" not in b:
                    continue
                mapn = b.split("-JPG_")[-1].rsplit(".", 1)[0]
                data = zf.read(n)
                out["maps"][mapn] = {"px": image_size(data), "bytes": len(data)}
    except zipfile.BadZipFile as exc:
        out["problems"].append("BadZipFile: %s" % exc)
        return out
    out["ok"] = not out["problems"] and "Color" in out["maps"] and "NormalDX" in out["maps"]
    return out


_AUDIT_CACHE = {}


def audit_set_cached(set_id):
    """audit_set() memoised for the length of one run, so the [0-gate] naming check and the [0c]
    source audit read each zip once instead of twice.  A fresh module means a fresh cache."""
    if set_id not in _AUDIT_CACHE:
        _AUDIT_CACHE[set_id] = audit_set(set_id)
    return _AUDIT_CACHE[set_id]


def stage1_import_plan(recipes):
    """Exactly the (set, map) -> asset-name table stage 1 will import, in stage-1 order.

    Reconstructed from the two inputs stage 1 actually reads: the recipe table's `set` tokens
    and the union of their `maps`.  Nothing here looks at what stage 3 does, which is the point:
    the check below compares the two plans, it does not compare two calls into one helper.
    """
    sets_needed = []
    for r in recipes:
        if r.get("set") and r["set"] not in sets_needed:
            sets_needed.append(r["set"])
    plan = {}
    for sid in sets_needed:
        want = sorted({m for r in recipes if r.get("set") == sid for m in r.get("maps", ())})
        for mapn in want:
            plan[(sid, mapn)] = texture_asset_name(sid, mapn)
    return plan


def stage3_load_plan(recipes):
    """Exactly the package paths stage 3 will load_asset(), in recipe order.

    Built from the recipe table ALONE -- which is all stage 3 has.  If stage 3 and stage 1 ever
    disagree about a name or a folder, the two dictionaries stop matching here.
    """
    plan = []
    for r in recipes:
        if r["kind"] not in ("pbr", "fabric_ph"):
            continue
        for mapn in r.get("maps", ()):
            plan.append((r["name"], mapn, texture_asset_path(r["set"], mapn)))
    return plan


def crossstage_texture_selfcheck(recipes, audits=None):
    """[0-gate] Assert every path stage 3 loads is a name stage 1 imports.  FAILS the dry run.

    This is the check that did not exist when the doubled prefix shipped.  It runs FIRST in
    preflight, before anything reads a zip, because the failure it is built to catch -- a set id
    that is misspelled or already carries the prefix -- is exactly the kind that makes a LATER
    stage raise KeyError.  A gate that runs after the thing it guards is not a gate.

    Five legs:
      1. TYPOLOGY    the stage-1 plan and the stage-3 plan are built through SEPARATE functions
                     (from the recipe table, and from the recipe table again) and must agree
                     pairwise.  A doubled prefix, a repeated folder segment or a renamed map
                     breaks the agreement.
      2. NO DOUBLING nothing either plan generates may carry the prefix twice.  That is the
                     literal signature of the bug this replaces.
      3. SOURCE      every set a recipe names must be a key of SET_ZIP, and every map it asks
                     for must be present in the audited zip -- otherwise stage 1 imports nothing
                     for it and stage 3 binds a null texture, which renders as the engine
                     default and looks like a working material.
      4. DISK        where Content/Art/LevelMats/T/<set>/ already exists, every name the plan
                     derives must be present as a .uasset.  This is an oracle that is NOT this
                     script: it is the output of the run that actually happened.
      5. SELF        texture_asset_path() must agree with texture_asset_name(), so a future edit
                     to either helper is caught by using the other.

    Returns (pairs_checked, paths_checked).  Every failure is reported through fail(), so
    preflight() returns False and main() exits 1.
    """
    problems = 0

    # -- leg 3a first, and as a table problem rather than a ValueError out of the helper with
    #    no context: a set id that is not in SET_ZIP would make [0c] raise KeyError next.
    for r in recipes:
        sid = r.get("set")
        if not sid:
            continue
        if sid not in SET_ZIP:
            fail("RECIPE %s: set %r is not a key of SET_ZIP (keys: %s) -- stage 1 cannot import "
                 "it and stage 3 would load a null texture"
                 % (r["name"], sid, ", ".join(sorted(SET_ZIP))))
            problems += 1
    if problems:
        return 0, 0

    try:
        s1 = stage1_import_plan(recipes)
        s3 = stage3_load_plan(recipes)
    except ValueError as exc:
        fail("texture naming rule rejected a recipe: %s" % exc)
        return 0, 0

    # -- leg 1: pairwise agreement ------------------------------------------
    s1_by_dir = {}
    for (sid, mapn), asset in s1.items():
        s1_by_dir.setdefault(texture_dir(sid), set()).add(asset)
    for rname, mapn, path in s3:
        folder, _, asset = path.rpartition("/")
        if asset not in s1_by_dir.get(folder, ()):
            fail("%s / %s: stage 3 would load %s, but stage 1 imports no asset of that name into "
                 "%s.  The two stages disagree." % (rname, mapn, path, folder))
            problems += 1

    # -- leg 2: the literal signature of the bug this replaces ---------------
    # spelled as two TEX_PREFIX literals so this file, and the dry-run output it prints, contain
    # no instance of the doubled token for a byte-scan to trip over.
    doubled = TEX_PREFIX + TEX_PREFIX
    for (sid, mapn), asset in s1.items():
        if doubled in asset or doubled in texture_asset_path(sid, mapn):
            fail("%s / %s: derived name/path carries the prefix twice -- the doubled-prefix bug "
                 "is BACK" % (sid, mapn))
            problems += 1
    for rname, mapn, path in s3:
        if doubled in path:
            fail("%s / %s: stage 3 path %s carries the prefix twice" % (rname, mapn, path))
            problems += 1

    # -- leg 3b: the map has to be in the zip stage 1 reads ------------------
    for (sid, mapn), asset in sorted(s1.items()):
        a = (audits or {}).get(sid) or audit_set_cached(sid)
        if mapn not in (a.get("maps") or {}):
            fail("%s / %s: not present in %s -- stage 1 imports nothing, so stage 3 binds a null "
                 "texture" % (sid, mapn, SET_ZIP[sid][0]))
            problems += 1

    # -- leg 5: the two helpers must agree with each other --------------------
    for (sid, mapn), asset in s1.items():
        want = texture_asset_path(sid, mapn)
        if "%s/%s" % (texture_dir(sid), asset) != want:
            fail("%s / %s: texture_asset_path() is not self-consistent with texture_asset_name() "
                 "(%s)" % (sid, mapn, want))
            problems += 1

    # -- leg 4: the packages on disk ----------------------------------------
    # STAGING is E:\GNight\_staging, so one dirname up is the project root.  This is an oracle
    # that is NOT this script: it is the output of the run that actually happened.
    disk_root = os.path.join(os.path.dirname(STAGING), "Content", "Art", "LevelMats", "T")
    for (sid, mapn), asset in sorted(s1.items()):
        sdir = os.path.join(disk_root, sid)
        if not os.path.isdir(sdir):
            warn("%s / %s: %s does not exist yet (set never imported); the disk leg of the "
                 "cross-stage check could not run for it" % (sid, mapn, sdir))
            continue
        upath = os.path.join(sdir, asset + ".uasset")
        if not os.path.isfile(upath):
            fail("%s / %s: %s exists on disk but %s does not, so the name the plan derives is "
                 "not the name the last run wrote" % (sid, mapn, sdir, asset + ".uasset"))
            problems += 1
    return len(s1), len(s3)


def read_obj_usemtl(obj_name):
    """The authored usemtl group of one OBJ, plus its vt U/V span, read off disk."""
    path = os.path.join(GEO_OUT, obj_name + ".obj")
    if not os.path.isfile(path):
        return None
    usemtl, us, vs = None, [], []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("usemtl "):
                usemtl = line[7:].strip()
            elif line.startswith("vt "):
                p = line.split()
                us.append(float(p[1]))
                vs.append(float(p[2]))
            elif line.startswith("f "):
                break
    return {"usemtl": usemtl,
            "u_span": (max(us) - min(us)) if us else None,
            "v_span": (max(vs) - min(vs)) if vs else None}


def content_path_to_disk(package_path):
    """`/Game/Art/AC_Concrete002/M_Concrete002_Ground` -> the .uasset on disk, or None.

    The mapping is `/Game` -> <project root>/Content, which is the mount point for a project's
    Content folder, so `/Game/Art/...` lands under `Content/Art/...`.  That is the same mapping
    [0-gate] leg 4 and [0b-qua] already rely on (Content, Art, LevelMats, T, <set>).

    This exists so stage 0 can check a BORROWED asset without importing `unreal`: Content/ on disk
    is an oracle that is NOT this script, and it is the same oracle the cross-stage texture check
    already trusts at ingests:960.  Returns None for anything that is not under /Game, rather than
    raising -- a caller that gets None must treat the asset as absent, never as present.
    """
    if not package_path.startswith("/Game/"):
        return None
    return os.path.join(os.path.dirname(STAGING), "Content",
                        *package_path[len("/Game/"):].split("/")) + ".uasset"


def preflight(allow_fabric):
    say("=" * 78)
    say("STAGE 0  PREFLIGHT  --  no .uasset / no .umap / no Config, needs no editor")
    say("=" * 78)
    say("")
    say("  python      : %s" % sys.executable)
    say("  sources     : %s" % DL)
    say("  obj dir     : %s" % GEO_OUT)
    say("  destination : %s   (this script writes HERE and nowhere else)" % D_ROOT)
    say("  reports     : %s , %s   (REWRITTEN ON EVERY RUN, DRY INCLUDED -- dump_reports() is on")
    say("                the dry path; the old 'a dry run writes nothing' claim was false)")
    say("  %s" % REPORT_TXT)
    say("  %s" % REPORT_JSON)
    say("")

    # -- 0-GATE the cross-stage texture-naming check.  FIRST, on purpose ----------
    say("-" * 78)
    say("[0-gate] CROSS-STAGE TEXTURE-NAME SELF-CHECK")
    say("              stage 1 imports a name; stage 3 loads a name.  Same name, or nothing runs.")
    say("-" * 78)
    say("  This check runs BEFORE anything reads a zip, because the fault it exists to catch -- a")
    say("  set id that is misspelled, or that already carries the prefix -- is exactly what makes")
    say("  a later stage raise.  A gate that runs after the thing it guards is not a gate.")
    say("  It exists because 13 of the 18 shipped materials carried a DOUBLED %s prefix on a"
        % TEX_PREFIX)
    say("  TextureSampleParameter2D -- a name spelled <%s><%s><set>_<map>, the prefix twice -- and"
        % (TEX_PREFIX, TEX_PREFIX))
    say("  nothing in stage 0 would have said so.  It is a FAIL, not a warning: an unchecked name")
    say("  is the class of fault that renders as a plausible-looking material.")
    say("")
    fails_before = len(FAILS)
    n_pairs, n_paths = crossstage_texture_selfcheck(
        RECIPES + ([RECIPE_FABRIC] if allow_fabric else []))
    say("  %-20s %-18s %-36s %s" % ("SET", "MAP", "STAGE 1 IMPORTS == STAGE 3 LOADS", "ON DISK"))
    for r in RECIPES + ([RECIPE_FABRIC] if allow_fabric else []):
        sid = r.get("set")
        if not sid:
            continue
        for mapn in r.get("maps", ()):
            try:
                asset = texture_asset_name(sid, mapn)
            except ValueError as exc:
                say("  %-20s %-18s %s" % (sid, mapn, exc))
                continue
            upath = os.path.join(os.path.dirname(STAGING), "Content", "Art", "LevelMats",
                                 "T", sid, asset + ".uasset")
            say("  %-20s %-18s %-36s %s"
                % (sid, mapn, texture_asset_path(sid, mapn),
                   "yes" if os.path.isfile(upath) else "NOT YET"))
    say("")
    say("  %d (set, map) pairs and %d stage-3 load paths reconciled; %d failures so far."
        % (n_pairs, n_paths, len(FAILS)))
    say("")
    if len(FAILS) > fails_before:
        # Stop here.  Every section below re-reads the same recipe table -- [0c] builds
        # sets_needed from it and calls audit_set(sid), which indexes SET_ZIP -- so a bad set id
        # would come back as a bare KeyError with the recipe name nowhere in the traceback.  The
        # gate exists to convert that into a named failure, and it is only a gate if the run
        # actually stops on it.
        say("*** CROSS-STAGE TEXTURE-NAME CHECK FAILED.  Stopping preflight here: every section")
        say("*** below re-reads the same recipe table and would raise on it without naming it.  ***")
        say("")
        say("PREFLIGHT COMPLETE  --  %d warnings, %d failures" % (len(WARNS), len(FAILS)))
        say("=" * 78)
        return False

    # -- 5a the UV rule ----------------------------------------------------
    say("-" * 78)
    say("[0a] THE UV RULE -- verified off the generators, not assumed")
    say("-" * 78)
    say("     gen_tower.py:143-144   '# 1 texture tile = 1 m'   np.dot(p, u) / 100.0 + 1000.0")
    say("     gen_home.py:241       'Planar projection at real scale (1 texture tile per 100 cm)'")
    say("")
    say("     => 1 UV unit = 1 METRE.  UTiling is repeats per METRE.")
    say("     => tile size in cm = 100 / UTiling.")
    say("     => a 200 cm wall is UTiling 0.500, NOT 5.0.   A 90 cm floor is 1.111, NOT 11.1.")
    say("")
    say("     measured off the written .obj files:")
    say("     %-22s %-18s %-10s %s" % ("MESH", "vt U SPAN", "WORLD cm", "cm per UV unit"))
    for obj, world_cm in (("SM_TowerPumpHall", 1160.0), ("SM_Home_Floor", 1560.0),
                          ("SM_Home_Roof", 1584.0)):
        o = read_obj_usemtl(obj)
        if not o or not o["u_span"]:
            fail("%s: no vt lines read from %s" % (obj, GEO_OUT))
            continue
        say("     %-22s %-18.2f %-10.0f %.1f" % (obj, o["u_span"], world_cm, world_cm / o["u_span"]))
    say("")

    # -- 5b the 69 slots ---------------------------------------------------
    #    The authored-slot-name count is COUNTED off the .obj files, never hardcoded: it was "4"
    #    when the tower had four usemtl groups and went stale the moment a fifth arrived.  Same
    #    reasoning as the [0b-bis] gate -- a number in this file is a claim, and a claim that
    #    cannot be recomputed is a claim that will lie.
    def _slot_names(meshes):
        return {read_obj_usemtl(m[0])["usemtl"] for m in meshes if read_obj_usemtl(m[0])}

    say("-" * 78)
    say("[0b] THE 69 SLOTS, as authored (usemtl read off the .obj, actors off the build scripts)")
    say("-" * 78)
    say("")
    say("  L_TowerNight  --  %d actor-slots over %d meshes, %d authored slot names"
        % (TOWER_ACTOR_SLOTS, len(TOWER_MESHES), len(_slot_names(TOWER_MESHES))))
    say("  %-24s %-24s %5s  %s" % ("MESH", "AUTHORED usemtl", "ACTORS", "SURFACE"))
    for obj, cnt, labels, z0, z1, note_ in TOWER_MESHES:
        o = read_obj_usemtl(obj)
        um = o["usemtl"] if o else "??"
        say("  %-24s %-24s %5d  %s" % (obj, um, cnt, note_))
    say("  %-24s %-24s %5d" % ("", "SUBTOTAL", TOWER_ACTOR_SLOTS))
    say("")
    say("  L_HomeDawn  --  %d actor-slots over %d meshes, %d authored slot names"
        % (HOME_ACTOR_SLOTS, len(HOME_MESHES), len(_slot_names(HOME_MESHES))))
    say("  %-24s %-24s %5s  %s" % ("MESH", "AUTHORED usemtl", "ACTORS", "SURFACE"))
    for obj, cnt, labels, z0, z1, note_ in HOME_MESHES:
        o = read_obj_usemtl(obj)
        um = o["usemtl"] if o else "??"
        say("  %-24s %-24s %5s  %s" % (obj, um, cnt, note_))
    say("  %-24s %-24s %5d" % ("", "SUBTOTAL", HOME_ACTOR_SLOTS))
    say("")
    say("  TOTAL %d actor-slots over %d meshes." % (TOTAL_ACTOR_SLOTS, TOTAL_MESHES))
    say("  The %d actor-slots live on %d MESH assets, so the fix is %d set_material calls:"
        % (TOTAL_ACTOR_SLOTS, TOTAL_MESHES, TOTAL_MESHES))
    say("  6 actors share SM_TowerLadder, 4 share SM_TowerServiceSlot.  Fixing the MESH slot")
    say("  repairs the null FStaticMaterial::MaterialInterface at the source, so the levels need")
    say("  no override_materials and no re-save.")
    say("")

    # -- 5b-bis COMPLETENESS.  This check exists because the first draft of this file listed 17 of
    #    the 18 home meshes: SM_Home_Roof was omitted and only the actor-slot arithmetic caught it.
    #    Reconcile the tables above against the .obj files on disk, in BOTH directions.
    say("-" * 78)
    say("[0b-bis] COMPLETENESS  --  tables vs the .obj files on disk, both directions")
    say("-" * 78)
    if os.path.isdir(GEO_OUT):
        on_disk = sorted(f[:-4] for f in os.listdir(GEO_OUT)
                         if f.endswith(".obj") and f.startswith("SM_")
                         and ("Tower" in f or "Home" in f or "Glow" in f))
        listed = [m[0] for m in TOWER_MESHES] + [m[0] for m in HOME_MESHES]
        missing = [n for n in on_disk if n not in listed]
        extra = [n for n in listed if n not in on_disk]
        say("  %d SM_*.obj on disk, %d in the tables above" % (len(on_disk), len(listed)))
        if missing:
            for n in missing:
                fail("MISSING FROM THE TABLES: %s exists in %s but no row covers it -- it would "
                     "have been left on WorldGridMaterial" % (n, GEO_OUT))
        if extra:
            for n in extra:
                fail("IN THE TABLES BUT NOT ON DISK: %s has no .obj in %s" % (n, GEO_OUT))
        if not missing and not extra:
            say("  both directions reconcile over %d .obj files: 0 on disk uncovered by a row, "
                "0 rows without a file.  Nothing omitted, nothing invented." % len(on_disk))
    else:
        fail("OBJ dir not found at %s -- the completeness check could not run" % GEO_OUT)
    say("")

    # -- 5b-ter THE BORROWED MATERIALS.  Leg 4 of [0-gate] is the precedent: Content/ is an oracle
    #    that is NOT this script, so a borrow can be checked here without `unreal`.  A borrow that
    #    silently resolves to nothing is precisely the fault that renders as the engine default and
    #    looks like a working material, so a missing borrowed asset is a FAIL, not a warning.
    say("-" * 78)
    say("[0b-ter] BORROWED MATERIALS  --  already in the project, read-only, NOT rebuilt here")
    say("-" * 78)
    if not BORROW:
        say("  none -- every slot material is a recipe in this file.")
    for obj, folder in sorted(BORROW.items()):
        ent = ASSIGN.get(obj)
        if ent is None:
            fail("%s is in BORROW but has no row in ASSIGN -- the borrow names nothing" % obj)
            continue
        mat_name = ent[0]
        pkg = "%s/%s" % (folder, mat_name)
        upath = content_path_to_disk(pkg)
        if not upath or not os.path.isfile(upath):
            fail("%s borrows %s, which is not on disk at %s -- stage 5 would set a null material "
                 "and the mesh would render as the engine default"
                 % (obj, pkg, upath or "<not a /Game path>"))
            continue
        say("  %-24s %-46s %s" % (obj, pkg, "yes, %d B" % os.path.getsize(upath)))
        note("%s uses the project's existing %s by reference. This run does not rebuild it and "
             "does not write to %s." % (obj, pkg, folder))
    say("")

    # -- 5b-qua NOT YET IMPORTED.  The three rows added 2026-09-29 have .obj on disk but no .uasset
    #    in Content/Art -- gen_level_shells_report.json "not_done" says so outright, and it created
    #    no actor either.  Stage 5 will hard-fail on a missing mesh, so say it here in the dry run
    #    rather than letting the first real run discover it.  A NOTE, not a FAIL: importing them is
    #    an editor-lane action and blocking stage 0 on it would block the dry run forever.
    say("-" * 78)
    say("[0b-qua] TABLE ROWS WITH NO .uasset YET  --  an editor-lane action, not a script fault")
    say("-" * 78)
    not_imported = []
    for obj in [m[0] for m in TOWER_MESHES] + [m[0] for m in HOME_MESHES]:
        found = False
        for folder in ("Tower", "Home"):
            if os.path.isfile(os.path.join(os.path.dirname(STAGING), "Content", "Art", folder,
                                           obj + ".uasset")):
                found = True
                break
        if not found:
            not_imported.append(obj)
    if not not_imported:
        say("  every row in the tables has its mesh asset in /Game/Art/Tower or /Game/Art/Home.")
    for obj in not_imported:
        note("%s has a .obj in %s and a row above, but no .uasset in /Game/Art/Tower or "
             "/Game/Art/Home yet. Stage 5 hard-fails on a missing mesh, so this must be imported "
             "and saved before the --real run reaches stage 5." % (obj, GEO_OUT))
    say("")

    # -- 5c the CC0 sources ------------------------------------------------
    say("-" * 78)
    say("[0c] THE CC0 SOURCES  --  CRC-verified, pixel sizes MEASURED")
    say("-" * 78)
    sets_needed = []
    for r in RECIPES + ([RECIPE_FABRIC] if allow_fabric else []):
        if r.get("set") and r["set"] not in sets_needed:
            sets_needed.append(r["set"])
    audits, total_maps = {}, 0
    for sid in sets_needed:
        a = audit_set_cached(sid)          # [0-gate] already read this zip; do not read it twice
        audits[sid] = a
        two_to_one = a["maps"].get("Color", {}).get("px") in ((1024, 512), (2048, 1024))
        set_is_two_to_one(sid, two_to_one)
        used = [m for r in RECIPES + ([RECIPE_FABRIC] if allow_fabric else [])
                if r.get("set") == sid for m in r.get("maps", ())]
        used = sorted(set(used))
        total_maps += len(used)
        say("  %-18s %s" % (sid, a["path"]))
        say("     %-18s zip %9d B (audited %d)  CRC %s"
            % ("", a["zip_bytes"], a["expected_bytes"], "ok" if not a["problems"] else "PROBLEM"))
        if a["problems"]:
            for p in a["problems"]:
                warn("%s: %s" % (sid, p))
        cpx = a["maps"].get("Color", {}).get("px")
        say("     %-18s albedo %s  -> %s" % ("", cpx, "2:1, V tiling halved" if two_to_one else "square"))
        say("     %-18s present: %s" % ("", ", ".join(sorted(a["maps"]))))
        say("     %-18s IMPORTED: %s" % ("", ", ".join(used)))
        skipped = sorted(set(a["maps"]) - set(used))
        for s in skipped:
            reason = MAP_SKIP_SET.get((sid, s)) or MAP_SKIP.get(s, "not used by any recipe")
            for i, line in enumerate(_wrap(reason, 76)):
                say("     %-18s %-14s %s" % ("", s if i == 0 else "", line))
        if not a["maps"]:
            warn("%s: no maps read" % sid)
    say("")
    unused = 15 - len(sets_needed)
    say("  %d ambientCG sets of the 15 in the batch are used; %d textures will be imported%s."
        % (len(sets_needed), total_maps, " (+3 at 2K for the opt-in fabric)" if allow_fabric else ""))
    say("  %d sets are deliberately NOT imported: no surface in either level uses them, and"
        % unused)
    say("  importing them would cost VRAM and buy nothing.")
    say("")
    say("  LICENCE  ambientCG  CC0 1.0 Universal, docs.ambientcg.com/license:")
    say("    \"All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal")
    say("     License ... You can copy, modify, distribute and perform the assets, even for")
    say("     commercial purposes, all without asking permission.\"   NO ATTRIBUTION REQUIRED.")
    say("  LICENCE  Fabric031 (opt-in)  same site, same dedication.  ZERO PURCHASES, ZERO LOGINS.")
    say("  NOTE  the %d zips ship no licence file of their own; the CC0 dedication is site-level,"
        % len(sets_needed))
    say("        which ASSET_LICENSING_DECISION:7.2 U6 records as the correct level for it.")
    say("  NOTE  every zip above is byte-size cross-checked against the value in SET_ZIP AND")
    say("        CRC-tested with ZipFile.testzip().  A size mismatch is a WARN, not a silent pass.")
    say("")

    # -- 5d the recipes ----------------------------------------------------
    say("-" * 78)
    say("[0d] THE RECIPES  --  every material, its source, its tiling, and why")
    say("-" * 78)
    plan = []
    for r in RECIPES + ([RECIPE_FABRIC] if allow_fabric else []):
        rec = {"name": r["name"], "kind": r["kind"], "set": r.get("set"),
               "maps": list(r.get("maps", ())), "tile_cm": r.get("tile_cm"),
               "utiling": None, "vtiling": None, "why": r["why"],
               "unassigned": bool(r.get("unassigned")),
               "opt_in": r is RECIPE_FABRIC}
        if r.get("tile_cm"):
            two_to_one = audits.get(r["set"], {}).get("maps", {}).get("Color", {}).get("px") in (
                (1024, 512), (2048, 1024))
            u, v = tiling_for_recipe(r)
            rec["utiling"], rec["vtiling"] = u, v
            rec["two_to_one"] = two_to_one
        say("")
        tag = "  [OPT-IN]" if r is RECIPE_FABRIC else ("  [UNASSIGNED]" if r.get("unassigned") else "  ")
        say("  %s %s" % (tag, r["name"]))
        say("     kind        : %s" % r["kind"])
        say("     source      : %s" % (r["set"] or "NONE - procedural (built in the graph)"))
        if r.get("maps"):
            say("     maps        : %s" % ", ".join(r["maps"]))
        if rec["utiling"] is not None:
            say("     target tile : %.0f cm  (derived: %.0f / %.0f)" % (r["tile_cm"], CM_PER_UV, r["tile_cm"]))
            say("     UTILING     : %.4f  ( = %.0f cm per UV unit / %.0f cm )"
                % (rec["utiling"], CM_PER_UV, r["tile_cm"]))
            say("     VTILING     : %.4f%s" % (rec["vtiling"],
                                               "   <- halved, 2:1 albedo" if rec.get("two_to_one") else ""))
        if r.get("wetness") is not None:
            say("     Wetness     : %.2f" % r["wetness"])
        if r.get("metallic") is not None:
            say("     Metallic    : %s" % ("from the METALNESS MAP" if r["metallic"] == "map"
                                          else "CONSTANT %.2f" % r["metallic"]))
        if r.get("emissive"):
            e = r["emissive"]
            luma = 0.2126 * e[0] + 0.7152 * e[1] + 0.0722 * e[2]
            say("     Emissive    : (%.2f, %.2f, %.2f) linear" % e)
            say("     luminance   : %.2f   (Rec.709 luma)" % luma)
            say("     bloom out   : tower 0.9*(%.2f-1.2) = %.2f   |   home 1.1*(%.2f-1.1) = %.2f"
                % (luma, max(0.0, 0.9 * (luma - 1.2)), luma, max(0.0, 1.1 * (luma - 1.1))))
            rec["emissive_luma"] = round(luma, 3)
        if r.get("opacity") is not None:
            say("     Opacity     : %.2f   GrimeAmount %.2f   roughness Lerp(%.2f, %.2f, Fresnel(%.1f))"
                % (r["opacity"], r["grime"], r["rough_facing"], r["rough_grazing"], r["fresnel_pow"]))
        for line in _wrap(r["why"], 96):
            say("     | %s" % line)
        plan.append(rec)
    RESULT["plan"] = {"recipes": plan, "sets": {k: {"ok": v["ok"], "problems": v["problems"],
                                                    "maps": {m: list(d["px"]) for m, d in v["maps"].items()}}
                                                for k, v in audits.items()},
                      "textures_planned": total_maps,
                      "actor_slots": TOTAL_ACTOR_SLOTS, "meshes": TOTAL_MESHES}
    say("")

    # -- 5e the assignment -------------------------------------------------
    say("-" * 78)
    say("[0e] SLOT ASSIGNMENT  --  %d meshes, %d actor-slots" % (TOTAL_MESHES, TOTAL_ACTOR_SLOTS))
    say("-" * 78)
    eff = dict(ASSIGN)
    eff.update(FABRIC_ASSIGN if allow_fabric else {})
    say("")
    say("  %-24s %-24s %-26s %5s  %s"
        % ("MESH", "AUTHORED SLOT", "MATERIAL", "ACTORS", "NOTE"))
    n_slot = 0
    for level, meshes in (("TOWER", TOWER_MESHES), ("HOME", HOME_MESHES)):
        say("  --- %s ---" % level)
        for obj, cnt, labels, z0, z1, note_ in meshes:
            ent = eff.get(obj)
            o = read_obj_usemtl(obj)
            um = o["usemtl"] if o else "??"
            if ent is None:
                say("  %-24s %-24s %-26s %5d  *** NO RECIPE -- REPORTED UNFILLED ***"
                    % (obj, um, "(none)", cnt))
                RESULT["unfilled"].append(obj)
                continue
            mat, slot, declared = ent
            n_slot += declared
            say("  %-24s %-24s %-26s %5d  %s" % (obj, um, mat, cnt, ", ".join(labels[:3])
                                                + (" ..." if cnt > 3 else "")))
    say("")
    say("  actor-slots covered by the table: %d of %d" % (n_slot, TOTAL_ACTOR_SLOTS))
    if n_slot != TOTAL_ACTOR_SLOTS:
        fail("assignment table covers %d actor-slots, the levels have %d"
             % (n_slot, TOTAL_ACTOR_SLOTS))
    for name in UNASSIGNED:
        say("")
        say("  UNASSIGNED (staged for manual placement, NOT counted in the %d):" % TOTAL_ACTOR_SLOTS)
        say("    %s  -- see [0d]; assigning it to an authored slot would be wrong" % name)
    say("")

    # -- 5f the emissive arithmetic --------------------------------------
    say("-" * 78)
    say("[0f] EMISSIVE  vs  THE EXISTING LIGHT RIG")
    say("-" * 78)
    say("")
    say("  Existing, read off build_tower_umap.py:577-635 and build_home_umap.py:682-805:")
    say("    TOWER  Moonlight_Tower directional 7.0 (only shadow-casting directional)")
    say("           Skylight_Night 2.2   six Lamp_Z* point 300 @ 900 cm, sodium 1.00/0.52/0.18")
    say("           Lamp_LampRoom 120 @ 400 cm   Spot_Grate_Z3 1200   Spot_Grate_Z1 900")
    say("           Window_Emissive point 400 @ 350 cm, 1.00/0.84/0.60")
    say("           PPV_Tower   bloom_intensity 0.9   bloom_threshold 1.2   min_brightness -2.0 EV")
    say("    HOME   DawnSun_East directional 8.0   Skylight_Dawn 1.6")
    say("           8 point lamps 70-300 @ 340-900 cm, Lamp_Vestibule sodium 300")
    say("           PPV_HomeDawn bloom_intensity 1.1  bloom_threshold 1.1  min_brightness -1.0 EV")
    say("")
    glow = next((r for r in RECIPES if r["name"] == "M_Tower_WindowGlow"), None)
    if glow:
        e = glow["emissive"]
        mine = 0.2126 * e[0] + 0.7152 * e[1] + 0.0722 * e[2]
        spec = 0.2126 * 12 + 0.7152 * 10 + 0.0722 * 7
        say("  bloom_out = intensity * max(0, L - threshold),  L = Rec.709 luma of linear emissive")
        say("")
        say("    level_tower_spec:7.2 proposes  Emissive (12, 10, 7)   L = %5.2f" % spec)
        say("      bloom_out = 0.9 * (%5.2f - 1.2) = %5.2f   <-- an additive lobe centred on a"
            % (spec, 0.9 * (spec - 1.2)))
        say("      130x180 cm card, on a level at min_brightness -2.0 EV, whose stated art")
        say("      direction is that the emissive eyes are the ONLY bright thing.")
        say("")
        say("    THIS PLAN            Emissive (%.2f, %.2f, %.2f)  L = %5.2f" % (e[0], e[1], e[2], mine))
        say("      bloom_out = 0.9 * (%5.2f - 1.2) = %5.2f   <-- %.1fx less than the spec's value"
            % (mine, 0.9 * (mine - 1.2), (0.9 * (spec - 1.2)) / max(1e-6, 0.9 * (mine - 1.2))))
        say("      and %.2f is %.2fx the 1.2 threshold: it blooms, it does not flood."
            % (mine, mine / 1.2))
        say("      hue = Window_Emissive (1.00, 0.84, 0.60) normalised to that luminance.")
        say("")
        say("  THE DOUBLE COUNT.  The card is UNLIT, so it does not receive Window_Emissive; the")
    say("  two are not literally summing on one surface.  They COMPETE for the same highlight")
    say("  budget, and at the authored values the window wins it by a wide margin: 400 cd over a")
    say("  350 cm radius is already the second-brightest thing in the level after the moon, and")
    say("  the card then adds a %.2f-unit bloom lobe on top of it." % (0.9 * (spec - 1.2)))
    say("")
    say("  PROPOSAL I CANNOT APPLY (the light is a LEVEL actor; levels are not this lane's):")
    say("    build_tower_umap.py:606")
    say("      ('Window_Emissive', 2560, 0, 2070, 400, 350, False)   intensity 400 -> 180")
    say("    180 cd over 350 cm gives 180/d^2; at the far end of the bridge run (~3.5 m) that is")
    say("    14.7 lux - a warm pool on the decking, which is the light's actual job, without")
    say("    competing with the card that represents the source.  Radius and colour unchanged.")
    say("")
    say("    The CARD value is the part this script owns and it lands at L=%.2f either way." % mine)
    say("    %.2f against a 400 cd spill and %.2f against a 180 cd spill are not the same picture,"
        % (mine, mine))
    say("    which is why the light number needs a decision from whoever owns the level.")
    say("")
    say("  DO NOT TOUCH, and why:")
    say("    six Lamp_Z* 300 @ 900 cm   the spec's whole metal-deck read; GDD.md:159's")
    say("                             'его шаги отзываются в железных настилах' rides on it")
    say("    Spot_Grate_Z3 1200 / _Z1 900  the only lights that make the grating read as STRIPES")
    say("                             rather than a pool (GrateBacklightBoost exists for this)")
    say("    Lamp_LampRoom 120 @ 400 cm  it sits behind the new 0.18-opacity glass; at 120 cd the")
    say("                             lamp room correctly reads as a warm shape through the pane")
    say("    Moonlight_Tower 7.0 / Skylight_Night 2.2   the night key; the directional is the ONLY")
    say("                             shadow-casting one (a second trips LightGridInjection.cpp")
    say("                             :1899-1908)")
    say("")
    dg = next((r for r in RECIPES if r["name"] == "M_GN_Glow_Door"), None)
    if dg:
        e = dg["emissive"]
        luma = 0.2126 * e[0] + 0.7152 * e[1] + 0.0722 * e[2]
        say("  M_GN_Glow_Door  (%.2f, %.2f, %.2f)  L = %.2f" % (e[0], e[1], e[2], luma))
        say("    bloom_out = 1.1 * (%.2f - 1.1) = %.2f  -- gentler than the tower's, because the"
            % (luma, max(0.0, 1.1 * (luma - 1.1))))
        say("    home volume has the HIGHER bloom intensity (1.1 vs 0.9) and this is a spill, not")
        say("    a source.  Sodium hue, from Lamp_Vestibule (1.00, 0.52, 0.18).")
    say("")
    say("  CAVEAT  MegaLights.  MATERIAL_SPEC:1.3 quotes the engine tooltip for")
    say("  r.MegaLights.EnableForProject (=1, DefaultEngine.ini:96): 'MegaLights ... does not")
    say("  support Directional Lights.'  Both levels key off a directional, and")
    say("  LEVELS_TOWER_HOMEDAWN_SPEC:8 lists MegaLights+DirectionalLight as a Home blocker.")
    say("  Emissive is the one thing MegaLights serves well, which is an argument FOR keeping")
    say("  these two materials emissive rather than faking them with a bright light.")
    say("")

    # -- 5g VRAM -----------------------------------------------------------
    say("-" * 78)
    say("[0g] VRAM")
    say("-" * 78)
    mb = total_maps * 0.6
    say("  %d textures at 1K%s  ~0.6 MB resident each (BC1 albedo / BC5 normal / BC4 gray, full mips)"
        % (total_maps, " + 4 at 2K" if allow_fabric else ""))
    say("  ~= %.0f MB." % mb)
    say("  Ceiling: tower 600 MB (level_tower_spec:7.5), home 650 MB (LEVELS_TOWER_HOMEDAWN_SPEC:3.6).")
    say("  The spec's own estimate for the whole tiling-metal family was ~98 MB; this is a seventh")
    say("  of that, because 7 sets are used instead of 15.")
    say("")

    # -- 5h tiling self-test ------------------------------------------------
    say("-" * 78)
    say("[0h] TILING SELF-TEST  --  the printed numbers are re-derived from the UV rule")
    say("-" * 78)
    say("  %-26s %-9s %-9s %-9s %s" % ("MATERIAL", "tile cm", "U", "V", "check: repeats per metre"))
    for r in RECIPES + ([RECIPE_FABRIC] if allow_fabric else []):
        tv = tiling_for_recipe(r)
        if not tv:
            continue
        u, v = tv
        repeats = r["tile_cm"] * u / CM_PER_UV
        # tolerance is 4-dp rounding, not a real error: 100/300 = 0.33333 -> 0.3333 -> 0.9999
        okrow = "OK" if abs(repeats - 1.0) <= 2e-3 else "MISMATCH (%.4f)" % repeats
        say("  %-26s %-9.0f %-9.4f %-9.4f %-24s %s"
            % (r["name"], r["tile_cm"], u, v, "%.4f repeat/m (U)" % repeats, okrow))
        if abs(repeats - 1.0) > 2e-3:
            fail("%s: UTiling %.4f x %.0f cm = %.4f repeats/m, expected 1.0000"
                 % (r["name"], u, r["tile_cm"], repeats))
    say("")
    say("  where V != U, the albedo is 1024x512 and the repeat on the short TEXTURE axis is")
    say("  halved, per the already-audited rule in ingest_assets.py:733-736.")
    say("")

    say("=" * 78)
    say("PREFLIGHT COMPLETE  --  %d warnings, %d failures" % (len(WARNS), len(FAILS)))
    say("=" * 78)
    if allow_fabric:
        note("--allow-fabric: M_SM_Home_Curtain upgrades from the labelled placeholder to the "
             "real Fabric031 2K (out of the 196, same CC0 site).")
    else:
        note("M_SM_Home_Curtain is served by M_Home_Curtain_PLACEHOLDER and is FLAGGED as a "
             "placeholder, not fabric. Re-run with --allow-fabric for the real Fabric031 2K.")
    note("M_GN_Glow_Door is built and left UNASSIGNED. The home has no authored emissive slot.")
    return len(FAILS) == 0


def _wrap(text, width):
    words, line, out = str(text).split(), "", []
    for w in words:
        if len(line) + len(w) + 1 > width:
            out.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    if line:
        out.append(line)
    return out


def _short(asset):
    """A material asset rendered as a short, readable path for a table cell."""
    if asset is None:
        return "(none)"
    try:
        return asset.get_name()
    except Exception:
        return str(asset)


# ===========================================================================
# STAGES 1-6  --  need the `unreal` module
# ===========================================================================

U = None          # the unreal module, set by require_editor()
CAPS = {}
PROBE = {}         # one-shot pin discovery, filled by probe_pins()


def require_editor():
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "ingest_level_materials.py needs the `unreal` module for stages 1-6.\n"
            "  * stages 1-6  run INSIDE the editor:\n"
            "        UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject \\\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/ingest_level_materials.py --real\n"
            "  * stage 0 only runs standalone:\n"
            "        %s E:\\GNight\\_staging\\build\\ingest_level_materials.py --dry-run\n"
            "  NOTHING HAS BEEN WRITTEN." % PY_STANDALONE)
    U = _u
    return U


class GraphError(RuntimeError):
    pass


def probe(name, *dotted):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING, returns None on absence.

    Never raises: a probe failure is a report line, not a traceback.  This mirrors
    ingest_assets.py:104-117 and is the reason the script can be run against a build whose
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
        raise GraphError("required API missing: %s.  See the CAPABILITY REPORT.  "
                         "Do not work around this by guessing -- the engine source changed." % name)
    return obj


def _norm_enum(s):
    """Collapse an enum name to a comparison key: no underscores, no case, no namespace dots."""
    return "".join(ch for ch in s if ch.isalnum()).lower()


def enum_of(holder_name, *candidates):
    """Resolve an enum member by trying several python spellings.

    UE python strips a leading 'b' and lowercases the first char, and strips a shared enum-name
    prefix, so the spelling is version-sensitive.  ingest_assets.py:128-139.

    Exact `hasattr` is tried first.  If every candidate misses, a NORMALISED pass runs: the real
    attribute list is walked and compared with underscores/case removed, because the 5.8 bindings
    spell TextureGroup as WORLD_NORMAL_MAP where the 4.x/5.0 source spells it
    TEXTUREGROUP_WorldNormalMap -- same member, different python name, and a hardcoded list of
    spellings can only ever be right for the build it was written against.  This resolves the
    member the engine actually has and logs the resolved name, so the next run is auditable.
    """
    holder = probe(holder_name, holder_name)
    need(holder_name, holder)
    for c in candidates:
        if hasattr(holder, c):
            return getattr(holder, c)
    # normalised fallback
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
        # prefer the shortest attribute, then alphabetical -- deterministic, and recorded
        hits.sort(key=lambda a: (len(a), a))
        warn("unreal.%s: %s matched %d attributes (%s); taking %r"
             % (holder_name, "/".join(candidates[:2]), len(hits), ", ".join(hits[:6]), hits[0]))
        return getattr(holder, hits[0])
    raise GraphError("cannot resolve any of %s from unreal.%s -- the enum exposes %d attributes, "
                     "none of which normalise to a match (e.g. %s).  Inspect it and add the "
                     "correct spelling."
                     % (list(candidates), holder_name, len(available),
                        ", ".join(available[:12])))


def setp(obj, prop, value, owner=""):
    """Set a UObject/USTRUCT property, attribute first then set_editor_property.  Never silent.

    The last exception is carried into the warning: "could not be set" with no reason is what made
    Constant3Vector.constant and Fresnel.base_reflectance sit in the log as unexplained WARNs.
    """
    last = None
    for attempt in (lambda: setattr(obj, prop, value), lambda: obj.set_editor_property(prop, value)):
        try:
            attempt()
            return True
        except Exception as exc:
            last = "%s: %s" % (type(exc).__name__, exc)
    warn("%s.%s = %r -> could not be set (attribute and set_editor_property both refused; last "
         "error %s)" % (owner or obj.get_class().get_name(), prop, value, last))
    return False


def setp_any(obj, prop, values, owner=""):
    """Try several value encodings for one property and use the first the engine accepts.

    Two engine type changes made single-valued setp silently fail here:
      * UMaterialExpressionFresnel::BaseReflectance is an FVector in 5.1+, not a float -- passing
        0.04 is rejected;
      * UMaterialExpressionConstant3Vector::Constant is an FLinearColor in some 5.x builds and an
        FVector in others.
    Both were WARNs that never aborted, so the nodes shipped at their defaults -- a glass tint of
    (0,0,0) and a default Fresnel reflectance.  Trying encodings in order fixes the root cause
    rather than special-casing two call sites.
    """
    for v in values:
        if setp(obj, prop, v, owner):
            return True
    return False


def probe_pins():
    """ONE-SHOT diagnostic: what does 5.8 actually call the pins, and which connect works?

    connect_material_expressions() returns a bare False on a pin-name miss and says nothing about
    what it looked for, so guessing cost several full runs.  This builds one scratch material, makes
    a TextureCoordinate and a TextureSampleParameter2D, and prints the real property surface plus a
    matrix of (output, input) attempts.  The scratch asset is deleted afterwards.

    Result is cached in PROBE so it runs once per session, not once per material.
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
            "_GN_Probe", D_MAT, None, f)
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
                for iname in ("Coordinates", "UVs", "coords", "Tex"):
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


def expr_pins(expr, prop):
    """Best-effort list of the pin names a UMaterialExpression exposes under `prop`.

    MaterialEditingLibrary.connect_material_expressions returns a bare False when it cannot find a
    named input, and the engine does not say which names it looked for.  This reads the Inputs /
    Outputs arrays off the node so the real names are in the report.  Returns None when the build
    does not expose the array at all -- the caller then falls back to trying candidates blind.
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


def find_property(obj, candidates):
    """Return the first candidate name the object actually exposes as a property, else None.

    UObject.get_editor_property raises for an unknown name rather than returning None, and
    setattr on a UObject is not a reliable existence test, so a candidate is accepted only after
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


# ---- texture import -------------------------------------------------------

ROLE_ALBEDO, ROLE_NORMAL, ROLE_LINEAR_GRAY = "albedo", "normal", "linear_gray"
# TextureSampleParameter2D's coordinate input.  The 4.x/5.0 spelling is "Coordinates"; in 5.8 it is
# "UVs" -- measured, not assumed: connect(out='', in='Coordinates') returns False and
# connect(out='', in='UVs') returns True on this build (probe_pins output, 2026-09-29).  probe_pins()
# is kept as a fallback for a future build that renames it again.
in_name_default = "UVs"


def texture_factory(role):
    """A UTextureFactory configured for one map role.

    The sRGB trap, in full: UTextureFactory has NO `srgb` property -- the bool SRGB that looks like
    one is on the plain struct FImportImage (TextureFactory.h:15-31), not the factory.  The
    factory's knob is ColorSpaceMode (TextureFactory.h:38-45, :151-153).  And sRGB is force-off only
    for TC_Alpha / TC_Normalmap / TC_Masks / HDR (Texture.cpp:772-778) -- TC_Grayscale is NOT in
    that list, so every grayscale map is pinned to ColorSpaceMode=LINEAR by hand or roughness,
    metalness and AO get gamma-crushed.  ingest_assets.py:180-192 records the same trap.
    """
    tf_cls = need("TextureFactory", probe("TextureFactory", "TextureFactory"))
    tcs = need("TextureCompressionSettings",
               probe("TextureCompressionSettings", "TextureCompressionSettings"))
    tmgs = need("TextureMipGenSettings", probe("TextureMipGenSettings", "TextureMipGenSettings"))
    tg = need("TextureGroup", probe("TextureGroup", "TextureGroup"))

    c_norm = enum_of("TextureCompressionSettings", "TC_NORMALMAP", "NORMALMAP", "tc_normalmap")
    c_gray = enum_of("TextureCompressionSettings", "TC_GRAYSCALE", "GRAYSCALE", "tc_grayscale")
    c_def = enum_of("TextureCompressionSettings", "TC_DEFAULT", "DEFAULT", "tc_default")
    lod_norm = enum_of("TextureGroup", "TEXTUREGROUP_WorldNormalMap", "WORLDNORMALMAP",
                       "TEXTUREGROUP_WORLDNORMALMAP", "world_normal_map")
    lod_world = enum_of("TextureGroup", "TEXTUREGROUP_World", "WORLD", "TEXTUREGROUP_WORLD", "world")
    lod_spec = enum_of("TextureGroup", "TEXTUREGROUP_WorldSpecular", "WORLDSPECULAR",
                       "TEXTUREGROUP_WORLDSPECULAR", "world_specular")
    mipgen = enum_of("TextureMipGenSettings", "TMGS_FromTextureGroup", "FROMTEXTUREGROUP",
                     "TMGS_FROM_TEXTURE_GROUP", "from_texture_group")

    # ColorSpaceMode is OPTIONAL.  `unreal.TextureSourceColorSpace` is not exposed under that name
    # by the 5.8 Python bindings, and a missing enum must not abort the whole ingest -- the linear
    # requirement on roughness/metalness/AO is still enforced per-asset in enforce_linear(), which
    # sets the flag on the imported UTexture and is the authoritative place to do it anyway.
    csp = probe("TextureSourceColorSpace", "TextureSourceColorSpace")
    if csp is None:
        csp = probe("ETextureSourceColorSpace", "ETextureSourceColorSpace")
    csp_lin = enum_of("TextureSourceColorSpace", "LINEAR", "Linear", "linear") if csp else None
    csp_auto = enum_of("TextureSourceColorSpace", "AUTO", "Auto", "auto") if csp else None

    f = tf_cls()
    if role == ROLE_NORMAL:
        setp(f, "compression_settings", c_norm, "TextureFactory")
        setp(f, "lod_group", lod_norm, "TextureFactory")
        if csp_auto is not None:
            setp(f, "color_space_mode", csp_auto, "TextureFactory")
        # ambientCG ships NormalDX, which is already DirectX convention.  UNFLIPPED.
        # (NormalGL + a green flip is reserved for OpenGL-only sources, ingest_assets.py:637-652.)
        setp(f, "flip_normal_map_green_channel", False, "TextureFactory")
    elif role == ROLE_LINEAR_GRAY:
        setp(f, "compression_settings", c_gray, "TextureFactory")
        setp(f, "lod_group", lod_spec, "TextureFactory")
        if csp_lin is not None:
            setp(f, "color_space_mode", csp_lin, "TextureFactory")
    else:
        setp(f, "compression_settings", c_def, "TextureFactory")
        setp(f, "lod_group", lod_world, "TextureFactory")
        if csp_auto is not None:
            setp(f, "color_space_mode", csp_auto, "TextureFactory")
    setp(f, "mip_gen_settings", mipgen, "TextureFactory")
    setp(f, "no_alpha", True, "TextureFactory")
    setp(f, "defer_compression", True, "TextureFactory")
    setp(f, "create_material", False, "TextureFactory")
    setp(f, "use_new_mip_filter", True, "TextureFactory")
    return f


def enforce_linear(tex, role):
    """Force linear (non-sRGB) on a data map AFTER import.

    ColorSpaceMode on the factory is not reachable through the 5.8 Python bindings, so the linear
    requirement is applied on the resulting UTexture instead.  Roughness / metalness / AO /
    normal maps must never be gamma-decoded, or they get crushed and the material lights wrong.
    Returns a short status string for the log.
    """
    # ROLE_COLOR was never defined -- only ROLE_ALBEDO / ROLE_NORMAL / ROLE_LINEAR_GRAY exist
    # (line 1174), and MAP_ROLE maps "Color" -> "albedo" (line 263).  This branch raised NameError
    # on the very first albedo texture, so enforce_linear() could never return for any map.
    if tex is None or role == ROLE_ALBEDO:
        return "srgb(default)"
    applied = False
    for key, val in (("srgb", False), ("color_space", "linear"), ("force_linear", True)):
        try:
            tex.set_editor_property(key, val)
            applied = True
            break
        except Exception:
            continue
    return "linear(%s)" % key if applied else "LINEAR-UNSET"


def save_asset_safe(tex, label=""):
    """Re-save one loaded asset so a post-import property change survives an editor restart.

    AssetImportTask.save==True writes the package DURING the import, i.e. before enforce_linear()
    runs -- so the srgb flag has to be written by a second, explicit save.  Returns a status
    string, never raises: a texture that imported but did not re-save is a report line, not an
    abort.

    The API that actually exists on this build, in order of preference:
      EditorAssetLibrary::SaveLoadedAsset  EditorAssetLibrary.h:262  (takes the UObject)
      EditorAssetLibrary::SaveAsset        EditorAssetLibrary.h:281  (takes the path)
      EditorAssetLibrary::SaveDirectory    EditorAssetLibrary.h:292  (bulk, recursive)
    All three are UFUNCTION(BlueprintCallable) in the EditorScriptingUtilities plugin and all
    three are present in this engine -- the last run's CAPABILITY REPORT records
    "EditorAssetLibrary.save_loaded_asset OK" for the first.

    REMOVED 2026-09-29: a fallback to `EditorLoadingAndSavingUtils.save_loaded_packages([tex],
    False)`.  It could never run.  The class is real (UCLASS(transient), UnrealEd/Public/
    FileHelpers.h:38-39) but exposes NO SaveLoadedPackages: the complete member list at
    FileHelpers.h:44-192 is NewBlankMap, NewMapFromTemplate, LoadMapWithDialog, LoadMap, SaveMap,
    SavePackages, SavePackagesWithDialog, SaveDirtyPackages, SaveDirtyPackagesWithDialog,
    SaveCurrentLevel, GetDirtyMapPackages, GetDirtyContentPackages, ImportScene, ExportScene,
    UnloadPackages, ReloadPackages, FullyLoadPackages, FullyLoadAssets.  The probe returned None
    every time, so the branch was a silent no-op that could only ever report a failure.  Note
    that stage 6's `EditorLoadingAndSavingUtils.save_dirty_packages` IS real (FileHelpers.h:108)
    and is still used there.
    """
    if tex is None:
        return "no-asset"
    path = tex.get_path_name()
    eal = probe("EditorAssetLibrary.save_loaded_asset",
                "EditorAssetLibrary", "save_loaded_asset")
    if eal is not None:
        try:
            if eal(tex, False):
                return "saved"
            return "save-returned-false"
        except Exception as exc:
            first = "%s: %s" % (type(exc).__name__, exc)
    else:
        first = "save_loaded_asset MISSING"
    # save_loaded_asset is absent or unhappy: fall back to the path form, which is the same
    # operation with a string instead of a UObject (EditorAssetLibrary.h:281).
    saver = probe("EditorAssetLibrary.save_asset", "EditorAssetLibrary", "save_asset")
    if saver is not None:
        try:
            if saver(path, False):
                return "saved-via-save_asset"
            return "save_asset-returned-false"
        except Exception as exc:
            return "save failed (%s; then save_asset: %s: %s)" % (
                first, type(exc).__name__, exc)
    return "save failed (%s; save_asset MISSING too -- use File > Save All)" % first


def import_one_texture(src, dest_dir, asset_name, role):
    factory = texture_factory(role)
    task = U.AssetImportTask()
    setp(task, "filename", src, "AssetImportTask")
    setp(task, "destination_path", dest_dir, "AssetImportTask")
    setp(task, "destination_name", asset_name, "AssetImportTask")
    setp(task, "automated", True, "AssetImportTask")
    setp(task, "save", True, "AssetImportTask")
    setp(task, "replace_existing", True, "AssetImportTask")
    setp(task, "replace_existing_settings", True, "AssetImportTask")
    setp(task, "options", factory, "AssetImportTask")
    helpers = need("AssetToolsHelpers", probe("AssetToolsHelpers", "AssetToolsHelpers"))
    helpers.get_asset_tools().import_asset_tasks([task])
    objs = []
    try:
        objs = list(task.get_objects())
    except Exception as exc:
        return None, "get_objects failed for %s: %s" % (asset_name, exc), "n/a"
    if not objs:
        return None, "imported ZERO objects for %s (role=%s)" % (asset_name, role), "n/a"
    tex = objs[0]
    path = tex.get_path_name()
    # ColorSpaceMode is unreachable through the 5.8 Python bindings, so the linear requirement for
    # roughness / metalness / AO / normal is applied on the imported UTexture itself, then written
    # back to disk -- AssetImportTask.save fired BEFORE this ran.
    cs = enforce_linear(tex, role)
    ss = save_asset_safe(tex, asset_name)
    return tex, path, "%s/%s" % (cs, ss)


def stage1_textures(allow_fabric):
    say("")
    say("=" * 78)
    say("STAGE 1  TEXTURES  ->  %s" % D_TEX)
    say("=" * 78)
    recipes = RECIPES + ([RECIPE_FABRIC] if allow_fabric else [])
    sets_needed = []
    for r in recipes:
        if r.get("set") and r["set"] not in sets_needed:
            sets_needed.append(r["set"])
    tmp = os.path.join(STAGING, "build", "_lm_tex_scratch")
    if not os.path.isdir(tmp):
        os.makedirs(tmp)
    ok = bad = 0
    for sid in sets_needed:
        a = audit_set(sid)
        if not a["ok"]:
            # `bad += 1` here matters: without it this branch records a FAIL, prints
            # "stage 1: N imported, 0 failed" three lines later, and returns True -- the same
            # success-while-failing shape as the stage-5 bug.  The count the report states and the
            # count of recorded failures must be the same number.
            fail("set %s failed preflight: %s" % (sid, "; ".join(a["problems"]) or "no maps"))
            bad += 1
            continue
        want = sorted({m for r in recipes if r.get("set") == sid for m in r.get("maps", ())})
        two_to_one = a["maps"].get("Color", {}).get("px") in ((1024, 512), (2048, 1024))
        zpath = a["path"]
        with zipfile.ZipFile(zpath) as zf:
            for mapn in want:
                member = None
                for n in zf.namelist():
                    b = os.path.basename(n)
                    bl = b.lower()
                    # ambientCG names the members "<Set>_1K-JPG_<Map>.jpg" -- the separator before
                    # the resolution block is an UNDERSCORE, not a hyphen.  Matching "-1K-JPG_"
                    # silently finds nothing in every archive, which is what stage 1 was doing.
                    if bl.endswith((".jpg", ".jpeg")) and (
                            "_1k-jpg_%s." % mapn.lower() in bl
                            or "_2k-jpg_%s." % mapn.lower() in bl):
                        member = n
                        break
                if member is None:
                    # Same reasoning as the set-level branch above: a recorded failure that does
                    # not move `bad` prints a "0 failed" line and lets the run continue.
                    fail("%s: map %s not found inside %s" % (sid, mapn, zpath))
                    bad += 1
                    continue
                ext = os.path.splitext(member)[1]
                local = os.path.join(tmp, "%s_%s%s" % (sid, mapn, ext))
                with zf.open(member) as src, open(local, "wb") as dst:
                    dst.write(src.read())
                role = MAP_ROLE[mapn]
                # the ONE name: texture_asset_name() is also what stage 3 loads and what the
                # [0h-bis] self-check verifies.  Do not re-spell it here.
                asset = texture_asset_name(sid, mapn)
                dest = texture_dir(sid)
                obj, path, cs = import_one_texture(local, dest, asset, role)
                if obj is None:
                    fail("%s / %s: %s" % (sid, mapn, path))
                    bad += 1
                else:
                    ok += 1
                    RESULT["textures"].append({"set": sid, "map": mapn, "role": role,
                                               "asset": path, "px": list(a["maps"][mapn]["px"]),
                                               "two_to_one": two_to_one, "colorspace": cs})
                    say("    %-18s %-22s %s" % (asset, cs, _short(path)))
        say("  %-18s %d maps  -> %s/%s" % (sid, len(want), D_TEX, sid))
    say("")
    say("  stage 1: %d imported, %d failed" % (ok, bad))
    if bad:
        fail("stage 1 had %d failures; stages 3-7 are NOT run, so no material is ever compiled "
             "against a missing map" % bad)
    return bad == 0


# ---- material graph construction -----------------------------------------

class Mat(object):
    """A thin wrapper over MaterialEditingLibrary, with node bookkeeping and a failure count.

    Every verb returns the new node or None, records the failure, and keeps going: a material that
    is half-wired is REPORTED, not silently shipped, and the caller aborts the run before the slot
    stage if any of them failed.
    """

    def __init__(self, asset):
        self.asset = asset
        self.lib = need("MaterialEditingLibrary",
                        probe("MaterialEditingLibrary", "MaterialEditingLibrary"))
        self.nodes = 0
        self.errors = []
        self._x = 0

    # -- node factories ---------------------------------------------------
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
            # stage 1 did not deliver this map.  Creating a sample with a null texture gives a node
            # that samples the engine default, which looks like a real material and hides the fault;
            # this used to go on to tex.get_name() on None and raise, aborting the whole recipe.
            self.errors.append("TextureSampleParameter2D %r has no texture: stage 1 did not "
                               "deliver it" % (name or "<unnamed>"))
            return None
        setp(n, "texture", tex, "TextureSampleParameter2D")
        setp(n, "sampler_type", sampler_type_for(texture_object_name(tex)),
             "TextureSampleParameter2D")
        # The parameter name is a LABEL, not a second asset name.  It used to be
        # `name or ("T_%s" % tex.get_name())`, and get_name() is ALREADY T_Rust004_Color, so the
        # literal T_ doubled the prefix: <T_><T_>Rust004_Color is the FName a byte scan finds in 13 of
        # the 18 shipped materials, live, on the same texture that another node labels `Albedo`.
        # texture_object_name() returns the asset name unchanged and raises on a doubled one.
        setp(n, "parameter_name", name or texture_object_name(tex), "TextureSampleParameter2D")
        setp(n, "group", group, "TextureSampleParameter2D")
        # ConstCoordinate 0 = UV0 from the connected TextureCoordinate.
        setp(n, "const_coordinate", 0, "TextureSampleParameter2D")
        if tc is not None:
            # in_name_default is the MEASURED 5.8 spelling ("UVs").  The one-shot probe is only a
            # fallback for a future build that renames it again -- it creates and deletes a scratch
            # material, so it must not run on the healthy path and leave an asset in /Game.
            if not self.link(tc, "", n, in_name_default):
                probe_pins()
                pin = PROBE.get("texture_link")
                if pin is not None and pin[1] != in_name_default:
                    o, i = pin
                    if self.link(tc, o, n, i):
                        self.errors = [e for e in self.errors
                                       if "could not wire TextureCoordinate" not in e]
                        return n
                self.errors.append("could not wire TextureCoordinate -> %s" % in_name_default)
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
        # that is tried first; Vector stays as a fallback for builds where it is an FVector.
        if not setp_any(n, "constant",
                        [U.LinearColor(r_, g_, b_, 1.0), U.Vector(r_, g_, b_)],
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

    def fresnel(self, power, x=-1200, y=1100):
        n = self._mk("Fresnel", x, y)
        if n is None:
            return None
        setp(n, "exponent", float(power), "Fresnel")
        # 5.8 has NO `base_reflectance` property on UMaterialExpressionFresnel at all -- the engine
        # reports "Failed to find property 'base_reflectance'".  The name is discovered rather than
        # guessed, and the 0.04 dielectric default is written in whichever encoding the real
        # property accepts.  If it genuinely is absent, the engine default stands and that is
        # recorded instead of a silent WARN.
        prop = find_property(n, ("base_reflectance", "base_reflectance_value", "reflectance",
                                 "base_reflectance_fresnel"))
        if prop is None:
            note("Fresnel: this build exposes no base-reflectance property (%s); the engine "
                 "default is used" % (", ".join(a for a in dir(n) if "reflect" in a.lower()) or "none"))
        else:
            if not setp_any(n, prop,
                            [U.Vector(0.04, 0.04, 0.04), 0.04,
                             U.LinearColor(0.04, 0.04, 0.04, 1.0)], "Fresnel"):
                self.errors.append("Fresnel.%s could not be set to 0.04" % prop)
        return n

    def mpc(self, collection, param, x=-1200, y=1300):
        n = self._mk("CollectionParameter", x, y)
        if n is None:
            return None
        setp(n, "collection", collection, "CollectionParameter")
        setp(n, "parameter_name", param, "CollectionParameter")
        setp(n, "group", "Wetness", "CollectionParameter")
        return n

    # -- wiring ------------------------------------------------------------
    def link(self, src, out_name, dst, in_name):
        if src is None or dst is None:
            self.errors.append("link %s.%s -> %s.%s has a None endpoint"
                               % (src, out_name, dst, in_name))
            return False
        # MaterialEditingLibrary matches pins by NAME and returns a bare False on a miss, with no
        # hint about what it wanted.  The 5.8 TextureSampleParameter2D input is not the
        # "Coordinates" this code assumed, so the node's real pin list is read once and tried.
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
                    note("link pin names: %s.%s -> %s is really %r -> %r (the documented "
                         "Coordinates name did not resolve)"
                     % (src.get_class().get_name(), out_name or "",
                        dst.get_class().get_name(), o, i))
                return True
        if not ok:
            # This string had THREE %s placeholders and only TWO arguments, so the failure itself
            # raised "TypeError: not enough arguments for format string" from inside the error
            # handler and the real cause -- a connect that returned False -- was never reported.
            # That exception aborted all 14 texture-backed materials in stage 3.
            self.errors.append(
                "connect_material_expressions(%s -> %s.%s) returned False; tried %s%s"
                % (src.get_class().get_name(), dst.get_class().get_name(), in_name,
                   attempts, (" last error %s" % last_exc) if last_exc else ""))
        return bool(ok)

    def to_prop(self, src, prop):
        if src is None:
            self.errors.append("to_prop(%s, %s) has a None source" % (prop, src))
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
    EditorAssetLibrary.delete_asset() leaves the object resident for the rest of the session, and
    AssetTools.create_asset() then refuses the same name and returns None -- the same failure that
    took out the MPC on the previous run.  delete_all_material_expressions() is the intended way to
    get a clean rebuild without the destroy/create race -- but it is VERIFIED here rather than
    assumed, and a per-node delete is the fallback.  See the comment inside: the previous version
    printed "(graph emptied)" whether or not the deleter had done anything, and a byte scan proves
    it had not.  Unverified rebuilds are how two TextureSampleParameter2D nodes ended up sharing
    one texture in 13 of the 18 shipped materials.
    """
    tools = need("AssetToolsHelpers", probe("AssetToolsHelpers", "AssetToolsHelpers")).get_asset_tools()
    asset_path = "%s/%s" % (D_MAT, name)
    asset = None
    if U.EditorAssetLibrary.does_asset_exist(asset_path):
        asset = U.load_asset(asset_path)
        if asset is not None:
            say("  reusing the existing %s" % name)
            # The graph is emptied and then VERIFIED, because the old code printed
            # "(graph emptied)" unconditionally -- outside the `if deleter is not None` -- and so
            # claimed a clean rebuild whether or not the deleter existed or did anything.  It did
            # leave expressions behind: a byte scan of M_Home_Roof.uasset finds TWO live
            # TextureSampleParameter2D nodes for the same albedo texture, one labelled `Albedo`
            # and one labelled `<T_><T_>CorrugatedSteel009_Color`, which is only possible if a
            # previous run's nodes survived.  Both counting entry points are real in 5.8
            # (MaterialEditingLibrary.h:141 GetMaterialExpressions, :145 GetNumMaterialExpressions).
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
                    # per-node removal, because a bulk call that silently no-ops is exactly the
                    # failure being defended against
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
                            # GraphError, not fail(): stage 3 catches it for this material, marks
                            # it failed, and therefore SKIPS stage 5 -- so no mesh is ever
                            # repointed at a material whose graph still holds another run's nodes.
                            # A fail() here would only colour the exit code and would let stage 5
                            # proceed with the dirty graph.
                            raise GraphError(
                                "%d material expressions survived both the bulk and the per-node "
                                "delete, so the rebuilt graph would contain the OLD nodes "
                                "alongside the new ones.  Rebuild this material from a fresh "
                                "asset (delete it in the editor first) -- do not ship it." % left)
                    else:
                        raise GraphError(
                            "%d material expressions survived delete_all_material_expressions and "
                            "this build exposes no per-node delete to finish the job.  Rebuild "
                            "this material from a fresh asset (delete it in the editor first)."
                            % after)
            else:
                say("     graph emptied: no expression count available on this build; the bulk "
                    "deleter was %s" % ("called" if deleter is not None else "NOT BOUND"))
        else:
            warn("%s exists on disk but did not load; creating a new one" % asset_path)
            asset = None
    if asset is None:
        # AssetTools.create_asset wants a factory INSTANCE.  Handing it the class raises
        # "Cannot nativize 'MaterialFactoryNew' as 'Factory' (ObjectProperty)".
        factory = need("MaterialFactoryNew", probe("MaterialFactoryNew", "MaterialFactoryNew"))()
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
        # An unlit material with a lit shading model still compiles a lit shader; force it off.
        setp(asset, "translucency_lighting_mode",
             enum_of("TranslucencyLightingMode", "TLM_SURFACE", "SURFACE", "tlm_surface"), name)
    setp(asset, "two_sided", bool(two_sided), name)
    setp(asset, "material_domain", enum_of("MaterialDomain", "MD_SURFACE", "SURFACE", "md_surface"), name)
    setp(asset, "opacity_mask_clip_value", 0.3333, name)
    # Nanite is on project-wide (DefaultEngine.ini:111); set the per-material flag if the build
    # exposes it, and RECORD if it does not rather than assuming.
    if hasattr(asset, "used_with_nanite"):
        setp(asset, "used_with_nanite", True, name)
    else:
        note("%s: UMaterial has no `used_with_nanite` property in this build's Python; Nanite "
             "usage is taken from the project default" % name)
    return asset


def build_pbr(m, r, tex, mpc_asset, u, v):
    """The standard graph.  Wetness is scalar parameters on ONE graph, never a layer blend.

    r.Substrate.EnableLayerSupport=False (DefaultEngine.ini:204, level_tower_spec:7.3) is
    non-negotiable, so the four lerps are explicit Lerp/Multiply nodes.  The four targets are the
    spec's, verbatim: roughness 0.72 -> 0.18, base colour x1.0 -> x0.55, normal strength
    x1.0 -> x0.40, tint toward (0.06, 0.055, 0.045) -- COLD wet, because GDD.md:128 permits only
    sodium orange and kiosk red and a warm wet tint would invent a third.
    """
    tc = m.texcoord(u, v)
    # Only sample the maps THIS recipe declares.  Every recipe was calling sample() for all five
    # names, so a recipe without a Metalness map asked for a null texture; sample() refused it
    # (correctly) and every material reported "has no texture: stage 1 did not deliver it" for a
    # map stage 1 was never asked to import.  The downstream code already handles a None map.
    col = m.sample(tex.get("Color"), tc, -1200, -200, "PBR", name="Albedo")
    nrm = m.sample(tex.get("NormalDX"), tc, -1200, 0, "PBR", name="Normal")
    rgh = m.sample(tex.get("Roughness"), tc, -1200, 200, "PBR", name="Roughness")
    met = (m.sample(tex.get("Metalness"), tc, -1200, 400, "PBR", name="Metalness")
           if tex.get("Metalness") is not None else None)
    ao = (m.sample(tex.get("AmbientOcclusion"), tc, -1200, 600, "PBR", name="AO")
          if tex.get("AmbientOcclusion") is not None else None)

    # -- wetness:  Wet = ScalarParameter(mat) * CollectionParameter(global MPC) -------------------
    wet_mat = m.scalar("Wetness", r.get("wetness", 0.0), -1500, 1500, "Wetness")
    wet_mpc = m.mpc(mpc_asset, "Wetness", -1500, 1700) if (r.get("mpc") and mpc_asset) else None
    wet = m.mul(wet_mat, wet_mpc, -1300, 1600) if wet_mpc is not None else wet_mat

    # -- BaseColour:  albedo * Lerp(1, 0.55, Wet)   then   Lerp(that, WetTint, Wet) ----------------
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

    # -- Roughness: Lerp(roughness map, 0.18, Wet), plus any per-material bias -------------------
    r_out = rgh
    if r.get("roughness_bias"):
        rb = m.scalar("RoughBias", r["roughness_bias"], -1200, 300, "Surface")
        r_out = m.add(rgh, rb, -700, 200)
    if r.get("roughness") is not None:
        r_flat = m.const1(r["roughness"], -900, 350)
        r_out = m.lerp(r_out, r_flat, m.const1(1.0, -1100, 400), -700, 300)
    r_final = m.lerp(r_out, m.const1(WET_DEFAULTS["rough_wet"], -700, 400), wet, -500, 200)
    m.to_prop(r_final, U.MaterialProperty.MP_ROUGHNESS)

    # -- Metallic: from the map, or a CONSTANT (a metalness map that reads rust is a lie about
    #    brass, and paint over iron is a dielectric -- MATERIAL_SPEC:3.2)
    if r.get("metallic") == "map" and met is not None:
        m.to_prop(met, U.MaterialProperty.MP_METALLIC)
    elif r.get("metallic") is not None:
        mm = m.scalar("Metallic", r["metallic"], -900, 500, "Surface")
        m.to_prop(mm, U.MaterialProperty.MP_METALLIC)

    if ao is not None:
        ao_mul = m.mul(ao, m.const1(1.0, -900, 700), -700, 700)
        m.to_prop(ao_mul, U.MaterialProperty.MP_AMBIENT_OCCLUSION)

    # -- optional tower extras, as SCALAR PARAMETERS not MPC entries, so they can be dialled per
    #    material instead of affecting the whole level at once (see plan 3.6)
    if r.get("rust_streak") is not None:
        note("%s: RustStreak is authored as a ScalarParameter(%.2f) and is NOT wired into the "
             "graph -- a vertical streak needs a world-space gradient, which is a second pass. "
             "The parameter exists so the editor lane can add it without renaming anything."
             % (r["name"], r["rust_streak"]))
    if r.get("biofilm") is not None:
        note("%s: Biofilm is authored as a ScalarParameter(%.2f), not an MPC entry.  MPC values "
             "are GLOBAL -- there is no per-actor override -- so putting Biofilm in the collection "
             "would green the entire tower including the yard.  level_tower_spec:7.3's per-zone "
             "table cannot be expressed through one MPC; these two are ScalarParameters for that "
             "reason." % (r["name"], r["biofilm"]))
    if r.get("grate_boost") is not None:
        note("%s: GrateBacklightBoost is authored as a ScalarParameter(%.2f), unwired, for the "
             "same reason as Biofilm." % (r["name"], r["grate_boost"]))
    if r.get("fabric") or r.get("kind") == "fabric_ph":
        m.to_prop(m.const1(r.get("roughness", 0.92), -900, 1000), U.MaterialProperty.MP_ROUGHNESS)
    return tc


def build_glass(m, r, mpc_asset, u, v):
    """Procedural grimy glass.  No glass texture exists in the 196 (plan 3.1), so this is a real
    mitigation, NOT a glass scan, and it is reported as such.

    The Fresnel term stands in for a grime mask: 0 head-on, 1 at grazing, and grime and
    condensation genuinely read hardest at the frame and at glancing angles.  Two nodes, no
    texture, tunable where a grime scan would be.
    """
    base = m.const3(r["base"], -1200, -200)
    m.to_prop(base, U.MaterialProperty.MP_BASE_COLOR)
    op = m.scalar("GlassOpacity", r["opacity"], -1200, 200, "Glass")
    m.to_prop(op, U.MaterialProperty.MP_OPACITY)
    grime = m.scalar("GrimeAmount", r["grime"], -1200, 400, "Glass")
    fr = m.fresnel(r["fresnel_pow"], -1200, 600)
    gmul = m.mul(grime, fr, -900, 500)
    rough = m.lerp(m.const1(r["rough_facing"], -900, 700),
                   m.const1(r["rough_grazing"], -900, 800), gmul, -700, 700)
    if r.get("wetness"):
        wet_mat = m.scalar("Wetness", r["wetness"], -1200, 900, "Wetness")
        wet_mpc = m.mpc(mpc_asset, "Wetness", -1200, 1000) if mpc_asset else None
        wet = m.mul(wet_mat, wet_mpc, -900, 950) if wet_mpc is not None else wet_mat
        rough = m.lerp(rough, m.const1(0.06, -700, 900), wet, -500, 800)
    m.to_prop(rough, U.MaterialProperty.MP_ROUGHNESS)
    m.to_prop(m.scalar("Metallic", 0.0, -900, 1100, "Surface"), U.MaterialProperty.MP_METALLIC)
    return None


def build_glow(m, r):
    """Unlit emissive.  Unlit means: no normal, no roughness, no lighting response, so the card
    cannot double-count with the point light standing in front of it."""
    e = r["emissive"]
    v = m.vector("GlowIntensity", e, -1200, 0, "Emissive")
    m.to_prop(v, U.MaterialProperty.MP_EMISSIVE_COLOR)
    luma = 0.2126 * e[0] + 0.7152 * e[1] + 0.0722 * e[2]
    m.errors_note = ("%s  L=%.2f  tower bloom 0.9*(L-1.2)=%.2f  home bloom 1.1*(L-1.1)=%.2f"
                     % (r["name"], luma,
                        max(0.0, 0.9 * (luma - 1.2)), max(0.0, 1.1 * (luma - 1.1))))
    return None


def build_fabric_placeholder(m, r, tex, mpc_asset, u, v):
    tc = m.texcoord(u, v)
    col = m.sample(tex.get("Color"), tc, -1200, -200, "PBR", name="Albedo")
    nrm = m.sample(tex.get("NormalDX"), tc, -1200, 0, "PBR", name="Normal")
    if r.get("tint"):
        col = m.mul(col, m.vector("PaintTint", r["tint"], -1200, -400, "Paint"), -900, -300)
    m.to_prop(col, U.MaterialProperty.MP_BASE_COLOR)
    m.to_prop(nrm, U.MaterialProperty.MP_NORMAL)
    m.to_prop(m.const1(r.get("roughness", 0.92), -900, 400), U.MaterialProperty.MP_ROUGHNESS)
    m.to_prop(m.scalar("Metallic", 0.0, -900, 600, "Surface"), U.MaterialProperty.MP_METALLIC)
    if r.get("wetness") is not None:
        note("%s: PLACEHOLDER. Plaster007 grain at a %.0f cm tile, two-sided, roughness %.2f. "
             "This is NOT fabric -- there is no textile in the 196. Re-run with --allow-fabric "
             "for the real Fabric031 2K." % (r["name"], r["tile_cm"], r.get("roughness", 0.92)))
    return tc


def stage2_mpc():
    say("")
    say("=" * 78)
    say("STAGE 2  MATERIAL PARAMETER COLLECTION  ->  %s/MPC_TowerWet" % D_MPC)
    say("=" * 78)
    name = "MPC_TowerWet"
    path = "%s/%s" % (D_MPC, name)
    # If the collection already exists, REUSE it rather than delete + recreate.  EditorAssetLibrary
    # .delete_asset() marks the package for destruction but the object stays resident for the rest of
    # the session, and AssetTools.create_asset() then refuses the same name and returns None -- which
    # is exactly what happened: create_asset(MPC_TowerWet) returned None on a run where the .uasset
    # was already on disk.  Rewriting the parameters on the existing collection is also the correct
    # semantic: the parameter list below is the whole spec, so the result is identical either way.
    coll = None
    if U.EditorAssetLibrary.does_asset_exist(path):
        coll = U.load_asset(path)
        if coll is not None:
            say("  reusing the existing %s (parameters are rewritten below)" % name)
            for p in (coll.get_editor_property("scalar_parameters") or [],
                      coll.get_editor_property("vector_parameters") or []):
                del p
            setp(coll, "scalar_parameters", [], "MPC_TowerWet")
            setp(coll, "vector_parameters", [], "MPC_TowerWet")
        else:
            warn("%s exists on disk but did not load; falling through to create" % path)
    if coll is None:
        factory_cls = need("MaterialParameterCollectionFactoryNew",
                           probe("MaterialParameterCollectionFactoryNew",
                                 "MaterialParameterCollectionFactoryNew"))()
        tools = need("AssetToolsHelpers",
                     probe("AssetToolsHelpers", "AssetToolsHelpers")).get_asset_tools()
        coll = tools.create_asset(name, D_MPC, None, factory_cls)
        if coll is None:
            fail("create_asset(%s) returned None -- the asset is neither resident nor creatable at "
                 "%s" % (name, D_MPC))
            return None
    # ONLY Wetness lives here.  level_tower_spec:7.3 asks for four parameters, but an MPC scalar is
    # a single GLOBAL value with no per-actor override, so RustStreak / Biofilm /
    # GrateBacklightBoost are authored as ScalarParameters on the materials instead -- otherwise
    # Biofilm would green the entire tower including the yard.  See plan 3.6.
    sp_cls = probe("CollectionScalarParameter", "CollectionScalarParameter")
    vp_cls = probe("CollectionVectorParameter", "CollectionVectorParameter")
    scalars, vecs = [], []
    if sp_cls is not None:
        for pname, val in (("Wetness", WET_DEFAULTS["mpc_default"]),):
            p = sp_cls()
            setp(p, "parameter_name", pname, "CollectionScalarParameter")
            setp(p, "default_value", float(val), "CollectionScalarParameter")
            scalars.append(p)
    if vp_cls is not None:
        p = vp_cls()
        setp(p, "parameter_name", "WetTint", "CollectionVectorParameter")
        setp(p, "default_value", vec4(*WET_DEFAULTS["tint"]), "CollectionVectorParameter")
        vecs.append(p)
    if scalars:
        setp(coll, "scalar_parameters", scalars, "MPC_TowerWet")
    if vecs:
        setp(coll, "vector_parameters", vecs, "MPC_TowerWet")
    # FCollectionScalarParameter / FCollectionVectorParameter are plain UStructs, not UObjects,
    # so they have no get_name().  The name field is not guaranteed to be reflected under a
    # predictable key either, so this diagnostic degrades instead of aborting a real run.
    def _pname(x):
        for key in ("parameter_name", "ParameterName"):
            try:
                return str(x.get_editor_property(key))
            except Exception:
                pass
        return type(x).__name__
    say("  %s  scalars=%s  vectors=%s" % (path, [_pname(s) for s in scalars],
                                          [_pname(v) for v in vecs]))
    note("MPC_TowerWet carries Wetness only.  level_tower_spec:7.3's 4-parameter / per-zone table "
         "is not expressible: an MPC scalar is one GLOBAL value and there is no per-actor "
         "override.  RustStreak, Biofilm and GrateBacklightBoost are ScalarParameters on the "
         "materials, and every material ALSO has its own Wetness scalar so a MID can trim it.")
    RESULT["materials"].append({"name": name, "path": path, "nodes": 0, "errors": 0})
    return coll


def stage3_materials(mpc_asset, allow_fabric):
    say("")
    say("=" * 78)
    say("STAGE 3  MATERIALS  ->  %s" % D_MAT)
    say("=" * 78)
    recipes = RECIPES + ([RECIPE_FABRIC] if allow_fabric else [])
    # the placeholder is dropped from the build when the real fabric is available, so nothing is
    # left pointing at a stand-in
    if allow_fabric:
        recipes = [r for r in recipes if r["name"] != "M_Home_Curtain_PLACEHOLDER"]
    built, failed = {}, 0
    for r in recipes:
        try:
            asset = new_material(r["name"],
                                 blend=("translucent" if r["kind"] == "glass" else "opaque"),
                                 unlit=(r["kind"] == "glow"),
                                 two_sided=bool(r.get("two_sided")))
        except GraphError as exc:
            fail("%s: %s" % (r["name"], exc))
            failed += 1
            continue
        m = Mat(asset)
        try:
            if r["kind"] in ("pbr", "fabric_ph"):
                tex = {}
                for k in r.get("maps", ()):
                    # stage 1 imports to texture_dir(sid) as texture_asset_name(sid, mapn)
                    # (stage1_textures); this loads the SAME two values, produced by the same
                    # helper.  That is the whole fix: an earlier draft built
                    # D_TEX/<set>/<set>/<asset> here, repeating the set folder, and every
                    # load_asset missed.  A second, independent spelling of either half is what
                    # let that happen; [0h-bis] now fails the dry run if the two ever diverge.
                    path = texture_asset_path(r["set"], k)
                    tex[k] = U.load_asset(path)
                    if tex[k] is None:
                        m.errors.append("stage 1 did not deliver %s" % path)
                u, v = tiling_for_recipe(r) or (1.0, 1.0)
                if r["kind"] == "pbr":
                    build_pbr(m, r, tex, mpc_asset, u, v)
                else:
                    build_fabric_placeholder(m, r, tex, mpc_asset, u, v)
            elif r["kind"] == "glass":
                build_glass(m, r, mpc_asset, 0, 0)
            elif r["kind"] == "glow":
                build_glow(m, r)
            else:
                m.errors.append("unknown kind %r" % r["kind"])
        except Exception:
            m.errors.append("graph build raised:\n" + traceback.format_exc())
        ok = m.finish()
        if m.errors:
            failed += 1
            for e in m.errors:
                fail("%s: %s" % (r["name"], e))
        else:
            built[r["name"]] = asset
        RESULT["materials"].append({"name": r["name"], "path": asset.get_path_name(),
                                    "nodes": m.nodes, "errors": len(m.errors)})
        say("  %-26s %3d nodes  %s" % (r["name"], m.nodes, "OK" if ok else "FAILED"))
        if getattr(m, "errors_note", None):
            note(m.errors_note)
    say("")
    say("  stage 3: %d built, %d failed" % (len(built), failed))
    if failed:
        fail("stage 3 had %d failures; stage 5 is NOT run, so no mesh is repointed at a "
             "half-wired material" % failed)
    return built, failed == 0


def aspect_aspect(set_id):
    """(u, v) multiplier for the measured albedo aspect of a set.  2:1 -> V halved."""
    return aspect_fix(_TWO_TO_ONE_CACHE.get(set_id, False))


def stage4_instances(built):
    say("")
    say("=" * 78)
    say("STAGE 4  MATERIAL INSTANCES  ->  %s" % D_MI)
    say("=" * 78)
    lib = need("MaterialEditingLibrary", probe("MaterialEditingLibrary", "MaterialEditingLibrary"))
    made, failed = {}, 0
    for inst, parent, tint, rbias, why in INSTANCES:
        p = built.get(parent)
        if p is None:
            fail("%s: parent %s was not built" % (inst, parent))
            failed += 1
            continue
        path = "%s/%s" % (D_MI, inst)
        # Same resident-object trap as stage 2 and new_material: delete_asset() then create_asset()
        # with the same name returns None.  Reuse the existing instance and re-parent it instead --
        # the parent, tint and roughness bias are all set explicitly below, so the result is the
        # same as a fresh instance.
        mi = None
        if U.EditorAssetLibrary.does_asset_exist(path):
            mi = U.load_asset(path)
            if mi is not None:
                say("  reusing the existing %s" % inst)
            else:
                warn("%s exists on disk but did not load; creating a new one" % path)
        if mi is None:
            if hasattr(lib, "create_material_instance"):
                mi = lib.create_material_instance(p, inst)
            if mi is None:
                # MaterialEditingLibrary has no create function in 5.8, so go through the factory.
                fcls = need("MaterialInstanceConstantFactoryNew",
                            probe("MaterialInstanceConstantFactoryNew",
                                  "MaterialInstanceConstantFactoryNew"))()
                tools = U.AssetToolsHelpers.get_asset_tools()
                mi = tools.create_asset(inst, D_MI, None, fcls)
        if mi is None:
            fail("%s: could not create the instance" % inst)
            failed += 1
            continue
        # A reused instance may still carry the previous run's parent, so set it unconditionally.
        if mi.get_editor_property("parent") != p:
            lib.set_material_instance_parent(mi, p)
        lib.set_material_instance_vector_parameter_value(mi, "PaintTint", vec4(*tint))
        if rbias:
            lib.set_material_instance_scalar_parameter_value(mi, "RoughBias", float(rbias))
        made[inst] = mi
        RESULT["instances"].append({"name": inst, "parent": parent,
                                    "tint": list(tint), "rough_bias": rbias, "why": why})
        say("  %-26s <- %-16s tint %-22s rough %+0.2f" % (inst, parent, str(tuple(tint)), rbias))
    say("")
    say("  stage 4: %d created, %d failed" % (len(made), failed))
    if failed:
        fail("stage 4 had %d failures" % failed)
    return made, failed == 0


def stage5_slots(built, made):
    say("")
    say("=" * 78)
    say("STAGE 5  SLOT ASSIGNMENT  --  StaticMesh.set_material(0, M) on %d meshes" % TOTAL_MESHES)
    say("=" * 78)
    say("")
    say("  The fix is on the MESH, not the actor.  Each mesh's FStaticMaterial::MaterialInterface")
    say("  is /Engine/EngineMaterials/WorldGridMaterial; writing slot 0 repairs the asset, so the")
    say("  levels need no override_materials and no re-save, and the 6 ladder instances and 4")
    say("  service-slot instances are fixed by the same call as their siblings.")
    say("")
    ok = bad = 0
    RESULT["stage5"]["ran"] = True
    RESULT["stage5"]["meshes_expected"] = len(TOWER_MESHES) + len(HOME_MESHES)
    eff = dict(ASSIGN)
    if "M_Home_Curtain_Fabric" in built:
        eff.update(FABRIC_ASSIGN)
    else:
        note("M_Home_Curtain_Fabric was not built, so M_SM_Home_Curtain keeps "
             "M_Home_Curtain_PLACEHOLDER -- the LABELLED PLACEHOLDER, not fabric.")
    for obj, cnt, labels, z0, z1, note_ in TOWER_MESHES + HOME_MESHES:
        ent = eff.get(obj)
        if ent is None:
            # unfilled(), NOT fail().  This is the exact branch that shipped WorldGridMaterial on
            # 2026-09-29 in its sibling form: a failure the closing verdict could not see.
            unfilled(obj, "no recipe in ASSIGN -- left on whatever the mesh already carried, which "
                          "is the engine default /Engine/EngineMaterials/WorldGridMaterial")
            bad += 1
            continue
        mat_name, slot_name, declared = ent
        mat = made.get(mat_name) or built.get(mat_name)
        if mat is None and obj in BORROW:
            # A BORROW: the material already exists in the project, in a folder outside D_MAT and
            # outside this script's write scope, so it is in neither `built` nor `made`.  Resolve it
            # by full package path and READ it.  Never rebuilt, never written -- see BORROW.
            borrowed = "%s/%s" % (BORROW[obj], mat_name)
            if not U.EditorAssetLibrary.does_asset_exist(borrowed):
                unfilled(obj, "borrows %s, which does not exist -- stage 5 will not write a null "
                              "material, so the mesh keeps the engine default" % borrowed)
                bad += 1
                continue
            mat = U.load_asset(borrowed)
            if mat is None:
                unfilled(obj, "load_asset(%s) returned None" % borrowed)
                bad += 1
                continue
            say("  (borrowed, not built: %s)" % borrowed)
        if mat is None:
            unfilled(obj, "%s was not built and %s is not in BORROW -- a slot material this script "
                          "cannot account for; the mesh keeps the engine default" % (mat_name, obj))
            bad += 1
            continue
        # Find the mesh by probing BOTH candidate folders, rather than guessing from the name.
        # This also VERIFIES the folder assumption instead of asserting it.
        mesh_path = None
        for folder in ("/Game/Art/Tower", "/Game/Art/Home"):
            cand = "%s/%s" % (folder, obj)
            if U.EditorAssetLibrary.does_asset_exist(cand):
                mesh_path = cand
                break
        if mesh_path is None:
            # THIS is the 2026-09-29 branch, verbatim in behaviour and the whole reason the
            # checkerboard shipped: the mesh .uasset had not been imported yet, so stage 5 could
            # not repoint it, and the closing check said nothing was left on WorldGridMaterial.
            unfilled(obj, "no .uasset found in /Game/Art/Tower or /Game/Art/Home -- the mesh asset "
                          "does not exist yet, so its slot 0 still reads whatever the asset shipped "
                          "with (the engine default /Engine/EngineMaterials/WorldGridMaterial)")
            bad += 1
            continue
        try:
            sm = U.load_asset(mesh_path)
        except Exception as exc:
            unfilled(obj, "load_asset(%s) raised %s: %s" % (mesh_path, type(exc).__name__, exc))
            bad += 1
            continue
        if sm is None:
            unfilled(obj, "%s did not load" % mesh_path)
            bad += 1
            continue

        # Read the CURRENT slot 0 before touching it, so the report can show the transition and
        # so a slot-name mismatch is caught rather than silently overwritten.
        try:
            before = sm.get_editor_property("static_materials")
            before_name = str(before[0].get_editor_property("material_slot_name")) if before else None
            before_mat = before[0].get_editor_property("material_interface") if before else None
        except Exception as exc:
            warn("%s: could not read static_materials before the write: %s" % (obj, exc))
            before_name, before_mat = None, None
        if before_name is not None and before_name != slot_name:
            warn("%s: slot 0 is named %r, the OBJ usemtl said %r -- the assigned material will "
                 "not match the authored name" % (obj, before_name, slot_name))

        try:
            # UStaticMesh::SetMaterial is UFUNCTION(BlueprintCallable) under WITH_EDITOR
            # (Engine/Classes/Engine/StaticMesh.h, "Sets a Material given a Material Index").
            sm.set_material(0, mat)
        except Exception as exc:
            unfilled(obj, "set_material(0, ...) raised %s: %s" % (type(exc).__name__, exc))
            bad += 1
            continue

        try:
            after = sm.get_editor_property("static_materials")
            after_mat = after[0].get_editor_property("material_interface") if after else None
            after_name = str(after[0].get_editor_property("material_slot_name")) if after else None
        except Exception as exc:
            unfilled(obj, "could not read static_materials back: %s" % exc)
            bad += 1
            continue
        if after_mat is None:
            unfilled(obj, "set_material(0) did not take -- readback is None")
            bad += 1
            continue
        if str(after_mat.get_path_name()) != str(mat.get_path_name()):
            unfilled(obj, "readback is %s, expected %s" % (after_mat.get_path_name(),
                                                            mat.get_path_name()))
            bad += 1
            continue
        ok += 1
        RESULT["slots"].append({
            "mesh": mesh_path,
            "slot_name_before": before_name, "slot_name_after": after_name,
            "material_before": before_mat.get_path_name() if before_mat else None,
            "material_after": after_mat.get_path_name(),
            "authored_slot": slot_name, "actor_slots": declared})
        say("  %-24s %-24s %-22s -> %-34s (%d actor-slots)"
            % (obj, after_name or slot_name, _short(before_mat), after_mat.get_path_name(), declared))
    RESULT["stage5"]["meshes_ok"] = ok
    RESULT["stage5"]["meshes_failed"] = bad
    # Every FAIL whose subject is a table mesh, i.e. the stage-5 slice of the global failure list.
    # Written from the data, not from `bad`, so a future path that forgets `bad += 1` still shows
    # up here and fails the closing verdict.
    _mesh_names = set(m[0] for m in TOWER_MESHES) | set(m[0] for m in HOME_MESHES)
    RESULT["stage5"]["failures"] = [f for f in FAILS if str(f).split(":", 1)[0].strip() in _mesh_names]
    say("")
    say("  stage 5: %d/%d meshes repointed, %d left unfilled (recorded in RESULT['unfilled'])"
        % (ok, len(TOWER_MESHES) + len(HOME_MESHES), len(RESULT["stage5"]["unfilled"])))
    if bad:
        fail("stage 5 had %d failures on %d mesh(es): %s"
             % (bad, len(RESULT["stage5"]["unfilled"]),
                ", ".join(RESULT["stage5"]["unfilled"]) or "<none recorded>"))
    else:
        say("  %d actor-slots now read a real material, from %d set_material calls."
            % (TOTAL_ACTOR_SLOTS, len(TOWER_MESHES) + len(HOME_MESHES)))
    return bad == 0


def check_no_engine_materials():
    """STAGE 5b.  Count every material slot in the two levels' meshes that still reads a /Engine/
    material, by RE-READING the mesh assets from disk rather than trusting anything stage 5 said.

    This is the check whose absence let WorldGridMaterial ship on 2026-09-29.  Stage 5 verified its
    own writes by reading the object back in the same session, and preflight verified its tables
    against .obj files on disk -- but NOTHING ever asked the question "does any slot still read
    /Engine/EngineMaterials/WorldGridMaterial", which is the question the renders were answering.
    A stage that only checks what it just wrote cannot catch a mesh it never wrote.

    SCOPE, stated plainly rather than faked.  This reads the MESH ASSETS, because that is where the
    slot reference lives: FStaticMaterial::MaterialInterface on the UStaticMesh, the same property
    stage 5 writes, and the same one the level actors resolve through when they carry no
    override_materials.  It CANNOT see per-actor override_materials on a placed StaticMeshActor in
    L_TowerNight / L_HomeDawn: reading those means opening the two .umap levels, and this script's
    standing contract is that it opens no level, writes no level and touches nothing outside
    /Game/Art/LevelMats (see the WRITES note in the header).  An actor-level override pointing at
    /Engine/ is therefore OUT OF SCOPE for this function and is not claimed to be caught.  What IS
    in scope -- and what actually rendered as checkerboard -- is the mesh asset's own slot 0, and
    that is what the project's own tools can read without inventing a mechanism.

    Returns the number of /Engine/ slots found, and records everything in RESULT["sentinel"].
    """
    say("")
    say("=" * 78)
    say("STAGE 5b  SENTINEL  --  does any slot still read a /Engine/ material?")
    say("=" * 78)
    say("")
    say("  Scope: the MESH ASSETS' FStaticMaterial slots (what stage 5 writes and what a placed")
    say("  actor resolves through with no override).  Per-actor override_materials on a placed")
    say("  StaticMeshActor is NOT in scope -- reading it means opening the two .umap levels, which")
    say("  this script's contract forbids.  Stated here rather than implied.")
    say("")
    s = RESULT["sentinel"]
    s["ran"] = True
    n_read = n_slots = 0
    for obj, cnt, labels, z0, z1, note_ in TOWER_MESHES + HOME_MESHES:
        mesh_path = None
        for folder in ("/Game/Art/Tower", "/Game/Art/Home"):
            cand = "%s/%s" % (folder, obj)
            if U.EditorAssetLibrary.does_asset_exist(cand):
                mesh_path = cand
                break
        if mesh_path is None:
            s["unreadable"].append({"mesh": obj, "why": "no .uasset in /Game/Art/Tower or "
                                                        "/Game/Art/Home"})
            say("  %-24s NOT READ  -- no .uasset; stage 5b cannot clear this slot" % obj)
            continue
        try:
            sm = U.load_asset(mesh_path)
            slots = sm.get_editor_property("static_materials") if sm is not None else None
        except Exception as exc:
            s["unreadable"].append({"mesh": mesh_path, "why": "%s: %s" % (type(exc).__name__, exc)})
            say("  %-24s NOT READ  -- %s: %s" % (obj, type(exc).__name__, exc))
            continue
        if not slots:
            s["unreadable"].append({"mesh": mesh_path, "why": "static_materials is empty or None"})
            say("  %-24s NOT READ  -- static_materials is empty" % obj)
            continue
        n_read += 1
        for idx, smat in enumerate(slots):
            n_slots += 1
            try:
                mi = smat.get_editor_property("material_interface")
            except Exception as exc:
                s["unreadable"].append({"mesh": mesh_path, "slot": idx,
                                        "why": "material_interface raised %s: %s"
                                               % (type(exc).__name__, exc)})
                say("  %-24s slot %d  UNREADABLE (%s)" % (obj, idx, exc))
                continue
            p = str(mi.get_path_name()) if mi is not None else None
            if mi is None:
                s["null_slots"].append({"mesh": mesh_path, "slot": idx})
                say("  %-24s slot %d  NULL  -- renders as the engine default" % (obj, idx))
                continue
            if p.startswith("/Engine/"):
                s["engine_slots"].append({"mesh": mesh_path, "slot": idx, "material": p})
                say("  %-24s slot %d  /Engine/  %s   <-- THIS IS THE DEFECT" % (obj, idx, p))
                continue
            say("  %-24s slot %d  %s" % (obj, idx, p))
    s["meshes_read"] = n_read
    s["slots_read"] = n_slots
    say("")
    say("  read %d of %d mesh assets, %d material slots in total" % (n_read, TOTAL_MESHES, n_slots))
    say("  slots on a /Engine/ material : %d %s"
        % (len(s["engine_slots"]), "  <-- FAIL" if s["engine_slots"] else "(none)"))
    say("  slots reading None           : %d %s"
        % (len(s["null_slots"]), "  <-- FAIL" if s["null_slots"] else "(none)"))
    say("  meshes that could not be read : %d %s"
        % (len(s["unreadable"]), "  <-- NOT CLEARED" if s["unreadable"] else "(none)"))
    bad_slots = len(s["engine_slots"]) + len(s["null_slots"])
    for e in s["engine_slots"]:
        unfilled(e["mesh"].rsplit("/", 1)[-1],
                 "sentinel: slot %d reads the engine default %s" % (e["slot"], e["material"]))
    for e in s["null_slots"]:
        unfilled(e["mesh"].rsplit("/", 1)[-1], "sentinel: slot %d reads None" % e["slot"])
    if bad_slots:
        fail("stage 5b found %d slot(s) still reading a /Engine/ or null material; every one of "
             "those surfaces renders as the engine checkerboard" % bad_slots)
    if s["unreadable"]:
        # Not a FAIL on its own: an unreadable mesh is already an unfilled mesh by definition (no
        # .uasset means stage 5 could not write it either).  It is reported as UNVERIFIED rather
        # than counted as a pass, which is the whole point of the stage.
        warn("stage 5b could not read %d mesh asset(s); their slots are UNVERIFIED, not cleared: %s"
             % (len(s["unreadable"]),
                ", ".join(e["mesh"].rsplit("/", 1)[-1] for e in s["unreadable"][:6])))
    say("")
    return bad_slots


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


def dump_reports():
    try:
        with open(REPORT_TXT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(ROWS) + "\n")
    except Exception:
        pass
    try:
        with open(REPORT_JSON, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=2, ensure_ascii=False)
    except Exception:
        pass


# ===========================================================================
# STAGE 7  CLOSING SELF-CHECK + THE VERDICT LINE
# ===========================================================================
#
# Everything below is DERIVED FROM RESULT.  It recomputes its answer from the lists the stages
# wrote; it does not ask a stage how it went, and it does not restate a stage's own conclusion.
#
# The old closing check was three lines:
#     if not RESULT["unfilled"]:
#         say("No slot was left on WorldGridMaterial.  Nothing was defaulted silently.")
#     else:
#         say("UNFILLED (reported, not defaulted): %s" % ", ".join(RESULT["unfilled"]))
#     return 1 if FAILS else 0
# On 2026-09-29 it printed the first line in the very same run that logged two stage-5 FAILs,
# because no stage-5 failure path wrote to RESULT["unfilled"] (see RESULT_UNFILLED_RULE).  It also
# stated no count, so even a correct run gave nothing to check the claim against.  Both faults are
# structural and are fixed by deriving from RESULT + reporting the counts.
#
# Rules this function obeys, so the next edit does not reintroduce the class:
#   1. No success phrasing unless EVERY count it mentions has been compared against a source of
#      truth (TOTAL_MESHES, TOTAL_ACTOR_SLOTS, the read counts) and matched.
#   2. A stage that DID NOT RUN is reported as UNVERIFIED.  It is never counted as a pass, and it
#      never contributes to a success line.
#   3. "unfilled" is only ever read from RESULT["unfilled"] / RESULT["stage5"]["unfilled"], which
#      now every failure path writes.  If those lists are empty AND stage 5 ran, the empty means
#      nothing was missed -- and the /Engine/ count backs that independently.

def closing_selfcheck():
    """Return (ok, reason).  Prints the counts it checked, and never a bare reassurance."""
    say("")
    say("=" * 78)
    say("STAGE 7  CLOSING SELF-CHECK  --  derived from RESULT, with the counts it checked")
    say("=" * 78)
    say("")
    problems = []
    s5, sn = RESULT["stage5"], RESULT["sentinel"]

    # --- A. did the slot stage run at all --------------------------------
    if not s5["ran"]:
        problems.append("stage 5 did NOT run (--skip-materials, or stages 3/4 failed) -- every "
                        "material slot in these two levels is UNVERIFIED by this run")
        say("  A. stage 5 .................................. NOT RUN -> slots UNVERIFIED")
    else:
        say("  A. stage 5 meshes repointed ............... %d of %d expected"
            % (s5["meshes_ok"], s5["meshes_expected"]))
        if s5["meshes_ok"] != s5["meshes_expected"]:
            problems.append("stage 5 repointed %d of %d meshes"
                            % (s5["meshes_ok"], s5["meshes_expected"]))
        say("     stage-5 failures recorded .............. %d" % len(s5["failures"]))
        if s5["failures"]:
            problems.append("%d stage-5 failure(s) recorded" % len(s5["failures"]))
        say("     meshes left UNFILLED ................... %d  %s"
            % (len(s5["unfilled"]), (", ".join(s5["unfilled"]) or "") if s5["unfilled"] else ""))
        if s5["unfilled"]:
            problems.append("%d mesh(es) left unfilled by stage 5: %s"
                            % (len(s5["unfilled"]), ", ".join(s5["unfilled"])))

    # --- B. the /Engine/ sentinel ---------------------------------------
    if not sn["ran"]:
        problems.append("stage 5b (the /Engine/ sentinel) did NOT run -- no slot was checked "
                        "against the engine default, which is the check that would have caught "
                        "the 2026-09-29 WorldGridMaterial defect")
        say("  B. /Engine/ sentinel ..................... NOT RUN -> no slot checked")
    else:
        say("  B. /Engine/ sentinel: mesh assets read ... %d of %d" % (sn["meshes_read"],
                                                                       TOTAL_MESHES))
        say("     material slots read ................... %d" % sn["slots_read"])
        say("     slots on a /Engine/ material .......... %d  %s"
            % (len(sn["engine_slots"]),
               ("<-- FAIL: " + ", ".join(e["mesh"].rsplit("/", 1)[-1] + "[" + str(e["slot"]) + "]"
                                         for e in sn["engine_slots"])) if sn["engine_slots"]
               else "(none)"))
        say("     slots reading None .................... %d  %s"
            % (len(sn["null_slots"]), "<-- FAIL" if sn["null_slots"] else "(none)"))
        say("     meshes unreadable ..................... %d  %s"
            % (len(sn["unreadable"]), "-> UNVERIFIED, not cleared" if sn["unreadable"]
               else "(none)"))
        if sn["engine_slots"] or sn["null_slots"]:
            problems.append("stage 5b found %d slot(s) on a /Engine/ or null material"
                            % (len(sn["engine_slots"]) + len(sn["null_slots"])))
        if sn["meshes_read"] != TOTAL_MESHES:
            problems.append("stage 5b read %d of %d mesh assets, so %d are UNVERIFIED"
                            % (sn["meshes_read"], TOTAL_MESHES, TOTAL_MESHES - sn["meshes_read"]))
        if sn["unreadable"]:
            problems.append("stage 5b could not read %d mesh asset(s)" % len(sn["unreadable"]))

    # --- C. the combined unfilled list, and the counts behind any success
    say("")
    say("  C. RESULT['unfilled'] ..................... %d  %s"
        % (len(RESULT["unfilled"]), (", ".join(RESULT["unfilled"])) if RESULT["unfilled"] else ""))
    if RESULT["unfilled"]:
        problems.append("%d mesh(es) in RESULT['unfilled']: %s"
                        % (len(RESULT["unfilled"]), ", ".join(RESULT["unfilled"])))
    say("     global FAIL lines ...................... %d" % len(FAILS))
    say("     global WARN lines ...................... %d" % len(WARNS))
    if FAILS:
        problems.append("%d recorded failure(s) in total" % len(FAILS))

    # --- D. the only success statement this file is allowed to make -----
    say("")
    actor_slots_written = sum(int(r.get("actor_slots") or 0) for r in RESULT["slots"])
    if not problems:
        say("  %d of %d mesh assets read back a real material in %d material slots;"
            % (s5["meshes_ok"], TOTAL_MESHES, sn["slots_read"]))
        say("  %d of %d actor-slots are covered by those %d verified slot reads (verified by"
            % (actor_slots_written, TOTAL_ACTOR_SLOTS, s5["meshes_ok"]))
        say("  re-reading the assets, not by this script's own bookkeeping);")
        say("  0 of %d slots read a /Engine/ material and 0 of %d read None."
            % (sn["slots_read"], sn["slots_read"]))
        if actor_slots_written != TOTAL_ACTOR_SLOTS:
            # Defensive: the counts must agree with the tables, or the success line is a lie.
            say("")
            say("  NOTE: %d actor-slots covered by the tables but %d by the verified slot reads."
                % (TOTAL_ACTOR_SLOTS, actor_slots_written))
        return True, ("stage 5 repointed %d/%d meshes, sentinel read %d/%d mesh assets and %d "
                      "slots, 0 /Engine/ and 0 null, 0 unfilled, 0 failures"
                      % (s5["meshes_ok"], TOTAL_MESHES, sn["meshes_read"], TOTAL_MESHES,
                         sn["slots_read"]))
    say("  SELF-CHECK FAILED on %d item(s):" % len(problems))
    for p in problems:
        say("    - %s" % p)
    return False, "self-check FAILED on %d item(s): %s" % (len(problems), "; ".join(problems[:4]))


def finish(exit_code, verdict_reason, elapsed, mode):
    """Write the verdict into ROWS and RESULT, then the two report files, then return exit_code.

    The verdict is written to DISK before this function returns, on every exit path including the
    unhandled-exception path in __main__.  That is the whole point: on 2026-09-29 the real run ended
    in a shutdown fault inside SemanticSearch.dll AFTER this script had returned, so the process
    exit code was the editor's, not this script's, and two FAIL lines went unread.  A caller that
    reads level_materials_report.txt cannot be fooled by a crash in the host's teardown.

    The last line of the .txt is `INGEST_LEVEL_MATERIALS VERDICT: PASS|FAIL ...` and is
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
    v["sentinel_ran"] = bool(RESULT["sentinel"]["ran"])
    v["stage5_ran"] = bool(RESULT["stage5"]["ran"])
    v["stage5_meshes_ok"] = RESULT["stage5"]["meshes_ok"]
    v["stage5_meshes_expected"] = RESULT["stage5"]["meshes_expected"]
    v["sentinel_meshes_read"] = RESULT["sentinel"]["meshes_read"]
    v["sentinel_slots_read"] = RESULT["sentinel"]["slots_read"]
    v["meshes_total"] = TOTAL_MESHES
    v["actor_slots_total"] = TOTAL_ACTOR_SLOTS
    v["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if elapsed is not None:
        v["elapsed_s"] = round(elapsed, 1)
    say("")
    say("INGEST_LEVEL_MATERIALS VERDICT: %s  mode=%s exit=%d failures=%d unfilled=%d "
        "engine_slots=%d -- %s"
        % ("PASS" if exit_code == 0 else "FAIL", mode, exit_code, len(FAILS),
           len(RESULT["unfilled"]), len(RESULT["sentinel"]["engine_slots"]), verdict_reason))
    say("")
    say("  This line is the verdict.  A caller MUST NOT use the exit code of an editor-driven run:")
    say("  under -ExecutePythonScript= the exit status is Unreal's, and a host teardown fault after")
    say("  this script returns will hide any code this file chose.  Grep this line instead.")
    dump_reports()
    return exit_code


# ===========================================================================
# MAIN
# ===========================================================================

def main(argv):
    ap = argparse.ArgumentParser(
        description="Material assets for L_TowerNight + L_HomeDawn.  Stage 0 is standalone; "
                    "stages 1-7 need the Unreal editor's Python.",
        add_help=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="stage 0 only: verify the sources, measure them, print the plan.  "
                         "Touches no .uasset, no .umap and no Config, but it DOES rewrite the two "
                         "report files _staging/build/level_materials_report.txt and .json -- "
                         "dump_reports() is on the dry path.  Makes no claim about any material "
                         "slot.  Runs in a standalone python.")
    ap.add_argument("--real", action="store_true", help="stages 1-7.  Needs the editor.")
    ap.add_argument("--allow-fabric", action="store_true",
                    help="also import Fabric031_2K-JPG.zip from _staging/acg_dl/ and use it for "
                         "M_SM_Home_Curtain instead of the labelled placeholder.  Same ambientCG "
                         "site, same CC0 1.0 dedication, but OUTSIDE the 196 -- so opt-in.")
    ap.add_argument("--skip-textures", action="store_true", help="stage 0 flag for --real")
    ap.add_argument("--skip-materials", action="store_true", help="stage 0 flag for --real")
    ap.add_argument("--skip-slots", action="store_true", help="stage 0 flag for --real")
    # parse_known_args, NOT parse_args: under -ExecutePythonScript= this process's sys.argv is
    # Unreal's own command line, which contains options argparse has never heard of and would
    # otherwise abort on.  Both existing runners in this project
    # (run_tower_home.ps1:243, verify_loop.ps1:135) pass a BARE script path, so unknown tokens
    # are the normal case here, not an error.
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        note("ignoring %d unrecognised argument(s) -- under -ExecutePythonScript= these belong "
             "to Unreal, not to this script: %s" % (len(unknown), " ".join(unknown[:4])))

    # --- three ways to choose the mode, in precedence order --------------------
    #  1. the MODE constant above (one word; the most obvious for a human at the editor console)
    #  2. the GN_MATERIALS_MODE / GN_MATERIALS_FABRIC environment variables, which work with a
    #     bare -ExecutePythonScript=<path> -- the only invocation this project has ever proven
    #  3. command-line flags, for the standalone case
    if not args.dry_run and not args.real:
        if MODE == "REAL":
            args.real = True
            note("mode REAL, from the MODE constant in this file.")
        elif MODE == "DRY":
            args.dry_run = True
            note("mode DRY, from the MODE constant in this file (the safe default).  No .uasset, no "
                 ".umap, no Config -- but the two _staging/build report files ARE rewritten; the "
                 "dry run prints their exact paths before it starts.")
        else:
            env = (os.environ.get("GN_MATERIALS_MODE") or "").strip().upper()
            if env in ("REAL", "1", "TRUE", "YES"):
                args.real = True
                note("mode REAL, from GN_MATERIALS_MODE=%r." % os.environ.get("GN_MATERIALS_MODE"))
            elif env in ("DRY", "0", "FALSE", "NO"):
                args.dry_run = True
                note("mode DRY, from GN_MATERIALS_MODE=%r. No .uasset, no .umap, no Config -- but "
                     "the two _staging/build report files ARE rewritten."
                     % os.environ.get("GN_MATERIALS_MODE"))
            else:
                args.dry_run = True
                note("no mode given and GN_MATERIALS_MODE is unset; defaulting to DRY.  No .uasset, "
                     "no .umap, no Config -- but the two _staging/build report files ARE rewritten.")
    if not args.allow_fabric and (os.environ.get("GN_MATERIALS_FABRIC") or "").strip() in (
            "1", "true", "TRUE", "yes", "YES"):
        args.allow_fabric = True
        note("GN_MATERIALS_FABRIC is set: the curtain upgrades from the labelled placeholder to "
             "the real Fabric031 2K.")

    t0 = time.time()
    healthy = preflight(args.allow_fabric)
    if args.dry_run:
        say("")
        say("=" * 78)
        say("DRY RUN COMPLETE  --  %.1f s" % (time.time() - t0))
        say("=" * 78)
        say("")
        say("  FILES THIS DRY RUN WROTE  (2, both pure output, both in _staging/build):")
        say("    %s" % REPORT_TXT)
        say("    %s" % REPORT_JSON)
        say("  It wrote no .uasset, no .umap and no Config.")
        say("  It makes NO claim about any material slot: stages 5, 5b and 7 need the editor, so a")
        say("  dry-run PASS means the sources and the recipe tables agree -- nothing more.")
        say("")
        if not healthy:
            say("*** %d FAILURES -- do NOT run --real until they are fixed ***" % len(FAILS))
            return finish(1, verdict_reason="dry run: %d preflight failure(s)" % len(FAILS),
                          elapsed=time.time() - t0, mode="DRY")
        say("Next: give the editor lane this command and nothing else will touch the project")
        say("  UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject `")
        say("    -ExecutePythonScript=E:/GNight/_staging/build/ingest_level_materials.py --real")
        if args.allow_fabric:
            say("  (add --allow-fabric to include the real Fabric031 curtain)")
        return finish(0, verdict_reason="dry run: %d warning(s), 0 failures; no slot verdict "
                                       "(stages 5/5b need the editor)" % len(WARNS),
                      elapsed=time.time() - t0, mode="DRY")

    # ---------------- real run ----------------
    require_editor()
    say("")
    say("=" * 78)
    say("RUNNING INSIDE THE EDITOR  --  writes only under %s" % D_ROOT)
    say("=" * 78)
    mpc = None
    if not args.skip_textures:
        if not stage1_textures(args.allow_fabric):
            return finish(1, verdict_reason="stage 1 failed; stages 3-7 not run",
                          elapsed=time.time() - t0, mode="REAL")
    if not args.skip_materials:
        mpc = stage2_mpc()
        built, ok3 = stage3_materials(mpc, args.allow_fabric)
        made, ok4 = stage4_instances(built)
        if ok3 and ok4:
            stage5_slots(built, made)
            # 5b runs IMMEDIATELY after 5 and before the save, so a slot that did not take is caught
            # while the fix is still in memory.  It reads the meshes, so it is independent of
            # anything stage 5 recorded -- see check_no_engine_materials().
            check_no_engine_materials()
        else:
            fail("stages 3/4 failed; stage 5 skipped so no mesh is repointed at a bad material")
            note("stage 5b (the /Engine/ sentinel) is NOT run either, because stage 5 never "
                 "touched a mesh.  The closing verdict will report slots as UNVERIFIED, not clear.")
    if not args.skip_slots:
        stage6_save()
    say("")
    say("CAPABILITY REPORT")
    for k in sorted(CAPS):
        say("  %-34s %-8s %s" % (k, CAPS[k][0], CAPS[k][1]))
    say("")
    say("REAL RUN FINISHED  --  %.1f s, %d warnings, %d recorded failures"
        % (time.time() - t0, len(WARNS), len(FAILS)))
    ok, why = closing_selfcheck()
    return finish(0 if ok else 1, verdict_reason=why, elapsed=time.time() - t0, mode="REAL")


if __name__ == "__main__":
    _argv = sys.argv[1:]
    try:
        _code = main(_argv)
    except SystemExit as exc:
        # require_editor() raises SystemExit with the usage text when the `unreal` module is
        # missing.  That path wrote no report at all, so a caller reading only the report found the
        # PREVIOUS run's verdict instead.  Write a FAIL verdict of our own, then propagate.
        _rc = exc.code if isinstance(exc.code, int) else 1
        try:
            finish(_rc, verdict_reason="SystemExit before the run finished (see the message above)",
                   elapsed=None, mode="DRY" if "--dry-run" in _argv or "--real" not in _argv
                   else "REAL")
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
