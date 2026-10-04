"""READ-BACK v2: enumerate ROOT tracks AND binding-attached tracks.

⛔ WHY v1 REPORTED xform_tracks=0 AND WAS WRONG TO.

v1 counted only `seq.get_tracks()`, which is `UMovieScene::GetTracks()` -- the ROOT
(master) track list. The author script created the camera transform with
`binding.add_track(MovieScene3DTransformTrack)`, and a section track added that way is
stored on the FMovieSceneBinding's own TrackList, NOT in the master's. So v1's
`xform_tracks=0` was the probe's blind spot, not a missing track.

This matters in BOTH directions and neither is safe to assume:
  * the camera MOVE may be on disk and v1 could not see it, or
  * it may genuinely be absent.
A cutscene with a bound cut and no movement is a static shot, so the question has to be
answered from the binding, not from the root list. It also means the C++ counters in
GNCutsceneEndpoint.cpp:189 and :213 -- which walk Scene->GetTracks() -- structurally
cannot see binding tracks, so they are correct for the CUT (a master track) and silent
about the transform. Both facts are printed here rather than one of them being assumed.

The other v1 bug fixed here: `binding.get_id()` returns a Struct wrapper, so
`str(...)` produced `<STRUCT 'GUID' (0X...) {}>` and every cut looked unresolved. The GUID
is read with to_string() / export_text() instead.

Still no byte scan and no name-table search anywhere in this file -- that is what produced
the project's earlier false `bindings=1` reading.
"""

import json
import unreal

ASSETS = ["CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"]
DEST = "/Game/GrandpaNight/Cutscenes"
OUT = "E:/GNight/_staging/build/camcut_readback2.json"

SECTION_GETTERS = ("get_all_sections", "get_sections", "get_children")


def sections_of(obj):
    for name in SECTION_GETTERS:
        fn = getattr(obj, name, None)
        if fn is None:
            continue
        try:
            return list(fn()), name
        except Exception:
            continue
    return None, None


def guid_text(g):
    """A GUID wrapper rendered as 32 hex chars, or None. Never returns a repr()."""
    if g is None:
        return None
    ts = getattr(g, "to_string", None)
    if callable(ts):
        try:
            v = str(ts())
            if v:
                return v.replace("-", "").upper()
        except Exception:
            pass
    try:
        v = str(g.export_text())
        if v and v not in ("()", "None"):
            return v.replace("-", "").replace("(", "").replace(")", "").upper()
    except Exception:
        pass
    return None


def binding_id_guid(bid):
    for prop in ("guid", "binding_id", "sequence_id"):
        try:
            inner = bid.get_editor_property(prop)
        except Exception:
            continue
        v = guid_text(inner)
        if v:
            return v
    return None


def describe_track(t, where, cut_sink):
    """Count a track's sections and, for a cut track, record each cut's binding."""
    cls = t.get_class().get_name()
    secs, used = sections_of(t)
    n = len(secs) if secs is not None else -1
    rec = {"where": where, "class": cls, "sections": n, "accessor": used}
    if isinstance(t, unreal.MovieSceneCameraCutTrack):
        for s in (secs or []):
            entry = {"where": where}
            try:
                bid = s.get_editor_property("camera_binding_id")
                g = binding_id_guid(bid)
                entry["guid"] = g
                entry["valid"] = bool(g) and set(g) != {"0"}
                try:
                    entry["text"] = str(bid.export_text())[:140]
                except Exception:
                    entry["text"] = None
            except Exception as exc:
                entry["guid"] = None
                entry["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:120])
            cut_sink.append(entry)
    return rec, cls, (len(secs) if secs is not None else 0)


def main():
    out = {"method": ("root tracks via LevelSequence.get_tracks() PLUS binding-attached "
                      "tracks via binding.get_tracks(); no byte scan"),
           "assets": {}}

    for name in ASSETS:
        seq = unreal.load_asset("%s/%s" % (DEST, name))
        rec = {"path": "%s/%s" % (DEST, name), "loaded": seq is not None}
        if seq is None:
            out["assets"][name] = rec
            continue

        cuts, track_recs = [], []
        root_cut = root_cut_sections = root_evt = 0
        bind_xform = bind_xform_sections = 0
        root_xform = root_xform_sections = 0

        # --- ROOT (master) tracks: what CountCameraCutSections walks --------------
        try:
            for t in list(seq.get_tracks()):
                r, cls, ns = describe_track(t, "root", cuts)
                track_recs.append(r)
                if isinstance(t, unreal.MovieSceneCameraCutTrack):
                    root_cut += 1
                    root_cut_sections += ns
                elif isinstance(t, unreal.MovieSceneEventTrack):
                    root_evt += 1
                elif isinstance(t, unreal.MovieScene3DTransformTrack):
                    root_xform += 1
                    root_xform_sections += ns
        except Exception as exc:
            rec["root_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:140])

        # --- BINDING-attached tracks: the section-track route the author used -----
        guids = []
        try:
            bindings = list(unreal.MovieSceneSequenceExtensions.get_bindings(seq))
            for b in bindings:
                try:
                    guids.append(guid_text(b.get_id()))
                except Exception:
                    guids.append(None)
                try:
                    bt = list(b.get_tracks())
                except Exception as exc:
                    track_recs.append({"where": "binding", "error":
                                       "%s: %s" % (type(exc).__name__, str(exc)[:120])})
                    continue
                for t in bt:
                    r, cls, ns = describe_track(t, "binding", cuts)
                    track_recs.append(r)
                    if isinstance(t, unreal.MovieScene3DTransformTrack):
                        bind_xform += 1
                        bind_xform_sections += ns
        except Exception as exc:
            rec["binding_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:140])

        counted = sum(c["sections"] for c in track_recs
                      if c.get("class") == "MovieSceneCameraCutTrack" and c.get("sections", -1) > 0)
        bound = sum(1 for c in cuts if c.get("valid"))

        rec["tracks"] = track_recs
        rec["root_cut_tracks"] = root_cut
        rec["root_cut_sections"] = root_cut_sections
        rec["root_event_tracks"] = root_evt
        rec["root_xform_tracks"] = root_xform
        rec["root_xform_sections"] = root_xform_sections
        rec["binding_xform_tracks"] = bind_xform
        rec["binding_xform_sections"] = bind_xform_sections
        rec["counted_cuts"] = counted
        rec["bound_cuts"] = bound
        rec["cuts"] = cuts
        rec["binding_count"] = len(guids)
        rec["binding_guids"] = guids
        rec["cuts_resolve_to_a_binding"] = (
            bool(cuts) and all(c.get("guid") in guids for c in cuts if c.get("guid")))
        # A cut is only real if the camera it points at is ANIMATED. A bound cut on a
        # camera frozen at its spawn transform plays, and moves nowhere.
        rec["camera_is_animated"] = (root_xform_sections + bind_xform_sections) > 0
        out["assets"][name] = rec

    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)

    print("")
    print("=" * 110)
    print("CAMERA CUT READ-BACK v2 -- root tracks AND binding-attached tracks, loaded objects only")
    print("=" * 110)
    print("  %-15s %5s %5s %8s %6s %8s %8s %10s  %s"
          % ("ASSET", "cut", "cutS", "counted", "bound", "evtTrk", "xformSec", "resolves", "animated"))
    for name in ASSETS:
        r = out["assets"][name]
        print("  %-15s %5s %5s %8s %6s %8s %8s %10s  %s"
              % (name, r.get("root_cut_tracks"), r.get("root_cut_sections"),
                 r.get("counted_cuts"), r.get("bound_cuts"), r.get("root_event_tracks"),
                 (r.get("root_xform_sections", 0) + r.get("binding_xform_sections", 0)),
                 r.get("cuts_resolve_to_a_binding"), r.get("camera_is_animated")))
        for t in r.get("tracks", []):
            print("      [%-7s] %s(%s) via %s" % (t.get("where"), t.get("class"),
                                                  t.get("sections"), t.get("accessor")))
        print("      bindings(%d): %s" % (r.get("binding_count", 0),
                                          ", ".join(str(g) for g in (r.get("binding_guids") or []))))
        for c in r.get("cuts", []):
            print("      cut[%s] guid=%s valid=%s" % (c.get("where"), c.get("guid"), c.get("valid")))
    print("")
    print("  wrote %s" % OUT)


main()
