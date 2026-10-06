import io
p = r"E:\GNight\_staging\park_census.py"
s = io.open(p, encoding="utf-8").read()
old_start = s.index("# ---- confirm which map we are actually on, two independent ways --------------")
old_end   = s.index('say("map confirm: get_current_level_name=%r  editor_world=%r" % (c1, c2))')
new = '''# ---- confirm which map we are actually on, two independent ways --------------
# MEASURED, not guessed. The first version called
#   unreal.GameplayStatics.get_current_level_name()
# with no arguments and died with:
#   TypeError: get_current_level_name() required argument 'world_context_object'
#              (pos 1) not found
# In 5.8 this needs a world. So the world is fetched first, and EVERY attempt is
# reported by name - a silent fallback here is exactly how a census ends up
# confidently reporting the wrong map.
c1 = "<no level name>"
c2 = "<no editor world>"
subs = {
    "EditorActorSubsystem": eas,
    "LevelEditorSubsystem": unreal.get_editor_subsystem(unreal.LevelEditorSubsystem),
    "UnrealEditorSubsystem": None,
}
try:
    subs["UnrealEditorSubsystem"] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
except Exception as exc:
    say("UnrealEditorSubsystem unavailable: %s" % (exc,))
say("subsystems present: " + ", ".join(sorted(k for k, v in subs.items() if v is not None)))

ed_world = None
if subs["UnrealEditorSubsystem"] is not None:
    try:
        ed_world = subs["UnrealEditorSubsystem"].get_editor_world()
    except Exception as exc:
        say("get_editor_world() raised: %s" % (exc,))
if ed_world is not None:
    c2 = ed_world.get_name()
    try:
        c1 = unreal.GameplayStatics.get_current_level_name(ed_world)
    except Exception as exc:
        say("get_current_level_name(world) raised: %s" % (exc,))
else:
    say("NO EDITOR WORLD - cannot confirm the map; counts below are UNVERIFIED")

'''
s = s[:old_start] + new + s[old_end:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("patched: world is fetched first, every fallback reported by name")