"""Per-channel level report: which channels actually carry signal after the chain.

A 12-channel render of a 5.1-only upmixer is expected to have 6 silent
channels. This measures it rather than assuming.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as M


def report(path, labels=None):
    h, x = M.decode(path)
    n, ch = x.shape
    print("%s   sr=%d bits=%d ch=%d frames=%d dur=%.3fs" % (
        os.path.basename(path), h["sample_rate"], h["bit_depth"], ch, n, n / h["sample_rate"]))
    print("  %-4s %-10s %9s %9s" % ("CH", "NAME", "PEAK_dBFS", "RMS_dBFS"))
    for c in range(ch):
        s = x[:, c]
        pk = float(np.max(np.abs(s))) if s.size else 0.0
        rms = float(np.sqrt(np.mean(s ** 2))) if s.size else 0.0
        lbl = labels[c] if labels and c < len(labels) else ""
        print("  %-4d %-10s %9.2f %9.2f" % (
            c, lbl, M.db(pk), M.db(rms)))
    active = [c for c in range(ch)
              if x[:, c].size and float(np.max(np.abs(x[:, c]))) > 1e-7]
    print("  active channels (%d): %s" % (len(active), active))
    return active


if __name__ == "__main__":
    L7 = ["FL", "FR", "C", "LFE", "Ls", "Rs", "Lb", "Rb", "Lrs", "Rrs", "X1", "X2"]
    for p in sys.argv[1:]:
        report(p, L7)
        print()
