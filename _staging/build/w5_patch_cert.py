"""w5_patch_cert.py -- one-shot patcher for the framing-certification report block.

Written as a file rather than a heredoc because PowerShell has no heredoc, and three attempts at
inlining the replacements mangled the quoting inside the Python it was trying to patch. Each
replacement asserts its target is present, so a drifted source aborts loudly instead of leaving a
half-applied edit -- a silent partial patch here would leave `in_frame`/`total` undefined in a
branch that only runs on failure, which is the worst possible place for a NameError.
"""
import io

P = r"E:\GNight\_staging\build\author_cutscenes.py"

OLD_NOTE = '''                note("%s: the frame does NOT contain every route the antagonist has been observed "
                     "to take -- worst %.1f deg off axis at (%s). He is an AI and his wander route "
                     "is not reproducible, so no fixed key can promise this; the authored path "
                     "still passes. Containing the whole envelope needs a camera %.0f cm further "
                     "back than the flat allows."
                     % (cs["title"], E["worst_off"],
                        ",".join(str(int(v)) for v in E["worst_at"]) if E["worst_at"] else "?",
                        1255.0 * (1925.0 / max(1.0, 1925.0)) if False else 0.0))'''

NEW_NOTE = '''                note("%s: the frame does NOT contain every route the antagonist has been observed "
                     "to take -- worst %.1f deg off axis at (%s). He is an AI and his wander route "
                     "is not reproducible across nights, so no FIXED key can promise this; the "
                     "authored path still passes and is what the shot is aimed at. Containing the "
                     "whole envelope needs a standoff of roughly 1255 cm, and on CS_03_Dawn that "
                     "standoff is OUTSIDE the flat -- established by RENDER, not by arithmetic: at "
                     "(700,-600,415) the shot certifies 51/51 in frustum and the PNG "
                     "after_w5/L_HomeDawn_CS_03_Dawn_cut_020.png shows a featureless wall with no "
                     "antagonist in it. A frame that is in-frustum and behind a wall is not a shot."
                     % (cs["title"], E["worst_off"],
                        ",".join(str(int(v)) for v in E["worst_at"]) if E["worst_at"] else "?"))'''

OLD_RANGE = '''        say("     %-14s range %5.2f .. %5.2f m   yaw %.2f..%.2f (spread %.2f)  "
            "pitch %+.2f..%+.2f   vertical half-FOV %.1f deg"
            % ("", dmin / 100.0, dmax / 100.0, min(yaws), max(yaws),
               max(yaws) - min(yaws), min(pitches), max(pitches), vfov))'''

NEW_RANGE = '''        dmin, dmax = P["dmin"], P["dmax"]
        say("     %-14s range %5.2f .. %5.2f m   yaw %.2f..%.2f (spread %.2f)  "
            "pitch %+.2f..%+.2f   vertical half-FOV %.1f deg"
            % ("", dmin / 100.0, dmax / 100.0, min(yaws), max(yaws),
               max(yaws) - min(yaws), min(pitches), max(pitches), vfov))'''

OLD_FAIL = '''        if in_frame < total:
            fail("%s: the antagonist is inside the frustum on only %d of %d frame x position "
                 "tests, and is %0.1f deg off axis at frame %d. The aim is DERIVED, so this means "
                 "the camera PATH crosses him, or passes through geometry, or -- most likely on a "
                 "level with a wandering AI -- the standoff is too close to contain every route he "
                 "has been observed to take. Move the camera BACK, or widen the envelope, rather "
                 "than adjusting an angle."
                 % (cs["title"], in_frame, total, worst_off, worst_frame))'''

NEW_FAIL = '''        if P["in_frame"] < P["tested"]:
            fail("%s: the antagonist is inside the frustum on only %d of %d frame x position tests "
                 "against the AUTHORED path, and is %0.1f deg off axis at frame %d. The aim is "
                 "DERIVED, so this means the camera PATH crosses him or passes through geometry. "
                 "Move the camera; do not adjust an angle."
                 % (cs["title"], P["in_frame"], P["tested"], P["worst_off"], P["worst_frame"]))'''


def main():
    with io.open(P, encoding="utf-8", errors="replace") as fh:
        s = fh.read()
    for old, new, name in ((OLD_NOTE, NEW_NOTE, "note"),
                           (OLD_RANGE, NEW_RANGE, "range"),
                           (OLD_FAIL, NEW_FAIL, "fail")):
        if old not in s:
            raise SystemExit("ABORT: %s block not found -- source drifted, refusing a partial patch"
                             % name)
        s = s.replace(old, new)
        print("  patched %s block" % name)
    with io.open(P, "w", encoding="utf-8", newline="") as fh:
        fh.write(s)
    print("wrote %s" % P)


if __name__ == "__main__":
    main()
