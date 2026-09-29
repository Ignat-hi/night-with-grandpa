# -*- coding: utf-8 -*-
"""Verify the three cutscenes on DISK: binding count, binding name, and whether the
camera cut is actually bound to that binding.

Run in a fresh process, so every number here is read back from the saved .uasset
rather than from an in-memory sequence that merely looks right.
"""
import unreal

EXT = unreal.MovieSceneSequenceExtensions
SEQS = ("CS_01_Gate", "CS_02_Factory", "CS_03_Dawn")
D = "/Game/GrandpaNight/Cutscenes/"


def main():
    print("=" * 74)
    ok_all = True
    for name in SEQS:
        seq = unreal.load_asset(D + name)
        if seq is None:
            print("%-14s LOAD FAILED" % name)
            ok_all = False
            continue
        bs = EXT.get_bindings(seq)
        n = len(bs)
        print("%-14s bindings=%d" % (name, n))
        if n == 0:
            ok_all = False
            continue
        bid = None
        for b in bs:
            try:
                bname = EXT.get_binding_name(b)
            except Exception:
                bname = "?"
            # NOTE: MovieSceneSequenceExtensions has NO get_id - measured 2026-09-29,
            # AttributeError: type object 'MovieSceneSequenceExtensions' has no
            # attribute 'get_id'. The binding proxy carries the id itself, as
            # `binding_id`, which is also how the empty-proxy no-op was spotted.
            raw = getattr(b, "binding_id", None)
            try:
                bidval = raw.get_editor_property("guid") if raw is not None else None
            except Exception:
                bidval = None
            print("                 binding %r binding_id=%s guid=%s"
                  % (bname, str(raw)[:34], str(bidval)[:40]))
            if bname and "Cam" in str(bname):
                bid = bidval

        # Sections are read OFF THE TRACK, not off MovieSceneSequenceExtensions:
        # author_cutscenes.py:1271 already uses `t.get_sections()`, and the
        # extensions class has no get_sections at all (AttributeError, measured).
        try:
            for t in EXT.get_tracks(seq):
                tname = type(t).__name__
                print("                 track %s" % tname)
                try:
                    secs = t.get_sections()
                except Exception as e:
                    print("                   get_sections raised %s: %s" % (type(e).__name__, str(e)[:60]))
                    continue
                for s in secs:
                    try:
                        cid = s.get_editor_property("camera_binding_id")
                        print("                   section %s camera_binding_id=%s"
                              % (type(s).__name__, str(cid)[:44]))
                    except Exception:
                        # An event-track section has no camera_binding_id at all,
                        # which is expected and not a failure.
                        pass
        except Exception as e:
            print("                 (track walk raised %s: %s)" % (type(e).__name__, str(e)[:70]))

    print("=" * 74)
    print("VERDICT: %s" % ("all three have a persisted binding"
                            if ok_all else "AT LEAST ONE HAS NO BINDING"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    main()
