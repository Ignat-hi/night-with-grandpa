"""
GNight audio measurement for the mastering/upmix chain prep wave.

READ-ONLY. Opens WAV files, never writes to them.

Measures, per channel: peak dBFS, RMS dBFS, DC offset, 4x true peak dBTP,
count of samples at/over 0 dBFS (clipping), count over -4 dBFS (limiter work
area), crest factor, and L/R correlation for stereo.

True peak uses exact ideal-bandlimited (FFT) 4x interpolation and is
SELF-TESTED on every run against two known cases:
  - 8 kHz tone at -2.25 dBFS  -> expected true peak gap +1.25 dB
  - 200 Hz  tone at -1.00 dBFS  -> expected true peak gap  0.00 dB
If the self-test fails, the script aborts rather than publishing numbers.

Usage: measure_audio.py <file-or-dir> [<file-or-dir> ...]
Writes a markdown table to stdout.
"""

import json
import os
import struct
import sys

import numpy as np

FULL_SCALE = 32768.0
DBFS = lambda x: -np.inf if x <= 0 else 20.0 * np.log10(x)


# ---------------------------------------------------------------- RIFF reader
def read_wav(path):
    """Return (float64 ndarray [frames, channels], samplerate, bitdepth, nch)."""
    with open(path, "rb") as f:
        data = f.read()

    if data[0:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("not a RIFF/WAVE file")

    pos = 12
    fmt = None
    pcm = None
    while pos + 8 <= len(data):
        cid = data[pos:pos + 4]
        csize = struct.unpack_from("<I", data, pos + 4)[0]
        body = pos + 8
        if cid == b"fmt ":
            tag, nch, sr, byterate, align, bits = struct.unpack_from(
                "<HHIIHH", data, body
            )
            if tag not in (1, 0xFFFE):
                raise ValueError("only PCM (tag 1) / extensible is supported, got %d" % tag)
            fmt = (nch, sr, bits)
        elif cid == b"data":
            pcm = data[body:body + csize]
        pos = body + csize + (csize & 1)  # chunks are word-aligned

    if fmt is None or pcm is None:
        raise ValueError("missing fmt or data chunk")

    nch, sr, bits = fmt
    if bits == 16:
        x = np.frombuffer(pcm, dtype="<i2").astype(np.float64) / 32768.0
    elif bits == 24:
        raw = np.frombuffer(pcm, dtype=np.uint8).reshape(-1, 3)
        as_i32 = (
            raw[:, 0].astype(np.int32)
            | (raw[:, 1].astype(np.int32) << 8)
            | (raw[:, 2].astype(np.int8).astype(np.int32) << 16)
        )
        x = as_i32.astype(np.float64) / 8388608.0
    elif bits == 32:
        x = np.frombuffer(pcm, dtype="<i4").astype(np.float64) / 2147483648.0
    elif bits == 8:
        x = (np.frombuffer(pcm, dtype=np.uint8).astype(np.float64) - 128.0) / 128.0
    else:
        raise ValueError("unsupported bit depth %d" % bits)

    usable = (len(x) // nch) * nch
    x = x[:usable].reshape(-1, nch)
    return x, sr, bits, nch


# ---------------------------------------------------------------- true peak
def _ideal_upsample(x, L):
    """Exact bandlimited Lx interpolation.

    Zero padding before the rfft is WRONG here: it samples the DTFT more
    finely but does not move the band edge, so the replicated spectrum still
    carries content above the original Nyquist and the result overshoots the
    true peak by ~0.43 dB. rfft of the unpadded signal gives exactly the
    n/2+1 bins of the true DTFT, so replicating those and zero-filling above
    is mathematically exact bandlimited interpolation.
    """
    n = x.size
    X = np.fft.rfft(x).astype(np.complex128)
    if n % 2 == 0:
        X[0] = X[0].real  # DC
        X[-1] = X[-1].real  # Nyquist
    up = np.zeros((L * n) // 2 + 1, dtype=complex)
    up[: n // 2 + 1] = X
    return np.fft.irfft(up * L, n=L * n)


def true_peak(x, L=4):
    """Peak of the Lx oversampled signal. Sub-sample peak, absolute value."""
    return float(np.max(np.abs(_ideal_upsample(x, L))))


def selfcheck():
    sr = 48000
    n = sr // 4
    t = np.arange(n) / sr
    cases = []
    # 8 kHz at -2.25 dBFS amplitude: period is exactly 6 samples at 48 kHz, so
    # the largest sample lands at sin(60 deg) = 0.866 of the amplitude and the
    # true peak must sit 1.25 dB above the sample peak, landing exactly on the
    # -2.25 dBFS amplitude.
    cases.append(("8000 Hz -2.25 dBFS", 1.25, -2.25, 10 ** (-2.25 / 20.0) * np.sin(2 * np.pi * 8000 * t)))
    # 200 Hz at -1.00 dBFS: 240 samples per period, so the sample peak is already
    # the true peak and nothing may be gained.
    cases.append(("200 Hz -1.00 dBFS", 0.00, -1.00, 10 ** (-1.00 / 20.0) * np.sin(2 * np.pi * 200 * t)))
    # 90-degree phase: puts a sample exactly on the crest, true peak == sample peak.
    cases.append(("3000 Hz 90deg phase", 0.00, -6.00, 10 ** (-6.00 / 20.0) * np.sin(2 * np.pi * 3000 * t + np.pi / 2)))

    lines = []
    for label, expect_gap, expect_tp, sig in cases:
        sp = float(np.max(np.abs(sig)))
        tp = true_peak(sig)
        gap = DBFS(tp) - DBFS(sp)
        ok = abs(gap - expect_gap) < 0.02 and abs(DBFS(tp) - expect_tp) < 0.02
        lines.append(
            "[tp selfcheck] %-22s sample %8.3f dBFS  true %8.3f dBTP  gap %+6.3f dB "
            "(expect %+.2f gap / %+.2f dBTP) %s"
            % (label, DBFS(sp), DBFS(tp), gap, expect_gap, expect_tp, "OK" if ok else "FAIL")
        )
        if not ok:
            raise SystemExit("TRUE PEAK SELF-TEST FAILED, aborting:\n" + "\n".join(lines))
    lines.append("[tp selfcheck] PASS (3/3)")
    return lines


# ---------------------------------------------------------------- per file
def measure(path):
    x, sr, bits, nch = read_wav(path)
    frames = x.shape[0]
    dur = frames / float(sr)

    chans = []
    for c in range(nch):
        v = x[:, c]
        pk = float(np.max(np.abs(v))) if v.size else 0.0
        rms = float(np.sqrt(np.mean(v ** 2))) if v.size else 0.0
        dc = float(np.mean(v)) if v.size else 0.0
        n_clip = int(np.count_nonzero(np.abs(v) >= (32767.0 / 32768.0 if bits == 16 else 0.9999695)))
        n_over4 = int(np.count_nonzero(np.abs(v) >= 10 ** (-4.0 / 20.0)))
        tp = true_peak(v)
        chans.append(
            {
                "ch": c + 1,
                "peak_dbfs": DBFS(pk),
                "rms_dbfs": DBFS(rms),
                "dc": dc,
                "tp_db": DBFS(tp),
                "n_clip": n_clip,
                "n_over_minus4": n_over4,
                "pct_over_minus4": 100.0 * n_over4 / max(frames, 1),
                "crest_db": DBFS(pk) - DBFS(rms) if rms > 0 else float("inf"),
            }
        )

    corr = None
    if nch >= 2:
        a, b = x[:, 0], x[:, 1]
        if np.std(a) > 0 and np.std(b) > 0:
            corr = float(np.corrcoef(a, b)[0, 1])

    worst_tp = max(c["tp_db"] for c in chans)
    worst_peak = max(c["peak_dbfs"] for c in chans)
    total_clip = sum(c["n_clip"] for c in chans)

    return {
        "path": path,
        "name": os.path.basename(path),
        "sr": sr,
        "bits": bits,
        "nch": nch,
        "frames": frames,
        "dur": dur,
        "chans": chans,
        "corr_lr": corr,
        "worst_peak_dbfs": worst_peak,
        "worst_tp_db": worst_tp,
        "total_clip": total_clip,
        "silent": [c["ch"] for c in chans if c["peak_dbfs"] == -np.inf],
        "dupes": dup_channels(x),
    }


def dup_channels(x):
    names = []
    for i in range(x.shape[1]):
        for j in range(i + 1, x.shape[1]):
            if np.array_equal(x[:, i], x[:, j]):
                names.append((i + 1, j + 1))
    return names


# ---------------------------------------------------------------- main
def main():
    targets = []
    for a in sys.argv[1:]:
        if os.path.isdir(a):
            targets += [
                os.path.join(a, f)
                for f in sorted(os.listdir(a))
                if f.lower().endswith(".wav")
            ]
        else:
            targets.append(a)

    print("\n".join(selfcheck()))
    print()

    results = []
    for p in targets:
        try:
            r = measure(p)
            results.append(r)
        except Exception as e:  # noqa: BLE001
            print("ERROR %s: %s" % (p, e))

    print("| file | ch | SR | bits | dur s | worst peak dBFS | worst TP dBTP | clip samples | silent | dup | L/R corr |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in results:
        print(
            "| `%s` | %d | %d | %d | %.3f | %+.2f | %+.2f | %d | %s | %s | %s |"
            % (
                r["name"],
                r["nch"],
                r["sr"],
                r["bits"],
                r["dur"],
                r["worst_peak_dbfs"],
                r["worst_tp_db"],
                r["total_clip"],
                r["silent"] or "none",
                r["dupes"] or "none",
                ("%.4f" % r["corr_lr"]) if r["corr_lr"] is not None else "n/a",
            )
        )

    print()
    print("### per channel ###")
    for r in results:
        print()
        print("**`%s`** (%d ch, %d Hz, %d-bit, %.3f s)" % (r["name"], r["nch"], r["sr"], r["bits"], r["dur"]))
        print()
        print("| ch | peak dBFS | rms dBFS | TP 4x dBTP | crest dB | DC | samples >= 0 dBFS | samples >= -4 dBFS | % >= -4 |")
        print("|---|---|---|---|---|---|---|---|---|")
        for c in r["chans"]:
            print(
                "| %d | %+.2f | %+.2f | %+.2f | %+.2f | %+.6f | %d | %d | %.3f |"
                % (
                    c["ch"],
                    c["peak_dbfs"],
                    c["rms_dbfs"],
                    c["tp_db"],
                    c["crest_db"],
                    c["dc"],
                    c["n_clip"],
                    c["n_over_minus4"],
                    c["pct_over_minus4"],
                )
            )
        need = r["worst_tp_db"] - (-4.0)
        print()
        print(
            "- true peak headroom to a -4 dBTP ceiling: **%s**"
            % ("already at/over the ceiling, limiter must pull %.2f dB" % need if need > 0 else "%.2f dB of headroom, limiter idle" % (-need))
        )

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "measurements.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(
            [
                {k: v for k, v in r.items() if k != "chans"} | {"chans": r["chans"]}
                for r in results
            ],
            f,
            indent=1,
            default=str,
        )
    print()
    print("json -> %s" % out)


if __name__ == "__main__":
    main()
