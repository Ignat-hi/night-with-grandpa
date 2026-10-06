import unreal
a = None
for act in unreal.EditorLevelLibrary.get_all_level_actors():
    if act.get_class().get_name() == 'PostProcessVolume':
        a = act
        break
if a is None:
    unreal.log('[GNLog] no PostProcessVolume found')
else:
    st = a.get_editor_property('settings')
    unreal.log('[GNLog] settings type: %s' % type(st).__name__)
    names = [n for n in dir(st) if not n.startswith('__')]
    want = [n for n in names if any(k in n.lower() for k in
            ('exposure', 'vignette', 'contrast', 'saturation', 'temp', 'override', 'bloom', 'gamma'))]
    unreal.log('[GNLog] relevant members (%d):' % len(want))
    for n in sorted(want):
        unreal.log('[GNLog]   %s' % n)
    for probe in ('exposure_compensation', 'vignette_intensity', 'color_contrast',
                  'color_saturation', 'white_temp', 'bOverride_ExposureCompensation',
                  'override_exposure_compensation'):
        try:
            v = st.get_editor_property(probe)
            unreal.log('[GNLog] READ %s = %r' % (probe, v))
        except Exception as exc:
            unreal.log('[GNLog] MISS %s' % probe)
unreal.log('[GNLog] ==== pp probe done ====')
