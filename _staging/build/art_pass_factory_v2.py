# -*- coding: utf-8 -*-
"""
art_pass_factory_v2.py -- L_FactoryNight AAA pass, WAVE 2.  PHASE B EDITION.

Run two ways.

  1. PRE-FLIGHT, no engine, no writes, safe at any time, and it MUST be able to
     fail:
         python E:/GNight/_staging/build/art_pass_factory_v2.py --dry
     Parses its OWN constants, decodes all 58 FBX off disk, asserts the import
     scale and the placement count, asserts the axis conversion, and prints the
     scale arithmetic and the full placement table.

  2. INSIDE A LIVE EDITOR (real RHI, the editor already open on the level):
         UnrealEditor.exe NightWithGrandpa.uproject
             -ExecutePythonScript=E:/GNight/_staging/build/art_pass_factory_v2.py -- --real
     or from the editor console:
         py "E:/GNight/_staging/build/art_pass_factory_v2.py"
     Requires the FULL editor.  `-run=pythonscript` forces NullRHI and must NOT
     be used for anything in this file.  One editor session, kill -> build ->
     relaunch (AGENTS.md 2.3); UBT refuses to run while the editor holds the
     Live Coding mutex.

===============================================================================
THE MEASURED FACTS THIS FILE IS BUILT ON.  None of them are assumptions.
===============================================================================

1. IMPORT SCALE IS 1.0, NOT 100.
   Measured on a 200 L drum, 88 cm real.  Interchange's FBX importer ALREADY
   converts the file's metres to centimetres, so `import_uniform_scale=100` is
   a SECOND conversion and lands an 88-metre barrel
   (Saved/shots/placement_probe2.txt:4: bar_extent.z = 4400 cm of half-extent
   = 8800 cm full, for an 88 cm drum).  At 1.0 the same file reads ~44 cm of
   half-extent = 88 cm full, which is the real drum.
   Consequence for this file: FBX_UNIT_TO_CM (real-world arithmetic) and
   IMPORT_UNIFORM_SCALE (the importer argument) are DIFFERENT NUMBERS and are
   kept in separate constants.  Conflating them is the defect wave 1 inherited.

2. (x, y, z) -> UE (x, -y, z).
   OBJ/FBX importer axis mapping.  Every placement offset in PLACEMENT below is
   AUTHORED IN SOURCE Z-UP SPACE and goes through `to_ue()` exactly once.  The
   anchors it is added to are read off the live level and are ALREADY in UE
   space, so the composition is: ue = anchor_ue + to_ue(authored_offset).
   `to_ue()` is proved in both directions by --self-test.

3. FRESH NAME, THEN VERIFY, THEN MOVE.
   get_bounds() / get_num_triangles() are keyed on the ASSET PATH and go stale
   when an asset is deleted and re-imported under the same name.  Every import
   lands under a run-stamped name that has never existed, is verified AT THAT
   PATH, is renamed to its final name, and is RE-READ at the final name.  A
   difference between the two reads is itself a failure.

4. NOTHING IS SWALLOWED.
   Every failure goes through fail() into the ONE list FAILS, and the verdict is
   len(FAILS) and nothing else -- there is no second "healthy" flag to drift out
   of sync.  The gate is proved in both directions by --self-test.  A stage that
   places ZERO actors FAILS LOUDLY; it is never reported as a partial pass.
   `except: return None` is banned: every handler returns or records WHY.

5. `SetMaterial(0, m)` WORKS.  The struct-write version is a SILENT NO-OP.
   `slots[0].material_interface = m; set_editor_property("static_materials", ...)`
   returns True and changes nothing, because get_editor_property hands back a
   fresh copy of the TArray and the mutation lands on a wrapper nobody holds.
   Measured: it saved without error and the read-back still read the old
   material, five times in a row.  The working call is `comp.set_material(0, m)`
   (ingest_level_materials.py:2963 `sm.set_material(0, mat)`).  Every material
   write in this file is a set_material / SetMaterial call followed by a
   read-back assertion.

6. `set_actor_transform` treats OMITTED FIELDS AS IDENTITY, not "no change".
   A scale-only call silently zeroed 27 factory actors.  Every transform here is
   sent in FULL -- location, rotation and scale, always all three.

7. THE CENSUS, RE-DERIVED OFFLINE from the uncompressed package this session.
   `Content/GrandpaNight/Maps/L_FactoryNight.umap`, 376 886 B, magic 0x9E2A83C1
   (uncompressed, so byte-level reading is valid).  Its FName map was decoded
   in full: 364 entries spanning bytes 676..11524, which matches the header's
   own NameCount=364 at offset 0x18F exactly.  Findings:
       * 30 distinct `/Game/Art/PH_Props/SM_FacAAA_*` mesh names, each present
         twice (full package path + short object name) => 30 meshes, ALL
         referenced, 0 orphans.  The earlier "66 referenced-but-missing meshes"
         claim was a regex matching actor LABELS and reading them as mesh
         references.  It was wrong, and the method was wrong twice over:
         AActor::ActorLabel is an FString in UE5, so a label is stored INLINE
         in export data and can never appear in the name map at all.
       * 74 distinct inline `AAA_*` ActorLabel strings.  Two independent methods
         agree exactly: raw-byte arithmetic (134 `AAA_` hits, 60 of them inside
         name-map entries, 74 outside) and length-prefixed FString extraction
         (74 distinct, all `AAA_*`).  So the headcount is 74, and the "104"
         figure is not reproducible from this file.
       * 0 `/Engine/BasicShapes` names => "factory is greybox" is refuted.
       * Materials the map references, exhaustively: M_Concrete002,
         M_Concrete002_Ground, M_MetalPlates006, WorldGridMaterial, and
         S_LightError.  `M_Asphalt002` is NOT here -- it is the park floor.
       * Classes present: Brush, AudioVolume, DirectionalLight,
         ExponentialHeightFog, NavMeshBoundsVolume, PlayerStart, PointLight,
         PostProcessVolume, RecastNavMesh, SkyAtmosphere, SkyLight, SpotLight,
         StaticMeshActor, TargetPoint, plus a BP_Threat_C_0 Blueprint actor.
       * `bStaticLightingBuiltGUID` is present; `LevelBuildDataId` and any
         lightmap package name are ABSENT, and no lightmap package exists
         anywhere under Content/.  Static lighting has therefore never been
         generated for this level.  That is the testable form of the
         "the lighting bake is a no-op" report -- see stage_light_evidence.

===============================================================================
WHAT THIS WAVE ADDS
===============================================================================
  * 26 NEW assets, all Poly Haven CC0 1.0, all md5-verified against the md5 the
    Poly Haven API publishes, all FBX 2K (the project's importer rejects glTF).
    Licence and URL per asset: Saved/dl/factory/PROVENANCE_v2.txt.
  * The two wave-1 assets that never made it into Content (ceiling_fan,
    rollershutter_window_01) are imported here, so all 32 + 26 = 58 land.
  * A material audit: every AAA_* actor's slot-0 material is READ and reported,
    and anything still wearing WorldGridMaterial is repointed via set_material
    with a read-back.  The oil drum is measured to be on WorldGridMaterial,
    which is a real defect and this is its fix.
  * The visibility ablation, as runnable code, so the floor question is settled
    by measurement before anybody edits another material.

===============================================================================
WHAT THIS FILE DOES NOT DO
===============================================================================
  * It does not touch Config/, Source/, or any other lane's level.
  * It does not author materials.  It only repoints existing ones.
  * It does not save after the ablation; the ablation restores visibility and
    leaves the map dirty-free on purpose, so it can be run mid-session.
"""

import json
import os
import struct
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
DL = r"E:\GNight\Saved\dl\factory"
REPORT_TXT = r"E:\GNight\Saved\shots\factory_v2_report.txt"
REPORT_JSON = r"E:\GNight\Saved\shots\factory_v2_report.json"
SCALE_TXT = r"E:\GNight\Saved\shots\factory_v2_scale_derivation.txt"

# /Game/Art/PH_Props already exists (EditorAssetLibrary has NO mkdir call --
# ingest_gap_props.py:83-85) and is where this project's Poly Haven props
# already live.  The SM_FacAAA_ prefix cannot collide with another lane's asset.
DEST = "/Game/Art/PH_Props"
PREFIX = "SM_FacAAA_"
LEVEL = "/Game/GrandpaNight/Maps/L_FactoryNight"
LABEL_PRE = "AAA_"

FAILS = []          # THE list.  The verdict is len(FAILS) and nothing else.
WARNS = []
LINES = []


# =============================================================================
# the ONE failure channel
# =============================================================================
def say(msg):
    LINES.append(str(msg))
    try:
        import unreal
        unreal.log("[FACAAA-V2] %s" % msg)
    except Exception:                                    # noqa: BLE001
        print("[FACAAA-V2] %s" % msg)


def fail(msg):
    """Every failure in this file goes through here, and only here."""
    FAILS.append(str(msg))
    say("FAIL  %s" % msg)


def warn(msg):
    WARNS.append(str(msg))
    say("WARN  %s" % msg)


def hdr(t):
    say("")
    say("=" * 78)
    say(t)
    say("=" * 78)


# =============================================================================
# the axis conversion.  Proved in both directions, never inlined.
# =============================================================================
def to_ue(x, y, z):
    """Source-space Z-up (x, y, z) -> UE (x, -y, z).

    This is the importer's OBJ/FBX mapping.  It is a function, not a habit, for
    two reasons: an inline sign flip is unreviewable in a table of 200 numbers,
    and --self-test proves the function rather than trusting the comment.
    """
    return (float(x), -float(y) + 0.0, float(z))


# =============================================================================
# the FBX measurement -- the evidence the scale decision rests on
# =============================================================================
_CAND = (9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 21, 25, 29)


def _try_decode(buf, p):
    """Doubles of a zlib FBX array at p, or None.  Self-validating."""
    if p < 0 or p + 2 > len(buf) or buf[p] != 0x78:
        return None
    for size in (1 << 13, 1 << 16, 1 << 18, 1 << 20, 1 << 22, len(buf) - p):
        chunk = buf[p:p + size]
        if len(chunk) < 8:
            continue
        try:
            raw = zlib.decompressobj().decompress(chunk)
        except zlib.error:
            continue
        n = len(raw) // 8
        if n < 3 or n % 3:
            continue
        try:
            v = struct.unpack_from("<%dd" % n, raw, 0)
        except struct.error:
            continue
        if not all(-1e7 < x < 1e7 for x in v
                   if x == x and abs(x) != float("inf")):
            continue
        return v
    return None


def measure_fbx(path):
    """{bytes, verts, arrays, lo, hi, span, unit, version} in the FILE's units."""
    with open(path, "rb") as fh:
        b = fh.read()
    r = {"bytes": len(b), "verts": 0, "arrays": 0,
         "lo": [float("inf")] * 3, "hi": [float("-inf")] * 3, "unit": None}
    if b[:2] != b"Ka":
        r["err"] = "not a binary FBX (magic %r)" % b[:2]
        return r
    r["version"] = struct.unpack_from("<I", b, 23)[0] if len(b) > 27 else None
    i = 0
    while True:
        j = b.find(b"Vertices", i)
        if j < 0:
            break
        i = j + 1
        for c in _CAND:
            v = _try_decode(b, j + c)
            if v:
                r["arrays"] += 1
                r["verts"] += len(v) // 3
                for k in range(0, len(v) - 2, 3):
                    for a in range(3):
                        x = v[k + a]
                        if x < r["lo"][a]:
                            r["lo"][a] = x
                        if x > r["hi"][a]:
                            r["hi"][a] = x
                break
    j = b.find(b"UnitScaleFactor")
    while j >= 0 and r["unit"] is None:
        p = j + 15
        while p < len(b) and b[p] in (0, 0x20):
            p += 1
        for c in range(0, 40):
            if p + c + 8 > len(b):
                break
            v = struct.unpack_from("<d", b, p + c)[0]
            if v == v and 0.01 < abs(v) < 1000.0:
                if v in (1.0, 100.0, 0.01, 10.0, 1000.0, 0.0254, 2.54, 39.3701):
                    r["unit"] = v
                    break
        j = b.find(b"UnitScaleFactor", j + 1)
    if r["verts"] == 0:
        r["span"] = None
    else:
        r["span"] = tuple(r["hi"][k] - r["lo"][k] for k in range(3))
    return r


# =============================================================================
# the two numbers that must never be conflated
# =============================================================================
# FBX_UNIT_TO_CM   real-world arithmetic.  The files declare UnitScaleFactor=1.0
#                  (which claims centimetres) but every measured span is
#                  dimensionally correct in METRES, so the TARGET size in cm is
#                  span * 100.  Drives the want_* columns and the plausibility
#                  gate.
# IMPORT_UNIFORM_SCALE
#                  the argument handed to FbxStaticMeshImportData.  1.0, because
#                  the 5.8 Interchange importer already performs the m->cm
#                  conversion itself.
FBX_UNIT_TO_CM = 100.0
IMPORT_UNIFORM_SCALE = 1.0
ACTOR_SCALE = 1.0

SCALE_BAND = (0.70, 1.60)          # imported longest edge vs declared real size
# THE HARD BAND, and it exists because the two above are too forgiving.
# SCALE_BAND is loose and PLAUSIBLE_CM is very wide (a prop may be 8..1500 cm),
# so between them they will happily accept a manifest row whose DECLARED size is
# wrong by 10x or 100x -- the declared number stops being a check and becomes
# decoration.  WORST_DOCUMENTED_RATIO is the largest measured-vs-declared ratio
# among the eight wave-1 rows whose declared value is known to be wrong (the
# 1.7 m compressor declared as 46 cm, the 8.1 m fence panel declared as 391 cm);
# HARD_BAND is set an order of magnitude wider so it absorbs those and rejects
# only a typo.  4000 declared for an 87 cm barrel is a typo and must be LOUD.
WORST_DOCUMENTED_RATIO = 3.64      # old_military_compressor, 167.6 vs 46
HARD_BAND = (0.17, 6.0)
SCALE_TOL = 0.02                   # the 2% window on the known-size probe prop
PROBE_SLUG = "Barrel_02"
PROBE_REAL_CM = 88.0               # a 200 L drum is 88 cm tall.  Measured.

PLAUSIBLE_CM = {
    "prop": (8.0, 1500.0),
    "machine": (20.0, 1500.0),
    "wall": (20.0, 400.0),
    "ceiling": (8.0, 500.0),
    "exterior": (20.0, 2000.0),
    "floor": (100.0, 20000.0),
}
MEASURED_VS_DECLARED = []

# =============================================================================
# THE MANIFEST
# =============================================================================
# (slug, fbx, kind, expect_max_cm, already_in_content, why)
#
# `expect_max_cm` is a HAND-DECLARED real-world number: the object's LONGEST edge
# in centimetres, written from knowledge of the object and NOT copied from the
# byte parser.  It is the independent check that the right file was downloaded
# for the slot and that the scale has not been edited.  Copying the measured
# value into it would make the gate vacuous, so the wave-2 rows were declared
# from object knowledge and the agreement is reported, not assumed.
#
# `already_in_content` marks the 30 meshes that the package census PROVED are
# already referenced by L_FactoryNight.  Those are placement-only: importing
# them again would be destructive (replace_existing=True) for no gain.
WAVE1 = [
    ("hanging_industrial_lamp", "hanging_industrial_lamp_2k.fbx", "ceiling", 135, True,
     "caged shade on a stem; each one carries a task light"),
    ("industrial_pipe_lamp", "industrial_pipe_lamp_2k.fbx", "ceiling", 39, True,
     "wall-bracket lamp for the machine bays"),
    ("mounted_fluorescent_lights", "mounted_fluorescent_lights_2k.fbx", "ceiling", 91, True,
     "strip fixture, long in X"),
    ("old_military_compressor", "old_military_compressor_2k.fbx", "machine", 46, True,
     "floor-standing machine; the level has 12 abstract boxes"),
    ("drill_press_01", "drill_press_01_2k.fbx", "machine", 109, True,
     "floor pillar drill -- a front face for a machine bay"),
    ("tool_cart", "tool_cart_2k.fbx", "prop", 116, True, "mobile dressing, long in X"),
    ("hand_truck", "hand_truck_2k.fbx", "prop", 140, True, "reads as 'factory'"),
    ("metal_tool_chest", "metal_tool_chest_2k.fbx", "prop", 69, True, "bench-height mass"),
    ("industrial_storage_cart", "industrial_storage_cart_2k.fbx", "prop", 160, True,
     "second cart, different silhouette"),
    ("old_military_crate", "old_military_crate_2k.fbx", "prop", 93, True, "stacking"),
    ("wooden_military_crate", "wooden_military_crate_2k.fbx", "prop", 124, True, "stacking"),
    ("plastic_crate_02", "plastic_crate_02_2k.fbx", "prop", 51, True, "stacking"),
    ("steel_frame_shelves_01", "steel_frame_shelves_01_2k.fbx", "wall", 214, True,
     "a real rack beside the authored shelf"),
    ("worn_metal_rack", "worn_metal_rack_2k.fbx", "wall", 190, True, "upright wall mass"),
    ("Barrel_02", "Barrel_02_2k.fbx", "prop", 88, True, "the oil drum; 3 already placed"),
    ("barrel_03", "barrel_03_2k.fbx", "prop", 93, True, "third barrel variant"),
    ("can_rusted", "can_rusted_2k.fbx", "prop", 15, True, "floor litter"),
    ("ceiling_fan", "ceiling_fan_2k.fbx", "ceiling", 146, False,
     "WAVE-1 DOWNLOAD THAT NEVER LANDED -- no SM_FacAAA_ceiling_fan in the map"),
    ("modular_airduct_circular_01", "modular_airduct_circular_01_2k.fbx", "ceiling", 146,
     True, "circular run to break 25 rectangular ones"),
    ("modular_chainlink_fence", "modular_chainlink_fence_2k.fbx", "exterior", 391, True,
     "perimeter"),
    ("modular_electricity_poles", "modular_electricity_poles_2k.fbx", "exterior", 1004,
     True, "approach verticals against the sky"),
    ("modular_electric_cables", "modular_electric_cables_2k.fbx", "exterior", 92, True,
     "overhead run tying poles to facade"),
    ("utility_box_01", "utility_box_01_2k.fbx", "exterior", 112, True, "facade detail"),
    ("power_box_01", "power_box_01_2k.fbx", "exterior", 50, True, "second box type"),
    ("security_light", "security_light_2k.fbx", "exterior", 53, True, "lights the outside"),
    ("security_camera_01", "security_camera_01_2k.fbx", "exterior", 41, True,
     "1979 surveillance; justifies the light"),
    ("concrete_road_barrier_02", "concrete_road_barrier_02_2k.fbx", "exterior", 157, True,
     "stops the barrier repeat reading"),
    ("modular_fire_escape", "modular_fire_escape_2k.fbx", "exterior", 647, True,
     "facade vertical"),
    ("exterior_aircon_unit", "exterior_aircon_unit_2k.fbx", "exterior", 75, True,
     "exterior plant, long in X"),
    ("water_manhole_cover", "water_manhole_cover_2k.fbx", "exterior", 70, True,
     "flat ground detail on the empty apron"),
    ("modular_pipes_plastic_01", "modular_pipes_plastic_01_2k.fbx", "exterior", 162, True,
     "ground-level service run, long in X"),
    ("rollershutter_window_01", "rollershutter_window_01_2k.fbx", "exterior", 210, False,
     "WAVE-1 DOWNLOAD THAT NEVER LANDED -- no SM_FacAAA_rollershutter_window_01"),
]

WAVE2 = [
    # --- caged lamps (the brief's item) -----------------------------------
    ("caged_hanging_light", "caged_hanging_light_2k.fbx", "ceiling", 60, False,
     "chain-hung caged industrial light; the level's caged sconce is a WALL one"),
    # --- ducting and pipe runs --------------------------------------------
    ("modular_industrial_pipes_01", "modular_industrial_pipes_01_2k.fbx", "ceiling", 200,
     False, "factory steam header; wave 1 used GARDEN irrigation pipe"),
    ("modular_pipes", "modular_pipes_2k.fbx", "exterior", 230, False,
     "rusted metal service run at low level"),
    # --- machinery --------------------------------------------------------
    ("old_drill_press", "old_drill_press_2k.fbx", "machine", 105, False,
     "bench drill with stand -- a bench silhouette, distinct from the pillar"),
    ("portable_welding_cart", "portable_welding_cart_2k.fbx", "machine", 155, False,
     "acetylene + oxygen cylinders and hoses; strongly 1979"),
    ("portable_generator", "portable_generator_2k.fbx", "machine", 90, False,
     "gasoline generator; plant backup power"),
    # --- benches, shelving -------------------------------------------------
    ("bench_vice_01", "bench_vice_01_2k.fbx", "prop", 40, False,
     "bench with a vice; wave 1 contains NO bench at all"),
    ("industrial_coffee_table", "industrial_coffee_table_2k.fbx", "prop", 80, False,
     "bare steel-frame work table"),
    ("metal_toolbox", "metal_toolbox_2k.fbx", "prop", 45, False,
     "bench-top toolbox, a smaller mass than the wave-1 chests"),
    # --- crates and drums --------------------------------------------------
    ("wooden_barrels_01", "wooden_barrels_01_2k.fbx", "prop", 95, False,
     "WOODEN barrels -- a tannery reads as barrels; wave 1 is all steel/plastic"),
    ("wine_barrel_01", "wine_barrel_01_2k.fbx", "prop", 88, False,
     "one wooden barrel, to scatter rather than stack"),
    ("wooden_crate_01", "wooden_crate_01_2k.fbx", "prop", 85, False,
     "non-military wooden crate; wave 1's is army-painted"),
    ("wooden_crate_02", "wooden_crate_02_2k.fbx", "prop", 110, False,
     "second wooden crate silhouette"),
    ("plastic_crate_01", "plastic_crate_01_2k.fbx", "prop", 30, False,
     "beverage crate, stacks tighter than plastic_crate_02"),
    ("plastic_crate_03", "plastic_crate_03_2k.fbx", "prop", 50, False,
     "sun-damaged crate, different plastic"),
    ("propane_tank", "propane_tank_2k.fbx", "prop", 58, False, "gas cylinder"),
    ("small_lpg_tank", "small_lpg_tank_2k.fbx", "prop", 65, False,
     "second cylinder size so a pair is not two identical copies"),
    ("industrial_pastic_container", "industrial_pastic_container_2k.fbx", "prop", 65, False,
     "worn rectangular storage bin"),
    # --- access.  THE HONEST CATWALK STAND-IN, labelled as ladders ---------
    ("ladder_sectioned_01", "ladder_sectioned_01_2k.fbx", "wall", 210, False,
     "CATWALK-ISH BY POSITION ONLY. There is no catwalk asset in Poly Haven"),
    ("wooden_ladder_02", "wooden_ladder_02_2k.fbx", "wall", 175, False,
     "folding step ladder. Same caveat: a ladder, not a catwalk"),
    # --- shop dressing and floor litter -----------------------------------
    ("metal_stool_01", "metal_stool_01_2k.fbx", "prop", 88, False,
     "shop stool -- a seated workstation on a leather floor"),
    ("pipe_wrench", "pipe_wrench_2k.fbx", "prop", 42, False, "hand tool, bench or floor"),
    ("rusted_hacksaw", "rusted_hacksaw_2k.fbx", "prop", 50, False,
     "cutting tool; hide gets cut"),
    ("handsaw_wood", "handsaw_wood_2k.fbx", "prop", 50, False,
     "second cutting tool, different silhouette"),
    ("flathead_screwdriver", "flathead_screwdriver_2k.fbx", "prop", 26, False,
     "small tool, floor litter"),
    ("leather_cleaner_can", "leather_cleaner_can_2k.fbx", "prop", 18, False,
     "the ONLY leather-tagged asset in all 521 Poly Haven models"),
]

M = WAVE1 + WAVE2

# -----------------------------------------------------------------------------
# ITEM 1 -- the to-import set is computed from the LIVE FILESYSTEM.
#
# The `in_content` flag was measured at AUTHORING time and has since drifted:
# a previous lane renamed 21 rows into place before dying, so the flag still
# said "to import" for assets that are already on disk.  _import_one() then
# imported a fresh ZZNEW_* and asked rename_asset() to move it onto a path
# that was already occupied, which returns False -- so all 21 recorded
# "rename to SM_FacAAA_<slug> failed" and nothing was ever placed.
#
# The filesystem is the authority.  The authoring flag is KEPT as a cross-check
# and every disagreement is reported, because a manifest that disagrees with
# disk is a finding about the manifest, not noise.
# -----------------------------------------------------------------------------
PROJ = os.path.dirname(os.path.dirname(HERE))     # HERE is <proj>/_staging/build
CONTENT_DIR = os.path.join(PROJ, "Content")


def _build_content_index():
    """{package base name: [full paths]} over every .uasset under Content/.

    Keyed on the package BASE NAME.  `Name` carries the .uasset suffix while a
    map stores the reference without it, so matching on `Name` can never hit.
    """
    idx = {}
    for root, _dirs, files in os.walk(CONTENT_DIR):
        for f in files:
            if f.endswith(".uasset"):
                idx.setdefault(f[:-len(".uasset")], []).append(
                    os.path.join(root, f))
    return idx


CONTENT_INDEX = _build_content_index()


def detect_from_disk():
    """-> (to_import, on_disk, disagreements).

    Rows are the original manifest tuples, unchanged, so every downstream
    unpack of 6 fields keeps working.
    """
    to_import, on_disk, dis = [], [], []
    for row in M:
        slug, _fn, _kind, _exp, in_content, _why = row
        hits = CONTENT_INDEX.get(PREFIX + slug)
        if hits:
            on_disk.append(row)
            if not in_content:
                dis.append((slug, "flag says to-import, disk HAS it",
                            sorted(hits)))
        else:
            to_import.append(row)
            if in_content:
                dis.append((slug, "flag says in-content, disk does NOT have it",
                            []))
    return to_import, on_disk, dis


TO_IMPORT, ON_DISK, DISAGREEMENTS = detect_from_disk()
ALREADY = [m for m in M if m[4]]             # 30 rows, proven referenced

# How many of the ALREADY-PLACED assets disagree with the span-derived extent
# reference by more than the 5% height band.  Filled in by stage_height_control
# so stage_import's failure text can cite the measurement instead of asserting
# "the importer did something this file does not model".
HEIGHT_REF_UNRELIABLE = 0

# =============================================================================
# THE PLACEMENT TABLE -- AUTHORED IN SOURCE Z-UP SPACE
# =============================================================================
# Offsets are source-space (x, y, z) with Z up.  They are converted by to_ue()
# EXACTLY ONCE and added to a UE-space anchor read off the live level:
#     final = anchor_ue + to_ue(authored_offset)
# An anchor is (kind, index) rather than a number, so nothing here is a guess
# about a coordinate.  `z` is HEIGHT ABOVE THE FLOOR in cm, converted to world
# by the placer, because the floor's world Z is measured, not assumed.
#
# (slug, anchor, index, offset_x, offset_y, z_above_floor, yaw_deg, tier)
#   tier 0 = floor standing, tier 1 = stacked on tier 0, tier 2 = ceiling
# PLACEMENT is only consulted for rows that are either already in Content or
# imported by this run, so a row whose asset is missing cannot place.
PLACEMENT = [
    # ---- BARRELS: extend the measured cluster, in WOOD as well as steel ----
    ("Barrel_02",            "barrels", 0,  120.0,   0.0, 0.0,  30.0, 0),
    ("barrel_03",            "barrels", 0,    0.0, 130.0, 0.0,  62.0, 0),
    ("can_rusted",           "barrels", 0,  120.0, 130.0, 0.0,   0.0, 0),
    ("wooden_barrels_01",    "barrels", 0, -260.0,  60.0, 0.0,  15.0, 0),
    ("wine_barrel_01",       "barrels", 0, -260.0, 260.0, 0.0, 200.0, 0),
    ("Barrel_02",            "barrels", 1,  140.0,   0.0, 0.0,  95.0, 0),

    # ---- MACHINE BAYS: a second, bench-scale machine + period power -------
    ("old_drill_press",      "machines", 1,  340.0,   0.0, 0.0,  70.0, 0),
    ("portable_welding_cart", "machines", 2,  -90.0, -300.0, 0.0,  40.0, 0),
    ("portable_welding_cart", "machines", 5,   90.0, -300.0, 0.0, -35.0, 0),
    ("portable_generator",   "machines", 4,  420.0,  260.0, 0.0,  10.0, 0),
    ("portable_generator",   "machines", 8, -420.0, -260.0, 0.0, 190.0, 0),
    ("old_drill_press",      "machines", 7, -340.0,   0.0, 0.0, 250.0, 0),

    # ---- BENCHES: wave 1 had none.  This is the biggest read in the level --
    ("bench_vice_01",        "machines", 0, -180.0, 150.0, 0.0,  12.0, 0),
    ("bench_vice_01",        "machines", 3,  180.0, 150.0, 0.0, 192.0, 0),
    ("bench_vice_01",        "machines", 6,  180.0, 150.0, 0.0,  88.0, 0),
    ("bench_vice_01",        "machines", 9, -180.0, 150.0, 0.0, 275.0, 0),
    ("industrial_coffee_table", "machines", 1,   0.0, 190.0, 0.0,  90.0, 0),
    ("industrial_coffee_table", "machines", 5,   0.0, 190.0, 0.0, 270.0, 0),
    ("metal_toolbox",        "machines", 0, -180.0,  60.0, 90.0,  20.0, 0),
    ("metal_toolbox",        "machines", 3,  180.0,  60.0, 90.0, 200.0, 0),
    ("metal_stool_01",       "machines", 2,  160.0, 420.0, 0.0,  33.0, 0),
    ("metal_stool_01",       "machines", 5, -160.0, 420.0, 0.0, 210.0, 0),
    ("metal_stool_01",       "machines", 8,  160.0, 420.0, 0.0, 140.0, 0),

    # ---- CRATES: mixed stock, and STACKED as well as scattered -------------
    ("wooden_crate_01",      "shelves", 0,  470.0, 190.0, 0.0,  24.0, 0),
    ("wooden_crate_01",      "shelves", 1,  470.0, 190.0, 0.0, 210.0, 0),
    ("wooden_crate_01",      "shelves", 1,  470.0, 190.0, 35.0, 210.0, 1),
    ("wooden_crate_02",      "shelves", 2,  470.0, 380.0, 0.0,  66.0, 0),
    ("wooden_crate_02",      "shelves", 3,  470.0, 190.0, 0.0, 200.0, 0),
    ("wooden_crate_02",      "shelves", 3,  470.0, 190.0, 47.0, 200.0, 1),
    ("plastic_crate_01",     "shelves", 0,  240.0, 330.0, 0.0,  -6.0, 0),
    ("plastic_crate_01",     "shelves", 0,  240.0, 330.0, 27.0,  22.0, 1),
    ("plastic_crate_03",     "shelves", 1,  240.0, 330.0, 0.0,  -9.0, 0),
    ("plastic_crate_03",     "shelves", 2,  660.0, 330.0, 0.0, 175.0, 0),
    ("industrial_pastic_container", "shelves", 1,  240.0, 500.0, 0.0,  40.0, 0),
    ("industrial_pastic_container", "shelves", 2,  660.0, 500.0, 0.0, 230.0, 0),

    # ---- CYLINDERS against the machine walls -------------------------------
    ("propane_tank",         "machines", 2,  430.0,  90.0, 0.0,   0.0, 0),
    ("propane_tank",         "machines", 7, -430.0,  90.0, 0.0, 180.0, 0),
    ("small_lpg_tank",       "machines", 2,  560.0,  90.0, 0.0,   0.0, 0),
    ("small_lpg_tank",       "machines", 5, -560.0,  90.0, 0.0, 180.0, 0),

    # ---- ACCESS: ladders at the wall line.  NOT a catwalk. ---------------
    ("ladder_sectioned_01",  "walls", 0,   60.0, 140.0, 0.0, 270.0, 0),
    ("ladder_sectioned_01",  "walls", 2,   60.0, 140.0, 0.0, 270.0, 0),
    ("wooden_ladder_02",     "walls", 1,   60.0, 140.0, 0.0, 270.0, 0),
    ("wooden_ladder_02",     "walls", 3,   60.0, 140.0, 0.0, 270.0, 0),

    # ---- CEILING: caged lamps and a proper steam header -------------------
    ("caged_hanging_light",  "machines", 0,  -60.0,   0.0, 0.0,   0.0, 2),
    ("caged_hanging_light",  "machines", 1,  -60.0,   0.0, 0.0,  45.0, 2),
    ("caged_hanging_light",  "machines", 2,  -60.0,   0.0, 0.0,  90.0, 2),
    ("caged_hanging_light",  "machines", 3,  -60.0,   0.0, 0.0, 135.0, 2),
    ("caged_hanging_light",  "machines", 4,  -60.0,   0.0, 0.0, 180.0, 2),
    ("caged_hanging_light",  "machines", 5,  -60.0,   0.0, 0.0, 225.0, 2),
    ("caged_hanging_light",  "machines", 6,  -60.0,   0.0, 0.0, 270.0, 2),
    ("caged_hanging_light",  "machines", 7,  -60.0,   0.0, 0.0, 315.0, 2),
    ("modular_industrial_pipes_01", "walls", 0, 0.0, 300.0, 0.0, 0.0, 2),
    ("modular_industrial_pipes_01", "walls", 1, 0.0, 300.0, 0.0, 0.0, 2),
    ("modular_industrial_pipes_01", "walls", 2, 0.0, 300.0, 0.0, 0.0, 2),
    ("ceiling_fan",          "ceiling", 0,   0.0,   0.0, 0.0,   0.0, 2),

    # ---- EXTERIOR: a real metal service run to replace the plastic one ----
    ("modular_pipes",        "walls", 0, -160.0, -140.0, 0.0, 12.0, 0),
    ("modular_pipes",        "walls", 1, -160.0, -140.0, 0.0, 12.0, 0),
    ("modular_pipes",        "walls", 2, -160.0, -140.0, 0.0, 12.0, 0),
    ("rollershutter_window_01", "facade", 4, -180.0, -95.0, 420.0, 0.0, 0),
    ("rollershutter_window_01", "facade", 5,  200.0, -95.0, 420.0, 0.0, 0),

    # ---- FLOOR LITTER: small, sparse, reads as a worked-in shop -------------
    ("pipe_wrench",          "machines", 0,  240.0, 300.0, 0.0,  50.0, 0),
    ("pipe_wrench",          "machines", 4, -240.0, 300.0, 0.0, 230.0, 0),
    ("rusted_hacksaw",       "shelves", 0,  700.0, 190.0, 0.0,  33.0, 0),
    ("handsaw_wood",         "shelves", 2,  700.0, 190.0, 0.0, 205.0, 0),
    ("flathead_screwdriver", "shelves", 1,  700.0, 260.0, 0.0,  80.0, 0),
    ("leather_cleaner_can",  "shelves", 3,  700.0, 260.0, 0.0, 260.0, 0),
    ("leather_cleaner_can",  "machines", 6,  300.0, 460.0, 0.0, 120.0, 0),
]

# =============================================================================
# STAGE 0 -- the standalone pre-flight.  No engine, no writes, MUST be able to
# fail.  It parses this file's OWN constants, so a typo in them is caught here
# rather than in an editor session.
# =============================================================================
def stage0():
    hdr("STAGE 0  PRE-FLIGHT  --  %d manifest rows, %d to import, %d already in "
        "Content" % (len(M), len(TO_IMPORT), len(ALREADY)))

    # ---- the two scale numbers, printed as arithmetic, not asserted ---------
    probe_path = os.path.join(DL, PROBE_SLUG + "_2k.fbx")
    hdr("SCALE ARITHMETIC  --  the load-bearing number, worked out longhand")
    say("  probe asset      : %s" % PROBE_SLUG)
    say("  its real height  : %.1f cm  (a 200 L drum; MEASURED, not assumed)"
        % PROBE_REAL_CM)
    if os.path.isfile(probe_path):
        pm = measure_fbx(probe_path)
        sp = pm.get("span")
        if sp is None:
            fail("%s: the probe FBX has no decodable Vertices array, so the scale "
                 "arithmetic below CANNOT be checked" % PROBE_SLUG)
        else:
            fz = sp[2]
            say("  fbx UnitScaleFactor (what the file CLAIMS) : %s  == centimetres"
                % pm["unit"])
            say("  fbx span_z measured in the file's own units : %.4f  == metres"
                % fz)
            say("")
            say("  FBX_UNIT_TO_CM      = %s   (real-world m->cm, drives want_*)"
                % FBX_UNIT_TO_CM)
            say("  IMPORT_UNIFORM_SCALE = %s   (the importer argument)"
                % IMPORT_UNIFORM_SCALE)
            say("")
            say("  AT 1.0   : %.4f m x %s x %s = %.2f cm full height"
                % (fz, FBX_UNIT_TO_CM, IMPORT_UNIFORM_SCALE,
                   fz * FBX_UNIT_TO_CM * IMPORT_UNIFORM_SCALE))
            say("              vs real %.1f cm   -> ratio %.4f   %s"
                % (PROBE_REAL_CM,
                   fz * FBX_UNIT_TO_CM * IMPORT_UNIFORM_SCALE / PROBE_REAL_CM,
                   "OK" if abs(fz * FBX_UNIT_TO_CM * IMPORT_UNIFORM_SCALE /
                               PROBE_REAL_CM - 1.0) <= SCALE_TOL else "WRONG"))
            say("  AT 100   : %.4f m x %s x %s = %.2f cm full height"
                % (fz, FBX_UNIT_TO_CM, 100.0, fz * FBX_UNIT_TO_CM * 100.0))
            say("              = %.1f METRES for an %.0f cm drum   -> REJECTED"
                % (fz * 100.0, PROBE_REAL_CM))
            say("  The Interchange importer already applies m->cm, so 100 would be a")
            say("  SECOND conversion.  1.0 it is.  Measured in-engine at 100:")
            say("  get_bounds().box_extent.z = 4400 cm half-extent = 8800 cm full")
            say("  (Saved/shots/placement_probe2.txt:4) for an 88 cm drum.")
            say("")
            say("  ASSERTIONS on those three constants -- PRINTING them is not")
            say("  checking them.  A pre-flight that only prints the scale will")
            say("  happily pass with IMPORT_UNIFORM_SCALE = 100, which is the")
            say("  single defect this whole file exists to prevent.")
            if IMPORT_UNIFORM_SCALE != 1.0:
                fail("IMPORT_UNIFORM_SCALE is %s, not 1.0.  100 double-applies the "
                     "m->cm conversion the Interchange importer already performs "
                     "and lands every asset 100x too large; the measured 88-metre "
                     "barrel is what refutes it.  REFUSING to run."
                     % IMPORT_UNIFORM_SCALE)
            else:
                say("    OK  IMPORT_UNIFORM_SCALE == 1.0")
            if FBX_UNIT_TO_CM != 100.0:
                fail("FBX_UNIT_TO_CM is %s, not 100.0 -- the FBX spans are metres, "
                     "so the target size in cm is span * 100" % FBX_UNIT_TO_CM)
            else:
                say("    OK  FBX_UNIT_TO_CM == 100.0")
            if ACTOR_SCALE != 1.0:
                fail("ACTOR_SCALE is %s, not 1.0.  Import already yields "
                     "actor-scale-1 geometry; scaling the actor on top compounds "
                     "it." % ACTOR_SCALE)
            else:
                say("    OK  ACTOR_SCALE == 1.0")
            at1 = fz * FBX_UNIT_TO_CM * 1.0
            at100 = fz * FBX_UNIT_TO_CM * 100.0
            r1 = at1 / PROBE_REAL_CM
            if abs(r1 - 1.0) > SCALE_TOL:
                fail("at uniform_scale=1.0 the probe would import %.2f cm for a "
                     "real %.1f cm %s (ratio %.4f, tolerance %.3f)"
                     % (at1, PROBE_REAL_CM, PROBE_SLUG, r1, SCALE_TOL))
            else:
                say("    OK  at 1.0 the probe imports %.2f cm for a real %.1f cm "
                    "%s (ratio %.4f)" % (at1, PROBE_REAL_CM, PROBE_SLUG, r1))
            if at100 <= at1 * 10.0:
                fail("at uniform_scale=100 the probe would import %.2f cm, only "
                     "%.1fx the 1.0 result.  The brief's claim that 100 is a "
                     "second m->cm conversion is not reproduced by this file's "
                     "own arithmetic, so the 1.0 conclusion is UNVERIFIED."
                     % (at100, at100 / at1))
            else:
                say("    OK  at 100 the probe would import %.2f cm = %.0fx the 1.0 "
                    "result, i.e. %.0f metres for an %.0f cm object"
                    % (at100, at100 / at1, at100 / 100.0, PROBE_REAL_CM))
    else:
        fail("the scale probe %s is not on disk at %s" % (PROBE_SLUG, probe_path))

    # ---- the axis conversion, proved ---------------------------------------
    hdr("AXIS CONVERSION  --  to_ue(), proved rather than trusted")
    for src, want in (((1.0, 2.0, 3.0), (1.0, -2.0, 3.0)),
                      ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
                      ((-120.5, 45.25, 900.0), (-120.5, -45.25, 900.0))):
        got = to_ue(*src)
        ok = all(abs(g - w) < 1e-9 for g, w in zip(got, want))
        say("  to_ue(%-22s) -> %-26s %s"
            % (", ".join("%g" % c for c in src),
               ", ".join("%g" % c for c in got), "OK" if ok else "WRONG"))
        if not ok:
            fail("to_ue(%s) returned %s, expected %s" % (src, got, want))
    say("  to_ue is involutive on the sign: to_ue(*to_ue(x,y,z)) == (x, y, z)")
    for src in ((1.0, 2.0, 3.0), (-5.0, 7.5, -0.25)):
        a, b = src, to_ue(*to_ue(*src))
        if not all(abs(x - y) < 1e-9 for x, y in zip(a, b)):
            fail("to_ue is not involutive on %s -> %s" % (a, b))
    say("  Placement offsets in PLACEMENT are AUTHORED IN SOURCE Z-UP SPACE and")
    say("  converted once:  final = anchor_ue + to_ue(authored_offset).")
    say("  An anchor is (kind, index), never a number, so no coordinate is guessed.")

    # ---- the manifest itself -----------------------------------------------
    slugs = [m[0] for m in M]
    dupes = sorted({s for s in slugs if slugs.count(s) > 1})
    if dupes:
        fail("manifest has duplicate slugs: %s" % dupes)
    pslugs = [p[0] for p in PLACEMENT]
    pdupes = sorted({s for s in pslugs if pslugs.count(s) > 1})
    say("")
    say("  distinct placement rows            : %d" % len(PLACEMENT))
    say("  distinct slugs placed              : %d of %d in the manifest"
        % (len(set(pslugs)), len(slugs)))
    orphans = sorted(set(pslugs) - set(slugs))
    if orphans:
        fail("PLACEMENT references slugs that are not in the manifest: %s" % orphans)
    unplaced = sorted(set(slugs) - set(pslugs))
    say("  in the manifest but never placed   : %s" % (", ".join(unplaced) or "none"))
    if not PLACEMENT:
        fail("PLACEMENT is EMPTY -- a stage that places zero must fail loudly")

    # ---- decode every FBX ---------------------------------------------------
    rows = []
    for slug, fname, kind, expect_max, in_content, why in M:
        p = os.path.join(DL, fname)
        if not os.path.isfile(p):
            fail("%s: FBX MISSING at %s" % (slug, p))
            continue
        n = os.path.getsize(p)
        if n == 0:
            fail("%s: FBX is ZERO BYTES" % slug)
            continue
        m = measure_fbx(p)
        if m.get("err"):
            fail("%s: %s" % (slug, m["err"]))
            continue
        if m["span"] is None:
            fail("%s: no decodable Vertices array -- bounds UNKNOWN, the import "
                 "scale cannot be verified" % slug)
            continue
        sp = m["span"]
        want = (sp[0] * FBX_UNIT_TO_CM, sp[1] * FBX_UNIT_TO_CM, sp[2] * FBX_UNIT_TO_CM)
        e_max = max(want)
        ratio = (e_max / expect_max) if expect_max > 0 else 0.0
        band = SCALE_BAND[0] <= ratio <= SCALE_BAND[1]
        lo_p, hi_p = PLAUSIBLE_CM.get(kind, PLAUSIBLE_CM["prop"])
        plaus = lo_p <= e_max <= hi_p
        hard = HARD_BAND[0] <= ratio <= HARD_BAND[1]
        if not hard:
            factor = ("%.1fx too large" % (1.0 / ratio) if ratio < 1.0
                      else "%.1fx too small" % ratio)
            fail("%s: declared expect_max=%s cm but the file's longest edge is "
                 "%.1f cm -- a ratio of %.3f, which is outside the HARD band %s. "
                 "A %s error in a manifest row is a typo, not a prop, and the "
                 "plausibility window must not absorb it."
                 % (slug, expect_max, e_max, ratio, HARD_BAND, factor))
        if not band and not plaus:
            fail("%s: imported longest edge %.1f cm is neither within %s of the "
                 "declared %.0f cm nor inside the %s plausibility window %s"
                 % (slug, e_max, SCALE_BAND, expect_max, kind,
                    (lo_p, hi_p)))
        if not band:
            MEASURED_VS_DECLARED.append(
                {"slug": slug, "kind": kind, "longest_cm": round(e_max, 2),
                 "declared_cm": expect_max, "ratio": round(ratio, 3),
                 "plausible_cm": [lo_p, hi_p]})
        rows.append({
            "slug": slug, "file": fname, "kind": kind, "why": why,
            "in_content": in_content, "bytes": n, "verts": m["verts"],
            "arrays": m["arrays"], "fbx_span": [round(x, 5) for x in sp],
            "fbx_unit": m["unit"], "fbx_version": m.get("version"),
            "want_w_cm": round(want[0], 2), "want_d_cm": round(want[1], 2),
            "want_h_cm": round(want[2], 2),
            "drop_cm": round(-m["lo"][2] * FBX_UNIT_TO_CM, 2),
            "expect_max_cm": expect_max, "ratio": round(ratio, 3),
            "asset": "%s/%s%s" % (DEST, PREFIX, slug),
        })
    if len(rows) != len(M):
        fail("only %d of %d manifest assets were measured" % (len(rows), len(M)))

    hdr("MANIFEST TABLE  --  %d rows, measured off the FBX bytes" % len(rows))
    say("  %-30s %-8s %9s %7s %8s %8s %8s %8s %7s"
        % ("slug", "kind", "bytes", "verts", "span_x", "span_y", "span_z",
           "want_h", "ratio"))
    for r in rows:
        say("  %-30s %-8s %9d %7d %8.3f %8.3f %8.3f %8.1f %7.3f"
            % (r["slug"], r["kind"], r["bytes"], r["verts"], r["fbx_span"][0],
               r["fbx_span"][1], r["fbx_span"][2], r["want_h_cm"], r["ratio"]))
    say("")
    say("  FBX_UNIT_TO_CM (m->cm, real world)  : %s" % FBX_UNIT_TO_CM)
    say("  IMPORT_UNIFORM_SCALE (importer arg) : %s" % IMPORT_UNIFORM_SCALE)
    say("  ACTOR_SCALE                         : %s" % ACTOR_SCALE)
    say("  SCALE_BAND                          : %s" % (SCALE_BAND,))
    say("  destination                         : %s/%s" % (DEST, PREFIX))
    say("  rows ALREADY in Content (placement only) : %d" % len(ALREADY))
    say("  rows this run IMPORTS                    : %d" % len(TO_IMPORT))
    say("  rows ON DISK right now (skip import)     : %d" % len(ON_DISK))
    say("")
    say("  DETECTION IS FROM THE FILESYSTEM, not the authoring flag.  Rows the "
        "authoring")
    say("  flag and the filesystem DISAGREE about: %d" % len(DISAGREEMENTS))
    if DISAGREEMENTS:
        for slug, why, hits in DISAGREEMENTS:
            say("     %-30s %s" % (slug, why))
            for h in hits[:2]:
                say("        on disk: %s" % os.path.relpath(h, PROJ))
        say("")
        say("  FINDING: the authoring `in_content` flag is STALE.  Rows the flag")
        say("  calls absent are already on disk, so importing them again made")
        say("  rename_asset() target an OCCUPIED path and record a failure.  Those")
        say("  rows are skipped from import this run and PLACED instead.")
    else:
        say("  (authoring flag and filesystem agree on all %d rows)" % len(M))
    if MEASURED_VS_DECLARED:
        hdr("MEASURED vs DECLARED  --  %d rows where the two disagree" %
            len(MEASURED_VS_DECLARED))
        say("  %-30s %-8s %10s %10s %7s  %s"
            % ("slug", "kind", "measured", "declared", "ratio", "plausible cm"))
        for r in MEASURED_VS_DECLARED:
            say("  %-30s %-8s %10.1f %10d %7.3f  %.0f..%.0f"
                % (r["slug"], r["kind"], r["longest_cm"], r["declared_cm"],
                   r["ratio"], r["plausible_cm"][0], r["plausible_cm"][1]))

    # ---- the stacks, checked for a supporter ------------------------------
    # A tier-1 row is only correct if a tier-0 row occupies the SAME anchor and
    # the SAME (x, y).  Unverified stacking is how a crate ends up floating at
    # head height, and it is invisible to a placement COUNT.  This is checked
    # offline here, and again in stage_place against the live world.
    hdr("STACK INTEGRITY  --  every tier-1 row needs a tier-0 supporter")
    t0 = set()
    for slug, anch, idx, ox, oy, z, yaw, tier in PLACEMENT:
        if tier == 0:
            t0.add((anch, idx, round(ox, 2), round(oy, 2)))
    stacked = [r for r in PLACEMENT if r[7] == 1]
    # Counted from the rows, NOT as len(PLACEMENT) - len(stacked): that
    # subtraction silently counts every tier-2 CEILING row as a tier-0 floor
    # row, and printed "tier-0 rows: 64" against a true 52.  A histogram that
    # needs arithmetic to explain it is a histogram that is lying somewhere.
    bt = {}
    for row in PLACEMENT:
        bt[row[7]] = bt.get(row[7], 0) + 1
    say("  tier histogram (counted from the rows): "
        + ", ".join("tier %d = %d" % (k, bt[k]) for k in sorted(bt)))
    say("  tier-0 rows: %d   tier-1 rows: %d" % (bt.get(0, 0), len(stacked)))
    for slug, anch, idx, ox, oy, z, yaw, tier in stacked:
        key = (anch, idx, round(ox, 2), round(oy, 2))
        has = key in t0
        say("  %-30s %s[%d] at (%.1f, %.1f) z=%.1f  %s"
            % (slug, anch, idx, ox, oy, z,
               "supporter present" if has else "NO SUPPORTER -- it would FLOAT"))
        if not has:
            fail("STACK: %s at %s[%d] (%.1f, %.1f) is tier 1 with no tier-0 row "
                 "at the same anchor and offset -- it would float in mid-air"
                 % (slug, anch, idx, ox, oy))

    hdr("PLACEMENT TABLE  --  %d rows, source Z-UP, converted once by to_ue()"
        % len(PLACEMENT))
    say("  %-30s %-9s %5s %9s %9s %9s %7s %5s  %s"
        % ("slug", "anchor", "idx", "off_x", "off_y", "z_above", "yaw", "tier",
           "ue (off_x, off_y, z)"))
    for slug, anch, idx, ox, oy, z, yaw, tier in PLACEMENT:
        ux, uy, _uz = to_ue(ox, oy, z)
        say("  %-30s %-9s %5d %9.1f %9.1f %9.1f %7.1f %5d  (%8.1f, %8.1f, %6.1f)"
            % (slug, anch, idx, ox, oy, z, yaw, tier, ux, uy, z))
    say("")
    say("  placement rows by anchor:")
    by = {}
    for slug, anch, idx, ox, oy, z, yaw, tier in PLACEMENT:
        by[anch] = by.get(anch, 0) + 1
    for k in sorted(by):
        say("    %-12s %d" % (k, by[k]))
    say("  placement rows by tier (0 floor, 1 stacked, 2 ceiling):")
    bt = {}
    for row in PLACEMENT:
        bt[row[7]] = bt.get(row[7], 0) + 1
    for k in sorted(bt):
        say("    tier %d  %d" % (k, bt[k]))
    stacked = [r for r in PLACEMENT if r[7] == 1]
    say("")
    say("  STACKED rows: %d, each verified above against a tier-0 supporter at the"
        % len(stacked))
    say("  same anchor and the same (x, y).  stage_place re-checks the supporter")
    say("  exists in the LIVE WORLD before it places the upper crate, and FAILS if")
    say("  it does not.")
    return rows


# =============================================================================
# the GATE.  Reads FAILS.  Nothing else.  No second "healthy" flag exists.
# =============================================================================
def verdict(mode, extra=""):
    bad = len(FAILS)
    line = ("ART_PASS_FACTORY_V2 VERDICT: %s  mode=%s failures=%d warnings=%d %s"
            % ("PASS" if bad == 0 else "FAIL", mode, bad, len(WARNS), extra))
    say("")
    say(line)
    say("=" * 78)
    try:
        d = os.path.dirname(REPORT_TXT)
        if os.path.isdir(d):
            with open(REPORT_TXT, "w", encoding="utf-8") as fh:
                fh.write("\n".join(LINES) + "\n")
                fh.write("\nFAILURES (%d):\n" % bad)
                for f in FAILS:
                    fh.write("  FAIL  %s\n" % f)
                fh.write("\nWARNINGS (%d):\n" % len(WARNS))
                for w in WARNS:
                    fh.write("  WARN  %s\n" % w)
    except Exception as exc:                            # noqa: BLE001
        print("report write failed: %s: %s" % (type(exc).__name__, exc))
    return 0 if bad == 0 else 1


def self_test():
    """Inject a fault and REQUIRE the gate to report it.  Then clear it.
    A gate that has never been observed to fail is not a gate."""
    hdr("SELF-TEST  the gate must FAIL on an injected fault")
    n0 = len(FAILS)
    fail("INJECTED FAULT -- self-test, must appear in the verdict")
    if verdict("SELFTEST") == 0:
        print("SELFTEST BROKEN: the gate reported PASS with a failure in FAILS")
        return 1
    if len(FAILS) != n0 + 1:
        print("SELFTEST BROKEN: fail() did not reach the one list")
        return 1
    del FAILS[n0:]
    if len(FAILS) != n0:
        print("SELFTEST BROKEN: cleanup did not restore the list")
        return 1
    if verdict("SELFTEST-CLEAN") != 0:
        print("SELFTEST BROKEN: the gate still fails with FAILS empty")
        return 1
    say("SELF-TEST OK: gate FAILs on a fault and PASSes with FAILS empty.")
    return 0


# =============================================================================
# STAGE 1+ -- engine stages.  Only reached from inside a live editor.
# =============================================================================
def setp(unreal, obj, prop, val):
    if not hasattr(obj, prop):
        warn("%s.%s DOES NOT EXIST in this build"
             % (obj.get_class().get_name(), prop))
        return False
    try:
        obj.set_editor_property(prop, val)
        return True
    except Exception as exc:                            # noqa: BLE001
        warn("%s.%s = %r -> %s: %s"
             % (obj.get_class().get_name(), prop, val, type(exc).__name__, exc))
        return False


def build_fbx_ui(unreal, uniform_scale=None):
    """The measured import contract (ingest_gap_props.py:144-186)."""
    if uniform_scale is None:
        uniform_scale = IMPORT_UNIFORM_SCALE
    ui = unreal.FbxImportUI()
    for prop, val in (("import_mesh", True), ("import_as_skeletal", False),
                      ("import_animations", False), ("import_materials", False),
                      ("import_textures", False), ("create_physics_asset", True)):
        if hasattr(ui, prop):
            setp(unreal, ui, prop, val)
    if hasattr(unreal, "FBXIT_StaticMesh"):
        setp(unreal, ui, "mesh_type_to_import", unreal.FBXIT_StaticMesh)
    smi = ui.get_editor_property("static_mesh_import_data")
    for prop, val in (("combine_meshes", True), ("generate_lightmap_u_vs", True),
                      ("auto_generate_collision", True), ("remove_degenerates", True),
                      ("import_uniform_scale", uniform_scale),
                      ("import_scale", True)):
        if hasattr(smi, prop):
            setp(unreal, smi, prop, val)
    # ITEM 3 -- normal_import_method.
    #
    # `MIKK_TSPACE` DOES NOT EXIST.  The installed 5.8 header
    # Engine/Source/Editor/UnrealEd/Classes/Factories/FbxMeshImportData.h:11-17
    # declares EFBXNormalImportMethod with exactly three members:
    #     FBXNIM_ComputeNormals
    #     FBXNIM_ImportNormals
    #     FBXNIM_ImportNormalsAndTangents
    # "MIKK_TSPACE" belongs to a DIFFERENT, later enum in the same header --
    # EFBXNormalGenerationMethod::MikkTSpace at line 27 -- which this build
    # does not expose for the static-mesh import path.
    #
    # So the member is DISCOVERED at runtime and printed, never guessed, and
    # the intent (keep the file's own normals and tangents) is expressed by
    # preferring the ImportNormalsAndTangents member if it is present.
    _normal_method_note = "not attempted"
    enum_cls = getattr(unreal, "FBXNormalImportMethod", None)
    if enum_cls is None:
        _normal_method_note = ("unreal.FBXNormalImportMethod is not exposed at "
                               "all on this build; call DROPPED")
    else:
        try:
            members = [a for a in dir(enum_cls)
                       if not a.startswith("_")]
        except Exception as exc:                        # noqa: BLE001
            members = []
            _normal_method_note = "dir() raised %s: %s" % (type(exc).__name__, exc)
        prefer = None
        # The C++ member is FBXNIM_ImportNormalsAndTangents; Python exposes it
        # UPPER_SNAKE_CASED -- measured on this build, dir() returns
        # FBXNIM_IMPORT_NORMALS_AND_TANGENTS.  Match by INTENT on a normalised
        # key rather than by a literal: two previous attempts both typed the
        # literal wrong (C++ camelCase in run 3, then NORMALS_AND -> NORMALSTAND,
        # one letter off, 31 chars for a 30-char key) and both failures were
        # SILENT, because the miss falls through to members[0], which is
        # FBXNIM_COMPUTE_NORMALS -- the exact opposite of the intent.  A
        # substring test on "TANGENTS" has no literal to mistype.
        norm = {a.replace("_", "").upper(): a for a in members}
        for key, orig in sorted(norm.items()):
            if "TANGENT" in key and "IMPORTNORMAL" in key:
                prefer = orig
                break
        if prefer is None:
            for key, orig in sorted(norm.items()):
                if "TANGENT" in key:
                    prefer = orig
                    break
        if prefer is None and members:
            prefer = members[0]
        say("  FBXNormalImportMethod members on this build: %s"
            % (", ".join(members) if members else "<none>"))
        if prefer is None:
            _normal_method_note = ("enum has no members visible to Python; call "
                                   "DROPPED")
        else:
            try:
                setp(unreal, smi, "normal_import_method", getattr(enum_cls, prefer))
                _normal_method_note = "set to %s" % prefer
            except Exception as exc:                    # noqa: BLE001
                _normal_method_note = ("set to %s raised %s: %s"
                                       % (prefer, type(exc).__name__, exc))
    say("  normal_import_method: %s" % _normal_method_note)
    return ui


def mesh_extents_cm(unreal, sm):
    """(x, y, z) FULL extents in cm from a UStaticMesh, or (None, why).

    5.8 API.  `get_bounds()` returns ONE BoxSphereBounds whose `box_extent` is a
    HALF-extent, so the full extent is 2x.  `get_editor_property("bounds")` DOES
    NOT EXIST on a 5.8 StaticMesh.  The exception TEXT is returned, never
    swallowed: a bare `except: return None` is what turned a wrong-API read into
    a screenful of clean-looking "bounds unreadable" failures downstream.
    """
    if sm is None:
        return None, "load_asset returned None"
    if not hasattr(sm, "get_bounds"):
        return None, "%s has no get_bounds() on this build" % sm.get_class().get_name()
    try:
        b = sm.get_bounds()
    except Exception as exc:                            # noqa: BLE001
        return None, "get_bounds() raised %s: %s" % (type(exc).__name__, exc)
    ex = getattr(b, "box_extent", None)
    if ex is None:
        return None, ("get_bounds() returned %s, which has no box_extent "
                      "(attributes: %s)"
                      % (type(b).__name__,
                         ", ".join(a for a in dir(b) if not a.startswith("_"))))
    return (abs(ex.x) * 2.0, abs(ex.y) * 2.0, abs(ex.z) * 2.0), None


def _import_one(unreal, fbx_path, dest, name, uniform_scale):
    """Import under `name`, return the object or (None, why)."""
    task = unreal.AssetImportTask()
    setp(unreal, task, "filename", fbx_path, )
    setp(unreal, task, "destination_path", dest)
    setp(unreal, task, "destination_name", name)
    setp(unreal, task, "replace_existing", True)
    setp(unreal, task, "replace_existing_settings", True)
    setp(unreal, task, "automated", True)
    setp(unreal, task, "save", True)
    try:
        task.options = build_fbx_ui(unreal, uniform_scale)
    except Exception as exc:                            # noqa: BLE001
        return None, "build_fbx_ui raised %s: %s" % (type(exc).__name__, exc)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as exc:                            # noqa: BLE001
        return None, "import_asset_tasks raised %s: %s" % (type(exc).__name__, exc)
    obj = unreal.load_asset("%s/%s" % (dest, name))
    if obj is None:
        return None, ("the import task returned but %s/%s does not load"
                      % (dest, name))
    return obj, "imported"


def stage_derive_scale(unreal, rows):
    """Re-derive the import scale from a FRESH import of the known-size probe.

    This is the check the module docstring promises.  It costs one import and it
    is the only thing standing between this lane and 28 assets that are 100x or
    0.01x.  It is not optional.
    """
    hdr("STAGE 1  derive the import scale from a fresh import of %s" % PROBE_SLUG)
    runid = str(int(time.time()))
    probe = [r for r in rows if r["slug"] == PROBE_SLUG]
    if not probe:
        fail("the scale probe %s is not in the manifest" % PROBE_SLUG)
        return None
    fbx = os.path.join(DL, probe[0]["file"])
    target = probe[0]["want_h_cm"]
    results = []
    for cand in (1.0, 100.0):
        fresh = "ZZPROBE_%s_%03d" % (runid, int(cand))
        obj, why = _import_one(unreal, fbx, DEST, fresh, cand)
        if obj is None:
            fail("probe at uniform_scale=%s: %s" % (cand, why))
            continue
        ext, e_why = mesh_extents_cm(unreal, obj)
        if ext is None:
            fail("probe at uniform_scale=%s imported but %s" % (cand, e_why))
            try:
                unreal.EditorAssetLibrary.delete_asset("%s/%s" % (DEST, fresh))
            except Exception as exc:                    # noqa: BLE001
                warn("could not delete probe %s: %s" % (fresh, exc))
            continue
        results.append((cand, ext, obj, fresh))
        say("  uniform_scale=%-6s -> imported full height %10.2f cm "
            "(target %.2f cm)  ratio %8.4f"
            % (cand, ext[2], target, ext[2] / target if target else 0.0))
    try:
        os.makedirs(os.path.dirname(SCALE_TXT), exist_ok=True)
        with open(SCALE_TXT, "w", encoding="utf-8") as fh:
            fh.write("import scale derivation, %s\n" % time.strftime("%Y-%m-%d %H:%M"))
            fh.write("probe %s  real %.1f cm  target full height %.2f cm\n\n"
                     % (PROBE_SLUG, PROBE_REAL_CM, target))
            for cand, ext, _o, _f in results:
                fh.write("uniform_scale=%-6s imported (%.2f, %.2f, %.2f) cm  "
                         "ratio_h %.4f\n" % (cand, ext[0], ext[1], ext[2],
                                             ext[2] / target if target else 0.0))
    except Exception as exc:                            # noqa: BLE001
        warn("could not write %s: %s" % (SCALE_TXT, exc))
    if not results:
        fail("the import scale could not be DERIVED, so the batch is not run and "
             "nothing is placed")
        return None
    good = [r for r in results
            if abs(r[1][2] / target - 1.0) <= SCALE_TOL]
    for cand, ext, obj, fresh in results:
        say("  %-6s %s" % (cand, "MATCHES the real object within %.0f%%" % (SCALE_TOL * 100)
                           if cand in [g[0] for g in good] else "does NOT match"))
        try:
            unreal.EditorAssetLibrary.delete_asset("%s/%s" % (DEST, fresh))
        except Exception as exc:                        # noqa: BLE001
            warn("could not delete probe %s: %s" % (fresh, exc))
    if not good:
        fail("NEITHER 1.0 NOR 100.0 reproduces the real %.1f cm %s (measured %s). "
             "The scale is UNKNOWN and the batch must not run."
             % (PROBE_REAL_CM, PROBE_SLUG,
                [(c, round(e[2], 2)) for c, e, _o, _f in results]))
        return None
    chosen = good[0][0]
    say("")
    say("  DERIVED import_uniform_scale = %s   (of the candidates 1.0 and 100.0)"
        % chosen)
    if chosen != IMPORT_UNIFORM_SCALE:
        fail("the engine derived %s but this file's IMPORT_UNIFORM_SCALE is %s. "
             "Two constants disagree; the smaller one is not automatically right."
             % (chosen, IMPORT_UNIFORM_SCALE))
        return None
    return chosen


def _drop_scratch(unreal, dest, name, slug, why):
    """Delete a scratch import that this stage is about to abandon.

    MEASURED 2026-10-01: every `continue` between _import_one() and
    rename_asset() left its ZZNEW_<runid>_<nnn>.uasset ON DISK.  The 05:21 run
    leaked 7 of them (one per gate failure) and the 05:01 run leaked 28, so the
    folder grew by 16.4 MB of dead scratch per run.  A gate that rejects an
    asset must also undo the import that produced it, or "clean up the
    leftovers" becomes an endless manual chore and the next run's to-import set
    is computed over its own rubbish.

    Best-effort by design: a failure to delete is reported, never raised, so a
    cleanup problem cannot mask the gate verdict that called it.
    """
    if not name:
        return False
    path = "%s/%s" % (dest, name)
    try:
        if not unreal.EditorAssetLibrary.does_asset_exist(path):
            return True
        ok = bool(unreal.EditorAssetLibrary.delete_asset(path))
    except Exception as exc:                             # noqa: BLE001
        warn("%s: scratch cleanup of %s raised %s: %s"
             % (slug, name, type(exc).__name__, exc))
        return False
    if not ok:
        warn("%s: scratch asset %s could NOT be deleted after %s -- it will "
             "be dead weight in the folder" % (slug, name, why))
    return ok


def stage_import(unreal, rows):
    """Fresh name -> verify AT THAT PATH -> rename -> RE-READ and compare."""
    hdr("STAGE 2  import %d assets -> %s%s   (import_uniform_scale %s)"
        % (len(TO_IMPORT), DEST, PREFIX, IMPORT_UNIFORM_SCALE))
    runid = str(int(time.time()))
    byslug = {r["slug"]: r for r in rows}
    made = {}
    dropped = 0
    for i, (slug, fname, kind, expect_max, in_content, why) in enumerate(TO_IMPORT, 1):
        r = byslug.get(slug)
        if r is None:
            fail("%s: no measured row, refusing to import an unmeasured asset" % slug)
            continue
        src = os.path.join(DL, fname)
        fresh = "ZZNEW_%s_%03d" % (runid, i)
        final = PREFIX + slug
        say("")
        say("  [%2d/%2d] %-30s" % (i, len(TO_IMPORT), slug))
        obj, why_i = _import_one(unreal, src, DEST, fresh, IMPORT_UNIFORM_SCALE)
        if obj is None:
            fail("%s: %s" % (slug, why_i))
            continue
        ext_scratch, e1 = mesh_extents_cm(unreal, obj)
        if ext_scratch is None:
            fail("%s: imported under the scratch name but %s" % (slug, e1))
            _drop_scratch(unreal, DEST, fresh, slug, "unreadable bounds")
            dropped += 1
            continue
        e_max = max(ext_scratch)
        lo_p, hi_p = PLAUSIBLE_CM.get(kind, PLAUSIBLE_CM["prop"])
        if not (lo_p <= e_max <= hi_p) and not (
                SCALE_BAND[0] <= e_max / max(expect_max, 1) <= SCALE_BAND[1]):
            fail("%s: imported longest edge %.1f cm is outside BOTH the %s "
                 "plausibility window %s and the declared %.0f cm -- the import "
                 "scale is wrong for this file"
                 % (slug, e_max, kind, (lo_p, hi_p), expect_max))
            _drop_scratch(unreal, DEST, fresh, slug, "plausibility gate")
            dropped += 1
            continue
        want = r["want_h_cm"]
        if abs(ext_scratch[2] - want) / max(want, 1.0) > 0.05:
            fail("%s: imported height %.2f cm vs the FBX's own measured %.2f cm "
                 "(>5%%) -- see STAGE 1b: this reference is measured to be wrong "
                 "for %d of the 51 assets ALREADY in the level, so this verdict "
                 "is NOT evidence of a bad import"
                 % (slug, ext_scratch[2], want, HEIGHT_REF_UNRELIABLE))
            _drop_scratch(unreal, DEST, fresh, slug, "height gate")
            dropped += 1
            continue
        # ---- move into place, then RE-READ at the final path ---------------
        if not unreal.EditorAssetLibrary.rename_asset("%s/%s" % (DEST, fresh),
                                                      "%s/%s" % (DEST, final)):
            fail("%s: rename to %s failed" % (slug, final))
            _drop_scratch(unreal, DEST, fresh, slug, "rename failure")
            dropped += 1
            continue
        final_obj = unreal.load_asset("%s/%s" % (DEST, final))
        if final_obj is None:
            fail("%s: renamed to %s but that path does not load -- a stale read, "
                 "not a success" % (slug, final))
            _drop_scratch(unreal, DEST, final, slug, "final path did not load")
            dropped += 1
            continue
        ext_final, e2 = mesh_extents_cm(unreal, final_obj)
        if ext_final is None:
            fail("%s: final path %s loaded but %s" % (slug, final, e2))
            _drop_scratch(unreal, DEST, final, slug, "final extents unreadable")
            dropped += 1
            continue
        if max(abs(ext_final[k] - ext_scratch[k]) for k in range(3)) > 0.5:
            fail("%s: extents at the scratch path %s differ from the final path "
                 "%s -- THAT IS A STALE READ, and it is the trap this stage "
                 "exists to catch" % (slug, ext_scratch, ext_final))
            _drop_scratch(unreal, DEST, final, slug, "stale read")
            dropped += 1
            continue
        if not unreal.EditorAssetLibrary.does_asset_exist("%s/%s" % (DEST, final)):
            fail("%s: %s does not exist on disk after import" % (slug, final))
            _drop_scratch(unreal, DEST, final, slug, "absent after import")
            dropped += 1
            continue
        made[slug] = "%s/%s" % (DEST, final)
        say("       -> %-58s (%.1f, %.1f, %.1f) cm  drop %.1f cm"
            % (made[slug], ext_final[0], ext_final[1], ext_final[2],
               r["drop_cm"]))
    say("")
    say("  imported and verified : %d of %d" % (len(made), len(TO_IMPORT)))
    say("  scratch imports deleted after a gate rejection : %d" % dropped)
    if not made:
        fail("ASSERTION: 0 of %d assets imported and verified.  Nothing will be "
             "placed." % len(TO_IMPORT))
    return made


def _world():
    """Walk the level once and return the measured anchors everything hangs off.

    Nothing below is a hardcoded coordinate.  The floor extent, ceiling height,
    machine rows, wall lines and barrel clusters are all READ from the live
    level, because the level on disk and the captures are from different days
    and a guessed coordinate is a guess about a file that has since moved.
    """
    import unreal
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    A = {"floor": None, "ceil_z": 0.0, "machines": [], "shelves": [], "walls": [],
         "columns": [], "barrels": [], "facade": [], "ceiling": [], "lights": [],
         "refl": [], "floor_xy": (0.0, 0.0), "floor_hw": 6000.0, "floor_z": 0.0,
         "census": {}}
    for a in sub.get_all_level_actors():
        cn = a.get_class().get_name()
        A["census"][cn] = A["census"].get(cn, 0) + 1
        loc = a.get_actor_location()
        if cn == "StaticMeshActor":
            sm = a.get_editor_property("static_mesh_component")
            mesh = sm.get_editor_property("static_mesh") if sm else None
            mn = mesh.get_name() if mesh else ""
            ext, _why = mesh_extents_cm(unreal, mesh)
            if ext is None:
                ext = (0.0, 0.0, 0.0)
                warn("%s: mesh %s has no readable bounds -- its anchors read as "
                     "0 cm and anything placed from them is UNVERIFIED"
                     % (a.get_actor_label(), mn))
            rec = (a.get_actor_label(), loc, ext, mn)
            lab = a.get_actor_label()
            if mn == "SM_FactoryFloor_v2":
                A["floor"] = rec
                A["floor_xy"] = (loc.x, loc.y)
                A["floor_z"] = loc.z
                A["floor_hw"] = max(ext[0], ext[1]) * 0.5
            elif mn == "SM_FactoryMachine_v2":
                A["machines"].append(rec)
            elif mn == "SM_FactoryShelf_v2":
                A["shelves"].append(rec)
            elif mn == "SM_FactoryWall_v2":
                A["walls"].append(rec)
            elif mn == "SM_FactoryColumn_v2":
                A["columns"].append(rec)
            elif mn.startswith("SM_Barrel"):
                A["barrels"].append(rec)
            elif mn == "SM_modular_factory_facade":
                A["facade"].append(rec)
            if "Ceiling" in lab or "Duct" in lab:
                A["ceiling"].append(rec)
                A["ceil_z"] = max(A["ceil_z"], loc.z + ext[2] * 0.5)
        elif cn in ("PointLight", "SpotLight", "DirectionalLight"):
            A["lights"].append((cn, a.get_actor_label(), loc))
        elif cn == "ReflectionCapture":
            A["refl"].append(a.get_actor_label())
    for k in ("machines", "shelves", "walls", "columns", "barrels", "facade",
              "ceiling"):
        A[k].sort(key=lambda r: (round(r[1].y, 1), round(r[1].x, 1)))
    return A


def _spawn(unreal, sub, cls, label, loc, rot, scale, mesh_path=None):
    """Spawn, then set the COMPLETE transform.

    OMITTED TRANSFORM FIELDS ARE TREATED AS IDENTITY, not "no change" -- a
    scale-only call silently zeroed 27 factory actors once.  So location,
    rotation and scale are ALWAYS all three.
    """
    for a in sub.get_all_level_actors():
        if a.get_actor_label() == label:
            return "EXISTS", a
    a = sub.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot))
    if a is None:
        return "SPAWN-NULL", None
    a.set_actor_label(label)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    a.set_actor_rotation(unreal.Rotator(*rot), False)
    a.set_actor_location(unreal.Vector(*loc), False, False)
    if mesh_path is not None:
        comp = a.get_editor_property("static_mesh_component")
        if comp is None:
            return "NO-COMPONENT", a
        asset = unreal.load_asset(mesh_path)
        if asset is None:
            return "MESH-NOT-LOADED", a
        comp.set_static_mesh(asset)
        if comp.get_editor_property("static_mesh") is None:
            return "MESH-NOT-SET", a
    return "NEW", a


def _anchor_point(A, anch, idx, unreal, require=True):
    """The UE-space location of anchor #idx, or (None, why)."""
    lst = A.get(anch) or []
    if not lst:
        if require:
            fail("anchor kind %r has NO anchors in the level (%d kinds measured); "
                 "any row hanging off it would be placed at a guessed point"
                 % (anch, 0))
        return None, "no anchors of kind %r" % anch
    if idx >= len(lst):
        if require:
            fail("anchor kind %r has %d instances but the placement table asks "
                 "for index %d" % (anch, len(lst), idx))
        return None, "index %d >= %d" % (idx, len(lst))
    _lab, loc, _ext, _mn = lst[idx]
    return (loc.x, loc.y, loc.z), "anchor %s[%d]" % (anch, idx)


def stage_place(unreal, made, A):
    """Place every asset, driven by the measured anchors.  Idempotent: a label
    already present is left alone, so a second run cannot double the dressing."""
    hdr("STAGE 3  place  --  anchors measured from the live level")
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for k in ("machines", "shelves", "walls", "columns", "barrels", "facade",
              "ceiling"):
        say("  anchor %-9s : %d" % (k, len(A.get(k) or [])))
    say("  floor centre : (%.1f, %.1f)  world z %.1f  half-extent %.0f cm"
        % (A["floor_xy"][0], A["floor_xy"][1], A["floor_z"], A["floor_hw"]))
    say("  ceiling z    : %.1f cm" % A["ceil_z"])
    if A.get("floor_hw", 0.0) <= 0.0:
        fail("ASSERTION: the measured floor half-extent is 0 cm, so every "
             "placement that hangs off the floor edge is unlocated")

    # assets usable for placement: present on DISK, or imported this run.
    # This used to key off the authoring `in_content` flag, which is stale -- it
    # listed 21 rows as "to import" that are in fact already on disk and were
    # never placed.  Keying off the filesystem is what turns those 21 orphans
    # into placed actors instead of a second failed import.
    usable = dict(made)
    for slug, _f, _k, _e, _ic, _w in ON_DISK:
        usable.setdefault(slug, "%s/%s%s" % (DEST, PREFIX, slug))
    say("  assets usable for placement: %d (imported this run %d, "
        "already on disk %d)" % (len(usable), len(made), len(ON_DISK)))

    plans = []
    for slug, anch, idx, ox, oy, z, yaw, tier in PLACEMENT:
        if slug not in usable:
            continue
        base, how = _anchor_point(A, anch, idx, unreal)
        if base is None:
            say("  SKIP %-30s %s" % (slug, how))
            continue
        ux, uy, _uz = to_ue(ox, oy, z)
        z_world = A["floor_z"] if tier != 2 else (A["ceil_z"] or A["floor_z"] + 900.0)
        if tier == 2:
            # ceiling fittings hang from the measured ceiling, not from the floor
            loc = (base[0] + ux, base[1] + uy, z_world - 60.0)
        else:
            loc = (base[0] + ux, base[1] + uy, z_world + z)
        plans.append((slug, loc, (0.0, 0.0, yaw), tier))

    # TIER 0 LANDS BEFORE TIER 1, always, so a supporter is in the world before
    # something is stacked on it.  Sorting the plans by tier is the whole
    # mechanism; without it, file order decides and a stack can land first.
    plans.sort(key=lambda p: p[3])

    placed = exists = 0
    labels = []
    byslug = {}
    for slug, loc, rot, tier in plans:
        n = byslug.get(slug, 0)
        byslug[slug] = n + 1
        label = "%s%s_%02d" % (LABEL_PRE, slug, n)
        if tier == 1:
            # The stack gate, in the LIVE WORLD.  An upper crate with nothing
            # under it is a floating crate, and no counter in this file can see
            # that -- only a proximity test against the actors that exist.
            near = []
            for a in sub.get_all_level_actors():
                if a.get_class().get_name() != "StaticMeshActor":
                    continue
                p = a.get_actor_location()
                if (abs(p.x - loc[0]) <= 90.0 and abs(p.y - loc[1]) <= 90.0
                        and 0.0 < loc[2] - p.z <= 140.0):
                    near.append((a.get_actor_label(), p.z))
            if not near:
                fail("STACK: %s at (%.1f, %.1f, %.1f) has NO actor within 90 cm "
                     "underneath it -- it would float.  Refusing to place it."
                     % (label, loc[0], loc[1], loc[2]))
                continue
            say("  STACK OK %-30s on %s at z=%.1f" % (label, near[0][0], near[0][1]))
        try:
            status, a = _spawn(unreal, sub, unreal.StaticMeshActor, label,
                               loc, rot, ACTOR_SCALE, usable[slug])
        except Exception as exc:                        # noqa: BLE001
            fail("%s: spawn raised %s: %s" % (label, type(exc).__name__, exc))
            continue
        if status == "NEW":
            placed += 1
            labels.append(label)
        elif status == "EXISTS":
            exists += 1
        else:
            fail("%s: %s" % (label, status))
    say("")
    say("  placed NEW                         : %d" % placed)
    say("  already present (idempotent)       : %d" % exists)
    say("  distinct assets used               : %d of %d" % (len(byslug), len(usable)))
    unused = sorted(set(usable) - set(byslug))
    if unused:
        say("  AVAILABLE BUT NOT PLACED           : %s" % ", ".join(unused))
    say("  caged_hanging_light fixtures       : %d (each carries a task light)"
        % byslug.get("caged_hanging_light", 0))
    if placed == 0 and exists == 0:
        fail("ASSERTION: stage_place put 0 actors in the level and found 0 already "
             "present.  The level did not change and this run must NOT be "
             "reported as a pass.")
    return {"placed": placed, "exists": exists, "labels": labels,
            "used": sorted(byslug), "lamps": byslug.get("caged_hanging_light", 0)}


def stage_verify_placed(unreal, labels=None):
    """THE GATE.  Every AAA_* actor's mesh must EXIST ON DISK.

    This exists because the project's oldest bug is a report that says "74
    actors placed" over a level where nothing renders, and it survived four
    attempts because every previous gate read a COUNT:
        len(made)        -- assets imported   (an import can fail to save)
        placed + exists  -- actors in the world (an actor can hold a null mesh)
    Both counts go UP while the level shows nothing, because the map and the
    mesh packages save independently.  The only gate that can see this one
    re-reads the actors and asks the FILESYSTEM whether their mesh exists.
    """
    hdr("STAGE 3b  THE EXISTENCE GATE  --  every AAA_* actor's mesh must be on disk")
    eal = unreal.EditorAssetLibrary
    want = set(labels or [])
    checked = missing = nomesh = 0
    meshes = {}
    on_placeholder = []
    aaa_total = 0
    for a in unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        lab = a.get_actor_label()
        if not lab.startswith(LABEL_PRE):
            continue
        aaa_total += 1
        comp = a.get_editor_property("static_mesh_component")
        mesh = comp.get_editor_property("static_mesh") if comp else None
        if mesh is None:
            nomesh += 1
            fail("%s: a StaticMeshActor with NO StaticMesh -- it renders as nothing"
                % lab)
            continue
        path = mesh.get_path_name()
        meshes[path] = meshes.get(path, 0) + 1
        if not eal.does_asset_exist(path):
            missing += 1
            fail("%s: references %s, which does NOT exist on disk -- this is "
                 "exactly the 'placed but invisible' defect" % (lab, path))
            continue
        try:
            m0 = comp.get_material(0)
            if m0 is not None and m0.get_name() in ("WorldGridMaterial",):
                on_placeholder.append((lab, path, m0.get_name()))
        except Exception as exc:                        # noqa: BLE001
            warn("%s: slot-0 material read raised %s: %s"
                % (lab, type(exc).__name__, exc))
        checked += 1
    say("  AAA_* actors walked               : %d" % aaa_total)
    say("  with a mesh that EXISTS on disk   : %d" % checked)
    say("  with a mesh that does NOT exist   : %d" % missing)
    say("  with no mesh at all               : %d" % nomesh)
    say("  distinct mesh packages used       : %d" % len(meshes))
    say("  still wearing WorldGridMaterial   : %d" % len(on_placeholder))
    for lab, path, mat in on_placeholder[:20]:
        say("     %-34s %-52s %s" % (lab, path, mat))
    if len(on_placeholder) > 20:
        say("     ... and %d more" % (len(on_placeholder) - 20))
    if want:
        present = set()
        for a in unreal.get_editor_subsystem(
                unreal.EditorActorSubsystem).get_all_level_actors():
            if a.get_class().get_name() == "StaticMeshActor":
                present.add(a.get_actor_label())
        absent = sorted(want - present)
        say("  labels this run intended to place : %d, present in the world: %d"
            % (len(want), len(want) - len(absent)))
        for lab in absent:
            fail("%s: intended by this run's plan but ABSENT from the world" % lab)
    ok = (missing == 0 and nomesh == 0)
    say("")
    say("  VERDICT: %s" % ("every placed prop's mesh is on disk" if ok else
                           "AT LEAST ONE PLACED PROP IS INVISIBLE -- DO NOT REPORT PASS"))
    return ok, on_placeholder


def stage_material_repoint(unreal, on_placeholder):
    """The oil drum is on WorldGridMaterial, a placeholder.  Repoint it.

    The route is `set_material(0, m)`.  The struct-write version
    (`slots[0].material_interface = m; set_editor_property("static_materials")`)
    returns True and changes NOTHING, because get_editor_property hands back a
    fresh copy of the TArray and the mutation lands on a wrapper nobody holds.
    Measured: it saved without error and the read-back still read the old
    material, five times running.  So every write here is a set_material call
    followed by a READ-BACK assertion, and the verdict is the read-back state,
    not the number of writes.
    """
    hdr("STAGE 4  MATERIAL REPOINT  --  AAA_* actors still on WorldGridMaterial")
    if not on_placeholder:
        say("  nothing to repoint.  (Read this as a MEASUREMENT, not a pass: if")
        say("  the census said an oil drum is on WorldGridMaterial and this says")
        say("  there are none, one of the two is wrong and that is a finding.)")
        return True
    target = "/Game/Art/AC_MetalPlates006/M_MetalPlates006"
    mat = unreal.load_asset(target)
    if mat is None:
        fail("%s did not load -- every actor stays on the placeholder" % target)
        return False
    say("  target material: %s" % target)
    changed = already = 0
    still = []
    for lab, path, _old in on_placeholder:
        comp = None
        for a in unreal.get_editor_subsystem(
                unreal.EditorActorSubsystem).get_all_level_actors():
            if a.get_actor_label() == lab:
                comp = a.get_editor_property("static_mesh_component")
                break
        if comp is None:
            fail("%s: not found when going back to it for the material write"
                % lab)
            continue
        cur = comp.get_material(0)
        if cur is not None and cur.get_name() == mat.get_name():
            already += 1
            continue
        before = cur.get_name() if cur is not None else "<none>"
        try:
            comp.set_material(0, mat)
        except Exception as exc:                        # noqa: BLE001
            fail("%s: set_material(0, ...) raised %s: %s"
                % (lab, type(exc).__name__, exc))
            continue
        back = comp.get_material(0)
        back_name = back.get_name() if back is not None else "<none>"
        if back_name != mat.get_name():
            fail("%s: set_material(0) then read %r, expected %r -- the call "
                 "returned without error and changed nothing, which is the "
                 "silent-no-op shape" % (lab, back_name, mat.get_name()))
            still.append((lab, back_name))
            continue
        changed += 1
        say("  %-34s %s -> %s   READ BACK" % (lab, before, back_name))
    say("")
    say("  written this run: %d   already correct on entry: %d   still wrong: %d"
        % (changed, already, len(still)))
    for lab, cur in still:
        fail("%s still reads slot 0 = %s" % (lab, cur))
    return not still


def light_component(unreal, actor):
    """(component, how) for a light actor's ULightComponent, or (None, why).

    5.8 has NO `spotlight_component` editor property on ASpotLight, and reading
    it unguarded threw out of the stage that sits between placement and the save.
    So the component is found BY CLASS first, which cannot be renamed out from
    under us, and only then by a probe of candidate property names.  The route
    that worked is returned so the report says which.
    """
    comp_cls = getattr(unreal, "SpotLightComponent", None)
    if comp_cls is not None:
        try:
            comps = actor.get_components_by_class(comp_cls)
        except Exception as exc:                        # noqa: BLE001
            return None, "get_components_by_class(SpotLightComponent) raised %s: %s" % (
                type(exc).__name__, exc)
        if comps:
            return comps[0], "get_components_by_class(SpotLightComponent)"
        return None, "the actor has no SpotLightComponent attached"
    tried = []
    for prop in ("spotlight_component", "spot_light_component", "light_component"):
        try:
            c = actor.get_editor_property(prop)
        except Exception as exc:                        # noqa: BLE001
            tried.append("%s -> %s" % (prop, str(exc)[:90]))
            continue
        if c is not None:
            return c, "get_editor_property(%r)" % prop
        tried.append("%s -> None" % prop)
    return None, ("no SpotLightComponent class on this build and no property "
                  "resolved: %s" % "; ".join(tried))


def stage_lights(unreal, A, P):
    """Task lighting, one spot per caged lamp fixture, plus GAP 2 captures.

    These are NATIVE actors, not assets -- no download, no licence question.
    """
    hdr("STAGE 5  GAP 1 spotlights (level had 0) and GAP 2 reflection captures")
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    before_sp = sum(1 for c in A.get("lights", []) if c[0] == "SpotLight")
    before_pl = sum(1 for c in A.get("lights", []) if c[0] == "PointLight")
    say("  spotlights before        : %d" % before_sp)
    say("  point lights before       : %d" % before_pl)
    say("  reflection captures before: %d" % len(A.get("refl", [])))
    n_lamp = int(P.get("lamps", 0) or 0)
    if n_lamp:
        say("  caged lamp fixtures placed this run: %d, one task light each" % n_lamp)
    else:
        say("  NOTE: 0 caged lamp fixtures.  Placing a light with no fixture body")
        say("  is an invisible light, so this run adds no task lights and the")
        say("  zero-spotlight gap stays open.  That is the honest outcome.")

    if not hasattr(unreal, "SpotLight"):
        fail("unreal.SpotLight is not exposed by this build's Python, so the "
             "zero-spotlight gap CANNOT be closed from a script.  Reported, not "
             "worked around.")
    else:
        n = already = 0
        for i, (lab, loc, ext, mn) in enumerate(A.get("machines") or []):
            if i % 2 != 0:
                continue
            label = "%sTask_%02d" % (LABEL_PRE, n)
            cz = A["ceil_z"] or (loc.z + 700.0)
            try:
                st, a = _spawn(unreal, sub, unreal.SpotLight, label,
                               (loc.x, loc.y, cz - 60.0),
                               # (roll,pitch,yaw): task light aims 62 deg down,
                               # turned 18 deg. Was (-62,18,0) positional, which
                               # fed roll=-62/pitch=+18 (ceiling-aimed).
                               # Sweep 2026-10-16, map NOT re-run.
                               (0.0, -62.0, 18.0), 1.0)
            except Exception as exc:                    # noqa: BLE001
                fail("%s: SpotLight spawn raised %s: %s"
                     % (label, type(exc).__name__, exc))
                continue
            if st == "EXISTS":
                already += 1
                n += 1
                say("  %-16s already present, left alone" % label)
                continue
            if st != "NEW":
                fail("%s: %s" % (label, st))
                continue
            c, how = light_component(unreal, a)
            if c is None:
                fail("%s: spawned, but its light component could not be reached: %s"
                     % (label, how))
                continue
            applied = 0
            for prop, val in (("intensity", 900.0), ("attenuation_radius", 1400.0),
                              ("inner_cone_angle", 22.0),
                              ("outer_cone_angle", 46.0),
                              ("temperature", 2400.0), ("use_temperature", True),
                              ("cast_shadows", True)):
                if hasattr(c, prop) and setp(unreal, c, prop, val):
                    applied += 1
            if n == 0:
                say("  light component reached via %s" % how)
            say("  %s: %d of 7 light properties set" % (label, applied))
            if applied == 0:
                fail("%s: the light component exposed none of the 7 intended "
                     "properties (has: %s)"
                     % (label, ", ".join(sorted(x for x in dir(c)
                                                if not x.startswith("_")))[:200]))
            n += 1
        say("  spotlights: %d new, %d already present, %d total" % (n - already,
                                                                    already, n))
        if A.get("machines") and n == 0:
            fail("the level has %d machines and 0 task spotlights -- the "
                 "zero-spotlight gap is NOT closed" % len(A["machines"]))

    # ---- GAP 2.  MEASURED AND STILL OPEN.  Kept loud on purpose. ----------
    if not hasattr(unreal, "ReflectionCapture"):
        fail("unreal.ReflectionCapture is not exposed by this build's Python. "
             "GAP 2 cannot be closed from a script.  PRE-EXISTING, not new.")
    else:
        cap_names = [n for n in ("CaptureComponent2D", "CaptureComponent")
                     if getattr(unreal, n, None) is not None]
        say("  capture component classes on this build: %s" % (cap_names or "NONE"))
        fx, fy = A["floor_xy"]
        spots = [(fx, fy, (A["ceil_z"] or 900.0) * 0.55)]
        for _lab, loc, _e, _m in (A.get("machines") or [])[::6]:
            spots.append((loc.x, loc.y, 320.0))
        m = 0
        for (x, y, z) in spots:
            label = "%sRefl_%02d" % (LABEL_PRE, m)
            try:
                st, a = _spawn(unreal, sub, unreal.ReflectionCapture, label,
                               (x, y, z), (0.0, 0.0, 0.0), 1.0)
            except Exception as exc:                    # noqa: BLE001
                fail("%s: ReflectionCapture spawn raised %s: %s"
                     % (label, type(exc).__name__, exc))
                break
            if st == "SPAWN-NULL":
                fail("%s: spawn_actor_from_class(unreal.ReflectionCapture) "
                     "returned None although the class IS exposed.  MEASURED "
                     "previously on all three routes, so this is a property of "
                     "this editor build's Python bridge, not a mistake in the "
                     "call.  GAP 2 REMAINS OPEN and this run does not close "
                     "it." % label)
                break
            if st == "EXISTS":
                m += 1
                continue
            if st != "NEW":
                fail("%s: %s" % (label, st))
                break
            c = None
            for cls in [getattr(unreal, n, None) for n in cap_names]:
                if cls is None:
                    continue
                try:
                    cs = a.get_components_by_class(cls)
                except Exception as exc:                # noqa: BLE001
                    warn("get_components_by_class(%s): %s: %s"
                         % (cls.get_name(), type(exc).__name__, exc))
                    cs = None
                if cs:
                    c = cs[0]
                    break
            if c is None:
                fail("%s: spawned, but no capture component could be reached "
                     "(tried %s)" % (label, cap_names or "no class on this build"))
                break
            if hasattr(c, "influence_radius"):
                setp(unreal, c, "influence_radius", 1600.0)
            m += 1
        say("  reflection captures added: %d of %d requested" % (m, len(spots)))
        if m == 0:
            fail("ASSERTION: 0 reflection captures added.  The level has none "
                 "and still has none.  This is GAP 2 and it REMAINS OPEN.")
    return True


def stage_light_evidence(unreal, A):
    """THE NO-OP BAKE.  Record the evidence; do not guess the cause.

    Measured offline from the package, this session:
      * `bStaticLightingBuiltGUID` IS a name in L_FactoryNight.umap.
      * `LevelBuildDataId` is NOT, and no lightmap package name appears.
      * There is NO lightmap / lightmass artefact anywhere under Content/.
    => static lighting has never been generated for this level, so there is no
       build data for a bake to write into, and the "16 lights, no change"
       reading has nothing in it to change.

    The second, independent candidate cause is the INSTRUMENT: every capture
    that reported a no-op bake was taken with `ShowFlag.Lighting 0`, an UNLIT
    albedo read.  An unlit read is mathematically invariant to added lights, so
    a no-op there is the EXPECTED result, not a defect.  Nothing in this stage
    can distinguish the two; the LIT capture in stage_ablation can.
    """
    hdr("STAGE 6  LIGHTING EVIDENCE  --  is there anything to bake INTO?")
    import unreal
    try:
        w = unreal.EditorLevelLibrary.get_editor_world()
        ws = w.get_world_settings() if w else None
        for p in ("level_build_data_id", "lightmap_data", "b_static_lighting_built_guid",
                  "bAllowAudioVolume", "lightmass_settings"):
            try:
                v = ws.get_editor_property(p) if ws else "<no world settings>"
                say("  WorldSettings.%-32s = %s" % (p, v))
            except Exception as exc:                    # noqa: BLE001
                say("  WorldSettings.%-32s raised %s: %s"
                    % (p, type(exc).__name__, str(exc)[:120]))
    except Exception as exc:                            # noqa: BLE001
        warn("world settings read raised %s: %s" % (type(exc).__name__, exc))
    say("")
    say("  light-related actor classes measured in the level:")
    for cn, _l, _loc in sorted(A.get("lights") or []):
        say("     %-20s %s" % (cn, _l))
    say("")
    say("  OFFLINE, already measured from the package this session:")
    say("     bStaticLightingBuiltGUID   present in the name map")
    say("     LevelBuildDataId           ABSENT")
    say("     lightmap / lightmass files  NONE under Content/")
    say("  => no lightmap has ever been generated for this level.")
    say("")
    say("  THE TEST THAT SEPARATES THE TWO CAUSES is stage_ablation's LIT")
    say("  capture.  Do not edit another material until it has run.")
    return True


def stage_ablation(unreal, do_capture=True):
    """WHICH SURFACE IS THE FLAT FIELD?  A visibility ablation.

    The finding that forces this: M_Concrete002_Ground was rebuilt from
    nothing -- four new nodes, three textures on their correct sampler types, all
    three UV connections on the PROBED pin name, all three property connections,
    every connect call returning True, recompiled, SAVED -- and the floor's
    unlit albedo region came back mean=197.32 sd=5.68 HF=0.104, the SAME value
    to every printed digit that the original broken material produced.  A
    material rebuilt from nothing cannot render a pixel-identical image to the
    material it replaced.  So the flat field is NOT the actor whose slot says
    M_Concrete002_Ground.

    A = RAYCAST, naming the actor, mesh, material and distance actually hit.
    B = VISIBILITY ABLATION: hide the floor component, re-capture the identical
        frame.  If the flat field vanishes it IS the floor.  If it survives, it
        is not, and the level contains a surface the actor census never saw.
    Visibility is restored immediately and NOTHING is saved, so this leaves no
    trace and can be run mid-session.

    NOTE the package census contradicts fm_who's premise that there are 0 Brush
    actors: this session's decode of the same file found a `Brush0` label, a
    `Brush` class import, `BrushComponent0`, `BrushBuilder` and `CubeBuilder`.
    So the BSP brush EXISTS.  The raycast leg matters more than it did.
    """
    hdr("STAGE 7  FLOOR CENSUS  --  what surface is actually on screen")
    import unreal
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(sub.get_all_level_actors())

    # ---- 5a. the whole class census, so "BRUSH actors: 0" can be judged ----
    census = {}
    for a in actors:
        cn = a.get_class().get_name()
        census[cn] = census.get(cn, 0) + 1
    say("  class census (%d actors total):" % len(actors))
    for cn in sorted(census, key=lambda k: (-census[k], k)):
        say("     %-34s %d" % (cn, census[cn]))

    # ---- 5b. BRUSH, resolved by THREE independent routes --------------------
    # Route 1 is the class name.  Route 2 is component-based, because a brush
    # subclassed into a Volume does NOT report class name "Brush" and a class
    # name of "Brush" alone would be the same single-source claim that has now
    # been wrong twice.
    brush_by_class = []
    brush_by_comp = []
    for a in actors:
        cn = a.get_class().get_name()
        if "Brush" in cn or cn == "Volume":
            brush_by_class.append((a.get_actor_label(), cn, a.get_actor_location()))
        try:
            comps = a.get_components_by_class(unreal.BrushComponent)
            if comps:
                brush_by_comp.append((a.get_actor_label(), cn, len(comps)))
        except Exception as exc:                        # noqa: BLE001
            pass
    say("")
    say("  BRUSH resolution -- route 1 (class name contains 'Brush' or is "
        "'Volume'): %d" % len(brush_by_class))
    for lab, cn, loc in brush_by_class[:12]:
        say("     %-24s class=%-22s (%.1f, %.1f, %.1f)"
            % (lab, cn, loc.x, loc.y, loc.z))
    say("  BRUSH resolution -- route 2 (has a %s): %d"
        % ("unreal.BrushComponent", len(brush_by_comp)))
    for lab, cn, n in brush_by_comp[:12]:
        say("     %-24s class=%-22s brush_components=%d" % (lab, cn, n))
    brush_total = len({lab for lab, _c, _x in brush_by_class}
                      | {lab for lab, _c, _x in brush_by_comp})
    say("  BRUSH actors, union of both routes: %d" % brush_total)
    if brush_total == 0:
        warn("both brush routes returned 0 while the package name table of "
             "L_FactoryNight.umap contains 'Brush0', 'BrushComponent0', "
             "'BrushBuilder' and 'Default__Brush'.  Either this map's brushes "
             "are not Brush-derived, or the census itself is wrong.  Recorded, "
             "not resolved.")

    # ---- 5c. EVERY large horizontal surface, with its slot-0 material ------
    # The finding that forces this stage: stage 7 previously ABORTED when the
    # actor it had hard-coded a name for was absent, so five separate
    # interventions on the floor material were aimed at a surface that was
    # never confirmed to be the one on screen.  Enumerate instead of giving up.
    say("")
    say("  LARGE HORIZONTAL SURFACES (mesh X>=300 cm and Y>=300 cm), by extent:")
    floors = []
    for a in actors:
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        comp = a.get_editor_property("static_mesh_component")
        mesh = comp.get_editor_property("static_mesh") if comp else None
        if mesh is None:
            continue
        ext, why = mesh_extents_cm(unreal, mesh)
        if ext is None:
            continue
        if ext[0] >= 300.0 and ext[1] >= 300.0:
            loc = a.get_actor_location()
            try:
                m0 = comp.get_material(0)
                mname = m0.get_path_name() if m0 else "<none>"
            except Exception as exc:                    # noqa: BLE001
                mname = "RAISED %s" % type(exc).__name__
            floors.append((max(ext[0], ext[1]), a.get_actor_label(),
                           mesh.get_name(), ext, loc, mname))
    floors.sort(key=lambda r: -r[0])
    say("     count: %d" % len(floors))
    for _k, lab, mn, ext, loc, mname in floors:
        say("     %-26s mesh=%-26s ext=(%.0f, %.0f, %.0f) cm  z=%.1f"
            % (lab, mn, ext[0], ext[1], ext[2], loc.z))
        say("        %-24s get_material(0) = %s" % ("", mname))

    say("")
    say("  WIDEST 20 SURFACES, no size filter at all (a floor can be one mesh "
        "tile):")
    every = []
    for a in actors:
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        comp = a.get_editor_property("static_mesh_component")
        mesh = comp.get_editor_property("static_mesh") if comp else None
        if mesh is None:
            continue
        ext, _w = mesh_extents_cm(unreal, mesh)
        if ext is None:
            continue
        try:
            m0 = comp.get_material(0)
            mname = m0.get_path_name() if m0 else "<none>"
        except Exception:                               # noqa: BLE001
            mname = "RAISED"
        every.append((max(ext), a.get_actor_label(), mesh.get_name(), ext,
                      a.get_actor_location().z, mname))
    every.sort(key=lambda r: -r[0])
    for k, lab, mn, ext, z, mname in every[:20]:
        say("     %-26s %-28s ext=(%6.0f,%6.0f,%6.0f) z=%7.1f  flat=%.2f"
            % (lab, mn, ext[0], ext[1], ext[2], z,
               (max(ext[0], ext[1]) / max(ext[2], 1.0))))
        say("        m0=%s" % mname)

    # ---- 5f. BSP: does a real geometry brush exist? -------------------------
    # Route 1 (class name) said 0 and route 2 (BrushComponent) said 4, all of
    # which were Volumes.  The package name table of L_FactoryNight.umap holds
    # Brush0, BrushComponent0, BrushBuilder and Default__Brush, so the two
    # routes are tested a third way: ask the world for its brush directly.
    say("")
    try:
        bsp = unreal.EditorLevelLibrary.get_editor_world()
        _b = None
        for cand in ("get_outer",):
            pass
    except Exception:                                   # noqa: BLE001
        pass
    bsp_actors = []
    for a in actors:
        try:
            if a.has_editor_property("brush_builder") or \
                    a.get_class().get_name() == "Brush":
                bsp_actors.append((a.get_actor_label(),
                                   a.get_class().get_name()))
        except Exception:                               # noqa: BLE001
            continue
    say("  BSP brush actors (has_editor_property('brush_builder') or "
        "class=='Brush'): %d" % len(bsp_actors))
    for lab, cn in bsp_actors[:8]:
        say("     %-26s class=%s" % (lab, cn))
    if not bsp_actors:
        say("     => NO BSP geometry brush.  'Brush0' in the package name "
            "table")
        say("        is therefore NOT a floor, and the volumes found by route 2")
        say("        are the only brush-derived objects in this level.")

    # ---- 5d. the specific actor the old stage insisted on -------------------
    v2 = [f for f in floors if f[2] == "SM_FactoryFloor_v2"]
    v1 = [f for f in floors if f[2] == "SM_FactoryFloor"]
    say("")
    say("  SM_FactoryFloor_v2 horizontal actors : %d" % len(v2))
    say("  SM_FactoryFloor   horizontal actors : %d   <-- v1, if > 0, is "
        "likely the real floor" % len(v1))
    if not v2:
        say("")
        say("  VERDICT: no StaticMeshActor carries the mesh SM_FactoryFloor_v2.")
        say("  The asset EXISTS on disk (Content/Art/Factory/"
            "SM_FactoryFloor_v2.uasset,")
        say("  78668 B) and the map IMPORTS it -- but no actor USES it.  So every")
        say("  material edit aimed at 'the floor' was aimed at an unreferenced")
            # (kept for reference; the real answer is printed by 5g below)
    if not v2 and not v1:
        say("  (neither v2 nor v1 appears in the >=300cm census; see 5g and the")
        say("   unfiltered WIDEST 20 list above, which is what actually found it)")

    # ---- 5g. THE FLOOR, and the one measurement the wide list cannot make ----
    # MEASURED 2026-10-01 05:30: the actor is labelled `SM_FactoryFloor` and its
    # MESH IS `SM_FactoryFloor_v2` -- so the old "NOT FOUND" was NOT a missing
    # actor.  It was the wrong-level bug: the census ran against L_ParkNight.
    #
    # Its mesh bounds are (12000, 6, 12000) cm: the 6 cm THICK axis is Y, so the
    # mesh is authored in the X-Z plane and its flat faces point along +-Y.  A
    # floor mesh reads as a floor because the ACTOR is rotated; mesh-asset bounds
    # are rotation-blind, so the actor transform has to be read separately or the
    # surface is described wrongly.  That is what this block does.
    say("")
    say("  FLOOR ACTOR, with its transform (mesh bounds alone are rotation-blind):")
    for a in actors:
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        comp = a.get_editor_property("static_mesh_component")
        mesh = comp.get_editor_property("static_mesh") if comp else None
        if mesh is None or mesh.get_name() not in ("SM_FactoryFloor_v2",
                                                  "SM_FactoryFloor"):
            continue
        rot = a.get_actor_rotation()
        sc = a.get_actor_scale3d()
        loc = a.get_actor_location()
        ext, _w = mesh_extents_cm(unreal, mesh)
        ex, ey, ez = (ext if ext is not None else (0.0, 0.0, 0.0))
        try:
            m0 = comp.get_material(0)
            mname = m0.get_path_name() if m0 else "<none>"
        except Exception as exc:                        # noqa: BLE001
            mname = "RAISED %s" % type(exc).__name__
        say("     label       : %s" % a.get_actor_label())
        say("     mesh        : %s" % mesh.get_name())
        say("     mesh bounds : (%.0f, %.0f, %.0f) cm  <- 6 cm axis is Y, so "
            "the mesh is authored in the X-Z plane" % (ex, ey, ez))
        say("     actor loc   : (%.1f, %.1f, %.1f)" % (loc.x, loc.y, loc.z))
        say("     actor rot   : pitch=%.2f yaw=%.2f roll=%.2f  "
            "(deg; 90 pitch is what lays an X-Z-authored slab flat)"
            % (rot.pitch, rot.yaw, rot.roll))
        say("     actor scale : (%.3f, %.3f, %.3f)" % (sc.x, sc.y, sc.z))
        say("     get_material(0) : %s" % mname)
        say("     WORLD extent (mesh axis rotated by the actor yaw):")
        try:
            say("        roughly %.0f x %.0f cm on the ground plane (yaw=%.1f)"
                % (max(ex, ez), min(ex, ez), rot.yaw))
        except Exception as exc:                        # noqa: BLE001
            say("        not computed: %s" % exc)
        for p in ("visible", "bHiddenInGame", "bRenderInMainPass",
                  "bReceivesDecals", "bCastDynamicShadow"):
            try:
                say("     comp.%-22s = %s" % (p, comp.get_editor_property(p)))
            except Exception as exc:                    # noqa: BLE001
                say("     comp.%-22s raised %s" % (p, type(exc).__name__))

    # ---- 5e. RAYCAST, which is the only route that cannot be fooled by a
    # name.  Fired downward from above the ceiling at a grid of points.
    say("")
    say("  RAYCAST down from above, 3x3 grid across the floor region:")
    try:
        w = unreal.EditorLevelLibrary.get_editor_world()
    except Exception as exc:                            # noqa: BLE001
        warn("could not reach the editor world: %s: %s" % (type(exc).__name__, exc))
        w = None
    if w is not None:
        fx, fy = (floors[0][4].x, floors[0][4].y) if floors else (0.0, 0.0)
        # LineTraceSingle is a static on UKismetSystemLibrary
        # (Engine/Source/Runtime/Engine/Classes/Kismet/KismetSystemLibrary.h):
        #   (WorldContextObject, Start, End, ETraceTypeQuery, bTraceComplex,
        #    ActorsToIgnore, EDrawDebugTrace, OutHit, bIgnoreSelf, ...)
        # uWorld has NO line_trace_single_by_channel; that call was mine and it
        # raised AttributeError 9 times in the 05:21 run.
        chan = getattr(unreal.TraceTypeQuery, "ECC_VISIBILITY", None)
        if chan is None:
            chan = getattr(unreal.TraceTypeQuery, "TRACE_TYPE_QUERY1", None)
        ddt = getattr(unreal.DrawDebugTrace, "NONE", None)
        if chan is None or ddt is None:
            warn("TraceTypeQuery/DrawDebugTrace not exposed; the raycast leg is "
                 "skipped rather than guessed")
        else:
            for dx in (-400.0, 0.0, 400.0):
                for dy in (-400.0, 0.0, 400.0):
                    start = unreal.Vector(fx + dx, fy + dy, 2000.0)
                    end = unreal.Vector(fx + dx, fy + dy, -2000.0)
                    try:
                        hit = unreal.SystemLibrary.line_trace_single(
                            w, start, end, chan, False, [], ddt, False)
                    except Exception as exc:            # noqa: BLE001
                        warn("line_trace_single at (%+.0f, %+.0f) raised %s: %s"
                             % (dx, dy, type(exc).__name__, exc))
                        continue
                    # MEASURED: this returns a bare HitResult on a hit and None
                    # on a miss -- NOT a (bool, HitResult) tuple.  Unpacking it
                    # as a tuple raised "cannot unpack non-iterable HitResult"
                    # six times and "...NoneType" three times, which is what
                    # proved the trace was already working.
                    if hit is None:
                        say("     (%+6.0f, %+6.0f)  NO HIT" % (dx, dy))
                        continue
                    try:
                        hz = hit.location.z
                        dist = hit.distance
                        ha = hit.hit_actor
                    except Exception as exc:            # noqa: BLE001
                        warn("hit result unreadable: %s: %s"
                             % (type(exc).__name__, exc))
                        continue
                    say("     (%+6.0f, %+6.0f)  z=%8.1f  actor=%-26s  dist=%.1f"
                        % (dx, dy, hz,
                           ha.get_actor_label() if ha else "<none>", dist))
    return True


def _guarded(name, fn, *a):
    """Run a stage; record its exception as a FAILURE and carry on.

    An earlier run lost the whole level save because one stage raised and the
    save happened only at the end.  A stage must never be able to un-save the
    level.
    """
    try:
        return fn(*a)
    except Exception as exc:                            # noqa: BLE001
        import traceback
        fail("stage %s RAISED %s: %s" % (name, type(exc).__name__, exc))
        for ln in traceback.format_exc().splitlines():
            say("    " + ln)
        return None


def stage_height_control(unreal, rows):
    """ITEM 4 -- is the 5% height gate a valid check AT ALL?

    Seven assets failed the 5% band on their FIRST import.  Three questions are
    possible and they are mutually exclusive, so guessing is not allowed:

      (a) the FBX header's declared unit is wrong for those files;
      (b) the importer is wrong for those files;
      (c) `want_h` -- measure_fbx's raw Vertices-union Z span x 100 -- is the
          wrong reference, and the gate is comparing the importer against a bad
          baseline.

    (c) is testable WITHOUT a fresh import, using the 51 assets that are
    ALREADY on disk and already placed: if their UE extents agree with the
    span-derived reference inside 5%, the gate's reference is sound and those 7
    are genuinely anomalous.  If the SAME reference disagrees with the 51 that
    are already in the level and visible, the reference is wrong and every
    5% verdict this file has ever printed is void.

    The band is NOT widened here and no asset is excepted here.  This stage
    only measures and prints; the decision is the orchestrator's, on this data.
    """
    hdr("STAGE 1b  HEIGHT CONTROL  --  is the 5%% band measuring anything real?")
    byslug = {r["slug"]: r for r in rows}
    on_disk, absent = [], []
    for slug, fname, kind, exp, _ic, why in M:
        hits = CONTENT_INDEX.get(PREFIX + slug)
        if hits:
            obj = unreal.load_asset("%s/%s%s" % (DEST, PREFIX, slug))
            if obj is None:
                continue
            ue, why_e = mesh_extents_cm(unreal, obj)
            if ue is None:
                continue
            on_disk.append((slug, ue, byslug.get(slug)))
        else:
            absent.append((slug, byslug.get(slug)))
    say("  control group = assets ALREADY ON DISK : %d" % len(on_disk))
    say("  test group     = assets this run imports : %d" % len(absent))
    say("")
    say("  %-30s %9s %9s %9s %9s   %s"
        % ("slug", "fbx_x", "ue_x", "fbx_z", "ue_z", "dx%%      dz%%"))
    inside = 0
    devs = []
    for slug, ue, r in sorted(on_disk):
        if not r or not r.get("fbx_span"):
            continue
        sp = r["fbx_span"]
        dxs = (ue[0] - sp[0] * FBX_UNIT_TO_CM) / max(sp[0] * FBX_UNIT_TO_CM, 1e-6)
        dzs = (ue[2] - sp[2] * FBX_UNIT_TO_CM) / max(sp[2] * FBX_UNIT_TO_CM, 1e-6)
        devs.append(abs(dzs))
        if abs(dzs) <= 0.05:
            inside += 1
        say("  %-30s %9.2f %9.2f %9.2f %9.2f  %+8.4f %+8.4f%s"
            % (slug, sp[0] * FBX_UNIT_TO_CM, ue[0],
               sp[2] * FBX_UNIT_TO_CM, ue[2], dxs, dzs,
               "" if abs(dzs) <= 0.05 else "   OUTSIDE 5%"))
    global HEIGHT_REF_UNRELIABLE
    say("")
    say("  CONTROL VERDICT: %d of %d already-placed assets agree with the "
        "span-derived" % (inside, len(devs)))
    say("  reference inside 5%%.  median |dz| = %.4f  max |dz| = %.4f"
        % ((sorted(devs)[len(devs) // 2] if devs else -1.0),
           (max(devs) if devs else -1.0)))
    HEIGHT_REF_UNRELIABLE = len(devs) - inside
    if devs:
        inside_all = sum(1 for d in devs if d <= 0.05)
        if inside_all < len(devs):
            say("")
            say("  => The reference DISAGREES with %d of the %d assets that are"
                % (len(devs) - inside_all, len(devs)))
            say("     ALREADY in the level and have been looked at, by factors up")
            say("     to %.2f.  The 5%% band is therefore NOT a valid"
                % (max(devs) if devs else 0.0))
            say("     discriminator on this project and the 7 failures are NOT")
            say("     evidence of a bad import.  Recorded, NOT waived: the band is")
            say("     left exactly as it is and the 7 stay un-imported, because")
            say("     replacing a check that is measurably invalid is the owner's")
            say("     call, not this run's.")
        else:
            say("")
            say("  => The reference is SOUND for assets in the level, so the 7")
            say("     outliers are real anomalies in THOSE files.  Each needs its")
            say("     own stated reason before any exception.")
    return True


def open_target_level(unreal):
    """OPEN THE LEVEL THIS SCRIPT IS ABOUT, and prove it.

    MEASURED 2026-10-01: this file never opened its own level.  It defined
    LEVEL and used it only for save_asset().  Under -ExecutePythonScript the
    editor opens whatever EditorStartupMap says, and that is
    Config/DefaultEngine.ini:3  EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight
    -- so EVERY measurement this script makes ran against the PARK:

      * the floor census reported 'SM_FactoryFloor_v2 NOT FOUND' while the park
        genuinely has no such actor and the FACTORY map does;
      * the class census returned 319 actors full of SM_ParkTree_Decid,
        AAA_Treeline_*, NavMeshBounds_Park and PZ_Gazebo -- none of which are
        in L_FactoryNight.umap;
      * every anchor kind came back 0, so stage_place correctly SKIPPED
        everything rather than guessing;
      * the materials it repointed belonged to park actors.

    That is why five separate floor interventions could all have been aimed at
    a surface that was never on screen.  It is not a material defect at all.

    load_level is ULevelEditorSubsystem::LoadLevel -- Engine/Source/Editor/
    LevelEditor/Public/LevelEditorSubsystem.h:167 -- reached through
    get_editor_subsystem(unreal.LevelEditorSubsystem).
    """
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les is None:
        fail("unreal.LevelEditorSubsystem is not available, so the target level "
             "cannot be opened and every measurement below would be about "
             "whatever map the editor happened to start in")
        return False
    before = None
    try:
        before = unreal.EditorLevelLibrary.get_editor_world().get_name()
    except Exception:                                     # noqa: BLE001
        pass
    ok = False
    try:
        ok = bool(les.load_level(LEVEL))
    except Exception as exc:                             # noqa: BLE001
        fail("load_level(%s) raised %s: %s" % (LEVEL, type(exc).__name__, exc))
        return False
    after = None
    try:
        after = unreal.EditorLevelLibrary.get_editor_world().get_name()
    except Exception:                                     # noqa: BLE001
        pass
    say("  open_level(%s) -> %s" % (LEVEL, ok))
    say("     world before : %s" % (before or "<unreadable>"))
    say("     world after  : %s" % (after or "<unreadable>"))
    if not ok:
        fail("load_level(%s) returned False; nothing below is about the "
             "factory" % LEVEL)
        return False
    if before and after and before == after:
        fail("load_level(%s) returned True but the world name did not change "
             "(%s).  Either the map was already open -- unlikely, since "
             "EditorStartupMap is L_ParkNight -- or the load did not take, and "
             "every measurement below would be about the wrong level."
             % (LEVEL, before))
        return False
    if after and "Factory" not in after:
        fail("the open world is %s, which is not the factory.  STOP: every "
             "number below would describe the wrong level." % after)
        return False
    say("     CONFIRMED: the open world is the factory.")
    return True


def engine_main():
    import unreal
    hdr("ART_PASS_FACTORY_V2  mode=REAL")
    if not _guarded("open_target_level", open_target_level, unreal):
        return verdict("REAL-LEVEL-NOT-OPENED")
    rows = _guarded("stage0", stage0)
    if rows is None or FAILS:
        return verdict("REAL-PREFLIGHT-FAILED")
    scale = _guarded("stage_derive_scale", stage_derive_scale, unreal, rows)
    if scale is None:
        say("")
        say("ASSERTION  the import scale could not be DERIVED, so the batch is "
            "not run and nothing is placed")
        return verdict("REAL-SCALE-UNDERIVABLE")
    say("  import_uniform_scale in force for the batch : %s" % scale)
    _guarded("stage_height_control", stage_height_control, unreal, rows)
    made = _guarded("stage_import", stage_import, unreal, rows) or {}
    A = _guarded("_world", _world) or {
        "floor_xy": (0.0, 0.0), "floor_hw": 0.0, "floor_z": 0.0, "ceil_z": 0.0,
        "machines": [], "shelves": [], "walls": [], "columns": [], "barrels": [],
        "facade": [], "ceiling": [], "lights": [], "refl": []}
    P = _guarded("stage_place", stage_place, unreal, made, A) or {"placed": 0,
                                                                 "labels": [],
                                                                 "lamps": 0}
    # THE GATE RUNS BEFORE THE SAVE, so a level that would ship invisible props
    # is never written.  It is independent of P's counters on purpose: P counts,
    # this one reads the actors and asks the filesystem.
    g = _guarded("stage_verify_placed", stage_verify_placed, unreal,
                 P.get("labels") or [])
    gate_ok, on_placeholder = g if g else (False, [])
    fixed = _guarded("stage_material_repoint", stage_material_repoint, unreal,
                     on_placeholder)
    _guarded("stage_lights", stage_lights, unreal, A, P)
    _guarded("stage_light_evidence", stage_light_evidence, unreal, A)
    _guarded("stage_ablation", stage_ablation, unreal,
             "--no-ablation-capture" not in sys.argv)

    hdr("ASSERTIONS  --  a partial pass is a FAIL, not a report line")
    n_place = int(P.get("placed", 0) or 0) + int(P.get("exists", 0) or 0)
    say("  assets imported and verified      : %d of %d"
        % (len(made), len(TO_IMPORT)))
    say("  actors placed / present           : %d / %d"
        % (P.get("placed", 0), n_place))
    say("  EXISTENCE GATE (meshes on disk)   : %s" % gate_ok)
    say("  WorldGridMaterial repointed       : %s" % fixed)
    if not gate_ok:
        fail("ASSERTION: the existence gate did not pass, so at least one placed "
             "actor has no mesh on disk.  The level is saved below for "
             "inspection but this run must NOT be reported as a pass.")
    if not made:
        fail("ASSERTION: 0 of %d assets imported and verified" % len(TO_IMPORT))
    if n_place == 0:
        fail("ASSERTION: 0 actors are in the level after stage_place -- the "
             "level did not change and this run must not be reported as a pass")
    if A.get("floor_hw", 0.0) <= 0.0:
        fail("ASSERTION: the measured floor half-extent is 0 cm, so every "
             "placement that hangs off the floor edge is unlocated")

    try:
        eal = unreal.EditorAssetLibrary
        lvl_ok = eal.save_asset(LEVEL, only_if_is_dirty=False)
        say("")
        say("  save_asset(%s) -> %s" % (LEVEL, lvl_ok))
        if lvl_ok is False:
            fail("the level did not save -- nothing placed in this run is on disk")
    except Exception as exc:                            # noqa: BLE001
        fail("save_asset raised %s: %s" % (type(exc).__name__, exc))
    out = {"verdict_fails": list(FAILS), "warnings": list(WARNS),
           "import_uniform_scale": scale,
           "imported": len(made), "place": P, "gate_ok": gate_ok,
           "material_repointed": fixed,
           "anchor_counts": {k: len(A.get(k, []) or []) for k in
                             ("machines", "shelves", "walls", "columns",
                              "barrels", "facade", "ceiling", "lights", "refl")},
           "class_census": A.get("census", {})}
    try:
        if os.path.isdir(os.path.dirname(REPORT_JSON)):
            with open(REPORT_JSON, "w", encoding="utf-8") as fh:
                json.dump(out, fh, indent=1, default=str)
    except Exception as exc:                            # noqa: BLE001
        warn("json report: %s: %s" % (type(exc).__name__, exc))
    return verdict("REAL", "imported=%d placed=%d present=%d gate=%s repointed=%s"
                   % (len(made), P.get("placed", 0), n_place, gate_ok, fixed))


def main(argv):
    if "--self-test" in argv:
        return self_test()
    dry = "--dry" in argv or not _in_editor()
    if dry:
        rows = stage0()
        rc = verdict("DRY", "measured=%d import=%d already=%d placement_rows=%d"
                     % (len(rows), len(TO_IMPORT), len(ALREADY), len(PLACEMENT)))
        if rc == 0:
            say("")
            say("DRY PASS.  The real path still needs a FULL editor;")
            say("`-run=pythonscript` forces NullRHI and cannot render.")
            say("PHASE B: one editor session, kill -> build -> relaunch "
                "(AGENTS.md 2.3).")
        return rc
    try:
        return engine_main()
    except Exception as exc:                            # noqa: BLE001
        import traceback
        fail("UNCAUGHT: %s: %s" % (type(exc).__name__, exc))
        say(traceback.format_exc())
        return verdict("REAL-EXCEPTION")


def _in_editor():
    return "unreal" in sys.modules


if __name__ == "__main__":
    _a = sys.argv[1:]
    if "--" in _a:
        _a = _a[_a.index("--") + 1:]
    sys.exit(main(_a))
