# DEEP READ-ONLY PROBE, take 2: the nodes ARE reachable, via get_material_expressions.
#
# Take 1 failed with "could not read expressions via (expressions|expression_collection)" on
# all four materials - the UE 5.1+ expression-collection refactor means UMaterial has no
# `expressions` property any more. Enumerating the API surface found the real accessor:
#
#   MaterialEditingLibrary.get_material_expressions(material)   <-- this
#
# A probe that concludes "not reachable" after trying two property names has not finished
# looking. The lesson is the one this project keeps re-learning from the other direction: a
# zero from an instrument is a fact about the instrument until proven otherwise.
#
# WHAT IT READS, for each failing material:
#   * every texture-sample expression, its TYPE (plain TextureSample vs
#     TextureSampleParameter2D - the engine's error names both)
#   * the node's declared SamplerType  -> this is the "should be ..." half
#   * the texture the node points at, and that texture's LIVE srgb / compression
#     -> this is the "is ..." half
#
# Then it derives the sampler the way the compiler does and compares. If they disagree here,
# the disagreement is real and the fix is a MATERIAL edit. If they agree, the log line is
# stale and the recompile never re-ran the shader - a different defect, equally worth knowing.
#
# READ-ONLY. It writes nothing, so it can be re-run and mean the same thing twice.

import unreal

TARGETS = [
    ('/Game/Art/LevelMats/M_Home_Metal', 'T_Rust004_NormalDX', 'Normal'),
    ('/Game/Art/AC_Concrete002/M_Concrete002_Ground', 'T_Concrete002_Rough', 'Masks'),
    ('/Game/Art/LevelMats/M_Home_Wood', 'T_Planks021_NormalDX', 'Normal'),
    ('/Game/Art/LevelMats/M_Tower_Concrete', 'T_Plaster007_NormalDX', 'Normal'),
]

LIB = unreal.MaterialEditingLibrary


def tok(v):
    s = str(v)
    for t in ('SAMPLERTYPE_COLOR', 'SAMPLERTYPE_MASKS', 'SAMPLERTYPE_LINEAR_COLOR',
              'SAMPLERTYPE_LINEAR_GRAYSCALE', 'SAMPLERTYPE_NORMAL', 'SAMPLERTYPE_GRAYSCALE',
              'SAMPLERTYPE_ALPHA', 'SAMPLERTYPE_DISTANCE_FIELD_FONT', 'SAMPLERTYPE_Physical',
              'TC_DEFAULT', 'TC_NORMALMAP', 'TC_MASKS', 'TC_GRAYSCALE', 'TC_HDR'):
        if t in s:
            return t
    return s


def derived(srgb, comp):
    if srgb:
        return 'SAMPLERTYPE_COLOR'
    if comp == 'TC_MASKS':
        return 'SAMPLERTYPE_MASKS'
    if comp == 'TC_GRAYSCALE':
        return 'SAMPLERTYPE_LINEAR_GRAYSCALE'
    if comp == 'TC_NORMALMAP':
        return 'SAMPLERTYPE_NORMAL'
    return 'SAMPLERTYPE_LINEAR_COLOR'


unreal.log('[GNLog] ==== node probe begin (READ ONLY) ====')

for mat_path, want_tex, engine_wants in TARGETS:
    mat = unreal.load_asset(mat_path)
    mname = mat_path.split('/')[-1]
    if mat is None or not isinstance(mat, unreal.Material):
        unreal.log('[GNLog] %s -> not a Material' % mname)
        continue
    try:
        exprs = list(LIB.get_material_expressions(mat))
    except Exception as exc:
        unreal.log('[GNLog] %s -> get_material_expressions failed: %s' % (mname, exc))
        continue

    unreal.log('[GNLog] %s : %d expressions' % (mname, len(exprs)))
    samples = []
    for e in exprs:
        tn = type(e).__name__
        if 'TextureSample' in tn:
            samples.append(e)

    unreal.log('[GNLog]   texture-sample nodes: %d' % len(samples))
    for e in samples:
        try:
            t = e.get_editor_property('texture')
        except Exception:
            t = None
        tp = t.get_path_name() if t is not None else '(none)'
        short = tp.split('/')[-1].split('.')[0]

        node_s = None
        for prop in ('sampler_type', 'SamplerType'):
            try:
                node_s = tok(e.get_editor_property(prop))
                break
            except Exception:
                continue

        live_s = live_c = live_d = '?'
        grp = '?'
        if t is not None:
            try:
                live_s = bool(t.get_editor_property('srgb'))
                live_c = tok(t.get_editor_property('compression_settings'))
                grp = str(t.get_editor_property('lod_group'))
                live_d = derived(live_s, live_c)
            except Exception as exc:
                live_s = 'READFAIL %s' % exc

        star = '  <<< THE ONE THE ENGINE NAMED' if short == want_tex else ''
        unreal.log('[GNLog]   %-42s nodeSampler=%-30s' % (type(e).__name__, node_s))
        unreal.log('[GNLog]       texture=%-46s live srgb=%-6s comp=%-14s grp=%s' % (short, live_s, live_c, grp))
        unreal.log('[GNLog]       live derived=%-30s engine wants=%-8s%s' % (live_d, engine_wants, star))

        if short == want_tex and node_s and live_d != '?':
            if node_s != live_d:
                unreal.log('[GNLog]       >>> REAL MISMATCH: node declares %s, texture derives %s' % (node_s, live_d))
                unreal.log('[GNLog]       >>> FIX = set the node SamplerType, not the texture')
            else:
                unreal.log('[GNLog]       >>> node and texture AGREE on %s -> the log line is STALE' % node_s)

unreal.log('[GNLog] ==== node probe end ====')
