"""w5_extract_subject_path.py -- dump the MEASURED antagonist path per cut, from the
committed PIE receipts, as the ground truth the new camera aim must be derived from.

Offline. Reads only Research/evidence/cutscene_camcut_pie/result_*.json.

Prints, per level, the subject samples sorted by time, plus the capsule height the receipt
recorded (so "feet z" can be derived instead of guessed -- a 2.5 m camera-to-feet delta in
L_HomeDawn is either a real step or a misread origin, and the two need different cameras).
"""
import json
import glob
import os

SHOT = r"E:\GNight\Research\evidence\cutscene_camcut_pie"


def main():
    for path in sorted(glob.glob(os.path.join(SHOT, "result_*.json"))):
        with open(path) as fh:
            j = json.load(fh)
        lvl = j["map_wanted"]
        cs = j["cutscene_expected"]
        print()
        print("=" * 78)
        print("%s  %s" % (lvl, cs))
        print("=" * 78)
        v = j.get("verdict") or {}
        print("  first/last cine t : %s .. %s   (span %s s)"
              % (j["cut"].get("first_cine_t"), j["cut"].get("last_cine_t"),
                 j["cut"].get("cine_span_s")))
        print("  sequence length   : %s s (cs_seconds_measured_for_window)"
              % j.get("cs_seconds_measured_for_window"))
        pa = j.get("pawn") or {}
        print("  pawn class/loc    : %s  %s" % (pa.get("pawn_class"), pa.get("loc")))
        samples = j.get("samples") or []
        keys = sorted({k for s in samples for k in s})
        print("  sample keys       : %s" % ", ".join(keys))
        # threat-only track, ordered by t
        rows = [s for s in samples if s.get("threat_loc")]
        rows.sort(key=lambda s: s.get("t", 0.0))
        print()
        print("     t     threat(x,y,z)              cam(x,y,z)              cam rot(p,y,r)")
        for s in rows:
            tl = s["threat_loc"]
            cl = s.get("cine_loc")
            cr = s.get("cine_rot")
            cam = "(%9.1f,%9.1f,%7.1f)" % tuple(cl) if cl else "%-30s" % "-"
            rot = "(%6.1f,%7.1f,%6.1f)" % tuple(cr) if cr else "%-24s" % "-"
            print("  %6.2f  (%9.1f,%9.1f,%7.1f)  %s  %s" % (s["t"], tl[0], tl[1], tl[2], cam, rot))
        if rows:
            zs = [r["threat_loc"][2] for r in rows]
            print()
            print("  threat z: min %.1f  max %.1f  (spread %.1f cm)"
                  % (min(zs), max(zs), max(zs) - min(zs)))
        # how many DISTINCT threat positions -- tells us whether the AI actually walks
        uniq = sorted({(round(r["threat_loc"][0]), round(r["threat_loc"][1]),
                        round(r["threat_loc"][2])) for r in rows})
        print("  distinct threat positions: %d of %d samples" % (len(uniq), len(rows)))
        for u in uniq:
            print("      %s" % (u,))


if __name__ == "__main__":
    main()
