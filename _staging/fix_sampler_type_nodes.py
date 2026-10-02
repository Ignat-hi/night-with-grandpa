# THE FIX: set each texture-sample node's SamplerType from the texture it actually samples.
#
# PROVEN ROOT CAUSE, measured - not inferred
# -----------------------------------------
# _staging/probe_material_nodes.py read every sample node and every texture live, in one
# process, and found REAL mismatches:
#
#   M_Home_Metal         T_Rust004_NormalDX      node=SAMPLERTYPE_COLOR
#                                              texture=SAMPLERTYPE_NORMAL
#   M_Concrete002_Ground T_Concrete002_Rough     node=SAMPLERTYPE_LINEAR_COLOR
#                                              texture=SAMPLERTYPE_MASKS
#   M_Home_Wood          T_Planks021_NormalDX    node=SAMPLERTYPE_COLOR
#                                              texture=SAMPLERTYPE_NORMAL
#
# The material generator set EVERY TextureSampleParameter2D node to the default
# SAMPLERTYPE_COLOR regardless of which texture it sampled. The compiler compares the node's
# declared type against the texture's derived sampler and refuses to compile on a mismatch:
#
#   (Node TextureSampleParameter2D) Sampler type is Color, should be Normal for ...
#   Failed to compile Material for platform PCD3D_SM6, Default Material will be used in game.
#
# And "Default Material will be used in game" IS the checkerboard.
#
# BOTH HALVES WERE WRONG, which is why fixing one did nothing:
#   * the TEXTURES had sRGB on data maps      -> fixed in _staging/fix_sampler_types.py (15)
#   * the NODES had the default sampler type   -> this file
# Neither alone is sufficient, because the compiler compares the two against each other.
#
# THE RULE, AND WHY IT IS DERIVED RATHER THAN HARDCODED
# ---------------------------------------------------
# Set each node's SamplerType to whatever ITS OWN texture derives. Deriving it means the fix
# is correct for every material without a table, and it means a node whose texture is a
# genuine colour map keeps SAMPLERTYPE_COLOR - which is the case that matters, because
# flipping a colour map's sampler to Normal is how a material starts sampling albedo as if it
# were a normal and looks subtly wrong instead of loudly wrong.
#
# This is deliberately NOT "set every node to Normal". That would fix the compile and break
# the colour maps in the same material, which is the trade this project keeps being offered:
# a build that goes green by making the assertion mean something else.
#
# SCOPE: /Game/Art materials only.
#
# HONEST LIMITS:
#   * A zero-failure compile is NOT proof the render is fixed. It is the precondition. The
#     picture still has to be looked at.
#   * Materials in /Game outside Art (the character, Grandpa's face) are NOT touched. If they
#     fail to compile for the same reason, they are a separate change with their own gate.

import unreal
import os

CONTENT_ROOT = unreal.Paths.project_content_dir()
LIB = unreal.MaterialEditingLibrary

SAMPLER = {
    'SAMPLERTYPE_COLOR': unreal.MaterialSamplerType.SAMPLERTYPE_COLOR,
    'SAMPLERTYPE_MASKS': unreal.MaterialSamplerType.SAMPLERTYPE_MASKS,
    'SAMPLERTYPE_LINEAR_COLOR': unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR,
    'SAMPLERTYPE_LINEAR_GRAYSCALE': unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE,
    'SAMPLERTYPE_NORMAL': unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL,
    'SAMPLERTYPE_GRAYSCALE': unreal.MaterialSamplerType.SAMPLERTYPE_GRAYSCALE,
}


def comp_token(v):
    s = str(v)
    for t in ('TC_DEFAULT', 'TC_NORMALMAP', 'TC_MASKS', 'TC_GRAYSCALE'):
        if t in s:
            return t
    return s


def sampler_token(v):
    s = str(v)
    for t in SAMPLER:
        if t in s:
            return t
    return s


def derive_from_texture(t):
    """Mirror UTexture::GetSamplerSource(): sRGB wins, then compression."""
    srgb = bool(t.get_editor_property('srgb'))
    if srgb:
        return 'SAMPLERTYPE_COLOR'
    comp = comp_token(t.get_editor_property('compression_settings'))
    if comp == 'TC_MASKS':
        return 'SAMPLERTYPE_MASKS'
    if comp == 'TC_GRAYSCALE':
        return 'SAMPLERTYPE_LINEAR_GRAYSCALE'
    if comp == 'TC_NORMALMAP':
        return 'SAMPLERTYPE_NORMAL'
    return 'SAMPLERTYPE_LINEAR_COLOR'


mats = []
for dirpath, _dn, fns in os.walk(os.path.join(CONTENT_ROOT, 'Art')):
    for fn in fns:
        if fn.lower().endswith('.uasset'):
            rel = os.path.relpath(os.path.join(dirpath, fn), CONTENT_ROOT).replace('\\', '/')
            mats.append('/Game/' + rel.rsplit('.', 1)[0])

unreal.log('[GNLog] ==== sampler-type fix begin ====')

changed_mats = []
changed_nodes = []
skipped_no_tex = []
already_ok = []
failed = []

for pkg in mats:
    mat = unreal.load_asset(pkg)
    if mat is None or not isinstance(mat, unreal.Material):
        continue
    try:
        exprs = list(LIB.get_material_expressions(mat))
    except Exception:
        continue

    touched = 0
    for e in exprs:
        if 'TextureSample' not in type(e).__name__:
            continue
        try:
            t = e.get_editor_property('texture')
        except Exception:
            continue
        if t is None:
            skipped_no_tex.append('%s / %s' % (pkg.split('/')[-1], type(e).__name__))
            continue

        want = derive_from_texture(t)
        try:
            have = sampler_token(e.get_editor_property('sampler_type'))
        except Exception:
            continue
        if have == want:
            already_ok.append(pkg.split('/')[-1])
            continue
        try:
            e.set_editor_property('sampler_type', SAMPLER[want])
            touched += 1
            changed_nodes.append((pkg.split('/')[-1], t.get_name(), have, want))
        except Exception as exc:
            failed.append((pkg.split('/')[-1], str(exc)))

    if touched:
        try:
            # Recompile immediately so the log line for this material is produced by THIS
            # edit and not carried over from the cache.
            LIB.recompile_material(mat)
            mat.modify()
            unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)
            changed_mats.append(pkg.split('/')[-1])
        except Exception as exc:
            failed.append((pkg.split('/')[-1], 'save: %s' % exc))

unreal.log('[GNLog] materials edited : %d' % len(changed_mats))
unreal.log('[GNLog] nodes retyped    : %d' % len(changed_nodes))
unreal.log('[GNLog] nodes already ok : %d' % len(already_ok))
unreal.log('[GNLog] nodes w/o texture: %d' % len(skipped_no_tex))
unreal.log('[GNLog] failures         : %d' % len(failed))
unreal.log('[GNLog] --- the changes ---')
for m, t, h, w in changed_nodes[:60]:
    unreal.log('[GNLog]   %-26s %-34s %s -> %s' % (m, t, h, w))
for m, e in failed[:10]:
    unreal.log('[GNLog]   FAILED %s -> %s' % (m, e))
unreal.log('[GNLog] ==== sampler-type fix end ====')
unreal.log('[GNLog] GATE: this run is only a success if the log now has ZERO')
unreal.log('[GNLog] "Default Material will be used in game" lines.')
