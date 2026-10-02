# Probe: what voice types are ACTUALLY reachable from Python on this build?
# Do not guess the name. A previous attempt assumed unreal.EGNVoiceLineId and died with
# AttributeError, which also aborted the slate tick registration and silently did nothing.
import unreal
unreal.log('[GNLog] === voice symbol probe ===')
hits = [n for n in dir(unreal) if 'Voice' in n or 'VoiceLine' in n]
unreal.log('[GNLog] dir(unreal) matching Voice: %s' % hits)
for n in hits:
    obj = getattr(unreal, n)
    try:
        members = [m for m in dir(obj) if not m.startswith('_')]
        unreal.log('[GNLog]   %-34s %s' % (n, members[:14]))
    except Exception as exc:
        unreal.log('[GNLog]   %-34s <%s>' % (n, exc))
# also the project's own enum, spelled without the E
for alt in ('GNVoiceLineId', 'EGNVoiceLineId'):
    unreal.log('[GNLog] hasattr(unreal, %-18s) = %s' % (alt, hasattr(unreal, alt)))
unreal.log('[GNLog] === probe done ===')