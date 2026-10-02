# READ-ONLY probe: what sampler state do the complained-about textures actually carry?
#
# WHY THIS EXISTS. After the sRGB sweep, a FRESH editor boot still reported:
#   LogMaterial: Failed to compile Material for platform PCD3D_SM6,
#   Default Material will be used in game.
#   (Node TextureSampleParameter2D) Sampler type is Color, should be Normal for
#     /Game/Art/LevelMats/T/Rust004/T_Rust004_NormalDX
#
# The sweep had reported those textures "already-correct". The sweep and the engine
# disagreed, so one of them is reading something other than the truth. This probe reads
# the properties directly and prints the raw values, with NO writes, so the disagreement
# becomes visible instead of being resolved by assumption.
#
# Read-only on purpose: this must be able to run against a dirty tree without changing it,
# and a probe that writes cannot be trusted to describe the state it found.

import unreal
import os

CONTENT_ROOT = unreal.Paths.project_content_dir()

# Every texture the engine named in its own compile errors, plus the ones the sweep touched,
# so a disagreement shows up as a row rather than as an absence.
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
    '/Game/Art/LevelMats/T/Bricks097/T_Bricks097_Roughness',
    '/Game/Art/LevelMats/T/CorrugatedSteel009/T_CorrugatedSteel009_NormalDX',
    '/Game/Art/LevelMats/T/T_Gravel043_Roughness',
    '/Game/Art/LevelMats/T/T_Wallpaper002C_Roughness',
]

# What the ENGINE says each one should be, copied from its own error text.
SHOULD = {
    'T_Concrete002_Rough':                 'Masks',
    'T_Concrete002_Normal':                'Normal',
    'T_Rust004_NormalDX':                  'Normal',
    'T_Rust004_Roughness':                 'Linear Color',
    'T_Rust004_Metalness':                 'Linear Color',
    'T_Planks021_NormalDX':                'Normal',
    'T_Planks021_Roughness':               'Linear Color',
    'T_Planks021_AmbientOcclusion':        'Linear Color',
    'T_Bricks097_NormalDX':                'Normal',
    'T_Bricks097_Roughness':               'Linear Color',
    'T_CorrugatedSteel009_NormalDX':       'Normal',
    'T_Gravel043_Roughness':               'Linear Grayscale',
    'T_Wallpaper002C_Roughness':           'Linear Grayscale',
}

# UE derives the sampler from sRGB FIRST, then from compression settings. This mirrors
# UTexture::GetSamplerSource so the probe reports what the COMPILER will see, not just the
# flags - because a texture can have sRGB False and still report a sampler the node rejects
# if its compression setting disagrees.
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


unreal.log('[GNLog] ==== sampler probe begin (READ ONLY) ====')
unreal.log('[GNLog] %-34s %-6s %-16s %-18s %-18s %s' % (
    'texture', 'srgb', 'compression', 'sampler(derived)', 'engine wants', 'verdict'))

rows = []
for pkg in WANTED:
    tex = unreal.load_asset(pkg)
    name = pkg.split('/')[-1]
    if tex is None or not isinstance(tex, unreal.Texture2D):
        unreal.log('[GNLog] %-34s MISSING or not a Texture2D' % name)
        continue
    try:
        srgb = bool(tex.get_editor_property('srgb'))
        comp = str(tex.get_editor_property('compression_settings'))
        want = SHOULD.get(name, '?')
        derived = sampler_from(srgb, comp)
        ok = 'OK' if derived.lower() == want.lower() else 'MISMATCH'
        rows.append((name, srgb, comp, derived, want, ok))
        unreal.log('[GNLog] %-34s %-6s %-16s %-18s %-18s %s' % (
            name, srgb, comp, derived, want, ok))
    except Exception as exc:
        unreal.log('[GNLog] %-34s READ FAILED: %s' % (name, exc))

unreal.log('[GNLog] ==== sampler probe end ====')
unreal.log('[GNLog] probed=%d  mismatches=%d' % (len(rows), sum(1 for r in rows if r[5] == 'MISMATCH')))
for r in rows:
    if r[5] == 'MISMATCH':
        unreal.log('[GNLog] MISMATCH %s: srgb=%s comp=%s -> derived "%s" but engine wants "%s"' % (
            r[0], r[1], r[2], r[3], r[4]))
