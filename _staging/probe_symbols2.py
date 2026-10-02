# Probe the two APIs this capture depends on, by name, on THIS build.
# Both a stale class name and a stale METHOD name have already cost a run today:
#   unreal.EGNVoiceLineId   -> actually unreal.GNVoiceLineId
#   ...keep_python_script_alive -> wrong method name on the right class
# So: do not trust the recipe, read the symbols.
import unreal
unreal.log('[GNLog] === keep-alive symbols ===')
for cn in ('EditorPythonScripting', 'EditorPythonScriptingLibrary'):
    obj = getattr(unreal, cn, None)
    if obj is None:
        unreal.log('[GNLog]  %-28s ABSENT' % cn)
        continue
    members = [m for m in dir(obj) if not m.startswith('_')]
    unreal.log('[GNLog]  %-28s PRESENT' % cn)
    for m in members:
        unreal.log('[GNLog]      %s' % m)
unreal.log('[GNLog] === AutomationLibrary shot symbols ===')
al = getattr(unreal, 'AutomationLibrary', None)
if al:
    for m in [x for x in dir(al) if not x.startswith('_')]:
        unreal.log('[GNLog]      %s' % m)
unreal.log('[GNLog] === GNVoiceSubsystem methods ===')
try:
    for m in [x for x in dir(unreal.GNVoiceSubsystem) if not x.startswith('_')]:
        unreal.log('[GNLog]      %s' % m)
except Exception as exc:
    unreal.log('[GNLog]  %s' % exc)
unreal.log('[GNLog] === symbol probe done ===')