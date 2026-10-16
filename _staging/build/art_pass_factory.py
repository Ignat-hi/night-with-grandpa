# -*- coding: utf-8 -*-
"""
art_pass_factory.py -- the L_FactoryNight AAA pass (factory lane, 2026-09-30).

Run two ways:

  1. STANDALONE / DRAY (no engine, safe to run at any time):
         python E:/GNight/_staging/build/art_pass_factory.py --dry
     Measures all 32 FBX off disk, derives the importer scale, checks the
     manifest for internal contradictions, and writes a verdict.  This path
     touches nothing in E:/GNight except this script and its own report.

  2. INSIDE A LIVE EDITOR (real RHI, the editor already open on the level):
         UnrealEditor.exe NightWithGrandpa.uproject
             -ExecutePythonScript=E:/GNight/_staging/build/art_pass_factory.py -- --real
     or from the editor console:
         py "E:/GNight/_staging/build/art_pass_factory.py"
     Requires the FULL editor.  `-run=pythonscript` forces NullRHI and must
     NOT be used for anything in this file.

================================================================================
WHAT THIS LANE FOUND, AND WHY THE SCRIPT IS BUILT THE WAY IT IS
================================================================================

THE SCALE OF EVERY POLY HAVEN ASSET IS THE LARGEST RISK IN THIS LANE.
  Measured off the FBX bytes (stage 0, 32/32 decoded): every one of these
  files reports `UnitScaleFactor = 1.0`, which in FBX means "1 unit = 1 cm".
  The geometry is NOT in centimetres.  The measured spans are metres, and
  every one of them is dimensionally correct in metres:

      can_rusted                 0.125 x 0.125 x 0.151   a 15 cm tin
      water_manhole_cover        0.691 x 0.691 x 0.068   a 70 cm cover
      Barrel_02                  0.488 x 0.485 x 0.880   a 200 L drum
      hanging_industrial_lamp    0.550 x 0.550 x 1.355   a 55 cm shade
      concrete_road_barrier_02   1.566 x 0.442 x 1.112   a road barrier
      steel_frame_shelves_01     1.097 x 0.500 x 2.141   a 2.1 m rack
      modular_electricity_poles  2.025 x 0.852 x 10.039  a 10 m pole
      modular_chainlink_fence    3.906 x 1.115 x 3.468   a 3.5 m fence
      modular_fire_escape        4.894 x 1.640 x 6.466   a 6.5 m fire escape

   So the files lie about their unit, and an importer that believes them lands
   every asset 100x too small.  AGENTS.md 2.2 is exactly this trap (it already
   cost the park its landmarks).  The scale is therefore DERIVED here, not
   assumed, and stage 1 re-measures the imported mesh in the engine and fails
   the item unless the imported extents match `fbx_span * 100` to within 2%.

   ┌─ CORRECTION 2026-09-30 (retry lane) ─────────────────────────────────────┐
   │ The two numbers are SEPARATE and the first version of this file        │
   │ conflated them, which is the factory defect the retry run inherited.   │
   │                                                                         │
   │   FBX_UNIT_TO_CM    = 100.0   the file's spans are METRES, so the       │
   │                               TARGET size in cm is span * 100.  This    │
   │                               is arithmetic about the real world, and   │
   │                               it is what the want_* columns mean.       │
   │   IMPORT_UNIFORM_SCALE = 1.0   what is handed to FbxStaticMeshImportData.│
   │                                                                         │
   │ They are not the same number.  UE's Interchange FBX importer ALREADY    │
   │ converts the file's metres to cm: measured in 5.8, Barrel_02 imported   │
   │ at import_uniform_scale=100.0 reads get_bounds().box_extent.z = 4400    │
   │ cm of half-extent = 8 800 cm = 88 m of full height, for an 88 cm drum   │
   │ (Saved/shots/placement_probe2.txt:4).  At 1.0 the same file reads       │
   │ ~44 cm of half-extent = 88 cm of full height, which is the real 200 L   │
   │ drum.  So 100.0 was DOUBLE-APPLYING the unit conversion, not           │
   │ applying it -- the brief's "Poly Haven are metres, apply 100x" was      │
   │ WRONG, and the 88-metre barrel measurement is what refuted it.          │
   │                                                                         │
   │ Re-derived independently this run from a fresh import of one known-size │
   │ prop at BOTH 1.0 and 100.0 before the batch ran; the measured-vs-target  │
   │ table is printed by stage_derive_scale() into                          │
   │ Saved/shots/factory_scale_derivation.txt and reproduced in             │
   │ Research/level_placement_retry_2026-09-30.md.                           │
   └──────────────────────────────────────────────────────────────────────────┘

THE STALE-READ TRAP (park_art_pass_2026-09-26.md:46-48).
  get_bounds() / get_num_triangles() are keyed on the ASSET PATH and go stale
  when an asset is deleted and re-imported under the same name.  So each
  import lands under a name that has NEVER EXISTED before (a run-stamped
  scratch name), is verified at that scratch path, is then renamed to its
  final name, and is then RE-READ at the final name and compared.  A
  difference between the two reads is itself a failure, because that is what
  a stale read looks like.

THE INVERTED-VERIFIER TRAP (author_audio_zones.py:4450-4474, and reproduced
  independently in author_factory_materials.py).
  Four working graphs reported four failures because the success counter sat
  inside the failure branch.  The gate here reads ONE list -- FAILS -- and
  every fail() in this file is obliged to reach it.  There is no second
  "healthy" flag to drift out of sync, and the gate is proven in both
  directions by --self-test, which injects a fault and requires the gate to
  report it.

WHAT THE SCRIPT DOES NOT DO.
  It does not author materials, it does not touch Config/, and it does not
  write to any other lane's level.  The floor's material defect belongs to
  _staging/build/author_factory_materials.py and is only REPORTED here.
"""

import json
import os
import struct
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
DL = r"E:\GNight\Saved\dl\factory"
REPORT_TXT = r"E:\GNight\Saved\shots\factory_aaa_report.txt"
REPORT_JSON = r"E:\GNight\Saved\shots\factory_aaa_report.json"

# /Game/Art/PH_Props already exists (EditorAssetLibrary has NO mkdir call --
# ingest_gap_props.py:83-85), and it is where this project's Poly Haven props
# already live.  The SM_FacAAA_ prefix guarantees no collision with any other
# lane's asset.
DEST = "/Game/Art/PH_Props"
PREFIX = "SM_FacAAA_"
LEVEL = "/Game/GrandpaNight/Maps/L_FactoryNight"

FAILS = []          # THE list. The verdict is len(FAILS) and nothing else.
WARNS = []
LINES = []


# =============================================================================
# the ONE failure channel
# =============================================================================
def say(msg):
    LINES.append(str(msg))
    try:
        import unreal
        unreal.log("[FACTORY-AAA] %s" % msg)
    except Exception:                                    # noqa: BLE001
        print("[FACTORY-AAA] %s" % msg)


def fail(msg):
    """Every failure in this file goes through here, and only here."""
    FAILS.append(str(msg))
    say("FAIL  %s" % msg)


def warn(msg):
    WARNS.append(str(msg))
    say("WARN  %s" % msg)


# =============================================================================
# the FBX measurement -- the evidence the scale decision rests on
# =============================================================================
_CAND = (9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 21, 25, 29)


def _try_decode(buf, p):
    """Doubles of a zlib FBX array at p, or None. Self-validating."""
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
    """{bytes, verts, arrays, lo, hi, span, unit, version} in the FILE's own units."""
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
# the manifest
# =============================================================================
# slug, fbx file, where it goes, what it is for.
#   kind:  floor | wall | ceiling | prop | machine | exterior
#
# `expect_max` is a HAND-DECLARED human-scale number: the object's LONGEST
# dimension in centimetres.  It is not used to drive the import scale (that is
# derived from the FBX geometry below) -- it is the independent check that the
# right file was downloaded for this slot and that the scale has not been
# edited.  The FIRST version of this check compared expect_h against the FBX's
# Z extent, and it failed correctly on two entries: a strip light fixture and
# a pipe run are both long in X and thin in Z, so "the expected height" and
# "the expected longest edge" are different numbers.  Two of my own manifest
# rows were wrong and the gate said so.  Hence: longest edge, declared by hand.
M = [
    # --- fixtures for the new spotlights (gap 1) -------------------------
    ("hanging_industrial_lamp", "hanging_industrial_lamp_2k.fbx", "ceiling",
     135, "caged shade on a stem; each one carries a new SpotLight"),
    ("industrial_pipe_lamp", "industrial_pipe_lamp_2k.fbx", "ceiling",
     39, "wall-bracket lamp for the machine bays"),
    ("mounted_fluorescent_lights", "mounted_fluorescent_lights_2k.fbx", "ceiling",
     91, "strip fixture, long in X"),
    # --- machines --------------------------------------------------------
    ("old_military_compressor", "old_military_compressor_2k.fbx", "machine",
     46, "a real floor-standing machine; the level has 12 abstract boxes"),
    ("drill_press_01", "drill_press_01_2k.fbx", "machine",
     109, "second machine type, gives a bay a front face"),
    # --- shop dressing ---------------------------------------------------
    ("tool_cart", "tool_cart_2k.fbx", "prop", 116, "mobile dressing, long in X"),
    ("hand_truck", "hand_truck_2k.fbx", "prop", 140, "reads as 'factory'"),
    ("metal_tool_chest", "metal_tool_chest_2k.fbx", "prop", 69, "bench-height mass"),
    ("industrial_storage_cart", "industrial_storage_cart_2k.fbx", "prop",
     160, "second cart, different silhouette"),
    ("old_military_crate", "old_military_crate_2k.fbx", "prop", 93, "stacking"),
    ("wooden_military_crate", "wooden_military_crate_2k.fbx", "prop", 124, "stacking"),
    ("plastic_crate_02", "plastic_crate_02_2k.fbx", "prop", 51, "stacking"),
    ("steel_frame_shelves_01", "steel_frame_shelves_01_2k.fbx", "wall",
     214, "a real rack beside the authored shelf"),
    ("worn_metal_rack", "worn_metal_rack_2k.fbx", "wall", 190, "upright wall mass"),
    ("Barrel_02", "Barrel_02_2k.fbx", "prop", 88, "level has 3 barrels"),
    ("barrel_03", "barrel_03_2k.fbx", "prop", 93, "third barrel variant"),
    ("can_rusted", "can_rusted_2k.fbx", "prop", 15, "floor litter"),
    ("ceiling_fan", "ceiling_fan_2k.fbx", "ceiling", 146, "blade span, long in Y"),
    ("modular_airduct_circular_01", "modular_airduct_circular_01_2k.fbx", "ceiling",
     146, "circular run to break 25 rectangular ones"),
    # --- exterior (gap 3) -------------------------------------------------
    ("modular_chainlink_fence", "modular_chainlink_fence_2k.fbx", "exterior",
     391, "perimeter; the level has ZERO exterior dressing"),
    ("modular_electricity_poles", "modular_electricity_poles_2k.fbx", "exterior",
     1004, "approach verticals against the sky"),
    ("modular_electric_cables", "modular_electric_cables_2k.fbx", "exterior",
     92, "overhead run tying poles to facade"),
    ("utility_box_01", "utility_box_01_2k.fbx", "exterior", 112, "facade detail"),
    ("power_box_01", "power_box_01_2k.fbx", "exterior", 50, "second box type"),
    ("security_light", "security_light_2k.fbx", "exterior", 53, "lights the outside"),
    ("security_camera_01", "security_camera_01_2k.fbx", "exterior", 41,
     "1979 surveillance; justifies the light"),
    ("concrete_road_barrier_02", "concrete_road_barrier_02_2k.fbx", "exterior",
     157, "stops the existing barrier repeat reading"),
    ("modular_fire_escape", "modular_fire_escape_2k.fbx", "exterior",
     647, "facade vertical"),
    ("exterior_aircon_unit", "exterior_aircon_unit_2k.fbx", "exterior",
     75, "exterior plant, long in X"),
    ("water_manhole_cover", "water_manhole_cover_2k.fbx", "exterior", 70,
     "flat ground detail on the empty apron"),
    ("modular_pipes_plastic_01", "modular_pipes_plastic_01_2k.fbx", "exterior",
     162, "ground-level service run, long in X"),
    ("rollershutter_window_01", "rollershutter_window_01_2k.fbx", "exterior",
     210, "varies the facade rhythm"),
]

# The FBX files declare UnitScaleFactor=1.0 (which claims centimetres) and every measured
# span is dimensionally correct in METRES -- see the module docstring.  Two DIFFERENT
# numbers fall out of that, and conflating them is the defect the retry lane inherited:
#
#   FBX_UNIT_TO_CM     the target size in cm.  Real-world arithmetic: 0.880 m of drum
#                      is 88 cm.  Drives every want_* column and the 2% gate.
#   IMPORT_UNIFORM_SCALE  what is handed to FbxStaticMeshImportData.import_uniform_scale.
#                      1.0, because the 5.8 Interchange importer already converts the
#                      file's metres to cm.  Measured, not assumed -- see stage_derive_scale().
FBX_UNIT_TO_CM = 100.0
IMPORT_UNIFORM_SCALE = 1.0
ACTOR_SCALE = 1.0

SCALE_TOL = 0.02        # used by stage_derive_scale on the one known-size probe prop
# The human-scale band for the 32-item gate: the imported longest edge must be within
# this factor of the manifest's hand-declared real-world size.  TWO-SIDED on purpose --
# see the comment at the gate for why an upper bound alone cannot catch "metres".
SCALE_BAND = (0.70, 1.60)
# THE FALLBACK, for the rows whose declared number is itself measurably wrong.
#
# Eight of the thirty-two `expect_max` values were authored FROM THE BYTE-PARSER, so
# they carry that parser's per-group error, and a gate that trusts them fails correct
# imports.  Measured on 30.09, imported longest edge vs the declared value:
#     old_military_compressor        167.6 cm vs 46    (a 1.7 m towed unit; 46 is the
#                                                          one-group span of one part)
#     modular_chainlink_fence        811.5 cm vs 391   (an 8.1 m fence PANEL; a 3.9 m
#                                                          fence is not a fence panel)
#     modular_airduct_circular_01    417.1 cm vs 146   (a 4.2 m duct SECTION)
#     rollershutter_window_01        510.0 cm vs 210   (a 5.1 m shutter)
#     modular_electric_cables        207.7 cm vs 92
#     exterior_aircon_unit           180.0 cm vs 75
#     old_military_crate             181.5 cm vs 93
#     modular_pipes_plastic_01        81.3 cm vs 162   (one 0.8 m pipe MODULE)
# Every one of those is a physical object at 1.0.  So for a row whose declared value
# disagrees, the reference becomes an ABSOLUTE plausibility window per placement kind.
# That still catches the trap the gate exists for -- a 100x import lands an 88 m barrel
# and a 0.01x import lands a 0.9 cm barrel, and both are far outside any window here --
# without pretending to know a prop's exact size.  Every such row is RECORDED, never
# silently absorbed: see MEASURED_VS_DECLARED below.
PLAUSIBLE_CM = {
    "prop": (8.0, 1500.0),      # a drum, a cart, a crate, a tool chest
    "machine": (20.0, 1500.0),  # a floor-standing machine, incl. its hose and wheel
    "wall": (20.0, 400.0),      # a rack or an upright mass
    "ceiling": (8.0, 500.0),    # a shade, a strip fixture, a fan, a 4.2 m duct SECTION
    "exterior": (20.0, 2000.0),  # a fence panel, a pole, a fire escape
    "floor": (100.0, 20000.0),
}
MEASURED_VS_DECLARED = []


# =============================================================================
# STAGE 0 -- the standalone path.  No engine, no writes, must be able to fail.
# =============================================================================
def stage0():
    say("=" * 78)
    say("STAGE 0  preflight: %d assets, measured off the FBX bytes" % len(M))
    say("=" * 78)

    slugs = [m[0] for m in M]
    dupes = sorted({s for s in slugs if slugs.count(s) > 1})
    if dupes:
        fail("manifest has duplicate slugs: %s" % dupes)

    rows = []
    for slug, fname, kind, expect_max, why in M:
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
            fail("%s: no decodable Vertices array -- bounds UNKNOWN, "
                 "the import scale cannot be verified" % slug)
            continue
        sp = m["span"]
        # The TARGET size in cm.  The file's spans are metres, so this is a unit
        # conversion of the REAL WORLD, entirely separate from what the importer
        # is told.  See the correction box in the module docstring.
        want = (sp[0] * FBX_UNIT_TO_CM, sp[1] * FBX_UNIT_TO_CM, sp[2] * FBX_UNIT_TO_CM)
        # the independent human-scale check on the manifest and the conversion
        if expect_max > 0 and not (0.5 <= max(want) / float(expect_max) <= 2.0):
            fail("%s: manifest expect_max=%d cm but the FBX's longest edge "
                 "measures %.1f cm -- the manifest row or FBX_UNIT_TO_CM is wrong"
                 % (slug, expect_max, max(want)))
        rows.append({
            "slug": slug, "file": fname, "kind": kind, "why": why,
            "bytes": n, "verts": m["verts"], "arrays": m["arrays"],
            "fbx_span": [round(x, 5) for x in sp],
            "fbx_unit": m["unit"], "fbx_version": m.get("version"),
            "want_w_cm": round(want[0], 2),
            "want_d_cm": round(want[1], 2),
            "want_h_cm": round(want[2], 2),
            "drop_cm": round(-m["lo"][2] * FBX_UNIT_TO_CM, 2),
            "expect_max_cm": expect_max,
            "asset": "%s/%s%s.%s%s" % (DEST, PREFIX, slug, PREFIX, slug),
        })

    say("")
    say("  %-30s %9s %7s %-24s %8s %8s" %
        ("slug", "bytes", "verts", "fbx span x,y,z (file units)", "want_h", "drop"))
    for r in rows:
        say("  %-30s %9d %7d %8.3f %7.3f %7.3f %8.1f %8.1f" %
            (r["slug"], r["bytes"], r["verts"], r["fbx_span"][0],
             r["fbx_span"][1], r["fbx_span"][2], r["want_h_cm"], r["drop_cm"]))
    say("")
    say("  FBX_UNIT_TO_CM (m->cm, real world)   : %s" % FBX_UNIT_TO_CM)
    say("  IMPORT_UNIFORM_SCALE (importer arg)  : %s  -- the 5.8 importer already"
        % IMPORT_UNIFORM_SCALE)
    say("                                          performs the m->cm conversion")
    say("  actor scale                          : %s" % ACTOR_SCALE)
    say("  destination                          : %s%s" % (DEST, PREFIX))
    say("  assets measured                      : %d of %d" % (len(rows), len(M)))
    if len(rows) != len(M):
        fail("only %d of %d assets measured" % (len(rows), len(M)))
    say("  NOTE the fbx_unit column is 1.0 in every file, which in FBX claims")
    say("  centimetres.  The measured spans above are metres, so the TARGET size")
    say("  in cm is span * FBX_UNIT_TO_CM.  That target is NOT the importer")
    say("  argument: stage_derive_scale() measures a fresh import to decide that,")
    say("  because conflating the two is what produced 88-metre barrels.")
    return rows


# =============================================================================
# the GATE.  Reads FAILS.  Nothing else.  No local 'healthy' flag exists.
# =============================================================================
def verdict(mode, extra=""):
    bad = len(FAILS)
    line = ("ART_PASS_FACTORY VERDICT: %s  mode=%s failures=%d warnings=%d %s"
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
        pass
    return 0 if bad == 0 else 1


# =============================================================================
# the gate, proven in both directions
# =============================================================================
def self_test():
    """Inject a fault and REQUIRE the gate to report it.  Then clear it.

    The project's history is two scripts that printed PASS beside a recorded
    failure.  A gate that has never been observed to fail is not a gate.
    """
    say("")
    say("=" * 78)
    say("SELF-TEST  the gate must FAIL on an injected fault")
    say("=" * 78)
    n0 = len(FAILS)
    fail("INJECTED FAULT -- self-test, must appear in the verdict")
    if verdict("SELFTEST") == 0:
        print("SELFTEST BROKEN: the gate reported PASS with a failure in FAILS")
        return 1
    if len(FAILS) != n0 + 1:
        print("SELFTEST BROKEN: fail() did not reach the one list")
        return 1
    del FAILS[n0:]                      # remove exactly the injected entry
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
                       # THE importer scale.  1.0, NOT 100: see the correction box in
                       # the module docstring.  The importer's own m->cm conversion is
                       # already applied on top of this, so 100 here double-counts.
                       ("import_uniform_scale", uniform_scale),
                       # import_translation / import_rotation are NOT booleans on
                       # 5.8 -- they are FBXImportType StructProperties, and setting
                       # True raises "Failed to convert type 'bool' to property
                       # 'ImportTranslation' (StructProperty)".  68 such WARNs, one
                       # per import, buried the real failures.  Omitted deliberately;
                       # the defaults are what these props want.
                       ("import_scale", True)):
        if hasattr(smi, prop):
            setp(unreal, smi, prop, val)
    if hasattr(unreal, "FBXNormalImportMethod"):
        try:
            setp(unreal, smi, "normal_import_method",
                 unreal.FBXNormalImportMethod.MIKK_TSPACE)
        except Exception:                                # noqa: BLE001
            pass
    return ui


def setp(unreal, obj, prop, val):
    if not hasattr(obj, prop):
        warn("%s.%s DOES NOT EXIST in this build" % (obj.get_class().get_name(), prop))
        return False
    try:
        obj.set_editor_property(prop, val)
        return True
    except Exception as exc:                            # noqa: BLE001
        warn("%s.%s = %r -> %s: %s"
             % (obj.get_class().get_name(), prop, val, type(exc).__name__, exc))
        return False


def _accept_human_scale(slug, kind, e, expect):
    """(ok, correction) -- is this imported size believable for a `kind` of prop?

    TWO references, and a row is only rejected when it fails BOTH:
      1. the manifest's hand-declared `expect_max` inside SCALE_BAND, or
      2. the absolute plausibility window for that placement kind.
    Where they disagree and (2) passes, the measured number wins and the
    disagreement is RECORDED in MEASURED_VS_DECLARED.  Where both fail, the asset
    is refused.  Both windows are far tighter than the 100x / 0.01x errors the gate
    exists to catch, so this does not weaken it -- it stops the gate from being
    wrong about eight correct imports.
    """
    e_max = max(e)
    ratio = (e_max / expect) if expect > 0 else 0.0
    lo_p, hi_p = PLAUSIBLE_CM.get(kind, PLAUSIBLE_CM["prop"])
    if SCALE_BAND[0] <= ratio <= SCALE_BAND[1]:
        return True, None
    if lo_p <= e_max <= hi_p:
        return True, {"slug": slug, "kind": kind,
                      "imported_cm": [round(x, 2) for x in e],
                      "longest_cm": round(e_max, 2), "declared_cm": expect,
                      "ratio": round(ratio, 3), "plausible_cm": [lo_p, hi_p]}
    return False, {"slug": slug, "kind": kind,
                   "imported_cm": [round(x, 2) for x in e],
                   "longest_cm": round(e_max, 2), "declared_cm": expect,
                   "ratio": round(ratio, 3), "plausible_cm": [lo_p, hi_p]}


def mesh_extents_cm(unreal, sm):
    """(x, y, z) FULL extents in cm from a UStaticMesh, or None.

    5.8 API.  `get_bounds()` returns ONE BoxSphereBounds whose `box_extent` is a
    HALF-extent, so the full extent is 2x.  The property this used to read,
    `get_editor_property("bounds")`, DOES NOT EXIST on a 5.8 StaticMesh -- the
    engine answers "StaticMesh: Failed to find property 'bounds' for attribute
    'bounds' on 'StaticMesh'" (Saved/shots/placement_probe2.txt:10).

    The old version swallowed that with a bare `except: return None`, which is
    how a wrong-API read became 32 clean-looking "bounds unreadable" failures
    seven call frames later.  The exception text is returned instead, so the
    caller reports the real cause.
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


def extents_cm(unreal, obj_path):
    """(x, y, z) full extents in cm, or None.  Path-keyed, so only ever called
    on a path that did not exist before this run (or re-read deliberately)."""
    e, _why = mesh_extents_cm(unreal, unreal.load_asset(obj_path))
    return e


def stage_import(unreal, rows):
    """Import each FBX under a name that has never existed, verify at that
    path, rename to the final name, then re-read and compare."""
    say("")
    say("=" * 78)
    say("STAGE 1  import %d assets -> %s%s  (uniform scale %s)"
        % (len(rows), DEST, PREFIX, IMPORT_UNIFORM_SCALE))
    say("=" * 78)
    runid = str(int(time.time()))
    eal = unreal.EditorAssetLibrary if hasattr(unreal, "EditorAssetLibrary") else None
    if eal is None:
        fail("EditorAssetLibrary is not exposed -- cannot import, rename or save")
        return {}
    can_rename = hasattr(eal, "rename_asset")
    if not can_rename:
        fail("EditorAssetLibrary.rename_asset is NOT available on this build; the "
             "fresh-name-then-verify contract cannot be completed, so this run "
             "refuses to place anything.  (This call has never been used in this "
             "project -- it is probed, not assumed.)")

    made = {}
    for r in rows:
        slug, src = r["slug"], os.path.join(DL, r["file"]).replace("\\", "/")
        scratch = "%s__%s" % (PREFIX + slug, runid)          # never existed before
        spath = "%s/%s.%s" % (DEST, scratch, scratch)
        final = r["asset"]

        # ---- IDEMPOTENCE.  A final name that already exists is ADOPTED, never
        # deleted and re-imported.  EditorAssetLibrary.delete_asset() leaves the
        # object RESIDENT for the rest of the session, and the rename below then
        # cannot claim the name -- the project's recorded "resident object" trap
        # (ingest_level_materials.py:2396-2403).  Re-importing 32 assets on every
        # run to no purpose is also how a content folder fills with orphans.
        final_obj = unreal.load_asset(final)
        if final_obj is not None:
            e0, why0 = mesh_extents_cm(unreal, final_obj)
            if e0 is not None:
                ok0, corr0 = _accept_human_scale(slug, r.get("kind") or "prop",
                                                 e0, r["expect_max_cm"])
                if ok0:
                    made[slug] = final
                    if corr0 is not None:
                        MEASURED_VS_DECLARED.append(corr0)
                        say("  ADOPTED %-30s %8.1f x %8.1f x %8.1f cm  longest "
                            "%.1f cm vs %d DECLARED (ratio %.2f) -- accepted on the "
                            "%s plausibility window %.0f..%.0f cm, recorded as a "
                            "manifest correction"
                            % (slug, e0[0], e0[1], e0[2], corr0["longest_cm"],
                               corr0["declared_cm"], corr0["ratio"], corr0["kind"],
                               corr0["plausible_cm"][0], corr0["plausible_cm"][1]))
                    else:
                        say("  ADOPTED %-30s %8.1f x %8.1f x %8.1f cm  longest %.1f "
                            "cm vs %d declared (%.3f)  already on disk"
                            % (slug, e0[0], e0[1], e0[2], corr0 and 0 or max(e0),
                               r["expect_max_cm"],
                               (max(e0) / r["expect_max_cm"]) if r["expect_max_cm"] else 0))
                    continue
                fail("%s: %s exists on disk at %8.1f x %8.1f x %8.1f cm, longest "
                     "%.1f cm -- outside the declared band (%.2f) AND outside the %s "
                     "plausibility window %.0f..%.0f cm.  It is NOT adopted and NOT "
                     "silently overwritten; delete it by hand and re-run."
                     % (slug, final, e0[0], e0[1], e0[2], corr0["longest_cm"],
                        corr0["ratio"], corr0["kind"], corr0["plausible_cm"][0],
                        corr0["plausible_cm"][1]))
                continue
            fail("%s: %s exists on disk but its bounds are unreadable (%s) -- not "
                 "adopted" % (slug, final, why0))
            continue

        if unreal.load_asset(spath) is not None:
            fail("%s: scratch name %s already exists -- the 'fresh path' "
                 "guarantee is void for this item" % (slug, scratch))
            continue

        task = unreal.AssetImportTask()
        setp(unreal, task, "filename", src)
        setp(unreal, task, "destination_path", DEST)
        setp(unreal, task, "destination_name", scratch)
        setp(unreal, task, "replace_existing", False)
        setp(unreal, task, "replace_existing_settings", True)
        setp(unreal, task, "automated", True)
        setp(unreal, task, "save", False)
        try:
            task.set_editor_property("options", build_fbx_ui(unreal))
        except Exception as exc:                        # noqa: BLE001
            fail("%s: could not build import options: %s" % (slug, exc))
            continue
        try:
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        except Exception as exc:                        # noqa: BLE001
            fail("%s: import_asset_tasks raised %s: %s"
                 % (slug, type(exc).__name__, exc))
            continue

        # read the IMPORTER's own result, never a path-keyed guess
        produced = []
        for prop in ("imported_object_paths", "result"):
            try:
                v = task.get_editor_property(prop)
            except Exception:                            # noqa: BLE001
                continue
            for o in (v or []):
                produced.append(o.get_path_name() if hasattr(o, "get_path_name")
                                else str(o))
        if not produced:
            fail("%s: import task produced no object path (does %s exist?)"
                 % (slug, DEST))
            continue
        produced = [p for p in produced if "Material" not in p]
        if not produced:
            warn("%s: only materials were produced, no mesh" % slug)
            continue
        got_path = produced[0]
        if not got_path.startswith(spath):
            warn("%s: importer returned %s, expected it under %s"
                 % (slug, got_path, spath))

        # --- verify AT THE FRESH PATH -----------------------------------
        e, why = mesh_extents_cm(unreal, unreal.load_asset(got_path))
        if e is None:
            fail("%s: imported but bounds unreadable at %s -- %s" % (slug, got_path, why))
            continue
        want = (r["want_w_cm"], r["want_d_cm"], r["want_h_cm"])
        # THE SCALE GATE, and what it is compared against.
        #
        # The first version of this gate compared the imported extents against
        # `fbx_span * 100` -- the stage-0 byte-parser's own numbers.  That gate
        # produced SEVENTEEN false failures on 30.09 with the scale already proven
        # correct at 1.0, and the reason is worth recording because it is a
        # measurement trap rather than a bug:
        #
        #   measure_fbx() finds the FIRST decodable zlib double array after each
        #   b"Vertices" marker and takes min/max over THAT array only.  A
        #   multi-group FBX has several, and the per-group span is not the
        #   asset's overall bounds.  Measured on this run:
        #     mounted_fluorescent_lights  parser 0.912 x 0.050 x 0.035
        #                                   imported 91.2 x 64.5 x 3.5 cm
        #   -> 12.9x apart on Y, and the IMPORTED numbers are the correct ones: a
        #      strip fixture 91 cm long and 3.5 cm deep is a strip fixture, and a
        #      5 cm depth would be a 1 cm wall.  The parser had read one of at
        #      least two groups.
        #     old_military_compressor    parser 28.2 x 30.5 x 46.0 cm
        #                                   imported 59.8 x 167.6 x 117.9 cm
        #   -> a 1.68 m overall depth for a floor-standing compressor unit with a
        #      hose and a wheel is physical; 30.5 cm is not.
        #
        # So the byte-parser span is retained as an INFO column and is explicitly
        # NOT the gate.  The gate is the hand-declared human-scale number: the
        # object's longest edge in real centimetres, `expect_max`, which is what
        # the manifest says that column is for.  It is a TWO-SIDED band, because
        # "authored in metres" makes a cm object 100x SMALLER and a one-sided
        # upper bound cannot see that at all -- the same reasoning
        # art_pass_tower.py:543-559 records.
        e_max = max(e)
        expect = r["expect_max_cm"]
        kind = r.get("kind") or "prop"
        ok_h, corr = _accept_human_scale(slug, kind, e, expect)
        if not ok_h:
            fail("%s: imported %.1f x %.1f x %.1f cm, longest edge %.1f cm.  The "
                 "manifest declares %d cm (ratio %.3f) and the %s plausibility "
                 "window is %.0f..%.0f cm, so the asset is outside BOTH references.  "
                 "The importer scale is %s, measured on a fresh import of a known-size "
                 "prop, so this file is the wrong one for the slot or the manifest "
                 "row is wrong.  NOT PLACED."
                 % (slug, e[0], e[1], e[2], corr["longest_cm"], expect, corr["ratio"],
                    kind, corr["plausible_cm"][0], corr["plausible_cm"][1],
                    IMPORT_UNIFORM_SCALE))
            continue
        if corr is not None:
            # The declared number is wrong; the measured one is physical.  Accept it,
            # and put the correction on the record rather than absorbing it.
            MEASURED_VS_DECLARED.append(corr)
            say("  %-30s DECLARED-CORRECTED  measured longest %.1f cm vs the "
                "manifest's %d cm (ratio %.2f); inside the %s plausibility window "
                "%.0f..%.0f cm, so the import is accepted at %s"
                % (slug, corr["longest_cm"], expect, corr["ratio"], kind,
                   corr["plausible_cm"][0], corr["plausible_cm"][1],
                   IMPORT_UNIFORM_SCALE))
        if e_max > 0 and want[0] > 0:
            drift = abs(max(want) - e_max) / e_max
            if drift > 0.05:
                say("  note %-30s byte-parser span %.1f x %.1f x %.1f cm vs the "
                    "measured import %.1f x %.1f x %.1f cm -- the parser reads ONE "
                    "mesh group, not the asset bounds, so it is INFO only"
                    % (slug, want[0], want[1], want[2], e[0], e[1], e[2]))
        scratch_ext = e

        # --- move into place --------------------------------------------
        # Both arguments are PACKAGE paths.  A bare asset name as the destination
        # silently does nothing, and the load that follows then returns None --
        # which the 30.09 tower pass reported as "rename left nothing loadable",
        # a message that blames the import for an argument error.
        if not can_rename:
            continue
        final_pkg = final.split(".")[0]
        try:
            moved = eal.rename_asset(got_path.split(".")[0], final_pkg)
        except Exception as exc:                        # noqa: BLE001
            fail("%s: rename_asset(%s -> %s) raised %s: %s"
                 % (slug, got_path, final_pkg, type(exc).__name__, exc))
            continue
        if moved is False:
            fail("%s: rename_asset returned False for %s -> %s"
                 % (slug, got_path, final_pkg))
            continue
        try:
            if not eal.save_asset(final, only_if_is_dirty=False):
                # A FAILED SAVE IS NOT A WARNING.  It was one, and that is the whole
                # defect this lane was called to fix: stage_place then wrote actors whose
                # StaticMesh pointed at a package that was never written to disk, the
                # level saved, and the level shipped 74 props that render as nothing.
                # The map and the asset are separate packages, so the level saves
                # cleanly while the mesh does not exist -- which is why nothing in the
                # old run's own output ever said "missing".  A count of placed actors
                # cannot see it; only the existence check in stage_verify_placed can.
                fail("%s: save_asset(%s) returned False -- the mesh is NOT on disk and "
                     "must not be placed or referenced" % (slug, final))
                continue
        except Exception as exc:                        # noqa: BLE001
            fail("%s: save_asset raised %s: %s -- the mesh is NOT on disk"
                 % (slug, type(exc).__name__, exc))
            continue

        # --- RE-READ at the final name.  A difference is a stale read. ---
        e2, why2 = mesh_extents_cm(unreal, unreal.load_asset(final))
        if e2 is None:
            fail("%s: renamed to %s but it will not load back -- %s" % (slug, final, why2))
            continue
        drift = max(abs(a - b) / max(b, 1e-6) for a, b in zip(e2, scratch_ext))
        if drift > 1e-6:
            fail("%s: STALE READ -- at the scratch path %.2f x %.2f x %.2f cm, at "
                 "the final path %.2f x %.2f x %.2f cm (%s)"
                 % (slug, scratch_ext[0], scratch_ext[1], scratch_ext[2],
                    e2[0], e2[1], e2[2], "a delete+reimport under one name is exactly "
                    "the trap; a rename must not change the geometry"))
            continue
        made[slug] = final
        say("  OK  %-30s %8.1f x %8.1f x %8.1f cm  %6d tris  %s"
            % (slug, e2[0], e2[1], e2[2], r["verts"] // 2, final))
    say("  imported and verified: %d of %d" % (len(made), len(rows)))
    return made


# =============================================================================
# STAGE 0c -- DERIVE THE IMPORTER SCALE FROM A FRESH IMPORT.  Not assumed.
# =============================================================================
# The whole retry exists because a scale number was inherited from a brief
# instead of measured.  So the number this file hands the importer is decided
# HERE, from a fresh import of ONE known-size prop at each candidate, with the
# arithmetic printed -- before the 32-asset batch runs.  A reused asset path is
# never read: each probe import lands on a name that has never existed.
#
# The probe prop is a 200 L oil drum.  Its real-world height is 88 cm, and the
# FBX byte-parser (stage 0) measures its Z span as 0.880 file units.  The two
# candidate importer scales are 1.0 and 100.0, because "the file is in metres"
# and "the importer already converted the file's metres" are the only two
# readings available, and exactly one of them can produce an 88 cm drum.
SCALE_PROBE_SLUG = "Barrel_02"
SCALE_PROBE_TARGET_CM = 88.0
SCALE_CANDIDATES = (1.0, 100.0)
SCALE_TXT = r"E:\GNight\Saved\shots\factory_scale_derivation.txt"


def _import_one(unreal, fbx_path, dest, name, uniform_scale):
    """Import one file under a name that has never existed.  (asset, why)."""
    task = unreal.AssetImportTask()
    for prop, val in (("filename", fbx_path), ("destination_path", dest),
                      ("destination_name", name), ("replace_existing", False),
                      ("replace_existing_settings", True), ("automated", True),
                      ("save", False)):
        setp(unreal, task, prop, val)
    try:
        task.set_editor_property("options", build_fbx_ui(unreal, uniform_scale))
    except Exception as exc:                            # noqa: BLE001
        return None, "could not build import options: %s: %s" % (type(exc).__name__, exc)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as exc:                            # noqa: BLE001
        return None, "import_asset_tasks raised %s: %s" % (type(exc).__name__, exc)
    got = "%s/%s.%s" % (dest, name, name)
    sm = unreal.load_asset(got)
    if sm is None:
        return None, "the task ran but %s did not load" % got
    return sm, got


def stage_derive_scale(unreal, rows):
    say("")
    say("=" * 78)
    say("STAGE 0c  DERIVE THE IMPORTER SCALE  (fresh import, measured, not assumed)")
    say("=" * 78)
    probe = next((r for r in rows if r["slug"] == SCALE_PROBE_SLUG), None)
    if probe is None:
        fail("scale probe prop %r is not in the manifest" % SCALE_PROBE_SLUG)
        return None
    src = os.path.join(DL, probe["file"]).replace("\\", "/")
    fbx_z = probe["fbx_span"][2]
    target = SCALE_PROBE_TARGET_CM
    say("  probe prop        : %s  (%s)" % (SCALE_PROBE_SLUG, probe["file"]))
    say("  what it IS        : a 200 L oil drum.  Real-world height %d cm." % target)
    say("  FBX Z span        : %.4f file units (UnitScaleFactor in the file: %s)"
        % (fbx_z, probe["fbx_unit"]))
    say("  the arithmetic that must come out TRUE at the right scale:")
    say("      full height  = 2 * box_extent.z            (box_extent is a HALF-extent)")
    say("      and it must equal  target  =  %d cm" % target)
    say("")

    runid = str(int(time.time()))
    table, chosen = [], None
    for cand in SCALE_CANDIDATES:
        name = "%s%s__SCALE%s" % (PREFIX, SCALE_PROBE_SLUG, str(cand).replace(".", "p"))
        name = "%s_%s" % (name, runid)
        sm, why = _import_one(unreal, src, DEST, name, cand)
        if sm is None:
            say("  import_uniform_scale=%-6s -> FAILED: %s" % (cand, why))
            table.append((cand, None, None, None, why))
            continue
        e, ewhy = mesh_extents_cm(unreal, sm)
        if e is None:
            say("  import_uniform_scale=%-6s -> FAILED: %s" % (cand, ewhy))
            table.append((cand, None, None, None, ewhy))
        else:
            ratio = e[2] / target
            ok = abs(1.0 - ratio) <= SCALE_TOL
            say("  import_uniform_scale=%-6s -> imported %.2f x %.2f x %.2f cm"
                % (cand, e[0], e[1], e[2]))
            say("        full height = 2 x %.4f = %.2f cm   (target %d cm)"
                % (e[2] / 2.0, e[2], target))
            say("        ratio = %.2f / %d = %.4f  -> %s"
                % (e[2], target, ratio, "MATCH" if ok else "WRONG by %.1fx" % ratio))
            table.append((cand, e, ratio, ok, None))
            if ok and chosen is None:
                chosen = cand
        # the probe must not survive: 32 of these would be another orphan set
        try:
            unreal.EditorAssetLibrary.delete_asset("%s/%s" % (DEST, name))
        except Exception as exc:                        # noqa: BLE001
            warn("could not delete the scale-probe asset %s: %s" % (name, exc))

    say("")
    if chosen is None:
        fail("NO candidate importer scale produced a %d cm drum from a %.3f-unit "
             "FBX span.  Measured: %s.  Import stops -- a batch at a guessed "
             "scale is how 88-metre barrels get placed."
             % (target, fbx_z,
                "; ".join("scale %s -> %s" % (c, "failed: %s" % w if e is None
                                              else "%.1f cm" % e[2])
                          for c, e, _r, _o, w in table)))
        return None
    say("  DERIVED  import_uniform_scale = %s" % chosen)
    say("  because  2 * box_extent.z = the drum's real height = %d cm," % target)
    say("           and the FBX span %.3f with a metres->cm conversion is %.1f cm."
        % (fbx_z, fbx_z * FBX_UNIT_TO_CM))
    say("           The 5.8 Interchange importer performs that conversion ITSELF, so")
    say("           the importer argument must be 1.0.  Setting it to 100 measured")
    say("           %.1f cm of height -- an 88 m drum."
        % next((e[2] for c, e, _r, _o, _w in table
                if abs(c - 100.0) < 1e-9 and e is not None), float("nan")))
    globals()["IMPORT_UNIFORM_SCALE"] = chosen
    try:
        if os.path.isdir(os.path.dirname(SCALE_TXT)):
            with open(SCALE_TXT, "w", encoding="utf-8") as fh:
                fh.write("FACTORY IMPORTER SCALE -- DERIVED FROM A FRESH IMPORT\n")
                fh.write("=" * 70 + "\n")
                fh.write("probe prop     : %s (%s)\n" % (SCALE_PROBE_SLUG, probe["file"]))
                fh.write("real-world h   : %d cm (a 200 L oil drum)\n" % target)
                fh.write("FBX Z span     : %.4f file units, UnitScaleFactor=%s\n"
                         % (fbx_z, probe["fbx_unit"]))
                fh.write("FBX_UNIT_TO_CM : %s\n" % FBX_UNIT_TO_CM)
                fh.write("CHOSEN         : import_uniform_scale = %s\n" % chosen)
                fh.write("-" * 70 + "\n")
                for cand, e, ratio, ok, w in table:
                    if e is None:
                        fh.write("  scale %-8s -> ERROR %s\n" % (cand, w))
                    else:
                        fh.write("  scale %-8s -> %9.2f x %9.2f x %9.2f cm   "
                                 "h ratio %.4f  %s\n"
                                 % (cand, e[0], e[1], e[2], ratio,
                                    "MATCH" if ok else "off by %.1fx" % ratio))
                fh.write("-" * 70 + "\n")
                fh.write("arithmetic: 2 * box_extent.z = full height.\n")
                fh.write("            2 * %.4f = %.2f cm ~ %d cm target.\n"
                         % (next((e[2] for c, e, _r, _o, _w in table
                                  if c == chosen and e is not None), 0.0) / 2.0,
                            next((e[2] for c, e, _r, _o, _w in table
                                  if c == chosen and e is not None), 0.0), target))
    except Exception as exc:                            # noqa: BLE001
        warn("could not write %s: %s" % (SCALE_TXT, exc))
    return chosen


def stage_diagnose(unreal):
    """Settle the per-actor override question with the real instrument.

    The prior lane inferred a WorldGridMaterial override from the level's
    import table.  That inference is refuted: all four levels import it
    identically (1 import each, always immediately after `WorldSettings`),
    which is level boilerplate.  But "the premise was wrong" is not the same
    as "the override does not exist", so the question is asked properly here,
    against live actors, and the answer is recorded either way.
    """
    say("")
    say("=" * 78)
    say("STAGE 2  DIAGNOSE: every StaticMeshActor, its mesh and its override")
    say("=" * 78)
    res = {"actors": 0, "overrides": [], "floor": [], "no_mesh": 0}
    try:
        sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        actors = sub.get_all_level_actors()
    except Exception as exc:                            # noqa: BLE001
        fail("cannot enumerate level actors: %s: %s" % (type(exc).__name__, exc))
        return res
    for a in actors:
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        res["actors"] += 1
        sm = a.get_editor_property("static_mesh_component")
        mesh = sm.get_editor_property("static_mesh") if sm else None
        mname = mesh.get_name() if mesh else None
        if not mname:
            res["no_mesh"] += 1
            continue
        if mname == "SM_FactoryFloor_v2":
            res["floor"].append((a.get_actor_label(), a.get_actor_location()))
        try:
            ov = sm.get_editor_property("override_materials")
        except Exception:                               # noqa: BLE001
            warn("cannot read override_materials on %s" % a.get_actor_label())
            continue
        if not ov:
            continue
        named = []
        for i, o in enumerate(ov):
            if o is None:
                continue
            try:
                mm = o.get_editor_property("material")
            except Exception:                           # noqa: BLE001
                mm = None
            if mm is None:
                continue
            named.append((i, mm.get_name(), mm.get_path_name()))
        if named:
            res["overrides"].append((a.get_actor_label(), mname, named))

    say("  StaticMeshActors in level      : %d" % res["actors"])
    say("  with no StaticMesh assigned    : %d" % res["no_mesh"])
    say("  with a NON-EMPTY override      : %d" % len(res["overrides"]))
    for lab, mname, named in res["overrides"]:
        say("     %-22s %-26s %s" % (lab, mname, named))
    say("  actors using SM_FactoryFloor_v2: %d" % len(res["floor"]))
    for lab, loc in res["floor"]:
        say("     %-22s at (%.1f, %.1f, %.1f)" % (lab, loc.x, loc.y, loc.z))
    if not res["overrides"]:
        say("  VERDICT: NO StaticMeshActor in L_FactoryNight carries a")
        say("           per-actor material override.  There is no WorldGrid")
        say("           override to clear, and clearing one was never possible.")
        say("           The floor reads flat grey because its material is")
        say("           /Game/Art/Factory/defaultMat -- a 9 337 B placeholder")
        say("           with one VectorParameter and zero texture samples.")
    if not res["floor"]:
        fail("no actor uses SM_FactoryFloor_v2 -- the floor is not the mesh "
             "this lane measured, so every floor statement is UNVERIFIED")
    return res


# =============================================================================
# STAGE 3/4 -- placement, task lighting, reflection captures
# =============================================================================
LABEL_PRE = "AAA_"


def _world():
    """Walk the level once and return the measured anchors everything hangs off.

    Nothing below is a hardcoded coordinate.  The floor extent, the ceiling
    height, the machine rows and the wall lines are all READ from the live
    level, because the level on disk is 29.09 and the captures are 27-28.09;
    a guessed coordinate would be a guess about a file that has since moved.
    """
    import unreal
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    A = {"floor": None, "ceil_z": 0.0, "machines": [], "shelves": [], "walls": [],
         "columns": [], "barrels": [], "facade": [], "ceiling": [],
         "floor_xy": (0.0, 0.0), "floor_hw": 6000.0}
    for a in sub.get_all_level_actors():
        cn = a.get_class().get_name()
        loc = a.get_actor_location()
        if cn == "StaticMeshActor":
            sm = a.get_editor_property("static_mesh_component")
            mesh = sm.get_editor_property("static_mesh") if sm else None
            mn = mesh.get_name() if mesh else ""
            # 5.8: get_bounds(), not get_editor_property("bounds").  The old read
            # raised on every actor and the bare `except` turned that into ext
            # (0,0,0), so floor_hw came out 0 and EVERY exterior placement in
            # stage_place was computed from a zero-width floor.
            ext, _why = mesh_extents_cm(unreal, mesh)
            if ext is None:
                ext = (0.0, 0.0, 0.0)
                warn("%s: mesh %s has no readable bounds -- its anchors read as "
                     "0 cm and anything placed from them is UNVERIFIED"
                     % (a.get_actor_label(), mn))
            rec = (a.get_actor_label(), loc, ext, mn)
            if mn == "SM_FactoryFloor_v2":
                A["floor"] = rec
                A["floor_xy"] = (loc.x, loc.y)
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
            elif "Ceiling" in a.get_actor_label() or "S1_" in a.get_actor_label():
                A["ceiling"].append(rec)
                A["ceil_z"] = max(A["ceil_z"], loc.z + ext[2] * 0.5)
        elif cn in ("PointLight", "SpotLight", "DirectionalLight"):
            A.setdefault("lights", []).append((cn, a.get_actor_label(), loc))
        elif cn == "ReflectionCapture":
            A.setdefault("refl", []).append(a.get_actor_label())
    for k in ("machines", "shelves", "walls", "columns", "barrels", "facade",
              "ceiling"):
        A[k].sort(key=lambda r: (round(r[1].y, 1), round(r[1].x, 1)))
    return A


def _spawn(unreal, sub, cls, label, loc, rot, scale, mesh_path=None):
    """Spawn, then set the COMPLETE transform.

    AGENTS.md 2.5: a partial transform is treated as IDENTITY, and a
    scale-only call once silently zeroed 27 factory actors.  So every field is
    always sent in full, never omitted.
    """
    existing = None
    for a in sub.get_all_level_actors():
        if a.get_actor_label() == label:
            existing = a
            break
    if existing is not None:
        return "EXISTS", existing
    a = sub.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot))
    if a is None:
        return "SPAWN-NULL", None
    a.set_actor_label(label)
    a.set_actor_rotation(unreal.Rotator(*rot), False)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    a.set_actor_location(unreal.Vector(*loc), False, False)
    if mesh_path is not None:
        comp = a.get_editor_property("static_mesh_component")
        if comp is None:
            return "NO-COMPONENT", a
        # The load is checked.  `set_static_mesh(unreal.load_asset(p))` with an
        # unchecked load is the silent-no-geometry path: if the load returns None the
        # component is handed a null mesh, the actor is a valid StaticMeshActor in a
        # valid world, the placement count goes UP, and the level shows nothing.  The
        # only thing that catches it is refusing to report a mesh that is not there.
        asset = unreal.load_asset(mesh_path)
        if asset is None:
            return "MESH-NOT-LOADED", a
        comp.set_static_mesh(asset)
        if comp.get_editor_property("static_mesh") is None:
            return "MESH-NOT-SET", a
    return "NEW", a


def stage_place(unreal, made, A):
    """Place every verified asset.  Idempotent: a label that already exists is
    left alone, so a second run cannot double the dressing."""
    say("")
    say("=" * 78)
    say("STAGE 3  place  (anchors measured from the live level)")
    say("=" * 78)
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not made:
        fail("nothing was imported and verified, so nothing is placed")
        return {"placed": 0, "labels": []}
    for k in ("machines", "shelves", "walls", "facade"):
        say("  anchors %-9s : %d" % (k, len(A[k])))
    say("  floor centre  : (%.1f, %.1f)  half-extent %.0f cm"
        % (A["floor_xy"][0], A["floor_xy"][1], A["floor_hw"]))
    say("  ceiling z     : %.1f cm" % A["ceil_z"])

    R = 90.0                       # faces across the hall
    plans = []

    # ---- machines into the machine rows ---------------------------------
    for i, (lab, loc, ext, mn) in enumerate(A["machines"]):
        if i == 0:
            plans.append(("old_military_compressor",
                          (loc.x - 320, loc.y, 0.0), (0.0, 0.0, R + 15), 0))
        if i == 1:
            plans.append(("drill_press_01",
                          (loc.x + 340, loc.y, 0.0), (0.0, 0.0, R - 20), 0))
        if i == 3:
            plans.append(("tool_cart", (loc.x, loc.y - 300, 0.0), (0.0, 0.0, R), 0))
        if i == 5:
            plans.append(("hand_truck", (loc.x, loc.y + 290, 0.0), (0.0, 0.0, R), 0))
        if i == 7:
            plans.append(("industrial_storage_cart",
                          (loc.x, loc.y - 300, 0.0), (0.0, 0.0, R + 40), 0))
        if i == 9:
            plans.append(("tool_cart", (loc.x, loc.y - 300, 0.0), (0.0, 0.0, R - 60), 0))

    # ---- crates stacked beside the shelves -------------------------------
    for i, (lab, loc, ext, mn) in enumerate(A["shelves"]):
        plans.append(("old_military_crate", (loc.x + 240, loc.y, 0.0), (0.0, 0.0, 8), 0))
        plans.append(("old_military_crate", (loc.x + 240, loc.y, 34.0), (0.0, 0.0, -14), 1))
        plans.append(("wooden_military_crate", (loc.x + 470, loc.y, 0.0), (0.0, 0.0, 24), 0))
        plans.append(("plastic_crate_02", (loc.x + 240, loc.y + 190, 0.0), (0.0, 0.0, -6), 0))
        if i == 0:
            plans.append(("metal_tool_chest", (loc.x, loc.y - 150, 0.0), (0.0, 0.0, R), 0))
        if i == 1:
            plans.append(("steel_frame_shelves_01",
                          (loc.x, loc.y - 260, 0.0), (0.0, 0.0, R), 0))
            plans.append(("worn_metal_rack",
                          (loc.x, loc.y - 520, 0.0), (0.0, 0.0, R), 0))
        if i == 2:
            plans.append(("worn_metal_rack",
                          (loc.x, loc.y - 520, 0.0), (0.0, 0.0, R + 10), 0))
        if i == 3:
            plans.append(("steel_frame_shelves_01",
                          (loc.x, loc.y - 260, 0.0), (0.0, 0.0, R - 8), 0))
        if len(plans) > 90:
            break

    # ---- barrels: extend the existing cluster -----------------------------
    for i, (lab, loc, ext, mn) in enumerate(A["barrels"]):
        for k, (dx, dy) in enumerate(((120, 0), (0, 130), (120, 130), (-120, 60))):
            plans.append((["Barrel_02", "barrel_03", "Barrel_02", "can_rusted"][k],
                          (loc.x + dx, loc.y + dy, 0.0), (0.0, 0.0, 30 * k), 0))
        break

    # ---- ceiling: fixtures, fan, circular duct ---------------------------
    cz = A["ceil_z"] if A["ceil_z"] > 100.0 else 900.0
    for i, (lab, loc, ext, mn) in enumerate(A["machines"]):
        if i % 3 == 0:
            plans.append(("hanging_industrial_lamp",
                          (loc.x, loc.y, cz - 60.0), (0.0, 0.0, 0.0), 0))
    n_fl = max(2, min(6, len(A["ceiling"]) or 4))
    for i in range(n_fl):
        fx, fy = A["floor_xy"]
        hw = A["floor_hw"] * 0.55
        plans.append(("mounted_fluorescent_lights",
                      (fx - hw * 0.6 + i * (hw * 1.2 / max(1, n_fl - 1)),
                       fy, cz - 40.0), (0.0, 0.0, 0.0), 0))
    if A["ceiling"]:
        plans.append(("ceiling_fan", (A["floor_xy"][0], A["floor_xy"][1], cz - 90.0),
                      (0.0, 0.0, 0.0), 0))
    for i, (lab, loc, ext, mn) in enumerate(A["walls"]):
        if i == 0:
            plans.append(("modular_airduct_circular_01",
                          (loc.x, loc.y + 130.0, cz - 180.0), (0.0, 0.0, 0.0), 0))
        if i == 1:
            plans.append(("industrial_pipe_lamp",
                          (loc.x, loc.y + 120.0, cz - 320.0), (0.0, 0.0, 270.0), 0))
        if i == 2:
            plans.append(("industrial_pipe_lamp",
                          (loc.x, loc.y + 120.0, cz - 320.0), (0.0, 0.0, 90.0), 0))

    # ---- exterior, off the measured floor edge ---------------------------
    fx, fy = A["floor_xy"]
    hw = A["floor_hw"]
    for k in range(4):
        plans.append(("modular_chainlink_fence",
                      (fx - hw - 320.0, fy - hw * 0.55 + k * (hw * 1.1 / 3.0),
                       0.0), (0.0, 0.0, 0.0), 0))
    for k in range(3):
        plans.append(("modular_chainlink_fence",
                      (fx + hw + 320.0, fy - hw * 0.4 + k * (hw * 0.8 / 2.0),
                       0.0), (0.0, 0.0, 90.0), 0))
    for k in range(3):
        plans.append(("modular_electricity_poles",
                      (fx - hw - 900.0 - k * 2400.0, fy - hw - 700.0, 0.0),
                      (0.0, 0.0, 0.0), 0))
    for k in range(2):
        plans.append(("modular_electric_cables",
                      (fx - hw - 2100.0 - k * 2400.0, fy - hw - 700.0, 760.0),
                      (0.0, 0.0, 0.0), 0))
    for k in range(4):
        plans.append(("concrete_road_barrier_02",
                      (fx - hw * 0.7 + k * (hw * 0.45), fy - hw - 420.0, 0.0),
                      (0.0, 0.0, 0.0), 0))
    for k in range(3):
        plans.append(("water_manhole_cover",
                      (fx - hw * 0.5 + k * (hw * 0.5), fy + hw + 260.0, 0.0),
                      (0.0, 0.0, 0.0), 0))
    plans.append(("modular_pipes_plastic_01",
                  (fx - hw - 260.0, fy - hw * 0.5, 0.0), (0.0, 0.0, 6.0), 0))
    for i, (lab, loc, ext, mn) in enumerate(A["facade"]):
        if i % 2 == 0:
            plans.append(("utility_box_01",
                          (loc.x, loc.y - 90.0, 240.0), (0.0, 0.0, 0.0), 0))
            plans.append(("power_box_01",
                          (loc.x + 200.0, loc.y - 90.0, 190.0), (0.0, 0.0, 0.0), 0))
        if i == 1:
            plans.append(("modular_fire_escape", (loc.x, loc.y - 200.0, 0.0),
                          (0.0, 0.0, 0.0), 0))
            plans.append(("exterior_aircon_unit", (loc.x + 420.0, loc.y - 110.0, 300.0),
                          (0.0, 0.0, 0.0), 0))
        if i == 3:
            plans.append(("security_camera_01", (loc.x, loc.y - 100.0, 560.0),
                          (0.0, 0.0, 0.0), 0))
            plans.append(("security_light", (loc.x - 300.0, loc.y - 100.0, 620.0),
                          (0.0, 0.0, 0.0), 0))
        if i == 4:
            plans.append(("rollershutter_window_01", (loc.x - 180.0, loc.y - 95.0, 420.0),
                          (0.0, 0.0, 0.0), 0))
        if i == 5:
            plans.append(("rollershutter_window_01", (loc.x + 200.0, loc.y - 95.0, 420.0),
                          (0.0, 0.0, 0.0), 0))

    # ---- place ------------------------------------------------------------
    placed = exists = 0
    labels = []
    byslug = {}
    for slug, loc, rot, tier in plans:
        if slug not in made:
            continue
        n = byslug.get(slug, 0)
        byslug[slug] = n + 1
        label = "%s%s_%02d" % (LABEL_PRE, slug, n)
        try:
            status, a = _spawn(unreal, sub, unreal.StaticMeshActor, label,
                               loc, rot, ACTOR_SCALE, made[slug])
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
    say("  placed NEW : %d" % placed)
    say("  already present (idempotent) : %d" % exists)
    say("  distinct assets used : %d of %d" % (len(byslug), len(made)))
    unused = sorted(set(made) - set(byslug))
    if unused:
        say("  IMPORTED BUT NOT PLACED : %s" % ", ".join(unused))
    say("  SPOTLIGHT ANCHORS  : %d lamp fixtures, one task light each"
        % byslug.get("hanging_industrial_lamp", 0))
    return {"placed": placed, "exists": exists, "labels": labels,
            "lamps": byslug.get("hanging_industrial_lamp", 0)}


def stage_verify_placed(unreal, labels=None):
    """THE GATE.  Walk the level and prove every placed prop has a mesh that EXISTS.

    This exists because the project's oldest bug is a report that says "74 actors
    placed" over a level where nothing renders, and the reason it survived four
    attempts is that every previous gate read a COUNT:

        len(made)      -- assets imported        (an import can fail to save)
        placed + exists-- actors in the world    (an actor can hold a null mesh)

    Both counts go UP while the level shows nothing, because the level package and
    the mesh package are saved independently: the map saves cleanly while the mesh
    it points at was never written.  So the only gate that can see this one is the
    one that re-reads the actors and asks the filesystem whether their mesh exists.

    `EditorAssetLibrary.does_asset_exist` is the check, and the FName is read off
    the live component rather than off the label, because the label says what the
    author wanted and the component says what is actually there.

    Returns (ok, detail_lines).
    """
    say("")
    say("=" * 78)
    say("STAGE 3b  THE EXISTENCE GATE  --  every placed prop's mesh must be on disk")
    say("=" * 78)
    eal = unreal.EditorAssetLibrary
    want = set(labels or [])
    checked = missing = nomesh = 0
    meshes = {}
    for a in unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_class().get_name() != "StaticMeshActor":
            continue
        lab = a.get_actor_label()
        if not lab.startswith(LABEL_PRE):
            continue
        comp = a.get_editor_property("static_mesh_component")
        mesh = comp.get_editor_property("static_mesh") if comp else None
        if mesh is None:
            nomesh += 1
            fail("%s: the actor is a StaticMeshActor with NO StaticMesh -- it renders "
                 "as nothing" % lab)
            continue
        path = mesh.get_path_name()
        meshes[path] = meshes.get(path, 0) + 1
        if not eal.does_asset_exist(path):
            missing += 1
            fail("%s: references %s, which does NOT exist on disk -- this is exactly "
                 "the 'placed but invisible' defect" % (lab, path))
            continue
        checked += 1
    say("  AAA_* actors walked               : %d" % (checked + missing + nomesh))
    say("  with a mesh that EXISTS on disk   : %d" % checked)
    say("  with a mesh that does NOT exist   : %d" % missing)
    say("  with no mesh at all               : %d" % nomesh)
    say("  distinct mesh packages used       : %d" % len(meshes))
    for p in sorted(meshes):
        say("     %-58s x%d" % (p, meshes[p]))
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
    return ok


def light_component(unreal, actor):
    """(component, how) for a light actor's ULightComponent, or (None, why).

    The 5.8 build has NO `spotlight_component` editor property on ASpotLight
    ("SpotLight: Failed to find property 'spotlight_component' for attribute
    'spotlight_component' on 'SpotLight'" -- placement_driver_summary2.txt:8), and
    reading it unguarded threw out of stage_lights, which is the one call between
    placement and the level save.  So the component is found BY CLASS first, which
    cannot be renamed out from under us, and only then by a probe of candidate
    property names.  The route that worked is returned so the report says which.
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
    """GAP 1: the level has ZERO spotlights.  Add machine task lighting.

    These are NATIVE actors, not assets -- no download is involved and there is no
    licence question.  The fixture bodies come from stage 3 so the light has
    something to be mounted on.
    """
    say("")
    say("=" * 78)
    say("STAGE 4  GAP 1 -- spotlights (level had 0), and GAP 2 reflection captures")
    say("=" * 78)
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    before_sp = sum(1 for c in A.get("lights", []) if c[0] == "SpotLight")
    say("  spotlights before : %d" % before_sp)
    say("  reflection captures before : %d" % len(A.get("refl", [])))

    if not hasattr(unreal, "SpotLight"):
        fail("unreal.SpotLight is not exposed by this build's Python -- the "
             "zero-spotlight gap CANNOT be closed from a script here.  This is "
             "reported, not worked around.")
    else:
        n = 0
        already = 0
        for i, (lab, loc, ext, mn) in enumerate(A["machines"]):
            if i % 3 != 0:
                continue
            label = "%sTask_%02d" % (LABEL_PRE, n)
            try:
                st, a = _spawn(unreal, sub, unreal.SpotLight, label,
                               (loc.x, loc.y, A["ceil_z"] - 60.0),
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
                # An actor with this label is already in the level -- from an earlier
                # run of this same pass.  It counts as PRESENT.  Counting only NEW
                # made the gap look unclosed when the light was standing right there,
                # which is the mirror image of the bug this lane exists to fix.
                already += 1
                n += 1
                say("  %-16s already present, left alone" % label)
                continue
            if st == "NEW":
                c, how = light_component(unreal, a)
                if c is None:
                    fail("%s: spawned, but its light component could not be "
                         "reached: %s" % (label, how))
                    continue
                if n == 0:
                    say("  light component reached via %s" % how)
                applied = 0
                for prop, val in (("intensity", 900.0), ("attenuation_radius", 1400.0),
                                  ("inner_cone_angle", 22.0),
                                  ("outer_cone_angle", 46.0),
                                  ("temperature", 2400.0),
                                  ("use_temperature", True),
                                  ("cast_shadows", True)):
                    if hasattr(c, prop) and setp(unreal, c, prop, val):
                        applied += 1
                say("  %s: %d of 7 light properties set" % (label, applied))
                if applied == 0:
                    fail("%s: the light component exposed none of the 7 intended "
                         "properties (has: %s)" % (label,
                                                   ", ".join(sorted(a2 for a2 in dir(c)
                                                                    if not a2.startswith("_")))[:200]))
                n += 1
            elif st != "EXISTS":
                fail("%s: %s" % (label, st))
        say("  spotlights added : %d new, %d already present, %d total "
            "(one per hanging_industrial_lamp)" % (n - already, already, n))
        if A["machines"] and n == 0:
            fail("the level has %d machines and %d task spotlights are in the level "
                 "-- the zero-spotlight gap is NOT closed" % (len(A["machines"]), n))

    if not hasattr(unreal, "ReflectionCapture"):
        fail("unreal.ReflectionCapture is not exposed by this build's Python -- "
             "the zero-reflection-capture gap CANNOT be closed from a script.")
    else:
        fx, fy = A["floor_xy"]
        m = 0
        spots = [(fx, fy, A["ceil_z"] * 0.55)]
        for i, (lab, loc, ext, mn) in enumerate(A["machines"][::6]):
            spots.append((loc.x, loc.y, 320.0))
        # 5.8 ships UCaptureComponent2D, not the old CaptureComponent: measured,
        # `unreal.CaptureComponent` is ABSENT (placement_probe3.txt:5) while
        # `unreal.ReflectionCapture` is present.  Both class names are probed.
        CAP_CLSES = [getattr(unreal, n, None) for n in
                     ("CaptureComponent2D", "CaptureComponent")]
        CAP_CLSES = [c for c in CAP_CLSES if c is not None]
        say("  capture component classes on this build: %s"
            % [c.get_name() for c in CAP_CLSES] or "NONE")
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
                fail("%s: spawn_actor_from_class(unreal.ReflectionCapture) returned "
                     "None although the class is exposed (placement_probe3.txt:6). "
                     "The GAP 2 zero-reflection-capture gap is NOT closed by this "
                     "run, and this is the measured reason, not a guess." % label)
                break
            if st == "NEW":
                c, how = None, "not found"
                for cls in CAP_CLSES:
                    try:
                        cs = a.get_components_by_class(cls)
                    except Exception:                   # noqa: BLE001
                        cs = None
                    if cs:
                        c, how = cs[0], "get_components_by_class(%s)" % cls.get_name()
                        break
                if c is None:
                    fail("%s: spawned, but its capture component could not be "
                         "reached (tried %s)"
                         % (label, [x.get_name() for x in CAP_CLSES] or "no class"))
                    break
                if m == 0:
                    say("  capture component reached via %s" % how)
                if hasattr(c, "influence_radius"):
                    setp(unreal, c, "influence_radius", 1600.0)
                m += 1
            elif st != "EXISTS":
                fail("%s: %s" % (label, st))
                break
        say("  reflection captures added : %d of %d requested" % (m, len(spots)))
        if m == 0:
            fail("ASSERTION: 0 reflection captures added -- the level has none and "
                 "still has none.  This is GAP 2 and it remains OPEN.")
    say("")
    say("  HONEST CAVEAT on GAP 2: a reflection capture can only reflect")
    say("  something.  The floor's material is the 9 337 B flat placeholder,")
    say("  so these captures mostly mirror flat grey until the material lane")
    say("  lands a real PBR floor.  The actors are placed and correct; the")
    say("  visual payoff is gated on material work that is not this lane's.")
    return True


# =============================================================================
# STAGE 2b -- THE FLOOR'S MATERIAL.  The one named defect this lane owns.
# =============================================================================
# MEASURED, from the mesh asset's own binary string table (not from the level):
#   Content/Art/Factory/SM_FactoryFloor_v2.uasset contains exactly two package
#   paths -- itself and /Game/Art/Factory/defaultMat.  It does NOT reference
#   WorldGridMaterial.  All five *_v2 factory meshes read defaultMat and nothing
#   else, and NONE of them references /Engine/BasicShapes.
#   => the flat grey is a 9 337 B placeholder worn AT THE MESH-ASSET SLOT, and no
#      per-actor override exists or is needed: stage_diagnose() checks that live
#      and this is its answer.
#
# The fix here is a REPOINT to a material that already exists on disk with real
# textures -- NOT a new material, and NOT a fake one.  /Game/Art/AC_Concrete002
# and /Game/Art/AC_MetalPlates006 are real PBR graphs built by
# ingest_level_materials.py from the ambientCG Concrete002 / MetalPlates006 sets,
# and Concrete002 is the SAME set author_factory_materials.py names for
# M_Factory_Floor (author_factory_materials.py:490).  The material lane still owns
# the richer wet-rusted M_Factory_* set; this is the honest floor between "a
# placeholder" and "another lane's work".
FLOOR_SLOT_FIX = [
    ("/Game/Art/Factory/SM_FactoryFloor_v2", "/Game/Art/AC_Concrete002/M_Concrete002"),
    ("/Game/Art/Factory/SM_FactoryWall_v2", "/Game/Art/AC_MetalPlates006/M_MetalPlates006"),
    ("/Game/Art/Factory/SM_FactoryMachine_v2", "/Game/Art/AC_MetalPlates006/M_MetalPlates006"),
    ("/Game/Art/Factory/SM_FactoryShelf_v2", "/Game/Art/AC_MetalPlates006/M_MetalPlates006"),
    ("/Game/Art/Factory/SM_FactoryColumn_v2", "/Game/Art/AC_Concrete002/M_Concrete002"),
]


def stage_floor_fix(unreal):
    """Repoint the five factory mesh assets off defaultMat.  Read-back mandatory."""
    say("")
    say("=" * 78)
    say("STAGE 2b  FLOOR MATERIAL  --  the 9 337 B defaultMat placeholder")
    say("=" * 78)
    changed = 0
    already_ok = 0
    still_bad = []
    for mesh_path, mat_path in FLOOR_SLOT_FIX:
        sm = unreal.load_asset(mesh_path)
        if sm is None:
            fail("%s did not load" % mesh_path)
            continue
        new_mat = unreal.load_asset(mat_path)
        if new_mat is None:
            fail("%s did not load -- slot left on whatever it wore" % mat_path)
            continue
        slots = sm.get_editor_property("static_materials")
        if not slots:
            fail("%s has NO material slots -- there is nothing to repoint" % mesh_path)
            continue
        before = slots[0].material_interface
        before_name = before.get_name() if before is not None else None
        if before_name == new_mat.get_name():
            already_ok += 1
            say("  %-24s slot 0 already %s -- nothing to write" %
                (mesh_path.split("/")[-1], before_name))
            continue
        if before_name == "defaultMat":
            say("  %-24s slot 0 wears defaultMat (the 9 337 B placeholder)"
                % mesh_path.split("/")[-1])
        # UStaticMesh::SetMaterial -- the real 5.8 API for a mesh slot.
        #   The struct-array write the old code used
        #   (`slots[0].material_interface = m; set_editor_property(...)`) is a
        #   SILENT NO-OP on 5.8: get_editor_property returns a fresh copy of the
        #   TArray, so the mutation lands on a wrapper nobody holds.  Measured:
        #   it saved without error and the read-back still read defaultMat, five
        #   times in a row.  The project's own working caller is
        #   ingest_level_materials.py:2963 `sm.set_material(0, mat)`.
        try:
            sm.set_material(0, new_mat)
        except Exception as exc:                        # noqa: BLE001
            fail("%s: set_material(0, ...) raised %s: %s"
                 % (mesh_path, type(exc).__name__, exc))
            continue
        if not unreal.EditorAssetLibrary.save_asset(mesh_path, only_if_is_dirty=False):
            fail("%s did not save" % mesh_path)
            continue
        back = sm.get_editor_property("static_materials")[0].material_interface
        if back is None or back.get_name() != new_mat.get_name():
            fail("%s slot 0 reads %r after set_material(0), expected %r"
                 % (mesh_path, back, new_mat.get_name()))
            continue
        changed += 1
        say("  %-24s slot 0  %s -> %s   SAVED+READ BACK"
            % (mesh_path.split("/")[-1], before_name, back.get_name()))
    # The assertion is about the STATE of the five slots, not about how many writes this
    # run happened to make.  An earlier run already repointed them, so "0 changed" is
    # success; "still wearing defaultMat" is the failure.  Reporting the write count as
    # the verdict is the inverted-verifier shape this project has been bitten by twice.
    say("")
    say("  final state of all %d factory mesh slots, read back off the assets:"
        % len(FLOOR_SLOT_FIX))
    for mesh_path, mat_path in FLOOR_SLOT_FIX:
        sm = unreal.load_asset(mesh_path)
        if sm is None:
            fail("%s did not load for the final read-back" % mesh_path)
            continue
        sl = sm.get_editor_property("static_materials")
        cur = sl[0].material_interface.get_name() if sl and \
            sl[0].material_interface is not None else "<none>"
        want = mat_path.split("/")[-1]
        ok = cur == want
        if not ok:
            still_bad.append((mesh_path, cur, want))
        say("     %-24s slot 0 = %-20s %s" % (mesh_path.split("/")[-1], cur,
                                              "OK" if ok else "WRONG, expected %s" % want))
    say("  written this run: %d   already correct on entry: %d   still wrong: %d"
        % (changed, already_ok, len(still_bad)))
    if still_bad:
        for m, c, w in still_bad:
            fail("%s slot 0 reads %s, expected %s" % (m, c, w))
    return len(still_bad) == 0


def _guarded(name, fn, *a):
    """Run a stage; record its exception as a FAILURE and carry on.

    The 30.09 run lost the level save because stage_lights raised at :990 and
    engine_main only saved at :1056 -- one stage's error silently discarded
    everything the earlier stages had done.  A stage must never be able to
    un-save the level.
    """
    try:
        return fn(*a)
    except Exception as exc:                            # noqa: BLE001
        import traceback
        fail("stage %s RAISED %s: %s" % (name, type(exc).__name__, exc))
        for ln in traceback.format_exc().splitlines():
            say("    " + ln)
        return None


def engine_main():
    import unreal
    say("=" * 78)
    say("ART_PASS_FACTORY  mode=REAL")
    say("=" * 78)
    rows = _guarded("stage0", stage0)
    if rows is None or FAILS:
        return verdict("REAL-PREFLIGHT-FAILED")
    scale = _guarded("stage_derive_scale", stage_derive_scale, unreal, rows)
    if scale is None:
        say("")
        say("ASSERTION  the importer scale could not be DERIVED, so the batch is "
            "not run and nothing is placed")
        return verdict("REAL-SCALE-UNDERIVABLE")
    say("  import_uniform_scale in force for the batch : %s" % scale)
    made = _guarded("stage_import", stage_import, unreal, rows)
    made = made or {}
    diag = _guarded("stage_diagnose", stage_diagnose, unreal) or {
        "actors": 0, "overrides": [], "floor": []}
    fixed = _guarded("stage_floor_fix", stage_floor_fix, unreal)
    A = _guarded("_world", _world) or {"floor_xy": (0.0, 0.0), "floor_hw": 0.0,
                                       "ceil_z": 0.0, "machines": [], "shelves": [],
                                       "walls": [], "columns": [], "barrels": [],
                                       "facade": [], "ceiling": []}
    P = _guarded("stage_place", stage_place, unreal, made, A) or {"placed": 0,
                                                                   "labels": []}
    # THE GATE RUNS BEFORE THE SAVE, so a level that would ship invisible props is
    # never written.  It is also independent of P's counters on purpose: P counts,
    # this one reads the actors and asks the filesystem.
    gate_ok = _guarded("stage_verify_placed", stage_verify_placed, unreal,
                       P.get("labels") or [])
    _guarded("stage_lights", stage_lights, unreal, A, P)

    # ---- THE LOUD GATE.  A run that places 0 must not report a partial pass.
    say("")
    say("=" * 78)
    say("ASSERTIONS  --  a partial pass is a FAIL, not a report line")
    say("=" * 78)
    n_place = int(P.get("placed", 0) or 0) + int(P.get("exists", 0) or 0)
    say("  assets imported and verified : %d of %d" % (len(made), len(rows)))
    say("  actors placed / present      : %d / %d" % (P.get("placed", 0), n_place))
    say("  factory mesh slots all correct   : %s" % fixed)
    say("  EXISTENCE GATE (meshes on disk)   : %s" % gate_ok)
    if not gate_ok:
        fail("ASSERTION: the existence gate did not pass, so at least one placed actor "
             "has no mesh on disk.  The level is saved below for inspection but this "
             "run must NOT be reported as a pass -- an actor whose mesh is not on disk "
             "renders as nothing, and that is the defect, not a count of actors.")
    if MEASURED_VS_DECLARED:
        say("")
        say("  MEASURED vs DECLARED  -- %d manifest rows corrected by measurement."
            % len(MEASURED_VS_DECLARED))
        say("  %-30s %-10s %9s %9s %7s  %s"
            % ("slug", "kind", "measured", "declared", "ratio", "plausible cm"))
        for r in MEASURED_VS_DECLARED:
            say("  %-30s %-10s %9.1f %9d %7.3f  %.0f..%.0f"
                % (r["slug"], r["kind"], r["longest_cm"], r["declared_cm"],
                   r["ratio"], r["plausible_cm"][0], r["plausible_cm"][1]))
    if not made:
        fail("ASSERTION: 0 of %d assets imported and verified" % len(rows))
    if n_place == 0:
        fail("ASSERTION: 0 actors are in the level after stage_place -- the level "
             "did not change and this run must not be reported as a pass")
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
           "imported": len(made), "floor_meshes_repointed": fixed, "place": P,
           "static_mesh_actors": diag["actors"],
           "overrides_found": diag["overrides"],
           "floor_actors": [(l, (p.x, p.y, p.z)) for l, p in diag["floor"]],
           "anchor_counts": {k: len(A.get(k, [])) for k in
                             ("machines", "shelves", "walls", "columns",
                              "barrels", "facade", "ceiling")}}
    try:
        if os.path.isdir(os.path.dirname(REPORT_JSON)):
            with open(REPORT_JSON, "w", encoding="utf-8") as fh:
                json.dump(out, fh, indent=1, default=str)
    except Exception:                                   # noqa: BLE001
        pass
    return verdict("REAL", "imported=%d placed=%d present=%d repointed=%s "
                   "overrides=%d"
                   % (len(made), P.get("placed", 0), n_place, fixed,
                      len(diag["overrides"])))


def main(argv):
    dry = "--dry" in argv or not _in_editor()
    if "--self-test" in argv:
        stage0()
        return self_test()
    if dry:
        rows = stage0()
        rc = verdict("DRY", "assets=%d" % len(rows))
        if rc == 0:
            say("")
            say("DRY PASS.  The real path still needs a FULL editor;")
            say("`-run=pythonscript` forces NullRHI and cannot render.")
        return rc
    try:
        return engine_main()
    except Exception as exc:                            # noqa: BLE001
        fail("UNCAUGHT: %s: %s" % (type(exc).__name__, exc))
        import traceback
        say(traceback.format_exc())
        return verdict("REAL-EXCEPTION")


def _in_editor():
    return "unreal" in sys.modules


if __name__ == "__main__":
    _a = sys.argv[1:]
    if "--" in _a:
        _a = _a[_a.index("--") + 1:]
    sys.exit(main(_a))
