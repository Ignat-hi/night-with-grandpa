# apply_physics_table_ue.py -- GENERATED, run inside the UE editor.
#
# Run from Tools > Execute Python Script, with PythonScriptPlugin
# mounted. It writes GN_Grandpa_PhysicsAsset in place.
#
# What it can and cannot do, per PHYSICS_REBUILD.md:213-224:
#   create/regenerate the asset in place  -> YES
#   write AggGeom / FKSphylElem           -> YES
#   set per-channel responses that reach  -> NO  (see PHYSICS_REBUILD.md:444)
#     the runtime
#   add a body for a skipped bone         -> NO, and NOT NEEDED HERE
#
# The component-level collision profile in GNThreat.cpp:110-167 is what
# actually makes the player collide; this script only shapes the bodies.
#
# ------------------------------------------------------------------
# API NAMES: header-verified vs convention-derived. No generated
# unreal.py stub exists in this engine install, so the Python enum
# spellings below could NOT be verified from disk. Check them on the
# first run with:
#     print([n for n in dir(unreal.CollisionEnabled) if not n.startswith('_')])
#     print([n for n in dir(unreal.CollisionTraceFlag) if not n.startswith('_')])
#
#   HEADER-VERIFIED (writable from Python):
#     ShapeElem.h:157-158  bContributeToMass  UPROPERTY(EditAnywhere)
#     ShapeElem.h:162-163  CollisionEnabled   UPROPERTY(EditAnywhere)
#       (that second one is PER-SHAPE, so it can be set on the
#        FKSphylElem as well as on the body's DefaultInstance)
#     BodyInstance.h:391-392 CollisionEnabled UPROPERTY(EditAnywhere)
#     SkeletalMeshEditorSubsystem.h:317-325 create_physics_asset
#       is UFUNCTION(BlueprintCallable) and non-modal
#
#   CONVENTION-DERIVED (standard UE Python naming, UNVERIFIED here):
#     unreal.CollisionEnabled.QUERY_AND_PHYSICS / .NO_COLLISION
#     unreal.CollisionTraceFlag.USE_SIMPLE_AS_COMPLEX
#     b.agg_geom.sphyl_elems  (C++ SphylElems)
#
#   KNOWN NOT TO WORK, do not try it here:
#     writing BoneName. BodySetupCore.h:26-27 is VisibleAnywhere, which
#     expands to CPF_EditConst, and PropertyAccessUtil.h:101,104 refuses
#     CPF_EditConst on both write paths. This script only READS bone_name
#     to look the row up.
# ------------------------------------------------------------------

import json, math, unreal

TABLE = json.load(open(r'E:\\GNight\\_staging\\blender\\out\\physics_table_24.json'))
MESH = '/Game/GN_Character/GN_Grandpa.GN_Grandpa'

mesh = unreal.load_asset(MESH)
if not mesh:
    raise RuntimeError('no mesh at ' + MESH)

# 1. Regenerate in place. This is non-modal and BlueprintCallable
#    (SkeletalMeshEditorSubsystem.h:317-325); it reuses an existing
#    GN_Grandpa_PhysicsAsset rather than making a second one.
phys = unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)
if not phys:
    raise RuntimeError('create_physics_asset returned None')
unreal.log('bodies generated: %d' % len(phys.skeletal_body_setups))

# 2. Reshape every body the table names, in place.
applied, missing, skipped = 0, [], []
for b in phys.skeletal_body_setups:
    row = next((r for r in TABLE['bodies'] if r['bone'] == str(b.bone_name)), None)
    if row is None:
        skipped.append(str(b.bone_name))
        continue
    if not row['generator_makes_body']:
        missing.append(str(b.bone_name))
    r_cm = float(row['radius_cm'])
    L_cm = float(row['length_cm'])
    if row['collision'] == 'NC':
        b.agg_geom.empty_elements()
        b.default_instance.set_editor_property(
            'collision_enabled', unreal.CollisionEnabled.NO_COLLISION)
        applied += 1
        continue
    sphyl = unreal.KSphylElem()
    sphyl.center = unreal.Vector(0.0, 0.0, L_cm * 0.5)
    sphyl.rotation = unreal.Rotator(0.0, 0.0, 0.0)
    sphyl.radius = r_cm
    sphyl.length = L_cm
    sphyl.name = str(b.bone_name)
    sphyl.set_editor_property('contribute_to_mass',
                              bool(row['contribute_mass']))
    b.agg_geom.empty_elements()
    b.agg_geom.sphyl_elems = [sphyl]
    b.set_editor_property('collision_trace_flag',
              unreal.CollisionTraceFlag.USE_SIMPLE_AS_COMPLEX)
    b.default_instance.set_editor_property(
        'collision_enabled', unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    applied += 1

unreal.log('applied=%d  no_table_row=%s  generator_skipped=%s'
        % (applied, skipped, missing))
if missing:
    unreal.log_warning('generator skipped bones the table wants as QAP: %s -- see PHYSICS_REBUILD.md 4.5' % missing)
unreal.EditorAssetLibrary.save_loaded_asset(phys)
unreal.EditorAssetLibrary.save_loaded_asset(mesh)
unreal.log('SAVED. Restart the editor before judging anything: UPhysicsAsset::PostLoad rebuilds BodySetupIndexMap.')
