# Recompile the materials whose textures were just corrected.
#
# WHY A TEXTURE FIX ALONE WAS NOT ENOUGH - measured, not guessed
# -----------------------------------------------------------
# The sRGB sweep corrected 15 textures and a fresh boot still logged:
#
#   LogMaterial: M_Home_Metal.uasset: Failed to compile Material for platform PCD3D_SM6,
#   Default Material will be used in game.
#     (Node TextureSampleParameter2D) Sampler type is Color, should be Normal for
#       /Game/Art/LevelMats/T/Rust004/T_Rust004_NormalDX
#
# A READ-ONLY probe then showed the texture is already correct:
#
#   T_Rust004_NormalDX   srgb=False   compression=TC_NORMALMAP
#
# So the texture and the complaint cannot both be describing the same moment. The
# explanation is the derived data cache: a material that failed to compile is CACHED as
# failed, so a new process does not retry it - it replays the error. Changing the texture's
# sampler flags does not invalidate that cached shader.
#
# This is also the only reading that fits the rest of the record. `run5` in
# Research/checkerboard_third_pass_2026-10-01.md showed ZERO compile warnings and the grid
# was still on screen: with a cached failure the material is not even re-attempted, so a run
# can be warning-free AND still render the default material. "No compile errors" was never
# evidence of a working material.
#
# So: force every project material to recompile, then let the compile errors surface fresh.
#
# SCOPE: /Game/Art materials only. Engine content and the character master materials are
# left alone; recompiling a material that is not ours produces noise, not evidence.
#
# HONEST LIMITS, stated up front:
#   * This script cannot prove the render is fixed. It can only prove that the materials
#     RECOMPILED and what the compiler says now. The render is a separate gate.
#   * A material whose expression graph declares SamplerType=Color while its texture is
#     linear will still fail, and that is a MATERIAL edit, not a texture edit. This script
#     will report which ones, if any.

import unreal
import os

CONTENT_ROOT = unreal.Paths.project_content_dir()
MATS = []

for dirpath, _dn, fns in os.walk(os.path.join(CONTENT_ROOT, 'Art')):
    for fn in fns:
        if fn.lower().endswith('.uasset'):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, CONTENT_ROOT).replace('\\', '/')
            MATS.append('/Game/' + rel.rsplit('.', 1)[0])

unreal.log('[GNLog] ==== material recompile begin ====')
unreal.log('[GNLog] art assets considered: %d' % len(MATS))

recompiled = []
not_material = []

for pkg in MATS:
    obj = unreal.load_asset(pkg)
    if obj is None:
        continue
    if not isinstance(obj, unreal.Material):
        not_material.append(pkg)
        continue
    try:
        # The call that matters: it re-runs the shader compiler for this material with the
        # textures' CURRENT sampler state, and it invalidates the cached failure.
        unreal.MaterialEditingLibrary.recompile_material(obj)
        recompiled.append(pkg.split('/')[-1])
    except Exception as exc:
        unreal.log('[GNLog]   RECOMPILE FAILED %s -> %s' % (pkg, exc))

unreal.log('[GNLog] materials recompiled: %d   (non-material assets skipped: %d)' % (
    len(recompiled), len(not_material)))
unreal.log('[GNLog] ==== material recompile end ====')
unreal.log('[GNLog] NOW READ THE NEXT TWO LOG LINES:')
unreal.log('[GNLog]   (a) any "Default Material will be used in game" is a REAL remaining failure')
unreal.log('[GNLog]   (b) the number of those lines is the number of materials still broken')
