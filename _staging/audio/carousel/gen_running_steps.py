#!/usr/bin/env python3
"""Build the carousel Running candidate with audible step-cadence creaks (lane w19).

Why this exists: the shipped-shape Carousel_Running (sfx2_gen.py, seed
"Carousel_Running") already contains one stick-slip squeak per revolution
(k * 2.0 + 0.35 s, gain 0.055).  Measured on the mastered delivery, that layer is
NOT a local band-energy peak: 1.2-4.5 kHz envelope at the designed creak times is
within +/-1.5 dB of the between-creak control times, i.e. buried in the organ,
gear train and rain.  The GDD (GDD.md:69) asks for creaks "in time with unseen
steps", which needs discrete audible events, not a texture.

This script keeps the existing bed byte-for-byte (read from the 24-bit lossless
master) and adds a step-cadence creak layer on top: eight creak events at
0.42 + k*1.0 s over the 8.000 s loop (60 steps/min, a slow walk), each a
stick-slip creak from the project's own gen_audio.creak_noise plus a faint low
wooden knock so the event reads as a footfall on the deck.  Then masters exactly
like the project's gain stage: attenuate-only to the SFX group RMS target
(-22.0 dBFS), true-peak ceiling -5.0 dBTP (the stricter of the two documented
ceilings: sfx2_gen.py:71-84 -5.0, gain_stage.py:57 -4.0), TPDF dither, 16-bit.
"""
import importlib.util
import math
import os
import sys
import wave

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, r"E:\GNight\.tools\audio")
sys.path.insert(0, r"E:\GNight\_staging\audio")
import gen_audio as G          # project DSP primitives
import sfx2_gen as S2          # deterministic rng + dither

SR = 48000
BED24 = r"E:\GNight\Audio\Generated\SFX_Batch2\_master24\Carousel_Running.wav"
OUTDIR = r"E:\GNight\Audio\Candidates\Carousel"
MASTER24 = os.path.join(OUTDIR, "_master24")
NAME = "Carousel_Running"
STEP_PERIOD = 1.0              # seconds between creaks == one unseen slow step
STEP_OFFSET = 0.42
N_STEPS = 8                    # 8 s loop / 1.0 s
RMS_TARGET_DBFS = -22.0        # gain_stage.py GROUP_TARGET_RMS["sfx"]
TP_CEILING_DBTP = -5.0         # stricter of -5.0 (sfx2_gen) and -4.0 (gain_stage)


def read_wav24(path):
    with wave.open(path, "rb") as w:
        assert w.getsampwidth() == 3, "need the 24-bit master, got %d bytes" % w.getsampwidth()
        ch, sr, n = w.getnchannels(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
    v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
    v = np.where(v & 0x800000, v - 0x1000000, v).astype(np.float64)
    d = v / 8388608.0
    return (d.reshape(-1, ch) if ch > 1 else d), sr, ch


def write_wav(path, data, sr, bits):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if bits == 16:
        q = np.clip(np.round(data * 32767.0), -32768, 32767).astype("<i2")
        raw, sw = q.tobytes(), 2
    elif bits == 24:
        q = np.clip(np.round(data * 8388607.0), -8388608, 8388607).astype(np.int64)
        u = (q & 0xFFFFFF).astype(np.uint32)
        raw = np.stack([u & 0xFF, (u >> 8) & 0xFF, (u >> 16) & 0xFF],
                       axis=-1).astype(np.uint8).reshape(-1).tobytes()
        sw = 3
    else:
        raise ValueError(bits)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(sw)
        w.setframerate(sr)
        w.writeframes(raw)


def db(v):
    return -999.0 if v <= 0 else 20.0 * math.log10(v)


def creak_layer(n):
    r = S2.rng(NAME + "/step-creaks")
    cl = np.zeros(n)
    times = []
    for k in range(N_STEPS):
        at = STEP_OFFSET + k * STEP_PERIOD
        # alternate two timbres so consecutive steps are not identical
        if k % 2 == 0:
            f0, f1, q, rate = 1500.0, 2150.0, 15.0, 62.0 + 7.0 * (k % 3)
        else:
            f0, f1, q, rate = 1780.0, 1330.0, 17.0, 74.0 - 6.0 * (k % 2)
        ev = G.creak_noise(0.22, f0, f1, q, r, stick_rate=rate, stick_jit=0.35)
        amp = 0.70 * 10.0 ** (float(r.uniform(-1.5, 1.5)) / 20.0)
        G.place(cl, amp * ev, int(round(at * SR)))
        # faint low wooden knock under the creak: a footfall on the deck
        m = int(0.09 * SR)
        t = np.arange(m) / float(SR)
        knock = (np.sin(2.0 * math.pi * 96.0 * t) * np.exp(-t / 0.035)
                 + 0.4 * np.sin(2.0 * math.pi * 161.0 * t) * np.exp(-t / 0.020))
        knock += 0.3 * G.cshape(r.standard_normal(m), lps=((600.0, 2),))
        G.place(cl, 0.12 * float(r.uniform(0.8, 1.2)) * knock, int(round(at * SR)))
        times.append(at)
    return cl, times


def band_env_db(x, lo=1200.0, hi=4500.0, win_s=0.050):
    n = x.size
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    X[(f < lo) | (f > hi)] = 0.0
    xb = np.fft.irfft(X, n)
    k = int(win_s * SR)
    e = np.sqrt(np.convolve(xb * xb, np.ones(k) / k, mode="same"))
    return 20.0 * np.log10(np.maximum(e, 1e-9))


def event_contrast(y, times, lo=1200.0, hi=4500.0):
    e = band_env_db(y, lo, hi)
    n = e.size
    at = [e[int(round((t + 0.06) * SR)) % n] for t in times]
    ctrl = []
    for t in times:
        for off in (0.35, 0.55, 0.75):
            ctrl.append(e[int(round((t + off) * SR)) % n])
    return float(np.median(at)), float(np.median(ctrl)), float(np.median(at) - np.median(ctrl))


def main():
    bed, sr, ch = read_wav24(BED24)
    assert sr == SR and ch == 1
    n = bed.size
    print("bed: %d frames = %.3f s, peak %.2f dBFS, rms %.2f dBFS"
          % (n, n / float(SR), db(float(np.abs(bed).max())), db(float(np.sqrt(np.mean(bed ** 2))))))
    cl, times = creak_layer(n)
    y = bed + cl
    print("creak events at:", ", ".join("%.2f" % t for t in times))

    rms_db = db(float(np.sqrt(np.mean(y ** 2))))
    gain_db = min(RMS_TARGET_DBFS - rms_db, 0.0)     # attenuate-only, as gain_stage.py
    y = y * 10.0 ** (gain_db / 20.0)
    print("gain stage: pre-rms %.2f dBFS -> gain %+.2f dB (attenuate-only)" % (rms_db, gain_db))

    spec = importlib.util.spec_from_file_location("sfx2_verify", r"E:\GNight\.tools\audio\sfx2_verify.py")
    V = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(V)
    tp = V.true_peak_dbtp(y, os_factor=16)
    if tp > TP_CEILING_DBTP:
        trim = 10.0 ** ((TP_CEILING_DBTP - tp) / 20.0)
        y = y * trim
        print("TP ceiling engaged: %.2f -> %.2f dBTP (trim %.3f dB)"
              % (tp, V.true_peak_dbtp(y, os_factor=16), db(trim)))
    else:
        print("TP ceiling: %.2f dBTP, no trim needed (ceiling %.1f)" % (tp, TP_CEILING_DBTP))

    write_wav(os.path.join(MASTER24, NAME + ".wav"), y, SR, 24)
    y16 = np.clip(y + S2.tpdf_dither(y.size, NAME), -0.99997, 0.99997)
    write_wav(os.path.join(OUTDIR, NAME + ".wav"), y16, SR, 16)

    # read the delivered file back and measure THE FILE, not the buffer
    with wave.open(os.path.join(OUTDIR, NAME + ".wav"), "rb") as w:
        d16 = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0
    print("\nafter write, read back:")
    print("  rms %.2f dBFS  peak %.2f dBFS  tp16x %.2f dBTP  lufs %.2f"
          % (db(float(np.sqrt(np.mean(d16 ** 2)))), db(float(np.abs(d16).max())),
             V.true_peak_dbtp(d16, 16), V.lufs(d16, SR)[0]))
    for lo, hi in ((1400.0, 2250.0), (1200.0, 4500.0)):
        ev_db, ctrl_db, contrast = event_contrast(d16, times, lo, hi)
        print("  band %d-%d Hz: event +0.06 s %.1f dB, control %.1f dB, contrast %+.1f dB"
              % (lo, hi, ev_db, ctrl_db, contrast))
    d = np.abs(np.diff(d16))
    seam = abs(float(d16[0]) - float(d16[-1]))
    print("  loop seam %.5f = %.1f dB rel peak, percentile %.1f%% of adjacent |d|"
          % (seam, db(seam / float(np.abs(d16).max())), 100.0 * float(np.mean(d < seam))))
    print("  dc %+.6f" % float(d16.mean()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
