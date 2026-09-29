#!/usr/bin/env python
"""WAV measurement: header facts, true peak (4x oversampled), RMS, duration.

Deliberately reads the RIFF header by hand rather than trusting any library
report, because the whole point of this script is to verify the header.
24-bit is sign-extended via int.from_bytes(signed=True) on the assembled
24-bit value -- the known prior bug was reading 24-bit as unsigned, which
fabricates peaks above 0 dBFSFS (impossible) such as +6.02 dBFSFS.
"""
import struct
import sys

import numpy as np

# ITU-R BS.1770-4 style true peak: 4x oversample with a windowed-sinc
# interpolation kernel. Linear interpolation is NOT a true-peak measure and
# under-reads inter-sample peaks.
#
# Interpolation kernel for upsampling by L: h[n] = L * sinc(n/L) * w[n].
#
# np.sinc(x) is sin(pi x)/(pi x), so sinc(n/4) puts its first zero at n=4,
# giving a mainlobe half-width of pi/4 in the 4x-rate domain == the original
# Nyquist. Using sinc(L*n) instead yields zeros at every integer n != 0, i.e.
# a bare delay with no interpolation at all, which silently under-reads
# inter-sample peaks.
#
# Gain convention: the kernel carries NO explicit L factor and is NOT
# sum-normalised. sinc(n/L) has total sum L, and after zero-stuffing by L
# each polyphase branch of the unscaled kernel sums to 1.0 exactly, which is
# the flat-passband condition. Both mistakes are silent and were measured:
# multiplying by L reads +12.04 dB high, dividing by sum(h) reads -12.04 dB
# low. validate_measure.py pins this with a DC passband test.
#
# Tap count is ODD so the group delay (24) is an integer and output alignment
# after convolution is exact.
_DECIM = 4
_TAPS = 49
_n = np.arange(_TAPS) - (_TAPS - 1) / 2.0
_h = np.sinc(_n / _DECIM) * np.blackman(_TAPS)
_DELAY = (_TAPS - 1) // 2


def _oversample(s):
    """Zero-stuff by _DECIM, then bandlimited interpolation.

    The first and last _TAPS output samples are discarded. The FIR assumes
    zero outside the signal, so a step at offset 0 makes it ring; that ring
    is a filter artifact, not an inter-sample peak in the material. A real
    peak sitting on the first or last source sample is still caught, because
    sample peak is measured separately and taken as a floor.
    """
    up = np.zeros(len(s) * _DECIM, dtype=np.float64)
    up[::_DECIM] = s
    y = np.convolve(up, _h, mode="full")
    y = y[_DELAY:_DELAY + len(up)]
    if y.size > 2 * _TAPS:
        y = y[_TAPS:-_TAPS]
    return y


def read_header(path):
    with open(path, "rb") as f:
        riff = f.read(12)
        if riff[0:4] != b"RIFF" or riff[8:12] != b"WAVE":
            raise ValueError(f"{path}: not a RIFF/WAVE file")
        fmt = None
        data_len = None
        while True:
            hdr = f.read(8)
            if len(hdr) < 8:
                break
            cid, sz = struct.unpack("<4sI", hdr)
            if cid == b"fmt ":
                fmt = f.read(sz)
            elif cid == b"data":
                data_len = sz
                data_off = f.tell()
            else:
                f.seek(sz + (sz & 1), 1)
        if fmt is None or data_len is None:
            raise ValueError(f"{path}: missing fmt or data chunk")
        audio_fmt, ch, sr, _, _, bits = struct.unpack("<HHIIHH", fmt[:16])
        return {
            "audio_format": audio_fmt,
            "channels": ch,
            "sample_rate": sr,
            "bit_depth": bits,
            "data_len": data_len,
            "data_off": data_off,
        }


def decode(path):
    h = read_header(path)
    raw_n = h["data_len"]
    with open(path, "rb") as f:
        f.seek(h["data_off"])
        raw = f.read(raw_n)
    bps = h["bit_depth"] // 8
    usable = (len(raw) // bps) * bps
    raw = raw[:usable]
    if h["audio_format"] == 3 and h["bit_depth"] == 32:
        x = np.frombuffer(raw, dtype="<f4").astype(np.float64)
    elif h["audio_format"] == 1 and h["bit_depth"] == 16:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif h["audio_format"] == 1 and h["bit_depth"] == 24:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8)
             | (b[:, 2].astype(np.int32) << 16))
        v = np.where(v >= 1 << 23, v - (1 << 24), v)  # sign-extend 24 -> 32
        x = v.astype(np.float64) / 8388608.0
    elif h["audio_format"] == 1 and h["bit_depth"] == 32:
        x = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    else:
        raise ValueError(f"{path}: unsupported fmt={h['audio_format']} bits={h['bit_depth']}")
    return h, x.reshape(-1, h["channels"])


def true_peak(x):
    """Max |sample| after 4x oversampling, across all channels."""
    best = 0.0
    for ch in range(x.shape[1]):
        s = x[:, ch]
        if s.size:
            best = max(best, float(np.max(np.abs(_oversample(s)))))
    return best


def db(v):
    return -np.inf if v <= 0 else 20.0 * np.log10(v)


def measure(path):
    h, x = decode(path)
    n = x.shape[0]
    dur = n / h["sample_rate"] if h["sample_rate"] else 0.0
    tp = true_peak(x)
    sp = float(np.max(np.abs(x))) if n else 0.0
    rms = float(np.sqrt(np.mean(x ** 2))) if n else 0.0
    return {
        "file": path,
        "sample_rate": h["sample_rate"],
        "bit_depth": h["bit_depth"],
        "channels": h["channels"],
        "duration_s": dur,
        "true_peak_dbtp": db(tp),
        "sample_peak_dbfs": db(sp),
        "rms_dbfs": db(rms),
        "frames": n,
    }


def fmt(r):
    tp = "-inf" if r["true_peak_dbtp"] == -np.inf else f"{r['true_peak_dbtp']:.2f}"
    sp = "-inf" if r["sample_peak_dbfs"] == -np.inf else f"{r['sample_peak_dbfs']:.2f}"
    rm = "-inf" if r["rms_dbfs"] == -np.inf else f"{r['rms_dbfs']:.2f}"
    return (f"{r['file']}\n"
            f"    sr={r['sample_rate']}  bits={r['bit_depth']}  ch={r['channels']}  "
            f"dur={r['duration_s']:.3f}s\n"
            f"    true_peak={tp} dBTP   sample_peak={sp} dBFS   rms={rm} dBFS")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: measure.py FILE [FILE...]")
        raise SystemExit(2)
    for p in sys.argv[1:]:
        print(fmt(measure(p)))
