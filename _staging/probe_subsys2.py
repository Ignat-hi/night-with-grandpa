# Enumerate AND TRY. The previous probe only listed names, which cost a second launch to learn
# nothing more. This one attempts every plausible accessor and reports which one returns a
# GNVoiceSubsystem instance.
import unreal
unreal.log('[GNLog] === World members that could reach a subsystem ===')
wm = [n for n in dir(unreal.World) if 'ubsystem' in n.lower() or 'ame_instance' in n.lower()]
unreal.log('[GNLog]   %s' % wm)

unreal.log('[GNLog] === GameInstanceSubsystem members ===')
unreal.log('[GNLog]   %s' % [n for n in dir(unreal.GameInstanceSubsystem) if not n.startswith('_')])

# We need a world. Editor world is not enough - the subsystem lives on the PIE GameInstance -
# but enumerate on the editor world anyway so the TRY list is exercised in every run.
cands_world = ['get_game_instance', 'owning_game_instance', 'game_instance']

def try_all(w, tag):
    got = {}
    # route 1: world.get_subsystem
    for m in ('get_subsystem', 'get_subsystem_checked'):
        fn = getattr(w, m, None)
        if fn is None:
            continue
        try:
            s = fn(unreal.GNVoiceSubsystem)
            unreal.log('[GNLog] %s World.%s(GNVoiceSubsystem) -> %s' % (tag, m, s))
            got[m] = s
        except Exception as exc:
            unreal.log('[GNLog] %s World.%s ! %s' % (tag, m, str(exc)[:90]))
    # route 2: GameInstanceSubsystem collections
    for m in ('get_subsystem', 'get_subsystem_checked'):
        fn = getattr(unreal.GameInstanceSubsystem, m, None)
        if fn is None:
            continue
        try:
            s = fn(w, unreal.GNVoiceSubsystem)
            unreal.log('[GNLog] %s GameInstanceSubsystem.%s(world, cls) -> %s' % (tag, m, s))
            got['gi_cls.' + m] = s
        except Exception as exc:
            unreal.log('[GNLog] %s GameInstanceSubsystem.%s ! %s' % (tag, m, str(exc)[:90]))
    return got

unreal.log('[GNLog] === TRY on the EDITOR world ===')
ew = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
try:
    w = ew.get_editor_world()
    unreal.log('[GNLog]   editor world = %s' % w)
    for m in cands_world:
        try_all(w, 'EW')
except Exception as exc:
    unreal.log('[GNLog]   editor world: %s' % exc)

unreal.log('[GNLog] === TRY via GameplayStatics on the editor world ===')
try:
    w2 = unreal.GameplayStatics.get_game_instance(ew.get_editor_world())
    unreal.log('[GNLog]   gi = %s' % w2)
    if w2 is not None:
        for m in cands_world:
            fn = getattr(w2, m, None)
            if fn is not None:
                try:
                    unreal.log('[GNLog]   gi.%s() = %s' % (m, fn()))
                except Exception as exc:
                    unreal.log('[GNLog]   gi.%s ! %s' % (m, str(exc)[:70]))
except Exception as exc:
    unreal.log('[GNLog]   %s' % exc)
unreal.log('[GNLog] === probe done ===')