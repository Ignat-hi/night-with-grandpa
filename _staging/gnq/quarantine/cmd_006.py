import unreal

emit("PROBE tick_handle=%r" % (getattr(unreal, "_GNQ_TICK_HANDLE", None),))

try:
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    ew = ues.get_editor_world()
    gw = ues.get_game_world()
    emit("editor_world=%r" % (ew.get_name() if ew else None,))
    emit("game_world=%r" % (gw.get_name() if gw else None,))
except Exception as ex:
    emit("worlds EXC %r" % (ex,))

try:
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    acts = eas.get_all_level_actors()
    emit("actor_count=%d" % len(acts))
except Exception as ex:
    emit("actors EXC %r" % (ex,))

emit("PROBE DONE")
