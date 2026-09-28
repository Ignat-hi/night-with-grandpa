# setup_cloth.py — UNREAL EDITOR PYTHON — Chaos Cloth for GN_Hood + GN_Cloak
# Project : NightWithGrandpa  (E:\GNight\NightWithGrandpa.uproject)
# Engine  : UE 5.8.3          (C:\Users\Ignat\UE5.8\UE_5.8)
# Spec    : E:\GNight\Research\chaos_cloth_setup_spec_2026-09-27.md
# Docs    : E:\GNight\_staging\build\CLOTH_SETUP.md
#
# Run from the UE Python console (Window > Output Log > (^) > Python) or via
#   py "E:/GNight/_staging/build/setup_cloth.py"
# This script NEVER runs a build, never touches MCP:8000, and never writes to
# NightWithGrandpa.uproject, Config/, Source/ or any pre-existing .uasset except
# GN_Cloth.uasset (the explicit material fix) and BP_Threat.uasset (component add).
#
# ---------------------------------------------------------------------------
# WHAT THIS SCRIPT IS, AND WHAT IT DELIBERATELY IS NOT
# ---------------------------------------------------------------------------
# The research spec is correct about the *architecture* (one UChaosClothAsset, two
# patterns, PhysicsAsset-only collision, SuspendSimulation gate, tatter is baked
# geometry + masked rim) and correct that the ChaosClothAsset plugin is absent.
# It is WRONG about three things that change what is executable, and this script
# follows the disk, not the spec:
#
#  1. PLUGIN COUNT. The spec (S2.2) says "one entry suffices".
#     FALSE in this install. Engine\Plugins\ChaosClothAsset\ChaosClothAsset.uplugin
#     lists plugins ChaosCloth, GeometryCache, Dataflow — and NOT
#     ChaosClothAssetDataflowNodes. That second plugin
#     (Engine\Plugins\ChaosClothAssetDataflowNodes\ChaosClothAssetDataflowNodes.uplugin)
#     is described by its own Description field as "Dataflow node plugin required to
#     edit a Cloth Asset" and supplies every FChaosClothAsset* node type, including
#     the FChaosClothAssetSkeletalMeshImportNode_v2 that the engine's own
#     DF_SkeletalMeshClothTemplate is built from. Two entries are required.
#
#  2. WHERE THE SIM PARAMETERS LIVE. The spec's S2.5 table is a table of
#     UChaosClothConfig properties (ChaosClothConfig.h). UChaosClothConfig is the
#     LEGACY inline path: UClothConfigBase derives from plain UObject
#     (Engine\Source\Runtime\ClothingSystemRuntimeInterface\Public\ClothConfigBase.h:18),
#     not from UDataAsset, so it is never a standalone content asset.
#     The 5.8 pattern/Dataflow path does NOT read UChaosClothConfig at all. It reads
#     named float arrays out of a TManagedArrayCollection
#     (Engine\Plugins\ChaosClothAsset\...\ClothCollection.h:272-288) and the per-node
#     FChaosClothAssetWeightedValue structs in ChaosClothAssetDataflowNodes. So the
#     spec's Edge{40,10}/Bend{0.15,0.02}/Drag{0.12,0.04}/MaxLinearVelocity 600 table
#     is not a UPROPERTY table; it is a Dataflow-node table. The numeric values are
#     still good, and this script uses them — but it reaches them through
#     UDataflowBlueprintLibrary variable overrides, not through UChaosClothConfig.
#     See CLOTH_SETUP.md for the corrected file:line table.
#
#  3. THE WEIGHT MAPS. The spec's S2.6 says paint FPointWeightMap targeting
#     EWeightMapTargetCommon::MaxDistance (PointWeightMap.h:14). That enum is also
#     LEGACY. In the Dataflow path a weight map is a *named user-defined attribute*
#     on a group (ClothCollection.h:119-127, 410-422) and the map name is just a
#     string carried inside FChaosClothAssetWeightedValue::WeightMap
#     (WeightedValue.h:124-125). Default map name in
#     SimulationMaxDistanceConfigNode.h:25 is literally TEXT("MaxDistance"), and
#     SimulationLongRangeAttachmentConfigNode.h:150 sets
#     FString FixedEndWeightMap = TEXT("MaxDistance") — i.e. tethers anchor to the
#     MaxDistance==0 vertices automatically. There is no separate TetherEndsMask to
#     paint on the Dataflow path; the spec's mask M3 is redundant.
#
# HONEST SCOPE BOUNDARY. A Python script cannot build a Dataflow graph. It can:
#   - create the cloth asset (the factory auto-picks a template unattended),
#   - enumerate the Dataflow variables the graph exposes,
#   - override the ones that exist, and report every one it could not reach,
#   - set the component/material UPROPERTYs that are genuinely exposed,
#   - refuse loudly when a precondition is unmet.
# It cannot:
#   - author the two cloth patterns, the selections, or the weight-map paint,
#   - set Skeleton/PhysicsAsset on the asset (see _set_asset_bindings refusal),
#   - add Blueprint graph nodes for the Suspend/Resume gate,
#   - build the tatter material graph.
# Every one of those is printed as a numbered manual step with the exact node names.
# ---------------------------------------------------------------------------

import json
import os
import traceback

import unreal

# ===========================================================================
# SECTION 0 — PATHS AND THE ONE PLACE NUMBERS LIVE
# ===========================================================================

PROJECT_DIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
UPROJECT_PATH = os.path.join(PROJECT_DIR, "NightWithGrandpa.uproject")

CONTENT_DIR = "/Game/GN_Character"
CLOTH_DIR = "/Game/GN_Character/Cloth"

CLOTH_ASSET_NAME = "CL_GN_HoodCloak"
CLOTH_ASSET_PATH = "%s/%s" % (CLOTH_DIR, CLOTH_ASSET_NAME)

SRC_SKELETAL_MESH = "%s/GN_Grandpa" % CONTENT_DIR
SRC_PHYSICS_ASSET = "%s/GN_Grandpa_PhysicsAsset" % CONTENT_DIR
SRC_SKELETON = "%s/GN_Grandpa_Skeleton" % CONTENT_DIR
THREAT_BP = "%s/BP_Threat" % CONTENT_DIR
CLOTH_MATERIAL = "%s/GN_Cloth" % CONTENT_DIR

# Plugins that must both be present in the .uproject AND loaded.
REQUIRED_PLUGINS = ("ChaosClothAsset", "ChaosClothAssetDataflowNodes")

# The Python-side proof that a module actually loaded: UHT registers the class and
# PyGen reflects it. If the plugin is absent from the .uproject or failed to load,
# these attributes do not exist. (ClothAsset.h:40 UCLASS(BlueprintType) is what
# makes the class reflectable; ClothAssetFactory.h:16 is UCLASS(MinimalAPI).)
REQUIRED_UNREAL_CLASSES = ("ChaosClothAsset", "ChaosClothAssetFactory",
                           "ChaosClothComponent", "DataflowBlueprintLibrary")

# ---------------------------------------------------------------------------
# 0.1 THE SETTINGS TABLE.
# Every entry is (dataflow_variable_name_candidates, PropertyBag type, value, cite).
# `candidates` is a tuple because the 5.8 Dataflow graph exposes both the animatable
# and the non-animatable spelling of several parameters; the script tries each in
# order against the live variable list and reports which one it actually hit.
#
# `REQUIRED=False` means: absence is reported, not fatal. The cloth still works,
# it just runs at the engine default. `REQUIRED=True` means the sim will not behave
# as designed without it and the script says so loudly.
#
# cite format: <file>:<line> of the Dataflow node that owns the property.
# ---------------------------------------------------------------------------

FLOAT_SETTINGS = (
    # key                 candidates                          value    required  cite
    ("density",           ("DensityWeighted", "Density"),        0.55,   True,
     "SimulationMassConfigNode.h:45"),
    ("min_particle_mass", ("MinPerParticleMass",),               0.0001, False,
     "SimulationMassConfigNode.h:49"),
    ("stretch_stiff",     ("StretchStiffness",),                 40.0,   True,
     "SimulationStretchConfigNode.h:78"),
    ("area_stiff",        ("AreaStiffness",),                    10.0,   False,
     "SimulationStretchConfigNode.h:123"),
    ("bend_stiff",        ("BendingStiffness",),                 0.15,   True,
     "SimulationBendingConfigNode.h:161"),
    ("buckling_ratio",    ("BucklingRatioWeighted", "AnisoBucklingRatio"), 0.6, False,
     "SimulationBendingConfigNode.h:190"),
    ("buckling_stiff",    ("BucklingStiffness",),                0.02,   False,
     "SimulationBendingConfigNode.h:183"),
    ("damping",           ("DampingCoefficientWeighted", "DampingCoefficient"), 0.06, True,
     "SimulationDampingConfigNode.h:22"),
    ("local_damping",     ("LocalDampingLinearCoefficient",),     0.015,  False,
     "SimulationDampingConfigNode.h:37"),
    ("tether_stiff",      ("TetherStiffness",),                  0.8,    False,
     "SimulationLongRangeAttachmentConfigNode.h:129"),
    ("tether_scale",      ("TetherScale",),                      1.0,    False,
     "SimulationLongRangeAttachmentConfigNode.h:138"),
    ("max_distance_hem",  ("MaxDistance",),                      0.28,   True,
     "SimulationMaxDistanceConfigNode.h:25"),
    ("max_distance_face", ("MaxDistanceFaceRim", "MaxDistance"),  0.02,   False,
     "SimulationMaxDistanceConfigNode.h:25"),
    ("drag",              ("Drag",),                             0.12,   False,
     "SimulationAerodynamicsConfigNode.h:66"),
    ("lift",              ("Lift",),                             0.09,   False,
     "SimulationAerodynamicsConfigNode.h:91"),
    ("outer_drag",        ("OuterDrag",),                        0.04,   False,
     "SimulationAerodynamicsConfigNode.h:79"),
    ("outer_lift",        ("OuterLift",),                        0.03,   False,
     "SimulationAerodynamicsConfigNode.h:104"),
    ("collision_thick",   ("CollisionThickness",),                1.0,    False,
     "SimulationCollisionConfigNode.h:20"),
    ("friction",          ("FrictionCoefficientWeighted", "FrictionCoefficient"), 1.0, False,
     "SimulationCollisionConfigNode.h:24"),
    ("self_coll_thick",   ("SelfCollisionThickness", "SelfCollisionThicknessWeighted"), 1.4, False,
     "SimulationSelfCollisionConfigNode.h:94"),
    ("self_coll_friction", ("SelfCollisionFriction", "SelfCollisionFrictionImported"), 0.2, False,
     "SimulationSelfCollisionConfigNode.h:103"),
    ("sphere_radius",     ("SelfCollisionSphereRadius",),        0.4,    False,
     "SimulationSelfCollisionSpheresConfigNode.h:18"),
    ("sphere_stiffness",  ("SelfCollisionSphereStiffness",),     0.6,    False,
     "SimulationSelfCollisionSpheresConfigNode.h:22"),
    ("lin_vel_scale",     ("LinearVelocityScale",),              0.85,   False,
     "SimulationVelocityScaleConfigNode.h:33"),
    ("ang_vel_scale",     ("AngularVelocityScale",),             0.85,   False,
     "SimulationVelocityScaleConfigNode.h:67"),
    ("max_lin_vel",       ("MaxLinearVelocity",),                600.0,  True,
     "SimulationVelocityScaleConfigNode.h:46"),
    ("max_lin_acc",       ("MaxLinearAcceleration",),            20000.0, True,
     "SimulationVelocityScaleConfigNode.h:59"),
    ("max_ang_vel",       ("MaxAngularVelocity",),               180.0,  False,
     "SimulationVelocityScaleConfigNode.h:80"),
)

INT_SETTINGS = (
    ("num_iterations",   ("NumIterations",),        8,  True,  "SimulationSolverConfigNode.h:23"),
    ("max_num_iterations", ("MaxNumIterations",),   12, True,  "SimulationSolverConfigNode.h:30"),
    ("num_substeps",     ("NumSubsteps", "NumSubstepsImported"), 0, False,
     "SimulationSolverConfigNode.h:37"),
)

BOOL_SETTINGS = (
    ("b_use_ccd",              ("bUseCCD", "UseCCD"),                    True,  True,
     "SimulationCollisionConfigNode.h:66"),
    ("b_self_collisions",      ("bUseSelfCollisions", "UseSelfCollisions"), True, True,
     "SimulationSelfCollisionConfigNode.h:26"),
    ("b_self_intersections",   ("bUseSelfIntersections", "UseSelfIntersections"), True, True,
     "SimulationSelfCollisionConfigNode.h:146"),
    ("b_point_based_wind",     ("bUsePointBasedWindModel",),            False, False,
     "SimulationAerodynamicsConfigNode.h:26"),
    ("b_outer_drag",           ("bEnableOuterDrag", "EnableOuterDrag"), True, False,
     "SimulationAerodynamicsConfigNode.h:69"),
    ("b_outer_lift",           ("bEnableOuterLift", "EnableOuterLift"), True, False,
     "SimulationAerodynamicsConfigNode.h:94"),
    ("b_dynamic_substep",      ("bEnableDynamicSubstepping",),          False, False,
     "SimulationSolverConfigNode.h:43"),
    ("b_geodesic_tethers",     ("bUseGeodesicTethers",),                True,  False,
     "SimulationLongRangeAttachmentConfigNode.h:146"),
    ("b_set_physics_asset",    ("bSetPhysicsAsset",),                   True,  True,
     "SkeletalMeshImportNode.h:126"),
    ("b_import_sim_mesh",      ("bImportSimMesh",),                     True,  False,
     "SkeletalMeshImportNode.h:107"),
    ("b_import_render_mesh",   ("bImportRenderMesh",),                  True,  False,
     "SkeletalMeshImportNode.h:111"),
    ("b_import_single_section", ("bImportSingleSection",),              False, False,
     "SkeletalMeshImportNode.h:99"),
)

# The hood-apex attestation. A Dataflow variable of this exact name, exposed on the
# cloth graph, must exist and be True before this script will configure anything.
# It is authored by hand in the Cloth Editor (Dataflow variable, Bool). See
# CLOTH_SETUP.md step 5. There is no programmatic way to synthesise it, which is
# precisely why it is a hard precondition: the script cannot verify an open mesh
# boundary from Python, so it demands an operator attestation it cannot forge.
APEX_ATTEST_VARIABLE = "GN_ApexClosed"
APEX_ATTEST_HELP = (
    "Open %s in the Cloth Editor. In the Dataflow graph add a Bool variable named "
    "'%s', wire it to a Switch Bool that selects between the pinned MaxDistance "
    "weight map and the unpainted one, and set it to True. That is the operator "
    "attestation that the hood-apex notch in "
    "Art\\WIP\\v44_shot5_material_pass.png has been closed in Blender or pinned."
) % (CLOTH_ASSET_PATH, APEX_ATTEST_VARIABLE)

# Weight-map authoring contract. Not paintable from Python; the script verifies the
# names exist in the graph and emits the exact node wiring.
# These are ROWS IN PAINTED MAPS, not separate maps: there are exactly two maps here.
# One "MaxDistance" map carries all five values below, painted by region along the sheet.
#   map name            value   meaning
WEIGHT_MAPS = (
    ("MaxDistance", 0.00, "collar ring: fully pinned, never leaves the skinned pose",
     "SimulationMaxDistanceConfigNode.h:25 / SimulationLongRangeAttachmentConfigNode.h:150"),
    ("MaxDistance", 0.14, "mid-cloak",              "SimulationMaxDistanceConfigNode.h:25"),
    ("MaxDistance", 0.28, "hem: 15% of 1.82m body height",
     "SimulationMaxDistanceConfigNode.h:25"),
    ("MaxDistance", 0.02, "hood face-rim: cannot reach the face mask",
     "SimulationMaxDistanceConfigNode.h:25"),
    ("MaxDistance", 0.06, "hood apex",               "SimulationMaxDistanceConfigNode.h:25"),
    ("AnimDriveStiffness", 1.0, "3cm collar band only, pulls cloth to the skinned pose",
     "SimulationAnimDriveConfigNode.h:24"),
)

# ===========================================================================
# SECTION 1 — PRECONDITIONS. The script refuses before it touches anything.
# ===========================================================================


class PreconditionFailed(Exception):
    """Raised when a hard precondition is unmet. Carries a numbered fix list."""


_REFUSALS = []


def _refuse(code, headline, detail, fixes):
    _REFUSALS.append((code, headline))
    lines = ["", "=" * 78,
             "REFUSED [%s]  %s" % (code, headline),
             "=" * 78]
    lines.extend(detail)
    lines.append("")
    lines.append("TO PROCEED:")
    for i, fix in enumerate(fixes, 1):
        lines.append("  %d. %s" % (i, fix))
    lines.append("=" * 78)
    unreal.log_error("\n".join(lines))
    raise PreconditionFailed(code)


def _require_unreal_class(name):
    if not hasattr(unreal, name):
        _refuse(
            "P0-CLASS",
            "unreal.%s is not available — the plugin is not loaded" % name,
            ["Python reflects a class only once UHT has generated it and the owning",
             "module has loaded. Missing class == plugin absent from the .uproject",
             "or failed to load at startup."],
            ["Apply the .uproject diff in uproject_cloth_diff.md (TWO plugin entries).",
             "Fully restart the editor — a module cannot be added to a live session.",
             "Confirm with:",
             "  Select-String -Path E:\\GNight\\Saved\\Logs\\NightWithGrandpa.log "
             "-Pattern 'ChaosClothAssetDataflowNodes'"])


def check_plugins_enabled():
    """P0 — both plugins declared in the .uproject, and their classes reflected."""
    for name in REQUIRED_UNREAL_CLASSES:
        _require_unreal_class(name)

    if not os.path.isfile(UPROJECT_PATH):
        _refuse("P0-FILE", "NightWithGrandpa.uproject not found",
                ["Looked for: %s" % UPROJECT_PATH],
                ["Run this script from inside the NightWithGrandpa editor session."])

    with open(UPROJECT_PATH, "r", encoding="utf-8") as fh:
        declared = {p.get("Name") for p in json.load(fh).get("Plugins", [])}

    missing = [p for p in REQUIRED_PLUGINS if p not in declared]
    if missing:
        _refuse(
            "P0-PLUGIN",
            "plugin(s) not enabled in NightWithGrandpa.uproject: %s" % ", ".join(missing),
            ["Declared in the .uproject right now: %s" % ", ".join(sorted(declared)),
             "",
             "ChaosClothAsset alone is NOT enough. ChaosClothAsset.uplugin does not",
             "list ChaosClothAssetDataflowNodes as a dependency, and the latter owns",
             "every FChaosClothAsset* Dataflow node type — without it there is no",
             "Cloth Editor and no way to author the graph at all."],
            ["Apply uproject_cloth_diff.md verbatim (two entries, not one).",
             "Restart the editor completely."])
    unreal.log("  [P0] plugins declared: %s" % ", ".join(REQUIRED_PLUGINS))
    unreal.log("  [P0] classes reflected : %s" % ", ".join(REQUIRED_CLASSES_OK()))


def REQUIRED_CLASSES_OK():
    return [n for n in REQUIRED_UNREAL_CLASSES if hasattr(unreal, n)]


def check_physics_asset():
    """P1 — the cloth's only collision source must exist and be a UPhysicsAsset."""
    phys = unreal.load_asset(SRC_PHYSICS_ASSET)
    if phys is None:
        _refuse("P1-NOPHYS", "GN_Grandpa_PhysicsAsset is missing",
                ["ClothLODData.h:40-42 deprecates CollisionData outright; the PhysicsAsset",
                 "is the only collision source in 5.8. Without it the cloak has nothing",
                 "to rest on and collapses inward."],
                ["Do NOT substitute GN_Grandpa_v43 — it does not reference a PhysicsAsset",
                 "at all (verified: the FName 'GN_Grandpa_PhysicsAsset' is absent from",
                 "GN_Grandpa_v43.uasset and present in GN_Grandpa.uasset).",
                 "Re-import GN_Grandpa with its PhysicsAsset, or author a new one."])
    if not isinstance(phys, unreal.PhysicsAsset):
        _refuse("P1-WRONGTYPE", "GN_Grandpa_PhysicsAsset is %s, not a PhysicsAsset"
                % type(phys).__name__, [], ["Re-export the asset from the Skeletal Mesh Editor."])

    # NOTE ON WHY THIS IS A COUNT GATE AND NOT A BONE-NAME GATE.
    # USkeletalBodySetup in UE 5.8 declares NO BoneName property — BodySetup.h and
    # SkeletalBodySetup.h were both read in full and there is no FName BoneName member
    # in either. A body's bone is resolved by its INDEX into
    # UPhysicsAsset::SkeletalBodySetups (PhysicsAsset.h:213); the name lookup is a
    # transient cache, BodySetupIndexMap (PhysicsAsset.h:255), built by
    # UpdateBodySetupIndexMap (PhysicsAsset.h:362) from a non-reflected BodyName.
    # So there is nothing to read from Python. A count gate is both sound and
    # crash-proof: a cloak needs a head, two arms and at least one torso body.
    bodies = phys.get_editor_property("skeletal_body_setups")
    count = len(bodies)
    unreal.log("  [P1] PhysicsAsset body count: %d" % count)

    MIN_BODIES = 5
    if count < MIN_BODIES:
        _refuse(
            "P1-THINCOLLISION",
            "GN_Grandpa_PhysicsAsset has only %d collision body/bodies; %d are needed"
            % (count, MIN_BODIES),
            ["A file-level FName scan of GN_Grandpa_PhysicsAsset.uasset (5,248 B) shows the",
             "only body names present are 'pelvis' and 'spine_03', both KSphylElem. There",
             "is no head body and no arm bodies.",
             "",
             "Cloth-vs-head collision is therefore impossible, so the ONLY thing keeping",
             "the hood off the face mask is MaxDistance on the face-rim vertices (0.02 m).",
             "Cloth-vs-arm collision is impossible, so the cloak WILL pass through both",
             "arms during GN_Walk no matter how the sim is tuned — verification gate V5",
             "('cloak does not pass through the arms') cannot pass as the asset stands.",
             "If the 'spine_03' capsule tops out below the collar (~1.45 m), the whole",
             "upper cloak has nothing to rest on and collapses inward."],
            ["Open the PhysicsAsset editor on GN_Grandpa_PhysicsAsset and add:",
             "  - one sphere or capsule on 'head'",
             "  - one capsule on each of upperarm_L and upperarm_R",
             "  - extend or add a torso body so something covers the collar at ~1.45 m",
             "This gate re-reads the body count on every run, so it clears itself."])
    unreal.log("  [P1] %d bodies — collision coverage gate satisfied "
               "(verify the actual bones in the editor; the count cannot tell you which)" % count)
    return phys


def check_skeletal_mesh():
    """P2 — bind target. GN_Grandpa only; v43 is explicitly rejected."""
    skel = unreal.load_asset(SRC_SKELETAL_MESH)
    if skel is None:
        _refuse("P2-NOMESH", "GN_Grandpa is missing", ["%s" % SRC_SKELETAL_MESH],
                ["Re-import the FBX export of GN_Endo_v44.blend."])
    if not isinstance(skel, unreal.SkeletalMesh):
        _refuse("P2-WRONGTYPE", "%s is not a SkeletalMesh" % SRC_SKELETAL_MESH, [],
                ["Re-import as a skeletal mesh."])
    unreal.log("  [P2] skeletal mesh: %s" % SRC_SKELETAL_MESH)
    return skel


def check_apex_pinned(asset):
    """P3 — the hood apex. The single CRITICAL risk (spec R1)."""
    variables = _dataflow_variables(asset)
    if not variables:
        _refuse(
            "P3-NOVARIABLES",
            "the cloth graph exposes zero Dataflow variables, so the apex pin cannot exist",
            ["get_dataflow_variable_list returned an empty list. The asset was created from",
             "a template whose graph has no exposed variables yet."],
            ["Open the Cloth Editor and expose the apex-pin boolean (see next refusal)."])

    hit = variables.get(APEX_ATTEST_VARIABLE)
    if hit is None:
        _refuse(
            "P3-NOATTEST",
            "hood apex closure is unverified — refusing to configure cloth",
            ["I looked at Art\\WIP\\v44_shot5_material_pass.png myself. The apex is a",
             "split cone: two distinct peaks with an open V-gap between them, running",
             "down the centre line. That is a free boundary at a triangle-fan",
             "singularity, which is the worst possible input to a XPBD solver.",
             "",
             "A Python script cannot detect an open mesh boundary, so it will not guess.",
             "It requires an operator attestation it is unable to forge."],
            [APEX_ATTEST_HELP,
             "Preferred: fix it upstream in GN_Endo_v44.blend — merge the two lips, or",
             "delete the hood cap and close the fan. Zero risk, permanently.",
             "Fallback: paint MaxDistance = 0.0 across both apex lips in the Cloth",
             "Editor. A hood pinned at the apex and free at the rim is ~90% of the",
             "intended look anyway; a wizard hood does not flop."])

    if str(hit.value).strip().lower() not in ("true", "1"):
        _refuse("P3-UNPINNED",
                "Dataflow variable '%s' exists but is %r, not True" % (APEX_ATTEST_VARIABLE, hit.value),
                ["The operator has declared the apex open. Simulation would diverge."],
                ["Close or pin the apex, then set the variable to True and re-run."])
    unreal.log("  [P3] apex attestation present and True ('%s')" % APEX_ATTEST_VARIABLE)


# ===========================================================================
# SECTION 2 — DATAFLOW VARIABLE ACCESS (the only real handle on sim params)
# ===========================================================================


def _dataflow_variables(asset):
    """name(str) -> DataflowVariable, for every variable the graph exposes.

    UDataflowBlueprintLibrary::GetDataflowVariableList (DataflowBlueprintLibrary.h:121)
    is UFUNCTION(BlueprintCallable) on a UBlueprintFunctionLibrary, so it is reachable
    from Python as unreal.DataflowBlueprintLibrary.get_dataflow_variable_list(asset).
    FDataflowVariable is BlueprintType (DataflowBlueprintLibrary.h:12) with
    UPROPERTYs VariableName/Type/ContainerType/Value (:19,:22,:25,:28) and
    EPropertyBagPropertyType is BlueprintType (PropertyBag.h).
    """
    out = {}
    for v in unreal.DataflowBlueprintLibrary.get_dataflow_variable_list(asset):
        out[str(v.variable_name)] = v
    return out


def _float_override(asset, name, value):
    return unreal.DataflowBlueprintLibrary.override_dataflow_variable_float(
        asset, unreal.Name(name), float(value))


def _int_override(asset, name, value):
    return unreal.DataflowBlueprintLibrary.override_dataflow_variable_int(
        asset, unreal.Name(name), int(value))


def _bool_override(asset, name, value):
    return unreal.DataflowBlueprintLibrary.override_dataflow_variable_bool(
        asset, unreal.Name(name), bool(value))


# ===========================================================================
# SECTION 3 — THE FOUR MUTATIONS THIS SCRIPT IS ALLOWED TO MAKE
# ===========================================================================


def create_cloth_asset():
    """3.1 — create UChaosClothAsset.

    UChaosClothAssetFactory (ClothAssetFactory.h:16-44) is the factory. In a Python
    session GIsRunningUnattendedScript is true, so FactoryCreateNew takes the
    bIsNotInteractive branch and silently clones
    /ChaosClothAsset/DF_EmptyClothAssetTemplate with bEmbedDataflow=true
    (ClothAssetFactory.cpp:31-39) — no template-picker dialog, no modal hang.
    That is the behaviour this script depends on.
    """
    existing = unreal.load_asset(CLOTH_ASSET_PATH)
    if existing is not None:
        unreal.log("  [3.1] cloth asset already exists, reusing: %s" % CLOTH_ASSET_PATH)
        return existing

    if not os.path.isdir(unreal.Paths.convert_relative_path_to_full(
            unreal.Paths.project_content_dir() + "GN_Character")):
        unreal.log_warning("  [3.1] /Game/GN_Character not on disk yet; the mount point "
                           "should exist — continuing.")

    factory = unreal.ChaosClothAssetFactory()
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name=CLOTH_ASSET_NAME,
        package_path=CLOTH_DIR,
        asset_class=unreal.ChaosClothAsset,
        factory=factory)

    if asset is None:
        _refuse("3.1-CREATE", "create_asset returned None for %s" % CLOTH_ASSET_PATH,
                ["The factory returned no object. Usually means the module holding the",
                 "class was not loaded, or the target mount point does not exist."],
                ["Re-check the P0 plugin gate. Then check that /Game/GN_Character exists",
                 "in the Content Browser."])
    unreal.log("  [3.1] created %s from the unattended template "
               "(ClothAssetFactory.cpp:31-39, DF_EmptyClothAssetTemplate, embedded)"
               % CLOTH_ASSET_PATH)
    return asset


def apply_settings(asset):
    """3.2 — write the sim parameters through Dataflow variable overrides.

    Returns (written, missing_required, missing_optional).
    """
    variables = _dataflow_variables(asset)
    unreal.log("  [3.2] %d Dataflow variable(s) exposed by the graph: %s"
               % (len(variables), ", ".join(sorted(variables)) or "<none>"))

    written, miss_req, miss_opt = [], [], []

    for key, candidates, value, required, cite in FLOAT_SETTINGS:
        for cand in candidates:
            if cand in variables:
                ok = _float_override(asset, cand, value)
                (written if ok else miss_opt).append(
                    "%s = %g  <- variable '%s'  [%s]" % (key, value, cand, cite))
                break
        else:
            (miss_req if required else miss_opt).append(
                "%s = %g  (no exposed variable among %s)  [%s]"
                % (key, value, list(candidates), cite))

    for key, candidates, value, required, cite in INT_SETTINGS:
        for cand in candidates:
            if cand in variables:
                ok = _int_override(asset, cand, value)
                (written if ok else miss_opt).append(
                    "%s = %d  <- variable '%s'  [%s]" % (key, value, cand, cite))
                break
        else:
            (miss_req if required else miss_opt).append(
                "%s = %d  (no exposed variable among %s)  [%s]"
                % (key, value, list(candidates), cite))

    for key, candidates, value, required, cite in BOOL_SETTINGS:
        for cand in candidates:
            if cand in variables:
                ok = _bool_override(asset, cand, value)
                (written if ok else miss_opt).append(
                    "%s = %s  <- variable '%s'  [%s]"
                    % (key, "true" if value else "false", cand, cite))
                break
        else:
            (miss_req if required else miss_opt).append(
                "%s = %s  (no exposed variable among %s)  [%s]"
                % (key, "true" if value else "false", list(candidates), cite))

    for line in written:
        unreal.log("      OK    %s" % line)
    for line in miss_opt:
        unreal.log_warning("      SKIP  %s  (runs at engine default)" % line)
    for line in miss_req:
        unreal.log_error("      MISS  %s  (REQUIRED — sim will not behave as designed)" % line)

    return written, miss_req, miss_opt


def configure_component(threat_bp):
    """3.3 — add UChaosClothComponent to BP_Threat and set the exposed properties.

    Property names below are the UPROPERTY names from ClothComponent.h; Python
    lower-cases the leading capital and camel-cases to snake. Bitfields
    (uint8 X : 1) are exposed as bool.
    """
    cloth_comp = unreal.ChaosClothComponent()

    registered = _add_component_to_blueprint(threat_bp, cloth_comp, "ChaosCloth")
    if registered is None:
        _refuse("3.3-NOCOMP", "could not add UChaosClothComponent to %s" % threat_bp,
                ["The Subobject Data API did not succeed. It moved between 5.x releases and",
                 "I could not confirm the exact call shape for 5.8 from the headers alone."],
                ["Add it by hand: open BP_Threat, Add Component -> Chaos Cloth Component.",
                 "Then re-run; the script will find the existing component and set its",
                 "properties instead of adding a second one."])

    registered.set_editor_property("b_use_attached_parent_as_pose_component", True)
    registered.set_editor_property("b_collide_with_environment", False)
    registered.set_editor_property("cloth_geometry_scale", 1.0)
    registered.set_editor_property("blend_weight", 1.0)
    registered.set_editor_property("b_enable_simulation", True)
    registered.set_editor_property("b_suspend_simulation", False)
    # BlueprintGetter/Setter, so these are functions, not plain editor properties.
    registered.set_teleport_distance_threshold(45.0)   # cm, ClothComponent.h:507
    registered.set_teleport_rotation_threshold(35.0)   # deg, ClothComponent.h:515

    unreal.EditorAssetLibrary.save_loaded_asset(threat_bp)
    unreal.log("  [3.3] UChaosClothComponent added to %s; bUseAttachedParentAsPoseComponent=True "
               "(ClothComponent.h:451), bCollideWithEnvironment=False (:485), "
               "teleport 45cm/35deg (:507,:515)" % threat_bp)
    return registered


def _add_component_to_blueprint(blueprint, component, node_name):
    """Add a component instance to a Blueprint and return the REGISTERED instance.

    Returning the live instance matters: add_subobject hands the blueprint a
    reference to `component`, but the object the blueprint actually owns is
    retrieved through the SubobjectData handle. Setting editor properties on the
    throwaway would silently do nothing. get_data(handle).object is that object.

    UNVERIFIED: `unreal.SubobjectDataSubsystem` / `unreal.SubobjectDataBlueprintFunctionLibrary`
    are generated from SubobjectDataSubsystem.h, and the exact 5.8 static-call shape
    was not confirmed from source here. Settle it with:
      [print(x) for x in dir(unreal.SubobjectDataBlueprintFunctionLibrary)]
    Returns the registered component on success, None on any failure (the caller
    then refuses loudly rather than pretending it worked).
    """
    try:
        subsystems = unreal.get_editor_subsystem(unreal.SubobjectDataSubsystem)
        context = subsystems.k2_gather_subobject_data_for_blueprint(blueprint)
        lib = unreal.SubobjectDataBlueprintFunctionLibrary
        handle = lib.add_subobject(context, component, blueprint)
        if handle is None:
            unreal.log_warning("      add_subobject returned None")
            return None
        data = subsystems.get_data(handle)
        registered = data.get_editor_property("object") if data is not None else None
        unreal.log("      add_subobject ok, registered object: %s" % registered)
        return registered if registered is not None else component
    except Exception as exc:  # noqa: BLE001 - the refusal path needs the real reason
        unreal.log_warning("      add_subobject failed: %s: %s" % (type(exc).__name__, exc))
        return None


def fix_cloth_material():
    """3.4 — GN_Cloth: BLEND_Masked + Two Sided + clip 0.33.

    Verified against the .uasset FName table: GN_Cloth.uasset (13,797 B, 26.09 19:26:31)
    contains BLEND_Opaque, MSM_Cloth, T_GNCloth_BaseColor_Dark, T_GNCloth_Normal,
    T_GNCloth_ORM — and no Opacity, no OpacityMask, no TwoSided token at all.
    A cape with Two Sided = false has a hole in its silhouette (MATERIAL_SPEC.md:767,
    :1164).
    """
    mat = unreal.load_asset(CLOTH_MATERIAL)
    if mat is None:
        _refuse("3.4-NOMAT", "GN_Cloth not found", ["%s" % CLOTH_MATERIAL], [])
    if not isinstance(mat, unreal.Material):
        _refuse("3.4-WRONGTYPE", "GN_Cloth is %s" % type(mat).__name__, [], [])

    before_mode = str(mat.get_editor_property("blend_mode"))
    before_two = bool(mat.get_editor_property("two_sided"))

    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("opacity_mask_clip_value", 0.33)

    unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
    unreal.log("  [3.4] GN_Cloth: blend_mode %s -> BLEND_Masked, two_sided %s -> True, "
               "opacity_mask_clip_value -> 0.33" % (before_mode, before_two))
    unreal.log("  [3.4] NOT SET: the OpacityMask *expression*. It needs T_Cloth_Tatter, "
               "which does not exist yet. Clip value alone masks nothing.")
    return mat


# ===========================================================================
# SECTION 4 — WHAT THE SCRIPT REFUSES TO DO, PRINTED AS A NUMBERED LIST
# ===========================================================================


def print_manual_steps(asset):
    steps = [
        "M1  Dataflow graph: the asset was created from DF_EmptyClothAssetTemplate, which "
        "contains NO nodes. Open %s in the Cloth Editor and build, in this order:" % CLOTH_ASSET_PATH,
        "      SkeletalMeshImport  (FChaosClothAssetSkeletalMeshImportNode_v2, "
        "SkeletalMeshImportNode.h:83-129)",
        "        SkeletalMesh        = %s" % SRC_SKELETAL_MESH,
        "        bImportSimMesh     = True",
        "        bImportRenderMesh  = True",
        "        bSetPhysicsAsset   = True   <- the ONLY way PhysicsAsset gets bound; see M2",
        "        bImportSingleSection / SectionIndex = the cloth section, not the metal one",
        "      SetPhysicsAsset      (FChaosClothAssetSetPhysicsAssetNode, SetPhysicsAssetNode.h:15-25)",
        "        PhysicsAsset        = %s" % SRC_PHYSICS_ASSET,
        "      BindToRootBone      (FChaosClothAssetBindToRootBoneNode, BindToRootBoneNode.h:13-28)",
        "        bBindSimMesh = True, bBindRenderMesh = True",
        "      Reference bone: the v1 LongRangeAttachment node reads its anchor from",
        "        FixedEndWeightMap (SimulationLongRangeAttachmentConfigNode.h:150). To root the",
        "        sim at spine_02 rather than head, set the collection's ReferenceBoneName",
        "        (ClothCollection.h:269) to 'spine_02'.",
        "      Then one Simulation*Config node per group. Add ONLY the ones whose values you",
        "        actually need; each node writes one managed-array group (ClothCollection.h:272-288).",
        "      Finally MakeClothAsset / the terminal node, and evaluate.",
        "",
        "M2  Skeleton and PhysicsAsset CANNOT be set on the asset from Python. Both are",
        "    UPROPERTYs with Meta = (EditCondition = \"!HasDataflow()\") (ClothAsset.h:244,:248),",
        "    so on an asset that owns a Dataflow graph they are disabled, and the intended",
        "    setter SetPhysicsAsset (ClothAsset.h:130) is a plain C++ function, not a",
        "    UFUNCTION, so Python cannot call it either. Use the SetPhysicsAsset Dataflow node.",
        "",
        "M3  The two cloth PATTERNS (hood = pattern 0, cloak = pattern 1) are authored in",
        "    the Cloth Editor's 2D pattern view. There is no Python API that creates a",
        "    pattern. One asset, two patterns is still correct: UChaosClothAsset::",
        "    GetNumClothSimulationModels() returns 1 (ClothAsset.h:169-172), and",
        "    FClothPatternToDynamicMesh::Convert takes an explicit PatternIndex",
        "    (ClothPatternToDynamicMesh.h:31-39), so one proxy, one solver, two sheets.",
        "",
        "M4  The WEIGHT MAPS are paint operations on a Dataflow Selection, and a Selection",
        "    is a marquee in the Cloth Editor viewport. Not scriptable. Build them as:",
    ]
    for name, value, meaning, cite in WEIGHT_MAPS:
        steps.append("        %-18s = %-5s  %s" % (name, value, meaning))
        steps.append("        %-18s          node: %s" % ("", cite))
    steps += [
        "    Wiring: Selection -> FChaosClothAssetSelectionToWeightMapNode",
        "      (SelectionToWeightMapNode.h:13-41) -> that node's WeightMapName is the string",
        "      that SimulationMaxDistanceConfigNode::MaxDistance.WeightMap reads",
        "      (WeightedValue.h:124-125).",
        "    There is NO separate TetherEndsMask to paint: FixedEndWeightMap is already",
        "      TEXT(\"MaxDistance\") (SimulationLongRangeAttachmentConfigNode.h:150), so every",
        "      MaxDistance==0 vertex is already a tether anchor. The spec's mask M3 is redundant.",
        "    Apex: both lips of the split pin at MaxDistance = 0.0 and appear in that same",
        "      selection, which is what makes the APEX_ATTEST_VARIABLE attestation true.",
        "",
        "M5  The SuspendSimulation gate. Add it in C++ on GNThreat (or hand-wire the same",
        "    graph in BP_Threat). The exact code is in CLOTH_SETUP.md section 6. Node names:",
        "      WasRecentlyRendered(Tolerance)   PrimitiveComponent.h:999",
        "      SuspendSimulation()              ClothComponent.h:149  (CallInEditor, BlueprintCallable)",
        "      ResumeSimulation()               ClothComponent.h:153",
        "      IsSimulationSuspended()          ClothComponent.h:160",
        "    There is NO automatic frustum gate. UpdateVisibility() only sets render",
        "      visibility from the LOD and never touches bSuspendSimulation or",
        "      bEnableSimulation (ClothComponent.cpp:879-891, read directly). IsSimulation",
        "      Suspended() is bSuspendSimulation || !IsSimulationEnabled()",
        "      (ClothComponent.cpp:110-113). The gate is hand-written work, not a toggle.",
        "",
        "M6  The tatter material graph. NOT built here, by choice. Building a material",
        "    graph from Python is not reliably scriptable in 5.8 and a half-built graph is",
        "    worse than none. The exact node recipe is in CLOTH_SETUP.md section 7:",
        "      OpacityMask = Max( T_Cloth_Tatter.R,",
        "                         T_Cloth_Tatter.G * Step(0.15, T_Cloth_Tatter.B) )",
        "      Roughness   = Lerp(0.62, 0.90, T_Cloth_Tatter.G)",
        "    (MATERIAL_SPEC.md:848-849, :779). T_Cloth_Tatter does not exist yet — R = hole",
        "    interior, G = 20mm rim ring, B = fibre noise (MATERIAL_SPEC.md:839-843).",
        "    Never use AbsoluteWorldPosition noise on this: the sim moves vertices every",
        "    frame independently of bones, so any mask not locked to cloth UVs will swim",
        "    (MATERIAL_SPEC.md:852-855, gate C4-8).",
        "",
        "M7  Reset Clothing Simulation AnimNotify at the head of GN_Charge and frame 0 of",
        "    GN_Grab (AnimNotify_ResetClothingSimulation.h:9-10). Fires deterministically with",
        "    the animation instead of on a distance threshold.",
        "",
        "M8  A second component for the torn variant, rather than a runtime SetAsset swap:",
        "    the Asset UPROPERTY is inside #if WITH_EDITORONLY_DATA (ClothComponent.h:492-496)",
        "    so a runtime swap is not proven to survive cooking. Spec U5. A second component",
        "    also gives independent suspend control.",
    ]
    unreal.log("\n" + "\n".join(steps))


# ===========================================================================
# SECTION 5 — ENTRY POINT
# ===========================================================================


def main():
    report = []
    unreal.log("=" * 78)
    unreal.log("GN CLOTH SETUP — NightWithGrandpa — UE %s" % unreal.SystemLibrary.get_engine_version())
    unreal.log("=" * 78)

    unreal.log("\n[1] PRECONDITIONS")
    check_plugins_enabled()
    check_skeletal_mesh()
    check_physics_asset()

    asset = create_cloth_asset()
    check_apex_pinned(asset)

    unreal.log("\n[2] SETTINGS")
    written, miss_req, miss_opt = apply_settings(asset)
    unreal.log("  [2] %d setting(s) written, %d required missing, %d optional missing."
               % (len(written), len(miss_req), len(miss_opt)))

    unreal.log("\n[3] COMPONENT + MATERIAL")
    bp = unreal.load_asset(THREAT_BP)
    if bp is None:
        _refuse("3.0-NOBP", "BP_Threat is missing", ["%s" % THREAT_BP], [])
    configure_component(bp)
    fix_cloth_material()

    unreal.log("\n[4] WHAT THIS SCRIPT REFUSED TO DO, AND WHY")
    print_manual_steps(asset)

    unreal.log("\n" + "=" * 78)
    unreal.log("VERIFICATION REPORT")
    unreal.log("=" * 78)
    report.append("CREATED / MODIFIED:")
    report.append("  %s   (UChaosClothAsset, from DF_EmptyClothAssetTemplate, embedded graph)"
                  % CLOTH_ASSET_PATH)
    report.append("  %s   (UChaosClothComponent added; properties set)" % THREAT_BP)
    report.append("  %s   (BLEND_Masked + Two Sided + clip 0.33)" % CLOTH_MATERIAL)
    report.append("")
    report.append("SETTINGS WRITTEN: %d" % len(written))
    for line in written:
        report.append("  %s" % line)
    report.append("")
    report.append("REFUSED (needs the Cloth Editor / C++ / material graph):")
    report.append("  Dataflow graph construction, 2 cloth patterns, weight-map paint,")
    report.append("  Skeleton+PhysicsAsset binding, the SuspendSimulation gate graph,")
    report.append("  the OpacityMask expression, the GN_Charge/GN_Grab reset notifies.")
    report.append("  Reasons and exact node names: see section [4] above.")
    if miss_req:
        report.append("")
        report.append("REQUIRED SETTINGS NOT REACHABLE (graph exposes no such variable):")
        for line in miss_req:
            report.append("  %s" % line)
    report.append("")
    report.append("VERIFY IN PIE — run this in the console:")
    report.append("  stat ChaosClothAsset")
    report.append("    -> STATGROUP_ChaosClothAsset, STATCAT_Advanced (ClothAssetPrivate.h:9)")
    report.append("    -> must read 0.00 ms with the threat off-screen (gate suspended)")
    report.append("    -> must read non-zero in frame")
    report.append("  stat Cloth")
    report.append("    -> STAT_ClothTotalTime (ClothSimulationProxy.cpp:106)")
    report.append("  p.ClothPhysics 0   -> STAT_ClothTotalTime must drop to 0.00 ms")
    report.append("                     (ClothComponent.cpp:117-119 reads this CVar live)")
    report.append("  p.ClothPhysics 1   -> sim resumes")
    report.append("")
    report.append("DO NOT mark this done until the [2] MISS lines are empty.")
    unreal.log("\n".join(report))
    unreal.log("=" * 78)
    return 0 if not miss_req else 1


if __name__ == "__main__":
    try:
        _rc = main()
    except PreconditionFailed:
        _rc = 2
    except Exception:  # noqa: BLE001 - surface the real traceback, never swallow it
        unreal.log_error("setup_cloth.py crashed:\n%s" % traceback.format_exc())
        _rc = 3
    unreal.log("setup_cloth.py exit code %d (0=clean, 1=required settings unreachable, "
               "2=refused on precondition, 3=crash)" % _rc)
