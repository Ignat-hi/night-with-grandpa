"""Final headline numbers for both mastered trees, from the saved verification."""
import json

import numpy as np

LABELS = ["PRO-L 7.1.4 CHAIN (Audio\\Mastered_714)",
          "PYTHON + DC FIX (Audio\\Mastered_dcfix)"]

with open("_staging/audio/content_verification.json", encoding="utf-8") as fh:
    data = json.load(fh)

for lbl in LABELS:
    if lbl not in data:
        print("MISSING LABEL: %r" % lbl)
        print("  available: %s" % list(data))
        continue
    rows = [r for r in data[lbl] if "rms_dbfs" in r]
    if not rows:
        continue
    tp = np.array([r["tp_dbtp"] for r in rows])
    rms = np.array([r["rms_dbfs"] for r in rows])
    uq = np.array([r["uniq"] for r in rows])
    clip = sum(r["clipped"] for r in rows)
    npass = sum(1 for r in rows if r["verdict"] == "PASS")
    print("=== %s ===" % lbl)
    print("  files %d    PASS %d    FAIL %d"
          % (len(rows), npass, len(rows) - npass))
    print("  worst true peak   %7.2f dBTP   (ceiling -4.00)" % tp.max())
    print("  median true peak  %7.2f dBTP" % np.median(tp))
    print("  files over -4     %d" % (tp > -4.0).sum())
    print("  clipped samples   %d" % clip)
    print("  loudest RMS %7.2f  quietest %7.2f  (spread %.1f dB)"
          % (rms.max(), rms.min(), rms.max() - rms.min()))
    print("  min distinct sample values %d   (a zero-filled file scores 1)"
          % uq.min())
    bad = [r for r in rows if r["verdict"] == "FAIL"]
    for r in bad:
        print("  FAIL %-40s %s" % (r["file"].split("\\")[-1][:40], r["why"]))
    print()
