"""Verify rendered audio contains REAL SIGNAL, not zeros and not clipped flat.

The owner's complaint, and it is the right one: agents reported "rendered" and
produced files that were either digital silence or pinned at full scale. A count
of files written proves nothing about their contents. This checks the DATA.

Five independent content tests, because each catches a different failure:

  1. NOT_SILENT      RMS above -60 dBFS. Catches an all-zero file.
  2. HAS_VARIANCE    distinct sample values above a floor. Catches a file that
                     is a constant DC value, which passes an RMS test if the
                     constant is non-zero.
  3. NOT_CLIPPED     fewer than 0.01% of samples at |x| >= 0.999, AND peak
                     true-peak below the -4 dBTP ceiling. Catches flat-topping.
  4. NO_DC           |DC offset| below 0.5% of peak. Catches a polarity or
                     offset bug that inflates RMS while sounding wrong.
  5. CREST_SANE      crest factor between 3 and 40 dB. Catches both silence
                     with noise (low crest) and brickwall limiting (high crest
                     on a sustained signal).

A file failing ANY of these is reported FAIL, not averaged away.
"""
import glob
import math
import os
import sys

import numpy as np

CEILING_DBTP = -4.0
SILENCE_DBFS = -60.0
CLIP_FRAC_MAX = 0.0001
DC_FRAC_MAX = 0.005
CREST_MIN, CREST_MAX = 3.0, 40.0

OVERSAMPLE = 4


def read_wav(path):
    import wave
    with wave.open(path, "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        d = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 3:
        a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
        v = np.where(v & 0x800000, v - 0x1000000, v)
        d = v.astype(np.float64) / 8388608.0
    elif sw == 4:
        d = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    else:
        raise ValueError("sample width %d" % sw)
    if ch > 1:
        d = d.reshape(-1, ch)
    return d, sr, ch


def fir(taps, phase):
    n = np.arange(taps) - (taps - 1) / 2.0
    h = np.sinc(n) * np.kaiser(taps, 8.0)
    h = np.roll(h, int(round(phase * (taps - 1) / OVERSAMPLE)))
    return h / h.sum()


def true_peak(x, sr):
    taps = 16 * OVERSAMPLE + 1
    y = np.convolve(x, fir(taps, 0), mode="same")
    best = 0.0
    for p in range(OVERSAMPLE):
        up = np.zeros(len(y) * OVERSAMPLE)
        up[p::OVERSAMPLE] = y
        best = max(best, float(np.abs(
            np.convolve(up, fir(taps * 2, p), mode="same")).max()))
    return best


def db(v):
    return 20.0 * math.log10(max(v, 1e-12))


def check(path):
    d, sr, ch = read_wav(path)
    cols = [d[:, c] for c in range(ch)] if d.ndim > 1 else [d]
    mono = d.mean(axis=1) if d.ndim > 1 else d

    rms = float(np.sqrt(np.mean(mono ** 2)))
    peak_s = float(np.abs(d).max())
    tp = max(true_peak(c, sr) for c in cols)
    dc = float(d.mean())
    clipped = int(np.sum(np.abs(d) >= 0.999))
    n = int(d.size)
    # distinct values on a coarse grid: catches constant/DC files
    uniq = len(np.unique(np.round(mono, 4)))

    fails = []
    if db(rms) < SILENCE_DBFS:
        fails.append("NOT_SILENT(rms=%.1f dBFS)" % db(rms))
    if uniq < 32:
        fails.append("HAS_VARIANCE(uniq=%d)" % uniq)
    if clipped / max(n, 1) > CLIP_FRAC_MAX:
        fails.append("NOT_CLIPPED(%d samples >= 0.999)" % clipped)
    if db(tp) > CEILING_DBTP + 1e-3:
        fails.append("OVER_CEILING(tp=%.2f dBTP)" % db(tp))
    if abs(dc) > DC_FRAC_MAX * max(peak_s, 1e-9):
        fails.append("NO_DC(dc=%.5f)" % dc)
    crest = db(peak_s) - db(rms)
    if not (CREST_MIN <= crest <= CREST_MAX):
        fails.append("CREST_SANE(%.1f dB)" % crest)

    return {
        "file": path, "ch": ch, "sr": sr, "dur_s": round(len(mono) / sr, 3),
        "rms_dbfs": round(db(rms), 2),
        "peak_dbfs": round(db(peak_s), 2),
        "tp_dbtp": round(db(tp), 2),
        "crest_db": round(crest, 2),
        "dc": round(dc, 6),
        "uniq": uniq,
        "clipped": clipped,
        "verdict": "FAIL" if fails else "PASS",
        "why": "; ".join(fails),
    }


def scan(root, label, limit=None):
    files = sorted(glob.glob(os.path.join(root, "**", "*.wav"), recursive=True))
    if limit:
        files = files[:limit]
    if not files:
        print("[%s] NO FILES under %s" % (label, root))
        return []
    rows = []
    for i, p in enumerate(files, 1):
        try:
            rows.append(check(p))
        except Exception as exc:  # noqa: BLE001
            rows.append({"file": p, "verdict": "FAIL",
                         "why": "UNREADABLE(%s)" % exc, "rms_dbfs": 0,
                         "tp_dbtp": 0, "clipped": 0, "dur_s": 0, "ch": 0,
                         "sr": 0, "peak_dbfs": 0, "crest_db": 0, "dc": 0,
                         "uniq": 0})
        if i % 40 == 0:
            print("   %s %d/%d" % (label, i, len(files)), file=sys.stderr)
    npass = sum(1 for r in rows if r["verdict"] == "PASS")
    print("")
    print("=" * 78)
    print("[%s]  %d files   PASS %d   FAIL %d" % (label, len(rows), npass,
                                                   len(rows) - npass))
    print("=" * 78)
    return rows


def main():
    import json
    allrows = {}
    for root, label, limit in (
        (r"Audio\Mastered_714", "PRO-L 7.1.4 CHAIN (Audio\\Mastered_714)", None),
        (r"Audio\Mastered_dcfix", "PYTHON + DC FIX (Audio\\Mastered_dcfix)", None),
        (r"Audio\Mastered_PL", "PRO-L RENDER (Audio\\Mastered_PL)", None),

    ):
        if not os.path.isdir(root):
            print("[%s] directory absent: %s" % (label, root))
            continue
        rows = scan(root, label, limit)
        allrows[label] = rows
        if not rows:
            continue
        bad = [r for r in rows if r["verdict"] == "FAIL"]
        if bad:
            print("\n  FAILING FILES (%d):" % len(bad))
            for r in bad[:14]:
                print("    %-46s %s" % (os.path.basename(r["file"])[:46], r["why"]))
            if len(bad) > 14:
                print("    ... and %d more" % (len(bad) - 14))
        ok = [r for r in rows if r["verdict"] == "PASS"]
        if ok:
            print("\n  sample of PASSING files:")
            for r in ok[:4]:
                print("    %-46s rms=%7.2f tp=%7.2f crest=%5.1f uniq=%d"
                      % (os.path.basename(r["file"])[:46], r["rms_dbfs"],
                         r["tp_dbtp"], r["crest_db"], r["uniq"]))

    out = "_staging/audio/content_verification.json"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(allrows, fh, indent=1)
    print("\nwritten: %s" % out)


if __name__ == "__main__":
    main()