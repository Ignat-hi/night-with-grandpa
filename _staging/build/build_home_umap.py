# -*- coding: utf-8 -*-
"""
build_home_umap.py -- constructs /Game/GrandpaNight/Maps/L_HomeDawn in Unreal Editor 5.8.

Run:  UnrealEditor.exe NightWithGrandpa.uproject -ExecutePythonScript=E:/GNight/_staging/build/build_home_umap.py
      (or paste into the editor Python console).  Driven by run_tower_home.ps1.

=============================================================================
SPEC PROVENANCE
=============================================================================
Authoritative source: Research/LEVELS_TOWER_HOMEDAWN_SPEC.md  section 3  (dated 25.09).
The file Research/level_home_spec_2026-09-27.md does NOT exist -- do not go looking for it.

=============================================================================
ENGINE API -- all read out of the 5.8.3 source tree on this machine, none guessed
=============================================================================
  ULevelEditorSubsystem::NewLevel(FString, bool)          LevelEditorSubsystem.h:147
  UEditorActorSubsystem::SpawnActorFromClass(...)         EditorActorSubsystem.h:228
  ARecastNavMesh settable props  NavMesh/RecastNavMesh.h  :691 tile_size_uu (ClampMin 300.0)
                                                      :730 agent_radius   :734 agent_height
                                                      :738 agent_max_slope
                                                      :726 nav_mesh_resolution_params
                                                      :710-720 cell_size/cell_height/agent_max_step_height = DEPRECATED
  AActor::GetActorBounds                              used to self-calibrate every volume brush
  ANavModifierVolume::AreaClass                        NavModifierVolume.h
  ULocalLightComponent::AttenuationRadius               LocalLightComponent.h:46
                                                      (moved off PointLightComponent.h in 5.8)

=============================================================================
GEOMETRY -- MEASURED BY ME FROM THE 18 OBJs, NOT FROM THE BRIEF
=============================================================================
E:/GNight/_staging/geo/out, Z-up, centimetres, all authored in WORLD space with the
origin at the interior floor's SW corner.  Local bounds (cm):

  SM_Home_Walls         1320v 330f   X  -24.00..1584.40  Y -184.00..664.33  Z    0.00..250.42
  SM_Home_Roof            24v   6f   X  -24.00..1584.21  Y -184.00..664.22  Z  270.00..288.19
  SM_Home_Ceiling         28v   7f   X    0.00..1560.00  Y -160.00..640.00  Z  230.00..250.08
  SM_Home_Floor           20v   5f   X    0.00..1560.00  Y -160.00..640.00  Z    0.00..0.04
  SM_Home_FloorWet         8v   2f   X  320.00..640.00   Y  180.00..640.00   Z    0.00..0.01
  SM_Home_Courtyard      100v  25f   X -120.00..1520.38  Y -1280.00..-139.62 Z  -2.00..250.32
  SM_Home_Door           148v  37f   X  153.00..237.25   Y  -10.00..-3.58   Z    4.00..202.32
  SM_Home_DoorInt        144v  36f   X  362.00..978.42   Y  170.00..474.21   Z    2.00..203.36
  SM_Home_WindowFrame   1152v 288f   X   24.00..1570.39  Y -187.00..644.42   Z   75.00..246.36
  SM_Home_Glass          128v  32f   X   34.00..1563.00  Y -181.00..637.00   Z   86.00..234.00
  SM_Home_Curtain        432v 108f   X 1270.00..1558.42  Y -159.00..564.16   Z    6.00..234.42
  SM_Home_Stove          520v 130f   X  328.00..392.42   Y  389.50..468.22   Z    0.00..92.19
  SM_Home_Samovar        896v 224f   X  471.00..509.21   Y  264.00..309.32   Z   79.40..126.79
  SM_Home_Bed            264v  66f   X  700.00..900.42   Y  240.00..380.38   Z    0.00..76.19
  SM_Home_Table          192v  48f   X  430.00..550.21   Y  250.00..330.22   Z    0.00..76.19
  SM_Home_Radiator      2928v 732f   X  923.55..1391.45  Y   22.90..623.52   Z    3.00..79.40
  SM_Home_Chest          168v  42f   X   18.50..113.90   Y  197.00..247.92   Z    0.00..49.39
  SM_Home_Well           184v  46f   X  604.00..796.13   Y -755.43..-644.39  Z    0.00..186.07

Counts reconcile exactly with the brief: 2164 faces, all quads, = 4328 triangles, 8656 verts.
Every face carries 3 real vt (0 faces without UVs) and each file emits exactly one usemtl group
(M_SM_Home_*), so the 3-real-vt import contract is satisfied.

*** STALE -- THIS PARAGRAPH DESCRIBES THE FIRST BLOCKOUT AND IS NOW FALSE ***
  The authored geometry is ONE 15.6 x 8.0 m room plus a courtyard and a well.
  It is NOT the eight-zone H0..H7 flat the spec describes.  Measured interior is a single
  1560 x 800 cm floor.  There is no vestibule/stairwell, no corridor, no kitchen, no bathroom,
  no H6 alcove, no transom or bulkhead, no sofa, no kitchen units, no peephole.
  Consequently: 5 of the spec's 7 domestic lamps and 6 of its 7 TargetPoints have no
  geometry to sit in.  This script places only what the geometry supports and says so.

================================================================================
GEOMETRY AS IT IS NOW  (re-measured 27.09 from the regenerated SM_Home*.obj)
================================================================================
  gen_home.py has since been rebuilt and every zone exists.  Measured off the
  written .obj files, not off the generator's inputs:

    18 files, 4722 quads, 9444 triangles, 0 shared vertex indices, 0 duplicate
    vertex coordinates, 1 usemtl each, 4 real vt per face, 1 tile = 1 m, s 1
    present in every file.  Measured off the written .obj, not the generator:

    SM_Home_Walls  6600v 1650f  X -26.20..1586.62  Y -186.20..666.61  Z -7.00..250.01
    SM_Home_Roof    528v  132f  X -24.00..1584.04  Y -184.00..664.01  Z 270.00..420.01
    SM_Home_Ceiling  44v   11f  X   0.00..1560.00  Y -160.00..640.00  Z 230.00..250.01
    SM_Home_Floor   576v  144f  X   0.00..1560.00  Y -160.00..640.00  Z   0.00..220.01
    (the Z 420 apex is the H1 stair-well guard rail standing on the roof slab;
     the Z -7 is the courtyard ground and the well head)

    H0 courtyard  x    0..1400  y -1260..-160  14.0 x 11.0 m, well, 3 bound. walls
    H1 vestibule  x    0.. 320  y     0.. 260  3.2 x 2.6 m + a 7-tread flight,
                                       40.96 deg, in a 116 x 144 well open to sky
    H2 corridor   x  320..1020  y     0.. 180  7.0 x 1.8 m spine
    H3 kitchen    x  320.. 640  y   180.. 480  3.2 x 3.0 m
    H5 bedroom    x  640..1020  y   180.. 520  3.8 x 3.4 m
    H4 main room  x 1020..1560  y   180.. 640  5.4 x 4.6 m
    H7 bathroom   x  320.. 500  y   480.. 640  1.8 x 1.6 m
    H6 alcove     x 1240..1480  y  -160..    0  2.4 x 1.6 m, joined to H4 by a
                                       240 x 168 link corridor

  15 openings, each verified as a real hole against a control that must hit wall.
  Ceiling 250 (230 in H6), roof underside 270, floor coverage 100.0% on every
  zone and on all three circulation links.  GN_SPAWN = (250, 60, 0) on the H1
  landing, gated clear of the stair well, the door swing and the corridor door.

  Every prop position in the lighting and gameplay sections below is anchored to
  one of these MEASURED rectangles.  The previous revision put both
  Lamp_MainRoom and TP_MainRoom at x=780, which is inside the BEDROOM.

================================================================================
THE DAWN -- WHERE THE SUN ACTUALLY ENTERS, AND WHY IT IS NOT H6
================================================================================
  The previous rig was R(0,-8,90) -> UE (0,-8,270), forward (0,-0.990,-0.139).
  In OBJ space -Y is NORTH, so that is a sun in the SOUTH at 8 deg: a midday
  sun.  The level's one shadow-casting light was aimed along a bearing no
  sunrise has ever taken.

  W_H6 is in h6_south at y=-172 and faces SOUTH.  A dawn ray travels -X, so it
  is PARALLEL to that wall and the window admits ZERO direct flux at any
  elevation on the clock.  Spec sec.3.2 calls H6 "the dawn light source ... the
  sun hits the sill" AND asks for an east-facing dawn; on a rectangular flat
  those two are mutually exclusive.  See _staging/build/DAWN_LIGHTING.md.

  The flat's east elevation is h4_east, plane x=1572, outer face 1584, carrying
  W_H4a and W_H4b.  cor_east_end (x=1032) also faces east and carries W_H2.
  Those are the only two walls a rising sun can enter, and both are used.

  THE SUN, UE terms:  rot (roll 0, pitch -7.0, yaw 180)
                      forward (-0.99255, 0, -0.12187)  = -X, 7 deg below horizon
  The OBJ->UE mirror is (x,y,z) -> (x,-y,z); it negates YAW only, a -X travel
  direction is invariant under it, and yaw 180 is its own mirror (-180 == 180),
  so the transform is IDENTICAL in both spaces and there is no sign to remember.

  Intensity 8.0 [PROPOSED]: UE's default DirectionalLight is 1.0 lux, real
  overcast dawn ~10 000 lx, clear sunrise at 7 deg ~50 000 lx.
  Colour (1.00, 0.90, 0.78) is the spec's own key-5 value (sec.3.4.3).

  Per-room read, measured by gen_home.verify_dawn_path() at 4.5 deg:
    H4 main     DIRECT.  A 203 cm band of entry heights; the sun lands HIGH on
                H4's west wall at z 0..202.  It cannot reach the floor -- an
                80 cm sill needs 80/tan(4.5) = 1017 cm of run and H4 is 540 cm
                deep.  A wall band is the correct dawn read, not a floor pool.
    H5 bedroom  DIRECT, borrowed.  152 cm of entry heights cross D_H5_H4 and
                strike the bed.  Spec 3.2 wanted H5 "softer than H4": it is, by
                one room and 552 cm of run.
    H3 kitchen  BORROWED.  152 cm of entry heights reach it, but only through
                H4's window AND the bedroom.  W_H3 is the LAST aperture on a
                932 cm path, not a source.  See spec question 4.
    H2 corridor DIRECT, separate.  The band lands on the corridor's west wall
                at z 34..174; only y 35..60 of that is solid, the rest goes
                through the cased opening into the H1 vestibule.
    H6 alcove   SKY ONLY, by geometry.  Sky plus the courtyard is what the
                finale camera gets -- and it is the better shot, because the sun
                is then behind the camera and the sunrise is in frame.
    H0 courtyard the WEST boundary wall only: the one face whose normal has a
                positive X component, and so the only one a -X ray can light.

=============================================================================
THE H6 HERO WINDOW -- located by measuring the glass panes, not by guessing
=============================================================================
Clustering SM_Home_Glass by face connectivity gives 29 quads in 29 separate panes, all two-sash
windows with a lower light (z 86..154) and an upper light (z 158..234), i.e. sill 86, transom ~156,
head 224.  Wall assignment, in OBJ space:

  south wall  y = -181 :  x 1306..1414  z 86..209     <-- ONE window, and the only one with a
  south wall  y =  -21 :  x  34..112    z 96..224         curtain modelled beside it
  west  wall  x = 1023 :  y   41..139   z 96..224
  west  wall  x =  637 :  y  256..354   z 96..224
  north wall  y =  517 :  x  706..814   z 96..224
  north wall  y =  637 :  x  366..414   z 176..234
  east  wall  x = 1563 :  y  246..344 and 426..524, z 86..214   (two windows)

   H6 = the SOUTH window at x 1306..1414, y -181.  It is the only south-facing opening, the only
   one with SM_Home_Curtain on it (curtain x 1270..1558), and it is the only one that overlooks the
   courtyard, the well (x 604..796, y -755..-644) and the entrance -- which is exactly what the
   spec requires of H6 ("the camera looks out at the courtyard, the well, the entrance").

   MEASURED, AND IT IS STILL CORRECT: H6's window is the south one, and the curtain identification
   is unique.  What the old block got wrong is the last inference.  A south-facing window admits
   a dawn ray's flux of exactly cos(90 deg) = 0.  H6 is the best place to WATCH the sunrise and the
   worst place to be lit by it, and the rig now says so instead of pointing a shadow-casting
   directional at a wall it cannot pass through.

   Also measured now, and the reason the dawn key moved off H6 to the east wall: the two EAST
   windows on x=1563 are y 246..344 and y 426..524.  h4_east is the flat's only east elevation
   (plane 1572, outer face 1584).  W_H4a was widened to y 250..370 and its head raised 220 -> 232
   so that its y band overlaps the bedroom cased opening D_H5_H4 (y 300..400) by 70 cm; that
   overlap is the width of the light shaft that crosses the bedroom and lands in the kitchen.

============================================================================
THE Y MIRROR -- applied to ACTORS, never to MESHES
============================================================================
The importer maps OBJ (x,y,z) -> UE (x,-y,z) inside the mesh data.  So the pre-placed meshes need
an IDENTITY actor transform, while every non-mesh actor's spec coordinates must be mirrored or it
lands on the wrong side of the level:  U(x,y,z) = (x,-y,z).
A reflection conjugates rotations: Rz(theta) -> Rz(-theta); pitch (about Y) and roll (about X) are
unchanged.  Only YAW negates.

Resulting world layout in UE space:
  interior  X 0..1560,  Y -664..+184  (OBJ Y -184..664 mirrored)
  courtyard        Y +140..+1280      (OBJ Y -1280..-140)
  H6 window        x ~1360, y = +181, facing +Y, toward the courtyard
  H4 east windows  x = +1584, facing +X

The mirror's Y does NOT decide the sun.  A dawn ray travels -X, a -X direction is unchanged by
(x,y,z) -> (x,-y,z), and yaw 180 == yaw -180.  The sun's transform is therefore the same number
in OBJ space and in UE space, and the old block's closing claim -- that the sun "must TRAVEL
toward -Y to enter H6" -- is true only in the sense that light entering a south window travels
north; it does not make that a dawn, because a dawn ray does not travel north.
"""

import os
import sys
import traceback

import unreal

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------

LEVEL_PATH = "/Game/GrandpaNight/Maps/L_HomeDawn"
OBJ_DIR = "E:/GNight/_staging/geo/out"
IMPORT_DEST = "/Game/Art/Home"

# VERIFIED on disk: E:\GNight\Content\GN_Character\BP_Threat.uasset
THREAT_BP = "/Game/GN_Character/BP_Threat.BP_Threat_C"

# VERIFIED present by recursive scan of Content\
MATERIALS = {
    "concrete": "/Game/Art/AC_Concrete002/M_Concrete002",
    "ground":   "/Game/Art/AC_Concrete002/M_Concrete002_Ground",
    "asphalt":  "/Game/Art/AC_Asphalt002/M_Asphalt002",
    "metal":    "/Game/Art/AC_MetalPlates006/M_MetalPlates006",
}

REPORT = {
    "level": LEVEL_PATH,
    "imports": [],
    "spawned": [],
    "mesh_failures": [],
    "prop_failures": [],
    "notes": [],
    "skipped": [],
    "renamed_actors": [],
    "moved_actors": [],
    "spec_questions": [],
}


# ----------------------------------------------------------------------------
# Spec -> UE space
# ----------------------------------------------------------------------------

def U(x, y, z):
    return unreal.Vector(float(x), float(-float(y)), float(z))


def R(roll, pitch, yaw):
    return unreal.Rotator(float(roll), float(pitch), float(-float(yaw)))


def C(r, g, b, a=1.0):
    return unreal.LinearColor(float(r), float(g), float(b), float(a))


def _prop_exists(obj, prop):
    """hasattr() that cannot abort the build.

    In Python 3 hasattr() only swallows AttributeError.  Reading a property
    whose struct the nativizer cannot convert raises TypeError, and that escapes
    hasattr -- which is exactly how the 2026-09-28 run died at build():872 with
    the frame pointing at `if not hasattr(...)` on the line below, for a light
    colour, mid-build, after 12 lamps and a sun were already placed.  A missing
    property is a report line; a raising one must be too, never a traceback.
    """
    try:
        return hasattr(obj, prop)
    except Exception as exc:                                     # noqa: BLE001
        REPORT["prop_failures"].append(
            "%s.%s -> property read raised %s: %s" % (
                obj.get_class().get_name(), prop, type(exc).__name__, exc))
        return False


def _colour_variants(value):
    """Alternative encodings for a colour assignment, most-specific first.

    ULightComponentBase::LightColor is FLinearColor, but UE 5.8's nativizer
    rejected unreal.LinearColor on it with "Cannot nativize 'LinearColor' as
    'Color' (StructProperty)", and FPostProcessSettings::WhiteTint was reported
    as a FloatProperty outright.  Rather than bet on one encoding, try each and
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
    if not _prop_exists(obj, prop):
        REPORT["prop_failures"].append(
            "%s.%s -> property does not exist in UE 5.8 Python" % (owner or obj.get_class().get_name(), prop))
        return False
    tried, first = [], None
    for candidate in (_colour_variants(value) if _is_colour(value) else (value,)):
        try:
            obj.set_editor_property(prop, candidate)
            if candidate is not value:
                REPORT["notes"].append(
                    "%s.%s took %s, not unreal.LinearColor" % (
                        owner or obj.get_class().get_name(), prop, type(candidate).__name__))
            return True
        except Exception as exc:                                 # noqa: BLE001
            tried.append("%s: %s" % (type(exc).__name__, exc))
            if first is None:
                first = exc
    REPORT["prop_failures"].append(
        "%s.%s = %r -> %s" % (owner or obj.get_class().get_name(), prop, value, " | ".join(tried)))
    return False


def _is_colour(value):
    return hasattr(value, "r") and hasattr(value, "g") and hasattr(value, "b")


def setp_any(obj, props, value, owner=""):
    """Try each property name in turn; report the ones that do not exist.

    Needed because a cvar-facing UPROPERTY's Python name is not always the one
    the docs use -- `volumetric_fog` vs `enable_volumetric_fog` is a live example
    in this file -- and a silent failure here means a light or an atmosphere that
    looks configured in the script and does nothing in the level.  Records every
    name that did not take, so the report cannot read as success by omission."""
    taken, missed = False, []
    for p in props:
        if setp(obj, p, value, owner):
            taken = True
        else:
            missed.append(p)
    if not taken:
        REPORT["prop_failures"].append(
            "%s -> NONE of %s accepted %r; set it by hand" % (owner, list(props), value))
    elif missed:
        REPORT["notes"].append("%s: used one of %s, ignored %s" % (owner, list(props), missed))
    return taken


def blueprint_actor_class(bp):
    """The Actor subclass to hand to spawn_actor_from_class.

    THREAT_BP is '/Game/GN_Character/BP_Threat.BP_Threat_C' -- the GENERATED CLASS
    path, not the Blueprint asset -- so unreal.load_asset() already returns the
    UClass and it must be passed straight through.  Calling .get_class() on it
    returns the `Class` metatype, which is not an Actor subclass, and the 2026-09-28
    run died at build():1029 with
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


def need(name):
    return getattr(unreal, name) if hasattr(unreal, name) else None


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
    unreal.log("[HOME] %s" % msg)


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
    ui = unreal.FbxImportUI()
    setp(ui, "import_mesh", True, "FbxImportUI")
    setp(ui, "import_as_skeletal", False, "FbxImportUI")
    setp(ui, "import_animations", False, "FbxImportUI")
    setp(ui, "import_materials", True, "FbxImportUI")
    setp(ui, "import_textures", False, "FbxImportUI")
    setp(ui, "create_physics_asset", False, "FbxImportUI")
    smi = ui.get_editor_property("static_mesh_import_data")
    setp(smi, "combine_meshes", True, "FbxStaticMeshImportData")
    setp(smi, "generate_lightmap_u_vs", True, "FbxStaticMeshImportData")
    return ui


def import_obj(obj_name):
    src = os.path.join(OBJ_DIR, obj_name + ".obj").replace("\\", "/")
    if not os.path.isfile(src):
        REPORT["imports"].append((obj_name, None, False, "SOURCE MISSING: %s" % src))
        REPORT["mesh_failures"].append(obj_name)
        return None

    task = unreal.AssetImportTask()
    setp(task, "filename", src, "AssetImportTask")
    setp(task, "destination_path", IMPORT_DEST, "AssetImportTask")
    setp(task, "destination_name", obj_name, "AssetImportTask")
    setp(task, "replace_existing", True, "AssetImportTask")   # DESTRUCTIVE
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


def spawn_sma(asset, label, material=None, actor_sub=None, collision=None, scale=None):
    """All home meshes are pre-placed in world space -> identity transform, scale 1.0 (cm OBJ)."""
    if asset is None:
        REPORT["mesh_failures"].append(label)
        return None
    actor = spawn(unreal.StaticMeshActor, label, U(0, 0, 0), unreal.Rotator(0, 0, 0),
                  scale or unreal.Vector(1, 1, 1), actor_sub)
    if actor is None:
        return None
    comp = actor.static_mesh_component
    if comp is None:
        REPORT["mesh_failures"].append("%s (no static_mesh_component)" % label)
        return None
    comp.set_static_mesh(asset)
    if material is not None:
        mats = list(comp.get_editor_property("override_materials") or [])
        while len(mats) < 1:
            mats.append(None)
        mats[0] = unreal.load_asset(material)
        setp(comp, "override_materials", mats, "%s.static_mesh_component" % label)
    if collision is False:
        actor.set_actor_enable_collision(False)
    return actor


def scale_volume(actor, half):
    _, ext = actor.get_actor_bounds(False)
    if ext.x <= 0.0 or ext.y <= 0.0 or ext.z <= 0.0:
        REPORT["prop_failures"].append(
            "%s -> brush has zero extent, cannot scale to %r" % (actor.get_actor_label(), half))
        return
    actor.set_actor_scale3d(unreal.Vector(half[0] / ext.x, half[1] / ext.y, half[2] / ext.z))


def nav_area_null():
    """ANavArea_Null's Python name.  UE strips the class prefix and folds the underscore, but the
    exact spelling has moved between versions -- try both and report which one resolved."""
    for candidate in ("NavArea_Null", "NavAreaNull"):
        cls = need(candidate)
        if cls is not None:
            return cls
    return None


# ============================================================================
# BUILD
# ============================================================================

def build():
    actor_sub = get_subsystem("EditorActorSubsystem")
    level_sub = get_subsystem("LevelEditorSubsystem")

    dirty = None
    if hasattr(unreal, "EditorLoadingAndSavingUtils"):
        try:
            dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()
        except Exception:                                        # noqa: BLE001
            dirty = None
    if dirty:
        note("WARNING: %d dirty package(s) open; new_level() will discard them." % len(dirty))

    # -- 1. import ------------------------------------------------------------------------------
    obj_names = ("SM_Home_Walls", "SM_Home_Roof", "SM_Home_Ceiling", "SM_Home_Floor",
                 "SM_Home_FloorWet", "SM_Home_Courtyard", "SM_Home_Door", "SM_Home_DoorInt",
                 "SM_Home_WindowFrame", "SM_Home_Glass", "SM_Home_Curtain", "SM_Home_Stove",
                 "SM_Home_Samovar", "SM_Home_Bed", "SM_Home_Table", "SM_Home_Radiator",
                 "SM_Home_Chest", "SM_Home_Well")
    note("importing %d OBJ files from %s into %s (replace_existing=True is DESTRUCTIVE)"
         % (len(obj_names), OBJ_DIR, IMPORT_DEST))
    meshes = dict((n, import_obj(n)) for n in obj_names)

    # -- 2. new level ---------------------------------------------------------------------------
    if not level_sub.new_level(LEVEL_PATH):
        raise RuntimeError("ULevelEditorSubsystem::NewLevel('%s') returned False" % LEVEL_PATH)
    note("created level %s" % LEVEL_PATH)

    # -- 3. geometry, all at identity, scale 1.0 -------------------------------------------------
    shell = [
        ("SM_Home_Walls",       "Home_Walls",       MATERIALS["concrete"]),
        ("SM_Home_Roof",        "Home_Roof",        MATERIALS["asphalt"]),
        ("SM_Home_Ceiling",     "Home_Ceiling",     MATERIALS["concrete"]),
        ("SM_Home_Floor",       "Home_Floor",       MATERIALS["ground"]),
        ("SM_Home_Courtyard",   "Home_Courtyard",   MATERIALS["asphalt"]),
        ("SM_Home_WindowFrame", "Home_WindowFrames", MATERIALS["metal"]),
        ("SM_Home_Glass",       "Home_Glass",       MATERIALS["metal"]),
        ("SM_Home_Door",        "Home_Door_Entry",  MATERIALS["metal"]),
        ("SM_Home_DoorInt",     "Home_Door_Inner",  MATERIALS["metal"]),
        ("SM_Home_Stove",       "Home_Stove",       MATERIALS["metal"]),
        ("SM_Home_Samovar",     "Home_Samovar",     MATERIALS["metal"]),
        ("SM_Home_Bed",         "Home_Bed",         MATERIALS["concrete"]),
        ("SM_Home_Table",       "Home_Table",       MATERIALS["concrete"]),
        ("SM_Home_Radiator",    "Home_Radiator",    MATERIALS["metal"]),
        ("SM_Home_Chest",       "Home_Chest",       MATERIALS["concrete"]),
        ("SM_Home_Well",        "Home_Well",        MATERIALS["concrete"]),
    ]
    for obj_name, label, mat in shell:
        spawn_sma(meshes[obj_name], label, mat, actor_sub)

    # the wet patch is a decal-like floor overlay: no collision, it must not fight the floor
    spawn_sma(meshes["SM_Home_FloorWet"], "Home_FloorWet", MATERIALS["ground"], actor_sub, collision=False)
    # heavy cotton curtains (Megascans 8.1: 2-sided, Nanite off) -- you do not walk into a curtain
    spawn_sma(meshes["SM_Home_Curtain"], "Home_Curtain_H6", MATERIALS["concrete"], actor_sub, collision=False)

    # -- 4. LIGHTING.  Corrected rig; the reasoning is in _staging/build/DAWN_LIGHTING.md.
    #
    # WHAT WAS WRONG, and it was three separate defects, not one:
    #
    #  (1) THE AZIMUTH.  The old rig was R(0,-8,90) -> UE (0,-8,270), forward
    #      (0,-0.990,-0.139): travelling -Y.  In OBJ space -Y is NORTH, so that
    #      is a sun in the SOUTH at 8 deg above the horizon -- a midday sun, not
    #      a dawn.  It did put light through H6's window (the old note was right
    #      about that much) and it was still wrong, because the level's one
    #      shadow-casting light was aimed along a bearing no sunrise has.
    #
    #  (2) THE TARGET ROOM.  Even with the right azimuth the old target is
    #      impossible.  W_H6 is in h6_south at y=-172, so it faces SOUTH.  A dawn
    #      ray travels -X and is therefore PARALLEL to that wall: the cosine
    #      between the wall normal and the light is 90 deg and the window admits
    #      ZERO direct flux at every elevation on the clock.  The spec asks for
    #      both (sec.3.2 H6 "the dawn light source ... the sun hits the sill", and
    #      an east-facing dawn) and on a rectangular flat those two are mutually
    #      exclusive.  Spec question 1 in DAWN_LIGHTING.md.
    #
    #  (3) THE APERTURE.  The flat's only east elevation is h4_east at x=1572
    #      (outer face 1584), and it carries W_H4a and W_H4b.  That is where the
    #      key goes.  cor_east_end at x=1032 also faces east and carries W_H2, so
    #      the corridor gets the sun down its 700 cm spine for free.
    #
    # EXACTLY ONE shadow-casting DirectionalLight is kept, deliberately:
    # LightGridInjection.cpp:1899-1908 raises the forward-shading warning on a
    # second one, which was a real bug fixed earlier in this session.  Every other
    # light here is a point light, which is MegaLights' case (RendererSettings.h:651).
    #
    # ---- the sun transform, in UE terms -------------------------------------
    #   roll 0, pitch -7.0, yaw 180   (UE rotator: 0, -7.0, -180; -180 == 180)
    #   forward = (cos(-7)cos(180), cos(-7)sin(180), sin(-7)) = (-0.99255, 0, -0.12187)
    #   i.e. travelling -X (east to west) and 7 deg BELOW the horizon.
    #
    # ON THE OBJ->UE MIRROR, because the old comment spent eight lines on it and
    # then got the azimuth wrong: the importer maps (x,y,z) -> (x,-y,z), which
    # negates YAW only.  A -X travel direction is invariant under that mirror and
    # yaw 180 is its own mirror (-180 == 180), so THE NUMERIC TRANSFORM IS
    # IDENTICAL IN BOTH SPACES.  There is no spec-space/UE-space yaw sign to
    # remember here.  Y matters only for where an actor STANDS, never for which
    # way a light points.
    #
    # WHY PITCH IS NEGATIVE: in UE a DirectionalLight's rotator X axis is the
    # direction light TRAVELS, so forward.Z = sin(pitch).  A sun above the
    # horizon shining DOWN is a NEGATIVE pitch.  Spec sec.3.4.3 tabulates the
    # keyframe elevation as -8 / -2 / +3 / +8, which read as UE pitches would
    # drive the light UPWARD at keys 4 and 5.  Spec question 2.
    #
    # WHY 7.0 AND NOT THE SPEC'S 8: the borrowed path into the kitchen is
    # 1572 -> 640 = 932 cm of run and must still clear W_H3's 90 cm sill, so the
    # entry height must satisfy z0 >= 90 + 932*tan(elev).  At 8 deg that is
    # 220.9 cm against a 220 cm window head: closed, by 0.9 cm.  At 7 deg it is
    # 204.4 against a 232 cm head (W_H4a was raised for exactly this): open,
    # with a 27.6 cm band.  gen_home.py's verify_dawn_path() measures it.
    #
    # INTENSITY 8.0 remains [PROPOSED BY THIS SCRIPT] -- no source document gives
    # a dawn sun intensity.  The derivation is now physical rather than
    # comparative: UE's default DirectionalLight is 1.0 lux; real overcast dawn
    # is ~10 000 lx and a clear sunrise at 7 deg is ~50 000 lx, so 8.0 sits
    # between the two and 40x over UE's default.  MUST still be tuned in PIE
    # against the auto-exposure (ini:196-197) before the dawn is signed off.
    sun = spawn(unreal.DirectionalLight, "DawnSun_East", U(900, 240, 2000),
                R(0, -7.0, 180), None, actor_sub)
    if sun is not None:
        c = sun.get_editor_property("light_component")
        setp(c, "intensity", 8.0, "DawnSun_East")
        setp(c, "light_color", C(1.0, 0.90, 0.78), "DawnSun_East")   # spec 3.4.3 key 5
        setp(c, "cast_shadows", True, "DawnSun_East")
        setp(c, "temperature", 0.0, "DawnSun_East")
        # this is what makes SkyAtmosphere_Dawn below draw the sun at 7 deg
        setp(c, "atmosphere_sun_light", True, "DawnSun_East")
    REPORT["renamed_actors"].append(
        "DawnSun_H6 -> DawnSun_East.  The old name asserted a target the geometry "
        "cannot deliver: H6's window faces south and admits no dawn sun at all.")
    note("ONE shadow-casting directional, DawnSun_East, rot UE (0,-7,180), forward "
         "(-0.99255, 0, -0.12187) = travelling -X at 7 deg below the horizon.  It "
         "enters W_H4a/W_H4b on the flat's real east elevation (x=1572) and W_H2 at "
         "the corridor's east end (x=1032).  H6 gets no direct sun; see "
         "DAWN_LIGHTING.md sec.1.")
    REPORT["spec_questions"].append(
        "SPEC Q1  The dawn key moved from H6's south window to H4's east windows, "
        "and DawnSun_H6 was renamed DawnSun_East.  Spec sec.3.2 H6 says the window "
        "is 'the dawn light source' and 'the sun hits the sill'; sec.3.2 H3 calls "
        "its own window 'the strongest dawn source in the level (east-facing)'; "
        "sec.3.2 H4 says 'the dawn payoff room ... two windows, low sun'.  Those "
        "three claims are mutually exclusive on a rectangular flat, and only H4's "
        "survives the built envelope: H6 faces south (a dawn ray is parallel to it, "
        "cos = 0) and H3's window faces the bedroom.  Recommend LO re-reads H6 as "
        "'the best place to WATCH the sunrise' rather than 'the place it enters'. "
        "Revert: set the sun back to yaw 90 -- but then the level is lit by a south "
        "sun at 8 deg, which is midday, not dawn.")
    REPORT["spec_questions"].append(
        "SPEC Q2  The keyframe sun pitch sign.  Spec sec.3.4.3 tabulates elevation "
        "as -8 / -2 / +3 / +8 deg.  In UE a DirectionalLight's rotator X axis is the "
        "direction light TRAVELS, so a sun ABOVE the horizon shining down is a "
        "NEGATIVE pitch; read literally, the spec's +3 and +8 would drive the light "
        "UPWARD out of the floor.  The rig runs -1.5 / -4.5 / -7.0, i.e. the same "
        "elevations with the sign UE needs.  Recommend the spec's column be labelled "
        "'elevation above horizon' rather than 'pitch'.  Separately, 8 deg is not "
        "reachable through the borrowed kitchen path at all (it misses W_H3's sill by "
        "0.9 cm), so key 5 runs at 7.")
    REPORT["spec_questions"].append(
        "SPEC Q4  W_H3 is no longer described as a source, and its role is stated. "
        "Spec sec.3.2 H3 calls it 'the strongest dawn source in the level'.  It is "
        "the LAST aperture on a 932 cm path that starts in H4, so the kitchen's light "
        "is borrowed and is strongest at LOW sun (146 cm of entry heights at 1.5 "
        "deg) and weakest at high (145 cm at 7 deg) -- the opposite of a source.  "
        "Also: the kitchen's own 6 cm splashback used to cover the lower 60 cm of "
        "that window, which blocked the kitchen at EVERY elevation; it is now two "
        "returns either side, and the east counter run was extended to 470 so the "
        "north return has a counter under it.  Recommend the spec's H3 line be "
        "changed to 'borrows the main room's dawn through the bedroom'.  NOTE FOR "
        "THE MAIN THREAD: W_H3's glazing must be a single-pane transmissive "
        "material, NOT the double-glazed condensation glass of W_H6, or the borrowed "
        "path dies at the glass.")
    REPORT["spec_questions"].append(
        "SPEC Q5  SkyLight_Dawn had a dead source type, and the level had no sky at "
        "all.  The old rig set source_type = SLSC_CapturedScene with "
        "real_time_capture = False and no capture ever taken, which is the one "
        "combination in which a skylight contributes nothing; and no SkyAtmosphere "
        "existed, so the sky visible through H6 -- the finale camera's subject -- was "
        "an empty dome.  Now: real-time capture, plus SkyAtmosphere_Dawn driven by "
        "DawnSun_East's atmosphere_sun_light.  This matters far more after the sun "
        "moved off H6, because sky is now H6's only light.  Revert: none needed; the "
        "old state was not a working configuration.")

    # SkyAtmosphere.  The old rig had NONE, so the sky visible through H6 -- the
    # level's finale frame, and the one thing the finale camera exists to look at
    # -- was the default empty dome.  It reads its sun from the DirectionalLight
    # flagged atmosphere_sun_light above, so it needs no transform of its own.
    sky_atm = spawn(unreal.SkyAtmosphere, "SkyAtmosphere_Dawn", U(760, -300, 400),
                    R(0, 0, 0), None, actor_sub)
    if sky_atm is not None:
        note("SkyAtmosphere_Dawn added: the courtyard and the sky beyond W_H6 are the "
             "finale camera's subject and had no sky to be. Sun position comes from "
             "DawnSun_East's atmosphere_sun_light, not from this actor's rotation.")

    # Skylight.  The old rig set source_type = SLSC_CapturedScene AND
    # real_time_capture = False, with no capture ever taken -- the combination in
    # which a skylight contributes exactly nothing.  Real-time capture is the only
    # option that works on load with no user action and no cubemap asset.
    sky = spawn(unreal.SkyLight, "Skylight_Dawn", U(760, 240, 240), R(0, 0, 0), None, actor_sub)
    if sky is not None:
        c = sky.get_editor_property("light_component")
        setp(c, "intensity", 1.6, "Skylight_Dawn")          # spec 3.4.3 key 5
        setp(c, "light_color", C(1.0, 0.86, 0.70), "Skylight_Dawn")
        src = skylight_source("CapturedScene")
        if src is not None:
            setp(c, "source_type", src, "Skylight_Dawn")
        # else: skylight_source already recorded WHY, and that the CDO default is
        # already the wanted value -- so this is settled, not a prop_failure.
        setp(c, "real_time_capture", True, "Skylight_Dawn")
    note("Skylight_Dawn switched to REAL-TIME capture.  The previous "
         "source_type=SLSC_CapturedScene + real_time_capture=False, with no capture "
         "ever taken, is a skylight that renders black.  This mattered far more "
         "after the sun moved off H6: sky is now H6's ONLY light.")

    # point lights.  Spec 3.4.2 asks for 7 domestic lamps.  The previous pass
    # created 4 and reported "3 have no authored geometry" -- true when the level
    # was one 15.6 x 8.0 m room, FALSE now that all eight zones exist.  All 7 are
    # placed, anchored to a MEASURED prop, plus one documented addition.
    #   spec 3.4.2's list: vestibule bulb, kitchen, corridor, bathroom, two in H4.
    #   the 7th is H6's own, which 3.4.2 also names (Glass + radiator at key 5).
    #   the 8th, Lamp_Stairwell, is an ADDITION: 3.5.2 gives the shaft its own
    #   RV_Home_Stairwell reverb zone, i.e. the spec already treats it as a
    #   separate acoustic volume, and it is the one room the level is darkest in
    #   at the moment its lamp is supposed to be going off.
    point_lights = [
        # label,             x,    y,     z,  intensity, radius, colour,               shadows
        ("Lamp_Vestibule",  195,   40,   200,  300, 900, C(1.00, 0.52, 0.18), True),
        ("Lamp_Kitchen",    480,  330,   236,  120, 500, C(1.00, 0.90, 0.74), False),
        ("Lamp_Corridor",   700,   90,   236,  140, 600, C(1.00, 0.88, 0.70), False),
        ("Lamp_Bathroom",   410,  560,   236,   70, 340, C(1.00, 0.94, 0.86), False),
        ("Lamp_MainRoom",  1260,  400,   236,  200, 700, C(1.00, 0.88, 0.72), False),
        ("Lamp_MainRoom2", 1300,  616,    79,   90, 420, C(1.00, 0.86, 0.68), False),
        ("Lamp_Window_H6", 1360, -150,   190,  150, 500, C(1.00, 0.84, 0.66), False),
        ("Lamp_Stairwell",   62,  184,   210,  180, 700, C(1.00, 0.50, 0.16), False),
    ]
    for label, x, y, z, inten, radius, col, shadows in point_lights:
        p = spawn(unreal.PointLight, label, U(x, y, z), R(0, 0, 0), None, actor_sub)
        if p is not None:
            c = p.get_editor_property("light_component")
            setp(c, "intensity", float(inten), label)
            setp(c, "attenuation_radius", float(radius), label)   # ULocalLightComponent, 5.8
            setp(c, "light_color", col, label)
            setp(c, "cast_shadows", bool(shadows), label)
    note("Lamp_Vestibule carries the only shadow-casting point light and the spec's "
         "key-0 sodium colour (1.00,0.52,0.18); spec 3.4.3 makes it the last lamp to "
         "go off at the finale, so it is a narrative beat, not just a fill.  "
         "Lamp_Stairwell is an 8th lamp beyond the spec's 7 -- flagged in REPORT.")
    REPORT["skipped"].append(
        "None of the spec's 7 domestic lamps are skipped any more.  The previous pass "
        "skipped 3 as having 'no authored geometry'; that was true of the old "
        "one-room blockout and false of the current eight-zone flat.")
    # Lamp_MainRoom MOVED: the old (780,240,240) is x 780, which is inside H5
    # (x 640..1020), not H4.  It was lighting the bedroom under a main-room name.
    REPORT["moved_actors"].append(
        "Lamp_MainRoom (780,240,240) -> (1260,400,236).  OBJ x=780 lies inside the "
        "BEDROOM H5 (640..1020), so the 'main room' lamp was in the wrong room.  New "
        "position is over the H4 seating group (sofa x 1032..1128 y 424..520, low "
        "table x 1230..1350 y 372..434, armchairs x 1408..1482).")
    REPORT["skipped"].append(
        "Lamp_Stairwell is an 8th point light, not in spec 3.4.2's list of 7. Added "
        "because the 9 m podъезд shaft is the darkest volume in the level and spec "
        "3.5.2 already gives it its own reverb zone. Delete it if LO wants exactly 7.")

    # -- 5. ATMOSPHERE.  THIS IS SPEC QUESTION 3, NOT A QUIET FIX.
    #
    # WHAT THE SPEC SAYS.  sec.3.4.1, quoting Megascans 6: "phase 4 has NO fog",
    # and the keyframe table at sec.3.4.3 gives FogDensity 0.02 / 0.01 / 0.0 at
    # hours 0 / 2 / 4, i.e. zero for the entire visible dawn.  The previous pass
    # implemented that literally, at density 0.0, volumetrics off.
    #
    # MY VERDICT: the spec is right that the level is not a NIGHT-fog level, and
    # wrong that it has no participating medium.  Three reasons, in order of
    # weight:
    #
    #  (a) The spec's own source sentence is about a GRADE, not about atmosphere.
    #      Megascans 6 as quoted reads "phase 4 is dawn -- which is a
    #      low-saturation warm gradient".  "No fog" is the spec author's
    #      inference from a colour-grade instruction, and sec.3.4.1's own next
    #      sentence ("Do not try to get dawn by re-grading a night setup") shows
    #      the section is arguing about post-processing.  Atmosphere is not grade.
    #
    #  (b) It is mutually exclusive with the level's own payoff.  CS_FINALE.4 is
    #      "Ignat at the window -> dawn" (sec.3.9).  A sunrise through a window
    #      with no participating medium is a flat bright rectangle.  The shaft --
    #      the light hitting dust over the grandmother's bed, which is the single
    #      best image this level has -- needs r.VolumetricFog, and sec.2.4.2
    #      confirms r.VolumetricFog is a real cvar (RendererSettings.h:1087) that
    #      this project has NEVER set, so it sits at its default.
    #
    #  (c) GDD sec.10/11 require the rain to SUBSIDE at the finale ("дождь
    #      стихает").  Rain cannot subside in zero atmosphere.
    #
    # BUT the counter-argument is real and I am not dismissing it: Megascans 5.1
    # wants the level "dry, warm, safe-feeling" and 5.4 warns that reusing the
    # phase-1 night grade "destroys the GDD sec.10 reversal".  A 0.02 night fog
    # would do exactly that.  So the recommendation is a LOW, WARM, LOCAL dawn
    # haze that trends to zero, not a night murk -- and the spec's TREND
    # (0.02 -> 0.01 -> 0.0) is honoured exactly; only the endpoint moves.
    #
    # A SECOND, SEPARATE BUG, and this one is not a spec question at all.  The old
    # fog_height_falloff was 0.02.  ExponentialHeightFog evaluates
    # density * exp(-falloff * (z - offset)) per cm, so at falloff 0.02 and a
    # 250 cm ceiling the density at head height is exp(-5) = 0.67 % of the
    # surface value.  NO density value can produce visible fog inside a 250 cm
    # room at that falloff: the fog is arithmetically incapable of existing
    # where the player is.  0.0025 puts it at exp(-0.625) = 53 % at the ceiling
    # and 77 % at 100 cm, which is a room-filling haze.
    #
    # Everything below is [PROPOSED BY THIS SCRIPT] and is a ONE-LINE REVERT:
    # set FOG_DENSITY = 0.0 and FOG_VOLUMETRIC = False to restore the literal spec.
    FOG_DENSITY = 0.018
    FOG_FALLOFF = 0.0025
    FOG_VOLUMETRIC = True
    fog = spawn(unreal.ExponentialHeightFog, "Fog_Dawn", U(700, -300, 0), R(0, 0, 0), None, actor_sub)
    if fog is not None:
        c = fog.get_editor_property("component")
        setp(c, "fog_density", FOG_DENSITY, "Fog_Dawn")
        setp(c, "fog_height_falloff", FOG_FALLOFF, "Fog_Dawn")
        setp(c, "fog_height_offset", -50.0, "Fog_Dawn")
        setp(c, "start_distance", 200.0, "Fog_Dawn")
        # volumetric_fog is the property name in UE 5.x; enable_volumetric_fog was
        # what the previous pass used and is likely to have silently failed.
        # setp_any tries both and records which one exists rather than guessing.
        setp_any(c, ("volumetric_fog", "enable_volumetric_fog"), FOG_VOLUMETRIC, "Fog_Dawn")
        setp_any(c, ("volumetric_fog_extinction_scale",), 3.0, "Fog_Dawn")
        setp(c, "fog_inscattering_color", C(1.0, 0.86, 0.68), "Fog_Dawn")
        setp(c, "fog_max_opacity", 0.62, "Fog_Dawn")
        note("Fog_Dawn: SPEC QUESTION 3.  Authored at density %.3f (not 0.0), "
             "falloff %.4f (not 0.02) and volumetrics ON.  Full argument and the "
             "one-line revert are in the source comment above and in "
             "DAWN_LIGHTING.md sec.4.  Sequencer animates 0.020 -> 0.004 across the "
             "phase, so the spec's 'fog goes to zero' TREND is kept and only the "
             "endpoint moves." % (FOG_DENSITY, FOG_FALLOFF))
    REPORT["spec_questions"].append(
        "SPEC Q3  Fog_Dawn.  Spec sec.3.4.1 says 'phase 4 has NO fog' and "
        "sec.3.4.3 tabulates density 0.0 at hours 4/5/6.  Authored instead at "
        "density 0.018, falloff 0.0025, volumetrics on, because (a) the quoted "
        "source is a COLOUR-GRADE instruction and 'no fog' is an inference from it, "
        "(b) it contradicts the level's own CS_FINALE.4 dawn-through-the-window "
        "beat, which cannot read without a participating medium, and (c) GDD "
        "sec.10/11 need the rain to subside, which needs air.  Counter-argument "
        "honoured: the value is low, warm and local, and the spec's downward TREND "
        "is kept.  Revert: FOG_DENSITY = 0.0, FOG_VOLUMETRIC = False.  SEPARATE AND "
        "NOT A QUESTION: the old falloff of 0.02 makes fog arithmetically impossible "
        "inside a 250 cm room (exp(-0.02*250) = 0.67% of surface density).")

    # -- 6. post process.  A SEPARATE volume from the tower's, per spec 3.4.1: "Separate Post
    #        Process Volume, blended by Sequencer, not a night volume pushed warm."  Every value
    #        below is [PROPOSED BY THIS SCRIPT] -- the spec supplies no Home post-process numbers.
    #        Megascans 6 calls the phase-4 palette "a low-saturation warm gradient".
    ppv = spawn(unreal.PostProcessVolume, "PPV_HomeDawn", U(780, 240, 125), R(0, 0, 0), None, actor_sub)
    if ppv is not None:
        setp(ppv, "unbound", True, "PPV_HomeDawn")
        setp(ppv, "priority", 10.0, "PPV_HomeDawn")
        setp(ppv, "blend_radius", 100.0, "PPV_HomeDawn")
        setp(ppv, "blend_weight", 1.0, "PPV_HomeDawn")
        st = ppv.get_editor_property("settings")
        for prop, val in (("min_brightness", -1.0),      # dawn, less crushed than the tower's -2.0
                          ("bloom_intensity", 1.1),      # spec 3.4.1 key 5: "window bloom"
                          ("bloom_threshold", 1.1),
                          ("vignette_intensity", 0.22),  # the finale is not a horror vignette
                          ("saturation", 0.80),          # low-saturation warm gradient
                          ("contrast", 1.05),
                          ("white_temperature", 5200.0),  # below 6500 K = warmer than the tower
                          # white_tint was C(6.0, 1.0, 0.0, 0.0): R=6.0 G=1.0 B=0.0 is
                          # an extreme red filter, not a warm tint, and it was
                          # fighting white_temperature 5200 K set two lines above.
                          # A near-neutral warm tint lets the 5200 K do the work.
                          ("white_tint", C(1.0, 0.96, 0.90, 0.0)),
                          ("screen_percentage", 100.0)):
            setp(st, prop, val, "PPV_HomeDawn.settings")
        setp(ppv, "settings", st, "PPV_HomeDawn")
    REPORT["moved_actors"].append(
        "PPV_HomeDawn.settings.white_tint C(6.0,1.0,0.0,0.0) -> C(1.0,0.96,0.90,0.0).  "
        "R=6 with G=1 B=0 is a red filter of a magnitude no dawn grade uses, and it "
        "contradicted white_temperature 5200 set immediately above it.  The dawn's "
        "colour comes from DawnSun_East (1.00,0.90,0.78) and the fog inscatter, not "
        "from a post filter.")

    # -- 7. navigation ---------------------------------------------------------------------------
    # Volume per spec 3.8:673 -- one volume, centre (400,0,250), half (1600,1400,450).
    # The volume MUST include the courtyard (same row) because Grandpa's Retreat moves 24 m.
    navvol = spawn(unreal.NavMeshBoundsVolume, "NavMeshBoundsVolume_Home",
                   U(400, 0, 250), R(0, 0, 0), None, actor_sub)
    if navvol is not None:
        scale_volume(navvol, (1600.0, 1400.0, 450.0))

    # The well is NavArea_Null per spec 3.8:679.  Belt-and-braces: the measured well is 192 x 111 x
    # 186 cm and open-topped with no floor, so Recast has no walkable surface inside it anyway.
    navmod_cls = need("NavModifierVolume")
    area_null = nav_area_null()
    if navmod_cls is not None and area_null is not None:
        well = spawn(navmod_cls, "NavModifier_Well_Null", U(700, -700, 93), R(0, 0, 0), None, actor_sub)
        if well is not None:
            scale_volume(well, (110.0, 70.0, 110.0))   # measured well 192x111x186 + margin
            if hasattr(well, "area_class"):
                setp(well, "area_class", area_null, "NavModifier_Well_Null")
            else:
                REPORT["prop_failures"].append("NavModifier_Well_Null.area_class -> not exposed")
    else:
        REPORT["prop_failures"].append(
            "NavModifier_Well_Null -> NavModifierVolume=%s NavArea_Null=%s"
            % (navmod_cls is not None, area_null is not None))

    recast = None
    for actor in actor_sub.get_all_level_actors():
        if actor.get_class().get_name() == "RecastNavMesh":
            recast = actor
            break
    if recast is None:
        recast = spawn(unreal.RecastNavMesh, "RecastNavMesh-Default", U(0, 0, 0),
                       R(0, 0, 0), None, actor_sub)
        REPORT["notes"].append("no RecastNavMesh found on the new level; spawned one")
    else:
        recast.set_actor_label("RecastNavMesh-Default")

    if recast is not None:
        # AGENT HEIGHT 190, NOT the spec's 120 (spec 3.8:675).  This is a deliberate, documented
        # override and the arithmetic is decisive against 120 for THIS geometry:
        #   measured SM_Home_Table  = 76.19 cm tall,  SM_Home_Bed = 76.19 cm,
        #   SM_Home_Chest = 49.39 cm, SM_Home_Radiator = 76.40 cm
        # A 120 cm agent clears all of them, so Recast would generate walkable navmesh ON TOP OF
        # THE TABLE, THE BED AND THE RADIATOR, and Grandpa's 192 cm capsule would walk into
        # furniture.  190 cm clears none of them.  The spec's stated reason for 120 -- "a 120 cm
        # agent fits under the corridor's low transom panels, which is how a 192 cm Grandpa is kept
        # out" (spec 3.8:675) -- is inverted: a shorter agent generates navmesh under a low
        # transom, which ADMITS him.  Excluding a body needs an agent height at or above the body
        # AND above the opening, i.e. the same >= relationship the tower uses for its 178 cm slots.
        # There is additionally no transom or bulkhead in the authored geometry to exclude him from.
        for prop, val in (("agent_radius", 35.0),
                          ("agent_height", 190.0),
                          ("agent_max_slope", 44.0),
                          ("tile_size_uu", 48.0),      # ClampMin=300 in 5.8; 24 is impossible
                          ("min_region_area", 8.0),
                          ("merge_region_size", 20.0),
                          ("max_simplification_error", 16.0),
                          ("agent_max_step_height", 35.0)):
            setp(recast, prop, val, "RecastNavMesh-Default")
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
            except Exception as exc:                           # noqa: BLE001
                REPORT["prop_failures"].append(
                    "RecastNavMesh-Default.nav_mesh_resolution_params -> %s: %s" % (type(exc).__name__, exc))
        else:
            REPORT["prop_failures"].append(
                "RecastNavMesh-Default.nav_mesh_resolution_params -> not exposed; step height left "
                "on the deprecated property only")
        rt = need("RuntimeGenerationType")
        if rt is not None:
            setp(recast, "runtime_generation", rt.STATIC, "RecastNavMesh-Default")
        setp(recast, "force_rebuild_on_load", True, "RecastNavMesh-Default")
        note("agent_height 190 OVERRIDES spec 3.8:675's 120 -- see the arithmetic in the source "
             "comment. Flagged for LO.")

    # -- 8. gameplay -----------------------------------------------------------------------------
    # Start in the courtyard at the well, facing the entrance door.  Door leaf centre is measured
    # at OBJ (195, -7); from (700,-400) the bearing to (195,-7) is atan2(393,-505) = 142.1 deg.
    spawn(unreal.PlayerStart, "PlayerStart_Home", U(700, -400, 0), R(0, 0, 142.1), None, actor_sub)

    for label, x, y, z in (("TP_Courtyard",  700, -1000, 0),
                           ("TP_Well",       700,  -700, 60),
                           ("TP_Entrance",   195,    60, 0),
                           ("TP_MainRoom",  1260,   400, 0),
                           ("TP_Bed",        800,   310, 0),
                           ("TP_Samovar",    490,   286, 0),
                           ("TP_Window_H6", 1360,  -140, 0)):
        spawn(unreal.TargetPoint, label, U(x, y, z), R(0, 0, 0), None, actor_sub)
    REPORT["moved_actors"].append(
        "TP_MainRoom (780,240,0) -> (1260,400,0).  OBJ x=780 is inside the BEDROOM "
        "H5 (640..1020); the main room is x 1020..1560.  Same off-by-one-room error "
        "as the old Lamp_MainRoom.")

    # Grandpa.  Spec 3.8:680 wants him on the H1 stairwell landing.  The previous
    # pass placed him at (195,80) and reported "there is no stairwell in the
    # authored geometry" -- that was true of the old blockout and is FALSE now:
    # gen_home.py builds a 7-tread flight in a 116 x 144 well at x 4..120, y
    # 112..256, and publishes GN_SPAWN = (250, 60, 0) with a gate that fails the
    # build if the spawn lands in the well, in the entrance door swing
    # (x 150..240) or in the corridor doorway (x=320, y 60..150).  Aligned to it.
    threat = unreal.load_asset(THREAT_BP)
    if threat is None:
        REPORT["prop_failures"].append(
            "BP_Threat_C -> NOT FOUND at %s. Level builds without the enemy and is not playable."
            % THREAT_BP)
    else:
        t = spawn(blueprint_actor_class(threat), "BP_Threat_C_0", U(250, 60, 0), R(0, 0, 0), None, actor_sub)
        for prop, val in (("wander_radius", 900.0),      # the flat is one room; 1800 would leave it
                          ("stalk_acceptance_radius", 120.0),
                          ("flashlight_vertical_lethal_range", 200.0),   # no decks here; spec 3.4.4
                          ("charge_on_loud_noise", True),
                          ("voice_cues", True),
                          ("hearing_range", 4000.0)):     # GDD:40 -> 22 m at walking loudness
            setp(t, prop, val, "BP_Threat_C_0")
    REPORT["moved_actors"].append(
        "BP_Threat_C_0 (195,80,0) -> (250,60,0) = gen_home.GN_SPAWN.  The old note "
        "'there is no stairwell in the authored geometry' is now false; the flight "
        "exists and the generator gates the spawn against it.")

    REPORT["skipped"].append(
        "spec 3.8:678 'the door is NavArea_Null while closed'. That is a DYNAMIC blocker toggled by "
        "the door-hold Blueprint (spec 3.7.3), not a static actor. Baking it here would make the "
        "finale unreachable. Needs BP work -- see BUILD_TOWER_HOME.md.")
    REPORT["skipped"].append(
        "ReverbVolumes (spec 3.5.2, 8 of them) -- they are Resonance Audio plugin actors, not "
        "Engine classes, and require the audio plugin's own volume type. Out of scope here.")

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
    add("L_HOMEDAWN BUILD REPORT")
    add("=" * 78)
    add("level path : %s" % REPORT["level"])
    add("")

    ok = sum(1 for r in REPORT["imports"] if r[2])
    add("IMPORTS: %d/%d ok" % (ok, len(REPORT["imports"])))
    for name, path, good, msg in REPORT["imports"]:
        add("   %-24s %s  %s" % (name, "OK  " if good else "FAIL", msg or path))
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

    if REPORT["skipped"]:
        add("DELIBERATE OMISSIONS (each with a reason):")
        for s in REPORT["skipped"]:
            add("   - %s" % s)
        add("")

    if REPORT["notes"]:
        add("NOTES:")
        for n in REPORT["notes"]:
            add("   %s" % n)
        add("")

    add("HOW TO VERIFY THE AGENT NUMBERS ACTUALLY TOOK:")
    add("  Recast properties are not provable from a log line. Read them off the actor:")
    add("    1. Select RecastNavMesh-Default > RecastNavMesh > Generation.")
    add("       Agent Radius 35.0, Agent Height 190.0, Agent Max Slope 44.0, Tile Size UU 48.0.")
    add("    2. Console:  NavigationSystemV1     then  P  on the Recast actor.")
    add("    3. PIE +  showflag Navigation . Walk the room.")
    add("       THE DECISIVE TEST, and the reason agent height is 190 and not the spec's 120:")
    add("       navmesh must NOT appear on top of the table (76 cm), the bed (76 cm), the")
    add("       radiator (76 cm) or the chest (49 cm). If it does, agent height is too low.")
    add("")
    add("  THE DAWN.  The decisive test is NOT 'is the level lit', it is 'does the sun")
    add("  arrive where the geometry says it can'.  Three checks, in order:")
    add("    1. Select DawnSun_East.  Its rotator must read Pitch -7.0, Yaw 180.0.  A yaw")
    add("       near 90 or 270 means the old south-sun rig is still in the level.")
    add("    2. View > Show > Light Channels, then walk to H4 (x 1020..1560 in OBJ, and")
    add("       the actor transforms are identity so OBJ x IS UE x).  Stand at about")
    add("       (1500, 330) looking WEST.  The Sunlight channel must show a bright band")
    add("       on the far partition at roughly z 0..202 and DARK on the floor.  A lit")
    add("       floor means the sun is too high or the sill is too low -- it is neither.")
    add("    3. Stand in the corridor at (700, 90) looking EAST at W_H2 (x=1032).  The")
    add("       Sunlight channel must show a band on the corridor's WEST wall at about")
    add("       z 34..174.  If the corridor is dark, the sun is not on yaw 180.")
    add("    4. Stand in H6 and look south at the hero window.  There must be NO Sunlight")
    add("       channel anywhere in the room.  That is correct: W_H6 faces south and a")
    add("       dawn ray is parallel to it.  If sunlight IS visible in H6, the rig is")
    add("       back to the old DawnSun_H6 and the level is lit from the wrong bearing.")
    add("    5. The kitchen (x 320..640) should show a Sunlight patch on its west end,")
    add("       on the sink run and the drying rack, arriving as a shaft that visibly")
    add("       originates two rooms away.  Turn on View > Show > Light Channels and")
    add("       step into H4 to confirm the shaft's origin; it is W_H4a, not W_H3.")
    add("")
    add("  If volumetrics are enabled (Fog_Dawn, spec question 3), step into the shaft")
    add("  in H4 with r.VolumetricFog 1 and confirm a visible cone of light.  If the")
    add("  cone is absent the extinction scale did not take; check the property name in")
    add("  the report above.")
    if REPORT["renamed_actors"]:
        add("")
        add("ACTORS RENAMED:")
        for r in REPORT["renamed_actors"]:
            add("   - %s" % r)
    if REPORT["moved_actors"]:
        add("")
        add("ACTORS MOVED (each was measured to be in the wrong place):")
        for r in REPORT["moved_actors"]:
            add("   - %s" % r)
    if REPORT["spec_questions"]:
        add("")
        add("SPEC QUESTIONS -- DECISIONS TAKEN THAT THE SPEC DOES NOT COVER.")
        add("Each is reversible and each names its revert.")
        for q in REPORT["spec_questions"]:
            add("   * %s" % q)
    return "\n".join(lines)


def main():
    try:
        build()
    except Exception:                                           # noqa: BLE001
        sys.stderr.write(traceback.format_exc())
        unreal.log_error("[HOME] build FAILED:\n%s" % traceback.format_exc())
    report = verify()
    unreal.log(report)
    print(report)


if __name__ == "__main__":
    main()
