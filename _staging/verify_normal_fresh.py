# Count expressions in a FRESH process. This is the only question that matters:
# did the two new nodes persist, or did set_editor_property('desc') silently do nothing?
import unreal
LIB = unreal.MaterialEditingLibrary
for pkg in ['/Game/Art/LevelMats/M_Home_Walls', '/Game/Art/LevelMats/M_Home_Ceiling']:
    mat = unreal.load_asset(pkg)
    n = pkg.split('/')[-1]
    if mat is None:
        unreal.log('[GNLog] FRESH %s not found' % n); continue
    exprs = LIB.get_material_expressions(mat)
    counts = {}
    for e in exprs:
        k = type(e).__name__
        counts[k] = counts.get(k, 0) + 1
    unreal.log('[GNLog] FRESH %-16s total_expressions=%d' % (n, len(exprs)))
    for k in sorted(counts):
        unreal.log('[GNLog]        %-52s %d' % (k, counts[k]))
    # is a Multiply now feeding MP_NORMAL that did not before? print each expression's
    # editor comment/desc so a persisted label is visible rather than assumed
    labelled = []
    for e in exprs:
        for prop in ('desc', 'material_expression_editor_x'):
            try:
                v = str(e.get_editor_property(prop))
                if 'GN_NORMAL' in v:
                    labelled.append('%s.%s=%s' % (type(e).__name__, prop, v))
            except Exception:
                pass
    unreal.log('[GNLog]        labelled_nodes=%d %s' % (len(labelled), labelled))
unreal.log('[GNLog] FRESH DONE')