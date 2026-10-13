# -*- coding: utf-8 -*-
"""
ingest_gap_props.py -- import the 19 authored park props into the project's library,
and REPORT the 7 lamps that are buried inside the park masonry.

=============================================================================
LANE W5-4 REWRITE, 2026-10-04.  WHAT THE RUNBOOK ALREADY GOT RIGHT, WHAT IT
GOT WRONG, AND WHAT THIS FILE NOW DOES
=============================================================================

WHAT THE RUNBOOK ALREADY COVERED -- NOT REDONE HERE
  Research/park_import_runbook_2026-10-04.md
    §1.2  get_bounds() is keyed on the ASSET PATH and goes stale across a
          delete-and-reimport; the script's remedy is task.imported_object_paths
          / task.result (:219-227), NOT a fresh import name.  Still correct.
    §3    all 19 rows in measurements.json are unit=CENTIMETRES with numeric
          sx/sy/sz, so the :258 division cannot raise and no row is refused.
          Re-checked here by the dry run, on every run, not inherited.
    §4.1  .fbx/.obj only; UFbxFactory via FbxImportUI.  Unchanged.
    §4.2  the OBJ->UE axis map (x,y,z)->(x,-y,z) lives in gen_park_props.py:9-10,
          NOT in the importer.  Unchanged, and restated here so nobody greps
          this file for it again.
    §4.3  one usemtl group per file (measured, all ten comply); the mitigation
          stays combine_meshes=True.  Unchanged.
    §4.5  verify() compares against measurements.json rather than the .obj bytes.
          Still true, and the dry run now says so IN THE OUTPUT.

THE RUNBOOK'S REASON FOR THE BLOCKER IS WRONG.  The BLOCKER IS RIGHT.
  The blocker stands: /Game/Art/Park/Foliage does not exist
  (Test-Path E:\\GNight\\Content\\Art\\Park\\Foliage -> False), and
  ingest_gap_props.py:83-85 called it a MANUAL CONTENT-BROWSER STEP.
  ⛔ BUT THE JUSTIFICATION IS FALSE AND IS RETRACTED HERE.
  "NO MKDIR / SAVE PYTHON API.  There is no create-directory call in
  EditorAssetLibrary" -- the official UE 5.8 Python API reference documents it:
      unreal.EditorAssetLibrary.make_directory(directory_path) -> bool
        "Create the directory on disk and in the Content Browser.
         Parameters: directory_path (str) -- Long Path Name of the directory.
         Returns: True if the operation succeeds."
      unreal.EditorAssetLibrary.does_directory_exist(directory_path) -> bool
  Fetched 2026-10-04 from
  dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/EditorAssetLibrary
  ⛔ EditorAssetLibrary is PLUGIN-GATED, so the API may be absent on a given
  launch.  ensure_destination() therefore tries the API FIRST, falls back to
  os.makedirs on the real Content/ directory, and then asserts the result with
  TWO INDEPENDENT INSTRUMENTS (does_directory_exist AND os.path.isdir on disk).
  It never reports success from a return value it did not read back.

=============================================================================
THE SIX TRAPS THIS FILE IS BUILT AROUND
=============================================================================

1. THE STALE-READ TRAP.  get_bounds() is keyed on the asset PATH and goes stale
   across a delete-and-reimport.  So the import verdict is read from
   task.imported_object_paths / task.result, which the IMPORTER fills in, and
   get_bounds() is only corroboration.  Any asset that already existed is
   flagged RE-IMPORTED and its bounds number is marked UNTRUSTED.
   ⛔ CORRECTION CARRIED IN: the old report line said "the bounds above came
   from task.imported_object_paths and are trustworthy".  That sentence is
   FALSE about verify()'s numbers, which read get_editor_property("bounds") on
   the loaded asset -- the path-keyed channel.  It is now printed as the truth
   it is: the IMPORT verdict is trustworthy, the BOUNDS number is corroboration.

2. THE SCALE TRAP.  1 UE unit = 1 cm, always.  These 19 OBJs are
   CENTIMETRE-authored, so import_uniform_scale MUST stay 1.0 and every actor
   scale MUST be 1.0.  The park's four landmarks are METRE-authored and sit at
   actor scale 100 (SM_Ground_Park_Geo, SM_ParkWall, SM_Gazebo, SM_Carousel).
   ⛔ NEVER "fix" scale by reading bounds and dividing.  That mistake is
   documented at Research/ground_checkerboard_root_cause.md:9-12, where ground
   read as 120 was treated as 120 m and collapsed to 1.2 m.
   ⛔ MESH BOUNDS DO NOT CHECK SCALE.  A bounds ratio of ~1.0 against the .obj
   is the ONLY automated check available here, and it cannot see a wrong ACTOR
   scale.  So this file also prints, per prop, the intended actor scale and the
   expected real-world height in cm, for a reviewer to check BY EYE beside the
   164 cm player capsule or the 9 m factory wall.

3. THE IDENTITY-TRANSFORM TRAP.  set_actor_transform treats OMITTED fields as
   IDENTITY, not as "no change": a scale-only call silently zeroed 27 factory
   actors.  Every placement below sets location, rotation and scale SEPARATELY,
   each with a complete value -- the pattern already proven in this project at
   art_pass_park_v2.py:1737-1739 -- and then READS ALL THREE BACK and asserts.
   ⛔ AND MEASURED ON THIS BUILD: unreal.Transform(...) CONSTRUCTION FAILS.
   _staging/transform_api_probe.json records every kwarg form failing, with
   "Cannot nativize 'Quat' as 'Rotation' (StructProperty)" and "call() 'scale3d'
   is an invalid keyword argument".  So this file never builds a Transform.  It
   uses the three-setter pattern that ran 200+ times in art_pass_park_v2.py.

4. find_actors(name=...) FILTERS LABEL, NOT ACTOR NAME.  It reported
   "PlayerStart count 0" for a level that has two.  ⛔ It is used NOWHERE in
   this file.  census_level() enumerates EVERY actor with
   EditorActorSubsystem.get_all_level_actors() and records name, label, class,
   location, rotation, scale and mesh for each, and every count printed below is
   a filter over that full census.  ⛔ AND THE LABELS THEMSELVES DISAGREE ACROSS
   DUMPS for these actors -- AAA_Lamp_05 (dedup json, 30.09), StaticMeshActor_111
   (census, 10-01), ParkLamp_N0 (per the 10-04 lamp report).  So the buried-lamp
   table is keyed on the ACTOR NAME, and the label is printed beside it marked
   UNRELIABLE.

5. NEVER REPORT A ZERO WITHOUT PROVING THE INSTRUMENT.  A count of 0 that came
   from an exception is not a result -- it is the shape of a crash.  Every
   count this file prints is preceded by a control on the SAME instrument:
   prove_asset_instrument()     known-positive SM_ParkWall, known-negative GenuineControl_NotPresent
   prove_directory_instrument() known-positive /Game/Art/Park, known-negative /Game/Art/Park/__GN_NegControl
   prove_census_instrument()    the census must be non-empty AND contain SM_Ground_Park_Geo
   If a control fails, the zeros it would have licensed are printed as
   INADMISSIBLE, not as zero.

6. A DRY RUN THAT WRITES IS NOT A DRY RUN.  This project's own retraction:
   ingest_level_materials.py:12-13 records that its --dry-run wrote two report
   files because dump_reports() sat on the dry path.  Here MODE="DRY" is the
   DEFAULT, it imports nothing, creates nothing, saves nothing and touches no
   file on disk -- including its own report.  The dry run prints the exact file
   list the LIVE run WILL write, before anything happens, and _write_receipt()
   raises if it is ever reached on the dry path.

=============================================================================
HOW TO RUN IT
=============================================================================
  # DRY (the default).  Host-side, no engine, writes NOTHING:
  E:\\GNight\\.tools\\mp-venv\\Scripts\\python.exe E:\\GNight\\_staging\\build\\ingest_gap_props.py

  # LIVE, inside the editor.  ⚠ UE mangles a command line handed to
  # -ExecutePythonScript, so the ENV VAR is the reliable switch:
  $env:GN_INGEST_MODE='LIVE'
  UnrealEditor.exe NightWithGrandpa.uproject ^
      -ExecutePythonScript=E:/GNight/_staging/build/ingest_gap_props.py

  # COLD VERIFY, in a FRESH PROCESS after the editor has been relaunched.
  # ⛔ In-process import success is not evidence.  This pass imports nothing:
  $env:GN_INGEST_MODE='VERIFY'
  UnrealEditor.exe NightWithGrandpa.uproject ^
      -ExecutePythonScript=E:/GNight/_staging/build/ingest_gap_props.py

=============================================================================
EVERY unreal.* CALL, AND ITS SOURCE
=============================================================================
  unreal.EditorAssetLibrary.make_directory     5.8 Python API reference (fetched 2026-10-04)
  unreal.EditorAssetLibrary.does_directory_exist  same
  unreal.EditorAssetLibrary.does_asset_exist   EditorAssetLibrary.h:70
  unreal.EditorAssetLibrary.save_asset         EditorAssetLibrary.h:281
  unreal.EditorAssetLibrary.list_assets        EditorAssetLibrary.h:328
  unreal.AssetImportTask                       AssetImportTask.h:25
      filename 36 / destination_path 40 / destination_name 44
      replace_existing 48 / replace_existing_settings 52
      automated 56 / save 60
      imported_object_paths 93   <-- the trustworthy import read
      result 99                  <-- the trustworthy import read
  unreal.AssetToolsHelpers.get_asset_tools()  IAssetTools.h:892/898
      .import_asset_tasks([...])               IAssetTools.h:542
  unreal.FbxImportUI                FbxImportUI.h:113/121/126/134/178/190/194/202
  unreal.FbxStaticMeshImportData    FbxStaticMeshImportData.h:35/45/53/57
      import_uniform_scale         FbxAssetImportData.h:36 (base class; FbxMeshImportData.h:61)
      normal_import_method         FbxMeshImportData.h:79 (values :26-27)
  unreal.load_asset                 PyCore.cpp:2077 (registered), :1571 (impl) -- CORE builtin
  unreal.StaticMesh.get_bounds()    StaticMesh.h:2200
  unreal.EditorActorSubsystem       EditorActorSubsystem.h        [READ ONLY]
      get_all_level_actors()
  unreal.get_editor_subsystem
  UFbxFactory accepts .obj/.fbx     FbxFactory.cpp:1179; Formats.Add :53; obj branch :320-324
"""

from __future__ import print_function

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))            # _staging/build
STAGING = os.path.dirname(HERE)                              # _staging
FOLIAGE = os.path.join(STAGING, "foliage")
OBJ_DIR = os.path.join(STAGING, "geo", "out")
CONTENT_PARK = r"E:\GNight\Content\Art\Park"
PLAN = os.path.join(FOLIAGE, "park_plan.json")
MEAS = os.path.join(FOLIAGE, "measurements.json")

DEST = "/Game/Art/Park/Foliage"
LEVEL = "/Game/GrandpaNight/Maps/L_ParkNight"
LEVEL_SHORT = "L_ParkNight"

REPORT_JSON = os.path.join(HERE, "ingest_gap_props_report.json")
COLD_JSON = os.path.join(HERE, "ingest_gap_props_cold_verify.json")

# =============================================================================
# MODE -- "DRY" is the DEFAULT and writes nothing.  See trap 6.
# =============================================================================
# Resolution order, most explicit first:
#   1. sys.argv  --live / --verify / --dry-run     (host-side; UE may drop these)
#   2. os.environ["GN_INGEST_MODE"]                (survives -ExecutePythonScript)
#   3. MODE_DEFAULT below
# The resolved mode, and WHICH of the three sources won, are printed every run.
MODE_DEFAULT = "DRY"

# =============================================================================
# THE 19-ASSET CONTRACT.  Intended actor scale is 1.0 for every one of them.
# =============================================================================
# The 10 SM_Park* and 9 SM_Gap* OBJs are CENTIMETRE-authored
# (measurements.json, unit=CENTIMETRES on all 19, re-checked by the dry run).
# The four park landmarks -- SM_Ground_Park_Geo, SM_ParkWall, SM_Gazebo,
# SM_Carousel -- are METRE-authored and sit at actor scale 100.  None of them is
# in this list.  That separation IS the contract; keep it.
ORDER = ["SM_GapBirchClump", "SM_GapPoplar",
         "SM_ParkLampPost", "SM_ParkGlobeLamp",
         "SM_GapSignPost", "SM_GapNameBoard", "SM_GapRulesBoard",
         "SM_GapCableSpool", "SM_GapPuddle",
         "SM_GapRadiator", "SM_GapCeilingRose",
         "SM_ParkGate", "SM_ParkFencePost", "SM_ParkFenceRun",
         "SM_ParkBench", "SM_ParkBin", "SM_ParkBusStop",
         "SM_ParkKiosk", "SM_ParkMonumentBase"]

# scale_class is the eyeball yardstick a reviewer should hold the prop against
# once it is in the viewport.  All four references are MEASURED on this project:
#   capsule  164 cm  -- AGENTS.md, GNCharacter
#   parapet  220 cm  -- SM_ParkWall world Z extent (SM_ParkWall.obj sz=2.2 m x 100)
#   lamphead 700 cm  -- every PointLight_0..10 in L_ParkNight sits at z=700
#   wallface 900 cm  -- the factory wall, AGENTS.md "9 m"
YARDSTICK = {
    "capsule": 164.0, "parapet": 220.0, "lamphead": 700.0, "wall": 900.0,
}

SCALE_CLASS = {
    "SM_GapBirchClump":     ("lamphead", "birch clump, shorter than a poplar"),
    "SM_GapPoplar":         ("lamphead", "tallest prop here; ~3x the lamp head"),
    "SM_ParkLampPost":      ("lamphead", "procedural lamp standard, 4.3 m"),
    "SM_ParkGlobeLamp":     ("parapet", "promenade globe lamp, 4.0 m"),
    "SM_GapSignPost":       ("parapet", "wayfinder, 2.2 m"),
    "SM_GapNameBoard":      ("parapet", "park-name board, 2.5 m"),
    "SM_GapRulesBoard":     ("parapet", "rules board, 2.1 m"),
    "SM_GapCableSpool":     ("capsule", "spool 1.5 m -- visibly TALLER than a person"),
    "SM_GapPuddle":         ("capsule", "flat decal, 12 cm thick"),
    "SM_GapRadiator":       ("capsule", "cast-iron radiator, 62 cm -- waist height"),
    "SM_GapCeilingRose":    ("capsule", "ceiling rose, 10 cm -- L_HomeDawn only"),
    "SM_ParkGate":          ("wall",    "5.8 m leaf, nearly twice the 2.2 m parapet"),
    "SM_ParkFencePost":     ("parapet", "fence post, 1.6 m"),
    "SM_ParkFenceRun":      ("parapet", "fence bay, 1.6 m"),
    "SM_ParkBench":        ("capsule", "bench, 93 cm -- just above knee"),
    "SM_ParkBin":           ("parapet", "bin on a post, 2.0 m"),
    "SM_ParkBusStop":       ("parapet", "shelter, 2.7 m"),
    "SM_ParkKiosk":         ("parapet", "kiosk, 3.1 m"),
    "SM_ParkMonumentBase":  ("parapet", "plinth, 1.2 m"),
}

# =============================================================================
# THE PARK WALL RING -- the on-disk baseline, and the source of the 17 count.
# =============================================================================
# _staging/build/art_pass_park_probe.json (2026-09-30 10:14, actor_source =
# EditorActorSubsystem, actor_count 62 -- a PARTIAL roster, taken before the
# 10-01 placement passes).  `mesh` there reads "StaticMeshComponent0=SM_ParkWall".
#
# ⛔ KNOWN POSITIVE CONTROL on this file: SM_Ground_Park_Geo IS in that same
# roster.  ⛔ KNOWN NEGATIVE CONTROL: the file has no SM_Ground_Park_Geo2.
# So the 17 rows below are 17 hits on an instrument that can produce both a hit
# and a miss.
#
# 5 north + 4 south + 4 west + 4 east = 17.  Wall centrelines re-derive from
# art_pass_park_v2.py:231-239, and the same file re-reads them LIVE at :1564-1632
# and refuses to place if they moved.
BASELINE_WALLS = [
    ("StaticMeshActor_2",  -1440.00,  1500.00,   0.0),
    ("StaticMeshActor_3",   -720.00,  1500.00,   0.0),
    ("StaticMeshActor_4",      0.00,  1500.00,   0.0),
    ("StaticMeshActor_5",    720.00,  1500.00,   0.0),
    ("StaticMeshActor_6",   1440.00,  1500.00,   0.0),
    ("StaticMeshActor_7",  -1390.00, -1150.00,   0.0),
    ("StaticMeshActor_29",  -570.00, -1150.00,   0.0),
    ("StaticMeshActor_30",   570.00, -1150.00,   0.0),
    ("StaticMeshActor_31",  1390.00, -1150.00,   0.0),
    ("StaticMeshActor_32", -1800.00,  -818.75,  90.0),
    ("StaticMeshActor_33",  1800.00,  -818.75,  90.0),
    ("StaticMeshActor_34", -1800.00,  -156.25,  90.0),
    ("StaticMeshActor_35",  1800.00,  -156.25,  90.0),
    ("StaticMeshActor_36", -1800.00,   506.25,  90.0),
    ("StaticMeshActor_37",  1800.00,   506.25,  90.0),
    ("StaticMeshActor_38", -1800.00,  1168.75,  90.0),
    ("StaticMeshActor_39",  1800.00,  1168.75,  90.0),
]
WALL_RUN = {1500.0: "NORTH", -1150.0: "SOUTH", -1800.0: "WEST", 1800.0: "EAST"}

# SM_ParkWall LOCAL mesh bounds, metres, from _staging/geo/SM_ParkWall.obj via
# measurements.json `context` (unit_declared "metre") and corroborated by
# art_pass_park_probe.json `bounds` -> size_cm [8.1, 0.8, 2.2] (that dump's key
# is mislabelled: the numbers are metres).
# Actor scale 100 -> world 810 x 80 x 220 cm, origin at the base centre.
WALL_LOCAL = {"origin": (0.0, 0.0, 1.1), "extent": (4.05, 0.4, 1.1), "actor_scale": 100.0}
WALL_WORLD_THICKNESS_CM = 80.0

# Masonry band: the solid part of the wall is 1.15 m, with open iron railing
# above it to 2.20 m.  gen_props.py:312 `wall_h = 1.15`, :322-328 railing.
# ⛔ INHERITED from the generator, not re-measured here -- a generator constant,
# not a level measurement.  The MEASURABLE fact is the wall's full 220 cm world
# Z extent, and both are printed so a reviewer can see which is which.
MASONRY_BAND_CM = 115.0
WALL_WORLD_HEIGHT_CM = 220.0

# =============================================================================
# THE 11 LAMP FIXTURES -- the on-disk baseline.
# =============================================================================
# _staging/phaseB_2026-10-01/dedup_L_ParkNight.json, `kept` bucket,
# utc 2026-09-30T23:55:54, killed 11 / kept 11 / label_only_collisions 30 /
# fails 0.  Keyed on `name` (the ACTOR NAME); its `label` column disagrees with
# every other dump, which is why it is not the key.
# ⛔ CROSS-INSTRUMENT CONTROL: _staging/park_census.json `lamps` lists the SAME
# 11 actor names and the same mesh (SM_Park_Lamp), but its `loc` and `scale`
# fields are BOTH EMPTY LISTS and its property_read_errors is 339.  So the
# census licenses the COUNT and the MESH and licenses NOTHING about position.
BASELINE_LAMPS = [
    ("StaticMeshActor_107",  990.0,   990.0, 0.0),   # plaza, fine
    ("StaticMeshActor_108", -990.0,   990.0, 0.0),   # plaza, fine
    ("StaticMeshActor_109", -990.0,  -990.0, 0.0),   # plaza, fine
    ("StaticMeshActor_110",  990.0,  -990.0, 0.0),   # plaza, fine
    ("StaticMeshActor_111", -1200.0,  1500.0, 0.0),  # BURIED, north
    ("StaticMeshActor_112",     0.0,  1500.0, 0.0),  # BURIED, north
    ("StaticMeshActor_113",  1200.0,  1500.0, 0.0),  # BURIED, north
    ("StaticMeshActor_114", -1200.0, -1150.0, 0.0),  # BURIED, south
    ("StaticMeshActor_115",  1200.0, -1150.0, 0.0),  # BURIED, south
    ("StaticMeshActor_116", -1800.0,   400.0, 0.0),  # BURIED, west
    ("StaticMeshActor_117",  1800.0,   400.0, 0.0),  # BURIED, east
]
BURIED_EXPECTED = [
    "StaticMeshActor_111", "StaticMeshActor_112", "StaticMeshActor_113",
    "StaticMeshActor_114", "StaticMeshActor_115",
    "StaticMeshActor_116", "StaticMeshActor_117",
]
# The `label` column of that SAME dedup dump.  Printed beside the actor name and
# marked UNRELIABLE everywhere, because it is one of THREE disagreeing spellings:
# AAA_Lamp_05 here, StaticMeshActor_111 in park_census.json, ParkLamp_N0 in the
# 10-04 lamp report.  A script that selects on any of them may match nothing.
BASELINE_LAMP_LABELS = [
    ("StaticMeshActor_107", "AAA_Lamp_01"), ("StaticMeshActor_108", "AAA_Lamp_02"),
    ("StaticMeshActor_109", "AAA_Lamp_03"), ("StaticMeshActor_110", "AAA_Lamp_04"),
    ("StaticMeshActor_111", "AAA_Lamp_05"), ("StaticMeshActor_112", "AAA_Lamp_06"),
    ("StaticMeshActor_113", "AAA_Lamp_07"), ("StaticMeshActor_114", "AAA_Lamp_08"),
    ("StaticMeshActor_115", "AAA_Lamp_09"), ("StaticMeshActor_116", "AAA_Lamp_10"),
    ("StaticMeshActor_117", "AAA_Lamp_11"),
]
PLAZA_OK = [
    "StaticMeshActor_107", "StaticMeshActor_108",
    "StaticMeshActor_109", "StaticMeshActor_110",
]
LAMP_MESH = "SM_Park_Lamp"

# The 11 PointLights, art_pass_park_probe.json `lights` (2026-09-30 10:14).
# Every wall light sits on the SAME (x,y) centreline as its fixture, which is
# why moving both by one delta keeps the pair coincident.  Read live, not trusted.
BASELINE_LIGHTS = [
    ("PointLight_0",    989.95,   989.95), ("PointLight_1",   -989.95,   989.95),
    ("PointLight_2",   -989.95,  -989.95), ("PointLight_3",    989.95,  -989.95),
    ("PointLight_4",  -1200.00,  1500.00), ("PointLight_5",      0.00,  1500.00),
    ("PointLight_6",   1200.00,  1500.00), ("PointLight_7",  -1200.00, -1150.00),
    ("PointLight_8",   1200.00, -1150.00), ("PointLight_9",  -1800.00,   400.00),
    ("PointLight_10",  1800.00,   400.00),
]

# Lamp half-extents, INHERITED and UNVERIFIED on this machine.
# Research/art_pass_park_2026-09-30.md:341 gives PH_street_lamp_01 at
# 70.4 x 38.6 x 387.1 cm at import with actor scale 1.8083, so 63.7 cm half-X
# and 34.9 cm half-Y as shipped.  park_census.json carries NO bounds for the
# lamp (see the empty loc/scale above).  The live run RE-MEASURES from
# /Game/Art/Park/SM_Park_Lamp and prints both numbers with their delta; the
# buried/not-buried VERDICT does not depend on them, only the depths do.
LAMP_HALF_INHERITED_X = 63.7
LAMP_HALF_INHERITED_Y = 34.9

# =============================================================================
# KNOWN-POSITIVE / KNOWN-NEGATIVE CONTROLS.  See trap 5.
# =============================================================================
POS_ASSET = "/Game/Art/Park/SM_ParkWall"                # 21 200 B on disk
NEG_ASSET = "/Game/Art/Park/GenuineControl_NotPresent"
POS_DIR = "/Game/Art/Park"                              # ~180 .uasset on disk
NEG_DIR = "/Game/Art/Park/__GN_NegControl_NotPresent"
POS_ACTOR_NAME = "SM_Ground_Park_Geo"                   # in the 30.09 roster
NEG_ACTOR_NAME = "SM_Ground_Park_Geo_NotPresent"

unreal = None          # imported lazily; the DRY path never needs it
REPORT = {}

# This file prints ⛔ and ✅.  The Windows console behind a bare
# `python script.py` is cp1252 and dies with UnicodeEncodeError on U+26D4,
# which aborts the run before the last block prints -- i.e. the receipt is
# truncated by a character set, not by a logic error.  utf-8 with
# 'replace' degrades the glyph and keeps every line.
for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:                                            # noqa: BLE001
        pass


# =============================================================================
# output
# =============================================================================
def say(msg):
    """Print AND log.  stdout is the host-side receipt; unreal.log is the one
    that lands in NightWithGrandpa.log where a reviewer will look for it."""
    print(msg)
    if unreal is not None:
        try:
            unreal.log(msg)
        except Exception:                                        # noqa: BLE001
            pass


def note(msg):
    REPORT.setdefault("notes", []).append(msg)
    say("[FOLIAGE] %s" % msg)


def U(name):
    """hasattr(unreal, name) -- presence only, never a call."""
    return hasattr(unreal, name) if unreal is not None else False


def resolve_mode():
    """DRY (default) | LIVE | VERIFY.  argv outranks env outranks the constant."""
    for flag, mode in (("--dry-run", "DRY"), ("--live", "LIVE"), ("--verify", "VERIFY")):
        if flag in sys.argv:
            return mode, "sys.argv %s" % flag
    env = os.environ.get("GN_INGEST_MODE", "").strip().upper()
    if env in ("DRY", "LIVE", "VERIFY"):
        return env, "env GN_INGEST_MODE=%s" % env
    return MODE_DEFAULT, "MODE_DEFAULT constant"


def import_unreal():
    global unreal
    if unreal is None:
        import unreal as _u
        unreal = _u
    return unreal


# =============================================================================
# mode DRY -- the default.  Touches NOTHING.  See trap 6.
# =============================================================================
def build_plan():
    """Everything the plan is built from, as pure data.  Used by DRY and LIVE."""
    plan = {"ok": True, "problems": [], "assets": [], "controls": {}}

    # ---- control 1: measurements.json exists and is parseable ----------------
    if not os.path.isfile(MEAS):
        plan["ok"] = False
        plan["problems"].append("measurements.json MISSING: %s" % MEAS)
        return plan
    try:
        with open(MEAS) as fh:
            meas = json.load(fh)
    except Exception as exc:                                     # noqa: BLE001
        plan["ok"] = False
        plan["problems"].append("measurements.json UNREADABLE: %s: %s"
                                % (type(exc).__name__, exc))
        return plan
    rows = {}
    for group in ("gap", "park"):
        for m in meas.get(group, []):
            if "error" not in m:
                rows[m["name"]] = m

    # ---- control 2: every planned name has a row, and each row is CM ---------
    # A missing row and a non-numeric sx would abort the LIVE loop at the
    # division, so a partial import.  This is the runbook §3 gate, re-run every
    # time instead of being inherited.
    missing = [n for n in ORDER if n not in rows]
    plan["controls"]["measurements_rows"] = {
        "planned": len(ORDER), "found": len(ORDER) - len(missing), "missing": missing,
    }
    if missing:
        plan["ok"] = False
        plan["problems"].append("no measurement row for: %s" % ", ".join(missing))

    for name in ORDER:
        row = rows.get(name)
        rec = {"name": name, "intended_scale": 1.0, "import_uniform_scale": 1.0}
        if row is None:
            rec["verdict"] = "REFUSED -- no measurement row"
            rec["refuse"] = True
            plan["assets"].append(rec)
            continue
        rec["obj"] = os.path.join(OBJ_DIR, name + ".obj").replace("\\", "/")
        rec["obj_bytes"] = os.path.getsize(rec["obj"]) if os.path.isfile(rec["obj"]) else 0
        rec["unit"] = row.get("unit")
        rec["unit_ratio"] = row.get("unit_ratio")
        rec["import_cm"] = [row.get("sx"), row.get("sy"), row.get("sz")]
        rec["zmin_local_cm"] = row.get("zmin")
        if row.get("unit") != "CENTIMETRES":
            rec["verdict"] = "REFUSED -- unit is %s, not CENTIMETRES" % row.get("unit")
            rec["refuse"] = True
            plan["ok"] = False
            plan["problems"].append("%s: unit %s" % (name, row.get("unit")))
        bad = [k for k in ("sx", "sy", "sz") if not isinstance(row.get(k), (int, float))]
        if bad:
            rec["verdict"] = "REFUSED -- non-numeric %s would raise at the division" % bad
            rec["refuse"] = True
            plan["ok"] = False
            plan["problems"].append("%s: non-numeric %s" % (name, bad))
        if rec["obj_bytes"] == 0:
            rec["verdict"] = "REFUSED -- no .obj at %s" % rec["obj"]
            rec["refuse"] = True
            plan["ok"] = False
            plan["problems"].append("%s: .obj missing" % name)
        if rec.get("refuse"):
            plan["assets"].append(rec)
            continue
        h = float(row["sz"])
        yard, why = SCALE_CLASS.get(name, ("parapet", ""))
        rec["expected_height_cm"] = round(h, 1)
        rec["expected_height_m"] = round(h / 100.0, 2)
        rec["yardstick"] = yard
        rec["yardstick_cm"] = YARDSTICK[yard]
        rec["yardstick_note"] = why
        rec["verdict"] = "IMPORT at import_uniform_scale 1.0, actor scale 1.0"
        plan["assets"].append(rec)

    # ---- control 3: the destination folder ------------------------------------
    disk_dest = os.path.join(CONTENT_PARK, "Foliage")
    plan["controls"]["destination"] = {
        "package": DEST,
        "disk": disk_dest,
        "on_disk_now": os.path.isdir(disk_dest),
        "created_by_dry_run": False,
        "how": "EditorAssetLibrary.make_directory(%r) -> read back with "
               "does_directory_exist AND os.path.isdir.  Both must agree."
               % DEST,
    }

    # ---- control 4: the collision pair the runbook §1.3 settled ---------------
    plan["controls"]["name_collisions"] = {
        "SM_ParkBench": "beside /Game/Art/Park/SM_Park_Bench (79 164 B, PLACED, 2 refs). "
                        "One character apart, NOT a literal collision.  Import unrenamed; "
                        "delete the loser in a separate explicit step, never in this run.",
        "SM_ParkBin":   "beside /Game/Art/Park/SM_Park_Bin (193 310 B, 0 refs). Same rule.",
    }
    return plan


def print_scale_table(plan):
    say("")
    say("=" * 118)
    say("SCALE TABLE -- intended actor scale and expected real-world height.")
    say("1 UE unit = 1 cm.  All 19 are CENTIMETRE-authored -> import_uniform_scale 1.0,")
    say("actor scale 1.0.  The park's four landmarks (SM_Ground_Park_Geo, SM_ParkWall,")
    say("SM_Gazebo, SM_Carousel) are METRE-authored at actor scale 100 and are NOT here.")
    say("MEASURE MESH BOUNDS DO NOT CHECK ACTOR SCALE.  Check these BY EYE against the")
    say("yardstick column: capsule 164 cm, park parapet 220 cm, lamp head 700 cm, factory wall 900 cm.")
    say("-" * 118)
    say("%-22s %6s %6s   %-11s %-11s %s"
        % ("asset", "scale", "H cm", "H m", "yardstick", "what it should look like"))
    for rec in plan["assets"]:
        if rec.get("refuse"):
            say("%-22s %6s %6s   %-11s %-11s %s"
                % (rec["name"], "-", "-", "-", "-", rec["verdict"]))
            continue
        say("%-22s %6.1f %6.1f   %-11s %-11s %s"
            % (rec["name"], rec["intended_scale"], rec["expected_height_cm"],
               "%.2f m" % rec["expected_height_m"],
               "%s %dcm" % (rec["yardstick"], rec["yardstick_cm"]),
               rec["yardstick_note"]))
    say("-" * 118)
    say("Width x depth x height in cm, straight off measurements.json (.obj bytes):")
    for rec in plan["assets"]:
        if rec.get("refuse"):
            continue
        x, y, z = rec["import_cm"]
        say("  %-22s %8.1f x %8.1f x %8.1f   unit_ratio %.4f  %s"
            % (rec["name"], x, y, z, rec["unit_ratio"] or 0.0,
               "zmin %.2f (sits %.2f cm below its own origin)" % (rec["zmin_local_cm"], -rec["zmin_local_cm"])))
    say("=" * 118)


def print_buried_lamp_plan():
    say("")
    say("=" * 118)
    say("THE 7 BURIED LAMPS -- REPORT ONLY.  This script DOES NOT MOVE THEM.")
    say("The fix is a .umap edit and belongs to an engine lane.  Everything below is")
    say("computed from the ON-DISK BASELINE plus the wall ring geometry; the LIVE run")
    say("re-measures all of it from the level and prints the measured table.")
    say("-" * 118)
    rows = buried_lamp_table(None)
    say("%-4s %-22s %-16s %7s %6s %5s %-22s %-6s %s"
        % ("#", "actor NAME", "label (UNREL)", "x", "y", "yaw", "wall actor NAME",
           "run", "footprint overlap on the wall normal, cm"))
    for r in rows:
        say("%s %-4d %-22s %-16s %7.0f %6.0f %5.0f %-22s %-6s %s"
            % ("BURIED" if r["buried"] else "clear ", r["index"], r["actor_name"],
               r["label"], r["loc"][0], r["loc"][1], r["yaw"], r["wall_name"],
               r["run"], r["overlap_text"]))
    say("")
    say("Buried %d   clear %d   (expected 7 / 4)"
        % (sum(1 for r in rows if r["buried"]), sum(1 for r in rows if not r["buried"])))
    say("Lamp half-extents used: %s" % rows[0].get("lamp_half_source", "?"))
    say("Matched by FOOTPRINT INTERSECTION, not by proximity to a face: these 7 sit on")
    say("the wall CENTRELINE, 40 cm from both faces, so a 'near a face' test reads 0")
    say("and would report 7 buried as 0.  A zero that came from the wrong predicate is")
    say("indistinguishable from a real zero, which is why the predicate is the overlap.")
    say("")
    say("Burial = the lamp's whole cross-section is inside the 80 cm wall body.")
    say("MEASURABLE depth inside the wall AABB: up to z = %.0f cm (the wall's full world"
        % WALL_WORLD_HEIGHT_CM)
    say("Z extent).  The SOLID masonry is only %.0f cm (gen_props.py:312 `wall_h = 1.15`,"
        % MASONRY_BAND_CM)
    say("a GENERATOR constant, inherited -- not a level measurement); above that is open")
    say("iron railing to %.0f cm.  That is why this survived a census: the visible"
        % WALL_WORLD_HEIGHT_CM)
    say("upper 5.85 m looks correct.")
    say("")
    say("NOT one of the 7 sits on an end pier (gen_props.py:318-320 puts piers at local")
    say("x = +-3.70 m, half-width 0.30 m).  The lamps are free-standing posts --")
    say("SM_Park_Lamp IS Poly Haven street_lamp_01 renamed (1 124 492 B vs 1 125 063 B,")
    say("a 571-byte package-name delta).  No new geometry, and no wall-bracket lamp:")
    say("there is no wall face above %.0f cm at any of the 7 positions." % MASONRY_BAND_CM)
    say("")
    say("The 4 plaza lamps %s at (+-990, +-990, 0) are clear of every face."
        % ", ".join(PLAZA_OK))
    say("Overshoot was REFUTED: every one of the 11 lights sits at exactly its fixture's")
    say("(x, y), so the same delta on both keeps each pair coincident.  The live run")
    say("re-reads all 22 actors and asserts that pairing rather than inheriting it.")
    say("=" * 118)


def dry_run():
    mode, src = resolve_mode()
    say("")
    say("=" * 118)
    say("ingest_gap_props.py -- MODE=%s  (resolved from %s)" % (mode, src))
    say("MODE=%s is the DEFAULT.  A DRY RUN WRITES NOTHING -- no import, no folder," % mode)
    say("no save, and not even this script's own report file.")
    say("")
    say("The LIVE run will write EXACTLY these files, and nothing else:")
    say("  %s   (import receipts, scale verdicts, census, buried-lamp table)" % REPORT_JSON)
    say("  19 .uasset under %s  -> %s" % (DEST, os.path.join(CONTENT_PARK, "Foliage")))
    say("The VERIFY run (fresh process, after relaunch) writes:")
    say("  %s" % COLD_JSON)
    say("Neither run touches L_ParkNight.umap and neither run saves the level.")
    say("=" * 118)

    plan = build_plan()
    say("")
    say("---- IMPORT PLAN: %d assets into %s ----" % (len(plan["assets"]), DEST))
    say("%-22s %10s %9s %8s  %s" % ("asset", ".obj bytes", "import", "scale", "verdict"))
    for rec in plan["assets"]:
        say("%-22s %10d %9s %8s  %s"
            % (rec["name"], rec.get("obj_bytes", 0),
               ("%.4f" % rec["import_uniform_scale"]) if not rec.get("refuse") else "-",
               ("%.1f" % rec["intended_scale"]) if not rec.get("refuse") else "-",
               rec["verdict"]))
        say("      -> %s" % rec["obj"])

    say("")
    say("---- GATES (re-run every time; none of this is inherited) ----")
    say("  measurements rows : %s" % json.dumps(plan["controls"].get("measurements_rows")))
    say("  destination       : %s" % json.dumps(plan["controls"].get("destination")))
    for k, v in plan["controls"].get("name_collisions", {}).items():
        say("  collision %-16s : %s" % (k, v))
    say("  plan verdict      : %s" % ("PASS" if plan["ok"] else "FAIL"))
    for p in plan["problems"]:
        say("    PROBLEM: %s" % p)

    print_scale_table(plan)
    print_buried_lamp_plan()
    print_placement_table()

    say("")
    say("---- NEXT STEP (a real decision, taken by a human) ----")
    say("  1. Clear the 37 _tmp* directories under %s BEFORE importing, or the" % CONTENT_PARK)
    say("     count of park props in Content/ reads as progress.  2 of the 37 are NOT")
    say("     empty: 6 unreferenced .uasset, 8 023 812 B, duplicates of live assets.")
    say("  2. Run MODE=LIVE.  ensure_destination() creates %s and ASSERTS it" % DEST)
    say("     with two independent instruments before the first import task is built.")
    say("  3. Read the report, check scale_verdicts, then SAVE THE ASSETS BY HAND")
    say("     (AssetImportTask.save is False: the main thread saves).")
    say("  4. RELAUNCH and run MODE=VERIFY from a FRESH PROCESS.  In-process import")
    say("     success is not evidence.")
    say("  DRY RUN COMPLETE.  NOTHING WAS WRITTEN.")
    return 0 if plan["ok"] else 1


# =============================================================================
# geometry -- pure maths, no engine.  Used by both DRY and LIVE.
# =============================================================================
def actor_aabb(origin, extent, scale, yaw_deg, loc):
    """World AABB of a mesh actor.  Exact for ANY yaw, because the 8 corners are
    rotated rather than the extents swapped.

    Scale is applied in LOCAL space before rotation, which is what UE does."""
    cy = float(yaw_deg)
    r = cy * math.pi / 180.0
    cs, sn = (1.0, 0.0) if abs(cy % 360.0) < 1e-6 else (
        (0.0, 1.0) if abs(abs(cy % 360.0) - 90.0) < 1e-6 else (
            (-1.0, 0.0) if abs(abs(cy % 360.0) - 180.0) < 1e-6 else (
                (0.0, -1.0) if abs(abs(cy % 360.0) - 270.0) < 1e-6 else
                (math.cos(r), math.sin(r)))))
    pts = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                px = (origin[0] + sx * extent[0]) * scale
                py = (origin[1] + sy * extent[1]) * scale
                pz = (origin[2] + sz * extent[2]) * scale
                pts.append((loc[0] + px * cs - py * sn,
                            loc[1] + px * sn + py * cs,
                            loc[2] + pz))
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return lo, hi


def box_overlap(a_lo, a_hi, b_lo, b_hi):
    """Per-axis overlap in cm.  Positive means the boxes intersect on that axis."""
    return [min(a_hi[i], b_hi[i]) - max(a_lo[i], b_lo[i]) for i in range(3)]


def wall_boxes(walls):
    """[(name, loc, yaw)] -> [(name, run, lo, hi)] using the SM_ParkWall bounds."""
    out = []
    for name, x, y, z, yaw in walls:
        lo, hi = actor_aabb(WALL_LOCAL["origin"], WALL_LOCAL["extent"],
                            WALL_LOCAL["actor_scale"], yaw, (x, y, z))
        run = "?"
        if abs(y - 1500.0) < 1.0:
            run = "NORTH"
        elif abs(y + 1150.0) < 1.0:
            run = "SOUTH"
        elif abs(x + 1800.0) < 1.0:
            run = "WEST"
        elif abs(x - 1800.0) < 1.0:
            run = "EAST"
        out.append((name, run, lo, hi))
    return out


def buried_lamp_table(census, lamp_bounds=None):
    """The measured table.  REPORT ONLY -- nothing here is ever written back.

    census:       {actor_name: {...}} from census_level(), or None for baseline
    lamp_bounds:  (origin, extent, scale) of SM_Park_Lamp, measured live.
    Returns a list of dicts, one per buried lamp, each naming the wall it is in.
    """
    if census is None:
        walls = [(n, x, y, 0.0, yaw) for (n, x, y, yaw) in BASELINE_WALLS]
        lamps = [(n, x, y, z, 0.0, None) for (n, x, y, z) in BASELINE_LAMPS]
        labels = dict(BASELINE_LAMP_LABELS)
        half = (LAMP_HALF_INHERITED_X, LAMP_HALF_INHERITED_Y)
        hsrc = "INHERITED half-X %.1f / half-Y %.1f cm (actor scale 1.8083)" % half
    else:
        walls = [(c["name"], c["loc"][0], c["loc"][1], c["loc"][2], c["yaw"])
                 for c in census["walls"]]
        lamps = [(c["name"], c["loc"][0], c["loc"][1], c["loc"][2], c["yaw"], c["scale"])
                 for c in census["lamps"]]
        labels = dict((c["name"], c["label"]) for c in census["lamps"])
        if lamp_bounds is not None:
            origin, extent, scale = lamp_bounds
            half = (abs(extent[0]) * scale, abs(extent[1]) * scale)
            hsrc = "MEASURED LIVE half-X %.1f / half-Y %.1f cm (asset bounds x actor scale %.4f)" % (
                half[0], half[1], scale)
        else:
            half = (LAMP_HALF_INHERITED_X, LAMP_HALF_INHERITED_Y)
            hsrc = ("lamp bounds UNREADABLE -- falling back to INHERITED half-X %.1f / "
                    "half-Y %.1f; DEPTHS below are then unverified" % half)

    wboxes = wall_boxes(walls)
    # normal axis per run: N/S walls are thin in Y, E/W walls are thin in X.
    normal_of = {"NORTH": 1, "SOUTH": 1, "WEST": 0, "EAST": 0}
    head = YARDSTICK["lamphead"]
    out = []
    for idx, (name, x, y, z, yaw, scale) in enumerate(lamps):
        # Lamp AABB: origin at its own base, centred in XY, head at the lamphead
        # reference height.  BURIAL IS DECIDED BY FOOTPRINT INTERSECTION, not by
        # "is the centre near a face": the lamps sit on the wall CENTRELINE,
        # which is 40 cm from BOTH faces, so a near-a-face test finds nothing
        # and reports 7 buried as 0.  The Z figure never enters the verdict; it
        # is there so the printed box is a box a reviewer can picture.
        l_lo = [x - half[0], y - half[1], z]
        l_hi = [x + half[0], y + half[1], z + head]
        hit = None
        for wn, run, lo, hi in wboxes:
            a = normal_of.get(run)
            if a is None:
                continue
            ov = box_overlap(l_lo, l_hi, lo, hi)
            if ov[a] > 0.0 and ov[1 - a] > 0.0:
                hit = (wn, run, lo, hi, a, ov)
                break
        base = {"index": idx + 1, "actor_name": name, "label": labels.get(name, "(unreadable)"),
                "loc": [x, y, z], "yaw": yaw, "scale": scale,
                "lamp_half_cm": [round(half[0], 1), round(half[1], 1)],
                "lamp_half_source": hsrc}
        if hit is None:
            base.update({"wall_name": "NONE", "run": "-",
                         "overlap_text": "0.0 on every wall normal -- clear of every wall",
                         "buried": False})
            out.append(base)
            continue
        wn, run, lo, hi, a, ov = hit
        other = 1 - a
        base.update({
            "wall_name": wn, "run": run,
            "wall_loc": [round((lo[b] + hi[b]) / 2.0, 1) for b in range(3)],
            "wall_aabb": [[round(v, 1) for v in lo], [round(v, 1) for v in hi]],
            "normal_axis": "Y" if a == 1 else "X",
            "overlap_cm": round(ov[a], 1),
            "overlap_on_run_axis_cm": round(ov[other], 1),
            "overlap_text": "%.1f on the %s normal, %.1f along the run"
                            % (ov[a], "Y" if a == 1 else "X", ov[other]),
            "buried_in_masonry_cm": round(min(ov[a], MASONRY_BAND_CM), 1),
            "buried_in_wall_aabb_cm": round(min(ov[a], WALL_WORLD_HEIGHT_CM), 1),
            "buried": True,
        })
        out.append(base)
    out.sort(key=lambda r: (not r["buried"], r["index"]))
    for i, r in enumerate(out):
        r["index"] = i + 1
    return out


# =============================================================================
# instrument proofs -- trap 5.  A zero from an exception is not a result.
# =============================================================================
def prove_asset_instrument():
    pos = neg = None
    try:
        pos = bool(unreal.EditorAssetLibrary.does_asset_exist(POS_ASSET))
        neg = bool(unreal.EditorAssetLibrary.does_asset_exist(NEG_ASSET))
    except Exception as exc:                                     # noqa: BLE001
        return {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc),
                "positive": POS_ASSET, "negative": NEG_ASSET,
                "note": "does_asset_exist FAILED -- every asset count below is INADMISSIBLE"}
    ok = bool(pos) and not neg
    return {"ok": ok, "positive": POS_ASSET, "positive_hit": pos,
            "negative": NEG_ASSET, "negative_hit": neg,
            "note": "" if ok else "instrument did not separate a known positive from a "
                                 "known negative; do NOT read any zero below as a result"}


def prove_directory_instrument():
    if not U("EditorAssetLibrary"):
        return {"ok": False, "error": "EditorAssetLibrary not exposed (plugin-gated)",
                "note": "falls back to os.path.isdir on disk"}
    pos = neg = None
    try:
        pos = bool(unreal.EditorAssetLibrary.does_directory_exist(POS_DIR))
        neg = bool(unreal.EditorAssetLibrary.does_directory_exist(NEG_DIR))
    except Exception as exc:                                     # noqa: BLE001
        return {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc),
                "note": "does_directory_exist FAILED -- folder state below is INADMISSIBLE"}
    ok = bool(pos) and not neg
    return {"ok": ok, "positive": POS_DIR, "positive_hit": pos,
            "negative": NEG_DIR, "negative_hit": neg,
            "note": "" if ok else "instrument did not separate; folder state is INADMISSIBLE"}


def prove_census_instrument(census):
    """The census must be non-empty AND contain a known actor, else '0 buried
    lamps' is a crash wearing a result's clothes."""
    n = len(census["roster"])
    pos = census["pos_control"]
    neg = census["neg_control"]
    ok = (n > 0) and pos and (not neg)
    return {"ok": ok, "actors": n, "positive": POS_ACTOR_NAME, "positive_hit": pos,
            "negative": NEG_ACTOR_NAME, "negative_hit": neg,
            "note": "" if ok else "census instrument failed its controls; every count "
                                 "derived from it is INADMISSIBLE, not zero"}


# =============================================================================
# LIVE
# =============================================================================
def setp(obj, prop, value, owner=""):
    """Set an editor property, or record loudly that it did not take.

    hasattr() FIRST, so a renamed UPROPERTY in 5.8 shows up as a missing
    property instead of vanishing into a silent no-op."""
    who = owner or obj.get_class().get_name()
    if not hasattr(obj, prop):
        REPORT.setdefault("prop_failures", []).append(
            "%s.%s DOES NOT EXIST in this build" % (who, prop))
        return False
    try:
        obj.set_editor_property(prop, value)
        return True
    except Exception as exc:                                     # noqa: BLE001
        REPORT.setdefault("prop_failures", []).append(
            "%s.%s = %r -> %s: %s" % (who, prop, value, type(exc).__name__, exc))
        return False


def ensure_destination():
    """Create DEST and ASSERT it, with two independent instruments.

    RETRACTS the runbook's reason.  make_directory IS documented in the UE 5.8
    Python API reference; it is merely plugin-gated, so it is tried first and
    the on-disk makedirs is the fallback.  The assertion never trusts a return
    value: it re-reads the folder through does_directory_exist AND through
    os.path.isdir, and both must agree before the first import task is built.
    """
    out = {"package": DEST, "disk": os.path.join(CONTENT_PARK, "Foliage"),
           "api_present": bool(U("EditorAssetLibrary")),
           "make_directory_present": bool(U("EditorAssetLibrary")
                                          and hasattr(unreal.EditorAssetLibrary,
                                                      "make_directory")),
           "tried": [], "api_said": None, "api_readback": None,
           "disk_readback": False, "ok": False}
    if out["make_directory_present"]:
        try:
            out["api_said"] = bool(unreal.EditorAssetLibrary.make_directory(DEST))
            out["tried"].append("EditorAssetLibrary.make_directory(%r)" % DEST)
        except Exception as exc:                                 # noqa: BLE001
            out["api_said"] = "%s: %s" % (type(exc).__name__, exc)
    try:
        out["disk_readback"] = os.path.isdir(out["disk"])
        if not out["disk_readback"]:
            os.makedirs(out["disk"])
            out["tried"].append("os.makedirs(%r)" % out["disk"])
            out["disk_readback"] = os.path.isdir(out["disk"])
    except Exception as exc:                                     # noqa: BLE001
        out["tried"].append("os.makedirs RAISED %s: %s" % (type(exc).__name__, exc))
    if out["api_present"] and hasattr(unreal.EditorAssetLibrary, "does_directory_exist"):
        try:
            out["api_readback"] = bool(
                unreal.EditorAssetLibrary.does_directory_exist(DEST))
            out["tried"].append("EditorAssetLibrary.does_directory_exist(%r)" % DEST)
        except Exception as exc:                                 # noqa: BLE001
            out["api_readback"] = "%s: %s" % (type(exc).__name__, exc)
    # Both instruments that exist must agree, and at least one must be positive.
    reads = [v for v in (out["api_readback"], out["disk_readback"])
             if isinstance(v, bool)]
    out["ok"] = bool(reads) and all(reads)
    if out["ok"]:
        out["proved_by"] = ("both" if len(reads) == 2 else
                            ("EditorAssetLibrary.does_directory_exist"
                             if out["api_readback"] is True else "os.path.isdir"))
    else:
        out["proved_by"] = "NOTHING -- the folder is NOT ready and the import will fail"
    return out


def build_fbx_ui():
    """The measured contract, expressed as import options.

    import_uniform_scale is pinned to 1.0 EXPLICITLY rather than left at the
    default: it lives on the base class (FbxAssetImportData.h:36), it is the one
    knob that decides whether a centimetre-authored OBJ arrives as a centimetre
    mesh or a 100x mistake, and 'the default is fine' is the exact assumption
    that made the park's landmarks 5 cm tall once already."""
    if not U("FbxImportUI"):
        raise RuntimeError("unreal.FbxImportUI missing -- cannot build import options")
    ui = unreal.FbxImportUI()
    setp(ui, "import_mesh", True, "FbxImportUI")
    setp(ui, "import_as_skeletal", False, "FbxImportUI")
    setp(ui, "import_animations", False, "FbxImportUI")
    setp(ui, "import_materials", True, "FbxImportUI")
    setp(ui, "import_textures", False, "FbxImportUI")
    setp(ui, "create_physics_asset", False, "FbxImportUI")
    if U("FBXIT_StaticMesh"):
        setp(ui, "mesh_type_to_import", unreal.FBXIT_StaticMesh, "FbxImportUI")
    else:
        setp(ui, "mesh_type_to_import", 0, "FbxImportUI")
    smi = ui.get_editor_property("static_mesh_import_data")
    setp(smi, "combine_meshes", True, "FbxStaticMeshImportData")
    setp(smi, "generate_lightmap_u_vs", True, "FbxStaticMeshImportData")
    setp(smi, "auto_generate_collision", True, "FbxStaticMeshImportData")
    setp(smi, "remove_degenerates", False, "FbxStaticMeshImportData")
    # THE scale decision.  1.0 == these 19 OBJs are already in UE centimetres.
    setp(smi, "import_uniform_scale", 1.0, "FbxStaticMeshImportData")
    if U("FBX_NORMAL_IMPORT_METHOD_MIKK_TSPACE"):
        try:
            setp(smi, "normal_import_method",
                 unreal.FBXNormalImportMethod.MIKK_TSPACE, "FbxStaticMeshImportData")
        except Exception:                                        # noqa: BLE001
            note("normal_import_method not settable; engine default kept")
    else:
        note("FBXNormalImportMethod not exposed in this build's Python; engine default "
             "kept (the OBJs carry 3 real vt per face, which is the actual requirement)")
    return ui


def asset_exists(path):
    if U("EditorAssetLibrary"):
        try:
            return bool(unreal.EditorAssetLibrary.does_asset_exist(path))
        except Exception:                                        # noqa: BLE001
            pass
    return unreal.load_asset(path) is not None


def import_obj(name):
    src = os.path.join(OBJ_DIR, name + ".obj").replace("\\", "/")
    if not os.path.isfile(src):
        REPORT["failed"].append((name, "SOURCE MISSING: %s" % src))
        return None, None
    path = "%s/%s.%s" % (DEST, name, name)
    existed = asset_exists(path)
    task = unreal.AssetImportTask()
    setp(task, "filename", src, "AssetImportTask")
    setp(task, "destination_path", DEST, "AssetImportTask")
    setp(task, "destination_name", name, "AssetImportTask")
    setp(task, "replace_existing", True, "AssetImportTask")
    setp(task, "replace_existing_settings", True, "AssetImportTask")
    setp(task, "automated", True, "AssetImportTask")
    setp(task, "save", False, "AssetImportTask")    # the main thread saves
    task.set_editor_property("options", build_fbx_ui())
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    produced = []
    for prop in ("imported_object_paths", "result"):
        try:
            v = task.get_editor_property(prop)
        except Exception:                                        # noqa: BLE001
            continue
        for o in (v or []):
            produced.append(o.get_path_name() if hasattr(o, "get_path_name") else str(o))
    if not produced:
        REPORT["failed"].append(
            (name, "import task ran but produced no object paths -- does %s exist?  "
                   "ensure_destination() reported ok=%s" % (DEST, REPORT["folder"]["ok"])))
        return None, None
    if existed:
        REPORT["preexisting"].append(name)
    REPORT["imported"].append((name, produced[0], "RE-IMPORTED" if existed else "NEW"))
    return name, produced[0]


def verify(name, obj_path, meas_row, expected_h_cm):
    """Compare the imported mesh against the bounds measured off the .obj.

    ⛔ These bounds come from get_editor_property("bounds") on the LOADED asset
    -- the PATH-KEYED channel that goes stale across a re-import.  They are
    CORROBORATION, not the import verdict.  The old report claimed otherwise
    and that sentence is retracted in the module docstring."""
    sm = unreal.load_asset(obj_path)
    if sm is None:
        REPORT["failed"].append((name, "load_asset returned None for %s" % obj_path))
        return
    try:
        b = sm.get_editor_property("bounds")
        org, ext = b.origin, b.box_extent
        got = (abs(ext.x) * 2.0, abs(ext.y) * 2.0, abs(ext.z) * 2.0)
    except Exception as exc:                                     # noqa: BLE001
        REPORT["notes"].append("%s: bounds not readable (%s: %s) -- CORROBORATION "
                               "SKIPPED, not a pass" % (name, type(exc).__name__, exc))
        return
    want = (meas_row["sx"], meas_row["sy"], meas_row["sz"])
    ratios = [(g / w) if w > 1e-6 else 0.0 for g, w in zip(got, want)]
    worst = max(ratios) if ratios else 0.0
    if 0.9 <= worst <= 1.1:
        verdict = "OK  imported extent == .obj extent (cm, 1:1)"
    elif 90.0 <= worst <= 110.0:
        verdict = ("*** 100x TOO BIG -- the OBJ was treated as METRES.  Re-import with "
                   "import_uniform_scale 0.01; do NOT 'fix' it by reading bounds.")
    elif 0.009 <= worst <= 0.011:
        verdict = ("*** 100x TOO SMALL -- the OBJ was treated as metres at scale 100 "
                   "inside the importer.  Re-import with import_uniform_scale 100.")
    else:
        verdict = "MISMATCH ratio %.3f -- inspect before using" % worst
    h_ratio = (got[2] / expected_h_cm) if expected_h_cm > 1e-6 else 0.0
    try:
        slots = sm.get_editor_property("static_materials")
        nslots = len(slots)
    except Exception:                                            # noqa: BLE001
        nslots = -1
    REPORT["scale_verdicts"].append(
        (name, "%.1f x %.1f x %.1f" % got, "%.1f x %.1f x %.1f" % want,
         verdict, "H=%.1fcm ratio %.4f" % (got[2], h_ratio), "slots=%d" % nslots))
    REPORT["expected_heights"].append(
        {"asset": name, "actor_scale": 1.0, "expected_h_cm": round(expected_h_cm, 1),
         "measured_h_cm": round(got[2], 1), "ratio": round(h_ratio, 4),
         "verdict": verdict, "bounds_trust": "CORROBORATION ONLY"})


# =============================================================================
# the census -- trap 4.  Full enumeration, never find_actors(name=...).
# =============================================================================
def census_level():
    """Every actor in L_ParkNight, with its NAME and its label.

    Three independent assertions that we are in the right map, because
    EditorStartupMap is the park (DefaultEngine.ini:3) and a script that measures
    a level without saying so has measured the wrong one a week already."""
    c = {"roster": [], "walls": [], "lamps": [], "lights": [],
         "map_checks": {}, "pos_control": False, "neg_control": False,
         "errors": []}
    if not U("EditorActorSubsystem"):
        c["errors"].append("EditorActorSubsystem not exposed -- census INADMISSIBLE")
        return c
    try:
        sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        actors = list(sub.get_all_level_actors())
    except Exception as exc:                                     # noqa: BLE001
        c["errors"].append("get_all_level_actors raised %s: %s" % (type(exc).__name__, exc))
        return c

    # ---- three-way map assertion ---------------------------------------------
    try:
        c["map_checks"]["get_current_level"] = str(unreal.EditorLevelLibrary
                                                   .get_current_level_name())
    except Exception as exc:                                     # noqa: BLE001
        c["map_checks"]["get_current_level"] = "UNAVAILABLE %s: %s" % (type(exc).__name__, exc)
    try:
        w = sub.get_editor_world()
        c["map_checks"]["world_name"] = str(w.get_name()) if w is not None else "no world"
    except Exception as exc:                                     # noqa: BLE001
        c["map_checks"]["world_name"] = "UNAVAILABLE %s: %s" % (type(exc).__name__, exc)
    c["map_checks"]["expected"] = LEVEL_SHORT
    c["map_checks"]["ok"] = LEVEL_SHORT in c["map_checks"].get("get_current_level", "") \
        and LEVEL_SHORT in c["map_checks"].get("world_name", "")

    for a in actors:
        try:
            cn = a.get_class().get_name()
        except Exception:                                        # noqa: BLE001
            continue
        try:
            nm = a.get_name()
        except Exception:                                        # noqa: BLE001
            nm = "<unreadable>"
        try:
            lab = a.get_actor_label()
        except Exception:                                        # noqa: BLE001
            lab = "<unreadable>"
        row = {"name": nm, "label": lab, "class": cn}
        for attr, key in (("get_actor_location", "loc"), ("get_actor_scale3d", "scale"),
                          ("get_actor_rotation", "rot")):
            try:
                v = getattr(a, attr)()
                if key == "rot":
                    row["yaw"] = float(v.yaw)
                else:
                    row[key] = [float(v.x), float(v.y), float(v.z)]
            except Exception as exc:                             # noqa: BLE001
                row[key] = None
                c["errors"].append("%s %s unreadable: %s" % (nm, attr, exc))
        mesh = ""
        if cn == "StaticMeshActor":
            try:
                comps = a.get_components_by_class(unreal.StaticMeshComponent)
                if comps:
                    m = comps[0].get_editor_property("static_mesh")
                    mesh = m.get_name() if m is not None else ""
            except Exception as exc:                             # noqa: BLE001
                c["errors"].append("%s mesh unreadable: %s" % (nm, exc))
        row["mesh"] = mesh
        c["roster"].append(row)

    for r in c["roster"]:
        if POS_ACTOR_NAME in r["name"] or POS_ACTOR_NAME in r["mesh"]:
            c["pos_control"] = True
        if NEG_ACTOR_NAME in r["name"] or NEG_ACTOR_NAME in r["mesh"]:
            c["neg_control"] = True
        if r["mesh"] == "SM_ParkWall" and r["loc"]:
            c["walls"].append(r)
        if r["mesh"] == LAMP_MESH and r["loc"]:
            c["lamps"].append(r)
        if r["class"] == "PointLight" and r["loc"]:
            c["lights"].append(r)
    c["by_class"] = {}
    for r in c["roster"]:
        c["by_class"][r["class"]] = c["by_class"].get(r["class"], 0) + 1
    return c


# =============================================================================
# receipt -- trap 6.  DRY must never reach this.
# =============================================================================
def _write_receipt(path, payload, mode):
    if mode == "DRY":
        raise RuntimeError("_write_receipt called on the DRY path -- a dry run that "
                           "writes is not a dry run")
    with open(path, "w") as fh:
        json.dump(payload, fh, indent=1, sort_keys=True)
    return path


def report_blocks():
    L = say
    L("[FOLIAGE] ---------- IMPORT REPORT (MODE resolved above) ----------")
    L("[FOLIAGE] destination: %s" % DEST)
    f = REPORT.get("folder", {})
    L("[FOLIAGE] folder api_present=%s make_directory=%s tried=%s"
      % (f.get("api_present"), f.get("make_directory_present"), f.get("tried")))
    L("[FOLIAGE] folder api_readback=%s disk_readback=%s ok=%s proved_by=%s"
      % (f.get("api_readback"), f.get("disk_readback"), f.get("ok"), f.get("proved_by")))
    L("[FOLIAGE] imported OK : %d" % len(REPORT.get("imported", [])))
    for n, p, how in REPORT.get("imported", []):
        L("[FOLIAGE]   %-22s %s  (%s)" % (n, p, how))
    L("[FOLIAGE] failed     : %d" % len(REPORT.get("failed", [])))
    for n, why in REPORT.get("failed", []):
        L("[FOLIAGE]   %-22s %s" % (n, why))
    L("[FOLIAGE] ---------- SCALE VERDICTS (bounds = CORROBORATION only) ----------")
    for v in REPORT.get("scale_verdicts", []):
        L("[FOLIAGE]   %-22s got %-22s want %-22s %s | %s | %s" % v)
    if REPORT.get("preexisting"):
        L("[FOLIAGE] *** %d asset(s) already existed and were RE-IMPORTED: %s"
          % (len(REPORT["preexisting"]), ", ".join(REPORT["preexisting"])))
        L("[FOLIAGE] *** get_bounds() is keyed on the asset PATH and goes STALE across a "
          "re-import.  The IMPORT verdict above came from task.imported_object_paths and "
          "IS trustworthy; the bounds numbers are corroboration and are NOT.  "
          "Re-run MODE=VERIFY in a fresh process.")
    if REPORT.get("prop_failures"):
        L("[FOLIAGE] ---------- PROPERTY FAILURES ----------")
        for x in REPORT["prop_failures"]:
            L("[FOLIAGE]   %s" % x)


def plan_home_staging():
    if not os.path.isfile(PLAN):
        return []
    try:
        with open(PLAN) as fh:
            return json.load(fh).get("home_staging", [])
    except Exception:                                            # noqa: BLE001
        return []


def print_placement_table():
    """The plan as paste-ready Python, using the COMPLETE-transform pattern that
    is already proven in this project (art_pass_park_v2.py:1737-1739), plus a
    read-back of all three components.

    ⛔ It is NOT executed here.  This script places nothing."""
    if not os.path.isfile(PLAN):
        say("[FOLIAGE] park_plan.json missing -- no placement table")
        return
    try:
        with open(PLAN) as fh:
            plan = json.load(fh)
    except Exception as exc:                                     # noqa: BLE001
        say("[FOLIAGE] park_plan.json unreadable: %s: %s" % (type(exc).__name__, exc))
        return
    rows = [p for p in plan["placements"] if not p.get("check_only")]
    say("")
    say("# ---- PASTE INTO THE EDITOR CONSOLE.  Does NOT save the level. ----")
    say("# Three SETTERS, each given a COMPLETE value.  Never set_actor_transform with")
    say("# omitted fields: it treats them as IDENTITY and zeroed 27 factory actors once.")
    say("# ⛔ unreal.Transform(...) CANNOT BE CONSTRUCTED on this build --")
    say("#    _staging/transform_api_probe.json records every kwarg form failing with")
    say("#    \"Cannot nativize 'Quat' as 'Rotation'\" and \"'scale3d' is an invalid")
    say("#    keyword argument\".  So there is no Transform construction below.")
    say("import unreal")
    say("actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)")
    say("PLACEMENTS = [")
    for p in rows:
        say("    dict(asset=%r, label=%r, loc=(%.1f, %.1f, %.1f), yaw=%.1f, scale=%.1f),"
            "   # %s" % (p["asset"], p["label"], p["x"], p["y"], p["z"], p["yaw"],
                        p.get("scale", 1.0), p.get("note", "")))
    say("]")
    say("for r in PLACEMENTS:")
    say("    s = r['scale']")
    say("    loc = unreal.Vector(r['loc'][0], r['loc'][1], r['loc'][2])")
    say("    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])")
    say("    mesh = unreal.load_asset('/Game/Art/Park/Foliage/' + r['asset'] + '.' + r['asset'])")
    say("    assert mesh is not None, r['asset']")
    say("    a = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)")
    say("    assert a is not None, r['label']")
    say("    a.set_actor_label(r['label'])")
    say("    comps = a.get_components_by_class(unreal.StaticMeshComponent)")
    say("    assert comps, r['label']")
    say("    comps[0].set_editor_property('static_mesh', mesh)")
    say("    # COMPLETE TRANSFORM: all three, each with a full value, then read back.")
    say("    a.set_actor_scale3d(unreal.Vector(s, s, s))")
    say("    a.set_actor_rotation(rot, False)")
    say("    a.set_actor_location(loc, False, True)")
    say("    g = a.get_actor_location(); k = a.get_actor_scale3d(); j = a.get_actor_rotation()")
    say("    assert abs(k.x - s) < 1e-3 and abs(k.y - s) < 1e-3 and abs(k.z - s) < 1e-3, "
        "('scale', r['label'], k)")
    say("    assert abs(g.x - r['loc'][0]) < 0.1 and abs(g.y - r['loc'][1]) < 0.1 "
        "and abs(g.z - r['loc'][2]) < 0.1, ('loc', r['label'], g)")
    say("    assert abs(j.yaw - r['yaw']) < 0.1, ('yaw', r['label'], j)")
    say("    b = mesh.get_bounds()")
    say("    h = abs(b.box_extent.z) * 2.0 * s")
    say("    print('  %-22s H=%.1f cm  (%.2f m)' % (r['label'], h, h / 100.0))")
    say("# ---- %d actors.  EVERY scale is 1.0: all 19 OBJs are CENTIMETRE-authored," % len(rows))
    say("#      measured per file in _staging/foliage/measurements.json.  The metre-authored")
    say("#      park landmarks sit at actor scale 100 and are NOT in this list. ----")
    say("# ---- The H= line above is the eyeball check: compare it against capsule 164 cm,")
    say("#      parapet 220 cm, lamp head 700 cm, factory wall 900 cm. ----")
    say("# ---- SAVE THE LEVEL BY HAND AFTERWARDS.  THIS DOES NOT SAVE. ----")
    home = plan_home_staging()
    if home:
        say("")
        say("[FOLIAGE] ---------- HOME STAGING (imported into the park folder, NOT placed) ----------")
        for h in home:
            say("[FOLIAGE]   %-22s %-12s %-40s z=%.0f  %s"
                % (h["asset"], h.get("span_cm", ""), h.get("home_zone", ""),
                   h.get("z", 0.0), h.get("note", "")))


# =============================================================================
# main
# =============================================================================
def main_live():
    mode, src = resolve_mode()
    say("")
    say("=" * 118)
    say("ingest_gap_props.py -- MODE=%s  (resolved from %s)" % (mode, src))
    say("=" * 118)
    REPORT.update({
        "mode": mode, "mode_source": src, "destination": DEST, "level": LEVEL,
        "imported": [], "failed": [], "preexisting": [], "prop_failures": [],
        "scale_verdicts": [], "expected_heights": [], "notes": [],
        "manual_steps": [], "controls": {},
    })
    plan = build_plan()
    REPORT["plan"] = {k: v for k, v in plan.items() if k != "assets"}
    say("[FOLIAGE] plan gate: %s%s" % ("PASS" if plan["ok"] else "FAIL",
                                       "" if plan["ok"] else
                                       "  problems=%s" % plan["problems"]))
    REPORT["controls"]["assets"] = prove_asset_instrument()
    REPORT["controls"]["directories"] = prove_directory_instrument()
    say("[FOLIAGE] control assets      : %s" % json.dumps(REPORT["controls"]["assets"]))
    say("[FOLIAGE] control directories : %s" % json.dumps(REPORT["controls"]["directories"]))

    REPORT["folder"] = ensure_destination()
    say("[FOLIAGE] folder: %s" % json.dumps(REPORT["folder"]))
    if not REPORT["folder"]["ok"]:
        say("[FOLIAGE] *** DESTINATION NOT READY.  Refusing to build import tasks: a")
        say("[FOLIAGE] *** partial import is worse than none.")
        REPORT["manual_steps"].append(
            "%s could not be created AND verified.  Create it in the Content Browser, "
            "or enable EditorScriptingUtilities, and re-run." % DEST)

    for rec in plan["assets"]:
        if rec.get("refuse"):
            REPORT["failed"].append((rec["name"], rec["verdict"]))
            continue
        if not REPORT["folder"]["ok"]:
            REPORT["failed"].append((rec["name"], "destination folder not ready"))
            continue
        nm, obj_path = import_obj(rec["name"])
        if obj_path:
            verify(rec["name"], obj_path,
                   {"sx": rec["import_cm"][0], "sy": rec["import_cm"][1], "sz": rec["import_cm"][2]},
                   rec["expected_height_cm"])

    # ---- census + the buried-lamp table --------------------------------------
    census = census_level()
    REPORT["controls"]["census"] = prove_census_instrument(census)
    REPORT["census"] = {"map_checks": census["map_checks"], "actor_count": len(census["roster"]),
                        "by_class": census.get("by_class", {}),
                        "walls": len(census["walls"]), "lamps": len(census["lamps"]),
                        "lights": len(census["lights"]),
                        "roster": census["roster"],
                        "errors": census["errors"][:40]}
    say("[FOLIAGE] ---------- LEVEL CENSUS (full enumeration; find_actors is NOT used) ----------")
    say("[FOLIAGE] map assertions (three independent ways): %s" % json.dumps(census["map_checks"]))
    say("[FOLIAGE] actor_count=%d by_class=%s" % (len(census["roster"]),
                                                   json.dumps(census.get("by_class", {}))))
    say("[FOLIAGE] control census : %s" % json.dumps(REPORT["controls"]["census"]))
    say("[FOLIAGE] wall segments (SM_ParkWall): %d   baseline %d"
        % (len(census["walls"]), len(BASELINE_WALLS)))
    say("[FOLIAGE] lamp fixtures  (SM_Park_Lamp): %d   baseline %d"
        % (len(census["lamps"]), len(BASELINE_LAMPS)))
    say("[FOLIAGE] PointLights                   : %d   baseline %d"
        % (len(census["lights"]), len(BASELINE_LIGHTS)))

    lb = None
    if census["lamps"]:
        got = _lamp_bounds_with_scale(census["lamps"])
        if got:
            lb = got
    table = buried_lamp_table(census if census["roster"] else None, lamp_bounds=lb)
    buried = [r for r in table if r["buried"]]
    REPORT["buried_lamps"] = table
    say("")
    say("[FOLIAGE] ---------- THE %d BURIED LAMPS -- MEASURED, REPORT ONLY ----------" % len(buried))
    say("[FOLIAGE] actor NAME is the key.  The label column is printed for reference ONLY:")
    say("[FOLIAGE] three dumps disagree on it (AAA_Lamp_05 / StaticMeshActor_111 / ParkLamp_N0).")
    if lb:
        say("[FOLIAGE] lamp half-extents %s" % table[0].get("lamp_half_source", "?"))
    say("[FOLIAGE] %-4s %-22s %-24s %7s %7s %5s %7s   %-22s %-6s %s"
        % ("#", "actor NAME", "label (UNRELIABLE)", "x", "y", "yaw", "scale3d",
           "wall actor NAME", "run", "overlap on normal (cm)"))
    for r in table:
        sc = r.get("scale")
        say("[FOLIAGE] %-4s %-22s %-24s %7.1f %7.1f %5.1f %7s   %-22s %-6s %s"
            % ("B" if r["buried"] else "-", r["actor_name"], r["label"],
               r["loc"][0], r["loc"][1], r["yaw"],
               ("%.3f" % sc[0]) if sc else "?",
               r["wall_name"], r["run"], r["overlap_text"]))
    if census["roster"]:
        expect = set(BURIED_EXPECTED)
        gotb = set(r["actor_name"] for r in buried)
        say("[FOLIAGE] baseline buried set (30.09 dedup json): %d  |  measured now: %d"
            % (len(expect), len(gotb)))
        if expect != gotb:
            say("[FOLIAGE] *** SET DRIFT: only-in-baseline=%s  only-measured=%s"
                % (sorted(expect - gotb), sorted(gotb - expect)))
        else:
            say("[FOLIAGE] SET MATCHES the 30.09 baseline exactly.  Nothing moved.")
        plaza = [r for r in table if r["actor_name"] in PLAZA_OK and r["buried"]]
        say("[FOLIAGE] plaza lamps wrongly reported buried: %d (expected 0)"
            % len(plaza))
    say("[FOLIAGE] THIS SCRIPT DOES NOT MOVE ANY LAMP.  The fix is a .umap edit owned by")
    say("[FOLIAGE] an engine lane.  Every lamp and wall above is named by OBJECT PATH so")
    say("[FOLIAGE] that lane can address it without touching a label.")

    say("[FOLIAGE] ---------- SODIUM LIGHTS (read live) ----------")
    for r in census["lights"]:
        say("[FOLIAGE]   %-22s (%9.2f, %9.2f, %8.2f)" % (r["name"], r["loc"][0],
                                                         r["loc"][1], r["loc"][2]))

    report_blocks()
    print_scale_table(plan)
    print_placement_table()
    for s in REPORT["manual_steps"]:
        say("[FOLIAGE] MANUAL: %s" % s)

    path = _write_receipt(REPORT_JSON, REPORT, mode)
    say("[FOLIAGE] wrote %s" % path)
    say("[FOLIAGE] ===== done.  NOTHING WAS PLACED.  Save the assets and the level BY HAND.")
    say("[FOLIAGE] ===== then RELAUNCH and run MODE=VERIFY from a FRESH PROCESS.")
    return 1 if REPORT["failed"] else 0


def _lamp_bounds_with_scale(lamp_rows):
    """Mesh bounds of SM_Park_Lamp x the actor's own scale3d.

    park_census.json carries NO bounds and EMPTY loc/scale for these 11 actors,
    so the half-extents every burial depth depends on have to be read live or
    they stay INHERITED."""
    sm = unreal.load_asset("/Game/Art/Park/%s" % LAMP_MESH)
    if sm is None:
        return None
    try:
        b = sm.get_editor_property("bounds")
        origin = (float(b.origin.x), float(b.origin.y), float(b.origin.z))
        extent = (float(b.box_extent.x), float(b.box_extent.y), float(b.box_extent.z))
    except Exception:                                            # noqa: BLE001
        return None
    scales = [r["scale"] for r in lamp_rows if r.get("scale")]
    if not scales:
        return None
    s = scales[0][0]
    uniform = all(abs(v - s) < 1e-3 for v in scales[0]) and len(scales) == len(lamp_rows)
    return origin, extent, s if uniform else abs(extent[0])


def main_verify():
    """COLD VERIFY -- a FRESH PROCESS after relaunch.

    ⛔ Imports nothing, creates nothing, saves nothing.  In-process import success
    is not evidence; this pass exists so that the only verdict about the import
    is one read by a process that did not do the import."""
    mode, src = resolve_mode()
    say("")
    say("=" * 118)
    say("ingest_gap_props.py -- MODE=%s (resolved from %s) -- COLD VERIFY" % (mode, src))
    say("Imports NOTHING.  This process did not perform the import, so what it reads")
    say("cannot be a stale in-memory object.")
    say("=" * 118)
    out = {"mode": mode, "mode_source": src, "destination": DEST, "level": LEVEL,
           "assets": [], "controls": {}, "problems": []}

    out["controls"]["assets"] = prove_asset_instrument()
    out["controls"]["directories"] = prove_directory_instrument()
    say("[FOLIAGE] control assets      : %s" % json.dumps(out["controls"]["assets"]))
    say("[FOLIAGE] control directories : %s" % json.dumps(out["controls"]["directories"]))
    ok_dir = out["controls"]["directories"].get("ok")

    plan = build_plan()
    say("")
    say("[FOLIAGE] ---------- COLD ASSET TABLE ----------")
    for rec in plan["assets"]:
        path = "%s/%s.%s" % (DEST, rec["name"], rec["name"])
        exists = asset_exists(path)
        sm = unreal.load_asset(path) if exists else None
        row = {"asset": rec["name"], "package": path, "exists": bool(exists),
               "intended_scale": 1.0, "expected_h_cm": rec.get("expected_height_cm"),
               "measured_h_cm": None, "ratio": None, "verdict": ""}
        if sm is None:
            row["verdict"] = "*** MISSING -- %s does not resolve in a FRESH process" % path
            out["problems"].append(row["verdict"])
        else:
            try:
                b = sm.get_editor_property("bounds")
                h = abs(float(b.box_extent.z)) * 2.0
                row["measured_h_cm"] = round(h, 1)
                row["ratio"] = round(h / rec["expected_height_cm"], 4) \
                    if rec.get("expected_height_cm") else None
                row["verdict"] = "OK  height matches the .obj, scale 1.0" \
                    if row["ratio"] and 0.9 <= row["ratio"] <= 1.1 \
                    else "*** MISMATCH ratio %s" % row["ratio"]
                if not (row["ratio"] and 0.9 <= row["ratio"] <= 1.1):
                    out["problems"].append("%s height ratio %s" % (rec["name"], row["ratio"]))
            except Exception as exc:                             # noqa: BLE001
                row["verdict"] = "*** bounds unreadable: %s: %s" % (type(exc).__name__, exc)
                out["problems"].append(row["verdict"])
        out["assets"].append(row)
        say("[FOLIAGE]   %-22s exists=%-5s H=%-8s ratio=%-8s %s"
            % (rec["name"], row["exists"],
               row["measured_h_cm"] if row["measured_h_cm"] else "-",
               row["ratio"] if row["ratio"] else "-", row["verdict"]))

    census = census_level()
    out["controls"]["census"] = prove_census_instrument(census)
    out["census"] = {"map_checks": census["map_checks"], "actor_count": len(census["roster"]),
                     "by_class": census.get("by_class", {}),
                     "walls": len(census["walls"]), "lamps": len(census["lamps"]),
                     "lights": len(census["lights"]),
                     "roster": census["roster"], "errors": census["errors"][:40]}
    say("")
    say("[FOLIAGE] ---------- COLD LEVEL CENSUS ----------")
    say("[FOLIAGE] map assertions: %s" % json.dumps(census["map_checks"]))
    say("[FOLIAGE] actor_count=%d  by_class=%s" % (len(census["roster"]),
                                                    json.dumps(census.get("by_class", {}))))
    say("[FOLIAGE] control census : %s" % json.dumps(out["controls"]["census"]))
    say("[FOLIAGE] walls=%d (baseline 17)   lamps=%d (baseline 11)   lights=%d (baseline 11)"
        % (len(census["walls"]), len(census["lamps"]), len(census["lights"])))
    if out["controls"]["census"].get("ok"):
        if len(census["walls"]) != len(BASELINE_WALLS):
            out["problems"].append("wall count %d != baseline %d"
                                   % (len(census["walls"]), len(BASELINE_WALLS)))
        if len(census["lamps"]) != len(BASELINE_LAMPS):
            out["problems"].append("lamp count %d != baseline %d"
                                   % (len(census["lamps"]), len(BASELINE_LAMPS)))
        if len(census["lights"]) != len(BASELINE_LIGHTS):
            out["problems"].append("PointLight count %d != baseline %d"
                                   % (len(census["lights"]), len(BASELINE_LIGHTS)))
    else:
        say("[FOLIAGE] ⛔ census controls FAILED: the three counts above are INADMISSIBLE, "
            "not zero and not correct.")

    lb = _lamp_bounds_with_scale(census["lamps"]) if census["lamps"] else None
    table = buried_lamp_table(census if census["roster"] else None, lamp_bounds=lb)
    out["buried_lamps"] = table
    say("")
    say("[FOLIAGE] ---------- THE BURIED LAMPS, RE-READ IN A FRESH PROCESS ----------")
    say("[FOLIAGE] REPORT ONLY.  Not moved, not saved.")
    say("[FOLIAGE] %-4s %-22s %-24s %7s %7s %5s %7s   %-22s %-6s %s"
        % ("#", "actor NAME", "label (UNRELIABLE)", "x", "y", "yaw", "scale3d",
           "wall actor NAME", "run", "overlap on normal (cm)"))
    for r in table:
        say("[FOLIAGE] %-4s %-22s %-24s %7.1f %7.1f %5.1f %7s   %-22s %-6s %s"
            % ("B" if r["buried"] else "-", r["actor_name"], r["label"],
               r["loc"][0], r["loc"][1], r["yaw"],
               ("%.3f" % r["scale"][0]) if r.get("scale") else "?",
               r["wall_name"], r["run"], r["overlap_text"]))
        if r["buried"]:
            say("[FOLIAGE]       wall AABB %s  lamp half %s  normal %s  in-masonry %.1f cm"
                % (r["wall_aabb"], r["lamp_half_cm"], r["normal_axis"],
                   r["buried_in_masonry_cm"]))
    if census["roster"]:
        gotb = set(r["actor_name"] for r in table if r["buried"])
        say("[FOLIAGE] baseline buried %d, measured now %d, drift=%s"
            % (len(BURIED_EXPECTED), len(gotb),
               sorted(gotb.symmetric_difference(set(BURIED_EXPECTED))) or "none"))

    if not ok_dir:
        out["problems"].append("destination folder state could not be proven")

    out["verdict"] = "PASS" if not out["problems"] else "PROBLEMS: %d" % len(out["problems"])
    say("")
    say("[FOLIAGE] ---------- COLD VERIFY VERDICT: %s ----------" % out["verdict"])
    for p in out["problems"]:
        say("[FOLIAGE]   %s" % p)
    path = _write_receipt(COLD_JSON, out, mode)
    say("[FOLIAGE] wrote %s" % path)
    return 1 if out["problems"] else 0


def main():
    mode, _src = resolve_mode()
    if mode == "DRY":
        return dry_run()
    import_unreal()
    if mode == "VERIFY":
        return main_verify()
    return main_live()


if __name__ == "__main__":
    # No sys.exit(): under -ExecutePythonScript a SystemExit is an exception the
    # editor reports, and the return code is discarded anyway.  The receipt is
    # the report file plus this output in the log.
    main()
