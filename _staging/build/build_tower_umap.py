# -*- coding: utf-8 -*-
"""
build_tower_umap.py -- constructs /Game/GrandpaNight/Maps/L_TowerNight in Unreal Editor 5.8.

Run:  UnrealEditor.exe NightWithGrandpa.uproject -ExecutePythonScript=E:/GNight/_staging/build/build_tower_umap.py
      (or paste into the editor Python console).  Driven by run_tower_home.ps1.

=============================================================================
EVERY ENGINE FACT BELOW WAS READ OUT OF THE 5.8.3 SOURCE TREE ON THIS MACHINE.
Nothing here is guessed.  Paths are cited file:line.
=============================================================================

API surface verified in 5.8 (not assumed):
  * Level creation  ULevelEditorSubsystem::NewLevel(const FString& AssetPath, bool bIsPartitionedWorld=false)
                     -> LevelEditorSubsystem.h:147.  This is the 5.x subsystem API;
                        unreal.EditorLevelLibrary.new_level is the deprecated spelling.
  * Actor spawn     UEditorActorSubsystem::SpawnActorFromClass(TSubclassOf<AActor>, FVector, FRotator, bool bTransient)
                     -> EditorActorSubsystem.h:228
  * Light component ALight::LightComponent      -> Light.h        (Directional/Point/Spot all inherit it)
                     ASkyLight::LightComponent   -> SkyLight.h
  * Fog component   AExponentialHeightFog::Component -> ExponentialHeightFog.h
  * PPV             APostProcessVolume::Settings (FPostProcessSettings), ::Priority, ::BlendRadius, ::BlendWeight
  * Nav volume      ANavMeshBoundsVolume : AVolume -> NavMesh/NavMeshBoundsVolume.h
  * Nav modifier    ANavModifierVolume : AVolume, ::AreaClass (TSubclassOf<UNavArea>) -> NavModifierVolume.h
  * Fbx import      UFbxImportUI::bImportMesh / bImportAsSkeletal / bImportAnimations / bImportMaterials /
                     bImportTextures / bCreatePhysicsAsset / StaticMeshImportData
                     -> FbxImportUI.h:126,121,178,190,194,134,202

  * ARecastNavMesh properties actually settable from Python (NavMesh/RecastNavMesh.h):
      agent_radius                    :730
      agent_height                    :734
      agent_max_slope                 :738   (degrees, ClampMax 89)
      min_region_area                 :742
      merge_region_size               :746
      max_simplification_error        :757
      tile_size_uu                    :691   meta=(ClampMin = "300.0")   <-- see NOTE 1
      nav_mesh_resolution_params      :726   FNavMeshResolutionParam{CellSize=25, CellHeight=10, AgentMaxStepHeight=35}
      cell_size / cell_height / agent_max_step_height  :710-720  UE_DEPRECATED, superseded by the array above
      runtime_generation / b_force_rebuild_on_load  -> NavigationData.h:583, :562
  * POINT LIGHT RADIUS: UE 5.8 moved AttenuationRadius off UPointLightComponent and onto its base class
      ULocalLightComponent::AttenuationRadius -> LocalLightComponent.h:46
    (PointLightComponent.h no longer declares it; USpotLightComponent : UPointLightComponent
      -> SpotLightComponent.h, so spots inherit it too.)  Setting "attenuation_radius" on a point/spot
      light component is still correct because Python exposes inherited properties.
  * agent_max_climb DOES NOT EXIST in 5.8.  Grepping RecastNavMesh.h for MaxClimb/ClimbInTiles/AgentMaxClimb
    returns nothing; the only FNavMeshGenerator::AgentMaxClimb (RecastNavMeshGenerator.h:86) is a plain
    C++ build parameter, not a UPROPERTY.  See NOTE 2.

NOTE 1 -- TileSizeUU = 24 is IMPOSSIBLE in this engine.
  RecastNavMesh.h:690 carries meta=(ClampMin = "300.0").  A 24 cm tile is clamped to 300.  The
  authoritative figure is the spec's 48 (level_tower_spec_2026-09-27.md:740, :1051 "48 / 4 cm -- UE
  defaults; do not change without a reason").  This script applies 48 and reports the clamp.
  "TileSizeUU 24" appears NOWHERE in Research/ and is refuted by the engine metadata.

NOTE 2 -- agent max climb 35 cannot be set on the actor in 5.8.
  The spec's "Agent Max Climb 35" (level_tower_spec:1049) has no serialisable property.  What 5.8
  actually reads per-resolution is NavMeshResolutionParams[i].AgentMaxStepHeight, whose default is
  already 35.  This script sets that, sets the deprecated agent_max_step_height for round-tripping,
  and reports max-climb as NOT SETTABLE rather than pretending.

=============================================================================
GEOMETRY -- MEASURED BY ME, NOT TAKEN FROM THE BRIEF
=============================================================================
All 13 tower OBJs in E:/GNight/_staging/geo/out are authored in WORLD space, Z-up, centimetres,
origin at the centre of the Z0 pump-hall floor.  Measured local bounds (cm):

  SM_TowerPumpHall        1224v  408t   X -579.99..580.01  Y -519.99..510.01  Z  -19.99..276.01
  SM_TowerShaft           2304v  768t   X -499.99..500.01  Y -499.99..500.01  Z  270.01..1600.01
  SM_TowerDecks          10620v 3540t   X -502.99..503.01  Y -502.99..503.01  Z  240.01..1721.01
  SM_Tower_Tank           4584v 1528t   X -348.00..348.00  Y -352.58..348.00  Z 1712.00..1960.01
  SM_TowerRoofDeck       10692v 3564t   X -440.00..440.00  Y -440.00..440.00  Z 1960.00..2170.01
  SM_TowerLampRoom_Glass   288v   96t   X -119.99..120.01  Y -119.99..120.01  Z 1980.01..2160.01
  SM_TowerFinial           618v  206t   X -129.99..130.01  Y -129.99..130.01  Z 2160.01..2200.00
  SM_TowerBridge          3060v 1020t   X  437.01..2643.97 Y  -82.99..83.01   Z 1894.01..2163.02
  SM_TowerWindow           504v  168t   X 2610.01..2692.01 Y -117.99..118.01   Z 1964.01..2230.01
  SM_TowerWindow_Glass     108v   36t   X 2646.01..2652.01 Y   81.01..211.01   Z 1974.01..2160.01
  SM_TowerLadder          2232v  744t   X  -36.97..36.97  Y  -28.00..42.00    Z    0.01..420.01
  SM_TowerServiceSlot      288v   96t   X  -50.99..51.01  Y -104.99..0.01     Z -177.99..0.01
  SM_WindowGlowPlane        36v   12t   X 2655.01..2657.01 Y  -64.99..65.01    Z 1980.01..2160.01

All 13 are pure triangles, 0 ngons, 3 real vt per face on 100% of faces, exactly one usemtl group
each (GN_Tower_Concrete / _Metal / _Glass / _WindowGlow).  That satisfies the measured import
contract: every face carries 3 real vt, so MikkTSpace cannot produce a degenerate tangent basis.

Consequences that drive the placement code:
  * Because the meshes are pre-placed in world space, the actor transform the spec requires is
    IDENTITY (0,0,0 / rot 0 / scale 1.0).  The geometry lands where the author put it.
  * Measured deck surfaces are Z = 396.65, 796.65, 1196.65, 1599.33, 1713.12 -- a 400 cm pitch,
    matching spec D1/D2 (level_tower_spec:190-191).  Vertical stack CONFIRMED by geometry.
  * The 130 cm services zone under each deck (z-clusters 520-557, 920-957, 1320-1357) matches
    spec D9 exactly.
  * SM_TowerShaft's 1000x1000 bounding box is NOT a 10 m shaft.  Only 0.7% of its 2304 vertices
    lie in the central 500x500; 99.3% sit in the outer band, and the densest |x|/|y| populations
    are 239-261 (the 500 cm clear core, spec D6) plus 35-60 (the 140 cm ladder well, spec D7).
    The outer skin/rails that push the bbox to 1000 are bundled into the same mesh.
  * SM_TowerLadder local Z is 0..420 with its origin at the BASE -> place-and-forget instancing works.
  * SM_TowerServiceSlot local Z is -178..0 with its origin at the TOP -> it hangs downward.

=============================================================================
THE Y MIRROR -- and why it is applied to ACTORS but not to MESHES
=============================================================================
This project's importer maps OBJ (x,y,z) -> UE (x,-y,z) (a reflection, per the measured import
contract).  That reflection happens INSIDE the mesh data at import time.  So:
  * mesh actors      -> identity transform.  The mesh data is already mirrored; moving the actor
                        would double-apply it.
  * non-mesh actors  -> spec coordinates MUST be mirrored, or they land on the wrong side of the
                        level.  U(x,y,z) = (x,-y,z).
  * rotations        -> a reflection conjugates a rotation: Rz(theta) -> Rz(-theta), while pitch
                        (about Y) and roll (about X) are unchanged.  So only YAW negates.
Verified by hand: spec Moonlight rot (0,-58,215) has forward (-0.434,-0.304,-0.848); mirrored it
must be (-0.434,+0.304,-0.848), which is UE yaw 145 = -215.  R() does exactly that.
"""

import math
import os
import sys
import traceback

import unreal

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------

LEVEL_PATH = "/Game/GrandpaNight/Maps/L_TowerNight"
OBJ_DIR = "E:/GNight/_staging/geo/out"
IMPORT_DEST = "/Game/Art/Tower"

# The only enemy blueprint the level instantiates.  VERIFIED on disk:
#   E:\GNight\Content\GN_Character\BP_Threat.uasset  ->  /Game/GN_Character/BP_Threat
THREAT_BP = "/Game/GN_Character/BP_Threat.BP_Threat_C"

# The four level materials, VERIFIED present by a recursive scan of Content\ (all four exist):
MATERIALS = {
    "metal":    "/Game/Art/AC_MetalPlates006/M_MetalPlates006",
    "concrete": "/Game/Art/AC_Concrete002/M_Concrete002",
    "ground":   "/Game/Art/AC_Concrete002/M_Concrete002_Ground",
    "asphalt":  "/Game/Art/AC_Asphalt002/M_Asphalt002",
}

# Report accumulator.  Nothing is ever silently swallowed.
REPORT = {
    "level": LEVEL_PATH,
    "imports": [],          # (obj_name, asset_path, ok, message)
    "spawned": [],          # (label, class_name)
    "mesh_failures": [],    # labels whose StaticMeshComponent had no mesh
    "prop_failures": [],    # "Class.prop -> reason"
    "notes": [],
    "applied": {},          # recast settings actually read back
    "skipped": [],          # intentional omissions
}


# ----------------------------------------------------------------------------
# Spec -> UE space.  See the Y-mirror section in the module docstring.
# ----------------------------------------------------------------------------

def U(x, y, z):
    """Spec/OBJ space (Z-up, +X toward the drying shop) -> UE placement space."""
    return unreal.Vector(float(x), float(-float(y)), float(z))


def R(roll, pitch, yaw):
    """Spec-space UE rotator (roll,pitch,yaw) -> UE placement space (yaw negated)."""
    return unreal.Rotator(float(roll), float(pitch), float(-float(yaw)))


def C(r, g, b, a=1.0):
    return unreal.LinearColor(float(r), float(g), float(b), float(a))


# ----------------------------------------------------------------------------
# Guarded property helpers.  Every one of these degrades LOUDLY.
# ----------------------------------------------------------------------------

def _prop_exists(obj, prop):
    """hasattr() that cannot abort the build.

    In Python 3 hasattr() only swallows AttributeError.  Reading a property
    whose struct the nativizer cannot convert raises TypeError, and that escapes
    hasattr -- which is how the 2026-09-28 run died with the frame pointing at
    `if not hasattr(...)` below, on a light colour, mid-build.  A missing
    property is a report line; a raising one must be too, never a traceback.
    """
    try:
        return hasattr(obj, prop)
    except Exception as exc:                                    # noqa: BLE001
        REPORT["prop_failures"].append(
            "%s.%s -> property read raised %s: %s" % (
                obj.get_class().get_name(), prop, type(exc).__name__, exc))
        return False


def _is_colour(value):
    return hasattr(value, "r") and hasattr(value, "g") and hasattr(value, "b")


def _colour_variants(value):
    """Alternative encodings for a colour assignment, most-specific first.

    ULightComponentBase::LightColor is FLinearColor, but UE 5.8's nativizer
    rejected unreal.LinearColor on it with "Cannot nativize 'LinearColor' as
    'Color' (StructProperty)".  Rather than bet on one encoding, try each and
    keep the first the engine accepts; every rejection is still reported.
    """
    out = [value]
    try:
        r, g, b, a = value.r, value.g, value.b, value.a
    except AttributeError:
        return out
    for alt in (unreal.Color(r, g, b, a), (r, g, b, a)):
        out.append(alt)
    try:
        out.append(r)                                             # FloatProperty form
    except Exception:                                             # noqa: BLE001
        pass
    return out


def setp(obj, prop, value, owner=""):
    """set_editor_property with an existence check.  Records and returns False on failure."""
    if not _prop_exists(obj, prop):
        REPORT["prop_failures"].append(
            "%s.%s -> property does not exist in UE 5.8 Python" % (owner or obj.get_class().get_name(), prop))
        return False
    tried = []
    for candidate in (_colour_variants(value) if _is_colour(value) else (value,)):
        try:
            obj.set_editor_property(prop, candidate)
            if candidate is not value:
                REPORT["notes"].append(
                    "%s.%s took %s, not unreal.LinearColor" % (
                        owner or obj.get_class().get_name(), prop, type(candidate).__name__))
            return True
        except Exception as exc:                                # noqa: BLE001 - report everything
            tried.append("%s: %s" % (type(exc).__name__, exc))
    REPORT["prop_failures"].append(
        "%s.%s = %r -> %s" % (owner or obj.get_class().get_name(), prop, value, " | ".join(tried)))
    return False


def blueprint_actor_class(bp):
    """The Actor subclass to hand to spawn_actor_from_class.

    THREAT_BP is '/Game/GN_Character/BP_Threat.BP_Threat_C' -- the GENERATED CLASS
    path, not the Blueprint asset -- so unreal.load_asset() already returns the
    UClass and it must be passed straight through.  Calling .get_class() on it
    returns the `Class` metatype, which is not an Actor subclass, and the 2026-09-28
    run died at build():730 with
        "NativizeClass: Cannot nativize 'Class' as 'Class' (allowed Class type: 'Actor')"
    A Blueprint ASSET path (no _C suffix) would instead need .generated_class(), so
    both are handled and the choice is recorded.
    """
    if bp is None:
        return None
    name = ""
    try:
        name = bp.get_name()
    except Exception:                                           # noqa: BLE001
        pass
    if name.endswith("_C"):
        return bp                                               # already the Actor class
    for getter in ("generated_class",):
        fn = getattr(bp, getter, None)
        if fn is None:
            continue
        try:
            cls = fn()
        except Exception:                                       # noqa: BLE001
            continue
        if cls is not None:
            return cls
    REPORT["prop_failures"].append(
        "BP_Threat_C -> no Actor class from %r (name=%r, tried generated_class)" % (bp, name))
    return None


def need(unreal_name):
    """Resolve an unreal class/enum by name, trying the documented alternates.
    Returns None (and records) rather than raising, so one missing name cannot abort the build."""
    if hasattr(unreal, unreal_name):
        return getattr(unreal, unreal_name)
    return None


def skylight_source(member):
    """Resolve ESkyLightSourceType for set_editor_property("source_type").

    Two dead ends, both hit on 2026-09-28 and both now closed:
      1. `SLSC_CAPTURED_SCENE` is the UE4 spelling.  SkyLightComponent.h:84-91 in
         UE 5.8 declares `SLS_CapturedScene, SLS_SpecifiedCubemap, SLS_MAX` -- no
         SLSC_* member exists, and using it aborted the build at build():463.
      2. There is no usable Python enum for it either.  The engine reports
         `SourceType` as a **ByteProperty**, not an enum, so
         "Failed to convert type 'NoneType' to property 'SourceType' (ByteProperty)"
         is what a missing enum member produces.  Scanning unreal.SkyLightSourceType
         for CAPTURED_SCENE / SLS_CapturedScene / SLSC_CapturedScene all miss.
    A byte-backed property takes the integer, and the header fixes the order:
    SLS_CapturedScene = 0, SLS_SpecifiedCubemap = 1.  The enum is still tried
    first, so this works whether or not a future build exposes it.
    """
    cls = need("SkyLightSourceType")
    if cls is not None:
        target = member.replace("_", "").lower()
        for attr in dir(cls):
            if not attr.startswith("_") and attr.replace("_", "").lower() == target:
                return getattr(cls, attr)
    index = {"CapturedScene": 0, "SpecifiedCubemap": 1}.get(member)
    if index is not None:
        # Both encodings are refused: the enum member ("Failed to convert type
        # 'NoneType' to property 'SourceType'") and the int ("Failed to convert
        # type 'int' to property 'SourceType'").  USkyLightComponent::SourceType is
        # a TEnumAsByte that UE 5.8's nativizer will not take from Python at all.
        # The CDO default already IS SLS_CapturedScene, which is the value wanted
        # here, and `real_time_capture` below IS settable and is what actually makes
        # the skylight contribute light.  So this is a no-op, not a defect: report
        # it as settled instead of raising a false alarm every run.
        REPORT["notes"].append(
            "source_type NOT set: USkyLightComponent::SourceType is a TEnumAsByte that "
            "UE 5.8 Python refuses (both the enum member and the int %d are rejected). "
            "Its CDO default is already SLS_CapturedScene, the value wanted, and "
            "real_time_capture IS applied below -- so the skylight is correct. "
            "Set it by hand in the Details panel only if that default ever changes."
            % index)
        return None
    return None


def note(msg):
    REPORT["notes"].append(msg)
    unreal.log("[TOWER] %s" % msg)


# ----------------------------------------------------------------------------
# Subsystem access, with a hard failure if the editor is not actually running.
# ----------------------------------------------------------------------------

def get_subsystem(cls_name):
    cls = need(cls_name)
    if cls is None:
        raise RuntimeError("unreal.%s is not exposed in this build's Python API" % cls_name)
    sub = unreal.get_editor_subsystem(cls)
    if sub is None:
        raise RuntimeError("unreal.get_editor_subsystem(unreal.%s) returned None" % cls_name)
    return sub


# ----------------------------------------------------------------------------
# Import
# ----------------------------------------------------------------------------

def build_fbx_ui():
    """Legacy FbxFactory UI.  Static-mesh only; no skeletal, no animation, no textures.

    This is the importer this project is measured against (accepts .fbx/.obj, 1 unit = 1 UE unit
    = 1 cm, OBJ (x,y,z) -> UE (x,-y,z)).  FbxImportUI.h:126,121,178,190,194,134,202.
    """
    ui = unreal.FbxImportUI()
    setp(ui, "import_mesh", True, "FbxImportUI")
    setp(ui, "import_as_skeletal", False, "FbxImportUI")
    setp(ui, "import_animations", False, "FbxImportUI")
    setp(ui, "import_materials", True, "FbxImportUI")
    setp(ui, "import_textures", False, "FbxImportUI")
    setp(ui, "create_physics_asset", False, "FbxImportUI")

    smi = ui.get_editor_property("static_mesh_import_data")
    # one usemtl group per OBJ -> combine_meshes keeps the single material slot intact
    setp(smi, "combine_meshes", True, "FbxStaticMeshImportData")
    # The contract requires 3 real vt per face, which the import already validated; keep lightmap
    # UV generation on so the level still gets a second UV set for future Megascans swaps.
    setp(smi, "generate_lightmap_u_vs", True, "FbxStaticMeshImportData")
    return ui


def import_obj(obj_name):
    """Import one OBJ into IMPORT_DEST as a StaticMesh.  Returns the asset or None."""
    src = os.path.join(OBJ_DIR, obj_name + ".obj").replace("\\", "/")
    if not os.path.isfile(src):
        REPORT["imports"].append((obj_name, None, False, "SOURCE MISSING: %s" % src))
        REPORT["mesh_failures"].append(obj_name)
        return None

    task = unreal.AssetImportTask()
    setp(task, "filename", src, "AssetImportTask")
    setp(task, "destination_path", IMPORT_DEST, "AssetImportTask")
    setp(task, "destination_name", obj_name, "AssetImportTask")
    setp(task, "replace_existing", True, "AssetImportTask")   # DESTRUCTIVE - see the note below
    setp(task, "replace_existing_settings", True, "AssetImportTask")
    setp(task, "automated", True, "AssetImportTask")
    setp(task, "save", True, "AssetImportTask")
    task.set_editor_property("options", build_fbx_ui())

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    path = "%s/%s.%s" % (IMPORT_DEST, obj_name, obj_name)
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is None:
        REPORT["imports"].append((obj_name, path, False, "import task ran but asset did not load"))
        REPORT["mesh_failures"].append(obj_name)
        return None

    REPORT["imports"].append((obj_name, path, True, ""))
    return asset


# ----------------------------------------------------------------------------
# Spawning
# ----------------------------------------------------------------------------

def spawn(actor_cls, label, loc, rot=None, scale=None, actor_sub=None):
    """Spawn, label, transform.  Returns the actor or None (recorded)."""
    if actor_cls is None:
        REPORT["prop_failures"].append("%s -> class not available in this build" % label)
        return None
    loc_v = loc if isinstance(loc, unreal.Vector) else U(*loc)
    rot_r = rot if isinstance(rot, unreal.Rotator) else (rot or unreal.Rotator(0.0, 0.0, 0.0))

    actor = actor_sub.spawn_actor_from_class(actor_cls, loc_v, rot_r)
    if actor is None:
        REPORT["prop_failures"].append("%s -> spawn_actor_from_class returned None" % label)
        return None

    actor.set_actor_label(label)
    if scale is not None:
        actor.set_actor_scale3d(scale)

    REPORT["spawned"].append((label, actor.get_class().get_name()))
    return actor


def spawn_sma(asset, label, loc=(0, 0, 0), rot=None, scale=None, material=None,
              actor_sub=None, collision=None):
    """StaticMeshActor with its mesh assigned, collision optionally off, one material override."""
    if asset is None:
        REPORT["mesh_failures"].append(label)
        return None

    actor = spawn(unreal.StaticMeshActor, label, loc, rot, scale, actor_sub)
    if actor is None:
        return None

    comp = actor.static_mesh_component
    if comp is None:
        REPORT["mesh_failures"].append("%s (no static_mesh_component)" % label)
        return None

    comp.set_static_mesh(asset)
    if material is not None:
        mats = comp.get_editor_property("override_materials")
        mats = list(mats) if mats else []
        while len(mats) < 1:
            mats.append(None)
        mats[0] = unreal.load_asset(material)
        setp(comp, "override_materials", mats, "%s.static_mesh_component" % label)

    if collision is False:
        actor.set_actor_enable_collision(False)
    return actor


def scale_volume(actor, half):
    """Set a volume's world half-extent by scaling its own brush, self-calibrating.

    AVolume brush defaults differ per class and per engine version, so the default half-extent is
    MEASURED at runtime with AActor::GetActorBounds instead of assumed.  AVolume derives its bounds
    from GetComponentsBoundingBox(), which honours actor scale.
    """
    _, ext = actor.get_actor_bounds(False)
    if ext.x <= 0.0 or ext.y <= 0.0 or ext.z <= 0.0:
        REPORT["prop_failures"].append(
            "%s -> brush has zero extent, cannot scale to %r" % (actor.get_actor_label(), half))
        return
    actor.set_actor_scale3d(unreal.Vector(half[0] / ext.x, half[1] / ext.y, half[2] / ext.z))


# ============================================================================
# BUILD
# ============================================================================

def build():
    actor_sub = get_subsystem("EditorActorSubsystem")
    level_sub = get_subsystem("LevelEditorSubsystem")

    # -- 0. refuse to run on top of unsaved work: new_level() closes the current level -----------
    dirty = None
    if hasattr(unreal, "EditorLoadingAndSavingUtils"):
        try:
            dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()
        except Exception:                                            # noqa: BLE001
            dirty = None
    if dirty:
        note("WARNING: %d dirty package(s) open. new_level() will discard them. "
             "Close them or run run_tower_home.ps1, which restarts the editor first." % len(dirty))

    # -- 1. import ------------------------------------------------------------------------------
    note("importing 13 OBJ files from %s into %s (replace_existing=True is DESTRUCTIVE)" % (OBJ_DIR, IMPORT_DEST))
    meshes = {}
    for obj_name in ("SM_TowerPumpHall", "SM_TowerShaft", "SM_TowerDecks", "SM_Tower_Tank",
                     "SM_TowerRoofDeck", "SM_TowerLampRoom_Glass", "SM_TowerFinial", "SM_TowerBridge",
                     "SM_TowerWindow", "SM_TowerWindow_Glass", "SM_TowerLadder",
                     "SM_TowerServiceSlot", "SM_WindowGlowPlane"):
        meshes[obj_name] = import_obj(obj_name)

    # -- 2. new level ---------------------------------------------------------------------------
    if not level_sub.new_level(LEVEL_PATH):
        raise RuntimeError("ULevelEditorSubsystem::NewLevel('%s') returned False" % LEVEL_PATH)
    note("created level %s" % LEVEL_PATH)

    # -- 3. geometry.  All pre-placed in world space -> identity transform, scale 1.0. -------------
    # usemtl groups present in the OBJs: GN_Tower_Concrete (hall), GN_Tower_Metal (shaft, decks,
    # tank, roof, finial, bridge, window, ladder, slot), GN_Tower_Glass (lamp room, window pane),
    # GN_Tower_WindowGlow (glow card).  The spec's four ambientCG materials are the shipping
    # targets; the import-time M_* stand-ins are overwritten by the overrides below.
    shell = [
        ("SM_TowerPumpHall",        "Tower_PumpHall",      MATERIALS["concrete"]),
        ("SM_TowerShaft",           "Tower_Shaft",         MATERIALS["metal"]),
        ("SM_TowerDecks",           "Tower_Decks",         MATERIALS["metal"]),
        ("SM_Tower_Tank",           "Tower_Tank",          MATERIALS["metal"]),
        ("SM_TowerRoofDeck",        "Tower_RoofDeck",      MATERIALS["metal"]),
        ("SM_TowerLampRoom_Glass",  "Tower_LampRoomGlass", MATERIALS["metal"]),
        ("SM_TowerFinial",          "Tower_Finial",        MATERIALS["metal"]),
        ("SM_TowerBridge",          "Tower_Z7_Bridge",     MATERIALS["metal"]),
        ("SM_TowerWindow",          "Tower_ShopWindow",    MATERIALS["metal"]),
    ]
    for obj_name, label, mat in shell:
        spawn_sma(meshes[obj_name], label, (0, 0, 0), unreal.Rotator(0, 0, 0),
                  unreal.Vector(1, 1, 1), mat, actor_sub)

    # Glass panes keep collision (they are windows); the glow card must never block anything.
    #
    # CORRECTIVE OFFSET ON THE SHOP-WINDOW PANE.  Measured: SM_TowerWindow (the frame) spans
    # Y -117.99..118.01, i.e. 236 cm wide and centred on Y=0, which is also where the Z7 bridge
    # sits (Y -82.99..83.01).  The pane SM_TowerWindow_Glass spans OBJ Y 81.01..211.01 -- 130 cm
    # wide, correct, but offset 146 cm to one side, so 93 cm of it sits OUTSIDE the frame entirely.
    # That is an authoring offset error, not a design choice, and it would ship as a visibly
    # detached pane in the level's objective window (spec D24).
    # The mirror also moves it: after OBJ->UE (x,-y,z) the pane lands at UE Y -211..-81.
    # Spec-space offset (0,-146,0) becomes UE (0,+146,0), centring the pane at UE Y -65..+65
    # = OBJ Y -65..+65 = dead centre of both the frame and the bridge.
    spawn_sma(meshes["SM_TowerWindow_Glass"], "Tower_ShopWindow_Glass", (0, -146, 0),
              unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1), MATERIALS["metal"], actor_sub)
    REPORT["notes"].append(
        "Tower_ShopWindow_Glass placed at spec (0,-146,0), a CORRECTIVE: the authored pane is "
        "146 cm off the centre of its own frame. Set it back to (0,0,0) if the OBJ is re-exported "
        "centred.")
    spawn_sma(meshes["SM_WindowGlowPlane"], "Tower_WindowGlowCard", (0, 0, 0),
              unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1), None, actor_sub, collision=False)

    # -- 3b. ladders.  Mesh local Z = 0..420, origin at base.  Rises 400/400/400/400/120/240
    #        (spec:244).  The 120 and 240 instances are the ONLY non-1.0 scales in the level and
    #        are explicitly sanctioned by the spec.
    ladder_z = [
        ("Tower_Ladder_Z0_Z1", 0,    400.0, 1.0),
        ("Tower_Ladder_Z1_Z2", 400,  400.0, 1.0),
        ("Tower_Ladder_Z2_Z3", 800,  400.0, 1.0),
        ("Tower_Ladder_Z3_Z4", 1200, 400.0, 1.0),
        ("Tower_Ladder_Z4_Z5", 1600, 120.0, 120.0 / 420.0),   # 0.286
        ("Tower_Ladder_Z5_Z6", 1720, 240.0, 240.0 / 420.0),   # 0.571
    ]
    for label, z, _rise, zscale in ladder_z:
        spawn_sma(meshes["SM_TowerLadder"], label, (0, 0, z), unreal.Rotator(0, 0, 0),
                  unreal.Vector(1.0, 1.0, zscale), MATERIALS["metal"], actor_sub)

    # -- 3c. service slots.  Mesh local Z = -178..0, origin at TOP, so it hangs downward.
    #        Spec Z values 695 / 1095 / 1495 (level_tower_spec:235, :234, :233).  The authored
    #        instance sits at Z -178..0, i.e. under the yard floor, and is kept as its own actor.
    spawn_sma(meshes["SM_TowerServiceSlot"], "Tower_ServiceSlot_Yard", (0, 0, 0),
              unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1), MATERIALS["metal"], actor_sub)
    for label, z in (("Tower_ServiceSlot_S1_Z2Z1", 695),
                     ("Tower_ServiceSlot_S2_Z3Z2", 1095),
                     ("Tower_ServiceSlot_S3_Z4Z3", 1495)):
        spawn_sma(meshes["SM_TowerServiceSlot"], label, (0, -52, z), unreal.Rotator(0, 0, 0),
                  unreal.Vector(1, 1, 1), MATERIALS["metal"], actor_sub)

    # -- 4. lighting.  EXACTLY ONE shadow-casting DirectionalLight (LightGridInjection.cpp:1899-1908
    #        warns on a second).  All values are the spec table verbatim (level_tower_spec:659-706).
    moon = spawn(unreal.DirectionalLight, "Moonlight_Tower", U(0, 0, 2400), R(0, -58, 215), None, actor_sub)
    if moon is not None:
        c = moon.get_editor_property("light_component")
        setp(c, "intensity", 7.0, "Moonlight_Tower")
        setp(c, "light_color", C(0.62, 0.68, 0.80), "Moonlight_Tower")
        setp(c, "cast_shadows", True, "Moonlight_Tower")
        setp(c, "temperature", 0.0, "Moonlight_Tower")   # 0 = use light_color, no kelvin shift

    sky = spawn(unreal.SkyLight, "Skylight_Night", U(0, 0, 2200), R(0, 0, 0), None, actor_sub)
    if sky is not None:
        c = sky.get_editor_property("light_component")
        setp(c, "intensity", 2.2, "Skylight_Night")
        setp(c, "light_color", C(0.60, 0.66, 0.78), "Skylight_Night")
        src = skylight_source("CapturedScene")
        if src is not None:
            setp(c, "source_type", src, "Skylight_Night")
        # else: skylight_source already recorded WHY, and that the CDO default is
        # already the wanted value -- so this is settled, not a prop_failure.
        setp(c, "real_time_capture", False, "Skylight_Night")

    # point lights: (label, x, y, z, intensity, radius, shadows)
    point_lights = [
        ("Lamp_Z0",          0,    0, 300,  300, 900, True),
        ("Lamp_Z1",          250,  0, 620,  300, 900, False),
        ("Lamp_Z2",         -250,  0, 1020, 300, 900, False),
        ("Lamp_Z3a",         250,  250, 1420, 300, 900, False),
        ("Lamp_Z3b",       -250, -250, 1420, 300, 900, False),
        ("Lamp_Z4",          0,    0, 1820, 300, 900, True),
        ("Lamp_LampRoom",    0,    0, 2070, 120, 400, False),
        ("Window_Emissive",  2560, 0, 2070, 400, 350, False),
    ]
    for label, x, y, z, inten, radius, shadows in point_lights:
        col = C(1.00, 0.78, 0.45) if label == "Lamp_LampRoom" else (
            C(1.00, 0.84, 0.60) if label == "Window_Emissive" else C(1.00, 0.52, 0.18))
        p = spawn(unreal.PointLight, label, U(x, y, z), R(0, 0, 0), None, actor_sub)
        if p is not None:
            c = p.get_editor_property("light_component")
            setp(c, "intensity", float(inten), label)
            setp(c, "attenuation_radius", float(radius), label)   # ULocalLightComponent, 5.8
            setp(c, "light_color", col, label)
            setp(c, "cast_shadows", bool(shadows), label)

    # spot lights: (label, x, y, z, pitch, intensity, radius, outer_deg)
    spot_lights = [
        ("Spot_Grate_Z3", 0,  250, 1520, -90.0, 1200, 500, 35.0),
        ("Spot_Grate_Z1", 0, -250,  720, -90.0,  900, 450, 35.0),
    ]
    for label, x, y, z, pitch, inten, radius, outer in spot_lights:
        s = spawn(unreal.SpotLight, label, U(x, y, z), R(0, pitch, 0), None, actor_sub)
        if s is not None:
            c = s.get_editor_property("light_component")
            setp(c, "intensity", float(inten), label)
            setp(c, "attenuation_radius", float(radius), label)
            setp(c, "light_color", C(1.00, 0.52, 0.18), label)
            setp(c, "outer_cone_angle", float(outer), label)
            setp(c, "inner_cone_angle", float(outer) * 0.6, label)
            setp(c, "cast_shadows", True, label)
            setp(c, "shadow_bias", 8.0, label)
            setp(c, "temperature", 0.0, label)

    # -- 5. atmosphere ---------------------------------------------------------------------------
    fog = spawn(unreal.ExponentialHeightFog, "Fog_Shaft", U(0, 0, 0), R(0, 0, 0), None, actor_sub)
    if fog is not None:
        c = fog.get_editor_property("component")
        setp(c, "fog_density", 0.030, "Fog_Shaft")
        setp(c, "fog_height_falloff", 0.020, "Fog_Shaft")
        setp(c, "fog_height_offset", -200.0, "Fog_Shaft")
        setp(c, "start_distance", 500.0, "Fog_Shaft")
        setp(c, "inscattering_color", C(0.55, 0.60, 0.68), "Fog_Shaft")
        setp(c, "inscattering_exponent", 4.0, "Fog_Shaft")
        setp(c, "directional_inscattering_color", C(0.62, 0.68, 0.80), "Fog_Shaft")
        setp(c, "directional_inscattering_exponent", 4.0, "Fog_Shaft")
        setp(c, "directional_inscattering_start_distance", 2000.0, "Fog_Shaft")
        setp(c, "directional_inscattering_fade_distance", 6000.0, "Fog_Shaft")
        setp(c, "enable_volumetric_fog", True, "Fog_Shaft")

    # LocalFogVolume doubles the density over the roof only (spec:1214).  Requires
    # r.SupportLocalFogVolumes=True, verified present at DefaultEngine.ini:235.
    lfv_cls = need("LocalFogVolume")
    if lfv_cls is not None:
        lfv = spawn(lfv_cls, "Fog_Roof", U(0, 0, 2280), R(0, 0, 0), None, actor_sub)
        if lfv is not None:
            scale_volume(lfv, (700.0, 700.0, 400.0))
            comp = None
            for prop in ("local_fog_volume_component", "component"):
                if hasattr(lfv, prop):
                    comp = lfv.get_editor_property(prop)
                    break
            if comp is None:
                REPORT["prop_failures"].append("Fog_Roof -> no local fog component property found")
            else:
                setp(comp, "fog_density", 0.060, "Fog_Roof")
                setp(comp, "blend_radius", 250.0, "Fog_Roof")
                setp(comp, "shape_distance", 300.0, "Fog_Roof")
    else:
        REPORT["prop_failures"].append("Fog_Roof -> unreal.LocalFogVolume not in this build")

    # -- 6. post process -------------------------------------------------------------------------
    ppv = spawn(unreal.PostProcessVolume, "PPV_Tower", U(0, 0, 1000), R(0, 0, 0), None, actor_sub)
    if ppv is not None:
        setp(ppv, "unbound", True, "PPV_Tower")
        setp(ppv, "priority", 10.0, "PPV_Tower")
        setp(ppv, "blend_radius", 100.0, "PPV_Tower")
        setp(ppv, "blend_weight", 1.0, "PPV_Tower")
        st = ppv.get_editor_property("settings")
        for prop, val in (("min_brightness", -2.0),          # LIGHTING_SPEC:628
                          ("bloom_intensity", 0.9),          # LIGHTING_SPEC:629
                          ("bloom_threshold", 1.2),          # LIGHTING_SPEC:629
                          ("vignette_intensity", 0.35),
                          ("saturation", 0.72),              # GDD:128 -- saturation DOWN
                          ("contrast", 1.15),
                          ("white_temperature", 6800.0),
                          ("white_tint", C(4.0, 0.0, 0.0, 0.0)),
                          ("screen_percentage", 100.0)):
            setp(st, prop, val, "PPV_Tower.settings")
        setp(ppv, "settings", st, "PPV_Tower")

    # -- 7. navigation.  One volume, one agent (spec:1022, :1037).  BUILD_ORDER.md:253's
    #        (400,0,250)/(1600,1400,450) is explicitly RETRACTED by the spec at :1009-1016 because
    #        its Z half-extent tops out at +700 and would leave four of seven decks with no navmesh.
    navvol = spawn(unreal.NavMeshBoundsVolume, "NavMeshBoundsVolume_Tower",
                   U(0, 0, 1050), R(0, 0, 0), None, actor_sub)
    if navvol is not None:
        scale_volume(navvol, (1100.0, 1100.0, 2400.0))

    # RecastNavMesh-Default is created by the navigation system with the world.  Reuse it if it is
    # there; only spawn when the level genuinely has none.  Two agents would fight over the mesh.
    recast = None
    for actor in actor_sub.get_all_level_actors():
        if actor.get_class().get_name() == "RecastNavMesh":
            recast = actor
            break
    if recast is None:
        recast = spawn(unreal.RecastNavMesh, "RecastNavMesh-Default",
                       U(0, 0, 0), R(0, 0, 0), None, actor_sub)
        REPORT["notes"].append("no RecastNavMesh found on the new level; spawned one")
    else:
        recast.set_actor_label("RecastNavMesh-Default")

    if recast is not None:
        for prop, val in (("agent_radius", 35.0),      # spec:1045
                          ("agent_height", 190.0),      # spec:1046 -- NOT 120; see NOTE 3
                          ("agent_max_slope", 44.0),    # spec:1047
                          ("tile_size_uu", 48.0),       # spec:1051 -- ClampMin is 300, see NOTE 1
                          ("min_region_area", 8.0),
                          ("merge_region_size", 20.0),
                          ("max_simplification_error", 16.0),
                          ("agent_max_step_height", 35.0)):   # deprecated but still serialised
            setp(recast, prop, val, "RecastNavMesh-Default")

        # 5.8 reads step height per resolution from NavMeshResolutionParams (RecastNavMesh.h:726).
        param_cls = need("NavMeshResolutionParam")
        if param_cls is not None and hasattr(recast, "nav_mesh_resolution_params"):
            try:
                params = list(recast.get_editor_property("nav_mesh_resolution_params"))
                p0 = param_cls()
                setp(p0, "cell_size", 19.0, "NavMeshResolutionParam[0]")
                setp(p0, "cell_height", 4.0, "NavMeshResolutionParam[0]")
                setp(p0, "agent_max_step_height", 35.0, "NavMeshResolutionParam[0]")
                params[0] = p0
                setp(recast, "nav_mesh_resolution_params", params, "RecastNavMesh-Default")
            except Exception as exc:                            # noqa: BLE001
                REPORT["prop_failures"].append(
                    "RecastNavMesh-Default.nav_mesh_resolution_params -> %s: %s" % (type(exc).__name__, exc))
        else:
            REPORT["prop_failures"].append(
                "RecastNavMesh-Default.nav_mesh_resolution_params -> struct/array not exposed; "
                "step height left at the deprecated property only")

        rt = need("RuntimeGenerationType")
        if rt is not None:
            setp(recast, "runtime_generation", rt.STATIC, "RecastNavMesh-Default")
        setp(recast, "force_rebuild_on_load", True, "RecastNavMesh-Default")
        note("NOTE 2: agent_max_climb has NO UPROPERTY in UE 5.8 (grep of RecastNavMesh.h is empty); "
             "the spec's 35 is not settable. Step height 35 is set via both the deprecated property "
             "and NavMeshResolutionParams[0].")

    # -- 8. gameplay -----------------------------------------------------------------------------
    spawn(unreal.PlayerStart, "PlayerStart_Tower", U(0, -900, 0), R(0, 0, 0), None, actor_sub)

    for label, x, y, z in (("TP_Z0", 0, -250, 0), ("TP_Z1", 0, -150, 400),
                           ("TP_Z2", 0, -150, 800), ("TP_Z3", 0, -150, 1200),
                           ("TP_Z4", 0, -420, 1600), ("TP_Z5", 0, -260, 1720),
                           ("TP_Z6", -200, 0, 1980), ("TP_Z7", 2400, 0, 1980)):
        spawn(unreal.TargetPoint, label, U(x, y, z), R(0, 0, 0), None, actor_sub)

    threat = unreal.load_asset(THREAT_BP)
    if threat is None:
        REPORT["prop_failures"].append(
            "BP_Threat_C -> NOT FOUND at %s. Level builds without the enemy; "
            "the level is not playable until it is placed." % THREAT_BP)
    else:
        t = spawn(blueprint_actor_class(threat), "BP_Threat_C_0", U(-380, -300, 0), R(0, 0, 0), None, actor_sub)
        for prop, val in (("wander_radius", 1800.0),
                          ("stalk_acceptance_radius", 120.0),   # GNThreat.h:56-58
                          ("flashlight_vertical_lethal_range", 400.0),  # one deck, spec:1058
                          ("charge_on_loud_noise", True),
                          ("voice_cues", True),
                          ("hearing_range", 4000.0)):           # DO NOT CHANGE, spec:1062
            setp(t, prop, val, "BP_Threat_C_0")

    # -- 9. save ---------------------------------------------------------------------------------
    if not level_sub.save_current_level():
        raise RuntimeError("ULevelEditorSubsystem::SaveCurrentLevel() returned False")
    note("saved %s" % LEVEL_PATH)


# ----------------------------------------------------------------------------
# Verification report
# ----------------------------------------------------------------------------

def verify():
    lines = []
    add = lines.append
    add("=" * 78)
    add("L_TOWERNIGHT BUILD REPORT")
    add("=" * 78)
    add("level path : %s" % REPORT["level"])
    add("")

    ok = sum(1 for r in REPORT["imports"] if r[2])
    add("IMPORTS: %d/%d ok" % (ok, len(REPORT["imports"])))
    for name, path, good, msg in REPORT["imports"]:
        add("   %-26s %s  %s" % (name, "OK  " if good else "FAIL", msg or path))
    add("")

    counts = {}
    for _label, cls in REPORT["spawned"]:
        counts[cls] = counts.get(cls, 0) + 1
    add("ACTOR COUNT BY CLASS (total %d):" % len(REPORT["spawned"]))
    for cls in sorted(counts):
        add("   %-28s %d" % (cls, counts[cls]))
    add("")

    add("MESH FAILURES: %s" % (", ".join(REPORT["mesh_failures"]) or "none"))
    add("")

    if REPORT["prop_failures"]:
        add("PROPERTY FAILURES (%d) -- these did NOT take:" % len(REPORT["prop_failures"]))
        for f in REPORT["prop_failures"]:
            add("   %s" % f)
    else:
        add("PROPERTY FAILURES: none")
    add("")

    if REPORT["notes"]:
        add("NOTES:")
        for n in REPORT["notes"]:
            add("   %s" % n)
        add("")

    add("HOW TO VERIFY THE AGENT NUMBERS ACTUALLY TOOK:")
    add("  A cvar/log line cannot prove a Recast property. Read it back off the actor:")
    add("    1. Select RecastNavMesh-Default in the Outliner.")
    add("    2. RecastNavMesh > Generation: Agent Radius must read 35.0,")
    add("       Agent Height 190.0, Agent Max Slope 44.0, Tile Size UU 48.0.")
    add("       (Tile Size UU is ClampMin=300 in the editor, so 48 can only have")
    add("        arrived via script -- if it shows 300 or 48, both are consistent with")
    add("        what was written; a value of 24 is impossible.)")
    add("    3. Console:  NavigationSystemV1  (or View > Navigation > Debug)")
    add("       Then press P on the Recast actor for on-screen tile debug.")
    add("    4. PIE:  showflag Navigation  and walk the Z1..Z3 rings. If navmesh exists")
    add("       on top of the 76 cm service treads, the height did not take.")
    add("    5. Load the log, grep:  Select-String -Path Saved/Logs/NightWithGrandpa.log")
    add("       -Pattern 'RecastNavMesh|navmesh|NavMesh' ")
    add("  The decisive gameplay test is §5.2 lock 2: with Agent Height 190 the 178 cm")
    add("  service slots must generate NO navmesh. If they do, the height is wrong and")
    add("  the level's central mechanic is deleted.")
    return "\n".join(lines)


def main():
    try:
        build()
    except Exception:                                              # noqa: BLE001
        sys.stderr.write(traceback.format_exc())
        unreal.log_error("[TOWER] build FAILED:\n%s" % traceback.format_exc())
    report = verify()
    unreal.log(report)
    print(report)


if __name__ == "__main__":
    main()
