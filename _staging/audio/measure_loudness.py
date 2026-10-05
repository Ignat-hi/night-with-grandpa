"""Measure loudness across every shipped WAV: true peak, mean square, dynamic range.

Targets the owner asked for:
  * true peak ceiling  -4 dBTP
  * mean square        in a readable band
  * dynamic range      real swing, NOT compressed

Deliberately measures rather than "fixes". A number that has not been measured
cannot be corrected, and this project's most repeated failure is acting on an
inherited figure. Nothing here writes to audio.

True peak is 4x oversampled with a windowed-sinc FIR, because a sample peak is
NOT a true peak: intersample overshoot routinely reads 1-3 dB higher, which is
precisely the margin a -4 dBTP target is protecting.

LRA is a 400 ms block-mean-square spread (10th to 95th percentile), which is a
close proxy for EBU R128 loudness range and needs no external package.
"""
import glob
import json
import math
import os
import sys
import wave

import numpy as np

ROOTS = [
    "Audio/Music",
    "Audio/Voice",
    "Audio/Generated",
]

OUT_JSON = "_staging/audio/loudness_report.json"

OVERSAMPLE = 4
_BLOCK = 0.400  # seconds


def _read_wav(path):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        sw = w.getsampwidth()
        sr = w.getframerate()
        n = w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 3:
        a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = (a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16))
        v = np.where(v & 0x800000, v - 0x1000000, v)
        data = v.astype(np.float64) / 8388608.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    else:
        raise ValueError(f"unsupported sample width {sw}")
    if ch > 1:
        data = data.reshape(-1, ch)
    return data, sr, ch


def _windowed_sinc_fir(taps, phase):
    """Kaiser-windowed sinc low-pass, `phase` of `OVERSAMPLE`."""
    n = np.arange(taps) - (taps - 1) / 2.0
    h = np.sinc(n) * np.kaiser(taps, 8.0)
    h = np.roll(h, int(round(phase * (taps - 1) / OVERSAMPLE)))
    return h / h.sum()


def true_peak(x, sr):
    """4x oversampled peak magnitude of the mono sum."""
    taps = 16 * OVERSAMPLE + 1
    y = np.convolve(x, _windowed_sinc_fir(taps, 0), mode="same")
    mags = []
    for p in range(OVERSAMPLE):
        up = np.zeros(len(y) * OVERSAMPLE)
        up[p::OVERSAMPLE] = y
        mags.append(np.abs(np.convolve(up, _windowed_sinc_fir(taps * 2, p), mode="same")).max())
    return max(mags)


def db(v):
    return 20.0 * math.log10(max(v, 1e-12))


def measure(path):
    data, sr, ch = _read_wav(path)
    mono = data.mean(axis=1) if data.ndim > 1 else data
    peak_s = float(np.abs(data).max())
    rms = float(np.sqrt(np.mean(mono**2)))
    tp = true_peak(mono, sr)
    bs = max(1, int(_BLOCK * sr))
    nb = len(mono) // bs
    if nb >= 2:
        blocks = mono[: nb * bs].reshape(nb, bs)
        brms = np.sqrt((blocks**2).mean(axis=1))
        keep = brms[brms > db(-60.0) and True] if False else brms[brms > 1e-6]
        if len(keep) >= 4:
            lo = np.percentile(20 * np.log10(keep), 10)
            hi = np.percentile(20 * np.log10(keep), 95)
            lra = float(hi - lo)
        else:
            lra = 0.0
    else:
        lra = 0.0
    clipped = int(np.sum(np.abs(data) >= 0.999))
    dc = float(data.mean())
    return {
        "file": path.replace("\\", "/"),
        "ch": int(ch),
        "sr": int(sr),
        "dur_s": round(len(mono) / sr, 3),
        "peak_dbfs": round(db(peak_s), 2),
        "truepeak_dbtp": round(db(tp), 2),
        "rms_dbfs": round(db(rms), 2),
        "crest_db": round(db(peak_s) - db(rms), 2),
        "lra_approx_lu": round(lra, 2),
        "tp_over_peak_db": round(db(tp) - db(peak_s), 2),
        "clipped_samples": clipped,
        "dc_offset": round(dc, 6),
        "tp_margin_to_m4": round(db(tp) - (-4.0), 2),
        "headroom_to_m4": round(-4.0 - db(tp), 2),
    }


def main():
    paths = []
    for r in ROOTS:
        if os.path.isdir(r):
            paths += sorted(glob.glob(r + "/**/*.wav", recursive=True))
    rows = []
    for i, p in enumerate(paths, 1):
        try:
            rows.append(measure(p))
        except Exception as exc:  # noqa: BLE001
            rows.append({"file": p, "error": str(exc)})
        if i % 25 == 0:
            print(f"  {i}/{len(paths)}", file=sys.stderr)

    ok = [r for r in rows if "error" not in r]
    tp = np.array([r["truepeak_dbtp"] for r in ok])
    rms = np.array([r["rms_dbfs"] for r in ok])
    lra = np.array([r["lra_approx_lu"] for r in ok])

    over = [r for r in ok if r["truepeak_dbtp"] > -4.0]
    clip = [r for r in ok if r["clipped_samples"] > 0]
    quiet = [r for r in ok if r["truepeak_dbtp"] < -18.0]

    summary = {
        "files_measured": len(ok),
        "files_errored": len(rows) - len(ok),
        "truepeak_dbtp": {
            "min": round(float(tp.min()), 2),
            "p10": round(float(np.percentile(tp, 10)), 2),
            "median": round(float(np.median(tp)), 2),
            "p90": round(float(np.percentile(tp, 90)), 2),
            "max": round(float(tp.max()), 2),
        },
        "rms_dbfs": {
            "min": round(float(rms.min()), 2),
            "median": round(float(np.median(rms)), 2),
            "max": round(float(rms.max()), 2),
            "spread_db": round(float(rms.max() - rms.min()), 2),
        },
        "lra_approx_lu": {
            "min": round(float(lra.min()), 2),
            "median": round(float(np.median(lra)), 2),
            "max": round(float(lra.max()), 2),
        },
        "count_over_minus4_dbtp": len(over),
        "count_with_clipped_samples": len(clip),
        "count_very_quiet_below_minus18": len(quiet),
    }

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "files": rows}, fh, indent=1)

    print(json.dumps(summary, indent=1))
    print(f"\nwritten: {OUT_JSON}")
    print("\nWORST 12 BY TRUE PEAK:")
    for r in sorted(ok, key=lambda x: -x["truepeak_dbtp"])[:12]:
        print(
            f"  tp={r['truepeak_dbtp']:>7.2f}  pk={r['peak_dbfs']:>7.2f}"
            f"  rms={r['rms_dbfs']:>7.2f}  lra={r['lra_approx_lu']:>6.2f}"
            f"  clip={r['clipped_samples']:>7}  {r['file']}"
        )


if __name__ == "__main__":
    main()