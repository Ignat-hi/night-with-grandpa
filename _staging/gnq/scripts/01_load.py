# Loads the map named in gnq\target.txt via LevelEditorSubsystem.load_level and
# reports the map name that is actually current.
#
# WHY LevelEditorSubsystem AND NOT SOMETHING ELSE: Config/DefaultEngine.ini:3 sets
# EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight, so the editor boots the park
# whatever a script believes. That line invalidated a week of floor measurements in
# this project. So every load is followed by an explicit assertion of the map name,
# and the assertion is in the SAME script that loads - a separate check would let a
# silent reload slip between them.

import unreal

with open(r"E:\GNight\_staging\gnq\target.txt", "r", encoding="utf-8") as f:
    target = f.read().strip()

path = "/Game/GrandpaNight/Maps/%s" % target
emit("REQUESTED = %s" % path)

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
try:
    ok = les.load_level(path)
    emit("load_level returned %r" % (ok,))
except Exception as e:
    emit("load_level EXCEPTION: %s" % e)

ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
w = ues.get_editor_world()
if w is None:
    emit("EDITOR WORLD = None")
else:
    actual = w.get_name()
    emit("EDITOR WORLD = %s" % actual)
    emit("MAPNAME_MATCH = %s" % (actual.split("_")[-1].startswith(target) or actual == target))
    emit("ACTOR_COUNT = %d" % len(unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)))