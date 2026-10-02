import unreal
LIB = unreal.MaterialEditingLibrary
for pkg in ('/Game/Art/LevelMats/M_Home_Walls', '/Game/Art/LevelMats/M_Home_Ceiling'):
    mat = unreal.load_asset(pkg)
    if mat is None:
        unreal.log('[GNLog] %s -> missing' % pkg); continue
    exprs = list(LIB.get_material_expressions(mat))
    unreal.log('[GNLog] ==== %s : %d expressions ====' % (pkg.split('/')[-1], len(exprs)))
    for e in exprs:
        tn = type(e).__name__
        extra = ''
        try:
            t = e.get_editor_property('texture')
            if t is not None:
                extra = ' texture=%s' % t.get_name()
        except Exception:
            pass
        if 'Multiply' in tn or 'Constant' in tn or 'ScalarParameter' in tn or 'Normal' in tn or 'TextureSample' in tn:
            vals = ''
            if 'Multiply' in tn or 'Constant' in tn:
                for p in ('a', 'b', 'r'):
                    try:
                        v = e.get_editor_property(p)
                        if not hasattr(v, 'r'):
                            vals += ' %s=%s' % (p, v)
                    except Exception:
                        pass
            unreal.log('[GNLog]   %-44s%s%s' % (tn, extra, vals))
    # what feeds the Normal pin?
    try:
        for pin in ('normal', 'world_normal'):
            for e in exprs:
                try:
                    conn = LIB.get_material_expression_input_names(e)
                    if pin in conn:
                        unreal.log('[GNLog]   node %-40s HAS PIN %s' % (type(e).__name__, pin))
                except Exception:
                    pass
    except Exception:
        pass
unreal.log('[GNLog] ==== graph dump done ====')
