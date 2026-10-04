"""Probe what UMovieScene and UMovieSceneCameraCutSection actually expose to PYTHON in 5.8.

Written because `scene.get_tracks()` raised AttributeError on this build, and the honest
response to a missing accessor is to enumerate the surface and pick a real one -- not to
retry a name that already failed, and not to fall back to a byte scan of the .uasset
(which finds the STRING "MovieSceneCameraCutTrack" in the package name table whether or
not the object exists, and that is how this project previously believed it had cut tracks).

It prints the callable surface of both classes so the next run reads the answer off this
file instead of spending an editor launch to find out again.
"""

import unreal

seq = unreal.load_asset("/Game/GrandpaNight/Cutscenes/CS_01_Gate")
print("")
print("=== PROBE CS_01_Gate ===")
print("sequence class: %s" % seq.get_class().get_name())
scene = seq.get_movie_scene()
print("scene class: %s" % scene.get_class().get_name())

want = ("track", "section", "master", "playback")
names = sorted(n for n in dir(scene) if not n.startswith("_"))
print("")
print("--- MovieScene members matching %s ---" % (want,))
for n in names:
    if any(w in n.lower() for w in want):
        print("   %s" % n)

print("")
print("--- properties readable off MovieScene ---")
for p in ("tracks", "master_tracks", "playback_range", "display_rate", "evaluation_field",
          "bPlaybackRangeLocked"):
    try:
        v = scene.get_editor_property(p)
        print("   %-22s OK  type=%s  len=%s" % (p, type(v).__name__,
                                               (len(v) if hasattr(v, "__len__") else "-")))
    except Exception as exc:
        print("   %-22s ERR %s: %s" % (p, type(exc).__name__, str(exc)[:90]))

print("")
print("--- does the sequence itself expose tracks? ---")
for n in sorted(x for x in dir(seq) if not x.startswith("_")):
    if any(w in n.lower() for w in want):
        print("   seq.%s" % n)

print("")
print("--- CameraCutSection surface, via a track we can reach ---")
found = None
for getter in ("get_tracks", "tracks"):
    v = getattr(seq, getter, None)
    if v is None:
        continue
    try:
        items = list(v() if callable(v) else v)
        print("   seq.%s -> %d item(s)" % (getter, len(items)))
        found = items
        break
    except Exception as exc:
        print("   seq.%s raised %s: %s" % (getter, type(exc).__name__, str(exc)[:90]))
if not found:
    for prop in ("tracks", "movie_scene_tracks"):
        try:
            v = seq.get_editor_property(prop)
            found = list(v)
            print("   seq.get_editor_property(%r) -> %d item(s)" % (prop, len(found)))
            break
        except Exception as exc:
            print("   seq.get_editor_property(%r) ERR %s" % (prop, str(exc)[:70]))
if found:
    for t in found:
        print("   track: %s sections=%d" % (t.get_class().get_name(),
                                            len(list(t.get_all_sections()))))
        if isinstance(t, unreal.MovieSceneCameraCutTrack):
            for s in t.get_all_sections():
                members = sorted(x for x in dir(s) if not x.startswith("_"))
                print("      section %s" % s.get_class().get_name())
                print("      camera-ish members: %s"
                      % [m for m in members if "camera" in m.lower() or "binding" in m.lower()])
                try:
                    bid = s.get_editor_property("camera_binding_id")
                    print("      camera_binding_id = %r" % (bid,))
                    print("      export_text       = %s" % bid.export_text())
                    for m in ("guid", "binding_id", "sequence_id", "resolve_order"):
                        try:
                            inner = bid.get_editor_property(m)
                            print("      inner.%-12s = %r  to_string=%s"
                                  % (m, inner,
                                     (inner.to_string() if hasattr(inner, "to_string") else "-")))
                        except Exception as exc:
                            print("      inner.%-12s ERR %s" % (m, str(exc)[:70]))
                except Exception as exc:
                    print("      camera_binding_id ERR %s: %s" % (type(exc).__name__, str(exc)[:90]))
print("")
print("=== PROBE DONE ===")
