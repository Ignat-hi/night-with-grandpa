"""Inventory the source library: exact durations and true peaks, so items can be
laid out end-to-end without overlapping. Read-only; never writes to the sources."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as M

ROOTS = [
    (r"E:\GNight\Audio\Music\PCM16", "MUSIC"),
    (r"E:\GNight\Audio\Generated", "SFX1"),
    (r"E:\GNight\Audio\Generated\SFX_Batch2", "SFX2"),
]

rows = []
for root, grp in ROOTS:
    for name in sorted(os.listdir(root)):
        if not name.lower().endswith(".wav"):
            continue
        p = os.path.join(root, name)
        r = M.measure(p)
        rows.append((grp, name, p, r))

print("%-6s %-34s %8s %6s %5s %9s %9s %9s" % (
    "GRP", "FILE", "DUR_S", "SR", "CH", "TP_dBTP", "SP_dBFS", "RMS_dBFS"))
tp_max = {}
for grp, name, p, r in rows:
    print("%-6s %-34s %8.3f %6d %5d %9.2f %9.2f %9.2f" % (
        grp, name[:34], r["duration_s"], r["sample_rate"], r["channels"],
        r["true_peak_dbtp"], r["sample_peak_dbfs"], r["rms_dbfs"]))
    tp_max[grp] = max(tp_max.get(grp, -99.0), r["true_peak_dbtp"])

print()
for g in tp_max:
    print("max true peak in %-6s = %.2f dBTP" % (g, tp_max[g]))
print()
tot = {}
for grp, name, p, r in rows:
    tot[grp] = tot.get(grp, 0.0) + r["duration_s"]
allsec = 0.0
for g in ("MUSIC", "SFX1", "SFX2"):
    print("%-6s total %.2f s" % (g, tot.get(g, 0.0)))
    allsec += tot.get(g, 0.0)
print("ALL      total %.2f s" % allsec)
