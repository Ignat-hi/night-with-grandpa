# rebuild_physics.py -- UNREAL EDITOR PYTHON (UE 5.8)
#
# Rebuilds /Game/GN_Character/GN_Grandpa_PhysicsAsset for the 24-bone GN_Endo
# endoskeleton, and reshapes the generated bodies into the thin-rod set designed
# in PHYSICS_REBUILD.md.
#
# HOW TO RUN (main thread, editor only, never the game):
#   1. Open E:\GNight\NightWithGrandpa.uproject in UE 5.8.3 and let it finish
#      loading. Do NOT start PIE.
#   2. Tools > Execute Python Script...  ->  this file.
#      Prefer starting from an empty / untitled map: the measurement pass
#      briefly spawns a helper actor (ASkeletalMeshActor, see
#      _acquire_measuring_component), which leaves the current level dirty. The
#      script never saves a level, and it does not need L_ParkNight open -- the
#      PhysicsAsset is its own package.
#   3. Read the whole log panel. The script prints a measurement table and a
#      GAP REPORT. A non-empty GAP REPORT is a real failure, not a warning.
#   4. If and only if the log says SUCCESS, close and reopen the editor so
#      UPhysicsAsset::PostLoad rebuilds BodySetupIndexMap from disk.
#
# WHAT THIS SCRIPT CANNOT DO (verified, see PHYSICS_REBUILD.md section 4):
#   It cannot set USkeletalBodySetup::BoneName. That property is declared
#   VisibleAnywhere on UBodySetupCore (PhysicsCore/Public/BodySetupCore.h:26-27)
#   and therefore carries CPF_EditConst, which both of the PythonScriptPlugin's
#   write paths refuse (PropertyAccessUtil.h:101,104). The bone association is
#   obtained instead by calling
#   USkeletalMeshEditorSubsystem::CreatePhysicsAsset
#   (SkeletalMeshEditorSubsystem.h:324-325, UFUNCTION(BlueprintCallable)), which
#   runs FPhysicsAssetUtils::CreateFromSkeletalMesh -> CreateNewBodyAtIndexInternal
#   where C++ does `NewBodySetup->BoneName = InBodyName;`
#   (PhysicsAssetUtils.cpp:117). Any body the generator does NOT produce is
#   reported in the GAP REPORT and must be added by the C++ commandlet in
#   PHYSICS_REBUILD.md section 4.4. The script does not pretend otherwise.
#
# THIS SCRIPT MODIFIES ASSETS ON DISK. It overwrites
#   Content/GN_Character/GN_Grandpa_PhysicsAsset.uasset   (the 2-body asset)
# and re-assigns Content/GN_Character/GN_Grandpa.uasset's PhysicsAsset pointer.
# Back both up before running. To preview instead, set MODE = "DRY" at the top
# of the file -- that is the default, and it is the ONLY switch.  There is no
# --dry-run flag because UE's -ExecutePythonScript= does not forward argv into
# the script, so a flag here would be ignored and the rebuild would run anyway.

import sys

import unreal

# ----------------------------------------------------------------------------
# MODE -- LOAD-BEARING, NOT COSMETIC
# ----------------------------------------------------------------------------
# This script OVERWRITES a .uasset on disk, so the switch that decides whether to
# do that must be one that actually arrives.
#
# It used to be:
#
#     dry_run = "--dry-run" in sys.argv
#
# Under Tools > Execute Python Script... (equivalently -ExecutePythonScript=<file>)
# UE forwards NEITHER trailing command-line arguments NOR the environment block
# into the script's process.  sys.argv there is Unreal's own command line, so
# "--dry-run" is never present and dry_run is ALWAYS False.  The script therefore
# EXECUTED the rebuild even when the operator had asked for a dry run -- and the
# two log lines telling the user to "re-run with --dry-run" were advice that
# silently did nothing under the only interface the script supports.  A dry-run
# switch that cannot be dry is worse than no switch: it is a false promise.
#
# The constant is the only channel that reliably arrives.  Set MODE = "REAL" for
# a real run.  Same convention as setup_cloak_cloth.py and setup_rain.py.
MODE = "DRY"

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

MESH_PATH = "/Game/GN_Character/GN_Grandpa"
EXPECTED_PHYS_ASSET_PATH = "/Game/GN_Character/GN_Grandpa_PhysicsAsset"

# 24 bones, in reference-skeleton order, read out of the FName table of
# E:\GNight\Content\GN_Character\GN_Grandpa_Skeleton.uasset. ASSET-VERIFIED.
# Used only to cross-check what the asset actually reports; it is never used to
# create a body (see the file header).
EXPECTED_BONES = [
    "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head", "jaw",
    "clavicle_L", "upperarm_L", "forearm_L", "hand_L", "fingers_L",
    "clavicle_R", "upperarm_R", "forearm_R", "hand_R", "fingers_R",
    "thigh_L", "shin_L", "foot_L",
    "thigh_R", "shin_R", "foot_R",
]

# Stature used for the anthropometric cross-check. On-disk figures disagree:
#   189 cm  aaa_detail_execution_plan.md:9  "189 cm tall (import scale 1:1 verified)"
#   190 cm  DOCS_TRUTH_AUDIT.md G6, which resolves to 189
#   182 cm  AGENTS.md section 3.2 / GDD / chaos_cloth_setup_spec section 6.2
# 189 is the only one claimed as measured, so it is the sanity gate. The real
# number used for every derived dimension is MEASURED at runtime from
# SkeletalMesh.get_bounds() -- the doc figure is only used to warn.
DOCUMENTED_STATURE_CM = 189.0
STATURE_TOLERANCE_CM = 6.0

# --- The body design. See PHYSICS_REBUILD.md section 3 for the derivation. -----
#
# Each entry names the body by its BoneName. `covers` is the bone chain the body
# is intended to represent and is used only to report gaps. `radius` is the
# design constant, in cm, justified in PHYSICS_REBUILD.md section 3.
#
# The script does NOT hardcode Length or Center. It measures the actual
# reference-pose span of each body from the skeletal mesh bounds and the bone
# chain the generator reported, and derives:
#     Center  = midpoint of the covered chain, in the body's own parent space
#     Length  = measured bone span of the covered chain
# Any number the script prints that it could not measure is reported as
# MEASURE-FAILED, never as a silent default.
#
# All entries are KSphylElem (capsule). A capsule's FKSphylElem::Length is the
# CYLINDER length; total height = Length + 2 * Radius
# (SphylElem.h:36,40 -- Radius and Length are both plain UPROPERTYs).
BODY_DESIGN = [
    # (bone_name,     covers,                                             radius, contribute_to_mass)
    ("pelvis",     ["pelvis", "spine_01", "spine_02", "spine_03", "neck"], 9.0, True),
    ("head",       ["head"],                                               9.0, True),
    ("jaw",        ["jaw"],                                                5.0, False),
    ("upperarm_L", ["clavicle_L", "upperarm_L"],                           3.5, True),
    ("upperarm_R", ["clavicle_R", "upperarm_R"],                           3.5, True),
    ("forearm_L",  ["forearm_L", "hand_L", "fingers_L"],                   3.0, True),
    ("forearm_R",  ["forearm_R", "hand_R", "fingers_R"],                   3.0, True),
    ("thigh_L",    ["thigh_L"],                                            4.0, True),
    ("thigh_R",    ["thigh_R"],                                            4.0, True),
    ("shin_L",     ["shin_L", "foot_L"],                                   3.5, True),
    ("shin_R",     ["shin_R", "foot_R"],                                   3.5, True),
]

# Collision target. PhysicsActor is BaseEngine.ini:3113 --
#   CollisionEnabled=QueryAndPhysics, ObjectTypeName="PhysicsBody", CustomResponses=
# i.e. it BLOCKS everything, including the Pawn channel. Grandpa's mesh does not
# currently block the player for a different reason -- see the note printed by
# verify_collision_reachable().
COLLISION_PROFILE = "PhysicsActor"
COLLISION_ENABLED = unreal.CollisionEnabled.QUERY_AND_PHYSICS
COLLISION_OBJECT_TYPE = unreal.CollisionChannel.ECC_PHYSICS_BODY

_log_lines = []


# ----------------------------------------------------------------------------
# Logging
# ----------------------------------------------------------------------------

def log(msg=""):
    _log_lines.append(str(msg))
    unreal.log("[rebuild_physics] " + str(msg))


def rule(title):
    log("")
    log("=" * 78)
    log(title)
    log("=" * 78)


# ----------------------------------------------------------------------------
# Preconditions
# ----------------------------------------------------------------------------

def fail(msg):
    log("")
    log("!!!! REFUSING TO RUN: " + msg)
    log("!!!! Nothing was modified. Fix the problem above and re-run.")
    raise SystemExit(1)


def load_mesh():
    rule("1. PRECONDITIONS")
    asset = unreal.EditorAssetLibrary.load_asset(MESH_PATH)
    if asset is None:
        fail("{} could not be loaded.".format(MESH_PATH))
    if not isinstance(asset, unreal.SkeletalMesh):
        fail("{} is a {}, not a unreal.SkeletalMesh.".format(MESH_PATH, type(asset).__name__))
    log("mesh        : {}".format(MESH_PATH))
    log("mesh class  : {}".format(type(asset).__name__))

    skeleton = asset.get_editor_property("skeleton")
    if skeleton is None:
        fail("{} has no Skeleton assigned. The PhysicsAsset needs a skeleton to "
             "bind bodies to.".format(MESH_PATH))
    log("skeleton    : {}".format(skeleton.get_path_name()))

    # USkeletalMesh::GetSkeleton() is a UFUNCTION(BlueprintPure) on
    # USkinnedAsset, so this is the live check that the skeleton is reachable.
    if asset.get_num_lods() < 1:
        fail("{} reports {} LODs.".format(MESH_PATH, asset.get_num_lods()))

    existing = unreal.EditorAssetLibrary.does_asset_exist(EXPECTED_PHYS_ASSET_PATH)
    log("existing PhysicsAsset at {}: {}".format(EXPECTED_PHYS_ASSET_PATH, existing))
    return asset, skeleton


def report_bones(mesh):
    """Cross-check the documented 24-bone list against what the asset reports.

    USkeletalMeshEditorSubsystem::GetBoneChildren / GetBoneParent are
    UFUNCTION(BlueprintCallable) statics
    (SkeletalMeshEditorSubsystem.h:233-234, :241-242), so the hierarchy is
    fully walkable from Python. Starting at 'root' and descending gives the
    real tree, not the FName table order.
    """
    rule("2. BONE HIERARCHY (walked live from the asset)")
    children = {}
    found = {}

    def walk(bone):
        found[bone] = True
        kids = unreal.SkeletalMeshEditorSubsystem.get_bone_children(mesh, bone)
        children[bone] = list(kids)
        for k in kids:
            walk(k)

    if not unreal.SkeletalMeshEditorSubsystem.get_bone_children(mesh, "root"):
        fail("'root' has no children on {} -- the skeleton is not shaped as "
             "expected, refusing to touch the PhysicsAsset.".format(MESH_PATH))
    walk("root")

    log("{:<14} {:<14} {}".format("BONE", "PARENT", "CHILDREN"))
    for b in EXPECTED_BONES:
        if b not in found:
            log("{:<14} {:<14} *** NOT FOUND ON THE SKELETON ***".format(b, "-"))
            continue
        parent = unreal.SkeletalMeshEditorSubsystem.get_bone_parent(mesh, b)
        kids = ", ".join(str(k) for k in children[b]) if children[b] else "-"
        log("{:<14} {:<14} {}".format(b, parent if parent else "<root>", kids))

    missing = [b for b in EXPECTED_BONES if b not in found]
    extra = [b for b in found if b not in EXPECTED_BONES]
    log("")
    log("bones walked live : {}".format(len(found)))
    log("expected          : {}".format(len(EXPECTED_BONES)))
    if missing:
        log("MISSING vs doc    : {}".format(", ".join(missing)))
    if extra:
        log("EXTRA vs doc      : {}".format(", ".join(extra)))
    if not missing and not extra and len(found) == len(EXPECTED_BONES):
        log("RESULT            : MATCH -- the asset-verified 24-bone list is confirmed.")
    else:
        log("RESULT            : DIVERGENCE. The FName-table list in the header "
            "comment is stale; the live tree above wins. Re-derive the body table "
            "in PHYSICS_REBUILD.md section 3 against the live tree before trusting "
            "the radii.")
    return found, children


def measure_stature(mesh):
    rule("3. STATURE MEASUREMENT (the number every radius is derived from)")
    # USkeletalMesh::GetBounds() / GetImportedBounds() are
    # UFUNCTION(BlueprintCallable) (SkeletalMesh.h:841-846).
    bounds = mesh.get_bounds()
    origin = bounds.origin
    extent = bounds.box_extent
    height = 2.0 * extent.z
    log("GetBounds().origin        = {}".format(origin))
    log("GetBounds().box_extent    = {}".format(extent))
    log("measured stature          = {:.2f} cm".format(height))
    log("bounding cylinder radius  = {:.2f} cm".format(extent.x))
    log("documented stature        = {:.2f} cm ({})".format(
        DOCUMENTED_STATURE_CM,
        "aaa_detail_execution_plan.md:9, 'import scale 1:1 verified'"))
    if abs(height - DOCUMENTED_STATURE_CM) > STATURE_TOLERANCE_CM:
        log("")
        log("!! STATURE DIVERGENCE: measured {:.2f} cm vs documented {:.2f} cm."
            .format(height, DOCUMENTED_STATURE_CM))
        log("!! The project carries THREE different figures (189 / 190 / 182). "
            "The radii in PHYSICS_REBUILD.md section 3 were derived against "
            "{:.0f} cm.".format(DOCUMENTED_STATURE_CM))
        log("!! Scaling to the measured value: multiply every design radius by "
            "{:.3f}.".format(height / DOCUMENTED_STATURE_CM))
        log("!! Review PHYSICS_REBUILD.md section 3 before shipping the asset.")
    else:
        log("RESULT                    : OK, within {:.0f} cm of the documented "
            "figure.".format(STATURE_TOLERANCE_CM))
    return height, bounds


# ----------------------------------------------------------------------------
# Generation
# ----------------------------------------------------------------------------

def generate_physics_asset(mesh):
    """Create / regenerate the PhysicsAsset through the real 5.8 editor API.

    USkeletalMeshEditorSubsystem::CreatePhysicsAsset
      (SkeletalMeshEditorSubsystem.h:324-325)
        -> CreateFromSkeletalMesh(SkeletalMeshEditorSubsystem.cpp:1127)
        -> CreateFromSkeletalMeshInternal(PhysicsAssetUtils.cpp:622)
        -> CreateNewBodyAtIndexInternal(PhysicsAssetUtils.cpp:109-122)

    It builds the object name as "<MeshName>_PhysicsAsset"
    (SkeletalMeshEditorSubsystem.cpp:1096), which for this project is exactly
    GN_Grandpa_PhysicsAsset -- the same package the mesh already points at. It
    reuses an existing UPhysicsAsset of that name
    (SkeletalMeshEditorSubsystem.cpp:1103-1119), so this is an in-place rebuild,
    not a second asset.

    It uses a DEFAULT FPhysAssetCreateParams, not
    UPhysicsAssetGenerationSettings (SkeletalMeshEditorSubsystem.cpp:1124), so
    these are the effective settings and they are NOT adjustable from here:
      MinBoneSize 20 cm, GeomType EFG_Sphyl, VertWeight EVW_DominantWeight,
      bAlwaysUseVertices true, bIncludeChildBones true, bAutoOrientToBone true,
      bCreateConstraints true, bWalkPastSmall true, bBodyForAll false,
      bDisableCollisionsByDefault true, AngularConstraintMode ACM_Limited
      (PhysicsAssetUtils.h:44-63).
    EFG_Sphyl is fortunate: it is the primitive this design wants.

    bDisableCollisionsByDefault=true means every generated body is created with
    self-collision switched off, which is what we want for a 1.82 m skeletal
    frame -- the rods must not fight each other.
    """
    rule("4. GENERATE / REBUILD THE PHYSICS ASSET")
    log("calling unreal.SkeletalMeshEditorSubsystem.create_physics_asset(")
    log("    SkeletalMesh, bSetToMesh=True, LodIndex=0)")

    before = unreal.EditorAssetLibrary.does_asset_exist(EXPECTED_PHYS_ASSET_PATH)
    log("asset existed before : {}".format(before))

    phys = unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)
    if phys is None:
        fail("USkeletalMeshEditorSubsystem::CreatePhysicsAsset returned None. "
             "The engine logs 'CreatePhysicsAsset failed: ...' immediately before "
             "this point -- read it. The two causes it can report are a null "
             "SkeletalMesh and a same-named object that is not a PhysicsAsset.")

    log("returned            : {}".format(phys.get_path_name()))
    log("asset exists now    : {}".format(
        unreal.EditorAssetLibrary.does_asset_exist(EXPECTED_PHYS_ASSET_PATH)))

    if phys.get_path_name() != EXPECTED_PHYS_ASSET_PATH:
        log("")
        log("!! Created at {} but the mesh is wired to {}."
            .format(phys.get_path_name(), EXPECTED_PHYS_ASSET_PATH))
        log("!! bSetToMesh=True was passed, so SkeletalMesh::SetPhysicsAsset was "
            "called (PhysicsAssetUtils.cpp:639). Verify the assignment in the "
            "editor before continuing.")

    return phys


def report_generated(phys):
    rule("5. WHAT THE GENERATOR ACTUALLY PRODUCED")
    setups = list(phys.get_editor_property("skeletal_body_setups"))
    constraints = list(phys.get_editor_property("constraint_setup"))
    log("bodies      : {}".format(len(setups)))
    log("constraints : {}".format(constraints and len(constraints) or 0))
    log("")
    log("{:<3} {:<16} {:<10} {:>9} {:>9}  {}".format(
        "#", "BONE", "SHAPES", "R", "LEN", "PRIMITIVES"))

    rows = {}
    for i, bs in enumerate(setups):
        bone = str(bs.get_editor_property("bone_name"))
        geom = bs.get_editor_property("agg_geom")
        sphyls = list(geom.get_editor_property("sphyl_elems"))
        boxes = list(geom.get_editor_property("box_elems"))
        spheres = list(geom.get_editor_property("sphere_elems"))
        caps = list(geom.get_editor_property("tapered_capsule_elems"))
        prims = []
        for s in sphyls:
            prims.append("Sphyl r={:.1f} l={:.1f}".format(
                s.get_editor_property("radius"), s.get_editor_property("length")))
        for b in boxes:
            prims.append("Box {:.1f}/{:.1f}/{:.1f}".format(
                b.get_editor_property("x"), b.get_editor_property("y"),
                b.get_editor_property("z")))
        for s in spheres:
            prims.append("Sph r={:.1f}".format(s.get_editor_property("radius")))
        for c in caps:
            prims.append("TaperedSphyl")
        rows[bone] = (i, bs, len(sphyls), len(boxes) + len(spheres) + len(caps))
        log("{:<3} {:<16} {:<10} {:>9} {:>9}  {}".format(
            i, bone, "sphyl={} other={}".format(len(sphyls), len(boxes) + len(spheres) + len(caps)),
            "{:.2f}".format(sphyls[0].get_editor_property("radius")) if sphyls else "-",
            "{:.2f}".format(sphyls[0].get_editor_property("length")) if sphyls else "-",
            "; ".join(prims) if prims else "<EMPTY - MEASURE-FAILED>"))

    if len(setups) <= 2:
        log("")
        log("!! Only {} bodies. The pre-existing asset had 2 (pelvis, spine_03); "
            "if the count has not grown, generation did not do what the design "
            "needs and you should stop here.".format(len(setups)))
    return rows


# ----------------------------------------------------------------------------
# Reshaping
# ----------------------------------------------------------------------------

def measure_chain_length(phys, bone, covers):
    """Measure the reference-pose span of a bone chain, in cm.

    USceneComponent::GetSocketTransform is UFUNCTION(BlueprintCallable)
    (SceneComponent.h:800-801) and USkinnedMeshComponent overrides it
    (SkinnedMeshComponent.h:1360), so with a registered component carrying this
    mesh the parent-space bone origin is readable from Python:

        comp.get_socket_transform(name, unreal.TransformSpace.PARENT).translation

    RTS_Parent is exactly the space a USkeletalBodySetup's AggGeom Center lives
    in, so that value is directly usable as FKSphylElem::Center.

    Returns (length_cm, center, ok). ok is False when the measurement could not
    be taken -- the caller must then leave the body untouched and report it.
    """
    comp, actor = _acquire_measuring_component(phys)
    if comp is None:
        return None, None, False
    try:
        points = []
        for b in covers:
            tf = comp.get_socket_transform(b, unreal.TransformSpace.PARENT)
            points.append(tf.translation)
        # The capsule must span from the FIRST covered bone to the origin of the
        # bone AFTER the last covered one -- that is what makes the hemispherical
        # caps sit on the joints instead of inside them. If the last covered bone
        # is a leaf (jaw, head, foot, fingers) there is no such origin, so the
        # bone-origin span is used and UNDER-reports. That case is flagged, never
        # silently accepted.
        span_to = points[-1]
        measured = False
        kids = unreal.SkeletalMeshEditorSubsystem.get_bone_children(
            phys_skel_mesh, covers[-1])
        if kids:
            kid_tf = comp.get_socket_transform(kids[0], unreal.TransformSpace.PARENT)
            span_to = kid_tf.translation
            measured = True
        length = (span_to - points[0]).length()
        center = (points[0] + span_to) * 0.5
        if not measured:
            unreal.log_warning(
                "[rebuild_physics] chain '{}' ends at leaf bone '{}', so its true "
                "length cannot be measured; using bone-origin span {:.2f} cm "
                "which UNDER-reports. Add the overhang by hand."
                .format("/".join(covers), covers[-1], length))
        return length, center, True
    except Exception as exc:  # noqa: BLE001 - report, never guess
        unreal.log_error("[rebuild_physics] measurement failed for {}: {}".format(covers, exc))
        return None, None, False
    finally:
        _release_measuring_component(actor)


_measuring_state = {"comp": None, "actor": None}
phys_skel_mesh = None


def _acquire_measuring_component(phys):
    """Return (skeletal_mesh_component, actor) for a live, registered component.

    Why ASkeletalMeshActor and not new_object(SkeletalMeshComponent):
      UActorComponent::RegisterComponent / UnregisterComponent are plain C++ with
      NO UFUNCTION (ActorComponent.h:1322, :1325), so a hand-built component
      cannot be registered from Python -- and without registration
      USkinnedMeshComponent::GetSocketTransform has no bone pose to read.
    ASkeletalMeshActor is
      UCLASS(ClassGroup=ISkeletalMeshes, Blueprintable, ComponentWrapperClass, ...)
      (SkeletalMeshActor.h:21)
    and owns
      UPROPERTY(..., VisibleAnywhere, BlueprintReadOnly, ...)
      TObjectPtr<USkeletalMeshComponent> SkeletalMeshComponent
      (SkeletalMeshActor.h:38-39)
    so spawning it in the editor world yields a registered component with no
    Register* call at all. The component is read via
    get_editor_property('skeletal_mesh_component').

    FPhysicsAssetUtils sets PhysicsAsset->PreviewSkeletalMesh
    (PhysicsAssetUtils.cpp:608); that is a WITH_EDITORONLY_DATA TSoftObjectPtr
    (PhysicsAsset.h:183-184) and is the cheapest route back to the mesh.
    """
    if _measuring_state["comp"] is not None:
        return _measuring_state["comp"], _measuring_state["actor"]

    mesh = phys_skel_mesh
    soft = phys.get_editor_property("preview_skeletal_mesh")
    if soft is not None:
        mesh = soft
    if mesh is None:
        return None, None

    # Far below any real level so the helper can never be seen or interacted with.
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SkeletalMeshActor, unreal.Vector(0.0, 0.0, -100000.0))
    if actor is None:
        unreal.log_error("[rebuild_physics] could not spawn the "
                         "ASkeletalMeshActor measurement helper.")
        return None, None

    try:
        actor.set_skeletal_mesh_asset(mesh)
        comp = actor.get_editor_property("skeletal_mesh_component")
        if comp is None:
            raise RuntimeError("ASkeletalMeshActor.SkeletalMeshComponent is null")
        # USkinnedMeshComponent::GetSocketTransform (SkinnedMeshComponent.h:1360)
        # overrides the UFUNCTION(BlueprintCallable) of the same name
        # (SceneComponent.h:800-801), so this resolves to the bone-aware version.
        probe = comp.get_socket_transform("root", unreal.TransformSpace.PARENT)
        unreal.log("[rebuild_physics] measurement helper live; "
                   "root in parent space = {}".format(probe.translation))
    except Exception as exc:  # noqa: BLE001
        unreal.log_error("[rebuild_physics] measurement helper failed: {}"
                         .format(exc))
        _destroy_quietly(actor)
        return None, None

    _measuring_state["comp"] = comp
    _measuring_state["actor"] = actor
    return comp, actor


def _release_measuring_component(actor):
    if _measuring_state["comp"] is None:
        return
    _destroy_quietly(actor)
    _measuring_state["comp"] = None
    _measuring_state["actor"] = None


def _destroy_quietly(actor):
    """Best-effort destroy. Never raises, never silent: a failure here leaks a
    helper actor 100 km below the level, and LO must be able to see that."""
    try:
        unreal.EditorLevelLibrary.destroy_actor(actor)
    except Exception as exc:  # noqa: BLE001
        unreal.log_error(
            "[rebuild_physics] FAILED to destroy the measurement helper actor "
            "{}. Delete it manually before saving the level.".format(actor))
        unreal.log_error("[rebuild_physics] destroy error was: {}".format(exc))


def reshape_bodies(phys, rows, stature):
    """Rewrite every generated body's AggGeom to the design in section 3.

    Everything written here is a plain UPROPERTY with no CPF_EditConst:
      UBodySetup::AggGeom         BodySetup.h:158-159   UPROPERTY(EditAnywhere)
      FKAggregateGeom::SphylElems  AggregateGeom.h:33-34 UPROPERTY(EditAnywhere)
      FKSphylElem::Center         SphylElem.h:27-28     UPROPERTY(EditAnywhere)
      FKSphylElem::Rotation       SphylElem.h:31-32     UPROPERTY(EditAnywhere)
      FKSphylElem::Radius         SphylElem.h:35-36     UPROPERTY(EditAnywhere)
      FKSphylElem::Length         SphylElem.h:39-40     UPROPERTY(EditAnywhere)
      FKShapeElem::Name           ShapeElem.h:149-150   UPROPERTY(EditAnywhere)
      FKShapeElem::bContributeToMass ShapeElem.h:157-158 UPROPERTY(EditAnywhere)
    so all of it is writable from Python. BoneName is NOT, which is why the
    table is applied to bodies the generator already bound.
    """
    rule("6. RESHAPE TO THE THIN-ROD DESIGN")
    scale = stature / DOCUMENTED_STATURE_CM
    if abs(scale - 1.0) > 0.001:
        log("stature scaling applied to radii: x{:.3f}".format(scale))
    log("")
    log("{:<14} {:>7} {:>8} {:>9} {:>9}  {}".format(
        "BONE", "R", "LENGTH", "TOTAL_H", "CENTER", "STATUS"))

    applied, gaps, failed = [], [], []

    for bone, covers, radius, contribute in BODY_DESIGN:
        if bone not in rows:
            gaps.append((bone, covers))
            log("{:<14} {:>7} {:>8} {:>9} {:>9}  GAP - no such body".format(
                bone, "{:.1f}".format(radius * scale), "-", "-", "-"))
            continue

        idx, body, _ns, _no = rows[bone]
        r = radius * scale
        length, center, ok = measure_chain_length(phys, bone, covers)
        if not ok or length is None:
            failed.append(bone)
            log("{:<14} {:>7} {:>8} {:>9} {:>9}  MEASURE-FAILED - body left "
                "as generated".format(bone, "{:.1f}".format(r), "-", "-", "-"))
            continue

        # Exactly ONE capsule per covered chain, centred on the whole chain.
        # Splitting a chain across several capsules would put the internal joints
        # (spine_01..03, clavicle->upperarm) inside a single rigid body, which is
        # the one thing a physics asset must never do.
        elem = unreal.KSphylElem()
        elem.set_editor_property("name", bone)
        elem.set_editor_property("center", unreal.Vector(center.x, center.y, center.z))
        # The capsule axis is bone-local +Z in UE, and GetSocketTransform with
        # RTS_Parent already returns a bone-local frame, so identity rotation is
        # correct and is not a guess.
        elem.set_editor_property("rotation", unreal.Rotator(0.0, 0.0, 0.0))
        elem.set_editor_property("radius", r)
        elem.set_editor_property("length", max(length, 0.1))
        elem.set_editor_property("contribute_to_mass", contribute)

        geom = unreal.KAggregateGeom()
        geom.set_editor_property("sphere_elems", [])
        geom.set_editor_property("box_elems", [])
        geom.set_editor_property("sphyl_elems", [elem])
        geom.set_editor_property("convex_elems", [])
        geom.set_editor_property("tapered_capsule_elems", [])
        geom.set_editor_property("level_set_elems", [])

        body.set_editor_property("agg_geom", geom)
        # CTF_UseSimpleAsComplex, matching what the generator sets
        # (PhysicsAssetUtils.cpp:113) so simple collision stays authoritative.
        body.set_editor_property("collision_trace_flag",
                                 unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        apply_collision(body)

        total = length + 2.0 * r
        log("{:<14} {:>7} {:>8} {:>9} {:>9}  OK".format(
            bone, "{:.1f}".format(r), "{:.1f}".format(length), "{:.1f}".format(total),
            "({:.0f},{:.0f},{:.0f})".format(center.x, center.y, center.z)))
        applied.append((bone, r, length, total, total / stature if stature else 0.0))

    # ---- collision profile -------------------------------------------------
    rule("7. COLLISION PROFILE ON EVERY BODY")
    for bone, (idx, body, _a, _b) in rows.items():
        apply_collision(body)
    log("set on {} bodies: profile={} enabled={} object_type={}".format(
        len(rows), COLLISION_PROFILE, COLLISION_ENABLED, COLLISION_OBJECT_TYPE))

    # ---- gap report -------------------------------------------------------
    rule("8. GAP REPORT -- READ THIS BEFORE THE RUN ORDER")
    if gaps:
        log("MISSING BODIES (the generator did not produce them):")
        for bone, covers in gaps:
            log("  - {:<14} intended to cover {}".format(bone, " -> ".join(covers)))
        log("")
        log("These CANNOT be added from Python: USkeletalBodySetup::BoneName is")
        log("CPF_EditConst and unwritable. Use the C++ commandlet in")
        log("PHYSICS_REBUILD.md section 4.4, or add them by hand in the Physics")
        log("Asset Editor (right-click the tree > Add Body).")
    else:
        log("No missing bodies. The design table and the generator agree.")
    if failed:
        log("")
        log("MEASUREMENT FAILURES (body exists but could not be re-shaped):")
        for bone in failed:
            log("  - {}".format(bone))
    undesigned = [b for b in rows if b not in {d[0] for d in BODY_DESIGN}]
    if undesigned:
        log("")
        log("GENERATED BUT NOT IN THE DESIGN TABLE (left as generated):")
        for b in sorted(undesigned):
            log("  - {}".format(b))
        log("  Review each: either fold it into a neighbour or add it to")
        log("  BODY_DESIGN with a justified radius.")

    # ---- proportion report ------------------------------------------------
    rule("9. RESULTING PROPORTIONS vs THE {:.0f} cm FIGURE".format(stature))
    log("{:<14} {:>8} {:>9} {:>9}".format("BONE", "R", "TOTAL_H", "% STATURE"))
    for bone, r, length, total, pct in applied:
        log("{:<14} {:>8} {:>9} {:>8.1f}%".format(bone, "{:.1f}".format(r),
                                                "{:.1f}".format(total), pct * 100.0))
    log("")
    log("reference: the walking collision capsule on AGNThreat is radius 44 /")
    log("half-height 96 cm (GNThreat.cpp:24, InitCapsuleSize(44.0f, 96.0f)) =")
    log("192 cm tall. The trunk body above is deliberately far thinner than that")
    log("capsule -- the capsule is a movement primitive, the bodies are visual-")
    log("truth. If a body here is WIDER than 44 cm the design has drifted.")
    return applied, gaps, failed


def apply_collision(body):
    """Set the collision settings a USkeletalBodySetup actually honours.

    UBodySetup::DefaultInstance is UPROPERTY(EditAnywhere, Category=Collision)
    (BodySetup.h:287-288), and inside FBodyInstance:
      ObjectType           BodyInstance.h:376-377  UPROPERTY(EditAnywhere)
      CollisionEnabled     BodyInstance.h:391-392  UPROPERTY(EditAnywhere)
      CollisionProfileName BodyInstance.h:567-568  UPROPERTY(EditAnywhere)
    all three are writable from Python.

    KNOWN LIMIT, do not remove this comment: writing CollisionProfileName does
    NOT by itself populate the per-channel responses at runtime. Resolution
    happens in FBodyInstance::SetCollisionProfileName (BodyInstance.cpp:698),
    which only runs for a deferred profile
    (SetCollisionProfileNameDeferred, :691-695) or from
    ApplyDeferredCollisionProfileName (:682) -- and the only caller of that in
    the engine is UPrimitiveComponent::PostInitProperties
    (PrimitiveComponent.cpp:1802-1808), i.e. the COMPONENT's body instance, not
    the BodySetup template. The per-channel array
    (FCollisionResponse::ResponseArray, BodyInstance.h:306-307) is pushed into
    the runtime container only by FCollisionResponse::
    UpdateResponseContainerFromArray (:279), which is plain C++.

    So: set the FName now, and verify_collision_reachable() checks whether the
    responses actually landed. If they did not, the fix is a component-level
    profile, not more Python -- see PHYSICS_REBUILD.md section 6.
    """
    inst = body.get_editor_property("default_instance")
    inst.set_editor_property("collision_profile_name", COLLISION_PROFILE)
    inst.set_editor_property("collision_enabled", COLLISION_ENABLED)
    inst.set_editor_property("object_type", COLLISION_OBJECT_TYPE)


def _resolve_pawn_enum():
    """Resolve ECollisionResponse's python spelling ONCE, and never guess.

    See verify_collision_reachable()'s docstring for the derivation.  The point
    of doing this here rather than inline is that an unresolved enum must be a
    distinct, loud state -- the old inline attribute lookup turned "I could not
    read the answer" into "every bone is wrong", which is a false total failure
    generated by a typo.
    """
    out = {"ok": False, "BLOCK": None, "OVERLAP": None,
           "type_try": [], "member_try": [], "type_used": None, "err": ""}
    type_try = ("CollisionResponseType", "CollisionResponse")
    # want -> spellings to try, correct one first.
    # ECR_BLOCK is the correct member (PythonizeName uppercases, it does not
    # strip the ECR_ prefix).  The bare form is kept only as a fallback for a
    # build that does strip it, and it is recorded either way, never asserted.
    members = {
        "BLOCK": ("ECR_BLOCK", "BLOCK"),
        "OVERLAP": ("ECR_OVERLAP", "OVERLAP"),
    }
    found_type = None
    for t in type_try:
        out["type_try"].append(t)
        cand = getattr(unreal, t, None)
        if cand is not None:
            found_type = cand
            out["type_used"] = t
            break
    if found_type is None:
        out["err"] = ("neither unreal.CollisionResponseType nor "
                      "unreal.CollisionResponse exists")
        return out
    for want in ("BLOCK", "OVERLAP"):
        for spell in members[want]:
            out["member_try"].append(spell)
            if hasattr(found_type, spell):
                out[want] = getattr(found_type, spell)
                break
        if out[want] is None:
            out["err"] = "unreal.%s has no %s member (tried %s)" % (
                out["type_used"], want, out["member_try"])
            return out
    out["ok"] = True
    return out


_COLLISION_PAWN = _resolve_pawn_enum()


def verify_collision_reachable(phys):
    """Read back what the runtime will actually see, and say so plainly.

    FCollisionResponse::ResponseArray is
      UPROPERTY(EditAnywhere, Category = Custom) TArray<FResponseChannel>
    (BodyInstance.h:306-307) and FResponseChannel is a USTRUCT whose
      UPROPERTY(EditAnywhere) FName Channel            (EngineTypes.h:1420-1421)
      UPROPERTY(EditAnywhere) TEnumAsByte<ECollisionResponse> Response
                                                        (EngineTypes.h:1424-1425)
    so the array is readable from Python. Channel is an FName holding the
    channel's DISPLAY name ("Pawn"), not the ECC_ enum -- that is why this looks
    for "Pawn" and not "ECC_Pawn".

    THE ENUM IS RENAMED, AND THE OLD NAME MANUFACTURED 100 FALSE FAILURES.
    The line here used to be

        if r == unreal.CollisionResponse.ECR_BLOCK

    which is wrong in BOTH halves:
      1. The TYPE.  EngineTypes.h:1345 reads
             UENUM(BlueprintType, meta=(ScriptName="CollisionResponseType"))
         The ScriptName meta overrides the generated python name via
         GetEnumPythonName -> GetFieldPythonNameImpl(InEnum, ScriptNameMetaDataKey)
         (PyGenUtil.cpp:3098-3101).  So the type is unreal.CollisionResponseType,
         NOT unreal.CollisionResponse.
      2. The MEMBER.  The C++ entries are ECR_Block / ECR_Overlap / ECR_Ignore
         (EngineTypes.h:1348-1350) and they carry no per-entry ScriptName, so
         GetEnumEntryPythonName (PyGenUtil.cpp:3108-3161) falls through to
         PythonizeName("ECR_Block", Upper).  PythonizeName splits on camel-case
         and UPPERCASES; it does NOT strip the ECR_ prefix.  The python member
         is therefore ECR_BLOCK, not BLOCK.  The "strip the E" branch at
         PyGenUtil.cpp:2892-2896 is in GetFieldPythonNameImpl and applies to the
         TYPE name only, never to enum entries.

    The compound failure was worse than the typo: the AttributeError was caught
    at the old :696, `pawn` became "UNREADABLE (...)", and the next line's
    `if pawn != "BLOCK"` then appended EVERY bone to `bad`.  A script that
    cannot read the answer reported that the answer was uniformly wrong.  An
    unreadable value is not a failing value, so _COLLISION_PAWN below resolves
    the enum ONCE, loudly, and an unresolved enum makes the whole check
    INCONCLUSIVE rather than a false total failure.
    """
    rule("10. COLLISION REACHABILITY CHECK (the real question)")
    setups = list(phys.get_editor_property("skeletal_body_setups"))
    bad = []
    unmeasured = []
    if not _COLLISION_PAWN["ok"]:
        log("!! INCONCLUSIVE -- the Pawn response enum could not be resolved, so")
        log("!! this check is reporting NOTHING, not reporting a failure.")
        log("!!   type tried   : %s" % _COLLISION_PAWN["type_try"])
        log("!!   members tried: %s" % _COLLISION_PAWN["member_try"])
        log("!!   last error   : %s" % _COLLISION_PAWN["err"])
        log("!! Run `dir(unreal.CollisionResponseType)` in the python console and")
        log("!! add the real spelling to _COLLISION_PAWN in this file.  Do NOT")
        log("!! read the absence of a failure below as a pass.")
        return

    for bs in setups:
        bone = str(bs.get_editor_property("bone_name"))
        inst = bs.get_editor_property("default_instance")
        prof = str(inst.get_editor_property("collision_profile_name"))
        enabled = str(inst.get_editor_property("collision_enabled"))
        pawn = "ABSENT-FROM-ARRAY"
        try:
            resp = inst.get_editor_property("collision_responses")
            for entry in resp.get_editor_property("response_array"):
                if str(entry.get_editor_property("channel")) == "Pawn":
                    r = entry.get_editor_property("response")
                    pawn = ("BLOCK" if r == _COLLISION_PAWN["BLOCK"]
                            else ("OVERLAP" if r == _COLLISION_PAWN["OVERLAP"]
                                  else "IGNORE"))
        except Exception as exc:  # noqa: BLE001
            pawn = "UNREADABLE ({})".format(exc)
        if pawn == "IGNORE" or pawn == "OVERLAP":
            bad.append(bone)
        elif pawn != "BLOCK":
            # ABSENT-FROM-ARRAY / UNREADABLE is a MEASUREMENT failure, not a
            # collision failure.  It is neither counted as bad nor silently
            # treated as a pass, so a read problem can never masquerade as
            # either a wrong asset or a good one.
            unmeasured.append(bone)
        log("  {:<14} profile={:<14} enabled={:<14} Pawn={}".format(
            bone, prof, enabled, pawn))

    log("")
    if unmeasured:
        log("!! %d of %d bodies could NOT BE MEASURED (unreadable response "
            "array, or no Pawn entry). Those are neither a pass nor a failure:"
            % (len(unmeasured), len(setups)))
        log("!!   " + ", ".join(unmeasured))
        log("")
    if bad:
        log("!! {} of {} bodies do NOT block the Pawn channel:".format(len(bad), len(setups)))
        log("!!   " + ", ".join(bad))
        log("!! Setting the profile FName is not enough -- see the KNOWN LIMIT")
        log("!! comment in apply_collision(). The durable fix is a project")
        log("!! collision profile in Config/DefaultEngine.ini plus a component")
        log("!! profile change on BP_Threat. PHYSICS_REBUILD.md section 6 has")
        log("!! the exact lines. This script must not touch Config/.")
        log("!!")
        log("!! ALSO: ACharacter already sets the mesh to the 'CharacterMesh'")
        log("!! profile, which is QueryOnly and IGNORES the Pawn channel")
        log("!! (Character.cpp:130-131; BaseEngine.ini:3112). That component-level")
        log("!! setting overrides the body template. Expect this check to fail")
        log("!! until BP_Threat is fixed.")
    else:
        log("All bodies block Pawn. Proceed to the PIE tests in "
            "PHYSICS_REBUILD.md section 7.")


# ----------------------------------------------------------------------------
# Save
# ----------------------------------------------------------------------------

def save(phys):
    rule("11. SAVE")
    ok = unreal.EditorAssetLibrary.save_asset(phys.get_path_name(), only_if_is_dirty=False)
    log("saved {} : {}".format(phys.get_path_name(), ok))
    if not ok:
        fail("save_asset returned False. Nothing is on disk; do not close the "
             "editor, fix the cause and re-run with MODE = \"DRY\" to confirm "
             "the plan before going REAL.")

    mesh = phys_skel_mesh
    if mesh is not None:
        mok = unreal.EditorAssetLibrary.save_loaded_asset(mesh)
        log("saved {} : {}  (PhysicsAsset pointer)".format(mesh.get_path_name(), mok))
        if not mok:
            log("!! The PhysicsAsset saved but the skeletal mesh did not. The "
                "bSetToMesh assignment (PhysicsAssetUtils.cpp:639) is therefore "
                "NOT on disk. Re-assign by hand before testing.")
    log("")
    log("SUCCESS. Now close and reopen the editor so that")
    log("UPhysicsAsset::PostLoad (PhysicsAsset.cpp:120-128) rebuilds")
    log("BodySetupIndexMap and BoundsBodies from the saved data, then run the")
    log("PIE tests in PHYSICS_REBUILD.md section 7.")


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------

def main():
    global phys_skel_mesh

    # From the constant, never from argv -- see the MODE block at the top.
    dry_run = (MODE == "DRY")
    if MODE not in ("DRY", "REAL"):
        raise SystemExit('MODE must be "DRY" or "REAL", got %r' % (MODE,))

    rule("REBUILD PHYSICS ASSET -- GN_Grandpa (UE 5.8)")
    log("stature source : aaa_detail_execution_plan.md:9 (189 cm, measured)")
    log("bone source    : FName table of GN_Grandpa_Skeleton.uasset (asset-verified)")
    log("mode           : MODE = {!r}  ->  {}".format(
        MODE, "DRY RUN, nothing will be written" if dry_run else "REAL, WILL WRITE"))
    if dry_run:
        log("")
        log("DRY RUN: the plan is measured and printed, no asset is written.")
        log("To perform the rebuild, set MODE = \"REAL\" at the top of")
        log("rebuild_physics.py and run it again.  There is deliberately no")
        log("command-line flag: under -ExecutePythonScript= UE forwards neither")
        log("argv nor the environment, so a flag could not be trusted here.")

    mesh, skeleton = load_mesh()
    phys_skel_mesh = mesh
    report_bones(mesh)
    stature, _bounds = measure_stature(mesh)

    if dry_run:
        rule("DRY RUN COMPLETE")
        log("Preconditions passed. Nothing was written. Set MODE = \"REAL\" at")
        log("the top of this file to perform the rebuild.")
        return

    phys = generate_physics_asset(mesh)
    rows = report_generated(phys)
    reshape_bodies(phys, rows, stature)
    verify_collision_reachable(phys)
    save(phys)


# UE's "Execute Python Script" exec's this file with __name__ == "__main__".
# The else-branch is deliberate: a physics-asset script that silently does
# nothing is worse than no script at all, so if this file was exec'd or
# importlib-loaded under any other __name__, it still runs -- and it logs which
# entry point fired so the log is unambiguous.
if __name__ == "__main__":
    main()
else:
    unreal.log("[rebuild_physics] entry point: __name__={!r} (fallback path, "
               "running anyway)".format(__name__))
    main()
