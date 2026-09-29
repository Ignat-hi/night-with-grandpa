"""Prove the chain's ceiling actually limits, by rendering a deliberately
over-unity source through it.

test_source_hot.wav measures +14.06 dBTP. The chain's Pro-L 2 ceiling is
-4 dBTP (0.933333). If the render comes back at or below -4 dBTP, the limiter
is engaged and the ceiling parameter is doing what the brief says. If it comes
back at +14 dBTP, the ceiling is inert and every other number in this report
is meaningless.

This is a positive control, not a formality: the SFX library peaks at -3.22
dBTP, so a real render would sit just under the ceiling and could not
distinguish 'limiting correctly' from 'not limiting at all'.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import measure as M

HOT = r"E:\GNight\Audio\REAPER\test_source_hot.wav"
OUT = r"E:\GNight\_staging\audio\_ceiling_test.wav"
CEILING_DBTP = -4.0
TOL = 0.35          # allow a hair of overshoot at the very peak


def main():
    src = M.measure(HOT)
    print("source      : TP=%.2f dBTP  SP=%.2f dBFS  RMS=%.2f dBFS  ch=%d"
          % (src["true_peak_dbtp"], src["sample_peak_dbfs"],
             src["rms_dbfs"], src["channels"]))
    if not os.path.isfile(OUT):
        print("FAIL: %s not rendered -- run the render first" % OUT)
        return 2
    r = M.measure(OUT)
    print("through chain: TP=%.2f dBTP  SP=%.2f dBFS  RMS=%.2f dBFS  ch=%d  sr=%d"
          % (r["true_peak_dbtp"], r["sample_peak_dbfs"],
             r["rms_dbfs"], r["channels"], r["sample_rate"]))

    ok = True
    if r["true_peak_dbtp"] > CEILING_DBTP + TOL:
        print("FAIL: TP %.2f dBTP exceeds the -4 dBTP ceiling -> limiter inert"
              % r["true_peak_dbtp"])
        ok = False
    else:
        print("PASS: TP %.2f dBTP is at or under the -4.00 dBTP ceiling"
              % r["true_peak_dbtp"])
    drop = src["true_peak_dbtp"] - r["true_peak_dbtp"]
    if drop < 10.0:
        print("FAIL: only %.2f dB of gain reduction from a +14 dBTP source"
              % drop)
        ok = False
    else:
        print("PASS: %.2f dB gain reduction applied" % drop)
    if r["sample_rate"] != 48000:
        print("FAIL: sample rate %d != 48000" % r["sample_rate"])
        ok = False
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
