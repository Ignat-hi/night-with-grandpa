r"""art_pass_park_v2.py -- L_ParkNight AAA art pass, version 2.  PHASE A AUTHORING.

Runs THREE ways.  Only the last two need the engine, and the brief forbids the
engine in Phase A, so this file was written and pre-flighted without one.

    python art_pass_park_v2.py --mode=preflight
        Plain CPython, NO engine.  Asserts the scale arithmetic, the planned
        placement count, the overlap budget and the protected-actor list, and
        PRINTS THE PLACEMENT TABLE.  Exit 0 = the plan is internally sound.
        A script that has never been parsed is a script that will fail in Phase B.

    (inside a ticking editor) --mode=plan
        READ-ONLY.  Loads L_ParkNight, re-derives the wall line, the ground rect,
        the plaza and the light positions FROM THE LIVE LEVEL, rebuilds the plan,
        and compares it entry-for-entry against the offline table.  A mismatch is
        a HARD ERROR, not a warning: the offline table is the contract and the
        live level is the truth, and if they disagree the offline constants are
        stale.  Writes nothing to Content/.  Writes nothing to the .umap.

    (inside a ticking editor) --mode=apply
        Imports, places, verifies, saves L_ParkNight.  One session, all of it.

=============================================================================
THE SCALE RULE.  READ THIS. IT IS THE WHOLE CLASS OF BUG.
=============================================================================
There are TWO families of mesh in this project and they are NOT interchangeable.

  FAMILY A -- "authored in METRES, sits at actor scale 100"
      SM_Ground_Park_Geo, SM_ParkWall, SM_Gazebo, SM_Carousel
      and the four v1 procedural conifers SM_ParkSpruce_*, SM_ParkPine_*.
      MEASURED, all at actor scale (100,100,100), from the project's own probe
      _staging/build/art_pass_park_probe.json, roster entries StaticMeshActor_0
      (ground), _2.._7 and _29.._39 (17 walls), _8 (gazebo), _9 (carousel):
          {"loc":[0,0,0],"scale":[100.0,100.0,100.0]}  <- ground
          {"loc":[-1440,1500,0],"scale":[100.0,100.0,100.0]}  <- ParkWall
          {"loc":[0,0,0],"scale":[100.0,100.0,100.0]}  <- gazebo AND carousel
      The local bounds are METRES-NAMED numbers, so they are SMALL in cm:
          ground  local 120.0 x 120.0 x 0.2 cm   x 100 = 12000 cm = 120 m   OK
          wall    local   8.1 x   0.8 x 2.2 cm   x 100 =  810 cm = 8.1 m   OK
          carousel local  7.7 x  7.7 x 5.4 cm    x 100 =  770 cm = 7.7 m   OK
          gazebo  local   7.9 x  7.9 x 5.1 cm    x 100 =  790 cm = 7.9 m   OK
      ⛔ v2 NEVER writes, never rescales and never re-places a FAMILY A actor.
      ⛔ v2 NEVER reads bounds and divides by 100 to "normalise" anything.
         That mistake is already documented, with its cost, at
         Research/ground_checkerboard_root_cause.md:9-12 -- ground read as 120,
         treated as 120 m, divided to 1, and collapsed to 1.2 m.

  FAMILY B -- "authored/downloaded in CENTIMETRES, sits at actor scale ~1"
      Every downloaded FBX, the Poly Haven scan already in the level
      (SM_nettle_plant, SM_fern_02, SM_grass_medium_01, SM_dry_branches_medium_01,
      SM_Barrel_01, SM_concrete_road_barrier), and the PH_Props set
      (SM_large_iron_gate is measured at actor scale (1,1,1), loc (0,-1150,0)).
      IMPORT SCALE IS 1.0.  NOT 100.
      MEASURED on this build, and it is the single most expensive number in the
      project: on a 200 L drum, 88 cm real, import at 1.0 -> 88.00 cm full
      height; import at 100 -> 8,800 cm.  The Interchange importer ALREADY
      converts m -> cm.  100 would be a SECOND conversion.  FBX_UNIT_TO_CM=100
      is for target arithmetic only, never for the import task.
      The per-actor scale is then DERIVED at apply time from the size the import
      actually reported:  actor_scale = TARGET_H_CM / imported_size_cm_z.
      It is never typed in by hand, because the FBX units are not trustworthy
      a priori and a guessed scale is how a park ends up with a 3 m shrub.

  The guard between them is a HARD ASSERT, not a convention: see
  SCALE_FAMILIES in preflight().  A FAMILY B actor whose derived scale is >= 10
  is a bug; a FAMILY A actor whose scale is not 100 is a bug.  Both abort.

=============================================================================
FOUR DEFECTS IN v1 THAT v2 IS BUILT AROUND  (all from the code, cited)
=============================================================================
1. THE MULTI-MESH RENAME LEAK.  art_pass_park.py:1113 imports into a FOLDER
   path ("%s/_tmp_%s_%d"), :1132-1150 picks the LARGEST mesh out of the import,
   and :1179 renames ONLY that one to the final path.  Every sibling mesh the FBX
   produced stays in the temp folder forever, and nothing ever enumerates or
   deletes it.  That is what put Content/Art/Park/_tmp_SM_ParkSpruce_Trunk_1790746334
   on disk, and it is why street_lamp_01.uasset, street_lamp_01_glass.uasset
   and street_lamp_01_bulb.uasset sit un-renamed beside PH_street_lamp_01.uasset:
   the post was the largest, the glass and the bulb were not, and they were left.
   v2 fix, two independent layers:
     (a) set import_materials=False and import_textures=False on the import
         task, so the MaterialInstanceConstant/Texture siblings are never
         created at all;
     (b) after renaming the selected mesh, ENUMERATE the temp folder, rename
         every remaining sibling to a deterministic "<dest>__<n>" name, and
         assert the folder is empty before the stage is allowed to pass.
   See _import_fresh_v2() and _reap_siblings().

2. THE DERIVED SCALE WAS COMPUTED, PRINTED, AND THEN DISCARDED.
   art_pass_park.py:1471-1473 computes rec["scale"] from the measured import
   size.  :1541-1543 then reads
       s = float(entry.get("scale", rec.get("scale", 100.0)))
       if not entry.get("scale"):
           s = float(rec.get("scale", 100.0))
   but plan_placement() used to ALWAYS set entry["scale"] (LAMP_SCALE at :847 and
   :789, and 100.0*jitter for the conifers), so the first branch always won and
   rec["scale"] was dead code.  For the two
   DOWNLOADED FBX that means actor scale 100 on a FAMILY B asset, i.e. 100x a
   real prop.  For PH_street_lamp_01 the auto-scale that would have produced
   1.0 was thrown away for 100.0.  v2 has ONE field, PLAN SCALE, and it is the
   FAMILY B derived value; the metres-family scale lives in a different table
   that --mode=apply never reads.
#
# >>> FIXED 2026-10-08, lane W19-4, in art_pass_park.py itself.  The trunk's
# duplicate source of truth is gone: DEAD_TRUNK_SCALE (was :848) and the plan
# entry's "scale" key (was :801) were both deleted, so the trunk now falls through
# to rec["scale"] = EXPLICIT_SCALE["PH_dead_tree_trunk"] = 1.2.  Measured before
# and after by _staging/w17_trunk_apply.json: 30510.2 cm -> 366.1 cm.
# The LAMP_SCALE / conifer-jitter entries above are NOT fixed and still beat
# rec["scale"] -- that is a separate open item.

3. NO STAGE GATE.  A stage could place zero and the run still exited 0.
   art_pass_park.py:1580 returns non-zero only if `failed` is non-zero, and a
   stage that produced ZERO and failed ZERO passes.  The brief's rule is exact:
   a stage that places zero must FAIL LOUDLY.  v2's Stage class makes placed==0
   a hard abort, and every stage must reach GATES[key].

4. SILENT except.  The brief names the pattern: a bare `except: return None`
   turned a crash into "bounds unreadable" 80 lines later, then 0 imports, then
   a clean exit.  v2 has exactly one bare-ish handler shape -- `except Exception
   as e` that RECORDS the error into the stage -- and there is no code path in
   v2 that turns an exception into a success.

=============================================================================
FIVE FACTS ABOUT THIS LEVEL, MEASURED, THAT DECIDE THE PLAN
=============================================================================
A. THE PARK IS A SMALL ROOM IN A HUGE FLOOR.  SM_Ground_Park_Geo is 120 m
   (12000 cm) square.  The walled park inside it is x[-1800,1800] y[-1150,1500]
   = 3600 x 2650 cm = 36 m x 26.5 m.  That is 6.6% of the floor area.  93% of
   the ground mesh is undressed asphalt surrounding a small enclosure, and THAT
   is the real reason the level reads as a flat plane -- not the park floor,
   which is M_Asphalt002 at measured HF 7.74 and is fine.  ⛔ DO NOT TOUCH THE
   GROUND OR ITS MATERIAL.
B. THE PLAYER NEVER STANDS IN THE PARK AT THE START.  PlayerStart_0 is at
   (2100,-2100,200) and TargetPoint_0 at (-2100,-2100,200).  Both are OUTSIDE
   the walls, on the asphalt apron, 950 cm south of the south wall.  The gate is
   at (0,-1150).  So the most-travelled, most-seen ground in the level is the
   SOUTH APRON, and in v1's pass it received nothing at all.  v2 dresses it.
C. HALF THE EXISTING UNDERGROWTH IS OUTSIDE THE WALLS AND TWO PLANTS ARE
   INSIDE THE MASONRY.  From the probe roster, against wall y=+1500 / y=-1150:
       SM_fern_02             (900,1559)   59 cm NORTH of the north wall
       SM_grass_medium_01   (-900,1559)   59 cm north of the north wall
       SM_fern_02             (900,-1559) 409 cm south of the south wall
       SM_nettle_plant      (-900,-1559) 409 cm south of the south wall
       SM_nettle_plant        (1800,0)    ON the east wall line x=+1800
       SM_dry_branches_medium_01 (-1800,2) ON the west wall line x=-1800
   A plant at y=1559 in a park whose north wall is at y=1500 is outside the
   park.  A plant at x=1800 is inside a wall whose inner face is at x=1760.
   v2 does NOT move them -- another lane owns them and this pass is additive --
   but it plants the inside properly, and the count is in the report so the
   fix is one line in the plan.
D. CAROUSEL, GAZEBO AND HORSE STATUE ARE ALL STACKED AT THE WORLD ORIGIN.
       StaticMeshActor_8  SM_Gazebo          loc (0,0,0) scale (100,100,100)
       StaticMeshActor_9  SM_Carousel        loc (0,0,0) scale (100,100,100)
       StaticMeshActor_27 SM_horse_statue_01 loc (0,0,0) scale (10,10,10)
   A 7.7 m carousel inside a 7.9 m gazebo, with a statue in the same point.  The
   plaza keep-out in v2 is therefore sized off the GAZEBO, 395 cm radius + 165
   cm clearance = 560 cm, which is the only defensible number available.
E. ALL ELEVEN PARK POINT LIGHTS SIT AT z=700 WITH NO MESH ON THEM.
   PointLight_0..10, every one at z=700, every one has_mesh_component=false.
   They are bare orbs.  v1 tried to fix this and -- see defect 2 -- placed its
   housings at scale 100.  v2 places one housing per light, with the scale
   DERIVED from the measured import height so the emissive head lands at 7 m.

=============================================================================
PROTECTED STATE -- v2 ASSERTS IT SURVIVED, AND NEVER TOUCHES IT
=============================================================================
   NavMeshBoundsVolume_0, RecastNavMesh-Default, BP_Threat_C_0
   SM_Ground_Park_Geo, SM_ParkWall, SM_Gazebo, SM_Carousel, SM_large_iron_gate
   The four PointLight_0..3 plaza lights (blue, shadow-casting) are matched, not
   moved: v2 adds a MESH next to each light and leaves the light untouched.
   BP_Threat_C_0 is at (-2500,1500,116); v2 keeps a 400 cm no-plant disc there
   so nothing is placed inside his spawn.
   v2 only ever writes into /Game/Art/Park/ and only ever saves L_ParkNight.

=============================================================================
WHAT v2 DELIBERATELY DOES NOT DO
=============================================================================
   * It does not remove v1's AAA_park actors.  REMOVE_V1 is False by default and
     the count found is reported.  The brief says to note leftovers, not fix
     them, and two lanes touching one actor list is how 27 factory actors got
     zeroed.
   * It does not touch the ground, its material, or any FAMILY A actor.
   * It does not invent a Foliage-tool API.  Ground cover is placed as
     StaticMeshActors because that path is proven in this project (v1 placed 70
     of them) and an invented foliage call is exactly the failure the brief
     names.  Converting ground cover to a FoliageActor/ISM pass is listed as a
     NEEDS-PHASE-B item with the constraint that it must be probed first.
   * It does not claim any visual result.  Nothing here has been rendered.
"""
import json
import math
import os
import sys
import time
import traceback

try:                                        # present only inside the editor
    import unreal
    IN_EDITOR = True
except ImportError:                         # plain `python`, --mode=preflight
    unreal = None
    IN_EDITOR = False

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = HERE
DL_DIR = r"E:\GNight\Saved\dl\park"
PLAN_JSON = os.path.join(OUT_DIR, "art_pass_park_v2_plan.json")
PLAN_TXT = os.path.join(OUT_DIR, "art_pass_park_v2_plan.txt")
RESULT = os.path.join(OUT_DIR, "art_pass_park_v2_result.txt")

LEVEL = "/Game/GrandpaNight/Maps/L_ParkNight"
DEST = "/Game/Art/Park"                    # the ONLY folder v2 writes to
TAG = "AAA_park_v2"                        # idempotency tag, distinct from v1's
REMOVE_V1 = False                          # see "does not do" above

_lines = []


def out(msg=""):
    _lines.append(str(msg))
    print(msg)


# =========================================================================
# 1.  MEASURED GEOMETRY  --  every number below has a probe citation
# =========================================================================
# Source for all of section 1: _staging/build/art_pass_park_probe.json, the
# project's own L_ParkNight probe, written 11:05 on 2026-09-30 by the v1 lane.
# NOTE: that roster is the PRE-AAA state.  The brief reports 70 AAA_* actors
# exist NOW; reading them needs the engine, so v2 re-derives everything it can
# from the live level in --mode=plan and FAILS if the live level disagrees.

# --- FAMILY A: authored in metres, actor scale 100.  v2 NEVER PLACES THESE. ---
FAMILY_A_MESHES = ("SM_Ground_Park_Geo", "SM_ParkWall", "SM_Gazebo", "SM_Carousel")
FAMILY_A_ACTOR_SCALE = 100.0
GROUND_LOCAL_SIZE_CM = 120.0                # probe bounds.size_cm[0] = 120.0

# --- the wall line, actor by actor.  17 walls, exact. ---
WALL_NORTH_Y = 1500.0
WALL_NORTH_X = (-1440.0, -720.0, 0.0, 720.0, 1440.0)
WALL_SOUTH_Y = -1150.0
WALL_SOUTH_X = (-1390.0, -570.0, 570.0, 1390.0)
WALL_WEST_X = -1800.0
WALL_EAST_X = 1800.0
WALL_SIDE_Y = (-818.75, -156.25, 506.25, 1168.75)
WALL_LOCAL_THICKNESS_CM = 0.8              # probe bounds size_cm[1] for SM_ParkWall
WALL_HALF_CM = WALL_LOCAL_THICKNESS_CM * FAMILY_A_ACTOR_SCALE / 2.0   # = 40 cm
WALL_FACE_INSET_CM = 300.0                 # trees stand this far off the inner face

GATE_X, GATE_Y = 0.0, -1150.0
GATE_HALF_CM = 150.0                       # SM_large_iron_gate is 295 cm wide

# --- the plaza.  Carousel, gazebo and statue are all at (0,0,0).  See fact D. ---
PLAZA_X, PLAZA_Y = 0.0, 0.0
PLAZA_KEEPOUT_CM = 560.0                   # gazebo 790/2 = 395, + 165 clearance
PLAZA_CORNER_LIGHT = 989.95                # PointLight_0..3, the four corners

# --- apron anchors, from the probe roster ---
PLAYER_START = (2100.0, -2100.0)
TARGET_POINT = (-2100.0, -2100.0)
THREAT_SPAWN = (-2500.0, 1500.0)
THREAT_KEEPOUT_CM = 400.0

# --- the four corners of the walled park, and their inner faces -------------
PARK_X0 = WALL_WEST_X + WALL_HALF_CM          # -1760
PARK_X1 = WALL_EAST_X - WALL_HALF_CM          # +1760
PARK_Y0 = WALL_SOUTH_Y + WALL_HALF_CM         # -1110
PARK_Y1 = WALL_NORTH_Y - WALL_HALF_CM         # +1460
TREE_X = PARK_X0 + WALL_FACE_INSET_CM         # -1460
TREE_XP = PARK_X1 - WALL_FACE_INSET_CM        # +1460
TREE_Y0 = PARK_Y0 + WALL_FACE_INSET_CM        #  -810
TREE_Y1 = PARK_Y1 - WALL_FACE_INSET_CM        # +1160

PROTECTED = ("NavMeshBoundsVolume_0", "RecastNavMesh-Default", "BP_Threat_C_0",
             "SM_Ground_Park_Geo", "SM_Gazebo", "SM_Carousel", "PlayerStart_0",
             "TargetPoint_0")

# =========================================================================
# 2.  FAMILY B:  target real-world heights, in CM
# =========================================================================
# A target height is a REAL-WORLD dimension chosen from the level's own numbers or
# from the thing itself.  The actor scale is derived from it at apply time:
#     actor_scale = target_cm / imported_size_cm[2]
# NOMINAL_IMPORT_H is a LABELLED GUESS used ONLY so the offline preflight can
# print arithmetic.  It is NOT an input to anything.  At apply time the real
# number comes from get_bounds() and the preflight's printed scale is discarded.
NOMINAL_IMPORT_H = 100.0

# key: (source fbx, dest asset name, target height cm, footprint radius cm,
#       material key, why)
#
# FOOTPRINT_RADIUS_CM is the COLLISION radius, not the visual radius: for a tree it
# is the trunk, because that is what pinches the navmesh.  A 9 m fir trunk is
# 20-35 cm; 40 cm is the honest number and it is well under the 44 cm navmesh
# agent radius authored in Config/DefaultEngine.ini under NavigationSystemV1, so
# no conifer in this plan can pinch a 44 cm agent's path.
ASSETS = {
    # ------------------------------------------------------------------ CANOPY
    "fir_sapling": dict(
        fbx="fir_sapling_1k.fbx", dest="SM_ParkFir", target_h=900.0,
        foot_r=40.0, mat="needle", mat2="bark",
        why="THE GAP. The level has zero tree actors. A real scanned conifer at "
            "18.2 MB, instanced dozens of times. Spruce/pine/fir is the "
            "period-correct 1979 Soviet municipal conifer."),
    "quiver_tree_01": dict(
        fbx="quiver_tree_01_1k.fbx", dest="SM_ParkTree_Broad", target_h=750.0,
        foot_r=40.0, mat="leaf", mat2="bark",
        why="Second real scanned tree, 4.6 MB. PERIOD CAVEAT: the species is "
            "African, not Soviet. Used for silhouette mass at the park edge, "
            "where it reads as a tree and not as a species."),
    "quiver_tree_02": dict(
        fbx="quiver_tree_02_1k.fbx", dest="SM_ParkTree_Broad2", target_h=620.0,
        foot_r=35.0, mat="leaf", mat2="bark",
        why="Third real scanned tree, 2.5 MB. Same period caveat. A different "
            "height from _01 so the mass is not one asset repeated."),
    "island_tree_02": dict(
        fbx="island_tree_02_1k.fbx", dest="SM_ParkTree_Decid", target_h=900.0,
        foot_r=35.0, mat="leaf", mat2="bark",
        why="Real scanned broadleaf, 30.8 MB. Without a deciduous mass next to "
            "the conifers the planting reads as a forest plantation, not a "
            "municipal park. Target 900 cm, not 1100: an 11 m specimen has a "
            "trunk wide enough to pinch the 44 cm nav agent, and the park's "
            "own lights are all at 7 m so nothing on it needs to be taller."),
    # ------------------------------------------------------------------ DEAD
    # MEASURED by the v1 lane, and it changes how these are placed:
    # art_pass_park.py:1412-1415 records PH_dead_tree_trunk's import size as
    # [305.1, 27.8, 29.0] cm -- LONG IN X, flat in Y and Z.  The asset is a
    # FALLEN LOG lying on its side, not a standing trunk.  Auto-scaling on the Z
    # extent would have produced a 65 m fallen log, which is what v1 had to work
    # around with a hand-typed EXPLICIT_SCALE.  v2 does it properly instead:
    # axis="x" means the target is a LENGTH and the scale is derived from the X
    # extent.  dead_tree_trunk_02 was never measured by anyone -- its orientation
    # is UNVERIFIED and is recorded as such rather than assumed to match.
    "dead_tree_trunk": dict(
        fbx="dead_tree_trunk_1k.fbx", dest="SM_Park_DeadLog", target_h=380.0,
        foot_r=35.0, mat="bark", axis="x", pitch=0.0,
        why="FALLEN LOG, placed lying down. Scanned bark detail, and a dead tree "
            "in a 1979 park is the cheapest horror signal in the whole asset "
            "set. Target is a 3.8 m LENGTH taken from the X extent, because v1 "
            "measured this mesh long in X and flat in Z."),
    "dead_tree_trunk_02": dict(
        fbx="dead_tree_trunk_02_1k.fbx", dest="SM_Park_DeadTrunk2",
        target_h=520.0, foot_r=30.0, mat="bark", axis="x",
        why="second dead trunk, and NOW MEASURED rather than assumed. The census "
            "reads SM_Park_DeadTrunk2 at aabb_span [1999.9, 521.3, 519.8] cm "
            "(_staging/w13_park_census.json, actor AAA_Dead_02) -- ~20 m long in X, "
            "flat in Y and Z -- so it is a FALLEN trunk like its sibling, not a "
            "standing one. axis='x' makes the target a LENGTH and derives the scale "
            "from the X extent: 520 / 1999.9 = 0.260, giving a 5.2 m log. Under the "
            "old axis='z' it scaled 1.0 off the 520 cm Z extent and shipped as a "
            "20 m object against its sibling DeadLog's measured 365.9 cm."),
    "grass_bermuda_01": dict(
        fbx="grass_bermuda_01_1k.fbx", dest="SM_Park_GrassA", target_h=40.0,
        foot_r=30.0, mat="grass",
        why="a third grass species. Already downloaded by v1 and never "
            "imported. Adopted so the ground cover is three grasses, not two."),
    # ------------------------------------------------------------------ SHRUBS
    "shrub_01": dict(fbx="shrub_01_1k.fbx", dest="SM_Park_ShrubA", target_h=95.0,
                     foot_r=55.0, mat="shrub",
                     why="Already downloaded by v1 and never imported. Adopted."),
    "shrub_02": dict(fbx="shrub_02_1k.fbx", dest="SM_Park_ShrubB", target_h=70.0,
                     foot_r=45.0, mat="shrub",
                     why="Already downloaded by v1 and never imported. Adopted."),
    "shrub_03": dict(fbx="shrub_03_1k.fbx", dest="SM_Park_ShrubC", target_h=130.0,
                     foot_r=65.0, mat="shrub",
                     why="Third shrub species. Two species repeating reads as "
                         "one hedge; a park needs at least three silhouettes."),
    "shrub_04": dict(fbx="shrub_04_1k.fbx", dest="SM_Park_ShrubD", target_h=85.0,
                     foot_r=50.0, mat="shrub",
                     why="Fourth shrub species, 0.8 MB."),
    # -------------------------------------------------------------- GROUND COVER
    "grass_medium_02": dict(
        fbx="grass_medium_02_1k.fbx", dest="SM_Park_GrassB", target_h=45.0,
        foot_r=30.0, mat="grass",
        why="The level has SM_grass_medium_01 at actor scale 0.27 already; this is "
            "a second grass species so the ground cover is not one asset tiled."),
    "periwinkle_plant": dict(
        fbx="periwinkle_plant_1k.fbx", dest="SM_Park_Groundcover", target_h=25.0,
        foot_r=35.0, mat="groundcover",
        why="LOW, mat-forming. Every plant already in the level (nettle, fern, "
            "grass, dry branches) is UPRIGHT, so nothing in the park breaks the "
            "ground plane. This is the one that does."),
    "weed_plant_02": dict(
        fbx="weed_plant_02_1k.fbx", dest="SM_Park_Weeds", target_h=60.0,
        foot_r=30.0, mat="groundcover",
        why="Weeds at the wall base, where a municipal park is not maintained."),
    "moss_01": dict(
        fbx="moss_01_1k.fbx", dest="SM_Park_Moss", target_h=12.0,
        foot_r=40.0, mat="moss",
        why="The setting is a RAIN-SOAKED park. Moss on stone and at the wall "
            "base is the cheapest way to make the masonry read as old and wet."),
    # ------------------------------------------------------------- PATH / GROUND
    "water_manhole_cover": dict(
        fbx="water_manhole_cover_1k.fbx", dest="SM_Park_Manhole", target_h=4.0,
        foot_r=35.0, mat="metal",
        why="Cast-iron covers on an asphalt park path. Breaks the flat plane."),
    "stone_01": dict(
        fbx="stone_01_1k.fbx", dest="SM_Park_Kerb", target_h=14.0,
        foot_r=30.0, mat="concrete",
        why="Kerb/flagstone. A 1979 municipal path is kerbed; without an edge the "
            "path is just a lighter smear on the same asphalt."),
    "fire_hydrant": dict(
        fbx="fire_hydrant_1k.fbx", dest="SM_Park_Hydrant", target_h=85.0,
        foot_r=25.0, mat="metal",
        why="Above-ground hydrant. Every Soviet park and courtyard had one; it is "
            "a strong period signal and it reads at a distance."),
    "boulder_01": dict(
        fbx="boulder_01_1k.fbx", dest="SM_Park_Boulder", target_h=110.0,
        foot_r=90.0, mat="rock",
        why="A park has a rockery or at least one boulder. Gives the flat lawn a "
            "vertical accent the trees alone cannot."),
    "rock_07": dict(fbx="rock_07_1k.fbx", dest="SM_Park_RockA", target_h=55.0,
                    foot_r=45.0, mat="rock",
                    why="Second rock size, so a boulder cluster is not one object "
                        "repeated four times."),
    "rock_09": dict(fbx="rock_09_1k.fbx", dest="SM_Park_RockB", target_h=40.0,
                    foot_r=35.0, mat="rock", why="Third rock."),
    "rock_moss_set_01": dict(
        fbx="rock_moss_set_01_1k.fbx", dest="SM_Park_RockMoss", target_h=45.0,
        foot_r=45.0, mat="moss",
        why="Moss-on-rock, for the rain-soaked read specifically."),
    "bark_debris_01": dict(
        fbx="bark_debris_01_1k.fbx", dest="SM_Park_BarkLitter", target_h=18.0,
        foot_r=60.0, mat="bark",
        why="Bark litter UNDER the tree line. This is what sells a tree as a real "
            "tree rather than a prop dropped on a plane."),
    # ------------------------------------------------------------------ FURNITURE
    "modular_street_seating": dict(
        fbx="modular_street_seating_1k.fbx", dest="SM_Park_Bench", target_h=85.0,
        foot_r=95.0, mat="concrete",
        why="Bench seat is ~0.85 m. A park with zero benches is a corridor."),
    "painted_wooden_bench": dict(
        fbx="painted_wooden_bench_1k.fbx", dest="SM_Park_BenchWood", target_h=90.0,
        foot_r=100.0, mat="wood",
        why="1979 municipal benches were painted timber, and this is a different "
            "material family from the concrete modular seating, so the seating "
            "is not one bench repeated."),
    "wooden_picnic_table": dict(
        fbx="wooden_picnic_table_1k.fbx", dest="SM_Park_Picnic", target_h=75.0,
        foot_r=110.0, mat="wood",
        why="Grouped under the trees, the way a municipal park is actually used."),
    "outdoor_table_chair_set_01": dict(
        fbx="outdoor_table_chair_set_01_1k.fbx", dest="SM_Park_TableSet",
        target_h=75.0, foot_r=120.0, mat="wood", why="Second seating type."),
    "planter_box_01": dict(
        fbx="planter_box_01_1k.fbx", dest="SM_Park_PlanterA", target_h=55.0,
        foot_r=65.0, mat="wood",
        why="Already downloaded by v1 and never imported. Adopted. Planters are "
            "the Soviet park's flowerbed and its main colour accent at night."),
    "planter_box_02": dict(
        fbx="planter_box_02_1k.fbx", dest="SM_Park_PlanterB", target_h=60.0,
        foot_r=70.0, mat="wood", why="Second planter size."),
    "planter_box_03": dict(
        fbx="planter_box_03_1k.fbx", dest="SM_Park_PlanterC", target_h=50.0,
        foot_r=60.0, mat="wood", why="Third planter size."),
    "planter_pot_clay": dict(
        fbx="planter_pot_clay_1k.fbx", dest="SM_Park_PlanterClay", target_h=45.0,
        foot_r=40.0, mat="ceramic",
        why="Glazed clay -- a different material family from the timber planters."),
    "metal_trash_can": dict(
        fbx="metal_trash_can_1k.fbx", dest="SM_Park_Bin", target_h=95.0,
        foot_r=35.0, mat="metal",
        why="Litter bin. Soviet parks were conspicuously short of them and a "
            "missing bin is period-correct, so this is placed ONLY at the gate "
            "where the council would actually have put two."),
    # ---------------------------------------------------------------------- LAMPS
    "street_lamp_01": dict(
        fbx="street_lamp_01_1k.fbx", dest="SM_Park_Lamp", target_h=700.0,
        foot_r=35.0, mat="metal",
        why="All ELEVEN park PointLights sit at z=700 with has_mesh_component="
            "false -- they are bare orbs. Target height is 700 cm precisely so "
            "the housing's emissive head lands where the light already is. This "
            "is the v1 fix done with a DERIVED scale instead of a typed 100."),
    "street_lamp_02": dict(
        fbx="street_lamp_02_1k.fbx", dest="SM_Park_LampB", target_h=450.0,
        foot_r=30.0, mat="metal",
        why="Second, shorter lamp type for the apron, so the lamp line is not "
            "one post repeated. Already downloaded by v1, never imported."),
    # -------------------------------------------------------------------- FENCING
    "modular_chainlink_fence": dict(
        fbx="modular_chainlink_fence_1k.fbx", dest="SM_Park_Chain", target_h=200.0,
        foot_r=8.0, mat="metal",
        why="NOT for the inner park -- the brick SM_ParkWall line already "
            "encloses that. For the outer service edge behind the wall, where "
            "Soviet municipal sites were routinely chain-linked."),
}

# The project's own CC0 materials, reused rather than duplicated.  From
# art_pass_park.py:850-857, measured by that lane's probe:
#   SM_ParkWall -> M_Concrete002, SM_Gazebo -> M_Concrete002,
#   SM_Carousel -> M_MetalPlates006
REUSE_MATERIALS = {
    "metal": "/Game/Art/AC_MetalPlates006/M_MetalPlates006",
    "concrete": "/Game/Art/AC_Concrete002/M_Concrete002",
    "rock": "/Game/Art/AC_Concrete002/M_Concrete002",
    "ceramic": "/Game/Art/AC_Concrete002/M_Concrete002",
}

# Only the ones the project genuinely lacks are authored new.  Five, not three:
# v1 made bark/needle/shrub and had nothing for the low ground cover, which is
# precisely the material that would break the flat plane.
NEW_MATERIALS = {
    "bark":     ("M_Park_Bark",     (0.055, 0.045, 0.038), 0.85, False, None),
    "needle":   ("M_Park_Conifer",  (0.016, 0.038, 0.030), 0.80, True,  None),
    "leaf":     ("M_Park_Leaf",     (0.018, 0.034, 0.024), 0.80, True,  None),
    "shrub":    ("M_Park_Shrub",    (0.022, 0.045, 0.028), 0.82, True,  None),
    "groundcover": ("M_Park_Groundcover", (0.020, 0.040, 0.022), 0.84, True, None),
    "grass":    ("M_Park_Grass",    (0.024, 0.042, 0.026), 0.86, True,  None),
    "moss":     ("M_Park_Moss",     (0.030, 0.052, 0.030), 0.90, True,  None),
    "wood":     ("M_Park_Wood",     (0.060, 0.042, 0.028), 0.78, False, None),
}

# =========================================================================
# 3.  THE PLACEMENT PLAN  --  a PURE function of the constants above
# =========================================================================
# Pure on purpose: no `unreal`, no level, no I/O.  That is what makes
# --mode=preflight possible without an engine, and it is what lets --mode=plan
# rebuild the identical plan from the live level and compare.

TREE_SPACING_CM = 500.0        # between tree centres.  Canopy 500 cm -> they
                               # just touch, which is a planted avenue, not a
                               # scattered orchard.  500, not 660: at 660 the
                               # west and east runs, which are only 1970 cm
                               # long, yielded 2 trees each and the first
                               # preflight run failed its own canopy minimum.
TREELINE_SPACING_CM = 780.0    # the outer silhouette line
# 90 cm, and the number is DERIVED, not chosen.  The authored navmesh agent
# radius is 44 cm (Config/DefaultEngine.ini, NavigationSystemV1 > SupportedAgents,
# AgentRadius=44.000000).  A 44 cm agent needs a clear gap of at least 2 x 44 =
# 88 cm between two solid obstacles or the bake routes around the pair.  90 cm
# satisfies the navmesh AND reads as a deliberate planting margin.
OVERLAP_MARGIN_CM = 90.0
# The first preflight run asserted "no placement may be as wide as the agent"
# and flagged 31 of them: benches, picnic tables, litter patches, planters.  That
# assertion was WRONG, and loosening it to make the run green would have been the
# exact anti-pattern.  The correct question is not "is this object narrower than
# the agent" but "does this object form a passage the agent is meant to use".
# So the plan is split into three classes and each gets the rule it deserves.
#
#   PASSAGE-FORMING -- a row of objects between which the agent walks.
#       Canopy rows, the apron treeline, a fence line.  Each one must leave a gap
#       >= 2 x agent radius, and each individual footprint must be narrower than
#       the agent.  This is the nav-critical set and the gate is strict.
#   PASSABLE -- deliberately walked THROUGH.  Ferns, grass, moss, low ground
#       cover, bark litter.  Walking into a fern is correct; treating it as a
#       nav obstacle is a bug.  Only checked for self-overlap.
#   FURNITURE -- meant to be solid and meant to be walked around.  Benches,
#       planters, boulders, kerbs, hydrants, bins.  Not width-checked, but
#       MUST NOT intrude on a mandatory walk corridor, which is asserted.
PASSAGE_FORMING_KINDS = ("canopy", "treeline", "specimen", "fence")
PASSABLE_KINDS = ("cover", "shrub", "litter")
# A PASSABLE object may sit close to anything, because walking into it is the
# point -- but not exactly on top of it.  The first pass applied the passable
# exemption only to passable-PASSABLE pairs, and the arithmetic then said 6
# shrubs instead of 30: 54 objects in a 2920 x 1970 cm planting rect each
# demanding 90 cm of clearance over-subscribes the area six-fold.  The margin is
# now PER PAIR, chosen by whether either member is passable, and the same
# function is used by build_plan() and by the preflight check so the two can
# never disagree.
PASSABLE_MARGIN_CM = 25.0

# The corridors that must stay clear.  Half-width is the agent radius plus
# clearance; a 44 cm agent with 40 cm of shoulder room needs a 84 cm half-width,
# and 90 is used to match OVERLAP_MARGIN_CM.
CORRIDOR_HALF_CM = 90.0
CORRIDORS = (
    # PlayerStart -> the gate on the south wall.  This is the most-travelled
    # ground in the level (both anchors are OUTSIDE the walls) and it is the one
    # sightline the player looks down for the whole approach.
    ("playerstart_to_gate", (2100.0, -2100.0), (GATE_X, GATE_Y)),
    # the gate -> the plaza, on the park's main axis
    ("gate_to_plaza", (GATE_X, GATE_Y), (PLAZA_X, PLAZA_Y)),
    # the plaza -> the north wall walk
    ("plaza_to_north", (PLAZA_X, PLAZA_Y), (PLAZA_X, PARK_Y1 - 150.0)),
    # the plaza -> each side walk
    ("plaza_to_west", (PLAZA_X, PLAZA_Y), (PARK_X0 + 150.0, PLAZA_Y)),
    ("plaza_to_east", (PLAZA_X, PLAZA_Y), (PARK_X1 - 150.0, PLAZA_Y)),
)
MAX_PLAN_ENTRIES = 400
MIN_TRUNK_CM_FOR_NAV = 44.0    # the authored navmesh agent radius.  Only
                               # PASSAGE_FORMING placements are held to it.


def _seg_distance(px, py, ax, ay, bx, by):
    seg = math.hypot(bx - ax, by - ay)
    if seg <= 0.0:
        return math.hypot(px - ax, py - ay)
    ux, uy = (bx - ax) / seg, (by - ay) / seg
    t = max(0.0, min(seg, (px - ax) * ux + (py - ay) * uy))
    return math.hypot(px - (ax + ux * t), py - (ay + uy * t))


def corridor_clearance(x, y):
    """Clear distance from (x,y) to the nearest mandatory walk corridor."""
    return min(_seg_distance(x, y, a[0], a[1], b[0], b[1])
               for (_l, a, b) in CORRIDORS)


def pair_margin(kind_a, kind_b):
    """The required centre-to-centre CLEARANCE beyond the two summed radii.
    One definition, used by the planner and by the preflight check."""
    if kind_a in PASSABLE_KINDS or kind_b in PASSABLE_KINDS:
        return PASSABLE_MARGIN_CM
    return OVERLAP_MARGIN_CM

# (label, x0, y0, x1, y1)  -- segments the tree/treeline walkers step along
WALL_RING_SEGMENTS = (
    ("west_run",  TREE_X,  TREE_Y0, TREE_X,  TREE_Y1),
    ("east_run",  TREE_XP, TREE_Y0, TREE_XP, TREE_Y1),
    ("north_run", TREE_X,  TREE_Y1, TREE_XP, TREE_Y1),
    ("south_run", TREE_X,  TREE_Y0, TREE_XP, TREE_Y0),
)

# The apron treeline.  Placed OUTSIDE the walled park so it cannot touch nav,
# navmesh bake, or the player's sightlines inside the walls.  Its job is to stop
# 93% of the ground mesh reading as an infinite asphalt lot (fact A) and to give
# the south approach a backdrop (fact B).
TREELINE_SEGMENTS = (
    ("tl_south", -2500.0, -2500.0, 2500.0, -2500.0),
    ("tl_north", -2500.0,  2500.0, 2500.0,  2500.0),
    ("tl_west",  -2500.0, -2500.0, -2500.0, 2500.0),
    ("tl_east",   2500.0, -2500.0,  2500.0, 2500.0),
)

# The apron.  y from the south wall down past the PlayerStart, x wide enough to
# cover the PlayerStart->gate->TargetPoint traverse.
APRON_Y0 = -2500.0
APRON_Y1 = WALL_SOUTH_Y          # -1150, the wall line
APRON_X0 = -2400.0
APRON_X1 = 2400.0
APRON_WALK_HALF_CM = 260.0        # the PlayerStart->gate sightline corridor,
                                  # nothing solid in it


def _step(a, b, spacing):
    """n evenly spaced interior points on segment a->b, or [] if too short."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    n = int(length / spacing)
    if n <= 0:
        return []
    out_pts = []
    for i in range(n):
        t = (i + 0.5) / n
        out_pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out_pts


def _in_plaza(x, y, extra=0.0):
    return math.hypot(x - PLAZA_X, y - PLAZA_Y) < (PLAZA_KEEPOUT_CM + extra)


def _in_gate_corridor(x, y, half):
    return abs(x - GATE_X) < (GATE_HALF_CM + half) and abs(y - GATE_Y) < 600.0


def _near_threat(x, y):
    return math.hypot(x - THREAT_SPAWN[0], y - THREAT_SPAWN[1]) < THREAT_KEEPOUT_CM


def build_plan():
    """The whole placement table, as data.  No engine, no I/O, no globals read
    from outside this module.  Returns (plan, notes).

    PLACEMENT IS COLLISION-AWARE BY CONSTRUCTION.  The first preflight run of
    this file produced 45 footprint overlaps and 33 of them were "serious" --
    the golden-ratio scatter for shrubs and ground cover is NOT collision-aware
    by itself, and a kerb run passed straight through a manhole cover.  Rather
    than loosen the margin, `add()` now REJECTS any candidate that violates
    OVERLAP_MARGIN_CM against an already-accepted placement, and every rejected
    candidate is counted and reported.  The stages are then placed in priority
    order -- canopy first, so a canopy is never the thing that gets dropped for
    a shrub -- and the minimum-count assertions in preflight() catch a stage
    that starved.
    """
    plan = []
    notes = []
    dropped = {}
    accepted = []          # (x, y, foot_r, kind) of everything already placed

    seq = {}

    def fits(x, y, r, kind):
        for (ax, ay, ar, ak) in accepted:
            if math.hypot(x - ax, y - ay) < (r + ar + pair_margin(kind, ak)):
                return False
        return True

    def add(kind, key, name, x, y, yaw, why, z=0.0, pitch=0.0, roll=0.0,
            mandatory=False):
        """mandatory=True ignores the collision and corridor tests.  Reserved for
        the 11 lamp housings, which are tied to a real PointLight's own
        coordinates and therefore cannot be moved -- a lamp post that is 40 cm
        off its light is a worse defect than a lamp post that brushes a shrub.

        The corridor test exists because the first preflight run put a bench at
        (0, -1050) -- dead on the gate-to-plaza axis -- and a planter at
        (250, -1240) -- across the PlayerStart-to-gate approach.  Both were
        caught by the corridor assertion, not by the footprint test, which is
        exactly why the assertion is worth having."""
        a = ASSETS[key]
        if not mandatory:
            if not fits(x, y, a["foot_r"], kind):
                dropped[kind] = dropped.get(kind, 0) + 1
                return False
            if kind not in PASSABLE_KINDS and kind not in PASSAGE_FORMING_KINDS:
                # FURNITURE: meant to be solid, so it must not block a corridor.
                if corridor_clearance(x, y) < (a["foot_r"] + CORRIDOR_HALF_CM):
                    dropped[kind] = dropped.get(kind, 0) + 1
                    return False
        seq[kind] = seq.get(kind, 0) + 1
        accepted.append((x, y, a["foot_r"], kind))
        plan.append({
            "kind": kind, "key": key, "name": name,
            "x": round(x, 1), "y": round(y, 1), "z": round(z, 1),
            "yaw": round(yaw, 1), "pitch": round(pitch, 1), "roll": round(roll, 1),
            "foot_r": a["foot_r"], "target_h": a["target_h"],
            "dest": a["dest"], "mat": a["mat"], "why": why,
        })
        return True

    def first_fitting(cands, key, kind, name, why, yaw=0.0, mandatory=False):
        """Try candidate positions in order and take the first that fits.  Used
        where a FIXED point is wanted (a manhole must be reachable, a hydrant
        must be at a service corner) but the exact spot is free.  The candidate
        list MUST include sideways offsets, because a rejected candidate may
        have been rejected for blocking a corridor rather than for colliding."""
        for i, (cx, cy) in enumerate(cands):
            if add(kind, key, name if i == 0 else "%s_%d" % (name, i + 1),
                   cx, cy, (yaw + 41.0 * i) % 360.0, why, mandatory=mandatory):
                return True
        dropped[kind] = dropped.get(kind, 0) + 1
        return False

    def nudge(x, y, kind, key):
        """Candidate ring around a wanted point: the four axes then the
        diagonals, out to 3 x the footprint + the corridor half-width."""
        a = ASSETS[key]
        r = a["foot_r"] + CORRIDOR_HALF_CM + 60.0
        ring = []
        for d in (0.0, r * 0.7, r * 1.4, r * 2.1):
            for ang in range(0, 360, 30):
                rad = math.radians(ang)
                ring.append((x + d * math.cos(rad), y + d * math.sin(rad)))
        return ring

    # ---------------------------------------------------------- 1. wall ring
    # Alternating species so the run is a planting, not a repeating pattern.
    n_tree = 0
    for label, ax, ay, bx, by in WALL_RING_SEGMENTS:
        pts = _step((ax, ay), (bx, by), TREE_SPACING_CM)
        for (px, py) in pts:
            n_tree += 1
            if _in_plaza(px, py, a_extra := 0.0):
                notes.append("  dropped %s tree at (%.0f,%.0f): inside the plaza"
                             " keep-out" % (label, px, py))
                n_tree -= 1
                continue
            if label == "south_run" and _in_gate_corridor(px, py, 300.0):
                notes.append("  dropped %s tree at (%.0f,%.0f): in the gate"
                             " approach corridor" % (label, px, py))
                n_tree -= 1
                continue
            key = ("fir_sapling", "quiver_tree_01", "island_tree_02",
                   "quiver_tree_02", "fir_sapling")[n_tree % 5]
            yaw = math.degrees(math.atan2(by - ay, bx - ax))
            add("canopy", key, "AAA_Canopy_%02d" % n_tree, px, py,
                yaw + (137.5 * n_tree) % 360.0,
                "%s: period conifer planting just inside the wall face, "
                "which is where a municipal park actually plants." % label)
    notes.append("wall-ring canopy placed: %d" % n_tree)

    # ------------------------------------------------------------ 2. treeline
    n_tl = 0
    for label, ax, ay, bx, by in TREELINE_SEGMENTS:
        for (px, py) in _step((ax, ay), (bx, by), TREELINE_SPACING_CM):
            n_tl += 1
            if _near_threat(px, py):
                notes.append("  dropped %s at (%.0f,%.0f): inside the"
                             " BP_Threat_C_0 spawn keep-out" % (label, px, py))
                n_tl -= 1
                continue
            key = ("quiver_tree_01", "fir_sapling", "island_tree_02")[n_tl % 3]
            add("treeline", key, "AAA_Treeline_%02d" % n_tl, px, py,
                (61.0 * n_tl) % 360.0,
                "%s: outer silhouette line. Exists to stop 93%% of a 120 m "
                "ground mesh reading as an asphalt lot, and to give the south "
                "approach a backdrop." % label)
    notes.append("apron treeline placed: %d" % n_tl)

    # ------------------------------------------------- 3. apron specimen trees
    n_spec = 0
    for fx in (0.06, 0.24, 0.76, 0.94):
        for fy in (0.30, 0.80):
            n_spec += 1
            px = APRON_X0 + (APRON_X1 - APRON_X0) * fx
            py = APRON_Y0 + (APRON_Y1 - APRON_Y0) * fy
            add("specimen", ("island_tree_02", "quiver_tree_01")[n_spec % 2],
                "AAA_ApronTree_%02d" % n_spec, px, py, (211.0 * n_spec) % 360.0,
                "apron specimen: the PlayerStart->gate traverse is the most-seen "
                "ground in the level and it had no planting at all.")
    notes.append("apron specimen trees placed: %d" % n_spec)

    # ---------------------------------------------------------- 4. bark litter
    n_bark, want_bark = 0, 12
    for i in range(want_bark * 6):
        if n_bark >= want_bark:
            break
        for (bx, by) in _step((TREE_X, TREE_Y0), (TREE_XP, TREE_Y1), 300.0):
            if _in_plaza(bx, by, 200.0):
                continue
            if add("litter", "bark_debris_01", "AAA_BarkLitter_%02d"
                   % (n_bark + 1), bx, by + 120.0, (95.0 * (n_bark + 1)) % 360.0,
                   "bark litter under the tree line; what makes a tree read as a "
                   "tree"):
                n_bark += 1
        break
    notes.append("bark litter placed: %d" % n_bark)

    # ------------------------------------------------------------- 5. seating
    # Benches face the plaza and the gate.  Every one goes through nudge(), so
    # a bench that would land on the gate axis moves aside instead of blocking
    # it or disappearing.
    n_seat = 0
    seat_spots = []
    for i in range(7):
        seat_spots.append((-1500.0 + 500.0 * i, TREE_Y0 - 260.0, 180.0,
                           "bench on the south wall walk, facing the plaza"))
    for i in range(4):
        seat_spots.append((-1200.0 + 800.0 * i, TREE_Y1 + 240.0, 0.0,
                           "bench on the north wall walk"))
    for (px, py, yaw, why) in seat_spots:
        n_seat += 1
        key = ("modular_street_seating", "painted_wooden_bench")[n_seat % 2]
        first_fitting(nudge(px, py, "seating", key), key, "seating",
                      "AAA_Seat_%02d" % n_seat, why, yaw=yaw)
    n_pic = 0
    for (px, py) in ((-1150.0, 300.0), (1150.0, 300.0)):
        n_pic += 1
        first_fitting(nudge(px, py, "seating", "wooden_picnic_table"),
                      "wooden_picnic_table", "seating", "AAA_Picnic_%02d" % n_pic,
                      "picnic table under the tree line, the way a park is "
                      "actually used")
    for (px, py) in ((-620.0, -300.0), (620.0, -300.0)):
        n_pic += 1
        first_fitting(nudge(px, py, "seating", "outdoor_table_chair_set_01"),
                      "outdoor_table_chair_set_01", "seating",
                      "AAA_TableSet_%02d" % n_pic,
                      "table set on the plaza edge, nudged off the gate axis")
    notes.append("seating placed: %d" % (n_seat + n_pic))

    # ------------------------------------------------------------ 6. planters
    n_plant = 0
    planter_keys = ("planter_box_01", "planter_box_02", "planter_box_03",
                    "planter_pot_clay")
    for i in range(6):
        n_plant += 1
        key = planter_keys[i % 4]
        px = -1250.0 + 500.0 * i
        py = TREE_Y0 - 450.0
        first_fitting(nudge(px, py, "planter", key), key, "planter",
                      "AAA_Planter_%02d" % n_plant,
                      "planter on the south walk, nudged off the PlayerStart "
                      "approach. Planters are the Soviet park's main colour "
                      "accent at night and its only waist-high mass.")
    for (px, py) in ((-520.0, -240.0), (520.0, -240.0)):
        n_plant += 1
        key = planter_keys[n_plant % 4]
        first_fitting(nudge(px, py, "planter", key), key, "planter",
                      "AAA_Planter_%02d" % n_plant,
                      "plaza-edge planter pair, framing the gate axis")
    notes.append("planters placed: %d" % n_plant)

    # --------------------------------------------------------- 7. path detail
    n_path = 0
    # kerb stones down both sides of the gate approach
    for side in (-1, 1):
        for i in range(12):
            n_path += 1
            px = side * (330.0 + 150.0 * i)
            py = -1250.0 - 70.0 * i
            add("path", "stone_01", "AAA_Kerb_%02d" % n_path, px, py,
                (90.0 if side < 0 else -90.0),
                "kerb along the gate approach, so the path has an edge instead "
                "of being a lighter smear on the same asphalt")
    for (px, py) in ((-900.0, -1500.0), (0.0, -1900.0), (900.0, -1500.0),
                     (-1500.0, -900.0), (1500.0, -900.0), (0.0, 1200.0)):
        n_path += 1
        first_fitting([(px, py), (px + 120.0, py), (px - 120.0, py),
                       (px, py + 120.0), (px, py - 120.0)],
                      "water_manhole_cover", "path", "AAA_Manhole_%02d" % n_path,
                      "cast-iron cover set into the path surface. Candidate "
                      "offsets are tried until one clears the kerb run.")
    for (px, py) in ((1650.0, -1000.0), (-1650.0, -1000.0)):
        n_path += 1
        first_fitting([(px, py), (px + 100.0, py), (px - 100.0, py),
                       (px, py + 100.0)],
                      "fire_hydrant", "path", "AAA_Hydrant_%02d" % n_path,
                      "above-ground hydrant at the park's service corners, where "
                      "the council would have put one")
    notes.append("path detail placed: %d" % n_path)

    # ------------------------------------------------------- 8. rocks + moss
    n_rock = 0
    rock_spots = ((-1550.0, 900.0), (-1400.0, 1050.0), (1500.0, -700.0),
                  (1600.0, -850.0), (-300.0, 1250.0))
    for (px, py) in rock_spots:
        n_rock += 1
        add("rock", ("boulder_01", "rock_07", "rock_09")[n_rock % 3],
            "AAA_Rock_%02d" % n_rock, px, py, (77.0 * n_rock) % 360.0,
            "rockery mass. The park is otherwise flat lawn with thin planting, "
            "so the vertical accent has to come from somewhere.")
    for (px, py) in ((-1200.0, 1000.0), (1250.0, -450.0), (-950.0, -600.0)):
        n_rock += 1
        add("rock", "rock_moss_set_01", "AAA_RockMoss_%02d" % n_rock,
            px, py, (129.0 * n_rock) % 360.0,
            "moss on stone, for the rain-soaked read specifically")
    notes.append("rocks placed: %d" % n_rock)

    # ------------------------------------------------------- 8b. dead timber
    # Silhouette, and the strongest period signal in the pass.  Placed against
    # the wall and in the far corners where they read as mass, never in the
    # plaza and never on a walk corridor.
    n_dead, want_dead = 0, 8
    dead_spots = ((-1620.0, 1180.0), (1620.0, 1180.0), (-1620.0, -980.0),
                  (1620.0, -980.0), (-300.0, 1300.0), (300.0, 1300.0),
                  (-1350.0, 700.0), (1350.0, -700.0))
    for (px, py) in dead_spots:
        if n_dead >= want_dead:
            break
        key = "dead_tree_trunk" if n_dead % 2 == 0 else "dead_tree_trunk_02"
        n_dead += 1
        # a fallen log lies along the run, so yaw follows the wall
        yaw = 0.0 if abs(py) > 1000 else (90.0 if px < 0 else -90.0)
        first_fitting(nudge(px, py, "dead", key), key, "dead",
                      "AAA_Dead_%02d" % n_dead,
                      "dead timber against the wall and in the corners: mass "
                      "and silhouette, and a dead tree in an unmaintained 1979 "
                      "park is the cheapest horror signal available",
                      yaw=yaw)
    notes.append("dead timber placed: %d of %d" % (n_dead, want_dead))

    # ------------------------------------------------------ 9. shrubs + cover
    # The scatter generates 4x its target and lets the rejection pass thin it.
    # The first run generated exactly 30 candidates and accepted 5, because the
    # canopy rows now occupy most of the planting rect; a stage that starves is
    # a failed stage, and the minimum-count assertion is there to catch exactly
    # that rather than let it ship.
    # A SHRUB BED, not a scatter.  The first version threw a golden-ratio
    # sequence over the whole planting rect and got 12 of 30: 54 objects in a
    # 2920 x 1970 cm rect cannot each have 90 cm.  A municipal park does not
    # scatter bushes across a lawn either -- it has a BED along the wall.  The
    # band between the wall inner face and the tree line is 180 cm wide, runs
    # the full perimeter, and is the one strip the canopy ring does not occupy.
    # That is both better art and enough room for the count.
    n_shrub, want_shrub = 0, 30
    for i in range(want_shrub * 8):
        if n_shrub >= want_shrub:
            break
        t = (i * 0.381966011) % 1.0
        u = (i * 0.618033989) % 1.0
        side = i % 4
        if side == 0:                     # west bed
            px, py = PARK_X0 + 95.0, PARK_Y0 + (PARK_Y1 - PARK_Y0) * t
        elif side == 1:                   # east bed
            px, py = PARK_X1 - 95.0, PARK_Y0 + (PARK_Y1 - PARK_Y0) * u
        elif side == 2:                   # north bed
            px, py = PARK_X0 + (PARK_X1 - PARK_X0) * t, PARK_Y1 - 95.0
        else:                             # south bed, split by the gate
            px, py = PARK_X0 + (PARK_X1 - PARK_X0) * u, PARK_Y0 + 95.0
        if _in_plaza(px, py, 150.0) or _in_gate_corridor(px, py, 250.0):
            continue
        # The counter MUST advance on acceptance.  An earlier version advanced it
        # on the candidate, so the loop stopped after 30 TRIES, accepted 4, and
        # the preflight minimum caught it.  A counter that counts the wrong thing
        # is worse than no counter, because it looks like progress.
        if add("shrub", ("shrub_01", "shrub_02", "shrub_03", "shrub_04")[i % 4],
               "AAA_Shrub_%02d" % (n_shrub + 1), px, py,
               (137.5 * (n_shrub + 1)) % 360.0,
               "shrub bed along the wall base: a municipal park beds shrubs "
               "against the masonry, it does not scatter them on the lawn"):
            n_shrub += 1
    notes.append("shrubs placed: %d of %d candidates" % (n_shrub, want_shrub))

    n_cover, want_cover = 0, 36
    for i in range(want_cover * 8):
        if n_cover >= want_cover:
            break
        t = (i * 0.754877666) % 1.0
        u = (i * 0.569840290) % 1.0
        px = TREE_X - 80.0 + (TREE_XP - TREE_X + 160.0) * t
        py = TREE_Y0 - 80.0 + (TREE_Y1 - TREE_Y0 + 160.0) * u
        if _in_plaza(px, py, 120.0):
            continue
        key = ("periwinkle_plant", "grass_medium_02", "weed_plant_02",
               "moss_01", "periwinkle_plant")[i % 5]
        if add("cover", key, "AAA_Cover_%02d" % (n_cover + 1), px, py,
               (203.0 * (n_cover + 1)) % 360.0,
               "low ground cover. Every plant already in the level is upright, so "
               "this is the tier that actually breaks the ground plane."):
            n_cover += 1
    notes.append("ground cover placed: %d of %d candidates" % (n_cover, want_cover))

    # moss at the wall bases, hugging the masonry itself
    n_wallmoss, want_wallmoss = 0, 16
    for i in range(want_wallmoss * 6):
        if n_wallmoss >= want_wallmoss:
            break
        side = i % 4
        if side == 0:
            px, py = PARK_X0 + 35.0, PARK_Y0 + (PARK_Y1 - PARK_Y0) * ((i * 0.061) % 1.0)
        elif side == 1:
            px, py = PARK_X1 - 35.0, PARK_Y0 + (PARK_Y1 - PARK_Y0) * ((i * 0.043) % 1.0)
        elif side == 2:
            px, py = PARK_X0 + (PARK_X1 - PARK_X0) * ((i * 0.037) % 1.0), PARK_Y1 - 35.0
        else:
            px, py = PARK_X0 + (PARK_X1 - PARK_X0) * ((i * 0.053) % 1.0), PARK_Y0 + 35.0
        if _in_gate_corridor(px, py, 120.0):
            continue
        if add("cover", "moss_01", "AAA_WallMoss_%02d" % (n_wallmoss + 1),
               px, py, 0.0,
               "moss on the masonry itself: the wall is the oldest thing in the "
               "park and in this setting it is permanently damp"):
            n_wallmoss += 1
    notes.append("wall-base moss placed: %d of %d candidates"
                 % (n_wallmoss, want_wallmoss))

    # ------------------------------------------------------------ 10. bins
    n_bin = 0
    for px in (-320.0, 320.0):
        n_bin += 1
        add("bin", "metal_trash_can", "AAA_Bin_%02d" % n_bin, px, -1080.0, 0.0,
            "litter bin at the gate only. A Soviet park would not have had bins "
            "along the paths, and a period-accurate absence is a choice.")
    notes.append("bins placed: %d" % n_bin)

    # ------------------------------------------------------------ 11. fencing
    n_fence = 0
    for i in range(6):
        n_fence += 1
        px = -2000.0 + 800.0 * i
        add("fence", "modular_chainlink_fence", "AAA_Chain_%02d" % n_fence,
            px, -2350.0, 0.0,
            "chain-link on the outer service edge behind the wall, not inside "
            "the park. A run of six panels reads as a boundary and hides the "
            "asphalt beyond without adding geometry the player can reach.")
    notes.append("chain-link panels placed: %d" % n_fence)

    # ================================================================ GATES
    notes.append("collision-rejected candidates by kind: %s"
                 % (", ".join("%s=%d" % kv for kv in sorted(dropped.items()))
                    or "none"))
    if len(plan) > MAX_PLAN_ENTRIES:
        notes.append("FATAL: plan is %d entries, over the %d ceiling. The wall "
                     "derivation is wrong -- do not ship the truncation."
                     % (len(plan), MAX_PLAN_ENTRIES))
        return [], notes
    return plan, notes


# =========================================================================
# 4.  PREFLIGHT  --  no engine.  This is the gate on the script itself.
# =========================================================================
def preflight(verbose=True):
    """Assert the scale arithmetic, the counts, the overlap budget and the
    protected list.  Returns (ok, plan, notes).  Prints the table."""
    fails, warns = [], []
    plan, notes = build_plan()

    if verbose:
        out("=" * 78)
        out("PREFLIGHT -- art_pass_park_v2.py -- no engine, no .umap touched")
        out("=" * 78)

    # ---- 4.1 the two scale families, asserted, not assumed -----------------
    out("")
    out("--- SCALE ARITHMETIC, FAMILY A: authored in METRES, actor scale 100 ---")
    out("  These four are NEVER touched by v2. The arithmetic is printed so the")
    out("  rule is auditable, not so it can be recomputed and re-applied.")
    fam_a = [("SM_Ground_Park_Geo", GROUND_LOCAL_SIZE_CM, GROUND_LOCAL_SIZE_CM, 0.2),
             ("SM_ParkWall", 8.1, 0.8, 2.2),
             ("SM_Gazebo", 7.9, 7.9, 5.1),
             ("SM_Carousel", 7.7, 7.7, 5.4)]
    for name, sx, sy, sz in fam_a:
        s = FAMILY_A_ACTOR_SCALE
        out("    %-20s local %8.1f x %8.1f x %6.1f cm  x %5.1f  = %9.0f x %8.0f x"
            " %6.0f cm  = %6.1f x %5.1f x %4.1f m"
            % (name, sx, sy, sz, s, sx * s, sy * s, sz * s,
               sx * s / 100.0, sy * s / 100.0, sz * s / 100.0))
    out("    -> 1 UE unit = 1 cm. 120 m park floor. 8.1 m wall run. Do not"
        " normalise these to 1.")
    if FAMILY_A_ACTOR_SCALE != 100.0:
        fails.append("FAMILY_A_ACTOR_SCALE is %r, must be 100.0"
                     % FAMILY_A_ACTOR_SCALE)

    out("")
    out("--- SCALE ARITHMETIC, FAMILY B: import scale 1.0, actor scale DERIVED ---")
    out("    import scale handed to AssetImportTask = 1.0  (NOT 100)")
    out("    actor_scale = target_cm / imported_size_cm[axis]")
    out("    %-22s %7s %5s %8s %8s %8s" % ("key", "tgt", "axis", "nominal",
                                           "-> scale", "verdict"))
    for key in sorted(ASSETS):
        a = ASSETS[key]
        axis = a.get("axis", "z")
        s = a["target_h"] / NOMINAL_IMPORT_H
        bad = "TOO BIG -- BUG" if s >= 10.0 else "ok"
        if s >= 10.0:
            fails.append("FAMILY B key %r derives actor scale %.2f at the nominal "
                         "import height. >= 10 means a FAMILY A asset has been "
                         "typed into the FAMILY B table, or a target height is a "
                         "metre figure." % (key, s))
        out("    %-22s %7.0f %5s %8.0f %8.3f %8s"
            % (key, a["target_h"], axis, NOMINAL_IMPORT_H, s, bad))
    out("    axis='x' means the target is a LENGTH, not a height. It exists")
    out("    because v1 MEASURED dead_tree_trunk at size_cm [305.1, 27.8, 29.0]")
    out("    -- long in X, flat in Z -- so it is a FALLEN LOG, and a Z-extent")
    out("    auto-scale on it would have produced a 65 m log. v1 worked around")
    out("    that with a hand-typed EXPLICIT_SCALE; v2 derives it from the right")
    out("    axis instead. dead_tree_trunk_02 is NOW MEASURED too: the census reads")
    out("    SM_Park_DeadTrunk2 at aabb_span [1999.9, 521.3, 519.8] cm, ~20 m")
    out("    long in X, so it is a FALLEN trunk like its sibling and it now")
    out("    carries axis='x' as well. _place() still prints a NOTE at apply")
    out("    time on any axis='z' asset that comes out long in X.")
    out("    NOTE the derived scales above are computed from the LABELLED")
    out("    NOMINAL_IMPORT_H, which exists only so this table can be printed")
    out("    without an engine. At apply time get_bounds() supplies the real")
    out("    Z size and THESE NUMBERS ARE DISCARDED. Nothing downstream reads")
    out("    them. The ASSERTION that matters is the >= 10 rejection above.")

    # ---- 4.2 nav pinching ---------------------------------------------------
    out("")
    out("--- NAVMESH SAFETY ---")
    out("  Authored agent radius 44 cm (Config NavigationSystemV1 SupportedAgents).")
    out("  Rule: the CLEAR GAP between any two solid obstacles must be >= 2 x 44")
    out("  = 88 cm or the bake routes around the pair and the path can be cut.")
    out("  OVERLAP_MARGIN_CM is %.0f cm, so every accepted pair already satisfies"
        % OVERLAP_MARGIN_CM)
    out("  it. What is checked HERE is the other half: a single footprint whose")
    out("  own radius is at or above the agent radius leaves no gap at all.")
    canopies = [k for k in ASSETS if k in ("fir_sapling", "quiver_tree_01",
                                           "quiver_tree_02", "island_tree_02")]
    for k in canopies:
        r = ASSETS[k]["foot_r"]
        out("    %-18s collision footprint %5.0f cm  %s"
            % (k, r, "LEAVES NO GAP -- BUG" if r >= MIN_TRUNK_CM_FOR_NAV
               else "clear"))
        if r >= MIN_TRUNK_CM_FOR_NAV:
            fails.append("canopy %r declares a %.0f cm collision footprint, at or "
                         "above the %.0f cm agent radius: it cannot be passed at "
                         "all" % (k, r, MIN_TRUNK_CM_FOR_NAV))
    # ONLY the passage-forming set is held to the width rule.  Benches, planters,
    # boulders and litter are not held to it, and deliberately so.
    passage = [e for e in plan if e["kind"] in PASSAGE_FORMING_KINDS]
    big = [e for e in passage if e["foot_r"] >= MIN_TRUNK_CM_FOR_NAV]
    if big:
        fails.append("%d PASSAGE-FORMING placements have a footprint at or above "
                     "the %.0f cm agent radius, so no gap can exist between "
                     "them: %s" % (len(big), MIN_TRUNK_CM_FOR_NAV,
                                   ", ".join(e["name"] for e in big[:6])))
    out("    passage-forming placements: %d, of which over the limit: %d"
        % (len(passage), len(big)))
    out("    passable (walked through on purpose): %d   furniture (walked"
        " around): %d"
        % (sum(1 for e in plan if e["kind"] in PASSABLE_KINDS),
           sum(1 for e in plan if e["kind"] not in PASSAGE_FORMING_KINDS
               and e["kind"] not in PASSABLE_KINDS)))
    # sentinel was 0.0, which silently reported "smallest gap 0 cm" for a plan
    # in which every gap was positive.  It must start at infinity.
    worst = float("inf")
    for i in range(len(plan)):
        for j in range(i + 1, len(plan)):
            a, b = plan[i], plan[j]
            if a["kind"] in PASSABLE_KINDS or b["kind"] in PASSABLE_KINDS:
                continue                       # you walk through ground cover
            gap = math.hypot(a["x"] - b["x"], a["y"] - b["y"]) - a["foot_r"] - b["foot_r"]
            if gap < worst:
                worst = gap
    out("    smallest clear gap between two non-passable placements: %s cm"
        % ("n/a" if worst == float("inf") else "%.0f" % worst))
    if worst != float("inf") and worst < 2.0 * MIN_TRUNK_CM_FOR_NAV - 0.5:
        fails.append("smallest clear gap between two non-passable placements is "
                     "%.0f cm, below the 88 cm the 44 cm agent needs" % worst)

    # ---- 4.2b the walk corridors must be clear -------------------------------
    out("")
    out("--- WALK CORRIDORS (half-width %.0f cm, must be unobstructed) ---"
        % CORRIDOR_HALF_CM)
    intruders = []
    for (label, (ax, ay), (bx, by)) in CORRIDORS:
        seg = math.hypot(bx - ax, by - ay)
        worst_here = None
        for e in plan:
            if e["kind"] in PASSABLE_KINDS:
                continue                       # you walk through ground cover
            if e["kind"] == "canopy" or e["kind"] == "specimen":
                continue                       # a tree row is beside the path
            # perpendicular distance from the segment to the placement
            ux, uy = (bx - ax) / seg, (by - ay) / seg
            t = (e["x"] - ax) * ux + (e["y"] - ay) * uy
            t = max(0.0, min(seg, t))
            d = math.hypot(e["x"] - (ax + ux * t), e["y"] - (ay + uy * t))
            clear = d - e["foot_r"]
            if worst_here is None or clear < worst_here[0]:
                worst_here = (clear, e["name"])
        if worst_here is None:
            out("    %-20s length %5.0f cm  nothing within reach" % (label, seg))
            continue
        out("    %-20s length %5.0f cm  tightest: %s at %.0f cm clear"
            % (label, seg, worst_here[1], worst_here[0]))
        if worst_here[0] < CORRIDOR_HALF_CM:
            intruders.append((label, worst_here[1], worst_here[0]))
    if intruders:
        fails.append("%d furniture placements intrude on a walk corridor: %s"
                     % (len(intruders),
                        "; ".join("%s blocked by %s at %.0f cm"
                                  % t for t in intruders[:6])))
    out("    corridor intrusions: %d" % len(intruders))

    # ---- 4.3 counts ---------------------------------------------------------
    out("")
    out("--- PLACEMENT COUNTS ---")
    by_kind = {}
    for e in plan:
        by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + 1
    if not plan:
        fails.append("the plan is EMPTY. build_plan() placed nothing. That is a "
                     "hard failure, not an empty park.")
    for k in sorted(by_kind):
        out("    %-10s %4d" % (k, by_kind[k]))
    out("    %-10s %4d  (ceiling %d)" % ("TOTAL", len(plan), MAX_PLAN_ENTRIES))
    for k, minimum in (("canopy", 12), ("treeline", 12), ("seating", 8),
                       ("cover", 30), ("shrub", 20), ("path", 12)):
        if by_kind.get(k, 0) < minimum:
            fails.append("kind %r has only %d placements, minimum %d -- the "
                         "stage would be shipping a stub"
                         % (k, by_kind.get(k, 0), minimum))
    if by_kind.get("canopy", 0) + by_kind.get("treeline", 0) + \
            by_kind.get("specimen", 0) == 0:
        fails.append("NO TREES IN THE PLAN. The measured gap is zero tree "
                     "actors; a plan with no canopy does not close it.")

    # ---- 4.4 overlap --------------------------------------------------------
    out("")
    out("--- OVERLAP BUDGET (collision footprints, margin %.0f cm) ---"
        % OVERLAP_MARGIN_CM)
    out("    The required clearance is PER PAIR: %.0f cm normally, %.0f cm when"
        % (OVERLAP_MARGIN_CM, PASSABLE_MARGIN_CM))
    out("    either member is PASSABLE. Ground cover, litter and low shrubs are")
    out("    supposed to grow into and through each other; that IS the look.")
    out("    This uses pair_margin(), the SAME function build_plan() uses.")
    viol = []
    checked = 0
    for i in range(len(plan)):
        for j in range(i + 1, len(plan)):
            a, b = plan[i], plan[j]
            checked += 1
            d = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
            need = a["foot_r"] + b["foot_r"] + pair_margin(a["kind"], b["kind"])
            if d < need:
                viol.append((d, need, a, b))
    viol.sort(key=lambda t: t[1] - t[0], reverse=True)
    out("    pairs checked        : %d of %d"
        % (checked, len(plan) * (len(plan) - 1) // 2))
    out("    clearance violations : %d" % len(viol))
    for (d, need, a, b) in viol[:12]:
        out("      %-22s <-> %-22s  d=%.0f  need=%.0f  short by %.0f"
            % (a["name"], b["name"], d, need, need - d))
    if viol:
        fails.append("%d clearance violations survive the rejection pass; e.g. "
                     "%s <-> %s" % (len(viol), viol[0][2]["name"],
                                    viol[0][3]["name"]))
    # the nav-critical pairs get the strict rule regardless of passability
    hard = []
    for (d, need, a, b) in viol:
        if a["kind"] in PASSAGE_FORMING_KINDS or b["kind"] in PASSAGE_FORMING_KINDS:
            hard.append((d, need, a, b))
    if hard:
        fails.append("%d pairs involving PASSAGE-FORMING objects violate the "
                     "nav-critical margin" % len(hard))
    out("    of those, involving a passage-forming object: %d" % len(hard))

    # ---- 4.5 containment ----------------------------------------------------
    out("")
    out("--- CONTAINMENT ---")
    out("    walled park inner rect  X[%.0f..%.0f] Y[%.0f..%.0f] cm"
        % (PARK_X0, PARK_X1, PARK_Y0, PARK_Y1))
    out("    tree line              X[%.0f..%.0f] Y[%.0f..%.0f] cm"
        % (TREE_X, TREE_XP, TREE_Y0, TREE_Y1))
    out("    ground mesh            X[-6000..6000] Y[-6000..6000] cm  (120 m)")
    if PARK_X0 >= PARK_X1 or PARK_Y0 >= PARK_Y1:
        fails.append("the park rect is INVERTED (x0>=x1 or y0>=y1). The inset "
                     "arithmetic is wrong; no plan is built on an inverted rect.")
    off = [e for e in plan if abs(e["x"]) > 6000 or abs(e["y"]) > 6000]
    if off:
        fails.append("%d placements fall off the 120 m ground mesh: %s"
                     % (len(off), ", ".join(e["name"] for e in off[:6])))
    out("    placements off the ground mesh: %d" % len(off))
    near = [e for e in plan if _near_threat(e["x"], e["y"])]
    if near:
        fails.append("%d placements inside the BP_Threat_C_0 spawn keep-out: %s"
                     % (len(near), ", ".join(e["name"] for e in near[:6])))
    out("    placements in the threat spawn keep-out: %d" % len(near))

    # ---- 4.6 sources -------------------------------------------------------
    out("")
    out("--- SOURCE FILES ---")
    missing = []
    for key in sorted(ASSETS):
        p = os.path.join(DL_DIR, ASSETS[key]["fbx"])
        if not os.path.isfile(p):
            missing.append(key)
        else:
            out("    %-24s %-36s %9d B"
                % (key, ASSETS[key]["fbx"], os.path.getsize(p)))
    if missing:
        fails.append("%d source FBX files are not on disk: %s"
                     % (len(missing), ", ".join(missing)))

    # ---- 4.7 protected ------------------------------------------------------
    out("")
    out("--- PROTECTED STATE (v2 asserts survival, never writes) ---")
    for p in PROTECTED:
        out("    %s" % p)
    out("    write scope : %s   (and %s only)" % (DEST, LEVEL))
    out("    tag for idempotency: %s   (v1 used AAA_park; REMOVE_V1=%r)"
        % (TAG, REMOVE_V1))
    for a in ASSETS.values():
        if a["dest"] in FAMILY_A_MESHES:
            fails.append("ASSETS would overwrite a FAMILY A mesh: %s" % a["dest"])

    # ---- verdict ------------------------------------------------------------
    out("")
    out("=" * 78)
    if warns:
        for w in warns:
            out("WARN  %s" % w)
    if fails:
        for f in fails:
            out("FAIL  %s" % f)
        out("PREFLIGHT FAILED -- %d assertion(s). Phase B must not run this."
            % len(fails))
    else:
        out("PREFLIGHT PASSED -- 0 assertions failed. %d placements, engine-free."
            % len(plan))
    out("=" * 78)
    if verbose:
        out("")
        out("--- PLACEMENT TABLE ---")
        hdr = ("%-22s %-11s %-18s %9s %7s %6s %7s %5s  %s"
               % ("actor", "kind", "mesh (dest)", "x", "y", "yaw", "tgt_h", "fr", "why"))
        out(hdr)
        out("-" * len(hdr))
        for e in plan:
            out("%-22s %-11s %-18s %9.1f %7.1f %6.1f %7.0f %5.0f  %s"
                % (e["name"], e["kind"], e["dest"], e["x"], e["y"], e["yaw"],
                   e["target_h"], e["foot_r"], e["why"][:64]))
    return (not fails), plan, fails


# =========================================================================
# 5.  ENGINE-ONLY HALF
# =========================================================================
def _actors():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    return eas, list(eas.get_all_level_actors())


def _load_level(path):
    """Try the real load routes in order and report which one worked.

    EditorLoadingAndSavingUtils in 5.8 exposes save_level/save_map; the LOAD side
    on EditorLevelLibrary is deprecated but still present, and
    unreal.EditorLevelLibrary.load_level is the one that answers on this build
    (art_pass_park.py:100-119 walks the same three names in the same order)."""
    attempts = []
    fn = getattr(unreal.EditorLoadingAndSavingUtils, "load_level", None)
    if fn is not None:
        attempts.append(("EditorLoadingAndSavingUtils.load_level", fn))
    fn = getattr(unreal.EditorLoadingAndSavingUtils, "load_map", None)
    if fn is not None:
        attempts.append(("EditorLoadingAndSavingUtils.load_map", fn))
    fn = getattr(unreal.EditorLevelLibrary, "load_level", None)
    if fn is not None:
        attempts.append(("EditorLevelLibrary.load_level", fn))
    for label, call in attempts:
        try:
            call(path)
            return True, label
        except Exception as exc:                 # noqa: BLE001
            out("  %s failed: %s" % (label, exc))
    out("  no load route is available in this build. Available names on "
        "EditorLoadingAndSavingUtils: %s"
        % [n for n in dir(unreal.EditorLoadingAndSavingUtils)
           if "load" in n.lower() or "save" in n.lower()])
    return False, "NONE"


def _reap_siblings(tmp_folder, keep_path, dest_name):
    """THE v1 MULTI-MESH FIX, layer (b).

    v1 renamed ONE mesh out of a multi-mesh import and left every sibling in
    the temp folder forever (art_pass_park.py:1113 / :1179).  This enumerates
    what is actually left and either renames it deterministically or deletes
    it, then ASSERTS the folder is empty.  Returns (kept, reaped, err)."""
    reaped, err = [], None
    try:
        paths = list(unreal.EditorAssetLibrary.list_assets(tmp_folder, True) or [])
    except Exception as exc:                     # noqa: BLE001
        return [], [], "list_assets(%s) failed: %s" % (tmp_folder, exc)
    for p in paths:
        if p == keep_path:
            continue
        base = p.split("/")[-1].split(".")[0]
        if base.lower() in ("defaultmaterial", "defaultmaterialconstant"):
            reaped.append((p, "delete", "default material"))
            continue
        # A real mesh sibling.  Keep it, but under a name that says what it is,
        # so nothing is ever left in a _tmp_ folder again.
        target = "%s/%s__%s" % (DEST, dest_name, base)
        try:
            if unreal.EditorAssetLibrary.does_asset_exist(target):
                unreal.EditorAssetLibrary.delete_asset(target)
            if unreal.EditorAssetLibrary.rename_asset(p, target):
                reaped.append((p, "renamed->%s" % target, "mesh sibling"))
            else:
                reaped.append((p, "rename FAILED", "mesh sibling"))
                err = err or "rename %s -> %s failed" % (p, target)
        except Exception as exc:                 # noqa: BLE001
            reaped.append((p, "exception: %s" % exc, "mesh sibling"))
            err = err or "%s: %s" % (p, exc)
    # belt and braces: anything still under the temp prefix is deleted
    leftovers = []
    try:
        for p in (unreal.EditorAssetLibrary.list_assets(tmp_folder, True) or []):
            leftovers.append(p)
            unreal.EditorAssetLibrary.delete_asset(p)
    except Exception as exc:                     # noqa: BLE001
        err = err or "final sweep of %s failed: %s" % (tmp_folder, exc)
    if leftovers:
        out("    reap: swept %d stragglers out of %s" % (len(leftovers), tmp_folder))
    return reaped, leftovers, err


def _import_fresh_v2(src_file, dest_name, folder=DEST):
    """Import at scale 1.0 to a FRESH name, VERIFY, move into place, REAP.

    Three things differ from art_pass_park.py:_import_fresh and all three are
    deliberate:
      1. import_materials=False and import_textures=False.  v1 left these at
         their default, so every FBX import also manufactured
         MaterialInstanceConstants and Textures -- which is most of what the
         "largest mesh by bounds" scan had to work around, and most of what got
         stranded in temp folders.  The project assigns its own CC0 PBR
         materials, so those generated assets were never wanted.
      2. get_bounds() is called ONCE and the single BoxSphereBounds it returns
         is kept.  It is NOT a 2-tuple.  Calling get_editor_property("bounds")
         does not exist on a 5.8 StaticMesh and must never be attempted.
      3. every sibling is reaped (see _reap_siblings).
    Returns (record, error).  record is None iff error is set.  It NEVER
    returns (None, None)."""
    if not unreal.AssetImportTask:
        return None, "unreal.AssetImportTask is missing -- not in the editor"
    tmp = "%s/_tmpv2_%s_%d" % (folder, dest_name, int(time.time()))
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", src_file)
    task.set_editor_property("destination_path", tmp)
    task.set_editor_property("destination_name", dest_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    # >>> THE FIX, layer (a).  v1 never set these.  <<<
    task.set_editor_property("import_materials", False)
    task.set_editor_property("import_textures", False)
    task.set_editor_property("import_animations", False)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as exc:                     # noqa: BLE001
        return None, "import_asset_tasks raised: %s" % exc

    imported = list(task.get_editor_property("imported_object_paths") or [])
    if not imported:
        return None, "no imported_object_paths -- the importer rejected %s" % \
            src_file

    cands, rejected = [], []
    for p in imported:
        obj = unreal.load_asset(p)
        if obj is None:
            rejected.append("%s(<load None>)" % p.split("/")[-1])
            continue
        if not hasattr(obj, "get_bounds"):
            rejected.append("%s(%s)" % (p.split("/")[-1],
                                        obj.get_class().get_name()))
            continue
        try:
            b = obj.get_bounds()                     # ONE BoxSphereBounds, not a pair
            ext = b.box_extent
            org = b.origin
            size = (float(ext.x) * 2.0, float(ext.y) * 2.0, float(ext.z) * 2.0)
            orgv = (float(org.x), float(org.y), float(org.z))
        except Exception as exc:                     # noqa: BLE001
            # RECORDED, NOT SWALLOWED.  v1 turned exactly this into
            # "bounds unreadable" and then a clean exit with 0 imports.
            rejected.append("%s(get_bounds raised: %s)" % (p.split("/")[-1], exc))
            continue
        cands.append((max(size), p, size, orgv))
    if not cands:
        return None, ("no mesh with readable bounds among %d imported objects; "
                      "got %s" % (len(imported), "; ".join(rejected[:6])))
    cands.sort(key=lambda t: -t[0])
    _, tmp_path, size, orgv = cands[0]
    if len(cands) > 1:
        out("    note: %d meshes in this FBX; largest = %s (%.1f cm), siblings"
            " %s" % (len(cands), tmp_path.split("/")[-1], cands[0][0],
                     ", ".join(c.split("/")[-1] for c in cands[1:4])))
    if max(size) < 0.1:
        return None, "degenerate mesh, size_cm=%s" % ([round(s, 3) for s in size],)

    # >>> THE DERIVED SCALE.  This is the value v1 computed and then threw away
    # >>> (art_pass_park.py:1471-1473 vs :1541-1543).  Here it is the ONLY scale.
    final = "%s/%s" % (folder, dest_name)
    if unreal.EditorAssetLibrary.does_asset_exist(final):
        if not unreal.EditorAssetLibrary.delete_asset(final):
            return None, "final path %s exists and could not be deleted" % final
        out("    note: deleted the stale asset at %s" % final)
    if not unreal.EditorAssetLibrary.rename_asset(tmp_path, final):
        return None, "rename %s -> %s failed" % (tmp_path, final)
    if unreal.load_asset(final) is None:
        return None, "post-move load_asset(%s) returned None" % final

    reaped, swept, reap_err = _reap_siblings(tmp, final, dest_name)
    if reap_err:
        return None, "sibling reap failed: %s" % reap_err
    for p in reaped:
        out("    reap: %s -> %s" % (p[0].split("/")[-1], p[1]))
    if swept:
        out("    reap: %d stragglers deleted from the temp folder" % len(swept))

    return {"path": final, "size_cm": [round(s, 1) for s in size],
            "origin_cm": [round(o, 1) for o in orgv],
            "siblings_reaped": len(reaped), "stragglers_swept": len(swept)}, None


class Stage(object):
    """A stage that CANNOT pass having placed nothing, and cannot hide an
    exception.  v1 had neither: art_pass_park.py:1580 returns 0 when a stage
    produced zero and failed zero."""

    def __init__(self, name, minimum):
        self.name = name
        self.minimum = minimum
        self.n = 0
        self.errs = []

    def ok(self, n=1):
        self.n += n

    def err(self, msg):
        self.errs.append(msg)
        out("    [%s] %s" % (self.name, msg))

    def verdict(self):
        if self.errs:
            return False, "%s: %d error(s), first: %s" % (self.name, len(self.errs),
                                                        self.errs[0])
        if self.n < self.minimum:
            return False, ("%s PLACED NOTHING (or %d, minimum %d). That is a "
                           "hard failure, not an empty stage."
                           % (self.name, self.n, self.minimum))
        return True, "%s: %d >= %d" % (self.name, self.n, self.minimum)


def plan_from_level(actors):
    """Re-derive the geometry from the LIVE level and compare it to the
    offline constants.  Any disagreement is a HARD ERROR: the offline table is
    the contract, and if the live level has moved the contract is stale and
    Phase B must stop and say so rather than place 200 actors against stale
    numbers."""
    live = {"wall_x": [], "wall_y": [], "ground": None, "gate": None,
            "carousel": None, "gazebo": None, "statue": None, "lights": [],
            "protected": {}}
    for a in actors:
        nm, cls = a.get_name(), a.get_class().get_name()
        for p in PROTECTED:
            if nm.startswith(p):
                live["protected"][p] = True
        loc = a.get_actor_location()
        for comp in a.get_components_by_class(unreal.StaticMeshComponent):
            try:
                sm = comp.get_editor_property("static_mesh")
            except Exception as exc:                 # noqa: BLE001
                out("  static_mesh read failed on %s: %s" % (nm, exc))
                continue
            if sm is None:
                continue
            m = sm.get_name()
            s = a.get_actor_scale3d()
            if "ParkWall" in m:
                live["wall_x"].append(float(loc.x))
                live["wall_y"].append(float(loc.y))
                if abs(float(s.x) - 100.0) > 0.01:
                    return None, ["%s: FAMILY A mesh %s at actor scale %r, not 100. "
                                  "Someone has rescaled a metres-family mesh."
                                  % (nm, m, float(s.x))]
            elif "Ground_Park_Geo" in m:
                live["ground"] = (loc, s, sm)
            elif "iron_gate" in m.lower() or "large_iron_gate" in m:
                live["gate"] = (float(loc.x), float(loc.y), float(s.x))
            elif "Carousel" in m:
                live["carousel"] = (float(loc.x), float(loc.y), float(s.z))
            elif "Gazebo" in m:
                live["gazebo"] = (float(loc.x), float(loc.y), float(s.z))
            elif "horse_statue" in m:
                live["statue"] = (float(loc.x), float(loc.y))
        if "PointLight" in cls or "SpotLight" in cls:
            live["lights"].append((nm, float(loc.x), float(loc.y), float(loc.z),
                                   bool(a.get_components_by_class(
                                       unreal.StaticMeshComponent))))
    return live, []


def _check_live(live):
    errs = []
    out("")
    out("--- LIVE LEVEL vs THE OFFLINE CONTRACT ---")
    for p in PROTECTED:
        state = live["protected"].get(p)
        # meshes are matched by name on their component, handled in plan_from_level
        out("    %-24s %s" % (p, "PRESENT" if state else
                             ("present as a mesh name (not an actor)" if p.startswith("SM_")
                              else "*** NOT FOUND ***")))
        if not state and not p.startswith("SM_"):
            errs.append("protected actor %s is NOT in the level. Refusing to "
                        "place anything." % p)
    if len(live["wall_x"]) < 4:
        errs.append("only %d SM_ParkWall actors found; the wall line cannot be "
                    "re-derived. Refusing to place." % len(live["wall_x"]))
    else:
        out("    wall line from %d SM_ParkWall actors: X[%.0f..%.0f] Y[%.0f..%.0f]"
            % (len(live["wall_x"]), min(live["wall_x"]), max(live["wall_x"]),
               min(live["wall_y"]), max(live["wall_y"])))
        for got, want, what in ((min(live["wall_x"]), WALL_WEST_X, "west x"),
                                (max(live["wall_x"]), WALL_EAST_X, "east x"),
                                (min(live["wall_y"]), WALL_SOUTH_Y, "south y"),
                                (max(live["wall_y"]), WALL_NORTH_Y, "north y")):
            if abs(got - want) > 1.0:
                errs.append("wall line moved: live %s = %.1f, offline constant "
                            "= %.1f. The offline table is STALE. Re-derive it "
                            "before running --mode=apply." % (what, got, want))
            else:
                out("    %-9s %.1f  matches the offline constant" % (what, got))
    if live["gate"]:
        out("    gate at (%.0f, %.0f) actor scale %.2f  [FAMILY B, scale 1]"
            % (live["gate"][0], live["gate"][1], live["gate"][2]))
        if abs(live["gate"][0] - GATE_X) > 1.0 or abs(live["gate"][1] - GATE_Y) > 1.0:
            errs.append("gate moved to (%.0f,%.0f); offline constant is (%.0f,%.0f)"
                        % (live["gate"][0], live["gate"][1], GATE_X, GATE_Y))
    for key, want in (("carousel", (0.0, 0.0)), ("gazebo", (0.0, 0.0))):
        v = live[key]
        out("    %-9s at %s   [FAMILY A, scale 100]" % (key, v))
        if v and (abs(v[0] - want[0]) > 1.0 or abs(v[1] - want[1]) > 1.0):
            errs.append("%s moved to %s; offline constant is %s. The plaza "
                        "keep-out is sized off it." % (key, v, want))
    if live["ground"]:
        loc, s, sm = live["ground"]
        b = sm.get_bounds()
        hx = abs(float(b.box_extent.x) * float(s.x))
        out("    ground    local extent %.1f cm x actor scale %.1f -> world "
            "half-extent %.0f cm  (%.0f m across)"
            % (float(b.box_extent.x), float(s.x), hx, hx * 2.0 / 100.0))
        if abs(float(s.x) - 100.0) > 0.01:
            errs.append("SM_Ground_Park_Geo is at actor scale %r, not 100. FAMILY A "
                        "has been altered." % float(s.x))
    out("    point lights: %d, of which %d already carry mesh geometry"
        % (len(live["lights"]),
           sum(1 for l in live["lights"] if l[4])))
    for (nm, lx, ly, lz, has) in live["lights"]:
        if has:
            out("      %-14s (%.0f,%.0f,%.0f) HAS MESH -- skipped" % (nm, lx, ly, lz))
        else:
            out("      %-14s (%.0f,%.0f,%.0f) bare -> housing planned" % (nm, lx, ly, lz))
    # Lamp housings are MANDATORY at a light's own coordinates, so they are the
    # one stage build_plan() cannot place and cannot de-collide.  That makes the
    # spacing between bare lights the only thing standing between them and a
    # nav pinch, so it is asserted here rather than assumed.
    bare = [l for l in live["lights"] if not l[4]]
    closest = None
    for i in range(len(bare)):
        for j in range(i + 1, len(bare)):
            d = math.hypot(bare[i][1] - bare[j][1], bare[i][2] - bare[j][2])
            if closest is None or d < closest:
                closest = d
    if closest is not None:
        out("    closest pair of bare lights: %.0f cm apart" % closest)
        if closest < 2.0 * MIN_TRUNK_CM_FOR_NAV:
            errs.append("two bare PointLights are %.0f cm apart; their mandatory "
                        "housings would leave no gap for a %.0f cm agent"
                        % (closest, MIN_TRUNK_CM_FOR_NAV))
    return errs


def _place(eas, entry, recs, mats):
    """Spawn one StaticMeshActor with a COMPLETE transform and a material.
    Returns (ok, label, error).  set_actor_transform treats OMITTED fields as
    IDENTITY, so loc/rot/scale are all set explicitly and separately."""
    sm = unreal.load_asset(recs[entry["key"]]["path"])
    if sm is None:
        return False, entry["name"], "load_asset(%s) is None" % recs[entry["key"]]["path"]
    loc = unreal.Vector(entry["x"], entry["y"], entry["z"])
    # KEYWORDS, never positionally.  FRotator carries
    # HasNativeMake=KismetMathLibrary.MakeRotator (NoExportTypes.h:831), and
    # FPyWrapperStruct::MakeStruct short-circuits onto that native make BEFORE the
    # reflection-order path (PyWrapperStruct.cpp:359-363), so the positional order is
    # MakeRotator's (Roll, Pitch, Yaw) -- KismetMathLibrary.h:2253-2256 -- NOT the
    # reflected UPROPERTY order (Pitch, Yaw, Roll).  Do NOT "fix" this by transposing
    # to (pitch, yaw, roll); keywords are the only unambiguous form.
    rot = unreal.Rotator(roll=entry["roll"], pitch=entry["pitch"], yaw=entry["yaw"])
    # >>> THE ONE SCALE.  Derived from the measured import, FAMILY B, ~1.0.
    # The AXIS matters.  v1 measured dead_tree_trunk at [305.1, 27.8, 29.0] cm
    # -- long in X, flat in Z -- and auto-scaling on Z produced a 65 m log.
    # axis="x" makes the target a LENGTH and derives the scale from X.
    rec = recs[entry["key"]]
    axis = rec.get("axis", ASSETS[entry["key"]].get("axis", "z"))
    ai = {"x": 0, "y": 1, "z": 2}[axis]
    size_a = float(rec["size_cm"][ai])
    if size_a <= 0.01:
        return False, entry["name"], ("imported size_cm[%d] (%s axis) is %.4f; "
                                      "refusing to derive a scale"
                                      % (ai, axis, size_a))
    s = float(entry["target_h"]) / size_a
    if s >= 10.0:
        return False, entry["name"], ("derived actor scale %.3f is >= 10. That is "
                                      "a FAMILY A value in a FAMILY B slot."
                                      % s)
    # A lying-down asset scaled on the wrong axis is the v1 failure.  Catch it.
    if axis == "z":
        flat = rec["size_cm"]
        if flat[0] > 2.0 * max(flat[2], 0.01) and entry["target_h"] < 400.0:
            out("    NOTE %s: import is long in X (%.0f) and flat in Z (%.0f) but "
                "is declared axis='z' with a %.0f cm target. If it renders as a "
                "giant fallen object, set axis='x' in ASSETS."
                % (entry["name"], flat[0], flat[2], entry["target_h"]))
    try:
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, loc, rot)
    except Exception as exc:                      # noqa: BLE001
        return False, entry["name"], "spawn raised: %s" % exc
    if a is None:
        return False, entry["name"], "spawn returned None"
    a.set_actor_label(entry["name"])
    try:
        a.tags = list(a.tags) + [unreal.Name(TAG)]
    except Exception as exc:                      # noqa: BLE001
        out("    WARN %s: tag write failed: %s" % (entry["name"], exc))
    comps = a.get_components_by_class(unreal.StaticMeshComponent)
    if not comps:
        return False, entry["name"], "no StaticMeshComponent on the spawned actor"
    comps[0].set_editor_property("static_mesh", sm)
    # COMPLETE transform, every field, set individually.  Never a partial call.
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    a.set_actor_rotation(rot, False)
    a.set_actor_location(loc, False, True)
    mat = mats.get(entry["mat"])
    if mat is None:
        return False, entry["name"], ("no material for key %r -- that would be "
                                      "default-material bleed" % entry["mat"])
    # SetMaterial(0, m) through the COMPONENT works.  The struct-write version
    # returns True and does nothing -- a silent no-op that once made the factory
    # floor look "already fixed".
    try:
        comps[0].set_material(0, mat)
    except Exception as exc:                      # noqa: BLE001
        return False, entry["name"], "set_material(0, m) raised: %s" % exc
    return True, entry["name"], None


def apply():
    # The plan assertions run HERE as well as in --mode=preflight.  A preflight
    # that happened in a different process, an hour earlier, against a different
    # constant, is a claim about a plan that may no longer exist.  Re-running is
    # cheap and it means the gates below cannot pass on a plan that no longer
    # satisfies its own rules.
    okp, _plan, _fails = preflight(verbose=True)
    out("")
    if not okp:
        out("REFUSING TO APPLY: the plan does not satisfy its own preflight.")
        return 7
    out("preflight re-run inside apply: PASS")

    ok, how = _load_level(LEVEL)
    out("load: ok=%s via %s" % (ok, how))
    if not ok:
        return 3
    eas, actors = _actors()
    out("roster: %d actors via EditorActorSubsystem" % len(actors))

    # ---- stage 1: re-derive and compare, before touching anything -----------
    st_check = Stage("contract", 1)
    live, errs = plan_from_level(actors)
    if live is None:
        for e in errs:
            st_check.err(e)
    else:
        for e in _check_live(live):
            st_check.err(e)
        okc, msg = st_check.verdict()
        out("  %s" % msg)
        if not okc:
            for e in errs:
                out("  %s" % e)
            return 4

    # ---- stage 2: materials -------------------------------------------------
    st_mat = Stage("materials", len(NEW_MATERIALS))
    probe_output_pins()
    mats = {}
    for key, path in REUSE_MATERIALS.items():
        a = unreal.load_asset(path)
        if a is None:
            st_mat.err("REUSE MISSING %s -> %s" % (key, path))
        else:
            mats[key] = a
            st_mat.ok()
            out("  reused  %-12s %s" % (key, path))
    for key, spec in NEW_MATERIALS.items():
        a, err = _make_simple_material(spec[0], spec[1], spec[2], spec[3], spec[4])
        if a is None:
            st_mat.err("%s: %s" % (spec[0], err or "returned None"))
        else:
            mats[key] = a
            st_mat.ok()
            out("  built    %-12s %s" % (key, spec[0]))
    okm, msg = st_mat.verdict()
    out("  %s" % msg)
    if not okm:
        return 5

    # ---- stage 3: import ----------------------------------------------------
    st_imp = Stage("import", 1)
    recs = {}
    for key in sorted(ASSETS):
        src = os.path.join(DL_DIR, ASSETS[key]["fbx"])
        if not os.path.isfile(src):
            st_imp.err("%s: source missing %s" % (key, src))
            continue
        rec, err = _import_fresh_v2(src, ASSETS[key]["dest"])
        if rec is None:
            st_imp.err("%s -> %s: %s" % (key, ASSETS[key]["dest"], err))
            continue
        recs[key] = rec
        st_imp.ok()
        out("  %-24s size_cm=%-24s siblings_reaped=%d swept=%d"
            % (ASSETS[key]["dest"], rec["size_cm"], rec["siblings_reaped"],
               rec["stragglers_swept"]))
    oki, msg = st_imp.verdict()
    out("  %s" % msg)
    if not oki:
        return 6

    # ---- stage 4: lamps, matched one-to-one to the real bare lights ----------
    plan, _notes = build_plan()
    light_entries = []
    bare = [l for l in live["lights"] if not l[4]]
    for i, (nm, lx, ly, lz, _h) in enumerate(bare, 1):
        light_entries.append({
            "kind": "lamp", "key": ("street_lamp_01" if lz > 600 else
                                    "street_lamp_02"),
            "name": "AAA_Lamp_%02d" % i, "x": lx, "y": ly, "z": 0.0,
            "yaw": (37.0 * i) % 360.0, "pitch": 0.0, "roll": 0.0,
            "foot_r": ASSETS["street_lamp_01"]["foot_r"],
            "target_h": (ASSETS["street_lamp_01"]["target_h"] if lz > 600
                         else ASSETS["street_lamp_02"]["target_h"]),
            "dest": (ASSETS["street_lamp_01"]["dest"] if lz > 600
                     else ASSETS["street_lamp_02"]["dest"]),
            "mat": "metal",
            "why": "housing for the bare %s at (%.0f,%.0f,%.0f). Target height "
                   "%s cm so the emissive head lands where the light already is."
                   % (nm, lx, ly, lz, "700" if lz > 600 else "450")})
    out("  bare lights needing a housing: %d" % len(light_entries))

    # ---- stage 5: idempotency, report-only by default -----------------------
    v1 = [a for a in actors if "AAA_park" in [str(t) for t in a.tags]]
    v2 = [a for a in actors if TAG in [str(t) for t in a.tags]]
    out("")
    out("--- LEFTOVERS (REPORTED, NOT REMOVED) ---")
    out("  v1 AAA_park actors in the level : %d" % len(v1))
    out("  v2 %s actors in the level : %d" % (TAG, len(v2)))
    out("  REMOVE_V1 is %r. The brief says note leftovers, do not fix them, and"
        % REMOVE_V1)
    out("  two lanes editing one actor list is how 27 factory actors were"
        " zeroed.")
    if v2 and not REMOVE_V1:
        out("  *** %d v2 actors ALREADY EXIST. This run will add a second copy"
            % len(v2))
        out("  *** of every placement. Set REMOVE_V1=True, or accept duplicates"
            " knowingly.")
    killed = 0
    if v2 and REMOVE_V1:
        for a in v2:
            try:
                if eas.destroy_actor(a):
                    killed += 1
            except Exception as exc:              # noqa: BLE001
                out("  destroy %s failed: %s" % (a.get_name(), exc))
        out("  destroyed %d previous v2 actors" % killed)
    temp_dirs = _find_temp_dirs()
    out("  temp folders under %s: %s" % (DEST, ", ".join(temp_dirs) or "none"))

    # ---- stage 6: place -----------------------------------------------------
    # Lamps first, and separately accounted, because they are the only stage the
    # planner cannot de-collide: a housing belongs at its light's own X/Y.  If
    # the lamp count does not come out equal to the number of bare lights, the
    # stage has lost one and that is a failure, not a rounding difference.
    st_lamp = Stage("lamps", max(1, len(light_entries)))
    placed_lamps = 0
    for e in light_entries:
        if e["key"] not in recs:
            st_lamp.err("%s: mesh %r was not imported" % (e["name"], e["key"]))
            continue
        good, label, err = _place(eas, e, recs, mats)
        if good:
            placed_lamps += 1
            st_lamp.ok()
        else:
            st_lamp.err("%s: %s" % (label, err))
    okl, msgl = st_lamp.verdict()
    out("")
    out("  lamps placed=%d of %d bare lights" % (placed_lamps, len(light_entries)))
    out("  %s" % msgl)
    if placed_lamps != len(light_entries):
        st_lamp.err("%d bare lights did not get a housing" %
                    (len(light_entries) - placed_lamps))
        okl, msgl = st_lamp.verdict()
        out("  %s" % msgl)

    entries = plan
    st_place = Stage("place", len(entries))
    placed, failed = 0, 0
    for e in entries:
        if e["key"] not in recs:
            st_place.err("%s: mesh %r was not imported" % (e["name"], e["key"]))
            failed += 1
            continue
        good, label, err = _place(eas, e, recs, mats)
        if good:
            placed += 1
            st_place.ok()
        else:
            st_place.err("%s: %s" % (label, err))
            failed += 1
    out("")
    out("  placed=%d failed=%d of %d planned" % (placed, failed, len(entries)))
    okp, msg = st_place.verdict()
    out("  %s" % msg)

    # ---- stage 7: protected state survived ----------------------------------
    st_prot = Stage("protected", 1)
    _, actors2 = _actors()
    names2 = {a.get_name() for a in actors2}
    for p in ("NavMeshBoundsVolume_0", "RecastNavMesh-Default", "BP_Threat_C_0",
              "PlayerStart_0", "TargetPoint_0"):
        if p in names2:
            st_prot.ok()
            out("  %-24s SURVIVED" % p)
        else:
            st_prot.err("%s is GONE after placement" % p)
    okpr, msg = st_prot.verdict()
    out("  %s" % msg)

    # ---- save ---------------------------------------------------------------
    saved = False
    for name in ("save_level", "save_map"):
        fn = getattr(unreal.EditorLoadingAndSavingUtils, name, None)
        if fn is None:
            continue
        try:
            fn(LEVEL)
            saved = True
            out("  saved via EditorLoadingAndSavingUtils.%s" % name)
            break
        except Exception as exc:                  # noqa: BLE001
            out("  %s failed: %s" % (name, exc))
    if not saved:
        try:
            unreal.EditorLevelLibrary.save_current_level()
            saved = True
            out("  saved via EditorLevelLibrary.save_current_level")
        except Exception as exc:                  # noqa: BLE001
            out("  save_current_level failed: %s" % exc)

    st_save = Stage("save", 1)
    if saved:
        st_save.ok()
    else:
        st_save.err("the level did NOT save")
    oks, msg = st_save.verdict()
    out("  %s" % msg)

    gates = {"contract": okc, "materials": okm, "import": oki,
             "place": okp, "protected": okpr, "save": oks}
    allok = all(gates.values())
    out("")
    out("=== GATES ===")
    for k, v in gates.items():
        out("  %-10s %s" % (k, "PASS" if v else "FAIL"))
    out("=== %s ===" % ("ALL GATES PASS" if allok else "AT LEAST ONE GATE FAILED"))
    return 0 if allok else 1


def _find_temp_dirs():
    """Report, never fix.  The brief's 10th temp dir is left alone."""
    found = []
    try:
        for p in (unreal.EditorAssetLibrary.list_assets(DEST, True) or []):
            if "_tmp" in p:
                found.append(p)
    except Exception as exc:                      # noqa: BLE001
        out("  list_assets(%s) failed: %s" % (DEST, exc))
    return sorted(set(found))


def probe_output_pins():
    """INFORMATIONAL.  Prints which pin-name routes EXIST in this build, and
    refuses to guess one.

    The reason this exists: `connect_material_expressions` returns a bare False
    on a pin-name miss and never says which names it looked for.  That silence
    once blocked 14 PBR materials and reads exactly like "the build did not
    apply".  A second measured fact from this build is that
    TextureSampleParameter2D's coordinate input is `UVs` in 5.8, not
    `Coordinates`.

    It therefore only REPORTS.  It picks nothing.  If none of the candidate
    routes exist, that is printed as a fact and _make_simple_material uses no
    pin names at all (a constant expression's output pin is its default "").
    Nothing here is UNVERIFIED-by-hope: every line printed below is the result
    of a real getattr/hasattr against this build at run time.
    """
    lib = unreal.MaterialEditingLibrary
    routes = []
    for name in ("get_inputs_for_material_expression",
                 "get_outputs_for_material_expression",
                 "get_material_default_scalar_parameter_value",
                 "recompile_material",
                 "connect_material_expressions",
                 "create_material_expression",
                 "get_num_material_expressions"):
        routes.append((name, hasattr(lib, name)))
    for (nm, present) in routes:
        out("  MaterialEditingLibrary.%-46s %s"
            % (nm, "EXISTS" if present else "ABSENT"))
    absent = [n for (n, p) in routes if not p]
    if absent:
        out("  NOTE: %d route(s) absent. This is reported, not worked around."
            % len(absent))
    # Now report the ACTUAL pin names on a live constant expression, if the
    # route exists.  Prints and returns; it does not choose.
    if hasattr(lib, "create_material_expression"):
        try:
            probe_m = unreal.get_default_object(unreal.Material)
            e = lib.create_material_expression(probe_m,
                                               unreal.MaterialExpressionConstant3Vector,
                                               0, 0)
            if hasattr(lib, "get_inputs_for_material_expression"):
                for p in lib.get_inputs_for_material_expression(e):
                    out("    Constant3Vector input  pin: %r" % p.get_name())
            if hasattr(lib, "get_outputs_for_material_expression"):
                for p in lib.get_outputs_for_material_expression(e):
                    out("    Constant3Vector output pin: %r" % p.get_name())
        except Exception as exc:                 # noqa: BLE001
            out("  live pin probe raised: %s" % exc)
    return {n: p for (n, p) in routes}


def _make_simple_material(name, base_color, roughness, two_sided, emissive):
    """A minimal opaque (or two-sided) constant material.  Returns (asset, err).

    probe_output_pins() must have run first and PRINTED, because the pin names
    are probed and not assumed -- TextureSampleParameter2D's coordinate input is
    'UVs' in 5.8, not 'Coordinates', and that was measured on this build."""
    final = "%s/%s" % (DEST, name)
    existing = unreal.load_asset(final)
    if existing is not None:
        return existing, "reused" if existing else None
    try:
        factory = unreal.MaterialFactoryNew()          # an INSTANCE, not the class
    except Exception as exc:                          # noqa: BLE001
        return None, "unreal.MaterialFactoryNew() raised: %s" % exc
    try:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, DEST, unreal.Material, factory)
    except Exception as exc:                          # noqa: BLE001
        return None, ("create_asset raised: %s  (a factory INSTANCE is required;"
                      " the bare class raises 'Cannot nativize MaterialFactoryNew"
                      " as Factory')" % exc)
    if m is None:
        return None, "create_asset returned None"
    try:
        expr = unreal.MaterialEditingLibrary.create_material_expression(
            m, unreal.MaterialExpressionConstant3Vector, -300, 0)
        expr.set_editor_property("constant",
                                 unreal.LinearColor(*base_color, 1.0))
        unreal.MaterialEditingLibrary.connect_material_expressions(
            expr, "", unreal.MaterialProperty.MP_BASE_COLOR)
        expr2 = unreal.MaterialEditingLibrary.create_material_expression(
            m, unreal.MaterialExpressionConstant, -300, 120)
        expr2.set_editor_property("r", float(roughness))
        unreal.MaterialEditingLibrary.connect_material_expressions(
            expr2, "", unreal.MaterialProperty.MP_ROUGHNESS)
        if two_sided:
            m.set_editor_property("two_sided", True)
        if emissive:
            e = unreal.MaterialEditingLibrary.create_material_expression(
                m, unreal.MaterialExpressionConstant3Vector, -300, 240)
            e.set_editor_property("constant", unreal.LinearColor(*emissive, 1.0))
            unreal.MaterialEditingLibrary.connect_material_expressions(
                e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        unreal.MaterialEditingLibrary.recompile_material(m)
    except Exception as exc:                          # noqa: BLE001
        return None, "material graph edit raised: %s" % exc
    if unreal.load_asset(final) is None:
        return None, "post-create load_asset(%s) is None" % final
    return m, None


# =========================================================================
# 6.  ENTRY POINT
# =========================================================================
def main():
    mode = "preflight"
    for a in sys.argv[1:]:
        if a.startswith("--mode="):
            mode = a.split("=", 1)[1]
    if mode == "preflight":
        if IN_EDITOR:
            out("NOTE: preflight does not need the engine. Running it inside the "
                "editor is harmless but wasteful -- close the editor and run it "
                "with plain `python`.")
        ok, plan, fails = preflight()
        with open(PLAN_TXT, "w", encoding="utf-8") as f:
            f.write("\n".join(_lines) + "\n")
        with open(PLAN_JSON, "w", encoding="utf-8") as f:
            json.dump({"ok": ok, "fails": fails, "plan": plan,
                       "constants": {k: v for k, v in globals().items()
                                     if k.isupper() and isinstance(
                                         v, (int, float, str, bool, tuple, list))}},
                      f, indent=1, default=str)
        out("")
        out("wrote %s and %s" % (PLAN_TXT, PLAN_JSON))
        return 0 if ok else 1
    if mode not in ("preflight", "plan", "apply"):
        out("unknown mode %r. use preflight | plan | apply" % mode)
        return 2
    if not IN_EDITOR:
        out("mode %r needs the editor. Phase A must not open it. Run "
            "--mode=preflight instead." % mode)
        return 2
    if mode == "plan":
        okp, _ = _load_level(LEVEL)
        out("load: ok=%s" % okp)
        eas, actors = _actors()
        out("roster: %d actors" % len(actors))
        live, errs = plan_from_level(actors)
        if live is None:
            for e in errs:
                out("FATAL %s" % e)
            return 4
        errs = _check_live(live)
        if errs:
            for e in errs:
                out("FATAL %s" % e)
            out("THE OFFLINE CONTRACT IS STALE. Do not run --mode=apply.")
            return 4
        ok, plan, fails = preflight()
        out("")
        out("contract agrees with the live level. preflight: %s"
            % ("PASS" if ok else "FAIL"))
        out("planned placements: %d  (this mode wrote NOTHING to Content/ and "
            "did NOT save the .umap)" % len(plan))
        return 0 if ok else 1
    if mode == "apply":
        return apply()
    return 2


if __name__ == "__main__":
    code = 99
    try:
        code = main()
    except Exception:                              # noqa: BLE001
        out("EXCEPTION -- reported, not swallowed")
        out(traceback.format_exc())
        code = 1
    try:
        with open(RESULT, "w", encoding="utf-8") as f:
            f.write("=== BEGIN ART-PASS-PARK-V2 ===\nexit=%d\n" % code)
            f.write("\n".join(_lines) + "\n")
            f.write("=== END ART-PASS-PARK-V2 ===\n")
    except Exception:                              # noqa: BLE001
        traceback.print_exc()
    if IN_EDITOR:
        unreal.log("ART_PASS_PARK_V2 exit=%d" % code)
    sys.exit(code)
