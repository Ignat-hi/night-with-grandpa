# READ-ONLY: what is M_Home_Walls actually doing to its normal map?
#
# THE SYMPTOM
# -----------
# After the lighting fix (Research/home_tower_lighting_fixed_2026-10-02.md), Home's walls read
# as heavy blue speckle rather than plaster. That was invisible while the frame was blown out
# at mean luminance 139 - a default-detail read cannot be judged under a wash - so the lighting
# fix is what made it visible. It is now the open art defect on this level.
#
# WHY GUESSING HERE WOULD BE WASTEFUL
# -----------------------------------
# "Fine blue speckle on a dark wall under a low-angle light" has at least four causes, and they
# need opposite fixes:
#
#   1. normal map strength too high        -> reduce the NormalScale multiplier
#   2. the normal TEXTURE itself is noise  -> re-derive the map, not the material
#   3. the wall is genuinely rough and the light is raking -> correct, not a defect
#   4. ray-tracing / Lumen noise at low light -> an engine setting, not an asset
#
# Only reading the graph distinguishes 1 from 3, and only reading the texture distinguishes 2.
# So: dump the graph, report the multiply connected to the Normal pin, and report the normal
# texture's own properties. Then a decision follows from the table instead of from a vibe.
#
# READ-ONLY. It writes nothing.

import unreal

LIB = unreal.MaterialEditingLibrary
TARGET = '/Game/Art/LevelMats/M_Home_Walls'

mat = unreal.load_asset(TARGET)
if mat is None or not isinstance(mat, unreal.Material):
    unreal.log('[GNLog] %s -> not a Material' % TARGET)
else:
    exprs = list(LIB.get_material_expressions(mat))
    unreal.log('[GNLog] %s : %d expressions' % (mat.get_name(), len(exprs)))

    for e in exprs:
        tn = type(e).__name__
        # Any multiply feeding a normal path is the prime suspect for case 1.
        if 'Multiply' in tn or 'Constant' in tn or 'ScalarParameter' in tn:
            try:
                a = e.get_editor_property('a')
                b = e.get_editor_property('b')
                unreal.log('[GNLog]   %-46s a=%s b=%s' % (
                    tn, a if not hasattr(a, 'r') else 'COLOR',
                    b if not hasattr(b, 'r') else 'COLOR'))
            except Exception:
                pass
        if 'TextureSample' in tn or 'TextureCoordinate' in tn or 'AppendVector' in tn \
           or 'ComponentMask' in tn or 'Desaturation' in tn:
            try:
                t = e.get_editor_property('texture')
                unreal.log('[GNLog]   %-46s texture=%s' % (
                    tn, t.get_name() if t is not None else '(none)'))
            except Exception:
                if 'TextureCoordinate' in tn or 'AppendVector' in tn or 'ComponentMask' in tn:
                    unreal.log('[GNLog]   %s' % tn)

    # The normal texture's own state: size, sRGB, compression, and whether it has mips.
    for e in exprs:
        if 'TextureSample' not in type(e).__name__:
            continue
        try:
            t = e.get_editor_property('texture')
        except Exception:
            continue
        if t is None or 'normal' not in t.get_name().lower():
            continue
        unreal.log('[GNLog] --- normal texture %s ---' % t.get_name())
        for prop in ('srgb', 'compression_settings', 'mip_gen_settings',
                     'filter', 'address_x', 'lod_group'):
            try:
                v = t.get_editor_property(prop)
                if hasattr(v, 'value'):
                    v = v.value
                unreal.log('[GNLog]     %-22s %s' % (prop, v))
            except Exception as exc:
                unreal.log('[GNLog]     %-22s <unreadable: %s>' % (prop, exc))
        try:
            import unreal as u
            unreal.log('[GNLog]     size %dx%d' % (t.blueprint_get_size_x(), t.blueprint_get_size_y()))
        except Exception:
            pass

    # Roughness: if the wall is very rough under a raking light, the speckle may be correct.
    for e in exprs:
        if 'TextureSample' not in type(e).__name__:
            continue
        try:
            t = e.get_editor_property('texture')
        except Exception:
            continue
        if t is not None and 'rough' in t.get_name().lower():
            unreal.log('[GNLog] roughness texture: %s  (a near-1 roughness plus a strong normal'
                       ' gives exactly this speckle under a low light)' % t.get_name())

unreal.log('[GNLog] ==== wall probe done ====')