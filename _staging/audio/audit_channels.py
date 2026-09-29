"""Channel audit of the 12-channel masters.

The brief states the installed Halo Upmix is 5.1-only, so a 12-channel render
should carry real content in 6 channels and derived/near-silent content in the
other 6. This measures per channel rather than assuming, because the engine
deliverable is 8-channel and the fold has to be justified from data.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as M

NAMES = ["FL", "FR", "C", "LFE", "Ls", "Rs", "Lb", "Rb", "Lrs", "Rrs", "X1", "X2"]


def audit(path):
    h, x = M.decode(path)
    n, ch = x.shape
    print("%s  sr=%d bits=%d ch=%d dur=%.2fs" % (
        os.path.basename(path), h["sample_rate"], h["bit_depth"], ch, n / h["sample_rate"]))
    ref = 20 * np.log10(max(np.max(np.abs(x)), 1e-12))
    print("  %-4s %10s %10s %9s" % ("CH", "PEAK_dBFS", "RMS_dBFS", "REL_dB"))
    for c in range(ch):
        s = x[:, c]
        pk = 20 * np.log10(max(float(np.max(np.abs(s))), 1e-12))
        rms = 20 * np.log10(max(float(np.sqrt(np.mean(s ** 2))), 1e-12))
        rel = pk - ref
        flag = "  <-- dominant" if rel > -3 else ("  <-- silent" if rel < -60 else "")
        print("  %-4d %10.2f %10.2f %9.2f%s" % (c, pk, rms, rel, flag))
    print()


if __name__ == "__main__":
    for p in sys.argv[1:]:
        audit(p)
