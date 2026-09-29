# -*- coding: utf-8 -*-
"""Probe: does add_spawnable_from_class create a binding IN MEMORY, and does it survive a save?

The cutscene investigation stalled on a contradiction: the authoring script logs
"binding added" and get_bindings on the SAVED asset reports zero. There are only
two possible worlds, and they call for completely different fixes:

  (a) the binding is never created in memory  -> the API call is a no-op
  (b) the binding IS created in memory but the package is never written
      -> a save problem, and save_dirty_packages is the suspect

This probe distinguishes them. It does not modify any project file.
"""
import unreal

OUT = []


def say(m):
    OUT.append(str(m))
    print(str(m))


def ref_of(x):
    if isinstance(x, dict):
        return x.get("refPath")
    if isinstance(x, str) and "refPath" in x:
        i = x.find("'refPath': '")
        j = x.find("'", i + 11)
        return x[i + 11:j]
    return None


def n_bindings(seq_path):
    inst = unreal.get_editor_subsystem(unreal.LevelSequenceEditorSubsystem)
    seq = unreal.load_asset(seq_path)
    seq = seq if isinstance(seq, unreal.LevelSequence) else None
    if seq is None:
        try:
            seq = unreal.load_asset(seq_path)
        except Exception:
            pass
    try:
        b = unreal.MovieSceneSequenceExtensions.get_bindings(seq)
    except Exception as e:
        b = "ERR %s: %s" % (type(e).__name__, e)
    return seq, b


def main():
    P = "/Game/GrandpaNight/Cutscenes/CS_01_Gate"
    say("=" * 70)
    say("BEFORE add")
    seq, b = n_bindings(P)
    say("  sequence object: %s" % (seq if seq is None else seq.get_class().get_name()))
    say("  bindings: %r" % (b,))

    say("")
    say("calling LevelSequenceEditorSubsystem.add_spawnable_from_class")
    inst = unreal.get_editor_subsystem(unreal.LevelSequenceEditorSubsystem)
    handle = None
    try:
        handle = inst.add_spawnable_from_class(seq, unreal.CineCameraActor)
        say("  returned: %r" % (str(handle)[:200],))
    except Exception as e:
        say("  RAISED %s: %s" % (type(e).__name__, str(e)[:200]))

    say("")
    say("AFTER add, still in memory (nothing saved yet)")
    _, b2 = n_bindings(P)
    say("  bindings: %r" % (b2,))
    if isinstance(b2, list):
        say("  COUNT = %d" % len(b2))
        for x in b2:
            try:
                say("    name=%s id=%s" % (
                    unreal.MovieSceneSequenceExtensions.get_binding_name(x),
                    str(unreal.MovieSceneSequenceExtensions.get_id(x))[:60]))
            except Exception as e:
                say("    (name/id raised %s: %s)" % (type(e).__name__, str(e)[:80]))

    say("")
    say("is the package dirty?")
    for meth in ("is_dirty",):
        try:
            say("  AssetTools-ish %s -> %r" % (meth, getattr(unreal.EditorAssetLibrary, meth)(P)))
        except Exception as e:
            say("  %s raised %s: %s" % (meth, type(e).__name__, str(e)[:100]))

    say("")
    say("explicit save_asset (NOT save_dirty_packages)")
    try:
        ok = unreal.EditorAssetLibrary.save_asset(P, only_if_is_dirty=False)
        say("  save_asset -> %r" % (ok,))
    except Exception as e:
        say("  save_asset RAISED %s: %s" % (type(e).__name__, str(e)[:150]))

    say("")
    say("re-load from disk and count again")
    _, b3 = n_bindings(P)
    say("  bindings after save+reload: %r" % (b3,))
    if isinstance(b3, list):
        say("  COUNT = %d" % len(b3))

    say("")
    say("=" * 70)
    say("VERDICT")
    if isinstance(b2, list) and isinstance(b3, list):
        if len(b2) == 0 and len(b3) == 0:
            say("  (a) THE BINDING IS NEVER CREATED IN MEMORY. The API call is a no-op.")
        elif len(b2) > 0 and len(b3) == 0:
            say("  (b) CREATED IN MEMORY, LOST ON SAVE. This is a save/dirty problem.")
        elif len(b3) > 0:
            say("  (c) IT PERSISTS. The earlier zero was something else entirely.")
        else:
            say("  ambiguous: %d in memory, %d on disk" % (len(b2), len(b3)))
    return 0


if __name__ == "__main__":
    main()
