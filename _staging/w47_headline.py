"""Print the headline numbers from the gate tables so a receipt can quote them.

Kept as a file rather than `python -c` because pwsh mangles nested quotes, and a
one-line command that fails silently is worse than a file that is re-runnable.

The table of record per lane is named explicitly below. The first version of this
script hard-wired `w47_%s_verify.json` for both lanes, which meant it printed the
MUSIC-contract table for the voice lane - 44 mono files measured against
48000/24/2 - and then printed the superseded pre-conform voice table once that
existed. It was reporting a gate nobody had shipped, correctly formatted.
"""
import json
import sys

TABLE_OF_RECORD = {
    "music": "_staging/w47_music_verify.json",
    "voice": "_staging/w49_installed_voice16.json",
}

for tag, path in TABLE_OF_RECORD.items():
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    rows = d["rows"]
    tp = [r["true_peak_dbtp"] for r in rows]
    # The voice table is produced by a verifier that checks container and peak,
    # not loudness, so it carries no LUFS. Reporting a missing field as a crash
    # would make the working table look broken; report the gap as a gap.
    lufs = [r["integrated_lufs"] for r in rows if "integrated_lufs" in r]
    clip = sum(1 for r in rows if r.get("channels_clipping"))

    def is_bad(r):
        """A row is bad when its own table says so.

        The music table records container_ok/tp_ok; the voice verifier records a
        single `verdict`. Reading only the music keys made every passing voice
        file print as "bad" while count/pass/fail said 44/44/0 - a false alarm
        that would have read as 44 failures to anyone quoting the line.
        """
        verdict = r.get("verdict")
        if verdict is not None:
            return verdict != "PASS"
        return not r.get("container_ok") or not r.get("tp_ok")

    bad = [r["file"] for r in rows if is_bad(r)]
    top = sorted(rows, key=lambda r: -r["true_peak_dbtp"])[:3]
    npass = d.get("pass", d.get("pass_"))
    print("%s: count=%s pass=%s fail=%s ceiling=%s"
          % (tag, d["count"], npass, d["fail"], d["ceiling_dbtp"]))
    print("  source: %s" % path)
    print("  worst TP %.3f dBTP   best TP %.3f dBTP   clipping=%d   bad=%s"
          % (max(tp), min(tp), clip, bad or "none"))
    if lufs:
        print("  integrated LUFS %.1f .. %.1f" % (min(lufs), max(lufs)))
    else:
        print("  integrated LUFS: not measured by this table's instrument")
    print("  top3: " + ", ".join("%s=%.2f" % (r["file"], r["true_peak_dbtp"]) for r in top))
    inst = d.get("instrument")
    print("  instrument: %s" % (inst if isinstance(inst, str) else json.dumps(inst))[:160])
    sys.stdout.flush()
