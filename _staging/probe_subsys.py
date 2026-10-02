# One symbol. Enumerate instead of guessing.
import unreal
unreal.log('[GNLog] === A. anything in dir(unreal) matching Subsystem ===')
hits = [n for n in dir(unreal) if 'subsystem' in n.lower()]
unreal.log('[GNLog]   %s' % hits)

unreal.log('[GNLog] === B. GNVoiceSubsystem reflected identity ===')
c = unreal.GNVoiceSubsystem.static_class()
unreal.log('[GNLog]   get_name        = %s' % c.get_name())
for a in ('script_name', 'script_name_python', 'class_default_object'):
    try:
        o = getattr(c, a)
        o = o() if callable(o) else o
        unreal.log('[GNLog]   %-15s = %s' % (a, o))
    except Exception as exc:
        unreal.log('[GNLog]   %-15s ! %s' % (a, str(exc)[:70]))

unreal.log('[GNLog] === C. every callable on the GameInstance CLASS (not an instance) ===')
try:
    gi_cls = unreal.GameInstance.static_class()
    names = [n for n in dir(gi_cls) if not n.startswith('_')]
    unreal.log('[GNLog]   count=%d' % len(names))
    for n in names:
        unreal.log('[GNLog]     %s' % n)
except Exception as exc:
    unreal.log('[GNLog]   %s' % exc)

unreal.log('[GNLog] === D. does GameplayStatics offer a subsystem route? ===')
for n in [x for x in dir(unreal.GameplayStatics) if 'ubsystem' in x.lower() or 'ame_instance' in x.lower()]:
    unreal.log('[GNLog]   GameplayStatics.%s' % n)

unreal.log('[GNLog] === E. get_engine_subsystem signature exists? ===')
unreal.log('[GNLog]   hasattr(unreal,"get_engine_subsystem") = %s' % hasattr(unreal, 'get_engine_subsystem'))
unreal.log('[GNLog] === probe done ===')