"""Same process, same asset, FOUR ways of asking "what tracks does this sequence have".

⛔ THE CONTRADICTION THIS RESOLVES. Two measurements of the identical .uasset, minutes
apart, in the identical binary (UnrealEditor-Cmd.exe, -nullrhi), disagree:

    Python   seq.get_tracks()          -> MovieSceneEventTrack(1), MovieSceneCameraCutTrack(1)
    C++      Scene->GetTracks()        -> MovieSceneEventTrack(1)                      [tracks=1]

and the C++ one is what the acceptance test CameraCutsAreBound asserts on, so the test is
RED while a fresh-process Python read-back says the cut is on disk and bound.

One of the two is not reading the list the author wrote. This prints all four accessors
side by side so the disagreement is attributed to a specific function rather than left as
"the test is wrong" or "the read-back is wrong":

    1  seq.get_tracks()                                     hoisted ScriptMethod
    2  MovieSceneSequenceExtensions.get_tracks(seq)         the same, called explicitly
    3  seq.find_tracks_by_type(MovieSceneCameraCutTrack)    a TYPE query, root or not
    4  MovieSceneSequenceExtensions.find_tracks_by_type(seq, MovieSceneCameraCutTrack)

If (1) and (2) agree and (3)/(4) disagree, then GetTracks and find_tracks_by_type walk
different lists and only one of them is the test's list. If all four agree, the C++ side is
loading a different object and the next question is which.

Also prints the object identity and the package's file timestamp so "different asset" is
ruled out by evidence rather than assumed away.
"""

import os
import time
import unreal

PATH = "/Game/GrandpaNight/Cutscenes/CS_01_Gate"
DISK = "E:/GNight/Content/GrandpaNight/Cutscenes/CS_01_Gate.uasset"


def datetime_str(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))


seq = unreal.load_asset(PATH)
scene = seq.get_movie_scene()
print("")
print("=== TRACK-ACCESSOR COMPARISON: %s ===" % PATH)
print("  disk file   : %s" % DISK)
print("  disk mtime  : %s" % datetime_str(os.path.getmtime(DISK)))
print("  seq         : %s  name=%s" % (seq, seq.get_name()))
print("  scene       : %s" % scene)
print("  get_movie_scene() is scene: %s" % (seq.get_movie_scene() == scene))


def names(tracks):
    out = []
    for t in tracks:
        if t is None:
            out.append("<null>")
            continue
        try:
            out.append("%s(%d)" % (t.get_class().get_name(), len(list(t.get_sections()))))
        except Exception:
            try:
                out.append("%s(?" % t.get_class().get_name())
            except Exception:
                out.append("<unreadable>")
    return out


def show(label, fn):
    try:
        v = list(fn())
    except Exception as exc:
        print("  %-58s RAISED %s: %s" % (label, type(exc).__name__, str(exc)[:110]))
        return None
    print("  %-58s n=%d  %s" % (label, len(v), names(v)))
    return v


show("1 seq.get_tracks()", lambda: seq.get_tracks())
show("2 ext.get_tracks(seq)", lambda: unreal.MovieSceneSequenceExtensions.get_tracks(seq))
show("3 seq.find_tracks_by_type(CameraCutTrack)",
     lambda: seq.find_tracks_by_type(unreal.MovieSceneCameraCutTrack))
show("4 ext.find_tracks_by_type(seq, CameraCutTrack)",
     lambda: unreal.MovieSceneSequenceExtensions.find_tracks_by_type(
         seq, unreal.MovieSceneCameraCutTrack))
show("5 seq.find_tracks_by_exact_type(CameraCutTrack)",
     lambda: seq.find_tracks_by_exact_type(unreal.MovieSceneCameraCutTrack))
show("6 seq.find_tracks_by_type(EventTrack)",
     lambda: seq.find_tracks_by_type(unreal.MovieSceneEventTrack))

# Does the scene object expose the root list under any python name at all?
print("")
print("  --- every MovieScene member that is not dunder ---")
print("   %s" % ", ".join(sorted(x for x in dir(scene) if not x.startswith("_")))[:600])

# Root folders: a cut track added through some routes can land on a root folder rather
# than the scene's own root list, which would make GetTracks() miss it.
print("")
print("  --- root folders and their tracks ---")
try:
    folders = list(unreal.MovieSceneSequenceExtensions.get_root_folders_in_sequence(seq))
    print("   root_folders=%d" % len(folders))
    for i, f in enumerate(folders):
        try:
            print("   folder[%d] name=%s tracks=%s" % (i, f.get_name(), names(f.get_tracks())))
        except Exception as exc:
            print("   folder[%d] ERR %s" % (i, str(exc)[:90]))
except Exception as exc:
    print("   ERR %s: %s" % (type(exc).__name__, str(exc)[:120]))

print("")
print("=== COMPARISON DONE ===")
