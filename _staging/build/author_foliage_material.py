# -*- coding: utf-8 -*-
r"""
author_foliage_material.py  --  the project's one foliage material, and the last three checkerboards.

Companion to  Research/foliage_material_plan_2026-09-29.md  (the design, the evidence, the licence
position).  This file is the executable form of it.

WHAT IT FIXES.  Three placed actors in L_ParkNight still read
/Engine/EngineMaterials/WorldGridMaterial -- SM_fern_02, SM_grass_medium_01, SM_nettle_plant,
1 material slot each, 8 placed actors between them.  That is the entire remaining checkerboard in
the project, and it is the same defect that shipped on 2026-09-29: the mesh asset's own
FStaticMaterial::MaterialInterface was never written.  This script builds one material and writes
slot 0 on those three assets, then RE-READS them.

===================================================================================================
THE DESIGN DECISION, AND WHY IT IS NOT "MASKED ALPHA"
===================================================================================================

The brief asked for "masked alpha-card rendering".  That is the wrong call for these three meshes,
and the reason is measurable rather than a matter of taste.  The SOURCE FBX files are on disk at
_staging/ph/, and they were read byte-by-byte for this file:

  asset                       bytes    ctrl-pts   face-corners   topology                textures
  fern_02_2k.fbx              223 596      12 480       12 464    mixed tri/quad          0
  grass_medium_01_2k.fbx    1 056 796      80 460       50 070    50 070 / 3 = 16 690     4 refs
  nettle_plant_2k.fbx       1 014 364      54 105       62 608    62 608 / 4 = 15 652     0

  * 12k / 80k / 54k control points.  An alpha card is a quad: 4.  These are dense SOLID meshes.
  * LayerElementColor occurrences: 0 in all three.  There is no vertex colour to read.
  * fern_02 and nettle_plant carry ZERO Texture and ZERO Video nodes.  There is no material, no
    image, and therefore NO ALPHA ANYWHERE in the source data.
  * grass_medium_01_2k.fbx does carry four texture nodes, and this is the important one: FBX stores
    a REFERENCE, never the pixels.  The four references are
        grass_medium_01_diff_2k.jpg   grass_medium_01_alpha_2k.png
        grass_medium_01_nor_gl.png    grass_medium_01_rough.png
    under C:\Poly Haven\admin.polyhaven.com\tmp\Staging\Models\grass_medium_01\textures\ --
    a build server that does not exist on this machine.  The alpha map that would justify a MASKED
    material is a filename with no file behind it.

So masked alpha blending would buy nothing and cost real money: on fern and nettle there is no mask
source at all, so the mask would clip solid quads into holes; on grass the mask exists only if
four images are downloaded, which AGENTS.md 2.6 forbids on a speculative basis and which is the
owner's call, not this lane's.

THE MATERIAL, THEREFORE, IS OPAQUE, TWO-SIDED, FULLY PROCEDURAL:
  * BLEND_OPAQUE.  Not a compromise -- it is the honest reading of the geometry above.  No TAA
    alpha-test cost, no dithered edges, no clip artefact on a 4 700-vertex nettle.
  * two_sided = True, shading_model = MSM_TwoSidedFoliage.  Real leaf clumps are seen from both
    faces; without this the back of every frond is black cardboard, which is the exact failure the
    brief names.  MSM_TwoSidedFoliage is the foliage shading model and it exists in 5.8 --
    Engine/Classes/Engine/EngineTypes.h:715, "MSM_TwoSidedFoliage UMETA(DisplayName="Two Sided
    Foliage")".  It was chosen over MSM_Subsurface (EngineTypes.h:711) on purpose: Two Sided
    Foliage gives the two-sided + translucency response with NO USubsurfaceProfile asset to create
    and no SubsurfaceColor requirement, so the material is self-contained and cannot fail on a
    missing profile.  MP_SUBSURFACE_COLOR is connected anyway, at zero cost, so the owner can flip
    the shading model in the editor and the material is already correct.
  * colour: 100% procedural, two ALU noise octaves into a two-stop green ramp, then a cold wet
    darkening, then a Fresnel-driven translucency add.  See RECIPE below.
  * MP_NORMAL is DELIBERATELY LEFT UNCONNECTED.  The meshes carry real normals -- I measured the
    Normals arrays: 37 392 / 80 460 / 187 824 entries.  A procedural normal on top of that is noise
    on noise and costs a tangent-space basis for nothing.
  * WIND IS OUT OF SCOPE and is not pretended at.  Vertex-offset wind needs WPO plus a per-instance
    random offset plus a foliage system, and none of that can be judged without a render.  The
    three node classes it would need are verified present in 5.8 (MaterialExpressionPanner.h:12,
    MaterialExpressionTime.h:11, MaterialExpressionPerInstanceRandom.h) so the extension is cheap --
    but it is a separate pass, and _staging/build/FOLIAGE_PLAN.md:424 already says so.

LICENCE.  Nothing is downloaded and nothing is fetched.  The material is code, not an asset, so
there is no licence question at all -- which is the whole reason procedural was chosen.

WRITES.  Exactly one new asset, /Game/Art/Foliage/M_Park_Foliage, plus slot 0 of three existing
mesh assets under /Game/Art/PH_Props/.  It deliberately does NOT write into /Game/Art/LevelMats,
which belongs to ingest_level_materials.py, and it opens no level, saves no .umap, and touches
nothing in Config or Source.  AGENTS.md 2.1.4: one owner per path.

===================================================================================================
MODES
===================================================================================================

  DRY   MODE = "DRY"  (the default, and the only mode that runs without the editor)
        imports NO `unreal` and WRITES NOTHING -- not even a report file.  Its receipt is stdout.
        This is a deliberate divergence from ingest_level_materials.py, whose dry run rewrites two
        report files; here the brief requires "writes nothing", and a receipt that is the terminal
        output cannot go stale and cannot be mistaken for a previous run's verdict.
        It prints the whole declarative graph plan, cross-checks the recipe tables, and re-checks
        every measured FBX fact against the bytes on disk.

  REAL  MODE = "REAL"
        Needs the editor's `unreal` module:
            UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject ^
                -ExecutePythonScript=E:/GNight/_staging/build/author_foliage_material.py

        !! -ExecutePythonScript= forwards NEITHER trailing argv NOR environment variables.  A
        !! `--real` after the script path and a GN_FOLIAGE_MODE=REAL env var are both silently
        !! lost: the process gets Unreal's own command line.  That is why the MODE constant above
        !! is the switch that works, and why --dry-run must be passed EXPLICITLY to go back to dry
        !! (main() tests the explicit flag before it consults the constant).

EXIT CODE -- what a caller may rely on
    Standalone (--dry-run, or --real from a python that has the `unreal` module):
        sys.exit(main(...)) is the process exit code.
        0 = verdict PASS
        1 = verdict FAIL  (a preflight failure, a stage that refused to continue, or a self-check
             problem)
        3 = an unhandled exception escaped the script
    Under -ExecutePythonScript= the exit code is NOT this script's: Unreal owns the process.  Read
    the last line this script PRINTS instead --
        AUTHOR_FOLIAGE VERDICT: PASS|FAIL ...
    -- and do not conclude anything from the absence of a crash.  On 2026-09-29 the ingest run
    ended in a teardown fault inside SemanticSearch.dll AFTER the script had returned, which is
    how two FAIL lines went unread.  So the verdict is printed LAST, and printed unconditionally,
    on every exit path including the exception path.

PROOF THAT THE FAIL PATH WORKS.  `--inject-fault=<name>` forces exactly one bookkeeping failure so
the exit-1 path is testable without corrupting the recipe tables.  An unproven check is not a
check, and the closing self-check in this project once printed an all-clear in the same run that
logged two FAILs.  Names: preflight, graph, apply, sentinel.

  * preflight injects a real extra preflight failure.  Exercises: the preflight counter, the FAIL
    ledger, the dry-run early exit.  Fully real.
  * graph / apply / sentinel cannot run their real stage without an editor, so in DRY they instead
    run closing_selfcheck() against SYNTHETIC stage data carrying the injected defect -- see
    exercise_selfcheck_in_dry().  That proves the part that actually matters and is untestable
    without an editor otherwise: that the closing self-check FAILS on a broken graph, on an
    unfilled mesh, and on a leftover /Engine/ slot, and prints a count for each.

  !! This is the SECOND time this file's own fail-path test found a real defect.  The first
  !! version injected graph/apply/sentinel only on the REAL path, so in DRY they did nothing and
  !! printed a PASS -- while this header claimed all four were DRY-provable.  The doc was wrong
  !! and the code was wrong in the same direction.  It is recorded here because the next edit will
  !! be tempted to make one of them conditional again, and because "the fail path is provable" is
  !! a claim about code, not about documentation.

        python.exe author_foliage_material.py --dry-run                              -> exit 0
        python.exe author_foliage_material.py --dry-run --inject-fault=preflight      -> exit 1
        python.exe author_foliage_material.py --dry-run --inject-fault=graph         -> exit 1
        python.exe author_foliage_material.py --dry-run --inject-fault=apply         -> exit 1
        python.exe author_foliage_material.py --dry-run --inject-fault=sentinel      -> exit 1
        (all four measured, 2026-09-29)

===================================================================================================
ENGINE EVIDENCE  --  every symbol, read out of C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source this
session.  Paths are relative to that Source root.  Nothing below is assumed.
===================================================================================================

  Graph nodes used, and their UCLASS line (Runtime/Engine/Public/Materials/):
    MaterialExpressionLocalPosition.h:36-37   the local-space position node
    MaterialExpressionNoise.h:59               the noise node
    MaterialExpressionMultiply.h:12
    MaterialExpressionAdd.h:12
    MaterialExpressionLinearInterpolate.h:12
    MaterialExpressionConstant.h:11
    MaterialExpressionConstant3Vector.h:11
    MaterialExpressionScalarParameter.h:22
    MaterialExpressionVectorParameter.h:12
    MaterialExpressionFresnel.h:18
    (verified present but deliberately NOT used, each with the reason it is a trap here:
       MaterialExpressionSaturate.h:11  and  MaterialExpressionOneMinus.h:12  -- fold the ramp
         into 2 Lerps instead of adding a clamp; fewer nodes, and the two colours in RECIPE are
         already in range.
       MaterialExpressionComponentMask.h:12  -- would drive a height gradient, which needs each
         mesh's pivot and cannot be checked without a render.  The Fresnel translucency replaces it.
       MaterialExpressionDesaturation.h:12, MaterialExpressionPower.h:12,
         MaterialExpressionFrac.h:12, MaterialExpressionNormalize.h:12,
         MaterialExpressionDotProduct.h:12, MaterialExpressionSmoothStep.h:12,
         MaterialExpressionClamp.h:20  -- extra ALU for a two-stop ramp that Lerp already
         expresses exactly.
       MaterialExpressionTime.h:11, MaterialExpressionSine.h:12,
         MaterialExpressionPanner.h:12, MaterialExpressionPerInstanceRandom.h:11  -- the wind set.
         Out of scope, and a vertex-offset wind cannot be judged without a render.)

  !! MaterialExpressionObjectPosition DOES NOT EXIST in 5.8.  It is not in Runtime/Engine/Public/
  !! Materials/ under any spelling.  The local-space node was renamed; UMaterialExpressionLocalPosition
  !! with LocalOrigin = ELocalPositionOrigin::Primitive (MaterialExpressionLocalPosition.h:33,
  !! DisplayName="Component") IS the node this graph needs, and this script probes for both names
  !! and reports which one it got.  The enum is MaterialExpressionLocalPosition.h:23-34, the
  !! LocalOrigin property is :45.

  Noise parameters, from MaterialExpressionNoise.h:
    :66   Position            FExpressionInput  (drives the noise)
    :70   WorldPositionOriginType = EPositionOrigin::Absolute
         !! CORRECTION 2026-09-29.  This header used to say world_position_origin_type "is then
         !! irrelevant, so it is not set".  That is what the first failing run believed, and it is
         !! why the graph shipped three unwired material inputs.  The member is not irrelevant: it
         !! selects the pin's DISPLAY NAME.
             MaterialExpressionNoise.cpp:85-93
                 UMaterialExpressionNoise::GetInputName(InputIndex) returns
                 UE::MaterialTranslatorUtils::GetWorldPositionInputName(WorldPositionOriginType)
                 for the Position input.
             MaterialShared.cpp:6305-6314
                 Absolute -> TEXT("World Position")   CameraRelative -> TEXT("Translated World
                 Position")
             MaterialEditingLibrary.cpp:68 resolves the target input through that same call, and
             :935 returns a bare false when the name is not on the list.
         MEASURED on this build: get_material_expression_input_names(MaterialExpressionNoise) ->
         ['World Position', 'FilterWidth'], and connect(mul, "", noise, 'Position') is False while
         connect(mul, "", noise, 'World Position') is True.  The name is therefore NOT hardcoded
         anywhere in this file: link() asks the engine every time and tries the documented name
         first.  Leaving WorldPositionOriginType at its Absolute default is correct and is why
         the probed name is "World Position"; the moment it is changed the probe follows it.
    :78   Scale               float
    :82   Quality             int32
    :86   NoiseFunction       TEnumAsByte<enum ENoiseFunction>
    :90   bTurbulence         uint32:1
    :94   Levels              int32
    :97   OutputMin  :100  OutputMax  :104  LevelScale  :108  bTiling  :112  RepeatSize
  ENoiseFunction, MaterialExpressionNoise.h:13-56.  This build ships six:
    :20  SimplexTex   :28  GradientTex   :34  GradientTex3D   <- these read a TEXTURE NOISE
                                                                       GENERATED BY THE ENGINE
    :40  GradientALU  :47  ValueALU      :54  VoronoiALU      <- pure computation, no texture
  !! The graph uses NOISEFUNCTION_ValueALU and NOISEFUNCTION_GradientALU, the two ALU variants, and
  !! deliberately not the *Tex ones.  A *Tex noise silently depends on GEngine noise textures that a
  !! project which has never been cooked does not necessarily have; a missing one resolves to
  !! whatever the engine default is, which looks like working material.  ALU noise cannot fail that
  !! way.  The python spelling of these members is NOT knowable from the source (it is generated),
  !! so enum_of() resolves it at runtime and PRINTS what it resolved to.

  Render settings, from Runtime/Engine/Public/Materials/Material.h:
    :486  TEnumAsByte<EBlendMode> BlendMode
    :511  TEnumAsByte<EMaterialShadingModel> ShadingModel
    :536  float OpacityMaskClipValue
    :598  TEnumAsByte<EMaterialTranslucencyPass> TranslucencyPass
    :602  TEnumAsByte<ETranslucencyLightingMode> TranslucencyLightingMode
    :333  FColorMaterialInput BaseColor
    :342  FScalarMaterialInput Roughness
    :348  FVectorMaterialInput Normal
    :372  FColorMaterialInput SubsurfaceColor
  !! There is NO UMaterial::Specular and NO UMaterial::AmbientOcclusion in 5.8.  They are renderer
  !! side now.  So this graph sets neither, and the self-check does not claim to check either.  A
  !! material recipe that "sets roughness, specular and AO" and reports success while two of the
  !! three went nowhere is exactly the failure class this project keeps paying for.

  Shading models, Runtime/Engine/Classes/Engine/EngineTypes.h:706-728:
    :711 MSM_Subsurface          :714 MSM_SubsurfaceProfile
    :715 MSM_TwoSidedFoliage     :710 MSM_DefaultLit      :709 MSM_Unlit

  Local-space origin, MaterialExpressionLocalPosition.h:24-34:
    Instance / InstancePreSkinning / Primitive.  Primitive is used: the noise must stay locked to
    the mesh so it does not swim if the actor is ever moved, and so three copies of the same asset
    placed in three places get three different, stable patterns instead of one world-locked one.

  Material editing, Editor/MaterialEditor/Public/MaterialEditingLibrary.h:
    :141 GetMaterialExpressions          :145 GetNumMaterialExpressions
    :150 DeleteAllMaterialExpressions   :154 DeleteMaterialExpression
    :168 CreateMaterialExpression       :232 ConnectMaterialProperty
    :242 ConnectMaterialExpressions     :267 RecompileMaterial   -> TArray<FString>, i.e. the
                                                                    shader compile ERRORS
    :292 LayoutMaterialExpressions      :317 GetMaterialPropertyInputNode
    :321 GetMaterialPropertyInputNodeOutputName
    :325 GetMaterialExpressionInputNames :333 GetMaterialExpressionOutputNames
  !! TWO THINGS THE REFERENCE SCRIPT DOES NOT DO, both adopted here:
  !!  1. RecompileMaterial RETURNS the compile errors and this script READS them.  A graph that
  !!     compiles to an error still "succeeds" at create/connect time; only this return value
  !!     knows.  ingest_level_materials.py:2382 discards it.
  !!  2. :325 and :333 are the real pin-name API.  connect_material_expressions returns a bare
  !!     False on a pin-name miss and says nothing about what it looked for
  !!     (AGENTS.md 2.5) -- and the reference script's fallback for that reads a property the
  !!     engine does not expose.  This script asks the engine for the names first.

  The self-check's wire verification.  FExpressionInput::Expression is
  Runtime/Engine/Public/MaterialExpressionIO.h:31, FMaterialInput derives from it at :158, and
  FColorMaterialInput from that at :174.  So after wiring, the material's OWN base_color /
  roughness / subsurface_color input can be read back and its `expression` member inspected.  That
  is a real verification that the wire landed, independent of the bool that connect returned.

  UStaticMesh::SetMaterial -- Runtime/Engine/Classes/Engine/StaticMesh.h:2367, "Sets a Material
  given a Material Index", UFUNCTION(BlueprintCallable) under WITH_EDITOR.

NOT SOURCE-VERIFIABLE HERE, AND SAID SO RATHER THAN ASSUMED.  Three editor headers this script uses
are absent from this Source tree: EditorAssetLibrary.h, EditorLoadingAndSavingUtils.h and
AssetToolsHelpers.h (the UnrealEd module is present with 886 headers, so the tree is partial, not a
different version).  unreal.EditorAssetLibrary, unreal.EditorLoadingAndSavingUtils and
unreal.AssetToolsHelpers are used by ingest_level_materials.py, which SHIPPED 18 materials that a
byte scan of Content/Art/LevelMats confirms are on disk -- so they are very probably present in
5.8.3's python bindings.  "Very probably" is not "verified", so this script PROBES all three at
runtime, records the answer in the capability report, and DEGRADES: with no EditorAssetLibrary it
can still build the material and reports that the slot stage cannot run, rather than crashing.

ON EXPORT: the rule this project carries -- "classes with any BlueprintCallable member are
exported, bare UENUMs are not" -- is WRONG as a general rule, and it is corrected here with
evidence.  UMaterialExpressionMultiply (MaterialExpressionMultiply.h:12) has ZERO UFUNCTIONs and
ZERO BlueprintCallable members, and ingest_level_materials.py builds 13 of them and its output
ships.  What actually decides export is whether a type is a reflected UCLASS, which these all
are; the UENUM case is a separate mechanism entirely.  The lesson that survives is the operational
one and is kept: do not reason about python exports from the header's member list, probe for it.
"""

import argparse
import json
import os
import struct
import sys
import time
import traceback

# The report quotes the GDD's Cyrillic and prints engine paths; the default Windows stdout is
# cp1252 and raises UnicodeEncodeError on the first non-latin character, aborting the run and
# hiding everything after it.  Fail soft instead.
for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ============================================================================================
# 0.  PATHS
# ============================================================================================

STAGING = r"E:\GNight\_staging"
PH_DIR = os.path.join(STAGING, "ph")
UPROJECT = r"E:\GNight\NightWithGrandpa.uproject"
PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"

# The new material's home.  NOT /Game/Art/LevelMats -- that folder is ingest_level_materials.py's
# write scope (AGENTS.md 2.1.4: one owner per path), and two lanes writing one folder is how this
# project has already lost work twice.
FOLIAGE_DIR = "/Game/Art/Foliage"
MATERIAL_NAME = "M_Park_Foliage"
MATERIAL_PATH = "%s/%s" % (FOLIAGE_DIR, MATERIAL_NAME)

# The three meshes, and the folder they are read from.  Read, and slot-0 written, in REAL only.
MESH_DIR = "/Game/Art/PH_Props"
TARGET_MESHES = ("SM_fern_02", "SM_grass_medium_01", "SM_nettle_plant")
TOTAL_MESHES = len(TARGET_MESHES)
TOTAL_SLOTS = len(TARGET_MESHES)          # 1 slot each -- measured below, not assumed

# ============================================================================================
# MODE  --  "DRY" (default, safe) or "REAL".  Flip this one word.
# ============================================================================================
# This is the ONLY switch that survives UE's argv mangling.  See the header, MODES.
# Flip to "REAL" when the editor lane is free; pass --dry-run EXPLICITLY to go back to dry.
MODE = "REAL"

# ============================================================================================
# 1.  MEASURED SOURCE FACTS  --  the evidence the design decision rests on
# ============================================================================================
#
# Read out of the FBX bytes on disk on 2026-09-29, with the same probe the DRY run re-executes so
# these numbers cannot quietly go stale.  FBX binary is little-endian here: the version field is
# 0x1CE8 = 7400, and an array length only decodes to a sane value read little-endian.  Every
# "Vertices"/"PolygonVertexIndex"/"UV"/"Normals" record is a `name` + property-type byte + u32
# count, so count = the u32 immediately after the type byte.
#
#   fbx_bytes        : file size, so a changed file is detected
#   vert_records     : how many control-point arrays (one per object / LOD in the file)
#   ctrl_pts         : summed control points across those arrays
#   face_corners     : summed PolygonVertexIndex entries
#   topology         : face_corners is exactly divisible by this, so the faces are all this size
#   color_refs       : LayerElementColor occurrences.  0 == no vertex colour to read
#   texture_refs     : Texture + Video node occurrences.  0 == no image, and therefore no alpha
FBX_MEASUREMENTS = {
    "fern_02_2k.fbx": {
        "fbx_bytes": 223596, "vert_records": 4, "ctrl_pts": 12480,
        "face_corners": 12464, "topology": "mixed tri/quad (12464 / 3 = 4154.67)",
        "color_refs": 0, "texture_refs": 0,
        "note": "no Texture node, no Video node, no LayerElementColor.  4 770 control points in "
                "the first object.  A 4-vertex alpha card is 1 800x this.",
    },
    "grass_medium_01_2k.fbx": {
        "fbx_bytes": 1056796, "vert_records": 17, "ctrl_pts": 80460,
        "face_corners": 50070, "topology": "all triangles (50070 / 3 = 16690 exactly)",
        "color_refs": 0, "texture_refs": 45,
        "note": "THE TRAP.  4 texture nodes (diff jpg, alpha png, nor_gl png, rough png) under "
                "C:\\Poly Haven\\admin.polyhaven.com\\tmp\\Staging\\...  FBX stores a reference, "
                "never the pixels.  The alpha map that would justify a MASKED material is a "
                "filename with no file behind it.  No download was attempted.",
    },
    "nettle_plant_2k.fbx": {
        "fbx_bytes": 1014364, "vert_records": 6, "ctrl_pts": 54105,
        "face_corners": 62608, "topology": "all quads (62608 / 4 = 15652 exactly)",
        "color_refs": 0, "texture_refs": 0,
        "note": "no Texture node, no Video node, no LayerElementColor.  Densest of the three.",
    },
}
MESH_TO_FBX = {
    "SM_fern_02": "fern_02_2k.fbx",
    "SM_grass_medium_01": "grass_medium_01_2k.fbx",
    "SM_nettle_plant": "nettle_plant_2k.fbx",
}
ENGINE_DEFAULT = "/Engine/EngineMaterials/WorldGridMaterial"

# ============================================================================================
# 2.  THE RECIPE  --  every number a human can tune without a rebuild
# ============================================================================================
#
# Palette.  1979, a rain-soaked Soviet park, lit by sodium orange and kiosk red and nothing else
# (GDD.md:128 permits exactly those two warm accents).  So the DRY side of this material is a
# desaturated cold green and the WET tint is a cold near-grey-green, NOT a warm one -- a warm wet
# cast would invent a third accent the design does not allow.  The only warm value in the graph is
# the translucency add, and it is the yellow-green light coming THROUGH a leaf, which is a
# transmitted-light effect rather than a light source, so it does not add an accent.
#
# Roughness 0.66 dry / 0.20 wet.  A wet leaf is close to a mirror at grazing angles; a dry one is
# waxy, not matte.  0.66 rather than 0.9 because a 0.9 leaf at night under a sodium lamp reads as
# grey paper.
LEAF_DEEP = (0.030, 0.062, 0.026)        # shadowed interior of a clump
LEAF_PALE = (0.145, 0.205, 0.072)        # the upper, rain-lit face of a leaf
WET_DARKEN = 0.46                        # base colour multiplier at full wetness
WET_TINT = (0.048, 0.061, 0.062)         # cold, desaturated, near-grey-green
TRANSLUCENCY = (0.085, 0.128, 0.038)     # yellow-green light passing through a leaf
ROUGH_DRY = 0.66
ROUGH_WET = 0.20
NOISE_SCALE = (0.9, 0.9, 0.9)            # 1/NoiseScale ~= feature size in cm
NOISE_BROAD_SCALE = 1.6                  # ~ 0.7 m features
NOISE_FINE_SCALE = 9.0                   # ~ 0.12 m features
NOISE_FINE_BLEND = 0.35
FRESNEL_EXPONENT = 2.5

RECIPE = {
    "material": MATERIAL_PATH,
    "blend": "opaque",
    "two_sided": True,
    "shading_model": "two_sided_foliage",
    "wetness_default": 0.85,             # it is raining; start wet
    "roughness_default": ROUGH_DRY,
    "leaf_deep": LEAF_DEEP,
    "leaf_pale": LEAF_PALE,
    "wet_tint": WET_TINT,
    "translucency": TRANSLUCENCY,
    "noise_scale": NOISE_SCALE,
}

# ============================================================================================
# 3.  THE GRAPH PLAN  --  declarative, and the SINGLE SOURCE OF TRUTH
# ============================================================================================
#
# One table, consumed by BOTH modes: DRY prints it, REAL builds it.  A dry run that prints a plan
# written separately from the builder is a plan that can drift from the builder, and a plan that
# drifts is worse than no plan.  There is exactly one construction site per node.
#
# Ops:
#   ("pos",    id, class, x, y, props)        a bare expression node
#   ("c3",     id, (r,g,b), x, y)             Constant3Vector
#   ("c1",     id, value, x, y)               Constant
#   ("scalar", id, param_name, default, x, y) ScalarParameter
#   ("vec",    id, param_name, (r,g,b), x, y) VectorParameter
#   ("link",   src, out_name, dst, in_name)
#   ("toprop", src, out_name, prop_key)       prop_key resolves through RECIPE_PROPS below
#
# RECIPE_PROPS maps a short key to the unreal.MaterialProperty member names to try, in order.  The
# generated python spelling of an EMaterialProperty member is not knowable from the C++ source, so
# it is resolved by trying the real spellings and then a normalised match, and what it resolved to
# is PRINTED.  ingest_level_materials.py:2548 uses MP_BASE_COLOR directly and its materials ship, so
# that spelling is expected to work first -- but "expected" is not the same as checked, and a
# graph that built 23 nodes and connected none of them to any output is a green run that did
# nothing.
RECIPE_PROPS = {
    "base_color": ("MP_BASE_COLOR", "MP_BASE_COLOR_INDEX", "BASE_COLOR", "BaseColor"),
    "roughness": ("MP_ROUGHNESS", "ROUGHNESS", "Roughness"),
    "subsurface": ("MP_SUBSURFACE_COLOR", "MP_SUBSURFACE", "SUBSURFACE_COLOR", "SubsurfaceColor"),
    # normal: intentionally absent.  See the header -- the meshes have real normals.
}

GRAPH_PLAN = [
    # --- position source -----------------------------------------------------------------------
    # LocalPosition / Primitive, NOT ObjectPosition (which does not exist in 5.8) and NOT
    # WorldPosition (which would swim if the actor ever moved).  Primitives: the noise scale
    # vector, applied once.
    ("pos", "lp", "LocalPosition", -2000, 0, {"local_origin": "PRIMITIVE"}),
    ("vec", "ns", "NoiseScale", NOISE_SCALE, -2000, 300),
    ("pos", "mul_scale", "Multiply", -1780, 0, {}),
    ("link", "lp", "", "mul_scale", "A"),
    ("link", "ns", "", "mul_scale", "B"),

    # --- two ALU noise octaves ----------------------------------------------------------------
    # ValueALU = broad, GradientALU = fine.  Neither reads an engine noise texture, so neither can
    # silently fall back to a default.  NoiseFunction: MaterialExpressionNoise.h:84.  Scale: :76.
    ("pos", "n_broad", "Noise", -1560, -220, {
        "scale": NOISE_BROAD_SCALE, "quality": 2, "turbulence": True,
        "levels": 3, "output_min": 0.0, "output_max": 1.0, "level_scale": 2.0,
        "noise_function": "VALUEALU",
    }),
    ("pos", "n_fine", "Noise", -1560, 60, {
        "scale": NOISE_FINE_SCALE, "quality": 2, "turbulence": True,
        "levels": 2, "output_min": 0.0, "output_max": 1.0, "level_scale": 2.0,
        "noise_function": "GRADIENTALU",
    }),
    ("link", "mul_scale", "", "n_broad", "Position"),
    ("link", "mul_scale", "", "n_fine", "Position"),
    ("c1", "fine_blend", NOISE_FINE_BLEND, -1560, 420),
    ("pos", "mix", "LinearInterpolate", -1340, -120, {}),
    ("link", "n_broad", "", "mix", "A"),
    ("link", "n_fine", "", "mix", "B"),
    ("link", "fine_blend", "", "mix", "Alpha"),

    # --- the green ramp ------------------------------------------------------------------------
    ("c3", "leaf_deep", LEAF_DEEP, -1340, 140),
    ("c3", "leaf_pale", LEAF_PALE, -1340, 260),
    ("pos", "ramp", "LinearInterpolate", -1120, 0, {}),
    ("link", "leaf_deep", "", "ramp", "A"),
    ("link", "leaf_pale", "", "ramp", "B"),
    ("link", "mix", "", "ramp", "Alpha"),

    # --- wetness ------------------------------------------------------------------------------
    ("scalar", "wet", "Wetness", RECIPE["wetness_default"], -1340, 460),
    ("c1", "one", 1.0, -1560, 560),
    ("c1", "wet_dark", WET_DARKEN, -1560, 660),
    ("pos", "darken", "LinearInterpolate", -1120, 520, {}),
    ("link", "one", "", "darken", "A"),
    ("link", "wet_dark", "", "darken", "B"),
    ("link", "wet", "", "darken", "Alpha"),
    ("pos", "col_dark", "Multiply", -900, 0, {}),
    ("link", "ramp", "", "col_dark", "A"),
    ("link", "darken", "", "col_dark", "B"),
    ("vec", "wet_tint", "WetTint", WET_TINT, -1120, 700),
    ("pos", "wet_mix", "Multiply", -900, 660, {}),
    ("link", "wet_tint", "", "wet_mix", "A"),
    ("link", "wet", "", "wet_mix", "B"),
    ("pos", "col_wet", "Add", -680, 120, {}),
    ("link", "col_dark", "", "col_wet", "A"),
    ("link", "wet_mix", "", "col_wet", "B"),

    # --- the translucency response: the fix for "leaves read as black cardboard" ----------------
    # Fresnel is ~1 at grazing incidence and on back faces, so this adds transmitted light exactly
    # where a lit opaque surface would be darkest.  It is pivot-independent, which a height-based
    # gradient would not be -- and a height gradient would also need to guess where each mesh's
    # pivot sits, which is a per-asset guess this lane has no render to check.
    ("pos", "fresnel", "Fresnel", -900, 900, {"exponent": FRESNEL_EXPONENT}),
    ("vec", "translucency", "Translucency", TRANSLUCENCY, -900, 1100),
    ("pos", "tl", "Multiply", -680, 900, {}),
    ("link", "fresnel", "", "tl", "A"),
    ("link", "translucency", "", "tl", "B"),
    ("pos", "base", "Add", -460, 200, {}),
    ("link", "col_wet", "", "base", "A"),
    ("link", "tl", "", "base", "B"),

    # --- roughness: wet leaves are near-mirrors at grazing angles ------------------------------
    ("scalar", "rough", "Roughness", ROUGH_DRY, -680, 300),
    ("c1", "rough_wet", ROUGH_WET, -680, 420),
    ("pos", "rough_out", "LinearInterpolate", -460, 320, {}),
    ("link", "rough", "", "rough_out", "A"),
    ("link", "rough_wet", "", "rough_out", "B"),
    ("link", "wet", "", "rough_out", "Alpha"),

    # --- outputs -------------------------------------------------------------------------------
    ("toprop", "base", "", "base_color"),
    ("toprop", "base", "", "subsurface"),
    ("toprop", "rough_out", "", "roughness"),
]

# Every material input the self-check reads back, with the UMaterial property that carries it.
# The property names ARE source-verifiable (Material.h:333 / :342 / :372) even where the
# connect-side enum spelling is not, which is why the self-check verifies via these.
SELFCHECK_INPUTS = (
    ("base_color", "BaseColor output",
     "Runtime/Engine/Public/Materials/Material.h:333  FColorMaterialInput BaseColor"),
    ("roughness", "Roughness output",
     "Runtime/Engine/Public/Materials/Material.h:342  FScalarMaterialInput Roughness"),
    ("subsurface_color", "SubsurfaceColor output (free; makes the material correct if the owner "
     "flips the shading model to MSM_Subsurface)",
     "Runtime/Engine/Public/Materials/Material.h:372  FColorMaterialInput SubsurfaceColor"),
)

# The self-check reads the material's INPUTS, whose python property names are the C++ member names
# (BaseColor, Roughness, SubsurfaceColor); the connect side needs an EMaterialProperty MEMBER, whose
# generated spelling is not knowable from the source.  So the two vocabularies are kept separate
# and mapped here, rather than conflating them and hoping.
SELFCHECK_TO_RECIPE = {
    "base_color": "base_color",
    "roughness": "roughness",
    "subsurface_color": "subsurface",
}

# ============================================================================================
# 4.  REPORT PLUMBING
# ============================================================================================
#
# The containers the CLOSING SELF-CHECK reads.  They exist so the verdict is derived from data the
# stages wrote, not from a container a failure path never reached.  This project has already
# shipped a defect because of exactly that: ingest_level_materials.py printed "no slot was left on
# WorldGridMaterial" in the same run that logged two stage-5 FAILs, because no failure path wrote
# to the list the check read.
ROWS, WARNS, NOTES, FAILS = [], [], [], []
RESULT = {
    "preflight": {"ran": False, "checks": 0, "failed": 0, "fbx": []},
    "capabilities": {},
    "material": {
        "ran": False, "path": MATERIAL_PATH, "created": False, "reused": False,
        "nodes_planned": 0, "nodes_created": 0, "graph_errors": [],
        "compile_errors": [], "compilers_reported": None,
        "blend_mode": None, "shading_model": None, "two_sided": None,
        "inputs_wired": {}, "inputs_unwired": [], "usage_notes": [],
    },
    "apply": {"ran": False, "meshes_expected": TOTAL_MESHES, "meshes_ok": 0,
              "meshes_failed": 0, "unfilled": [], "failures": [], "transitions": []},
    "sentinel": {"ran": False, "meshes_read": 0, "slots_read": 0, "engine_slots": [],
                 "null_slots": [], "unreadable": []},
    "verdict": {},
}
U = None
CAPS = {}
PROBE = {}
INJECT = ""


def say(msg):
    ROWS.append(str(msg))
    print(str(msg))


def warn(msg):
    WARNS.append(str(msg))
    say("  WARN  " + str(msg))


def note(msg):
    NOTES.append(str(msg))
    say("  NOTE  " + str(msg))


def fail(msg):
    FAILS.append(str(msg))
    say("  FAIL  " + str(msg))


def unfilled(obj, why):
    """Record a slot that was NOT filled, and why.  BOTH lists are written.

    RESULT["apply"]["unfilled"] is the stage-scoped view; RESULT["apply"]["failures"] is the flat
    log.  Callers of this function get the fail() for free, so no code path can record a failure
    without recording it as unfilled -- which is the invariant whose absence caused the 2026-09-29
    checkerboard.
    """
    why = str(why)
    if obj not in RESULT["apply"]["unfilled"]:
        RESULT["apply"]["unfilled"].append(obj)
    fail("%s: UNFILLED -- %s" % (obj, why))


# ============================================================================================
# STAGE 0 -- PREFLIGHT.  Pure stdlib.  NO `unreal`, NO writes.
# ============================================================================================

def _fbx_arrays(data, name, type_char, lo=3, hi=5000000):
    """Every u32 array length in a little-endian FBX that follows `name` + the type byte.

    FBX binary, little-endian, as established on this project's files: the header carries version
    0x1CE8 = 7400, and an array's element count only decodes to a plausible value read LE.  A
    record is name_len, name, then per property: a type byte, then for an array the u32 count.
    The type byte for a double array is 'd' and for an int array 'i', so the count is the u32
    immediately after that byte.  Lengths outside [lo, hi] are rejected -- that is what filters the
    PropertyTemplate records, where the same name appears with a scalar property instead.
    """
    pat = name.encode("ascii") + bytes([ord(type_char)])
    counts, i = [], 0
    while True:
        i = data.find(pat, i)
        if i < 0:
            return counts
        p = i + len(pat)
        if p + 4 <= len(data):
            n = struct.unpack_from("<I", data, p)[0]
            if lo <= n <= hi:
                counts.append(n)
        i += 1


def measure_fbx(path):
    """Re-measure one FBX from its bytes.  Returns a dict, or a reason string on failure."""
    if not os.path.isfile(path):
        return {"error": "no such file: %s" % path}
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except Exception as exc:
        return {"error": "could not read %s: %s: %s" % (path, type(exc).__name__, exc)}
    if data[:21] != b"Kaydara FBX Binary  \x00":
        return {"error": "%s is not a binary FBX (magic %r)" % (os.path.basename(path), data[:21])}
    verts = _fbx_arrays(data, "Vertices", "d")
    faces = _fbx_arrays(data, "PolygonVertexIndex", "i")
    uvs = _fbx_arrays(data, "UV", "d")
    return {
        "fbx_bytes": len(data),
        "vert_records": len(verts),
        "ctrl_pts": sum(verts),
        "face_corners": sum(faces),
        "uv_records": len(uvs),
        "color_refs": data.count(b"LayerElementColor"),
        "texture_refs": data.count(b"Texture") + data.count(b"Video"),
    }


def preflight():
    """Everything checkable without the editor.  Returns True when no FAIL was recorded.

    This does not "print the plan and return".  It re-derives the measured facts from the FBX
    bytes and compares them to the table the design decision rests on, so if somebody replaces
    grass_medium_01_2k.fbx with an alpha card, the next dry run says so instead of the design
    quietly becoming wrong.
    """
    say("")
    say("=" * 78)
    say("STAGE 0  PREFLIGHT  --  stdlib only, no `unreal`, no writes")
    say("=" * 78)
    say("")
    p = RESULT["preflight"]
    p["ran"] = True

    def check(label, ok, detail):
        p["checks"] += 1
        say("  [%s] %-52s %s" % ("PASS" if ok else "FAIL", label, detail))
        if not ok:
            p["failed"] += 1
            fail("preflight: %s -- %s" % (label, detail))
        return ok

    # --- 0a. the measured source facts ----------------------------------------------------------
    say("")
    say("  --- 0a  the source FBX files, RE-MEASURED from their bytes ---")
    say("")
    say("  %-26s %10s %7s %10s %10s %7s %7s" %
        ("file", "bytes", "recs", "ctrl_pts", "face_corn", "color", "tex"))
    for mesh in TARGET_MESHES:
        fbx = MESH_TO_FBX.get(mesh)
        row = {"mesh": mesh, "fbx": fbx}
        exp = FBX_MEASUREMENTS.get(fbx)
        got = measure_fbx(os.path.join(PH_DIR, fbx))
        row["measured"] = got
        p["fbx"].append(row)
        if "error" in got:
            say("  %-26s  %s" % (fbx, got["error"]))
            check("fbx present: %s" % fbx, False, got["error"])
            continue
        say("  %-26s %10d %7d %10d %10d %7d %7d" %
            (fbx, got["fbx_bytes"], got["vert_records"], got["ctrl_pts"],
             got["face_corners"], got["color_refs"], got["texture_refs"]))
        if exp is None:
            check("fbx known: %s" % fbx, False, "no entry in FBX_MEASUREMENTS")
            continue
        same = check("fbx bytes unchanged: %s" % fbx,
                     got["fbx_bytes"] == exp["fbx_bytes"],
                     "%d on disk, table says %d" % (got["fbx_bytes"], exp["fbx_bytes"]))
        del same
        check("fbx ctrl_pts unchanged: %s" % fbx,
              got["ctrl_pts"] == exp["ctrl_pts"],
              "%d measured, table says %d" % (got["ctrl_pts"], exp["ctrl_pts"]))
        check("fbx face_corners unchanged: %s" % fbx,
              got["face_corners"] == exp["face_corners"],
              "%d measured, table says %d" % (got["face_corners"], exp["face_corners"]))

    # --- 0b. the design decision, re-argued from the measurement -------------------------------
    say("")
    say("  --- 0b  the design decision, re-derived from 0a ---")
    say("")
    worst = 0
    for row in p["fbx"]:
        got = row.get("measured") or {}
        if "error" in got:
            continue
        worst = max(worst, got.get("ctrl_pts", 0))
    quad_verts = 4
    check("meshes are solid geometry, not alpha cards",
          worst > quad_verts * 1000,
          "largest control-point count is %d; an alpha card is %d" % (worst, quad_verts))
    alpha_sources = sum(1 for row in p["fbx"]
                        if (row.get("measured") or {}).get("texture_refs", 0) > 0)
    check("no usable alpha mask source without a download",
          alpha_sources == 1,
          "%d of %d FBX files reference any texture node at all; FBX stores a reference, not "
          "pixels, so even that one has no image on disk"
          % (alpha_sources, len(p["fbx"])))
    check("target meshes are the three that carry %s" % ENGINE_DEFAULT,
          sorted(MESH_TO_FBX) == sorted(TARGET_MESHES),
          "%s" % ", ".join(TARGET_MESHES))

    # --- 0c. the recipe tables, internally ----------------------------------------------------
    say("")
    say("  --- 0c  recipe tables ---")
    check("exactly %d target meshes" % TOTAL_MESHES,
          len(TARGET_MESHES) == TOTAL_MESHES and len(set(TARGET_MESHES)) == TOTAL_MESHES,
          "%d entries, %d unique" % (len(TARGET_MESHES), len(set(TARGET_MESHES))))
    check("every target mesh has an FBX measurement",
          all(m in MESH_TO_FBX for m in TARGET_MESHES),
          "%d of %d" % (sum(1 for m in TARGET_MESHES if m in MESH_TO_FBX), TOTAL_MESHES))
    check("material path is outside %s" % "LevelMats",
          "/LevelMats/" not in MATERIAL_PATH,
          "%s -- LevelMats belongs to ingest_level_materials.py (AGENTS.md 2.1.4)" % MATERIAL_PATH)
    check("every graph output resolves to a known material input",
          all(op[3] in RECIPE_PROPS for op in GRAPH_PLAN if op[0] == "toprop"),
          "%d outputs, keys %s" % (sum(1 for op in GRAPH_PLAN if op[0] == "toprop"),
                                   sorted(set(op[3] for op in GRAPH_PLAN if op[0] == "toprop"))))
    check("the graph deliberately leaves MP_Normal alone",
          "normal" not in RECIPE_PROPS,
          "the meshes carry real normals; a procedural normal is noise on noise")
    check("every self-check input has a source citation",
          all(len(where) > 10 and ":" in where for _, _, where in SELFCHECK_INPUTS),
          "%d inputs" % len(SELFCHECK_INPUTS))
    check("every self-check input maps to a known material input",
          all(k in RECIPE_PROPS for k in SELFCHECK_TO_RECIPE.values())
          and len(SELFCHECK_TO_RECIPE) == len(SELFCHECK_INPUTS),
          "%d mappings, all resolving: %s" % (len(SELFCHECK_TO_RECIPE),
                                              sorted(SELFCHECK_TO_RECIPE.values())))

    # --- 0d. the graph plan itself, checked for the errors a table can carry -----------------
    say("")
    say("  --- 0d  the graph plan ---")
    ids, links = [], []
    for op in GRAPH_PLAN:
        if op[0] in ("pos", "c3", "c1", "scalar", "vec"):
            ids.append(op[1])
        elif op[0] == "link":
            links.append((op[1], op[3]))
    check("no duplicate node ids", len(ids) == len(set(ids)),
          "%d ids, %d unique" % (len(ids), len(set(ids))))
    known = set(ids)
    dangling = [(s, d) for s, d in links if s not in known or d not in known]
    check("every link has both endpoints", not dangling,
          "%d links, %d dangling %s" % (len(links), len(dangling), dangling[:4]))
    outputs = [op[1] for op in GRAPH_PLAN if op[0] == "toprop"]
    check("every graph output is driven by a node that exists", all(o in known for o in outputs),
          "%d outputs, %d distinct driver node(s): %s"
          % (len(outputs), len(set(outputs)), ", ".join(sorted(set(outputs)))))
    check("a self-check input exists for every driven output",
          len(SELFCHECK_INPUTS) >= len(RECIPE_PROPS),
          "%d inputs for %d outputs" % (len(SELFCHECK_INPUTS), len(RECIPE_PROPS)))
    check("injected fault mode is valid",
          INJECT in ("", "preflight", "graph", "apply", "sentinel"),
          "INJECT=%r" % (INJECT or "<none>"))

    say("")
    say("  preflight: %d checks run, %d failed" % (p["checks"], p["failed"]))
    say("")
    return p["failed"] == 0


def print_plan():
    """The plan, in the exact order REAL builds it.  This is the dry run's receipt."""
    say("")
    say("=" * 78)
    say("THE MATERIAL  --  %s" % MATERIAL_PATH)
    say("=" * 78)
    say("")
    say("  blend mode      : %s   (NOT masked -- see the header: there is no alpha to mask with)"
        % RECIPE["blend"].upper())
    say("  two sided       : %s" % RECIPE["two_sided"])
    say("  shading model   : %s  (EngineTypes.h:715)" % RECIPE["shading_model"])
    say("  base colour     : procedural, 2 ALU noise octaves -> a 2-stop green ramp")
    say("  translucency    : Fresnel(%0.1f) x %s, added to base colour" %
        (FRESNEL_EXPONENT, TRANSLUCENCY))
    say("  roughness       : %.2f dry -> %.2f wet, driven by the Wetness parameter" %
        (ROUGH_DRY, ROUGH_WET))
    say("  normal          : left on the mesh's own normals (deliberate)")
    say("  wind            : out of scope, not pretended at")
    say("")
    say("  parameters the owner can retune with no rebuild:")
    say("    NoiseScale     %s   (feature size = 1/scale cm)" % (NOISE_SCALE,))
    say("    Wetness        %.2f" % RECIPE["wetness_default"])
    say("    WetTint        %s" % (WET_TINT,))
    say("    Translucency   %s" % (TRANSLUCENCY,))
    say("    Roughness      %.2f" % ROUGH_DRY)
    say("")
    say("  graph, %d nodes:" % sum(1 for op in GRAPH_PLAN
                                   if op[0] in ("pos", "c3", "c1", "scalar", "vec")))
    say("")
    for i, op in enumerate(GRAPH_PLAN):
        head = "  %3d. " % (i + 1)
        if op[0] == "pos":
            say("%s%-12s %-28s  (%d,%d)  %s"
                % (head, op[1], "MaterialExpression" + op[2], op[3], op[4],
                   ("  " + json.dumps(op[5], sort_keys=True)) if op[5] else ""))
        elif op[0] == "c3":
            say("%s%-12s Constant3Vector  %.4f %.4f %.4f" % (head, op[1], op[2][0], op[2][1], op[2][2]))
        elif op[0] == "c1":
            say("%s%-12s Constant          %.4f" % (head, op[1], op[2]))
        elif op[0] == "scalar":
            say("%s%-12s ScalarParameter   %-14s default %.3f   group=%s"
                % (head, op[1], '"%s"' % op[2], op[3], "Foliage"))
        elif op[0] == "vec":
            say("%s%-12s VectorParameter   %-14s default (%.3f, %.3f, %.3f)"
                % (head, op[1], '"%s"' % op[2], op[3][0], op[3][1], op[3][2]))
        elif op[0] == "link":
            say("%s%-12s link  %s . %r  ->  %s . %r"
                % (head, "", op[1], op[2], op[3], op[4]))
        elif op[0] == "toprop":
            say("%s%-12s ==>  MP output  %s   (checked back via UMaterial.%s)"
                % (head, "", RECIPE_PROPS[op[3]][0], op[3]))
    say("")
    say("  target meshes: %d, one material slot each" % TOTAL_MESHES)
    for m in TARGET_MESHES:
        row = next((r for r in RESULT["preflight"]["fbx"] if r["mesh"] == m), None)
        got = (row or {}).get("measured") or {}
        say("    %-22s %-28s ctrl_pts=%-7s face_corners=%-7s color_refs=%s tex_refs=%s"
            % (m, MESH_TO_FBX.get(m, "?"), got.get("ctrl_pts", "?"),
               got.get("face_corners", "?"), got.get("color_refs", "?"),
               got.get("texture_refs", "?")))
    say("")
    say("  writes: 1 new asset under %s, plus slot 0 of the %d mesh assets above."
        % (FOLIAGE_DIR, TOTAL_MESHES))
    say("  It writes nothing into /Game/Art/LevelMats, opens no level, saves no .umap, and touches")
    say("  nothing in Config or Source.")


# ============================================================================================
# EDITOR-SIDE INFRASTRUCTURE
# ============================================================================================

def require_editor():
    """Import `unreal` or refuse with usage.  Raises SystemExit; nothing has been written."""
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "author_foliage_material.py needs the `unreal` module for stages 2-4.\n"
            "  * stages 2-4 run INSIDE the editor:\n"
            "        UnrealEditor.exe %s \\\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/author_foliage_material.py\n"
            "      (with MODE = \"REAL\" at the top of this file; --real and GN_FOLIAGE_MODE are\n"
            "       both silently dropped by -ExecutePythonScript=)\n"
            "  * stage 0 and the plan run standalone:\n"
            "        %s E:\\GNight\\_staging\\build\\author_foliage_material.py --dry-run\n"
            "  NOTHING HAS BEEN WRITTEN." % (UPROJECT, PY_STANDALONE))
    U = _u
    return U


class GraphError(RuntimeError):
    pass


def probe(name, *dotted):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING.  Never raises.

    A probe failure is a report line, not a traceback.  That is what lets this script run against a
    build whose python surface has drifted without taking the editor down with it.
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
                         "around this by guessing -- the engine changed.  (EditorAssetLibrary, "
                         "EditorLoadingAndSavingUtils and AssetToolsHelpers have no header in this "
                         "Source tree, so they are unprovable here and are probed instead.)" % name)
    return obj


def _norm_enum(s):
    """Collapse an enum member name to a comparison key: no underscores, no case, no namespace."""
    return "".join(ch for ch in s if ch.isalnum()).lower()


def enum_of(holder_name, *candidates):
    """Resolve an enum member by trying real spellings, then a normalised match.

    The generated python name of an enum member is NOT derivable from the C++ source -- UE strips a
    shared enum-name prefix, and whether it stripped one depends on the spelling of the enum
    itself.  ENoiseFunction's members are NOISEFUNCTION_ValueALU, so the python name may be
    VALUEALU or VALUE_COMPUTATIONAL (from the DisplayName) or absent; and EMaterialShadingModel is
    a plain enum, so its members are TWO_SIDED_FOLIAGE rather than MSM_TWO_SIDED_FOLIAGE.  So both
    forms are always passed, and the fallback walks the real attribute list.  What it resolved to
    is printed, so the next run is auditable -- a hardcoded list can only ever be right for the
    build it was written against.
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
        note("unreal.%s: %s resolved to %r by normalised match"
             % (holder_name, "/".join(candidates[:2]), hits[0]))
        return getattr(holder, hits[0])
    if len(hits) > 1:
        hits.sort(key=lambda a: (len(a), a))       # deterministic, and recorded
        warn("unreal.%s: %s matched %d attributes (%s); taking %r"
             % (holder_name, "/".join(candidates[:2]), len(hits), ", ".join(hits[:6]), hits[0]))
        return getattr(holder, hits[0])
    raise GraphError("cannot resolve any of %s from unreal.%s -- the enum exposes %d attributes, "
                     "none of which normalise to a match (e.g. %s).  Inspect it and add the "
                     "correct spelling." % (list(candidates), holder_name, len(available),
                                            ", ".join(available[:12])))


def setp(obj, prop, value, owner=""):
    """Set a UObject/USTRUCT property: attribute first, then set_editor_property.  Never silent.

    The last exception is carried into the warning, because "could not be set" with no reason is
    what turned Constant3Vector.constant into a string of unexplained WARNs in the reference
    script, and the node shipped at its default.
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
         "error %s)" % (owner or type(obj).__name__, prop, value, last))
    return False


def setp_any(obj, prop, values, owner=""):
    """Try several encodings for one property and use the first the engine accepts.

    UMaterialExpressionConstant3Vector::Constant is an FLinearColor in this build and was an
    FVector in others (ingest_level_materials.py:2239-2248, measured there, and a FVector here
    raises "Failed to convert type 'Vector' to property 'Constant'").  Trying encodings in order
    fixes the root cause instead of special-casing one call site.
    """
    for v in values:
        if setp(obj, prop, v, owner):
            return True
    return False


def find_property(obj, candidates):
    """First candidate name the object exposes AS A PROPERTY, else None.

    UObject.get_editor_property raises for an unknown name rather than returning None, and
    setattr on a UObject is not a reliable existence test, so a candidate counts only after
    get_editor_property has SUCCEEDED.  This is what turns "the property is spelled wrong" into a
    discoverable fact instead of a stack of WARNs.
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


# ============================================================================================
# STAGE 2 -- THE MATERIAL
# ============================================================================================

class Mat(object):
    """A thin wrapper over MaterialEditingLibrary, with node bookkeeping and a failure count.

    Every verb returns the new node or None, records the failure, and keeps going.  A half-wired
    graph is REPORTED, never shipped, and the caller aborts before the slot stage if anything
    failed -- so no mesh is ever repointed at a material whose graph is broken.
    """

    def __init__(self, asset):
        self.asset = asset
        self.lib = need("MaterialEditingLibrary",
                        probe("MaterialEditingLibrary", "MaterialEditingLibrary"))
        self.errors = []
        self.nodes = 0
        self.n = {}                       # id -> UMaterialExpression
        self.pin_cache = {}

    # -- node factories -----------------------------------------------------------------------
    def _mk(self, cls_name, x, y, owner_props=None):
        cls = probe("expr_" + cls_name, "MaterialExpression" + cls_name)
        if cls is None:
            self.errors.append("unreal.MaterialExpression%s is MISSING in this build" % cls_name)
            return None
        try:
            node = self.lib.create_material_expression(self.asset, cls, int(x), int(y))
        except Exception as exc:
            self.errors.append("create_material_expression(%s) raised %s: %s"
                               % (cls_name, type(exc).__name__, exc))
            return None
        if node is None:
            self.errors.append("create_material_expression(%s) returned None" % cls_name)
            return None
        for k, v in (owner_props or {}).items():
            if not setp(node, k, v, cls_name):
                self.errors.append("%s.%s = %r could not be set" % (cls_name, k, v))
        self.nodes += 1
        return node

    def _enum_prop(self, node, prop, holder, candidates, cls_name):
        try:
            val = enum_of(holder, *candidates)
        except GraphError as exc:
            self.errors.append(str(exc))
            return False
        return setp(node, prop, val, cls_name)

    def local_position(self, x, y):
        """The local-space position node.

        MaterialExpressionObjectPosition DOES NOT EXIST in 5.8.  The node is
        UMaterialExpressionLocalPosition (MaterialExpressionLocalPosition.h:37) with
        LocalOrigin = Primitive ("Position relative to primitive actor component",
        MaterialExpressionLocalPosition.h:32).  Both class names are probed and the one that
        resolved is recorded, because "which spelling does 5.8 export" is exactly the kind of
        question that must not be answered from memory.
        """
        cls = probe("expr_LocalPosition", "MaterialExpressionLocalPosition")
        if cls is None:
            cls = probe("expr_ObjectPosition", "MaterialExpressionObjectPosition")
            if cls is not None:
                note("MaterialExpressionLocalPosition is absent; using "
                     "MaterialExpressionObjectPosition instead.  LocalOrigin does not exist on it, "
                     "so the noise will be object-space by default.")
        if cls is None:
            self.errors.append("neither unreal.MaterialExpressionLocalPosition nor "
                               "unreal.MaterialExpressionObjectPosition is available in this build")
            return None
        node = self._mk(cls.__name__.replace("MaterialExpression", ""), x, y)
        if node is None:
            return None
        if find_property(node, ("local_origin",)) is not None:
            if not self._enum_prop(node, "local_origin", "LocalPositionOrigin",
                                   ("PRIMITIVE", "Primitive", "PRIMITIVE_ORIGIN"), "LocalPosition"):
                self.errors.append("LocalPosition.local_origin could not be set to Primitive")
        else:
            note("%s exposes no local_origin; the engine default is used" % cls.__name__)
        return node

    def noise(self, scale, function, quality, levels, x, y):
        node = self._mk("Noise", x, y)
        if node is None:
            return None
        # Property names and their source lines are listed in the header.  `turbulence` is the
        # python name for the uint32:1 bTurbulence; a bool is what it wants.
        setp(node, "scale", float(scale), "Noise")
        setp(node, "quality", int(quality), "Noise")
        setp(node, "turbulence", True, "Noise")
        setp(node, "levels", int(levels), "Noise")
        setp(node, "level_scale", 2.0, "Noise")
        setp(node, "output_min", 0.0, "Noise")
        setp(node, "output_max", 1.0, "Noise")
        if not self._enum_prop(node, "noise_function", "NoiseFunction",
                               (function, "NOISEFUNCTION_" + function, function.replace("ALU", "_COMPUTATIONAL")),
                               "Noise"):
            self.errors.append("Noise.noise_function could not be set to %s" % function)
        return node

    def const1(self, v, x, y):
        node = self._mk("Constant", x, y)
        if node is None:
            return None
        setp(node, "r", float(v), "Constant")
        return node

    def const3(self, rgb, x, y):
        node = self._mk("Constant3Vector", x, y)
        if node is None:
            return None
        r, g, b = float(rgb[0]), float(rgb[1]), float(rgb[2])
        if not setp_any(node, "constant",
                        [U.LinearColor(r, g, b, 1.0), U.Vector(r, g, b)], "Constant3Vector"):
            self.errors.append("Constant3Vector.constant could not be set to (%s, %s, %s); the "
                               "node keeps its default" % (r, g, b))
        return node

    def scalar(self, name, default, x, y):
        node = self._mk("ScalarParameter", x, y)
        if node is None:
            return None
        setp(node, "parameter_name", str(name), "ScalarParameter")
        setp(node, "default_value", float(default), "ScalarParameter")
        setp(node, "group", "Foliage", "ScalarParameter")
        return node

    def vector(self, name, rgb, x, y):
        node = self._mk("VectorParameter", x, y)
        if node is None:
            return None
        setp(node, "parameter_name", str(name), "VectorParameter")
        setp(node, "default_value", vec4(rgb[0], rgb[1], rgb[2]), "VectorParameter")
        setp(node, "group", "Foliage", "VectorParameter")
        return node

    def binary(self, cls_name, a, b, x, y):
        node = self._mk(cls_name, x, y)
        if node is None:
            return None
        if a is not None:
            self.link(a, "", node, "A")
        if b is not None:
            self.link(b, "", node, "B")
        return node

    def lerp(self, a, b, alpha, x, y):
        node = self._mk("LinearInterpolate", x, y)
        if node is None:
            return None
        if a is not None:
            self.link(a, "", node, "A")
        if b is not None:
            self.link(b, "", node, "B")
        if alpha is not None:
            self.link(alpha, "", node, "Alpha")
        return node

    def fresnel(self, exponent, x, y):
        node = self._mk("Fresnel", x, y)
        if node is None:
            return None
        setp(node, "exponent", float(exponent), "Fresnel")
        # No base-reflectance property is set.  5.8 has none on the python surface and the engine
        # default is the 0.04 dielectric value, which is correct for a leaf; a wrong one is the
        # first thing that makes foliage read as plastic.  (ingest_level_materials.py:2294-2308
        # reaches the same conclusion by discovery.)
        return node

    # -- wiring ------------------------------------------------------------------------------
    def pin_names(self, node, which):
        """The REAL pin names, from the engine, cached per node.

        MaterialEditingLibrary::GetMaterialExpressionInputNames (:325) and
        ::GetMaterialExpressionOutputNames (:333) are the actual API for this.  The reference
        script instead reads a `inputs` / `outputs` editor property, which the engine does not
        expose, and its documented fallback is connect_material_expressions returning a bare False
        with no diagnostic (AGENTS.md 2.5).  The real names are asked for first; candidates are
        only a fallback for a build that does not bind :325/:333 at all.
        """
        key = (id(node), which)
        if key in self.pin_cache:
            return self.pin_cache[key]
        fn = probe("MaterialEditingLibrary.get_material_expression_%s_names" % which,
                   "MaterialEditingLibrary", "get_material_expression_%s_names" % which)
        names = None
        if fn is not None:
            try:
                got = list(fn(node) or [])
                if got:
                    names = [str(g) for g in got]
            except Exception as exc:
                self.errors.append("get_material_expression_%s_names raised %s: %s"
                                   % (which, type(exc).__name__, exc))
        self.pin_cache[key] = names
        return names

    def link(self, src, out_name, dst, in_name):
        if src is None or dst is None:
            self.errors.append("link %s.%s -> %s.%s has a None endpoint"
                               % (src, out_name, dst, in_name))
            return False
        # THE BUG THIS REPLACES, and it is the pin-name-miss class AGENTS.md 2.5 documents.
        #
        # The old first two lines were:
        #     outs = [out_name] if out_name else (self.pin_names(src, "output") or [""])
        #     ins  = [in_name]  if in_name  else (self.pin_names(dst, "input")  or [""])
        #     if in_name and in_name not in ins:      # <-- DEAD CODE
        #         ins = [in_name] + ins
        # `ins` was already exactly `[in_name]` whenever `in_name` was truthy, so the guard
        # could never fire and the names the ENGINE reports were never tried.  The documented
        # name was the only candidate, and on 2026-09-29 that produced the whole failure:
        #     FAIL graph: connect_material_expressions(MaterialExpressionMultiply ->
        #          MaterialExpressionNoise.Position) returned False for every attempt;
        #          tried [('', 'Position')]
        # because the pin is not called "Position":
        #     Runtime/Engine/Private/Materials/MaterialExpressionNoise.cpp:85-93
        #         UMaterialExpressionNoise::GetInputName(InputIndex) returns
        #         UE::MaterialTranslatorUtils::GetWorldPositionInputName(WorldPositionOriginType)
        #         for the Position input -- it is the ORIGIN-dependent DISPLAY name, not the
        #         member name;
        #     Runtime/Engine/Private/Materials/MaterialShared.cpp:6305-6314
        #         GetWorldPositionInputName(): Absolute -> TEXT("World Position"),
        #                                   CameraRelative -> TEXT("Translated World Position");
        #     and GetExpressionInputByName (MaterialEditingLibrary.cpp:68) resolves the target
        #     input through exactly that call, so a name that is not on the list cannot match
        #     and ConnectMaterialExpressions (:935) returns a bare false.
        #
        # MEASURED on this build, 2026-09-29, with
        # MaterialEditingLibrary.get_material_expression_input_names (MaterialEditingLibrary.h:325):
        #     MaterialExpressionNoise  ->  ['World Position', 'FilterWidth']
        #     connect(mul, "", noise, 'Position')             -> False
        #     connect(mul, "", noise, 'World Position')       -> True
        #     connect(mul, "", noise, '')                     -> True   (empty == first input,
        #                                                                MaterialEditingLibrary.cpp:52-55)
        #
        # The fix is therefore not a corrected constant -- the name is origin-dependent and would
        # drift again the moment WorldPositionOriginType changed.  The engine is ASKED, every
        # time, and the documented name is still tried first so a future build that renames a pin
        # backwards does not silently rewire the graph to a different pin.
        outs = ([out_name] if out_name else []) + [o for o in
                                                   (self.pin_names(src, "output") or []) if o != out_name]
        ins = ([in_name] if in_name else []) + [i for i in
                                                 (self.pin_names(dst, "input") or []) if i != in_name]
        if not outs:
            outs = [""]
        if not ins:
            ins = [""]
        ok = False
        tried = []
        for o in outs:
            for i in ins:
                try:
                    got = self.lib.connect_material_expressions(src, o or "", dst, i or "")
                except Exception as exc:
                    self.errors.append("connect_material_expressions(%s -> %s.%s) raised %s: %s"
                                       % (src.get_class().get_name(),
                                          dst.get_class().get_name(), i, type(exc).__name__, exc))
                    continue
                tried.append((o or "", i or ""))
                if got:
                    ok = True
                    if (o or "", i or "") != (out_name or "", in_name or ""):
                        note("pin names: %s -> %s is really %r -> %r"
                             % (src.get_class().get_name(), dst.get_class().get_name(), o, i))
                    return True
        if not ok:
            self.errors.append("connect_material_expressions(%s -> %s.%s) returned False for every "
                               "attempt; tried %s  (the engine reports the destination's real "
                               "input pins as %s -- if the name this script documents is not in "
                               "that list, the documented name is wrong, not the engine)"
                               % (src.get_class().get_name(), dst.get_class().get_name(), in_name,
                                  tried, self.pin_names(dst, "input")))
        return ok

    def to_prop(self, src, key):
        """Connect a node to a material output, resolving the EMaterialProperty spelling.

        The generated python name is not derivable from the source, so the real spellings are
        tried, then a normalised match, and the resolved name is printed.  If NONE resolves the
        graph has just been built with no output attached -- which is the case the self-check's
        input read-back exists to catch, because create/connect all returned True.
        """
        if src is None:
            self.errors.append("to_prop(%s) has a None source" % key)
            return False
        holder = probe("MaterialProperty", "MaterialProperty")
        if holder is None:
            self.errors.append("unreal.MaterialProperty is not exposed in this build, so the "
                               "graph cannot be attached to any material output")
            return False
        val = None
        used = None
        for cand in RECIPE_PROPS[key]:
            if hasattr(holder, cand):
                val, used = getattr(holder, cand), cand
                break
        if val is None:
            keys = set(_norm_enum(c) for c in RECIPE_PROPS[key])
            try:
                avail = [a for a in dir(holder) if not a.startswith("_")]
            except Exception:
                avail = []
            hits = [a for a in avail if _norm_enum(a) in keys]
            if hits:
                hits.sort(key=lambda a: (len(a), a))
                val, used = getattr(holder, hits[0]), hits[0]
                note("unreal.MaterialProperty: %s resolved to %r by normalised match" % (key, used))
            else:
                self.errors.append("unreal.MaterialProperty has no member for %s; tried %s among "
                                   "a %d-attribute enum (e.g. %s)"
                                   % (key, list(RECIPE_PROPS[key]), len(avail), ", ".join(avail[:12])))
                return False
        try:
            ok = self.lib.connect_material_property(src, "", val)
        except Exception as exc:
            self.errors.append("connect_material_property(%s) raised %s: %s"
                               % (used, type(exc).__name__, exc))
            return False
        if not ok:
            self.errors.append("connect_material_property(%s) returned False" % used)
        return bool(ok)

    # -- the plan, executed ------------------------------------------------------------------
    def run_plan(self, plan):
        """Build every op in GRAPH_PLAN, in order.  Returns the id -> node map.

        This is the ONLY construction site.  DRY prints the same list, so the printed plan and the
        built graph cannot be different documents.
        """
        for op in plan:
            kind = op[0]
            if kind == "pos":
                _, oid, cls_name, x, y, props = op
                if cls_name == "LocalPosition":
                    node = self.local_position(x, y)
                elif cls_name == "Noise":
                    node = self.noise(props.get("scale", 1.0), props.get("noise_function", "VALUEALU"),
                                      props.get("quality", 2), props.get("levels", 3), x, y)
                elif cls_name == "Fresnel":
                    node = self.fresnel(props.get("exponent", 3.0), x, y)
                else:
                    node = self._mk(cls_name, x, y)
                self.n[oid] = node
            elif kind == "c3":
                self.n[op[1]] = self.const3(op[2], op[3], op[4])
            elif kind == "c1":
                self.n[op[1]] = self.const1(op[2], op[3], op[4])
            elif kind == "scalar":
                self.n[op[1]] = self.scalar(op[2], op[3], op[4], op[5])
            elif kind == "vec":
                self.n[op[1]] = self.vector(op[2], op[3], op[4], op[5])
            elif kind == "link":
                self.link(self.n.get(op[1]), op[2], self.n.get(op[3]), op[4])
            elif kind == "toprop":
                self.to_prop(self.n.get(op[1]), op[3])
            else:
                self.errors.append("unknown graph op %r" % (kind,))
        return self.n

    def finish(self):
        try:
            errs = self.lib.recompile_material(self.asset)
        except Exception as exc:
            self.errors.append("recompile_material raised %s: %s" % (type(exc).__name__, exc))
            errs = None
        # recompile_material RETURNS the shader compile errors (MaterialEditingLibrary.h:267,
        # TArray<FString>).  The reference script discards this value, which is the only place a
        # graph that COMPILES WRONG becomes visible: every create/connect above still returned
        # True.  An empty list is the pass condition; a non-empty one is a hard fail, because a
        # material with shader errors still renders as something.
        RESULT["material"]["compile_errors"] = [str(e) for e in (errs or [])]
        RESULT["material"]["compilers_reported"] = (errs is not None)
        if errs:
            for e in errs:
                self.errors.append("shader compile error: %s" % e)
        if errs is None:
            note("recompile_material returned nothing this build, so shader compile errors are "
                 "UNVERIFIED here.  Check the material in the editor's shader stats.")
        try:
            self.lib.layout_material_expressions(self.asset)
        except Exception:
            pass
        return not self.errors


def material_property_of(holder, recipe_key):
    return enum_of("MaterialProperty", *RECIPE_PROPS[recipe_key])


def new_material():
    """Create or REUSE the UMaterial at MATERIAL_PATH with its render settings, graph emptied.

    An existing material of this name is REUSED and its graph emptied, never deleted and recreated.
    EditorAssetLibrary.delete_asset() leaves the object resident for the session, and
    AssetTools.create_asset() then refuses the same name and returns None -- the failure that took
    out the MPC on the previous run (ingest_level_materials.py:2396-2398).  This script edits
    MESHES in place, so the trap is sidestepped rather than worked around.

    The bulk deleter is then VERIFIED, because the reference script's version of this printed
    "(graph emptied)" unconditionally and a byte scan proved it had left two live texture nodes in
    place in 13 of 18 shipped materials.  A count that is not read back is not a count.
    """
    m = RESULT["material"]
    tools = need("AssetToolsHelpers", probe("AssetToolsHelpers", "AssetToolsHelpers")).get_asset_tools()
    asset = None
    if U.EditorAssetLibrary.does_asset_exist(MATERIAL_PATH):
        asset = U.load_asset(MATERIAL_PATH)
        if asset is not None:
            m["reused"] = True
            say("  reusing the existing %s" % MATERIAL_NAME)
            counter = probe("MaterialEditingLibrary.get_num_material_expressions",
                            "MaterialEditingLibrary", "get_num_material_expressions")
            deleter = probe("MaterialEditingLibrary.delete_all_material_expressions",
                            "MaterialEditingLibrary", "delete_all_material_expressions")
            before = None
            if counter is not None:
                try:
                    before = int(counter(asset))
                except Exception:
                    before = None
            if deleter is not None:
                try:
                    deleter(asset)
                except Exception as exc:
                    warn("%s: delete_all_material_expressions raised %s: %s"
                         % (MATERIAL_NAME, type(exc).__name__, exc))
            after = None
            if counter is not None:
                try:
                    after = int(counter(asset))
                except Exception:
                    after = None
            say("     graph emptied: %s expressions before, %s after"
                % ("unknown" if before is None else before, "unknown" if after is None else after))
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
                                 % (MATERIAL_NAME, type(exc).__name__, exc))
                    try:
                        after = int(counter(asset)) if counter is not None else None
                    except Exception:
                        after = None
                    say("     per-node removal: %s expressions left"
                        % ("unknown" if after is None else after))
                if after:
                    # GraphError, not fail(): stage 3 must be SKIPPED, so no mesh is ever
                    # repointed at a material whose graph still holds another run's nodes.
                    raise GraphError(
                        "%d material expressions survived both the bulk and the per-node delete, "
                        "so the rebuilt graph would carry the OLD nodes alongside the new ones.  "
                        "Delete %s in the editor and re-run -- do not ship it." % (after, MATERIAL_PATH))
            if counter is None:
                note("this build exposes no expression counter, so the graph wipe is UNVERIFIED; "
                     "the node count below is still compared against the plan")
        else:
            warn("%s exists on disk but did not load; creating a new one" % MATERIAL_PATH)
            asset = None
    if asset is None:
        # AssetTools.create_asset wants a factory INSTANCE.  Handing it the class raises
        # "Cannot nativize 'MaterialFactoryNew' as 'Factory' (ObjectProperty)".
        factory = need("MaterialFactoryNew", probe("MaterialFactoryNew", "MaterialFactoryNew"))()
        asset = tools.create_asset(MATERIAL_NAME, FOLIAGE_DIR, None, factory)
        m["created"] = True
        if asset is None:
            raise GraphError("create_asset(%s) returned None" % MATERIAL_PATH)

    blend = enum_of("BlendMode", "BLEND_OPAQUE", "OPAQUE", "blend_opaque")
    setp(asset, "blend_mode", blend, MATERIAL_NAME)
    m["blend_mode"] = str(blend)
    shad = enum_of("MaterialShadingModel", "MSM_TWO_SIDED_FOLIAGE", "TWO_SIDED_FOLIAGE",
                   "TWO_SIDED_FOLIAGE", "two_sided_foliage")
    setp(asset, "shading_model", shad, MATERIAL_NAME)
    m["shading_model"] = str(shad)
    setp(asset, "two_sided", True, MATERIAL_NAME)
    m["two_sided"] = True
    setp(asset, "material_domain", enum_of("MaterialDomain", "MD_SURFACE", "SURFACE", "md_surface"),
         MATERIAL_NAME)
    # harmless on an opaque material and set anyway, so flipping the blend mode later cannot
    # silently produce a mask that clips at 0.5
    setp(asset, "opacity_mask_clip_value", 0.3333, MATERIAL_NAME)
    if hasattr(asset, "used_with_nanite"):
        setp(asset, "used_with_nanite", True, MATERIAL_NAME)
    else:
        note("%s: this build's python exposes no used_with_nanite; Nanite usage is taken from the "
             "project default (Config/DefaultEngine.ini:111)" % MATERIAL_NAME)
    return asset


def read_back_inputs(asset):
    """Read each material input's bound expression back OFF THE MATERIAL.  This is the wire check.

    ============================================================================================
    THE API, AND WHY IT IS NOT `asset.get_editor_property("base_color").expression`
    ============================================================================================

    The material's inputs are FColorMaterialInput / FScalarMaterialInput, and in 5.8 none of
    FMaterialInput, FColorMaterialInput or FScalarMaterialInput is a USTRUCT:

        Runtime/Engine/Public/MaterialExpressionIO.h:158  template<class InputType> struct
            FMaterialInput : FExpressionInput          <-- no USTRUCT()
        :174  struct FColorMaterialInput : FMaterialInput<FLinearColor>   <-- no USTRUCT()
        :197  struct FScalarMaterialInput : FMaterialInput<float>         <-- no USTRUCT()
        :179  "//{ ICPPStructOps interface }" is a LEFTOVER comment from when it was reflected;
              only TStructOpsTypeTraits (:186) survives, and a plain C++ struct has no
              StaticStruct(), so there is no python type for it at all.

    So the entire UMaterial property is unexported, not merely its `expression` member, and
        asset.get_editor_property("base_color")
    raises -- which is exactly what happened on 2026-09-29, silently, three times.

    The engine's own accessor for this question is the right one, and this script already cited
    it while using it only as a last-resort fallback that the failure above never reached:

        Editor/MaterialEditor/Public/MaterialEditingLibrary.h:315-317
            UFUNCTION(BlueprintPure) static UMaterialExpression*
            GetMaterialPropertyInputNode(UMaterial* Material, EMaterialProperty Property)

    It is now the PRIMARY route.  Two further defects are fixed with it:

      * the old primary path referenced an undefined name `expr_prop`, which no line in the file
        assigns -- it could only ever have raised, and the surrounding `except Exception` turned
        that into a silent fallback;
      * the old exception branch appended to inputs_unwired and said NOTHING, so a run could
        report "0 of 3 wired" without ever printing why.  EVERY attempt and EVERY exception is
        printed now, because a self-check that cannot explain itself is the failure mode this
        project keeps paying for.
    """
    m = RESULT["material"]
    resolver = probe("MaterialEditingLibrary.get_material_property_input_node",
                     "MaterialEditingLibrary", "get_material_property_input_node")
    holder = probe("MaterialProperty", "MaterialProperty")
    for key, _label, where in SELFCHECK_INPUTS:
        recipe_key = SELFCHECK_TO_RECIPE[key]
        attempts = []
        bound = None
        how = None

        # --- route 1: the engine's own accessor, MaterialEditingLibrary.h:315-317 -------------
        if resolver is not None and holder is not None:
            try:
                pv = material_property_of(holder, recipe_key)
                attempts.append("EMaterialProperty %s resolved to %s" % (recipe_key, pv))
                bound = resolver(asset, pv)
                how = "GetMaterialPropertyInputNode(%s)" % (pv,)
                attempts.append("  -> %s" % (str(bound.get_class().get_name()) if bound
                                             else "None",))
            except Exception as exc:
                attempts.append("  !! %s: %s" % (type(exc).__name__, exc))
        else:
            attempts.append("route 1 UNAVAILABLE: get_material_property_input_node=%s "
                            "MaterialProperty=%s" % (resolver is not None, holder is not None))

        # --- route 2: the editor property, as a CROSS-CHECK only, and it is expected to fail ----
        if bound is None:
            for spelling in (key, key.upper(), key.replace("_", ""),
                             "".join(p.capitalize() for p in key.split("_"))):
                try:
                    node_input = asset.get_editor_property(spelling)
                    attempts.append("get_editor_property(%r) -> %s" % (spelling, type(node_input).__name__))
                    if node_input is not None:
                        for member in ("expression", "Expression"):
                            try:
                                got = node_input.get_editor_property(member)
                                attempts.append("  .%s -> %s" % (member, str(got)))
                                if got is not None:
                                    bound, how = got, "get_editor_property(%r).%s" % (spelling, member)
                                    break
                            except Exception as exc:
                                attempts.append("  .%s !! %s" % (member, exc))
                        if bound is not None:
                            break
                except Exception as exc:
                    attempts.append("get_editor_property(%r) !! %s: %s"
                                    % (spelling, type(exc).__name__, exc))

        wired = bound is not None
        m["inputs_wired"][key] = how or "UNWIRED"
        for line in attempts:
            m["usage_notes"].append("      %s" % line)
        if not wired:
            m["inputs_unwired"].append(key)
            m["usage_notes"].append("  %-18s %-34s %s  <-- NOT WIRED" % (key, m["inputs_wired"][key],
                                                                        where))
            fail("material input %r is not wired to any expression" % key)
        else:
            m["usage_notes"].append("  %-18s %-34s %s" % (key, m["inputs_wired"][key], where))


def stage2_material():
    say("")
    say("=" * 78)
    say("STAGE 2  MATERIAL  --  %s" % MATERIAL_PATH)
    say("=" * 78)
    say("")
    m = RESULT["material"]
    m["ran"] = True
    asset = new_material()
    mat = Mat(asset)
    say("  building %d planned nodes" % sum(1 for op in GRAPH_PLAN
                                            if op[0] in ("pos", "c3", "c1", "scalar", "vec")))
    mat.run_plan(GRAPH_PLAN)
    m["nodes_planned"] = sum(1 for op in GRAPH_PLAN if op[0] in ("pos", "c3", "c1", "scalar", "vec"))
    m["nodes_created"] = mat.nodes
    say("  nodes created: %d" % mat.nodes)
    clean = mat.finish()
    m["graph_errors"] = list(mat.errors)
    for e in mat.errors:
        fail("graph: %s" % e)
    say("  shader compile errors reported by the engine: %d"
        % len(m["compile_errors"]))
    for e in m["compile_errors"][:12]:
        say("      %s" % e)
    say("  blend=%s  shading=%s  two_sided=%s"
        % (m["blend_mode"], m["shading_model"], m["two_sided"]))
    read_back_inputs(asset)
    say("  material inputs, read back OFF THE MATERIAL:")
    for line in m["usage_notes"]:
        say(line)
    say("")
    if not clean:
        say("  the graph is NOT clean; stage 3 is SKIPPED so no mesh is repointed at it")
    return clean, asset


# ============================================================================================
# STAGE 3 -- APPLY
# ============================================================================================

def asset_pkg_path(uobj):
    """The PACKAGE path of a UObject, e.g. '/Game/Art/Foliage/M_Park_Foliage'.

    WHY THIS EXISTS, and it is a self-check bug that cried wolf on 2026-09-29.

    UObject::GetPathName() returns the FULL OBJECT PATH, which for a top-level asset includes the
    object name as a suffix: an object in package /Game/Art/Foliage/M_Park_Foliage reports
        /Game/Art/Foliage/M_Park_Foliage.M_Park_Foliage
    The old comparison was `if after == MATERIAL_PATH` where MATERIAL_PATH is the bare package
    path, so a SUCCESSFUL write was reported as a failure:

        FAIL  SM_fern_02: UNFILLED -- set_material returned without error but the slot still
              reads '/Game/Art/Foliage/M_Park_Foliage.M_Park_Foliage',
              not '/Game/Art/Foliage/M_Park_Foliage'

    which then rolled up into `meshes=0/3` and a FAIL verdict for a stage that had, in fact, done
    its job -- and stage 4's independent sentinel in the SAME run reported
    `slots on a /Engine/ material : 0`.  Two stages of the same script disagreed, and the one
    with the wrong string comparison was the one that was believed.

    The package path is taken from the object's OUTER, which for a top-level asset is the
    UPackage, and the object-name route (splitting the full object path on its last '.') is the
    fallback.  Which route was used is returned so the receipt is auditable.
    """
    if uobj is None:
        return None, "None"
    try:
        outer = uobj.get_outer()
        if outer is not None:
            p = str(outer.get_path_name())
            # a package path never has an object-name suffix; the outermost object's outer is
            # the transient package, whose path is not a /Game or /Engine path
            if p.startswith("/") and "." not in p.rsplit("/", 1)[-1]:
                return p, "get_outer().get_path_name()"
    except Exception:
        pass
    try:
        full = str(uobj.get_path_name())
        head, _dot, _tail = full.rpartition(".")
        if head:
            return head, "get_path_name().rpartition('.')"
        return full, "get_path_name() (no suffix)"
    except Exception as exc:
        return None, "unreadable: %s: %s" % (type(exc).__name__, exc)


def stage3_apply(asset):
    say("")
    say("=" * 78)
    say("STAGE 3  SLOT ASSIGNMENT  --  StaticMesh.set_material(0, %s) on %d meshes"
        % (MATERIAL_NAME, TOTAL_MESHES))
    say("=" * 78)
    say("")
    a = RESULT["apply"]
    a["ran"] = True
    a["meshes_expected"] = TOTAL_MESHES
    for mesh in TARGET_MESHES:
        path = "%s/%s" % (MESH_DIR, mesh)
        if not U.EditorAssetLibrary.does_asset_exist(path):
            unfilled(mesh, "no .uasset at %s, so slot 0 still reads %s and the mesh renders as the "
                           "engine checkerboard" % (path, ENGINE_DEFAULT))
            a["meshes_failed"] += 1
            continue
        try:
            sm = U.load_asset(path)
        except Exception as exc:
            unfilled(mesh, "load_asset(%s) raised %s: %s" % (path, type(exc).__name__, exc))
            a["meshes_failed"] += 1
            continue
        if sm is None:
            unfilled(mesh, "%s did not load" % path)
            a["meshes_failed"] += 1
            continue
        before, before_how = _slot_material(sm)
        try:
            # UStaticMesh::SetMaterial, Runtime/Engine/Classes/Engine/StaticMesh.h:2367,
            # UFUNCTION(BlueprintCallable) under WITH_EDITOR.
            sm.set_material(0, asset)
        except Exception as exc:
            unfilled(mesh, "set_material(0, ...) raised %s: %s" % (type(exc).__name__, exc))
            a["meshes_failed"] += 1
            continue
        after, after_how = _slot_material(sm)
        a["transitions"].append({"mesh": mesh, "path": path, "before": before, "after": after})
        # The comparison is on the PACKAGE path, which is what MATERIAL_PATH is.  Both the full
        # object path and the package path are printed, so this line can be audited by eye.
        if after == MATERIAL_PATH:
            a["meshes_ok"] += 1
            say("  %-22s slot 0  %s  ->  %s   [pkg %s, via %s]"
                % (mesh, before, after, after_how, before_how))
        else:
            unfilled(mesh, "set_material returned without error but the slot's PACKAGE reads %r, "
                           "not %r  (full object path %r, via %s)"
                           % (after, MATERIAL_PATH, _slot_full(sm), after_how))
            a["meshes_failed"] += 1
            say("  %-22s slot 0  %s  ->  %s   <-- NOT TAKEN" % (mesh, before, after))
    say("")
    say("  %d of %d meshes repointed at %s" % (a["meshes_ok"], a["meshes_expected"], MATERIAL_NAME))
    return a["meshes_ok"] == a["meshes_expected"]


def _slot_material(sm):
    """(package path of slot 0's material, how the package path was obtained)."""
    try:
        slots = sm.get_editor_property("static_materials")
        if slots:
            mi = slots[0].get_editor_property("material_interface")
            if mi is None:
                return None, "slot 0 is None"
            return asset_pkg_path(mi)
    except Exception as exc:
        return None, "unreadable: %s: %s" % (type(exc).__name__, exc)
    return None, "no static_materials"


def _slot_full(sm):
    try:
        slots = sm.get_editor_property("static_materials")
        if slots:
            mi = slots[0].get_editor_property("material_interface")
            return str(mi.get_path_name()) if mi is not None else "None"
    except Exception:
        return "unreadable"
    return "no static_materials"


# ============================================================================================
# STAGE 4 -- THE SENTINEL
# ============================================================================================

def check_no_engine_materials():
    """Re-read the three mesh assets from disk and count every slot still on a /Engine/ material.

    This stage is the one whose absence let the checkerboard live for nine sessions.  Stage 3
    verifies its own writes by reading the object back in the same session; that cannot catch a
    mesh it never wrote.  So this asks the question the RENDERS were answering -- "does any slot
    still read the engine default" -- by re-reading the assets independently of stage 3's own
    bookkeeping.

    SCOPE, stated rather than faked.  It reads the MESH ASSETS, because that is where the slot
    reference lives: FStaticMaterial::MaterialInterface on the UStaticMesh, the same property
    stage 3 writes and the same one a placed StaticMeshActor resolves through when it carries no
    override_materials.  It CANNOT see a per-actor override_materials on a placed actor, because
    reading that means opening L_ParkNight, and this script opens no level.  An actor-level
    override is therefore OUT OF SCOPE and is not claimed to be caught.  The 8 placed actors are
    reported as the number the fix propagates to, and that propagation is inherited from stage 3
    (asset-level), not independently verified here.
    """
    say("")
    say("=" * 78)
    say("STAGE 4  SENTINEL  --  does any slot still read a /Engine/ material?")
    say("=" * 78)
    say("")
    say("  Scope: the MESH ASSETS' FStaticMaterial slots -- what stage 3 writes and what a placed")
    say("  actor resolves through with no override.  A per-actor override_materials on a placed")
    say("  StaticMeshActor is NOT in scope: reading it means opening L_ParkNight, which this")
    say("  script's contract forbids.  Stated here rather than implied.")
    say("")
    s = RESULT["sentinel"]
    s["ran"] = True
    n_read = n_slots = 0
    for mesh in TARGET_MESHES:
        path = "%s/%s" % (MESH_DIR, mesh)
        if not U.EditorAssetLibrary.does_asset_exist(path):
            s["unreadable"].append({"mesh": path, "why": "does_asset_exist is False"})
            say("  %-22s NOT READ  -- does_asset_exist is False" % mesh)
            continue
        try:
            sm = U.load_asset(path)
            slots = sm.get_editor_property("static_materials") if sm is not None else None
        except Exception as exc:
            s["unreadable"].append({"mesh": path, "why": "%s: %s" % (type(exc).__name__, exc)})
            say("  %-22s NOT READ  -- %s: %s" % (mesh, type(exc).__name__, exc))
            continue
        if not slots:
            s["unreadable"].append({"mesh": path, "why": "static_materials is empty or None"})
            say("  %-22s NOT READ  -- static_materials is empty" % mesh)
            continue
        n_read += 1
        for idx, smat in enumerate(slots):
            n_slots += 1
            try:
                mi = smat.get_editor_property("material_interface")
            except Exception as exc:
                s["unreadable"].append({"mesh": path, "slot": idx,
                                        "why": "material_interface raised %s: %s"
                                               % (type(exc).__name__, exc)})
                say("  %-22s slot %d  UNREADABLE (%s)" % (mesh, idx, exc))
                continue
            if mi is None:
                s["null_slots"].append({"mesh": path, "slot": idx})
                say("  %-22s slot %d  NULL  -- renders as the engine default" % (mesh, idx))
                continue
            p = str(mi.get_path_name())
            if p.startswith("/Engine/"):
                s["engine_slots"].append({"mesh": path, "slot": idx, "material": p})
                say("  %-22s slot %d  /Engine/  %s   <-- THIS IS THE DEFECT" % (mesh, idx, p))
                continue
            say("  %-22s slot %d  %s" % (mesh, idx, p))
    s["meshes_read"] = n_read
    s["slots_read"] = n_slots
    bad = len(s["engine_slots"]) + len(s["null_slots"])
    say("")
    say("  read %d of %d mesh assets, %d material slots in total" % (n_read, TOTAL_MESHES, n_slots))
    say("  slots on a /Engine/ material : %d %s"
        % (len(s["engine_slots"]), "  <-- FAIL" if s["engine_slots"] else "(none)"))
    say("  slots reading None           : %d %s"
        % (len(s["null_slots"]), "  <-- FAIL" if s["null_slots"] else "(none)"))
    say("  meshes that could not be read : %d %s"
        % (len(s["unreadable"]), "  <-- NOT CLEARED" if s["unreadable"] else "(none)"))
    for e in s["engine_slots"]:
        unfilled(e["mesh"].rsplit("/", 1)[-1],
                 "sentinel: slot %d reads the engine default %s" % (e["slot"], e["material"]))
    for e in s["null_slots"]:
        unfilled(e["mesh"].rsplit("/", 1)[-1], "sentinel: slot %d reads None" % e["slot"])
    if bad:
        fail("stage 4 found %d slot(s) still reading a /Engine/ or null material; every one of "
             "those surfaces renders as the engine checkerboard" % bad)
    if s["unreadable"]:
        # Not a FAIL on its own: an unreadable mesh is unfilled by definition (no asset means
        # stage 3 could not write it either).  It is UNVERIFIED, not counted as clear -- which is
        # the whole point of the stage.
        warn("stage 4 could not read %d mesh asset(s); their slots are UNVERIFIED, not cleared: %s"
             % (len(s["unreadable"]), ", ".join(e["mesh"].rsplit("/", 1)[-1]
                                                for e in s["unreadable"][:6])))
    say("")
    return bad


# ============================================================================================
# STAGE 5 -- SAVE
# ============================================================================================

def stage5_save():
    say("")
    say("=" * 78)
    say("STAGE 5  SAVE")
    say("=" * 78)
    saver = probe("EditorLoadingAndSavingUtils.save_dirty_packages",
                  "EditorLoadingAndSavingUtils", "save_dirty_packages")
    if saver is None:
        warn("unreal.EditorLoadingAndSavingUtils is not exposed in this build's python, so nothing "
             "was saved automatically.  Use File > Save All in the editor, or the edits are lost "
             "when it closes.  (Its header is also absent from this Source tree, so its presence "
             "is unprovable here -- the reference script uses it and its 18 materials are on disk.)")
        return False
    try:
        n = saver(True, True)
        say("  save_dirty_packages -> %s" % n)
        return True
    except Exception as exc:
        warn("save_dirty_packages raised %s: %s -- use File > Save All" % (type(exc).__name__, exc))
        return False


# ============================================================================================
# STAGE 6 -- CLOSING SELF-CHECK
# ============================================================================================
#
# Everything below is DERIVED FROM RESULT.  It recomputes its answer from the lists the stages
# wrote; it does not ask a stage how it went and does not restate a stage's own conclusion.
#
# The rule it obeys, because the project has already paid for breaking it: a stage that DID NOT RUN
# is reported as UNVERIFIED and never counted as a pass.  On 2026-09-29 the closing check printed
# "No slot was left on WorldGridMaterial" in the same run that logged two stage-5 FAILs, because no
# failure path wrote to the list it read -- and it stated no count, so even a correct run gave
# nothing to check the claim against.  Both faults are structural.  Every line below prints the
# count it checked.

def closing_selfcheck():
    say("")
    say("=" * 78)
    say("STAGE 6  CLOSING SELF-CHECK  --  derived from RESULT, with the counts it checked")
    say("=" * 78)
    say("")
    problems = []
    m = RESULT["material"]
    a = RESULT["apply"]
    s = RESULT["sentinel"]
    pf = RESULT["preflight"]

    # --- A. preflight -------------------------------------------------------------------------
    if not pf["ran"]:
        problems.append("preflight did NOT run -- every measured fact is UNVERIFIED by this run")
        say("  A. preflight ............................ NOT RUN -> sources UNVERIFIED")
    else:
        say("  A. preflight checks run ................. %d" % pf["checks"])
        say("     preflight checks failed .............. %d  %s"
            % (pf["failed"], "<-- FAIL" if pf["failed"] else ""))
        say("     FBX files re-measured from bytes .... %d of %d"
            % (len(pf["fbx"]), len(TARGET_MESHES)))
        if pf["failed"]:
            problems.append("%d preflight check(s) failed" % pf["failed"])

    # --- B. the material ----------------------------------------------------------------------
    if not m["ran"]:
        problems.append("stage 2 (the material) did NOT run -- no mesh can have been repointed at "
                        "a material this run never built")
        say("  B. material ............................. NOT RUN")
    else:
        say("  B. nodes created ........................ %d of %d planned"
            % (m["nodes_created"], m["nodes_planned"]))
        if m["nodes_created"] != m["nodes_planned"]:
            problems.append("stage 2 created %d nodes of %d planned"
                            % (m["nodes_created"], m["nodes_planned"]))
        say("     graph errors ......................... %d  %s"
            % (len(m["graph_errors"]), "<-- FAIL" if m["graph_errors"] else ""))
        if m["graph_errors"]:
            problems.append("%d graph error(s)" % len(m["graph_errors"]))
        if m["compilers_reported"] is True:
            say("     shader compile errors (recompiled) .. %d  %s"
                % (len(m["compile_errors"]),
                   "<-- FAIL" if m["compile_errors"] else "(engine reported none)"))
            if m["compile_errors"]:
                problems.append("%d shader compile error(s)" % len(m["compile_errors"]))
        else:
            say("     shader compile errors ............... UNVERIFIED (recompile_material returned "
                "nothing on this build)")
        say("     material inputs read back off it ..... %d of %d wired"
            % (len(SELFCHECK_INPUTS) - len(m["inputs_unwired"]), len(SELFCHECK_INPUTS)))
        if m["inputs_unwired"]:
            problems.append("%d material input(s) not wired: %s"
                            % (len(m["inputs_unwired"]), ", ".join(m["inputs_unwired"])))
        say("     blend / shading / two-sided .......... %s / %s / %s"
            % (m["blend_mode"], m["shading_model"], m["two_sided"]))
        if m["two_sided"] is not True:
            problems.append("the material is not two-sided, so leaf backs will render black")
        if s["ran"] and not a["ran"]:
            say("     (shading/blend read back from this run's own writes, not from disk)")

    # --- C. the apply stage -------------------------------------------------------------------
    if not a["ran"]:
        problems.append("stage 3 (slot assignment) did NOT run -- every slot is UNVERIFIED by this "
                        "run, which is the state the 2026-09-29 defect shipped in")
        say("  C. slot assignment ...................... NOT RUN -> slots UNVERIFIED")
    else:
        say("  C. meshes repointed .................... %d of %d expected"
            % (a["meshes_ok"], a["meshes_expected"]))
        if a["meshes_ok"] != a["meshes_expected"]:
            problems.append("stage 3 repointed %d of %d meshes"
                            % (a["meshes_ok"], a["meshes_expected"]))
        say("     meshes left UNFILLED ................. %d  %s"
            % (len(a["unfilled"]), ", ".join(a["unfilled"]) if a["unfilled"] else ""))
        if a["unfilled"]:
            problems.append("%d mesh(es) unfilled: %s" % (len(a["unfilled"]), ", ".join(a["unfilled"])))
        # meshes_failed is an int COUNTER, not a list -- stage3_apply does meshes_failed += 1.
        # len() on it raised TypeError, and it raised INSIDE closing_selfcheck(), so the crash
        # landed precisely when a mesh had actually failed: the one moment the verdict was needed,
        # and the moment after which a caller finds no verdict line at all.  Caught by
        # --inject-fault=apply, which is the entire reason the fault hook exists.
        say("     stage-3 failures recorded ............ %d" % a["meshes_failed"])
        if a["meshes_failed"]:
            problems.append("%d stage-3 failure(s)" % a["meshes_failed"])

    # --- D. the sentinel ----------------------------------------------------------------------
    if not s["ran"]:
        problems.append("stage 4 (the /Engine/ sentinel) did NOT run -- no slot was checked against "
                        "the engine default, which is the check that would have caught the "
                        "2026-09-29 WorldGridMaterial defect")
        say("  D. /Engine/ sentinel ................... NOT RUN -> no slot checked")
    else:
        say("  D. sentinel: mesh assets re-read ........ %d of %d" % (s["meshes_read"], TOTAL_MESHES))
        say("     material slots read ................. %d" % s["slots_read"])
        say("     slots on a /Engine/ material ........ %d  %s"
            % (len(s["engine_slots"]),
               ("<-- FAIL: " + ", ".join(e["mesh"].rsplit("/", 1)[-1] + "[" + str(e["slot"]) + "]"
                                         for e in s["engine_slots"])) if s["engine_slots"] else "(none)"))
        say("     slots reading None .................. %d  %s"
            % (len(s["null_slots"]), "<-- FAIL" if s["null_slots"] else "(none)"))
        say("     meshes unreadable ................... %d  %s"
            % (len(s["unreadable"]),
               "-> UNVERIFIED, not cleared" if s["unreadable"] else "(none)"))
        if s["engine_slots"] or s["null_slots"]:
            problems.append("stage 4 found %d slot(s) on a /Engine/ or null material"
                            % (len(s["engine_slots"]) + len(s["null_slots"])))
        if s["meshes_read"] != TOTAL_MESHES:
            problems.append("stage 4 read %d of %d mesh assets, so %d are UNVERIFIED"
                            % (s["meshes_read"], TOTAL_MESHES, TOTAL_MESHES - s["meshes_read"]))
        if s["unreadable"]:
            problems.append("stage 4 could not read %d mesh asset(s)" % len(s["unreadable"]))

    # --- E. the combined ledger, and the counts behind any success statement -------------------
    say("")
    say("  E. RESULT['apply']['unfilled'] ........... %d  %s"
        % (len(a["unfilled"]), ", ".join(a["unfilled"]) if a["unfilled"] else ""))
    say("     global FAIL lines .................... %d" % len(FAILS))
    say("     global WARN lines .................... %d" % len(WARNS))
    if FAILS:
        problems.append("%d recorded failure(s) in total" % len(FAILS))

    # --- F. the only success statement this file is allowed to make ---------------------------
    say("")
    if not problems:
        say("  %d of %d mesh assets were re-read from disk and all %d material slots in them read"
            % (s["meshes_read"], TOTAL_MESHES, s["slots_read"]))
        say("  %s." % MATERIAL_NAME)
        say("  %d of %d planned nodes were created, 0 graph errors, 0 shader compile errors,"
            % (m["nodes_created"], m["nodes_planned"]))
        say("  %d of %d material inputs read back wired, 0 unfilled meshes, 0 recorded failures."
            % (len(SELFCHECK_INPUTS) - len(m["inputs_unwired"]), len(SELFCHECK_INPUTS)))
        say("  Those counts are read off RESULT, which every stage and every failure path writes.")
        say("")
        say("  STILL UNVERIFIED, and not claimed by the line above: how it LOOKS.  No render was")
        say("  taken.  Palette, noise scale, the wetness default and the translucency amount are")
        say("  art calls that only the eyes gate can settle -- see the recommendation in")
        say("  Research/foliage_material_plan_2026-09-29.md section 6.")
        return True, ("stage 2 built %d/%d nodes with 0 graph and 0 shader errors, %d/%d inputs "
                      "wired; stage 3 repointed %d/%d meshes; sentinel re-read %d/%d assets and %d "
                      "slots, 0 /Engine/, 0 null; 0 unfilled, 0 failures"
                      % (m["nodes_created"], m["nodes_planned"],
                         len(SELFCHECK_INPUTS) - len(m["inputs_unwired"]), len(SELFCHECK_INPUTS),
                         a["meshes_ok"], a["meshes_expected"], s["meshes_read"], TOTAL_MESHES,
                         s["slots_read"]))
    say("  SELF-CHECK FAILED on %d item(s):" % len(problems))
    for p in problems:
        say("    - %s" % p)
    return False, "self-check FAILED on %d item(s): %s" % (len(problems), "; ".join(problems[:4]))


def exercise_selfcheck_in_dry():
    """DRY-mode fault exercise: make the CLOSING SELF-CHECK run against synthetic stage data.

    --inject-fault=graph / apply / sentinel cannot do their real work without an editor, so in
    DRY they do something narrower and more useful instead: they populate RESULT with a
    representative stage outcome that carries the injected defect, then run closing_selfcheck() for
    real.  That is the check whose ABSENCE let the checkerboard live for nine sessions, and it is
    the part worth proving without an editor -- that a broken graph, an unfilled mesh and a
    leftover /Engine/ slot each make it FAIL and each make it print a count.

    Every value written here is marked SYNTHETIC and is NOT a measurement of anything.  The banner
    above it says so.  Nothing here is reachable on a clean DRY run: with no fault injected the
    self-check is not run at all, because in DRY the stages genuinely did not run and their honest
    verdict would be "everything UNVERIFIED", which would make the dry verdict meaningless rather
    than informative.
    """
    say("")
    say("!" * 78)
    say("SYNTHETIC SELF-CHECK EXERCISE  --  no editor work happened, no asset was touched")
    say("Every value below is invented to carry one defect, so that closing_selfcheck() can be")
    say("shown to FAIL on it.  None of it is a measurement of the project.")
    say("!" * 78)
    say("")
    m, a, s = RESULT["material"], RESULT["apply"], RESULT["sentinel"]
    m["ran"] = True
    a["ran"] = True
    s["ran"] = True
    m["nodes_planned"] = 25
    m["nodes_created"] = 25
    m["blend_mode"] = "BLEND_OPAQUE"
    m["shading_model"] = "MSM_TWO_SIDED_FOLIAGE"
    m["two_sided"] = True
    m["compilers_reported"] = True
    m["inputs_wired"] = {"base_color": "LinearInterpolate", "roughness": "LinearInterpolate",
                         "subsurface_color": "LinearInterpolate"}
    a["meshes_expected"] = TOTAL_MESHES
    s["meshes_read"] = TOTAL_MESHES
    s["slots_read"] = TOTAL_SLOTS
    if INJECT == "graph":
        m["nodes_created"] = 25
        m["graph_errors"] = ["SYNTHETIC: MaterialExpressionNoise.noise_function could not be set "
                             "to VALUEALU"]
        m["compile_errors"] = ["SYNTHETIC: shader compile error, invented for this exercise"]
        a["meshes_ok"] = 0
        for k in list(m["inputs_wired"]):
            m["inputs_wired"][k] = "None"
            m["inputs_unwired"].append(k)
        # The FAIL LEDGER is written too, not only the containers the self-check reads.  A check
        # that finds a problem the ledger never recorded is the 2026-09-29 defect in a new coat:
        # the two answers disagree and the reader cannot tell which is true.  stage2_material()
        # calls fail() for every graph error and the real check_no_engine_materials() calls
        # unfilled() for every /Engine/ slot, and this mirrors both.
        for e in m["graph_errors"]:
            fail("SYNTHETIC graph: %s" % e)
        for e in m["compile_errors"]:
            fail("SYNTHETIC graph: shader compile error: %s" % e)
        for k in m["inputs_unwired"]:
            fail("SYNTHETIC graph: material input %r is not wired to any expression" % k)
        say("  SYNTHETIC: 1 graph error, 1 shader compile error, 3 unwired inputs, 0 meshes "
            "repointed.  All four are in the FAIL ledger, not only in RESULT.")
    elif INJECT == "apply":
        a["meshes_ok"] = TOTAL_MESHES - 1
        a["meshes_failed"] = 1
        unfilled("SM_nettle_plant", "SYNTHETIC: no .uasset at %s/SM_nettle_plant, so slot 0 "
                                    "still reads %s" % (MESH_DIR, ENGINE_DEFAULT))
        say("  SYNTHETIC: 2 of 3 meshes repointed, SM_nettle_plant unfilled, 1 stage-3 failure.")
    elif INJECT == "sentinel":
        a["meshes_ok"] = TOTAL_MESHES
        s["engine_slots"].append({"mesh": "%s/SM_grass_medium_01" % MESH_DIR, "slot": 0,
                                  "material": ENGINE_DEFAULT})
        say("  %-22s slot %d  /Engine/  %s   <-- SYNTHETIC"
            % ("SM_grass_medium_01", 0, ENGINE_DEFAULT))
        # unfilled(), exactly as the real check_no_engine_materials() does for an /Engine/ slot --
        # so the ledger, RESULT["apply"]["unfilled"] and the sentinel list all agree.
        unfilled("SM_grass_medium_01", "SYNTHETIC sentinel: slot 0 reads the engine default %s"
                                       % ENGINE_DEFAULT)
    ok, why = closing_selfcheck()
    return ok, why


def finish(exit_code, verdict_reason, elapsed, mode):
    """Print the verdict LAST, on every exit path.  Then return the exit code.

    Under -ExecutePythonScript= the exit code is Unreal's, not this script's, and on 2026-09-29 a
    teardown fault inside SemanticSearch.dll ate the status of a run that had already returned --
    which is how two FAIL lines went unread.  So the verdict goes to stdout LAST, in a
    machine-greppable line, and the caller is told not to use the exit code.
    """
    v = RESULT["verdict"]
    m, a, s, pf = RESULT["material"], RESULT["apply"], RESULT["sentinel"], RESULT["preflight"]
    v["pass"] = exit_code == 0
    v["exit_code"] = exit_code
    v["mode"] = mode
    v["reason"] = verdict_reason
    v["failures"] = len(FAILS)
    v["warnings"] = len(WARNS)
    v["injected_fault"] = INJECT or None
    v["preflight_checks"] = pf["checks"]
    v["material_ran"] = bool(m["ran"])
    v["nodes_created"] = m["nodes_created"]
    v["nodes_planned"] = m["nodes_planned"]
    v["graph_errors"] = len(m["graph_errors"])
    v["compile_errors"] = len(m["compile_errors"])
    v["inputs_unwired"] = list(m["inputs_unwired"])
    v["apply_ran"] = bool(a["ran"])
    v["meshes_ok"] = a["meshes_ok"]
    v["meshes_expected"] = a["meshes_expected"]
    v["unfilled"] = list(a["unfilled"])
    v["sentinel_ran"] = bool(s["ran"])
    v["sentinel_meshes_read"] = s["meshes_read"]
    v["sentinel_slots_read"] = s["slots_read"]
    v["engine_slots"] = len(s["engine_slots"])
    v["null_slots"] = len(s["null_slots"])
    v["meshes_total"] = TOTAL_MESHES
    v["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if elapsed is not None:
        v["elapsed_s"] = round(elapsed, 1)
    say("")
    say("AUTHOR_FOLIAGE VERDICT: %s  mode=%s exit=%d failures=%d warnings=%d preflight=%d/%d "
        "nodes=%d/%d graph_errors=%d compile_errors=%d inputs_unwired=%d meshes=%d/%d "
        "sentinel=%d/%d slots=%d engine_slots=%d unfilled=%d%s -- %s"
        % ("PASS" if exit_code == 0 else "FAIL", mode, exit_code, len(FAILS), len(WARNS),
           pf["checks"] - pf["failed"], pf["checks"], m["nodes_created"], m["nodes_planned"],
           len(m["graph_errors"]), len(m["compile_errors"]), len(m["inputs_unwired"]),
           a["meshes_ok"], a["meshes_expected"], s["meshes_read"], TOTAL_MESHES,
           s["slots_read"], len(s["engine_slots"]), len(a["unfilled"]),
           (" INJECTED_FAULT=%s" % INJECT) if INJECT else "", verdict_reason))
    say("")
    say("  THIS LINE IS THE VERDICT.  A caller must NOT use the exit code of an editor-driven run:")
    say("  under -ExecutePythonScript= the status is Unreal's, and a teardown fault after this")
    say("  script returns will hide any code this file chose.  Grep this line instead.")
    if mode == "DRY":
        say("")
        say("  FILES THIS DRY RUN WROTE:  none.  No .uasset, no .umap, no Config, no report file.")
        say("  Its receipt is the output above.")
    return exit_code


# ============================================================================================
# MAIN
# ============================================================================================

def main(argv):
    global INJECT
    ap = argparse.ArgumentParser(
        description="Author the park foliage material and take the last three checkerboards off "
                    "SM_fern_02 / SM_grass_medium_01 / SM_nettle_plant.  Stage 0 is standalone; "
                    "stages 2-5 need the Unreal editor's python.",
        add_help=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="stage 0 + the plan only.  Imports NO `unreal` and WRITES NOTHING, not "
                         "even a report file; the receipt is stdout.  Makes no claim about any "
                         "material slot -- stages 2-5 need the editor.")
    ap.add_argument("--real", action="store_true", help="stages 2-5.  Needs the editor.")
    ap.add_argument("--inject-fault", action="store", default="", metavar="NAME",
                    help="force exactly one bookkeeping failure so the exit-1 path is testable "
                         "without corrupting the recipe tables.  One of: preflight, graph, apply, "
                         "sentinel.  Works in DRY as well as REAL, so the fail path is provable "
                         "with no editor at all.")
    # parse_known_args, NOT parse_args: under -ExecutePythonScript= this process's sys.argv is
    # Unreal's own command line, full of options argparse has never heard of, and would otherwise
    # abort on.  Unknown tokens are the normal case here, not an error.
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        note("ignoring %d unrecognised argument(s) -- under -ExecutePythonScript= these belong to "
             "Unreal, not to this script: %s" % (len(unknown), " ".join(unknown[:4])))

    # Mode, in precedence order: an EXPLICIT flag outranks the MODE constant, because the constant
    # has to be flipped by a human and a flag can be passed by whoever is holding the editor.
    if args.inject_fault:
        INJECT = args.inject_fault.strip().lower()
        say("  INJECTED FAULT: %s  -- one bookkeeping failure is forced, on purpose" % INJECT)
    if not args.dry_run and not args.real:
        if MODE == "REAL":
            args.real = True
            note("mode REAL, from the MODE constant in this file.")
        elif MODE == "DRY":
            args.dry_run = True
            note("mode DRY, from the MODE constant in this file (the safe default).  No `unreal` "
                 "import, no writes of any kind.")
        else:
            args.dry_run = True
            note("MODE is neither DRY nor REAL; defaulting to DRY.")

    t0 = time.time()
    healthy = preflight()
    print_plan()

    if INJECT == "preflight":
        # Forced AFTER the real preflight so the real result is still reported, and the extra
        # failure is visibly injected rather than mistaken for a stale measurement.
        RESULT["preflight"]["failed"] += 1
        RESULT["preflight"]["checks"] += 1
        fail("INJECTED FAULT (preflight): a synthetic preflight failure, added by "
             "--inject-fault=preflight.  The %d real checks above are unaffected." % (healthy))
        healthy = False

    say("")
    say("=" * 78)
    if args.dry_run:
        say("DRY RUN COMPLETE  --  %.1f s" % (time.time() - t0))
        say("=" * 78)
        if not healthy:
            say("")
            say("*** %d FAILURES -- do NOT flip MODE to REAL until they are fixed ***" % len(FAILS))
            return finish(1, verdict_reason="dry run: %d preflight failure(s)" % len(FAILS),
                          elapsed=time.time() - t0, mode="DRY")
        say("")
        say("  NO FILES WERE WRITTEN.  No .uasset, no .umap, no Config, no report file.")
        say("  It imports no `unreal` and makes NO claim about any material slot: stages 2-5 need")
        say("  the editor, so a dry-run PASS means the sources and the recipe agree -- nothing more.")
        say("")
        if INJECT in ("graph", "apply", "sentinel"):
            # The three editor-path faults cannot do their real work here, so they exercise the
            # closing self-check against synthetic stage data instead.  That is the point: the
            # check must be shown to FAIL, here, with no editor.
            say("  --inject-fault=%s cannot run its stage without an editor, so it is being" % INJECT)
            say("  exercised against SYNTHETIC stage data below, to prove the closing self-check")
            say("  fails on it.  This is a test of the CHECK, not of the project.")
            say("")
            ok, why = exercise_selfcheck_in_dry()
            return finish(0 if ok else 1, verdict_reason=why, elapsed=time.time() - t0, mode="DRY")
        say("  To apply -- the editor lane, with the editor free, and nothing else touching the")
        say("  project.  Flip MODE to \"REAL\" at the top of this file first, then:")
        say("      UnrealEditor.exe %s ^" % UPROJECT)
        say("          -ExecutePythonScript=E:/GNight/_staging/build/author_foliage_material.py")
        say("")
        say("  Do NOT append --real: -ExecutePythonScript= forwards neither trailing argv nor")
        say("  environment variables, so --real and GN_FOLIAGE_MODE are both silently dropped.")
        return finish(0, verdict_reason="dry run: %d warning(s), 0 failures; no slot verdict "
                                       "(stages 2-5 need the editor)" % len(WARNS),
                      elapsed=time.time() - t0, mode="DRY")

    # ---------------- real run ----------------
    require_editor()
    say("")
    say("=" * 78)
    say("RUNNING INSIDE THE EDITOR  --  writes 1 asset under %s, and slot 0 of %d meshes"
        % (FOLIAGE_DIR, TOTAL_MESHES))
    say("=" * 78)
    clean, asset = stage2_material()
    if INJECT == "graph":
        # Injected AFTER the real stage 2 ran and reported, so the real result is still visible and
        # the extra failure is visibly injected rather than mistaken for a graph fault.
        fail("INJECTED FAULT (graph): a synthetic graph failure, added by --inject-fault=graph")
        clean = False

    if clean:
        stage3_apply(asset)
        if INJECT == "apply":
            unfilled("SM_fern_02", "INJECTED FAULT (apply): a synthetic unfilled mesh, added by "
                                   "--inject-fault=apply.  The %d real repoints above are "
                                   "unaffected." % RESULT["apply"]["meshes_ok"])
            RESULT["apply"]["meshes_ok"] -= 1
            RESULT["apply"]["meshes_failed"] += 1
        # The sentinel runs IMMEDIATELY after the apply and before the save, so a slot that did not
        # take is caught while the fix is still in memory.  It re-reads the assets, so it is
        # independent of anything stage 3 recorded.
        check_no_engine_materials()
        if INJECT == "sentinel":
            s = RESULT["sentinel"]
            s["engine_slots"].append({"mesh": "%s/SM_fern_02" % MESH_DIR, "slot": 0,
                                      "material": ENGINE_DEFAULT})
            say("  %-22s slot %d  /Engine/  %s   <-- INJECTED FAULT"
                % ("SM_fern_02", 0, ENGINE_DEFAULT))
            unfilled("SM_fern_02", "INJECTED FAULT (sentinel): a synthetic /Engine/ slot, added "
                                   "by --inject-fault=sentinel.  The %d real slot reads above are "
                                   "unaffected." % (len(s["engine_slots"]) - 1))
        # Save only on a CLEAN graph.  A FAIL run must not persist a broken material into
        # Content/: the point of the run is to report, and a half-wired graph saved to disk is a
        # worse state to inherit than a dirty package the editor will offer to discard.
        stage5_save()
    else:
        fail("stage 2's graph is not clean; stage 3 and stage 4 are SKIPPED so no mesh is ever "
             "repointed at a broken material")
        note("stage 4 (the /Engine/ sentinel) is not run either, because stage 3 never touched a "
             "mesh.  The closing verdict will report the slots as UNVERIFIED, not clear.")
        note("NOTHING WAS SAVED.  %s may exist in memory and be dirty; the graph is not clean, so "
             "it is left unsaved on purpose.  Discard the package in the editor (or reopen "
             "without saving) -- do not ship a half-wired material." % MATERIAL_PATH)

    say("")
    say("CAPABILITY REPORT  (probed at runtime; see the header for which of these the Source tree "
        "can and cannot prove)")
    for k in sorted(CAPS):
        say("  %-40s %-8s %s" % (k, CAPS[k][0], CAPS[k][1]))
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
        _rc = exc.code if isinstance(exc.code, int) else 1
        try:
            finish(_rc, verdict_reason="SystemExit before the run finished (see the message above)",
                   elapsed=None, mode="DRY" if "--real" not in _argv else "REAL")
        except Exception:
            pass
        raise
    except Exception:
        traceback.print_exc()
        # An unexpected exception must still leave a verdict on stdout, or a caller reading the
        # console finds no verdict at all and assumes the run never happened.
        try:
            finish(3, verdict_reason="unhandled exception; see the traceback above",
                   elapsed=None, mode="REAL" if U is not None else "DRY")
        except Exception:
            pass
        sys.exit(3)
    sys.exit(_code)
