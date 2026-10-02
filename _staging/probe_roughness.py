# What actually feeds MP_NORMAL and MP_ROUGHNESS in the Home wall materials?
# The visual defect is a blotchy wet-looking SPECULAR sheen. That is a roughness problem, not a
# normal problem - which the -1.4% normal-attenuation result already indicated.
import unreal
LIB = unreal.MaterialEditingLibrary

for pkg in ['/Game/Art/LevelMats/M_Home_Walls', '/Game/Art/LevelMats/M_Home_Ceiling']:
    mat = unreal.load_asset(pkg)
    n = pkg.split('/')[-1]
    unreal.log('[GNLog] ===== %s =====' % n)
    exprs = LIB.get_material_expressions(mat)

    # every constant / scalar, with its value, so the levels are visible not guessed
    unreal.log('[GNLog]   CONSTANTS AND SCALARS')
    for e in exprs:
        t = type(e).__name__
        if 'Constant' in t or 'ScalarParameter' in t:
            vals = []
            for p in ('r', 'g', 'b', 'default_value'):
                try:
                    v = e.get_editor_property(p)
                    vals.append('%s=%.4f' % (p, v))
                except Exception:
                    pass
            nm = ''
            try:
                nm = e.get_editor_property('parameter_name')
            except Exception:
                pass
            unreal.log('[GNLog]     %-44s %s  %s' % (t, nm, ' '.join(vals)))

    # what does each named property actually receive?
    unreal.log('[GNLog]   PIN FEEDS')
    for prop, label in ((unreal.MaterialProperty.MP_NORMAL, 'MP_NORMAL'),
                        (unreal.MaterialProperty.MP_ROUGHNESS, 'MP_ROUGHNESS'),
                        (unreal.MaterialProperty.MP_BASE_COLOR, 'MP_BASE_COLOR'),
                        (unreal.MaterialProperty.MP_METALLIC, 'MP_METALLIC')):
        try:
            srcs = LIB.get_material_property_input_node(prop, mat)
            names = []
            for s in (srcs or []):
                if s is None:
                    continue
                try:
                    nm = ''
                    try:
                        nm = s.get_editor_property('parameter_name')
                    except Exception:
                        pass
                    names.append(type(s).__name__ + ('[%s]' % nm if nm else ''))
                except Exception:
                    names.append('?')
            unreal.log('[GNLog]     %-14s <- %s' % (label, names if names else 'NOTHING'))
        except Exception as exc:
            unreal.log('[GNLog]     %-14s <- error %s' % (label, exc))

    # material-level scalars that shape specular
    for p in ('specular', 'specular_color', 'roughness'):
        try:
            v = mat.get_editor_property(p)
            if hasattr(v, 'r'):
                v = '(%0.3f,%0.3f,%0.3f,%0.3f)' % (v.r, v.g, v.b, v.a)
            unreal.log('[GNLog]   MATPROP %-16s = %s' % (p, v))
        except Exception:
            pass

unreal.log('[GNLog] PROBE DONE')