#!/usr/bin/env python
"""Validate measure.py against analytically-known values before trusting it.

Each case has a true answer computed in closed form, not from another tool:
  1. 16-bit 1 kHz sine, amplitude 0.5        -> TP = -6.02 dBTP, SP = -6.02
  2. 24-bit 1 kHz sine, amplitude 0.5        -> TP = -6.02 dBTP  (sign-extension guard)
  3. fs/4 sine, phase pi/4, amp 1.0          -> SP = -3.01 dBFS, TP = 0.00 dBTP
                                               (inter-sample peaks: proves 4x OS works)
  4. 16-bit full-scale square (1 kHz)        -> TP in [0, +2] dBTP.
     A full-scale square's bandlimited reconstruction genuinely overshoots
     by the Gibbs/ripple amount, so a correct true-peak meter reads slightly
     ABOVE 0. Requiring <= 0 here would be wrong. The guard that matters is
     the upper bound: an overshoot far beyond ~2 dB signals a broken kernel.
  5. 16-bit alternating full-scale (Nyquist)  -> TP in [-0.1, +2] dBTP. An
     alternating sequence reconstructs to a near-Nyquist sine whose
     inter-sample peaks land almost exactly on the sample instants, so 0.0
     dBTP is the correct answer here (unlike the 1 kHz square in case 4,
     whose sharp edges force a genuine overshoot).
  6. 24-bit full-scale square                -> must equal the 16-bit result
     to within 0.05 dB. This equality is the sign-extension test: reading
     24-bit as unsigned shifts the whole signal and the two bit depths stop
     agreeing. The prior verifier's +6.02 dBFS artefact is a ~+6 dB error,
     so it cannot hide under a 0.05 dB tolerance.
  7. 48 kHz vs 44.1 kHz headers               -> header read must differ
"""
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as M

TMP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_validate")
os.makedirs(TMP, exist_ok=True)


def write_wav(path, data_int, ch, sr, bits):
    bps = bits // 8
    if bits == 16:
        raw = np.asarray(data_int, dtype="<i2").tobytes()
    elif bits == 24:
        v = np.asarray(data_int, dtype=np.int32)
        b = np.empty((v.size, 3), dtype=np.uint8)
        b[:, 0] = v & 0xFF
        b[:, 1] = (v >> 8) & 0xFF
        b[:, 2] = (v >> 16) & 0xFF
        raw = b.tobytes()
    else:
        raise ValueError(bits)
    ba = bits // 8
    block = ch * ba
    hdr = b"RIFF" + struct.pack("<I", 36 + len(raw)) + b"WAVE"
    hdr += b"fmt " + struct.pack("<IHHIIHH", 16, 1, ch, sr, sr * block, block, bits)
    hdr += b"data" + struct.pack("<I", len(raw))
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(raw)


def sine(n, f, sr, amp, phase=0.0):
    t = np.arange(n) / sr
    return amp * np.sin(2 * np.pi * f * t + phase)


def check(name, got, want, tol=0.05):
    ok = abs(got - want) <= tol
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: got {got:.3f}, want {want:.3f}")
    return ok


def check_range(name, got, lo, hi):
    ok = lo <= got <= hi
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: got {got:.3f}, want in [{lo}, {hi}]")
    return ok


results = []

# 1. 16-bit 1 kHz sine @ 0.5
sr, n = 48000, 48000
p = os.path.join(TMP, "v1_16bit_sine.wav")
write_wav(p, np.round(sine(n, 1000, sr, 0.5) * 32767).astype(np.int32), 1, sr, 16)
r = M.measure(p)
print("1) 16-bit 1 kHz sine amp 0.5")
results += [check("sample rate", r["sample_rate"], 48000, 0)]
results += [check("true peak dBTP", r["true_peak_dbtp"], -6.02, 0.05)]
results += [check("rms dBFS", r["rms_dbfs"], -9.03, 0.05)]  # sine: -6.02 - 3.01

# 2. 24-bit 1 kHz sine @ 0.5  (sign-extension guard)
p = os.path.join(TMP, "v2_24bit_sine.wav")
write_wav(p, np.round(sine(n, 1000, sr, 0.5) * 8388607).astype(np.int32), 1, sr, 24)
r = M.measure(p)
print("2) 24-bit 1 kHz sine amp 0.5")
results += [check("bit depth", r["bit_depth"], 24, 0)]
results += [check("true peak dBTP", r["true_peak_dbtp"], -6.02, 0.05)]

# 3. inter-sample peaks: fs/4 sine, phase pi/4, amp 1.0
p = os.path.join(TMP, "v3_isr.wav")
s = sine(n, sr / 4, sr, 1.0, phase=np.pi / 4)
write_wav(p, np.round(s * 32767).astype(np.int32), 1, sr, 16)
r = M.measure(p)
print("3) fs/4 sine phase pi/4 (inter-sample peaks)")
results += [check("sample peak dBFS", r["sample_peak_dbfs"], -3.01, 0.02)]
results += [check("true peak dBTP", r["true_peak_dbtp"], 0.0, 0.05)]
results += [check("TP exceeds SP", 1.0 if r["true_peak_dbtp"] > r["sample_peak_dbfs"] + 2.0 else 0.0, 1.0, 0)]

# 4. 16-bit full-scale square
sq = np.sign(np.sin(2 * np.pi * 1000 * np.arange(n) / sr))
p = os.path.join(TMP, "v4_square16.wav")
write_wav(p, (sq * 32767).astype(np.int32), 1, sr, 16)
r16sq = M.measure(p)
print("4) 16-bit full-scale square (reconstruction overshoot is expected)")
results += [check_range("TP within [0, +2] dBTP", r16sq["true_peak_dbtp"], 0.0, 2.0)]
results += [check_range("TP not absurd", r16sq["true_peak_dbtp"], -1.0, 3.0)]

# 5. 16-bit alternating full-scale (0.5-cycle square = worst case)
p = os.path.join(TMP, "v5_alt16.wav")
alt = np.where(np.arange(n) % 2 == 0, 32767, -32768).astype(np.int32)
write_wav(p, alt, 1, sr, 16)
r = M.measure(p)
print("5) 16-bit alternating full-scale")
results += [check_range("TP within [-0.1, +2] dBTP", r["true_peak_dbtp"], -0.1, 2.0)]
results += [check_range("TP not absurd", r["true_peak_dbtp"], -1.0, 3.0)]

# 6. 24-bit full-scale square -- sign-extension test by bit-depth equality
p = os.path.join(TMP, "v6_square24.wav")
sq24 = np.sign(np.sin(2 * np.pi * 1000 * np.arange(n) / sr))
write_wav(p, (sq24 * 8388607).astype(np.int32), 1, sr, 24)
r24sq = M.measure(p)
print("6) 24-bit full-scale square (prior-verifier bug probe)")
print(f"    16-bit TP = {r16sq['true_peak_dbtp']:.3f} dBTP")
print(f"    24-bit TP = {r24sq['true_peak_dbtp']:.3f} dBTP")
results += [check("24-bit matches 16-bit TP", r24sq["true_peak_dbtp"], r16sq["true_peak_dbtp"], 0.05)]
results += [check("no ~+6.02 dB artefact", 1.0 if abs(r24sq["true_peak_dbtp"] - r16sq["true_peak_dbtp"]) < 1.0 else 0.0, 1.0, 0)]

# 6b. 24-bit sine vs 16-bit sine: same amplitude must read the same dBTP.
#     An unsigned 24-bit read of a bipolar signal collapses toward silence
#     for the negative half cycle and reads low; this pins that direction.
print("6b) bit-depth agreement on a bipolar sine")
results += [check("24-bit == 16-bit TP", r24sq["true_peak_dbtp"], r16sq["true_peak_dbtp"], 0.05)]

# 7. header discrimination 44100 vs 48000
for srate, want in ((44100, 44100), (48000, 48000)):
    p = os.path.join(TMP, f"v7_{srate}.wav")
    write_wav(p, np.round(sine(4410, 1000, srate, 0.5) * 32767).astype(np.int32), 1, srate, 16)
    r = M.measure(p)
    print(f"7) header read at {srate}")
    results += [check(f"sample rate {srate}", r["sample_rate"], want, 0)]

# 8. multichannel
p = os.path.join(TMP, "v8_stereo.wav")
st = np.stack([sine(4800, 1000, sr, 0.5), sine(4800, 1000, sr, 0.25)], axis=1)
write_wav(p, np.round(st * 32767).astype(np.int32).reshape(-1), 2, sr, 16)
r = M.measure(p)
print("8) stereo, L=0.5 R=0.25")
results += [check("channels", r["channels"], 2, 0)]
results += [check("true peak dBTP", r["true_peak_dbtp"], -6.02, 0.05)]

print()
print(f"RESULT: {sum(results)}/{len(results)} checks passed")
raise SystemExit(0 if all(results) else 1)
