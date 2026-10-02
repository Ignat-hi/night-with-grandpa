# READ-ONLY: is the TEXTURE GROUP overriding the per-texture sRGB flag?
#
# THE HYPOTHESIS, and why it is the right next question.
# ----------------------------------------------------
# After correcting sRGB on 15 textures and force-recompiling all 38 art materials, the
# compiler still reports, verbatim:
#
#   (Node TextureSampleParameter2D) Sampler type is Color, should be Normal for
#     /Game/Art/LevelMats/T/Rust004/T_Rust004_NormalDX
#
# while a read-only probe of that same texture reports:
#
#   T_Rust004_NormalDX   srgb=False   compression=TC_NORMALMAP
#
# Those cannot both describe the same moment unless the per-texture flag is not what the
# compiler reads. And there is a documented mechanism for exactly that in this project:
# textures set to `TMGS_FromTextureGroup` take their sRGB and compression settings FROM THE
# GROUP, not from the texture. AGENTS.md 2.6 records that `T_Asphalt002_*` and
# `T_Concrete002_*` were found on `TMGS_NoMipmaps` and were moved to `TMGS_FromTextureGroup`
# as a project-wide fix - which is precisely the mode in which the group wins.
#
# UTexture::GetSamplerSource() consults the effective settings, so a texture whose group
# forces sRGB reports SAMPLERTYPE_Color no matter what the texture's own flag says.
#
# WHAT THIS PROBE DOES: for each texture the compiler complained about, print
#   - the texture's own srgb and compression
#   - its TextureGroup / LODGroup
#   - the group's sRGB and compression settings
# and derive the sampler the way the compiler would once the group is taken into account.
#
# READ-ONLY. It writes nothing, because a probe that writes cannot describe the state it
# found, and because the next step's correctness depends on this being an observation.

import unreal

WANTED = [
    '/Game/Art/AC_Concrete002/T_Concrete002_Rough',
    '/Game/Art/AC_Concrete002/T_Concrete002_Normal',
    '/Game/Art/LevelMats/T/Rust004/T_Rust004_NormalDX',
    '/Game/Art/LevelMats/T/Rust004/T_Rust004_Roughness',
    '/Game/Art/LevelMats/T/Rust004/T_Rust004_Metalness',
    '/Game/Art/LevelMats/T/Planks021/T_Planks021_NormalDX',
    '/Game/Art/LevelMats/T/Planks021/T_Planks021_Roughness',
    '/Game/Art/LevelMats/T/Planks021/T_Planks021_AmbientOcclusion',
    '/Game/Art/LevelMats/T/Bricks097/T_Bricks097_NormalDX',
    '/Game/Art/LevelMats/T/CorrugatedSteel009/T_CorrugatedSteel009_NormalDX',
    '/Game/Art/LevelMats/T/T_Gravel043_Roughness',
    '/Game/Art/LevelMats/T/T_Wallpaper002C_Roughness',
    '/Game/Art/LevelMats/T/Plaster007/T_Plaster007_NormalDX',
]

SHOULD = {
    'T_Concrete002_Rough': 'Masks', 'T_Concrete002_Normal': 'Normal',
    'T_Rust004_NormalDX': 'Normal', 'T_Rust004_Roughness': 'Linear Color',
    'T_Rust004_Metalness': 'Linear Color', 'T_Planks021_NormalDX': 'Normal',
    'T_Planks021_Roughness': 'Linear Color',
    'T_Planks021_AmbientOcclusion': 'Linear Color',
    'T_Bricks097_NormalDX': 'Normal', 'T_CorrugatedSteel009_NormalDX': 'Normal',
    'T_Gravel043_Roughness': 'Linear Grayscale',
    'T_Wallpaper002C_Roughness': 'Linear Grayscale',
    'T_Plaster007_NormalDX': 'Normal',
}

GROUPS = {}


def enum_name(v):
    """TextureCompressionSettings str() gives '<TC_NORMALMAP: 1>'; take the token."""
    s = str(v)
    for tok in ('TC_DEFAULT', 'TC_NORMALMAP', 'TC_MASKS', 'TC_GRAYSCALE',
                'TC_DISPLACEMENTMAP', 'TC_VECTOR_DISPLACEMENTMAP',
                'TC_HDR', 'TC_BC7', 'TC_RGBA', 'TC_RGBAF', 'TC_RG16', 'TC_R16'):
        if tok in s:
            return tok
    return s


def sampler_from(srgb, comp):
    if srgb:
        return 'Color'
    if comp == 'TC_MASKS':
        return 'Masks'
    if comp == 'TC_GRAYSCALE':
        return 'Linear Grayscale'
    if comp == 'TC_NORMALMAP':
        return 'Normal'
    return 'Linear Color'


unreal.log('[GNLog] ==== texture-group probe begin (READ ONLY) ====')

for pkg in WANTED:
    tex = unreal.load_asset(pkg)
    name = pkg.split('/')[-1]
    if tex is None or not isinstance(tex, unreal.Texture2D):
        unreal.log('[GNLog] %-34s MISSING' % name)
        continue
    try:
        srgb = bool(tex.get_editor_property('srgb'))
        comp = enum_name(tex.get_editor_property('compression_settings'))
    except Exception as exc:
        unreal.log('[GNLog] %-34s own-settings read failed: %s' % (name, exc))
        continue

    # The group, under whichever name 5.8 exposes.
    group = None
    gprop = None
    for cand in ('texture_group', 'lod_group'):
        try:
            group = tex.get_editor_property(cand)
            gprop = cand
            break
        except Exception:
            continue

    gname = 'n/a'
    gsrgb = None
    gcomp = None
    gsamp = None
    if group is not None:
        gname = str(getattr(group, 'group_name', group))
        gsrgb = None
        gcomp = None
        for prop, dest in (('srgb', 's'), ('compression_settings', 'c')):
            try:
                v = group.get_editor_property(prop)
                if dest == 's':
                    gsrgb = bool(v)
                else:
                    gcomp = enum_name(v)
            except Exception:
                pass
        # The effective settings the group imposes.
        eff_srgb = srgb if gsrgb is None else gsrgb
        eff_comp = comp if gcomp is None else gcomp
        gsamp = sampler_from(eff_srgb, eff_comp)
    else:
        gsamp = sampler_from(srgb, comp)

    want = SHOULD.get(name, '?')
    ok = 'OK' if gsamp.lower() == want.lower() else 'MISMATCH'
    unreal.log('[GNLog] %-32s own(srgb=%-5s %-12s) group=%-14s via=%-10s grpSrgb=%-5s grpComp=%-12s -> %-18s want %-18s %s' % (
        name, srgb, comp, gname, gprop, gsrgb, gcomp, gsamp, want, ok))

    # Cache the group objects so the follow-up script can write to them if needed.
    if group is not None:
        GROUPS[gname] = group

unreal.log('[GNLog] ==== texture-group probe end ====')
unreal.log('[GNLog] distinct groups encountered: %d' % len(GROUPS))

# Also enumerate EVERY texture group in the project with its settings, because the fix is
# probably "put the data map in a group that is already linear" rather than "edit textures".
try:
    grp_enum = unreal.TextureGroupContainer  # placeholder, real access below
except Exception:
    pass

unreal.log('[GNLog] --- every texture group and its settings ---')
for path in unreal.EditorAssetLibrary.list_assets('/Engine/EngineResources', recursive=True, include_folder=False):
    if 'TextureGroup' not in path:
        continue
    g = unreal.load_asset(path)
    if g is None:
        continue
    try:
        gn = str(getattr(g, 'group_name', '?'))
        gs = g.get_editor_property('srgb')
        gc = enum_name(g.get_editor_property('compression_settings'))
        unreal.log('[GNLog]   %-28s srgb=%-6s comp=%-12s -> sampler %s' % (
            gn, gs, gc, sampler_from(bool(gs), gc)))
    except Exception as exc:
        unreal.log('[GNLog]   %s -> read failed %s' % (path, exc))
