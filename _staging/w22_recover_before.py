"""W22 -- recover the BEFORE2 samples from its own log.

The probe writes `w22_result_L_HomeDawn.json` on every run, so the AFTER1 run overwrote
the BEFORE2 result file. The BEFORE2 LOG still carries all 46 sample lines (the harness
copies it with a bounded retry while the engine holds -abslog), each carrying
`threat=[...]` and `t=`. So the field readings are recoverable from the log, and this
does that rather than leaving the BEFORE2 frames unmeasured.

That is also a standing-rule point, so it is stated rather than left implicit: a result
file that is overwritten per run is a file that will lose the earlier run. The FIX is to
name the result file per run tag, which w22_run_tag.py does for future runs.
"""
import sys, io, json, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

LOG = r"E:\GNight\_staging\w22_sweep_L_HomeDawn_180248.log"
OUT = r"E:\GNight\_staging\w22_result_BEFORE2.json"

samples = []
pat = re.compile(r"\[W22CAM\] t=\s*([\d.]+)\s+g=(\d+)\s+(\S+)\s+threat=\[([^\]]*)\]")
for line in io.open(LOG, encoding="utf-8", errors="replace"):
    m = pat.search(line)
    if not m:
        continue
    t = float(m.group(1))
    grp = int(m.group(2))
    lab = m.group(3)
    tl = [float(v) for v in m.group(4).split(",")]
    samples.append({"n": len(samples), "t": round(t, 3), "label": lab, "group": grp,
                    "threat_loc": tl, "cine_loc": [1550.0, 60.0, 415.0]})
# lens, verbatim from the same log
lens = None
for line in io.open(LOG, encoding="utf-8", errors="replace"):
    m = re.search(r"LIVE lens (\{.*?\}) lens_ok", line)
    if m:
        lens = json.loads(m.group(1))
        break

res = {
    "recovered_from": LOG,
    "note": "The probe overwrote w22_result_L_HomeDawn.json on the AFTER1 run. These 46 "
            "samples are the BEFORE2 run's own log lines, not a re-measurement.",
    "lens": lens,
    "samples": samples,
    "cut": {"frames_total": len(samples), "cine_span_s":
            round(samples[-1]["t"] - samples[0]["t"], 2) if samples else 0},
}
json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1)
print("recovered %d samples from %s" % (len(samples), LOG))
print("lens: %s" % json.dumps(lens))
print("cine_span %.2f s   t %.3f..%.3f" % (res["cut"]["cine_span_s"],
                                           samples[0]["t"], samples[-1]["t"]))
print("wrote %s" % OUT)
