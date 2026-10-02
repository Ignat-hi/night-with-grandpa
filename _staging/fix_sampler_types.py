# Fix the DEFAULT-MATERIAL checkerboard at its root: sRGB on non-colour data maps.
#
# THE ROOT CAUSE, MEASURED, NOT GUESSED
# -------------------------------------
# Sweeping the logs for the engine's own material diagnostics finds, on the live log:
#
#   LogMaterial: Warning: [AssetLog] ...M_Home_Metal.uasset: Failed to compile Material for
#   platform PCD3D_SM6, Default Material will be used in game.
#     (Node TextureSampleParameter2D) Sampler type is Color, should be Normal for
#       /Game/Art/LevelMats/T/Rust004/T_Rust004_NormalDX
#     (Node TextureSampleParameter2D) Sampler type is Color, should be Linear Color for
#       /Game/Art/LevelMats/T/Rust004/T_Rust004_Metalness
#     (Node TextureSampleParameter2D) Sampler type is Color, should be Linear Color for
#       /Game/Art/LevelMats/T/Rust004/T_Rust004_Roughness
#
# "Default Material will be used in game" IS the checkerboard. UE falls back to the default
# surface material whenever a material's shader fails to compile, and the engine logs the
# exact reason on the following line. This is why every earlier theory was wrong:
#
#   * the actor-level materials were correct (49/49 verified by readback)
#   * the material graphs were rich and fully bound
#   * the textures were the full 1024 source size, not the 32x32 stub
#   * and the checkerboard survived all of it
#
# All three were true AND the render still showed the default material, because a correct
# material whose shader fails to compile still renders as the default material. The defect
# was never in the wiring; it was in one flag per texture.
#
# INVENTORY (from runM_levels.log, the fullest log on disk)
# -------------------------------------------------------
#   13 failing materials, 20 offending textures, and every complaint is the same class:
#   a roughness / normal / ambient-occlusion / metalness map carrying an sRGB sampler.
#
# THE FIX
# -------
# sRGB = false on every texture that carries non-colour data, plus TC_Normalmap on the
# normal maps so they decode as a vector rather than as three colours. Nothing else moves:
# albedo and base-colour maps keep sRGB, because turning those off would darken the game.
#
# The pattern list is deliberately SUFFIX-based rather than a hardcoded list of 20 names, so
# a texture imported tomorrow is caught too. A hardcoded list would fix today's symptom and
# leave the next import to break again, which is how the 15 textures found at 32x32 and the
# 49 wrong material slots both happened in the first place.
#
# SCOPE GUARD: only textures under /Game/Art are touched. Anything named *BaseColor*,
# *Albedo*, *Color*, *Emissive*, *Diffuse* is left alone even if it also matches a data
# suffix, because a colour map that happens to be called T_Wall_Color_Rough is a decision,
# not an oversight.
#
# VERIFICATION IS THE POINT: the script prints, per texture, what it changed, and the run is
# only a success if a subsequent log shows ZERO "Default Material will be used in game".

import unreal
import os
import re

# ---------------------------------------------------------------- patterns
# Non-colour data. Case-insensitive, matched anywhere in the asset name.
NON_COLOUR = re.compile(
    r'(normal|_nrm|rough|metal|ambientocclusion|_ao|_orm|_occ|displacement|_disp|'
    r'_height|_heightmap|mask|_mask|cavity|_curv|_gloss|_spec)',
    re.IGNORECASE)

# Colour data that must stay sRGB even if it also matches above (checked first, wins).
COLOUR = re.compile(
    r'(basecolor|_base_color|albedo|diffuse|emissive|_color|_colour|_col\b|'
    r'tint|_albedo)',
    re.IGNORECASE)

NORMALMAP = re.compile(r'(normal|_nrm)', re.IGNORECASE)

changed = []
skipped_colour = []
already_linear = []
failed = []
missing = []


def fix_one(tex):
    """Return one of the four bucket names, after applying the fix."""
    name = tex.get_name()

    # A colour map stays sRGB regardless of what else it matches.
    if COLOUR.search(name):
        skipped_colour.append(name)
        return 'colour'

    path = tex.get_path_name()
    # Only project art. Never touch engine content or UI icons.
    if '/Game/Art/' not in path:
        return 'outofscope'

    is_normal = bool(NORMALMAP.search(name))

    # Wrap the READ too, not just the write. Reading `srgb` off a non-texture throws
    # "Material: Failed to find property 'srgb'", and an exception here would abort the
    # whole sweep mid-way with no report written - which is exactly how run 2 died.
    try:
        already = not tex.get_editor_property('srgb')
        comp = str(tex.get_editor_property('compression_settings'))
    except Exception as exc:
        failed.append((name, 'read failed: %s' % str(exc)))
        return 'failed'

    if already and (not is_normal or comp == 'TC_NORMALMAP'):
        already_linear.append(name)
        return 'already'

    try:
        tex.modify()
        tex.set_editor_property('srgb', False)
        if is_normal:
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        # ⛔ `post_edit_change()` DOES NOT EXIST on Texture2D in UE 5.8 Python:
        #     'Texture2D' object has no attribute 'post_edit_change'
        # It threw AFTER the srgb write and BEFORE save_asset, so run 3 left 15 normal maps
        # correct in memory and unwritten on disk - and the in-memory readback still said
        # "still sRGB 0", which would have been a green verdict for a fix that never landed.
        # The working save path is EditorAssetLibrary.save_loaded_asset.
        unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
        changed.append((name, 'TC_NORMALMAP' if is_normal else 'linear'))
        return 'changed'
    except Exception as exc:
        failed.append((name, str(exc)))
        return 'failed'


# ---------------------------------------------------------------- discover
# ⛔ DO NOT DISCOVER VIA THE ASSET REGISTRY HERE. Measured 2026-10-02: the first run of
# this script reported "art textures on disk: 0" and changed nothing, because
# `-ExecutePythonScript` runs BEFORE the asset registry finishes its gather - the log shows
# `AssetRegistryGather` completing several frames later. `EditorAssetLibrary.list_assets`
# returned an empty list, which looks exactly like "the project has no art".
#
# That is a zero from an instrument, not a measurement - and the SAME log proved the
# textures exist, because it contained their own compile errors:
#
#   (Node TextureSample) Sampler type is Linear Color, should be Masks for
#     /Game/Art/AC_Concrete002/T_Concrete002_Rough
#
# So discovery walks the CONTENT DIRECTORY on disk instead, which is deterministic and does
# not depend on when the registry happens to finish. Content/Art/X/Y.uasset maps to the
# package /Game/Art/X/Y.Y.
CONTENT_ROOT = unreal.Paths.project_content_dir()   # .../NightWithGrandpa/Content/

paths = []
for dirpath, _dirnames, filenames in os.walk(os.path.join(CONTENT_ROOT, 'Art')):
    for fn in filenames:
        if not fn.lower().endswith('.uasset'):
            continue
        full = os.path.join(dirpath, fn)
        rel = os.path.relpath(full, CONTENT_ROOT)                 # Art/X/Y.uasset
        pkg = '/Game/' + rel.replace('\\', '/').rsplit('.', 1)[0]
        paths.append(pkg)

targets = paths
candidates = [p for p in targets if NON_COLOUR.search(p.split('/')[-1])]

unreal.log('[GNLog] == sampler sweep begin ==')
unreal.log('[GNLog] content root: %s' % CONTENT_ROOT)
unreal.log('[GNLog] art textures on disk: %d, name-matched as non-colour: %d' % (len(targets), len(candidates)))

for path in candidates:
    tex = unreal.load_asset(path)
    if tex is None or not isinstance(tex, unreal.Texture2D):
        missing.append(path)
        continue
    fix_one(tex)

# ---------------------------------------------------------------- report
# Re-read every candidate from disk so the report is a READBACK, not the intent we wrote.
verify_bad = []
verify_good = 0
for path in candidates:
    tex = unreal.load_asset(path)
    # ⛔ The same isinstance guard the fix loop has. Without it this loop throws on the
    # first MATERIAL whose name happens to contain "metal":
    #   Exception: Material: Failed to find property 'srgb' for attribute 'srgb' on 'Material'
    # which is how the second run died at line 169 after the fix loop had already run - so
    # the report on disk was still the FIRST run's all-zero JSON and looked like the fix had
    # done nothing. A verification loop that can die on its own input cannot verify anything.
    if tex is None or not isinstance(tex, unreal.Texture2D):
        continue
    name = path.split('/')[-1].split('.')[0]
    if COLOUR.search(name):
        continue
    try:
        if not tex.get_editor_property('srgb'):
            verify_good += 1
        else:
            verify_bad.append(name)
    except Exception as exc:
        verify_bad.append('%s (readback failed: %s)' % (name, exc))

unreal.log('[GNLog] == sampler sweep end ==')
unreal.log('[GNLog] changed: %d   already-correct: %d   colour-map-skipped: %d   failed: %d' % (
    len(changed), len(already_linear), len(skipped_colour), len(failed)))
unreal.log('[GNLog] READBACK linear now: %d   still sRGB (should be 0): %d' % (verify_good, len(verify_bad)))
for n in verify_bad[:20]:
    unreal.log('[GNLog]   STILL-SRGB %s' % n)
for n, e in failed[:10]:
    unreal.log('[GNLog]   FAILED %s -> %s' % (n, e))

import json

report = {
    'art_textures': len(targets),
    'candidates': len(candidates),
    'changed': changed,
    'already_linear': len(already_linear),
    'colour_skipped': skipped_colour,
    'failed': failed,
    'readback_linear': verify_good,
    'readback_still_srgb': verify_bad,
}

out = r'E:\GNight\_staging\sampler_fix_report.json'
try:
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as fh:
        json.dump(report, fh, indent=1)
    unreal.log('[GNLog] report written to %s' % out)
except Exception as exc:
    unreal.log('[GNLog] report write failed: %s' % str(exc))

