# -*- coding: utf-8 -*-
"""Probe 2: which spawnable-binding API actually produces a NON-EMPTY binding.

Probe 1 settled the key question by accident. LevelSequenceEditorSubsystem
.add_spawnable_from_class returns

    <Struct 'MovieSceneBindingProxy' (0x...) {binding_id: {}, sequence: None}>

binding_id EMPTY and sequence None. It does not raise, so every caller in this
project has been reading a null proxy as success. That is why the saved assets
have zero bindings and why the .uasset bytes never changed.

This probe tries every reachable route and prints len() of the binding array and
the binding_id each time, so the winner is the one that actually produces a
binding with a non-zero id.

Note for anyone reading probe 1: get_bindings returns a TArray WRAPPER, not a
python list, so `isinstance(x, list)` is False and a len() guard is needed. That
is why probe 1 printed no counts.
"""
import unreal

P = "/Game/GrandpaNight/Cutscenes/CS_01_Gate"
EXT = unreal.MovieSceneSequenceExtensions


def show(tag):
    try:
        b = EXT.get_bindings(unreal.load_asset(P))
        n = len(b)
    except Exception as e:
        return "%s -> ERR %s: %s" % (tag, type(e).__name__, str(e)[:90])
    ids = []
    for x in b:
        try:
            bid = EXT.get_id(x)
            ids.append(str(EXT.get_binding_name(x)) + "=" + str(bid)[:28])
        except Exception:
            ids.append("?")
    return "%s -> COUNT %d  [%s]" % (tag, n, ", ".join(ids))


def main():
    print("=" * 74)
    print("baseline")
    print("  " + show("as found"))

    seq = unreal.load_asset(P)
    print("")
    print("route A: LevelSequenceEditorSubsystem.add_spawnable_from_class")
    try:
        h = unreal.get_editor_subsystem(
            unreal.LevelSequenceEditorSubsystem).add_spawnable_from_class(
                seq, unreal.CineCameraActor)
        print("  returned %r" % (str(h)[:150],))
    except Exception as e:
        print("  RAISED %s: %s" % (type(e).__name__, str(e)[:150]))
    print("  " + show("after A"))

    print("")
    print("route B: MovieSceneSequenceExtensions.add_spawnable_from_class (deprecated)")
    try:
        h2 = EXT.add_spawnable_from_class(seq, unreal.CineCameraActor)
        print("  returned %r" % (str(h2)[:150],))
    except Exception as e:
        print("  RAISED %s: %s" % (type(e).__name__, str(e)[:150]))
    print("  " + show("after B"))

    print("")
    print("route C: sequencer_tools equivalent - MovieScene.add_spawnable? probing names")
    for nm in ("add_spawnable", "add_possable", "add_binding", "add_actor"):
        print("  seq.%s -> %s" % (nm, hasattr(seq, nm)))

    print("")
    print("=" * 74)
    print("which route did the work?  A COUNT above 0 means a binding exists in memory.")
    return 0


if __name__ == "__main__":
    main()
