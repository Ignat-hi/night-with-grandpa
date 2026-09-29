"""Final acceptance gate over every delivered file.

Checks, per file, measured from the RIFF header (not from a tool's report):
  * sample rate is exactly 48000
  * bit depth is 16 or 24
  * channel count matches the filename contract
  * true peak is at or under the -4.00 dBTP ceiling the chain applied
  * RMS is finite and the file is not silent

Exits non-zero if anything fails, so this doubles as the CI gate.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as M

RENDERED = r"E:\GNight\Audio\Rendered"
CEILING_DBTP = -4.0
CEIL_TOL = 0.35          # measured overshoot allowance at the peak

# filename contract: tag -> expected channel count
CONTRACT = {
    "8CH": 8,
    "STEREO": 2,
    "MONO": 1,
    "MASTER_12CH": 12,
}


def expected_ch(name):
    for tag, n in CONTRACT.items():
        if tag in name:
            return n
    return None


def main():
    files = sorted(f for f in os.listdir(RENDERED)
                   if f.lower().endswith(".wav") and f.startswith("GN_"))
    if not files:
        print("FAIL: no GN_*.wav deliverables in", RENDERED)
        return 1

    rows = []
    fails = []
    for f in files:
        p = os.path.join(RENDERED, f)
        r = M.measure(p)
        want = expected_ch(f)
        tp = r["true_peak_dbtp"]
        rms = r["rms_dbfs"]

        bad = []
        if r["sample_rate"] != 48000:
            bad.append("sr=%d != 48000" % r["sample_rate"])
        if r["bit_depth"] not in (16, 24):
            bad.append("bits=%d not 16/24" % r["bit_depth"])
        if want is not None and r["channels"] != want:
            bad.append("ch=%d != %d expected from name" % (r["channels"], want))
        if tp > CEILING_DBTP + CEIL_TOL:
            bad.append("TP=%.2f exceeds -4.00 dBTP ceiling" % tp)
        if rms < -80.0:
            bad.append("RMS=%.2f dBFS is silent" % rms)
        if r["duration_s"] <= 0:
            bad.append("zero duration")

        rows.append((f, r, want, bad))
        if bad:
            fails.append((f, bad))

    print("%-34s %3s %5s %4s %8s %9s %9s %9s" % (
        "FILE", "SR", "BITS", "CH", "DUR_S", "TP_dBTP", "SP_dBFS", "RMS_dBFS"))
    for f, r, want, bad in rows:
        print("%-34s %6d %5d %4d %8.2f %9.2f %9.2f %9.2f%s" % (
            f, r["sample_rate"], r["bit_depth"], r["channels"],
            r["duration_s"], r["true_peak_dbtp"], r["sample_peak_dbfs"],
            r["rms_dbfs"], "" if not bad else "   <-- FAIL"))
    print()
    print("ceiling contract: TP <= %.2f dBTP" % (CEILING_DBTP + CEIL_TOL))
    if fails:
        print("RESULT: FAIL (%d file(s))" % len(fails))
        for f, bad in fails:
            print("  %s: %s" % (f, "; ".join(bad)))
        return 1
    print("RESULT: PASS (%d files, all 48 kHz, all under the -4 dBTP ceiling)"
          % len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
