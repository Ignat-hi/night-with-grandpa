"""Which API actually REMOVES an object binding on this build? Enumerate, do not guess.

⛔ WHY THIS PROBE EXISTS. _purge_camera_bindings() called
`MovieSceneSequenceExtensions.remove_binding(binding, seq)` and got

    AttributeError: type object 'MovieSceneSequenceExtensions' has no attribute
    'remove_binding'

on all three assets. The run correctly WARNed rather than passing -- the honesty gate did
its job -- but the assets still grew from 2 camera bindings to 3, because the purge could
not remove and the create still ran.

So the removal route has to be FOUND, not guessed a second time. This enumerates, on the
real classes:
  * every public member of MovieSceneSequenceExtensions
  * every public member of the MovieSceneBindingProxy a binding actually returns
  * LevelSequence members matching remove/binding
  * LevelSequenceEditorSubsystem members matching remove/binding
and prints them, so the next edit reads its answer from this file instead of spending an
editor launch to rediscover that a name does not exist. A third guess would be a third
editor launch and a fourth orphaned camera.
"""

import unreal

seq = unreal.load_asset("/Game/GrandpaNight/Cutscenes/CS_01_Gate")
ext = unreal.MovieSceneSequenceExtensions

print("")
print("=== BINDING REMOVAL PROBE ===")

print("")
print("--- MovieSceneSequenceExtensions: every member ---")
for n in sorted(x for x in dir(ext) if not x.startswith("_")):
    print("   ext.%s" % n)

bindings = list(ext.get_bindings(seq))
print("")
print("--- binding proxy: type and every member (first binding) ---")
if bindings:
    b = bindings[0]
    # NOT b.get_class(): MovieSceneBindingProxy has no get_class on this build
    # (AttributeError, measured). type() is the honest answer and costs nothing.
    print("   proxy type: %s" % type(b))
    for n in sorted(x for x in dir(b) if not x.startswith("_")):
        print("   proxy.%s" % n)
else:
    print("   (no bindings)")

print("")
print("--- LevelSequence members matching remove|binding ---")
for n in sorted(x for x in dir(seq) if not x.startswith("_")):
    if "remov" in n.lower() or "binding" in n.lower():
        print("   seq.%s" % n)

print("")
print("--- LevelSequenceEditorSubsystem members matching remove|binding ---")
try:
    sub = unreal.get_editor_subsystem(unreal.LevelSequenceEditorSubsystem)
    for n in sorted(x for x in dir(sub) if not x.startswith("_")):
        if "remov" in n.lower() or "binding" in n.lower():
            print("   sub.%s" % n)
except Exception as exc:
    print("   ERR %s: %s" % (type(exc).__name__, str(exc)[:120]))

print("")
print("--- LevelSequenceEditorBlueprintLibrary, same filter ---")
try:
    for n in sorted(x for x in dir(unreal.LevelSequenceEditorBlueprintLibrary)
                    if not x.startswith("_")):
        if "remov" in n.lower() or "binding" in n.lower():
            print("   lib.%s" % n)
except Exception as exc:
    print("   ERR %s: %s" % (type(exc).__name__, str(exc)[:120]))

print("")
print("--- what a MovieSceneSpawnTrack offers (to identify a camera binding) ---")
if bindings:
    for t in list(bindings[0].get_tracks()):
        print("   track %s" % t.get_class().get_name())
        for n in sorted(x for x in dir(t) if not x.startswith("_")):
            if any(w in n.lower() for w in ("spawn", "object", "template", "key", "value")):
                print("      %s" % n)

print("")
print("=== PROBE DONE ===")
