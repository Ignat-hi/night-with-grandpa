"""Key-level read-back: are the camera MOVE keys on disk, and did re-runs accumulate junk?

Two questions v2 could not answer, and both are the kind that turn a green report into a
defect nobody noticed:

  1. KEY COUNT. v2 proved a MovieScene3DTransformTrack exists on the binding with one
     section. It did not prove the section carries KEYS. A section with zero keys is a
     camera frozen at its spawn transform: the cutscene plays, the view target is bound,
     and nothing moves. The author script claimed 24 keys per cutscene; this counts them
     from the saved asset in a process that did not write them.

  2. RE-RUN ACCUMULATION. author_cutscenes.py removes a stale CameraCutTrack and a stale
     EventTrack per cutscene, but a MovieSceneSpawnTrack on the camera binding appeared --
     and v2 saw TWO SpawnTracks and TWO 3DTransformTracks per binding set on a SECOND run.
     If a re-run adds another camera binding and another transform track instead of
     reusing them, the assets grow and the timeline accumulates orphaned cameras that no
     cut ever selects. The binding count is printed for exactly this reason: 2 is right
     (one camera + one root), more is drift.
"""

import json
import unreal

ASSETS = ["CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"]
DEST = "/Game/GrandpaNight/Cutscenes"
OUT = "E:/GNight/_staging/build/camcut_keys.json"

EXPECTED_CHANNELS = 6          # Location.X/Y/Z + Rotation.X/Y/Z
EXPECTED_FRAMES = 4            # 2 moves + 1 hold, per the authored camera[] table


def sections_of(obj):
    for name in ("get_all_sections", "get_sections", "get_children"):
        fn = getattr(obj, name, None)
        if fn is None:
            continue
        try:
            return list(fn()), name
        except Exception:
            continue
    return None, None


def main():
    out = {"method": "per-channel key counts read from the saved asset", "assets": {}}

    for name in ASSETS:
        seq = unreal.load_asset("%s/%s" % (DEST, name))
        rec = {"loaded": seq is not None, "xform_sections": []}
        if seq is None:
            out["assets"][name] = rec
            continue

        bindings = list(unreal.MovieSceneSequenceExtensions.get_bindings(seq))
        rec["binding_count"] = len(bindings)

        for bi, b in enumerate(bindings):
            try:
                bid = str(b.get_id().to_string()).replace("-", "").upper()
            except Exception:
                bid = "<unreadable>"
            try:
                nm = b.get_name()
            except Exception:
                nm = "?"
            try:
                tracks = list(b.get_tracks())
            except Exception as exc:
                rec["xform_sections"].append(
                    {"binding": bid, "error": "%s: %s" % (type(exc).__name__, str(exc)[:120])})
                continue

            for t in tracks:
                if not isinstance(t, unreal.MovieScene3DTransformTrack):
                    continue
                secs, used = sections_of(t)
                for si, s in enumerate(secs or []):
                    entry = {"binding": bid, "binding_name": nm,
                             "track": t.get_class().get_name(), "section": si}
                    chans = {}
                    for getter in ("get_channels_by_type", "get_all_channels"):
                        fn = getattr(s, getter, None)
                        if fn is None:
                            continue
                        try:
                            chans = {str(c.get_editor_property("channel_name")): c
                                     for c in list(fn(unreal.MovieSceneScriptingDoubleChannel))}
                            if chans:
                                break
                        except Exception:
                            continue
                    if not chans:
                        # No typed getter answered; fall back to whatever channel-ish
                        # members the section exposes, and say so rather than reporting 0.
                        entry["channel_error"] = ("no channel getter answered; section members "
                                                  "matching 'channel': %s"
                                                  % sorted(m for m in dir(s)
                                                           if "channel" in m.lower()))
                    counts = {}
                    frames = set()
                    for cn, ch in sorted(chans.items()):
                        n = None
                        for kf in ("get_key_count", "get_num_keys"):
                            fn = getattr(ch, kf, None)
                            if callable(fn):
                                try:
                                    n = int(fn())
                                    break
                                except Exception:
                                    pass
                        if n is None:
                            try:
                                n = len(list(ch.get_keys()))
                            except Exception:
                                n = -1
                        counts[cn] = n
                        # Collect the frame numbers actually keyed, for the 4-frame check.
                        try:
                            for k in list(ch.get_keys()):
                                tval = k.get_time()
                                num = tval.get_editor_property("frame_number") \
                                    if hasattr(tval, "get_editor_property") else None
                                if num is not None:
                                    fr = num.get_editor_property("value") \
                                        if hasattr(num, "get_editor_property") else None
                                    if fr is not None:
                                        frames.add(int(fr))
                        except Exception:
                            pass
                    entry["channel_key_counts"] = counts
                    entry["channels_seen"] = len(counts)
                    entry["channels_expected"] = EXPECTED_CHANNELS
                    entry["distinct_frames"] = sorted(frames)
                    entry["frames_expected"] = EXPECTED_FRAMES
                    entry["total_keys"] = sum(v for v in counts.values() if v > 0)
                    rec["xform_sections"].append(entry)

        # Event track key count, to confirm the 7 keys per cutscene survived the re-author.
        try:
            for t in list(seq.get_tracks()):
                if isinstance(t, unreal.MovieSceneEventTrack):
                    secs, _ = sections_of(t)
                    rec["event_sections"] = len(secs or [])
        except Exception:
            rec["event_sections"] = None

        out["assets"][name] = rec

    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)

    print("")
    print("=" * 100)
    print("CAMERA KEY READ-BACK")
    print("=" * 100)
    for name in ASSETS:
        r = out["assets"][name]
        print("  %-15s bindings=%s event_sections=%s"
              % (name, r.get("binding_count"), r.get("event_sections")))
        for e in r.get("xform_sections", []):
            if e.get("error"):
                print("      %s: %s" % (e.get("binding"), e.get("error")))
                continue
            print("      binding %s (%s) section %s"
                  % (e.get("binding"), e.get("binding_name"), e.get("section")))
            print("        channels=%s/%s  total_keys=%s  frames=%s (expect %s)"
                  % (e.get("channels_seen"), e.get("channels_expected"), e.get("total_keys"),
                     e.get("distinct_frames"), e.get("frames_expected")))
            for cn, n in sorted((e.get("channel_key_counts") or {}).items()):
                print("          %-16s %s" % (cn, n))
            if e.get("channel_error"):
                print("        !! %s" % e["channel_error"])
    print("")
    print("  wrote %s" % OUT)


main()
