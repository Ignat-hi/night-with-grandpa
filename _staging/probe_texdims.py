# Settle the texture resolution question with a real instrument.
#
# `blueprint_get_size_x()` contradicts the file sizes (Research/texture_size_UNRESOLVED). The
# elimination argument already refutes 32x32 (no art texture is under 20 KB; this project's
# genuinely tiny assets weigh ~1.6 KB). But elimination is a bound, not a measurement.
#
# UE stores the SOURCE dimensions on the asset as metadata tags. Read them directly.
import unreal

TAG_CANDIDATES = [
    'TextureSourceWidth', 'TextureSourceHeight',
    'CompressionSizeEstimate', 'LODGroup', 'MipGenSettings',
    'TextureGroup', 'CompressionQuality', 'Filter',
    'AddressY', 'PowerOfTwoMode', 'NumCinematicMipLevels',
]

ASSETS = [
    '/Game/Art/LevelMats/T/PaintedPlaster017/T_PaintedPlaster017_NormalDX',
    '/Game/Art/LevelMats/T/PaintedPlaster017/T_PaintedPlaster017_Color',
    '/Game/Art/LevelMats/T/Wallpaper002C/T_Wallpaper002C_NormalDX',
    '/Game/Art/LevelMats/T/Fabric031/T_Fabric031_NormalDX',
    '/Game/Art/LevelMats/T/Gravel043/T_Gravel043_NormalDX',
    '/Game/Art/LevelMats/T/Asphalt033/T_Asphalt033_NormalDX',
]

for a in ASSETS:
    tex = unreal.load_asset(a)
    name = a.split('/')[-1]
    unreal.log('[GNLog] ==== %s ====' % name)
    if tex is None:
        unreal.log('[GNLog]   not found')
        continue
    unreal.log('[GNLog]   class = %s' % type(tex).__name__)
    for tag in TAG_CANDIDATES:
        try:
            v = unreal.EditorAssetLibrary.get_metadata_tag(tex, tag)
            if v not in (None, ''):
                unreal.log('[GNLog]   %-26s = %s' % (tag, v))
        except Exception as exc:
            unreal.log('[GNLog]   %-26s ! %s' % (tag, str(exc)[:90]))
    # platform data as the cross-check that is not a metadata tag
    try:
        pd = tex.get_editor_property('platform_data')
        if pd is not None:
            mips = pd.get_editor_property('mips')
            unreal.log('[GNLog]   platform_data mip count = %s' % (len(mips) if mips is not None else 'n/a'))
            if mips:
                top = mips[0]
                sz = top.get_editor_property('size_x'), top.get_editor_property('size_y')
                unreal.log('[GNLog]   TOP MIP (what the GPU gets) = %dx%d' % sz)
    except Exception as exc:
        unreal.log('[GNLog]   platform_data ! %s' % str(exc)[:90])
unreal.log('[GNLog] TEXDIM DONE')