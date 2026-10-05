"""Before/after comparison for the mastered audio tree.

Separate file rather than inline because inline one-liners in this shell get
their backslashes mangled, and a mangled path silently yields an empty set
instead of an error - which is how a cosmetic bug nearly became a false
"nothing changed" reading.
"""
import glob
import importlib.util
import os

import numpy as np

src = open("_staging/audio/verify_mastered.py").read().split("def main()")[0]
ns = {}
exec(compile(src, "verify_mastered", "exec"), ns)
measure = ns["measure"]

before, after = {}, {}
for p in sorted(glob.glob("Audio/Mastered/**/*.wav", recursive=True)):
    rel = os.path.relpath(p, "Audio/Mastered")
    after[rel] = measure(p)
    s = os.path.join("Audio", rel)
    if os.path.exists(s):
        before[rel] = measure(s)

print("paired files: %d" % len(after))
if not after:
    raise SystemExit("ABORT: mastered tree empty")


def col(d, k):
    return np.array([v[k] for v in d.values()])


bt, at = col(before, "tp"), col(after, "tp")
br, ar = col(before, "rms"), col(after, "rms")
print()
print("%-30s %12s %12s" % ("metric", "BEFORE", "AFTER"))
print("%-30s %12.2f %12.2f" % ("worst true peak dBTP", bt.max(), at.max()))
print("%-30s %12.2f %12.2f" % ("median true peak dBTP", np.median(bt), np.median(at)))
print("%-30s %12d %12d" % ("files over -4 dBTP", (bt > -4).sum(), (at > -4).sum()))
print("%-30s %12d %12d" % ("clipped samples",
                           col(before, "clip").sum(), col(after, "clip").sum()))
print("%-30s %12.2f %12.2f" % ("loudest RMS dBFS", br.max(), ar.max()))
print("%-30s %12.2f %12.2f" % ("quietest RMS dBFS", br.min(), ar.min()))
print("%-30s %12.1f %12.1f" % ("RMS spread dB", br.max() - br.min(),
                               ar.max() - ar.min()))
print()
print("the six worst offenders, before -> after:")
for rel, b in sorted(before.items(), key=lambda kv: -kv[1]["tp"])[:6]:
    a = after[rel]
    print("   %-36s tp %7.2f -> %7.2f    rms %7.2f -> %7.2f"
          % (rel[-36:], b["tp"], a["tp"], b["rms"], a["rms"]))