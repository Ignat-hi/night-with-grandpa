"""FRESH-PROCESS read-back of the three cutscenes: did the camera cuts LAND ON DISK?

Run in an editor process that did not author them, so the answer cannot be the author's
own report.

⛔ TWO ACCESSORS THIS FILE HAD TO DISCOVER, both measured, because guessing wrong is the
default failure in 5.8 Python:

  * `UMovieScene.get_tracks()` does NOT exist and `scene.get_editor_property("tracks")`
    returns "Property 'Tracks' ... is protected". The tracks hang off the SEQUENCE:
    `LevelSequence.get_tracks()`, `find_tracks_by_type()`, `find_tracks_by_exact_type()`.
    MEASURED on this build -- see probe_movscene_surface.py.
  * `MovieSceneEventTrack.get_all_sections()` does NOT exist either (AttributeError), even
    though the C++ side calls GetAllSections() freely. The Python name is probed by ladder
    below and whichever one answers is printed, so this file never silently counts zero
    sections and calls it a cutscene with no cuts.

⛔ AND THE TRAP THIS FILE EXISTS TO AVOID: a byte scan of the .uasset finds the STRINGS
"MovieSceneCameraCutTrack" and "CameraCutSection" whether or not the objects were ever
written, because a package's NAME TABLE retains every name ever referenced. That is what
produced this project's previous `bindings=1` reading. Nothing here reads bytes or greps
names: it enumerates LOADED track objects and Cast()s them.

It mirrors the C++ test's counters so the numbers are directly comparable:
    cut_tracks   ==  Scene tracks IsA<UMovieSceneCameraCutTrack>
    counted_cuts ==  AGNCutsceneEndpoint::CountCameraCutSections  (sum of sections)
    bound        ==  AGNCutsceneEndpoint::CountBoundCameraCuts    (GetCameraBindingID().IsValid())
and additionally resolves each cut's GUID against the sequence's real binding list, because
a non-zero GUID that matches NO binding is still a cut to nothing and a per-section validity
check alone would wave it through.
"""

import json
import unreal

ASSETS = ["CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"]
DEST = "/Game/GrandpaNight/Cutscenes"
OUT = "E:/GNight/_staging/build/camcut_readback.json"

SECTION_GETTERS = ("get_all_sections", "get_sections", "get_children")


def sections_of(track):
    """(sections, accessor_used). Probes, because only one name exists per build."""
    for name in SECTION_GETTERS:
        fn = getattr(track, name, None)
        if fn is None:
            continue
        try:
            return list(fn()), name
        except Exception:
            continue
    return None, None


def guid_of(bid):
    """The GUID a FMovieSceneObjectBindingID carries, or None.

    Mirrors _binding_id_guid() in author_cutscenes.py, including its refusal to treat an
    UNREADABLE struct as valid: "unreadable" and "all zero" both mean NOT BOUND, and
    collapsing either into a pass is the original defect.
    """
    if bid is None:
        return None
    for prop in ("guid", "binding_id", "sequence_id"):
        try:
            inner = bid.get_editor_property(prop)
        except Exception:
            continue
        if inner is None:
            continue
        ts = getattr(inner, "to_string", None)
        if callable(ts):
            try:
                v = str(ts())
                if v:
                    return v.replace("-", "").upper()
            except Exception:
                pass
        try:
            v = str(inner.export_text())
            if v and v not in ("()", "None"):
                return v.replace("-", "").replace("(", "").replace(")", "").upper()
        except Exception:
            continue
    return None


def main():
    out = {"method": "loaded track objects; no byte scan, no name-table search",
           "assets": {}}

    for name in ASSETS:
        path = "%s/%s" % (DEST, name)
        seq = unreal.load_asset(path)
        rec = {"path": path, "loaded": seq is not None}
        if seq is None:
            out["assets"][name] = rec
            continue

        try:
            tracks = list(seq.get_tracks())
            rec["tracks_total"] = len(tracks)
        except Exception as exc:
            rec["tracks_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:140])
            tracks = []

        listed, cuts, accessor_used = [], [], None
        cut_tracks = event_tracks = counted = bound = xform_tracks = 0
        for t in tracks:
            if t is None:
                listed.append("<null>")
                continue
            cls = t.get_class().get_name()
            secs, used = sections_of(t)
            if used and accessor_used is None:
                accessor_used = used
            n = len(secs) if secs is not None else -1
            listed.append("%s(%d)" % (cls, n))

            if isinstance(t, unreal.MovieSceneCameraCutTrack):
                cut_tracks += 1
                if secs is None:
                    cuts.append({"guid": None, "error": "no section accessor answered"})
                    continue
                counted += len(secs)
                for s in secs:
                    entry = {}
                    try:
                        bid = s.get_editor_property("camera_binding_id")
                    except Exception as exc:
                        entry.update({"guid": None,
                                      "error": "%s: %s" % (type(exc).__name__, str(exc)[:120])})
                        cuts.append(entry)
                        continue
                    g = guid_of(bid)
                    entry["guid"] = g
                    entry["valid"] = bool(g) and set(g) != {"0"}
                    try:
                        entry["text"] = str(bid.export_text())[:140]
                    except Exception:
                        entry["text"] = None
                    if entry["valid"]:
                        bound += 1
                    cuts.append(entry)
            elif isinstance(t, unreal.MovieSceneEventTrack):
                event_tracks += 1
            elif isinstance(t, unreal.MovieScene3DTransformTrack):
                xform_tracks += 1

        rec["tracks"] = listed
        rec["section_accessor"] = accessor_used
        rec["cut_tracks"] = cut_tracks
        rec["event_tracks"] = event_tracks
        rec["xform_tracks"] = xform_tracks
        rec["counted_cuts"] = counted
        rec["bound_cuts"] = bound
        rec["cuts"] = cuts

        # Does each cut's GUID resolve to a binding that ACTUALLY EXISTS?
        try:
            guids = []
            for b in unreal.MovieSceneSequenceExtensions.get_bindings(seq):
                try:
                    guids.append(str(b.get_id()).replace("-", "").upper())
                except Exception:
                    guids.append("<unreadable>")
            rec["binding_count"] = len(guids)
            rec["binding_guids"] = guids
            rec["cuts_resolve_to_a_binding"] = all(
                c.get("guid") in guids for c in cuts if c.get("guid")) and bool(cuts)
        except Exception as exc:
            rec["binding_count_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:140])
        out["assets"][name] = rec

    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)

    print("")
    print("=" * 104)
    print("CAMERA CUT READ-BACK -- fresh process, LOADED track objects only")
    print("=" * 104)
    acc = next((r.get("section_accessor") for r in out["assets"].values() if r.get("section_accessor")),
               "<none>")
    print("  section accessor in use: %s" % acc)
    print("  %-15s %6s %10s %8s %7s %6s %9s  %s"
          % ("ASSET", "tracks", "cut_tracks", "counted", "bound", "evt", "xform", "resolves"))
    for name in ASSETS:
        r = out["assets"][name]
        print("  %-15s %6s %10s %8s %7s %6s %9s  %s"
              % (name, r.get("tracks_total"), r.get("cut_tracks"), r.get("counted_cuts"),
                 r.get("bound_cuts"), r.get("event_tracks"), r.get("xform_tracks"),
                 r.get("cuts_resolve_to_a_binding")))
        print("      %s" % ", ".join(r.get("tracks", [])))
        for c in r.get("cuts", []):
            print("      cut guid=%s valid=%s %s"
                  % (c.get("guid"), c.get("valid"), c.get("error") or ""))
    print("")
    print("  wrote %s" % OUT)


main()
