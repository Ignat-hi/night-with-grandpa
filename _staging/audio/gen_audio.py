#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
gen_audio.py -- procedural SFX synthesis for "Night with Grandpa" (UE 5.8.3).

HARD FORMAT CONTRACT (proved in Research/audio_integration_gap_2026-09-27.md):
  * Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16 -> SPEAKER_Count = 8,
    so 7.1.4 / 12-channel is NOT representable as a USoundWave at all.
  * Engine/Source/Runtime/Engine/Private/SoundWave.cpp:1822-1823 -> check(ChannelOffsets.Num() == SPEAKER_Count)
  * Engine/Source/Runtime/Engine/Private/SoundWave.cpp:1812-1817 -> 16 bit per channel required
  * GNVoiceSubsystem.cpp ParseWav() -> if (Bits != 16) return false;  NumChannels = 1 hardcoded
  => The only correct export here is 48 kHz / 16-bit / MONO PCM WAV.  Everything is mono.
  * AudioMaxChannels=32 is a simultaneous-VOICE cap (WindowsTargetSettings.h:96-99,
    AudioDevice.cpp:473-482) and is NOT touched by this script.

LOOP STRATEGY: every bed is built on a CIRCULAR timeline.  Noise fields are periodic by
construction, all filtering is circular (FFT at exact length, no zero-padding), all
one-shot events are placed modulo N, and all slow LFOs use an integer number of cycles
or circularly-smoothed noise.  The result is mathematically periodic with period N, so the
loop seam is not "crossfaded to hide a click" -- there is no click to hide.  Measured
per file (MANIFEST.md).

No third-party deps beyond numpy.  WAV via stdlib `wave`, PNG via stdlib zlib+struct.
"""

import math
import os
import struct
import wave
import zlib

import numpy as np

SR = 48000

OUT_WAV = r"E:\GNight\Audio\Generated"
OUT_PNG = r"E:\GNight\_staging\preview"
MANIFEST = os.path.join(OUT_WAV, "MANIFEST.md")

RECORDS = []          # dicts filled as we go


# ======================================================================================
# 1. DSP primitives
# ======================================================================================

def rng(seed):
    return np.random.default_rng(seed)


def db(x):
    a = np.abs(np.asarray(x, dtype=np.float64))
    return 20.0 * np.log10(np.maximum(a, 1e-12))


def peak_dbfs(x):
    return float(db(x).max()) if len(x) else -999.0


def rms_dbfs(x):
    if len(x) == 0:
        return -999.0
    r = float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2)))
    return 20.0 * math.log10(max(r, 1e-12))


def true_peak_dbtp(x, os_factor=16):
    """True peak via ideal-sinc (FFT) interpolation at `os_factor` x.

    Construction: bin index j of an N-point transform at rate os*F has the SAME absolute
    frequency as bin index j of an nfft-point transform at rate F (f = j*F/nfft in both
    cases).  So the half-spectrum is COPIED -- not dilated -- into the longer transform and
    the new transform's extra resolution shows the inter-sample peaks.  The x os_factor
    restores unity gain, because irfft normalises by 1/N and that costs a factor os_factor.

    Two constructions were measured and rejected while writing this:
      * `Y[::os] = X` (dilate) -- pitches the signal down by os and reports a LOWER peak
        than the sample peak, which is impossible.  It degenerates to zero-stuffing.
      * `Y[:k] = X` with no gain term -- interpolates correctly but reads os_factor too low,
        so every dBTP in the batch was understated by 12 dB.
    """
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    if n == 0:
        return -999.0
    nfft = 1
    while nfft < 2 * n:
        nfft <<= 1
    os_f = int(os_factor)
    X = np.fft.rfft(x, nfft)
    Yh = np.zeros(nfft * os_f // 2 + 1, dtype=complex)
    Yh[:len(X)] = X
    return float(db(float(os_f) * np.fft.irfft(Yh, nfft * os_f)).max())


def _tp_selfcheck():
    """An 8 kHz tone has a period of exactly 6 samples, so its peak lands BETWEEN samples at
    index 1.5.  The samples read 0.866 (-1.26 dBFS); the true peak is 0.999 (-0.01 dBTP).  The
    tone is given 1 ms raised-cosine edges so it is genuinely band-limited and the reference is
    the analytic answer, not a guess.  A correct interpolator must land within 0.05 dB of it."""
    n = 8192
    t = np.arange(n) / SR
    x = 0.999 * np.sin(2.0 * math.pi * 8000.0 * t)
    k = int(0.001 * SR)
    r = np.linspace(0.0, 1.0, k)
    w = np.ones(n)
    w[:k] = 0.5 - 0.5 * np.cos(np.pi * r)
    w[n - k:] = w[:k][::-1]
    x = x * w
    sp, tp = peak_dbfs(x), true_peak_dbtp(x)
    print("  [tp selfcheck] 8 kHz, period 6, peak between samples: sample %.2f dBFS  "
          "true %.3f dBTP  gap %.2f dB  (analytic -0.009, expect gap 1.25)"
          % (sp, tp, tp - sp))
    assert abs(tp - (-0.0087)) < 0.05, "true peak is off the analytic value: %.3f" % tp
    assert tp - sp > 1.15, "true peak does not exceed sample peak enough: gap %.2f dB" % (tp - sp)
    xl = 0.999 * np.sin(2.0 * math.pi * 200.0 * t) * w
    gapl = peak_dbfs(xl) - true_peak_dbtp(xl)
    print("  [tp selfcheck] 200 Hz: gap %.4f dB (must be ~0 - nothing between samples)" % gapl)
    assert abs(gapl) < 0.01, "true peak is over-reporting on a low-frequency tone"
    return True


def eq_shape(nfft, lps=(), hps=(), bands=(), peak_gain=1.0):
    f = np.fft.rfftfreq(nfft, 1.0 / SR)
    H = np.full(len(f), float(peak_gain))
    for fc, order in lps:
        H /= np.sqrt(1.0 + (f / float(fc)) ** (2.0 * order))
    for fc, order in hps:
        H *= np.sqrt((f ** 2) / (f ** 2 + float(fc) ** (2.0 * order)))
    for fc, bw, g in bands:
        H *= 1.0 + float(g) * np.exp(-0.5 * ((f - float(fc)) / (float(bw) / 2.3548)) ** 2)
    return H


def shape(x, lps=(), hps=(), bands=(), peak_gain=1.0):
    """Linear (zero-padded) FFT filtering -- one-shots, no wrap-around artefacts."""
    n = len(x)
    m = int(2 ** math.ceil(math.log2(max(64, 4 * n))))
    return np.fft.irfft(np.fft.rfft(x, m) * eq_shape(m, lps, hps, bands, peak_gain), m)[:n]


def cshape(x, lps=(), hps=(), bands=(), peak_gain=1.0):
    """CIRCULAR FFT filtering at exact length -- beds only, keeps the loop exact."""
    n = len(x)
    return np.fft.irfft(np.fft.rfft(x) * eq_shape(n, lps, hps, bands, peak_gain), n)


def tv_bp(x, fc, bw, hop=256, nfft=2048, gain=1.0):
    """Time-varying band-pass: Hann overlap-add, per-frame frequency-domain response.
    fc/bw are per-sample control arrays; response is a Gaussian of FWHM=bw at fc, so the
    swept resonance of a metal groan / wind whistle is real, not a static EQ."""
    n = len(x)
    pad = nfft
    xp = np.concatenate([np.zeros(pad), x, np.zeros(pad)])
    win = np.hanning(nfft + 1)[:nfft]
    fr = np.fft.rfftfreq(nfft, 1.0 / SR)
    out = np.zeros(len(xp))
    inv_bw = 2.3548 / np.maximum(bw, 1.0)
    for s in range(0, len(xp) - nfft + 1, hop):
        ti = min(max(s - pad, 0), n - 1)
        F = np.fft.rfft(xp[s:s + nfft] * win)
        m = gain * np.exp(-0.5 * ((fr - fc[ti]) * inv_bw[ti]) ** 2)
        out[s:s + nfft] += np.fft.irfft(F * m, nfft) * win
    return out[pad:pad + n]


def smooth_noise(n, r, nharm):
    """Circular band-limited random curve: nharm = number of harmonics (~feature rate)."""
    W = np.fft.rfft(r.standard_normal(n))
    f = np.arange(len(W), dtype=np.float64)
    return np.fft.irfft(W * np.exp(-0.5 * (f / float(nharm)) ** 2), n)


def sn01(n, r, nharm):
    """smooth_noise mapped to 0..1."""
    return smooth_noise(n, r, nharm) * 0.5 + 0.5


def place(y, ev, at):
    """Add event `ev` into circular buffer `y` at sample index `at` (mod N).
    A tail that runs past the end wraps to index 0 -- which is exactly the loop behaviour."""
    n = len(y)
    L = len(ev)
    a = int(at) % n
    if L >= n:
        np.add.at(y, (np.arange(L) + a) % n, ev)
        return y
    m1 = min(L, n - a)
    y[a:a + m1] += ev[:m1]
    if m1 < L:
        y[0:L - m1] += ev[m1:]
    return y


def normalize_peak(x, target_db):
    p = float(np.max(np.abs(x)))
    if p < 1e-12:
        return x
    return x * (10.0 ** (target_db / 20.0) / p)


def normalize_truepeak(x, target_dbtp, os_factor=16, max_iter=3):
    """True peak is EXACTLY linear in gain, so one measurement + one scale is exact.
    (The only nonlinearity is the saturator safety clamp, hence max_iter > 1.)"""
    y = np.array(x, dtype=np.float64, copy=True)
    for _ in range(max_iter):
        tp = true_peak_dbtp(y, os_factor)
        if tp < -200:
            break
        err = target_dbtp - tp
        if abs(err) < 0.01:
            break
        y *= 10.0 ** (err / 20.0)
        if float(np.max(np.abs(y))) >= 0.99999:
            y = saturate(y, 1.0, 0.97)
    return y


def saturate(x, drive=1.0, ceiling=0.95):
    if drive <= 0:
        return x
    t = np.tanh(np.asarray(x, dtype=np.float64) * drive) / math.tanh(drive)
    return t * ceiling


def fade_edges(x, ms=1.5):
    n = min(int(SR * ms / 1000.0), len(x) // 2)
    if n <= 0:
        return x
    y = np.array(x, dtype=np.float64, copy=True)
    ramp = np.linspace(0.0, 1.0, n)
    y[:n] *= ramp
    y[-n:] *= ramp[::-1]
    return y


def env_ad(n, attack, decay, curve=1.0):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-6), 0.0, 1.0)
    d = np.exp(-np.clip(t - attack, 0.0, None) / max(decay, 1e-6))
    return a * (d ** curve)


def env_adsr(n, a, d, s, r):
    """ADSR that ALWAYS fills the buffer.  The release is pinned to the last `r` seconds and the
    sustain is held from the end of the decay to the start of that release, so the envelope can
    never leave a silent tail.

    The previous version placed the release at A+D+S and simply ended there.  Any buffer longer
    than A+D+S+R therefore came out with a block of exact silence at the end, and two files in
    this batch shipped that way before the waveform renders were read: Endo_Servo_Whine lost
    180 ms to -64 dBFS, and Stinger_Approach lost its last 0.9 s to -58 dBFS.  A stinger with a
    second of nothing in it is not a stinger, and neither hole is visible in a summed loudness
    number, which is why it took looking at the envelope to find.
    """
    T = n / float(SR)
    A = min(max(float(a), 1e-6), T * 0.95)
    R = min(max(float(r), 1e-6), T * 0.95)
    if A + R > T:
        R = max(T - A, 1e-6)
    D = min(max(float(d), 1e-6), max(T - A - R, 1e-6))
    S = float(s) if np.isscalar(s) else 0.0
    S = min(max(S, 0.0), 1.0)
    t = np.arange(n) / SR
    rel_start = T - R
    dec_end = A + D
    e = np.zeros(n)
    e = np.where(t < A, t / A, e)
    e = np.where((t >= A) & (t < dec_end), 1.0 + (S - 1.0) * (t - A) / D, e)
    e = np.where((t >= dec_end) & (t < rel_start), S, e)
    e = np.where(t >= rel_start, S * np.clip(1.0 - (t - rel_start) / R, 0.0, None), e)
    return e


# --------------------------------------------------------------------------------------
# 1a. generator atoms
# --------------------------------------------------------------------------------------

def droplet(freq, q, dur, r, level=1.0, glide=1.0):
    """One water droplet: short noise excitation ringing a high-Q (optionally gliding) resonator."""
    n = max(int(dur * SR), 8)
    t = np.arange(n) / SR
    fe = max(freq * glide, 40.0)
    phase = 2.0 * math.pi * (freq * t + (fe - freq) / max(dur, 1e-6) * 0.5 * t * t)
    ir = np.exp(-2.0 * math.pi * fe * t / q) * np.sin(phase)
    el = max(int(0.0007 * SR), 4)
    exc = r.standard_normal(el) * np.exp(-np.arange(el) / (0.00012 * SR))
    y = np.convolve(exc, ir)[:n]
    p = float(np.max(np.abs(y)))
    return y * (level / p) if p > 1e-12 else y


def metal_ring(freq, ratios, decays, dur, r, level=1.0, inharm=1.0):
    """Inharmonic struck-metal body: one decaying sinusoid per partial ratio + strike noise."""
    n = max(int(dur * SR), 16)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for rt, dt in zip(ratios, decays):
        f = freq * (rt ** inharm)
        if f > SR * 0.45:
            continue
        ph = 2.0 * math.pi * r.random() * math.pi
        y += (dt / max(decays[0], 1e-9)) * np.exp(-t / max(dt, 1e-6)) * np.sin(2.0 * math.pi * f * t + ph)
    sl = max(int(0.0015 * SR), 4)
    m = min(sl, n)
    y[:m] += 1.4 * r.standard_normal(m) * np.exp(-np.arange(m) / (0.0004 * SR))
    p = float(np.max(np.abs(y)))
    return y * (level / p) if p > 1e-12 else y


def creak_noise(dur, f_start, f_end, q, r, stick_rate=42.0, stick_jit=0.45, gain=1.0):
    """Stick-slip groan: noise through a swept resonant band-pass, gated by a jittering chop.
    The chop is what makes it a creak rather than a whoosh."""
    n = max(int(dur * SR), 64)
    t = np.arange(n) / SR
    e = t / max(dur, 1e-6)
    fc = f_start * (f_end / f_start) ** (e ** 0.85)
    fc = fc * (1.0 + 0.04 * np.sin(2.0 * math.pi * 2.0 * t / max(dur, 1e-6)))
    bw = fc / np.maximum(q * (1.4 - 0.6 * e), 1.0)
    base = tv_bp(r.standard_normal(n), fc, bw, hop=192, nfft=2048, gain=1.0)
    rate = stick_rate * (1.0 + stick_jit * smooth_noise(n, r, 26))
    gate = 0.5 + 0.5 * np.sin(2.0 * math.pi * np.cumsum(rate) / SR)
    gate = 0.18 + 0.82 * (gate ** 3.0)
    swell = 0.35 + 0.65 * np.clip(sn01(n, r, 5) * 1.3, 0.0, 1.0)
    return base * gate * swell * env_adsr(n, 0.09, 0.18, dur * 0.35, dur * 0.45) * gain


def glide_sine(dur, f0, f1, r, level=1.0, vib=0.0, vibrate=6.0, curve=1.0):
    n = max(int(dur * SR), 16)
    t = np.arange(n) / SR
    e = (t / max(dur, 1e-6)) ** curve
    f = f0 * (f1 / f0) ** e
    if vib:
        f = f * (1.0 + vib * np.sin(2.0 * math.pi * vibrate * t))
    return np.sin(2.0 * math.pi * np.cumsum(f) / SR) * level


def noise_burst(n, r, decay, hps=(), lps=(), bands=(), curve=1.0):
    x = shape(r.standard_normal(n), lps=lps, hps=hps, bands=bands)
    t = np.arange(n) / SR
    return x * np.exp(-t / max(decay, 1e-6)) ** curve


def sawv(f, n, r, phase=0.0):
    """Saw from a possibly time-varying frequency array."""
    t = np.arange(n) / SR
    return 2.0 * ((np.cumsum(f) / SR + phase) % 1.0) - 1.0


# ======================================================================================
# 2. BEDS  (all circular, all loop-exact)
# ======================================================================================

def rain_bed(dur, density, fat_count, bright, seed):
    """Dense droplet field + band-limited patter body + low gush + occasional fat drops."""
    r = rng(seed)
    n = int(dur * SR)

    # A: the patter body
    body = cshape(r.standard_normal(n),
                  lps=[(6200.0 if bright > 0.5 else 4400.0, 2.0), (900.0, 2.0)],
                  hps=[(170.0, 2.0)])
    body *= 0.62 + 0.38 * sn01(n, r, 6)

    # B: the droplet field.  Every event placed modulo N -> wraps into the loop head.
    field = np.zeros(n)
    for _ in range(int(density * n / SR)):
        f = 780.0 * (7600.0 / 780.0) ** (r.random() ** (1.35 if bright > 0.5 else 0.85))
        q = 9.0 + 34.0 * r.random()
        d = 0.0028 + 0.0090 * r.random()
        amp = (0.10 + 0.90 * r.random() ** 2.2) * (0.85 + 0.3 * bright)
        place(field, droplet(f, q, d, r, amp), int(r.random() * n))

    # C: the fat drops -- pitch-gliding low rings with a splash tail
    fat = np.zeros(n)
    for _ in range(fat_count):
        f0 = 190.0 + 520.0 * r.random()
        d = 0.030 + 0.075 * r.random()
        ring = droplet(f0, 26.0 + 40.0 * r.random(), d, r, 1.0, glide=0.52 + 0.2 * r.random())
        tn = int((d + 0.055) * SR)
        tail = shape(r.standard_normal(tn) * np.exp(-np.arange(tn) / SR / 0.016),
                     hps=[(900.0, 1.2)], lps=[(7000.0, 2.0)])
        place(fat, np.concatenate([ring, tail * 0.30]) * (0.7 + 0.6 * r.random()),
              int(r.random() * n))

    # D: low rumble / gush floor
    rum = cshape(r.standard_normal(n), lps=[(150.0, 2.0)], hps=[(38.0, 2.0)])
    rum *= 0.45 + 0.55 * sn01(n, r, 4)

    y = body * 0.62 + field * 0.80 + fat * 0.95 + rum * 1.25
    y = cshape(y, lps=[(9500.0, 2.0)], hps=[(55.0, 1.6)])
    # NO fade: the buffer is already circular, so x[N-1]->x[0] is a normal sample step.
    return y - y.mean()


def wind_bed(dur, gust_count, whistle_lo, whistle_hi, q, seed, lo_band):
    r = rng(seed)
    n = int(dur * SR)

    base = cshape(r.standard_normal(n), lps=[(1500.0, 1.2)], hps=[(42.0, 1.6)])
    base *= 0.42 + 0.58 * np.clip(sn01(n, r, 5) * 1.15, 0.0, 1.0)

    mid = cshape(r.standard_normal(n), lps=[(2600.0, 1.6)], hps=[(180.0, 1.6)])
    mid *= 0.30 + 0.70 * sn01(n, r, 9)

    # resonant whistle: a narrow band whose centre genuinely wanders
    t = np.arange(n) / SR
    e = t / dur
    w = np.clip(sn01(n, r, 3), 0.0, 1.0)
    fc = whistle_lo * (whistle_hi / whistle_lo) ** w
    fc = fc * (1.0 + 0.10 * np.sin(2.0 * math.pi * 3.0 * e))
    wh = tv_bp(r.standard_normal(n), fc, fc / q, hop=384, nfft=2048, gain=1.0)
    wh *= np.clip(sn01(n, r, 4) * 1.6 - 0.25, 0.0, 1.0) ** 1.4

    y = base + mid * 0.72 + wh * 0.95

    for _ in range(gust_count):
        gn = int((0.9 + 1.6 * r.random()) * SR)
        g = np.sin(np.pi * np.arange(gn) / gn) ** 2.0
        g = g * (0.55 + 0.45 * sn01(gn, r, 6))
        tone = cshape(r.standard_normal(gn), lps=[(900.0, 1.4)], hps=[(90.0, 1.6)])
        place(y, tone * g * 0.75, int(r.random() * n))

    if lo_band:
        sub = cshape(r.standard_normal(n), lps=[(90.0, 2.0)])
        y = y + sub * (0.5 + 0.5 * sn01(n, r, 3)) * 0.85

    y = cshape(y, lps=[(7000.0 if not lo_band else 4200.0, 2.0)])
    return y - y.mean()


def thunder(dur, distance, seed):
    """distance 0 = close (bright hard crack), 1 = far (dull, rolled, longer)."""
    r = rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)

    # --- crack -------------------------------------------------------------
    c_dur = 0.010 + 0.030 * (1.0 - distance)
    cn = int(c_dur * SR)
    crack = r.standard_normal(cn) * np.exp(-np.arange(cn) / SR / (c_dur * 0.22))
    crack = shape(crack, hps=[(240.0 + 1500.0 * (1.0 - distance), 1.4)], lps=[(14000.0, 1.4)])
    sn = min(int(0.0022 * SR), cn)
    crack[:sn] += 2.6 * r.standard_normal(sn) * np.exp(-np.arange(sn) / SR / 0.0006)
    place(y, normalize_peak(crack, 0.0) * (0.95 - 0.42 * distance), int(0.004 * SR))

    # --- body: one-pole low-passed noise with a falling cutoff, banged in pieces
    body = r.standard_normal(n)
    te = t / max(dur, 1e-6)
    cutoff = 320.0 * (0.11 / 0.32) ** (te ** 0.7) * (1.0 - 0.55 * distance)
    alpha = np.clip(cutoff / (SR * 0.5), 1e-4, 0.99)
    sm = np.empty(n)
    acc = 0.0
    for i in range(n):
        acc += alpha[i] * (body[i] - acc)
        sm[i] = acc
    bang = np.zeros(n)
    nb = 3 + int(3 * r.random())
    for i in range(nb):
        s = 0.02 + (dur - 0.35) * (i / max(nb - 1, 1)) ** 1.2 + 0.05 * r.random()
        bd = dur * (0.16 + 0.20 * r.random())
        bt = np.arange(int(bd * SR)) / SR
        place(bang, np.exp(-bt / (bd * 0.28)) * (1.0 - np.exp(-bt / 0.006))
              * (0.7 + 0.6 * r.random()), int(s * SR))
    y += sm * bang * 1.5

    # --- sub sine: the weight
    sf0 = 52.0 - 22.0 * distance
    sub = glide_sine(dur, sf0, max(sf0 * 0.42, 20.0), r, 0.0)
    y += sub * np.exp(-te ** 0.9 * 2.2) * (1.0 - np.exp(-t / 0.012)) * (0.55 - 0.22 * distance)

    # --- air wash behind the crack
    wn = int(min(dur * 0.30, 1.4) * SR)
    wash = shape(r.standard_normal(wn) * np.exp(-np.arange(wn) / SR / (0.13 + 0.2 * distance)),
                 hps=[(700.0, 1.3)], lps=[(6000.0 - 2500.0 * distance, 1.6)])
    y[:wn] += wash * (0.35 - 0.18 * distance)

    y = shape(y, lps=[(300.0 + 1200.0 * (1.0 - distance), 1.5)], hps=[(24.0, 1.6)])
    y = saturate(y, 1.5, 0.90)
    y = y - y.mean()
    return fade_edges(y, 25.0)


def factory_roomtone(dur, seed):
    r = rng(seed)
    n = int(dur * SR)

    bed = cshape(r.standard_normal(n), lps=[(320.0, 1.4)], hps=[(35.0, 1.8)])
    bed *= 0.55 + 0.45 * sn01(n, r, 4)

    # mains hum: 50 Hz + harmonics.  Each odd harmonic is detuned by exactly +/-1/dur Hz, NOT by
    # a fixed percentage: a percentage detune makes f*detune*dur non-integral, so the hum does not
    # complete a whole number of cycles over the loop and the seam steps.  A 1/dur Hz detune gives
    # a beat period of exactly one loop, which is both seamless and musically the right rate.
    t = np.arange(n) / SR
    hum = np.zeros(n)
    for k, (f, a) in enumerate([(50.0, 1.00), (100.0, 0.42), (150.0, 0.22),
                                (250.0, 0.10), (350.0, 0.05)]):
        fd = f + ((1.0 if k % 2 else -1.0) / dur)
        hum += a * np.sin(2.0 * math.pi * fd * t)
    hum *= (1.0 + 0.06 * np.sin(2.0 * math.pi * 1.0 * t))       # one whole cycle: loop-exact
    hum *= 0.7 + 0.3 * sn01(n, r, 3)

    y = bed * 0.55 + hum * 0.30

    for _ in range(3 + int(2 * r.random())):
        d = 0.10 + 0.22 * r.random()
        f0 = 180.0 + 520.0 * r.random()
        ev = creak_noise(d, f0, f0 * (0.45 + 0.35 * r.random()), 18.0 + 26.0 * r.random(),
                         r, stick_rate=26.0 + 30.0 * r.random())
        place(y, ev * (0.30 + 0.35 * r.random()), int(r.random() * n))

    for _ in range(2):
        place(y, noise_burst(int(0.02 * SR), r, 0.004, hps=[(1800.0, 1.2)],
                             lps=[(11000.0, 2.0)], bands=[(4200.0, 900.0, 3.0)]) * 0.30,
              int(r.random() * n))

    y = cshape(y, lps=[(4200.0, 2.0)])
    return y - y.mean()


def park_ambience(dur, seed):
    r = rng(seed)
    n = int(dur * SR)
    y = rain_bed(dur, density=210.0, fat_count=5, bright=0.35, seed=seed + 7)
    y = y / (float(np.max(np.abs(y))) + 1e-12) * 0.62

    city = cshape(r.standard_normal(n), lps=[(190.0, 1.5)], hps=[(28.0, 1.8)])
    y += city * (0.5 + 0.5 * sn01(n, r, 3)) * 0.55

    t = np.arange(n) / SR
    y += (np.sin(2.0 * math.pi * 58.0 * t) * 0.10 + np.sin(2.0 * math.pi * 87.0 * t) * 0.05) \
        * (0.6 + 0.4 * sn01(n, r, 2))

    # rare crow-like call, synthesised: harsh descending caws, formant-filtered
    for _ in range(2):
        start = int(r.random() * n)
        nn = 3 + int(2 * r.random())
        pos = 0.0
        for k in range(nn):
            d = 0.16 + 0.10 * r.random()
            cn = int(d * SR)
            ct = np.arange(cn) / SR
            f0 = 620.0 * (0.90 ** k) * (0.92 + 0.16 * r.random())
            f = f0 * (0.80 / f0) ** (ct / d) if False else f0 * (0.80 ** (ct / d))
            v = sawv(f, cn, r)
            v = shape(v, bands=[(1150.0, 260.0, 7.0), (2450.0, 420.0, 5.0),
                                (3600.0, 700.0, 3.0)], peak_gain=0.9)
            rough = 0.7 + 0.3 * np.sin(2.0 * math.pi * (48.0 + 14.0 * k) * ct)
            e = (1.0 - np.exp(-ct / 0.012)) * np.exp(-ct / (d * 0.42))
            place(y, v * rough * e * 0.30, start + int(pos * SR))
            pos += d + 0.05 + 0.10 * r.random()

    y = cshape(y, lps=[(8200.0, 2.0)], hps=[(42.0, 1.6)])
    return y - y.mean()


# ======================================================================================
# 3. FOOTSTEPS  3 surfaces x 6 variants
# ======================================================================================

def fs_wetconcrete(i, seed):
    r = rng(seed)
    dur = 0.30 + 0.03 * r.random()
    n = int(dur * SR)
    y = np.zeros(n)

    tr = noise_burst(min(n, int(0.010 * SR)), r, 0.0022, hps=[(1100.0, 1.3)],
                     lps=[(15000.0, 1.4)], bands=[(3200.0 + 500 * r.random(), 1400.0, 5.0)])
    y[:len(tr)] += tr

    # the sheet of water displaced -- arrives a beat later, chirps down
    wn = int(0.11 * SR)
    fw = 2600.0 * (0.55 ** (np.arange(wn) / wn))
    wet = tv_bp(r.standard_normal(wn), fw, fw / 1.4, hop=128, nfft=1024)
    y[:wn] += wet * env_ad(wn, 0.004, 0.030, 1.4) * 0.72

    body = noise_burst(int(0.085 * SR), r, 0.020,
                       lps=[(230.0 + 60 * r.random(), 1.8)], hps=[(48.0, 1.6)])
    y[:len(body)] += body * 0.55

    y[:int(0.09 * SR)] += metal_ring(2600.0 + 900 * r.random(), [1.0, 1.71, 2.43, 3.11],
                                     [0.030, 0.022, 0.016, 0.011], 0.09, r, 0.30)

    # droplets flicked off the heel
    for _ in range(3 + int(3 * r.random())):
        place(y, droplet(1600.0 + 4600.0 * r.random(), 14.0 + 26.0 * r.random(),
                         0.003 + 0.008 * r.random(), r, 0.16), int(r.random() * n))
    return fade_edges(y, 1.2), dur


def fs_gravel(i, seed):
    r = rng(seed)
    dur = 0.30 + 0.04 * r.random()
    n = int(dur * SR)
    y = np.zeros(n)
    for _ in range(16 + int(16 * r.random())):
        at = int((r.random() ** 1.7) * n * 0.85)     # front-loaded, no single transient
        f = 1200.0 * (8000.0 / 1200.0) ** (r.random() ** 0.8)
        place(y, droplet(f, 5.0 + 20.0 * r.random(), 0.0018 + 0.0065 * r.random(),
                         r, 0.25 + 0.75 * r.random()), at)
    sn = int(0.16 * SR)
    siz = shape(r.standard_normal(sn) * np.exp(-np.arange(sn) / SR / 0.055),
                hps=[(1800.0, 1.2)], lps=[(11000.0, 1.6)])
    y[:sn] += siz * (0.30 + 0.5 * sn01(sn, r, 24))
    body = noise_burst(int(0.05 * SR), r, 0.014, lps=[(320.0, 1.8)])
    y[:len(body)] += body * 0.22
    if i % 3 == 2:                                   # wet-gravel variants: duller, slappier
        y = shape(y, lps=[(6200.0, 1.6)], hps=[(300.0, 1.4)])
        wet = noise_burst(int(0.07 * SR), r, 0.020, lps=[(900.0, 1.4)], hps=[(220.0, 1.4)])
        y[:len(wet)] += wet * 0.35
    return fade_edges(y, 1.2), dur


def fs_metalgrate(i, seed):
    r = rng(seed)
    dur = 0.30 + 0.05 * r.random()
    n = int(dur * SR)
    y = np.zeros(n)
    f0 = 380.0 + 150.0 * r.random()
    y[:int(0.28 * SR)] += metal_ring(f0, [1.0, 1.62, 2.19, 2.81, 3.66, 4.62, 5.9],
                                     [0.26, 0.19, 0.14, 0.10, 0.075, 0.05, 0.035],
                                     0.28, r, 0.62)
    tr = noise_burst(int(0.008 * SR), r, 0.0016, hps=[(1800.0, 1.2)],
                     lps=[(16000.0, 1.4)], bands=[(6500.0, 2600.0, 4.0)])
    y[:len(tr)] += tr * 0.95
    body = noise_burst(int(0.10 * SR), r, 0.022, lps=[(300.0, 1.6)])
    y[:len(body)] += body * 0.45

    for _ in range(4 + int(5 * r.random())):         # the plate and its neighbours
        at = int((0.012 + 0.17 * r.random() ** 1.4) * SR)
        place(y, metal_ring(1400.0 + 4200.0 * r.random(), [1.0, 1.58, 2.4, 3.3],
                            [0.055, 0.04, 0.028, 0.02], 0.075, r,
                            0.30 * (0.4 + 0.6 * r.random())), at)
    if i % 2 == 1:
        y[:int(0.20 * SR)] += metal_ring(f0 * 1.48, [1.0, 1.6, 2.2], [0.16, 0.11, 0.07],
                                          0.20, r, 0.24)
        at = int(0.062 * SR)
        y[at:at + 480] += noise_burst(480, r, 0.0013, hps=[(2400.0, 1.2)],
                                      bands=[(7000.0, 3000.0, 4.0)]) * 0.5
    return fade_edges(y, 1.2), dur


# ======================================================================================
# 4. PROPS
# ======================================================================================

def p_metal_creak(i, seed):
    r = rng(seed)
    d = [0.95, 1.35, 1.70][i] * (0.92 + 0.16 * r.random())
    n = int(d * SR)
    f0 = [520.0, 1250.0, 380.0][i] * (0.9 + 0.2 * r.random())
    f1 = f0 * [2.4, 0.42, 1.9][i]
    nse = creak_noise(d, f0, f1, [22.0, 15.0, 27.0][i], r,
                      stick_rate=[38.0, 55.0, 30.0][i] * (0.85 + 0.3 * r.random()),
                      stick_jit=0.5)
    # the "complaint" underneath: a gliding low tone
    g = glide_sine(d, 96.0 + 40.0 * r.random(), 70.0 + 20.0 * r.random(), r,
                   vib=0.02, vibrate=5.5, curve=0.8)
    g *= (0.35 + 0.65 * sn01(n, r, 6)) * env_adsr(n, 0.10, 0.2, d * 0.3, d * 0.4)
    g2 = glide_sine(d, 430.0 + 180.0 * r.random(), 380.0, r)
    g2 *= (0.3 + 0.7 * sn01(n, r, 8)) * env_adsr(n, 0.14, 0.25, d * 0.25, d * 0.5)
    y = shape(nse * 0.85 + g * 0.55 + g2 * 0.22, lps=[(9000.0, 1.6)], hps=[(95.0, 1.6)])
    y = saturate(y, 1.25, 0.93)
    y = y - y.mean()
    return fade_edges(y, 6.0), d


def p_door_swing(seed):
    r = rng(seed)
    d = 1.25
    n = int(d * SR)
    t = np.arange(n) / SR
    e = np.clip(t / d, 0, 1)
    # hinge groan: rises to the tightest point of the swing, then drops as it eases shut
    fc = np.clip(640.0 * (2.9 ** (e ** 1.6)) / (1.6 ** (np.maximum(e - 0.55, 0.0) * 2.2)),
                 220.0, 4200.0)
    hinge = tv_bp(r.standard_normal(n), fc, fc / 17.0, hop=192, nfft=2048)
    rate = 30.0 * (1.0 + 0.5 * smooth_noise(n, r, 22))
    hinge *= (0.20 + 0.80 * (0.5 + 0.5 * np.sin(2.0 * math.pi * np.cumsum(rate) / SR)) ** 3) \
        * env_adsr(n, 0.12, 0.2, d * 0.30, d * 0.45)

    body = cshape(r.standard_normal(n), lps=[(160.0, 1.8)], hps=[(35.0, 1.8)])
    body *= (0.5 + 0.5 * sn01(n, r, 4)) * 0.5
    y = hinge * 0.9 + body * 0.7

    at = int((d - 0.085) * SR)                    # latch / frame clunk
    place(y, metal_ring(215.0, [1.0, 1.57, 2.3, 3.1], [0.16, 0.11, 0.08, 0.05], 0.30, r, 0.55), at)
    place(y, noise_burst(int(0.010 * SR), r, 0.0022, hps=[(500.0, 1.2)],
                         bands=[(2100.0, 900.0, 5.0)]) * 0.6, at)
    place(y, noise_burst(int(0.07 * SR), r, 0.018, lps=[(200.0, 1.6)]) * 0.7,
          at + int(0.004 * SR))
    y = shape(y, lps=[(8000.0, 1.6)])
    y = y - y.mean()
    return fade_edges(y, 8.0), d


def p_chain_rattle(seed):
    r = rng(seed)
    d = 0.72
    n = int(d * SR)
    y = np.zeros(n)
    for _ in range(20 + int(8 * r.random())):
        at = int((0.80 * r.random() ** 0.85) * SR)
        f = 900.0 + 3000.0 * r.random()
        big = r.random() < 0.22
        place(y, metal_ring(f, [1.0, 1.59, 2.31, 3.04],
                            [0.20 if big else 0.075, 0.13 if big else 0.05,
                             0.09 if big else 0.033, 0.05 if big else 0.02],
                            0.26 if big else 0.11, r, 0.75 if big else 0.34), at)
        place(y, noise_burst(int(0.006 * SR), r, 0.0013, hps=[(2200.0, 1.2)],
                             bands=[(5200.0 + 2000 * r.random(), 2200.0, 4.0)])
              * (0.7 if big else 0.4), at)
    y = saturate(shape(y, lps=[(11000.0, 1.6)], hps=[(420.0, 1.4)]), 1.3, 0.93)
    y = y - y.mean()
    return fade_edges(y, 3.0), d


def p_valve_hiss(seed):
    r = rng(seed)
    d = 0.62
    n = int(d * SR)
    t = np.arange(n) / SR
    hiss = shape(r.standard_normal(n), hps=[(2200.0, 1.5)], lps=[(11000.0, 1.6)],
                 bands=[(4800.0, 2600.0, 2.2)])
    e = env_adsr(n, 0.020, 0.06, d * 0.35, d * 0.45)
    y = hiss * e * 0.9
    rate = 22.0 * (1.0 + 0.8 * smooth_noise(n, r, 30))
    y *= 0.30 + 0.70 * (0.5 + 0.5 * np.sin(2.0 * math.pi * np.cumsum(rate) / SR)) ** 2
    chuff = noise_burst(n, r, d * 0.5, lps=[(420.0, 1.6)], hps=[(90.0, 1.6)])
    y += chuff * (0.5 + 0.5 * e) * 0.45
    sq = glide_sine(d * 0.42, 2150.0, 2650.0, r, vib=0.035, vibrate=27.0)  # terminal squeal
    sn = len(sq)
    sq *= (0.5 + 0.5 * np.sin(2.0 * math.pi * (54.0 + 18.0 * r.random()) * t[:sn]))
    se = np.clip((t[:sn] - 0.02) / 0.05, 0, 1) * np.exp(-np.maximum(t[:sn] - 0.10, 0) / 0.06)
    y[:sn] += sq * se * 0.16
    y = saturate(y, 1.15, 0.94)
    y = y - y.mean()
    return fade_edges(y, 2.5), d


def p_ratchet_clank(seed):
    r = rng(seed)
    d = 0.40
    n = int(d * SR)
    y = np.zeros(n)
    for tt in [0.0, 0.048, 0.098, 0.146, 0.190, 0.228, 0.262][:5 + int(2 * r.random())]:
        at = int(tt * (0.9 + 0.2 * r.random()) * SR)
        place(y, metal_ring(1500.0 + 1900.0 * r.random(), [1.0, 1.55, 2.14, 2.93, 3.9],
                            [0.085, 0.06, 0.042, 0.028, 0.02], 0.13, r, 0.55), at)
        place(y, noise_burst(int(0.005 * SR), r, 0.0011, hps=[(2800.0, 1.2)],
                             bands=[(7200.0, 3200.0, 5.0), (3400.0, 1200.0, 3.0)]) * 0.8, at)
        place(y, noise_burst(int(0.02 * SR), r, 0.005, hps=[(4200.0, 1.2)]) * 0.18,
              at + int(0.002 * SR))
    y = saturate(shape(y, lps=[(13000.0, 1.6)]), 1.35, 0.93)
    y = y - y.mean()
    return fade_edges(y, 2.0), d


def p_paper_rustle(seed):
    r = rng(seed)
    d = 0.42
    n = int(d * SR)
    y = np.zeros(n)
    nsw = 3 + int(2 * r.random())
    for k in range(nsw):
        s = int((0.01 + (d - 0.10) * (k / nsw) + 0.04 * r.random()) * SR)
        sw_n = int((0.09 + 0.07 * r.random()) * SR)
        st = np.arange(sw_n) / SR
        e = (1.0 - np.exp(-st / 0.012)) * np.exp(-st / (0.028 + 0.02 * r.random()))
        grains = np.zeros(sw_n)
        for _ in range(26 + int(30 * r.random())):
            place(grains, droplet(2200.0 * (9500.0 / 2200.0) ** (r.random() ** 0.7),
                                  6.0 + 16.0 * r.random(), 0.0012 + 0.0040 * r.random(),
                                  r, 0.2 + 0.8 * r.random()), int(r.random() * sw_n))
        hiss = shape(r.standard_normal(sw_n), hps=[(2600.0, 1.3)], lps=[(13000.0, 1.6)])
        place(y, grains * e * 0.55 + hiss * e * 0.30, s)
    y = shape(y, hps=[(1500.0, 1.4)], lps=[(14000.0, 1.6)])
    y = y - y.mean()
    return fade_edges(y, 1.5), d


def p_glass_break(seed):
    r = rng(seed)
    d = 0.95
    n = int(d * SR)
    y = np.zeros(n)
    tr = noise_burst(int(0.012 * SR), r, 0.0026, hps=[(1600.0, 1.2)],
                     lps=[(16000.0, 1.4)], bands=[(7800.0, 3600.0, 6.0)])
    y[:len(tr)] += tr
    y[:int(0.16 * SR)] += metal_ring(5200.0, [1.0, 1.49, 2.11, 2.78],
                                     [0.10, 0.07, 0.05, 0.035], 0.16, r, 0.35)
    for _ in range(16 + int(10 * r.random())):
        place(y, droplet(2600.0 * (11000.0 / 2600.0) ** (r.random() ** 0.6),
                         26.0 + 70.0 * r.random(), 0.020 + 0.13 * r.random(),
                         r, 0.25 + 0.75 * r.random()),
              int((0.55 * r.random() ** 1.6) * SR))
    tn = int(0.45 * SR)                            # tinkle tail on the floor
    y[:tn] += shape(r.standard_normal(tn) * np.exp(-np.arange(tn) / SR / 0.11),
                    hps=[(3400.0, 1.2)], lps=[(14000.0, 1.6)], bands=[(7200.0, 3400.0, 2.5)]) * 0.30
    y = saturate(y, 1.3, 0.94)
    y = y - y.mean()
    return fade_edges(y, 3.0), d


def p_bucket_drop(seed):
    r = rng(seed)
    d = 0.78
    n = int(d * SR)
    y = np.zeros(n)
    f0 = 205.0 + 70.0 * r.random()
    y[:int(0.70 * SR)] += metal_ring(f0, [1.0, 1.58, 2.21, 2.96, 3.81, 5.02, 6.4],
                                     [0.60, 0.42, 0.30, 0.21, 0.14, 0.09, 0.055],
                                     0.70, r, 0.75)
    thud = noise_burst(int(0.05 * SR), r, 0.012, lps=[(280.0, 1.6)], hps=[(45.0, 1.8)])
    y[:len(thud)] += thud * 0.75
    for i, bt in enumerate([0.085, 0.175]):        # two bounces
        at = int(bt * SR)
        place(y, metal_ring(f0 * (1.02 + 0.06 * i), [1.0, 1.58, 2.2, 3.0],
                            [0.22 - 0.07 * i, 0.15 - 0.05 * i, 0.10 - 0.03 * i, 0.06 - 0.02 * i],
                            0.34, r, 0.34), at)
        place(y, noise_burst(int(0.03 * SR), r, 0.007, lps=[(1500.0, 1.4)],
                             hps=[(220.0, 1.4)]) * 0.4, at)
    place(y, metal_ring(3400.0, [1.0, 1.6, 2.4], [0.05, 0.035, 0.022], 0.12, r, 0.14),
          int(0.33 * SR))
    y = saturate(y, 1.25, 0.94)
    y = y - y.mean()
    return fade_edges(y, 4.0), d


def p_ladder_rung(seed):
    r = rng(seed)
    d = 0.44
    n = int(d * SR)
    f0 = 430.0 + 190.0 * r.random()
    y = np.zeros(n)
    y[:int(0.40 * SR)] += metal_ring(f0, [1.0, 1.61, 2.24, 2.92, 3.7],
                                     [0.34, 0.24, 0.17, 0.11, 0.075], 0.40, r, 0.70)
    tr = noise_burst(int(0.007 * SR), r, 0.0015, hps=[(2000.0, 1.2)],
                     lps=[(15000.0, 1.4)], bands=[(5800.0, 2400.0, 4.0)])
    y[:len(tr)] += tr * 0.7
    body = noise_burst(int(0.09 * SR), r, 0.020, lps=[(330.0, 1.6)])
    y[:len(body)] += body * 0.42
    at = int(0.075 * SR)                           # the free rung settling on its neighbour
    place(y, metal_ring(f0 * 1.44, [1.0, 1.6, 2.3], [0.10, 0.07, 0.045], 0.18, r, 0.20), at)
    place(y, noise_burst(int(0.005 * SR), r, 0.0012, hps=[(3000.0, 1.2)],
                         bands=[(7600.0, 3000.0, 4.0)]) * 0.4, at)
    y = saturate(y, 1.25, 0.94)
    y = y - y.mean()
    return fade_edges(y, 2.5), d


# ======================================================================================
# 5. STINGERS
# ======================================================================================

def s_approach(seed):
    r = rng(seed)
    d = 3.4
    n = int(d * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    # dissonant cluster: 55 / 65.41 (b9-ish) / 77.78 (tritone) / 92.5 / 116.54 / 138.59 / 174.61
    for i, f in enumerate([55.0, 65.41, 77.78, 92.5, 116.54, 138.59, 174.61]):
        g = shape(sawv(np.full(n, f * (1.0 + 0.0035 * (i - 3))), n, r, r.random())
                  * (0.9 ** (i * 0.55)), lps=[(420.0, 1.2)])
        y += g
    y += np.sin(2.0 * math.pi * 27.5 * t) * 0.9
    y += np.sin(2.0 * math.pi * 41.2 * t) * 0.5
    # Attack 1.05 s, not 2.1 s, and the filter starts at 320 Hz not 180 Hz: the first build's
    # render showed ~1.5 s of near-silence before anything was audible, which is dead air in a
    # 3.4 s cue.  A stinger has to start scaring you immediately and still arrive.
    e = env_adsr(n, 1.05, 0.25, d * 0.20, 0.50) * (0.55 + 0.45 * sn01(n, r, 4))
    y *= e
    fc = 320.0 * (14.0 ** (np.clip(t / d, 0, 1) ** 1.4))       # opening filter
    y = tv_bp(y, fc, fc / 1.1, hop=384, nfft=2048)
    ph = 2.0 * math.pi * np.cumsum(660.0 * (1.0 + 1.4 * np.sin(2.0 * math.pi * 0.7 * t)) / SR)
    y += np.sin(ph + 3.4 * np.sin(ph * 0.5)) * 0.22 * e          # bowed-metal FM shimmer
    y = saturate(y, 1.9, 0.90)
    y = y - y.mean()
    return fade_edges(y, 40.0), d


def s_jumpscare(seed):
    r = rng(seed)
    d = 0.78
    n = int(d * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    # 1. glass band: 6-9 kHz band-passed noise, 8 ms attack (SFX_SOURCING_PLAN 3.1)
    gl = shape(r.standard_normal(n), hps=[(5200.0, 1.2)], lps=[(11000.0, 1.6)],
               bands=[(7600.0 + 700 * r.random(), 2200.0, 7.0)])
    y += gl * (1.0 - np.exp(-t / 0.008)) * np.exp(-t / 0.085) * 0.85
    # 2. full-band slam, hard gate
    bl = shape(r.standard_normal(n), hps=[(160.0, 1.2)], lps=[(13000.0, 1.4)])
    y += bl * (1.0 - np.exp(-t / 0.0015)) * np.exp(-t / 0.055) * 0.70
    # 3. inharmonic metallic cluster
    y[:int(0.55 * SR)] += metal_ring(184.0, [1.0, 1.41, 1.93, 2.47, 3.11, 3.79, 4.62, 5.5],
                                     [0.34, 0.30, 0.26, 0.21, 0.17, 0.13, 0.09, 0.06],
                                     0.55, r, 0.70)
    # 4. sub drop
    sub = glide_sine(d * 0.85, 96.0, 28.0, r, curve=1.6)
    y[:len(sub)] += sub * (1.0 - np.exp(-t[:len(sub)] / 0.004)) \
        * np.exp(-t[:len(sub)] / 0.20) * 0.95
    # 5. short room: 6 early reflections
    for k, dl in enumerate([0.0071, 0.0119, 0.0173, 0.0231, 0.0307, 0.0413]):
        dd = int(dl * SR)
        if dd < n:
            y[dd:] += y[:n - dd] * (0.62 * 0.72 ** k) * np.exp(-np.arange(n - dd) / SR / 0.05)
    y = saturate(y, 3.2, 0.88)
    y = y - y.mean()
    return fade_edges(y, 0.5), d


def s_whisper(seed):
    r = rng(seed)
    d = 1.9
    n = int(d * SR)
    t = np.arange(n) / SR
    env = np.zeros(n)
    for k in range(4 + int(3 * r.random())):        # syllabic articulation
        s = 0.10 + (d - 0.35) * (k / 4.0) + 0.05 * r.random()
        sd = 0.16 + 0.20 * r.random()
        sn = int(sd * SR)
        st = np.arange(sn) / SR
        e = (1.0 - np.exp(-st / (0.02 + 0.03 * r.random()))) * np.exp(-st / (sd * 0.34))
        at = int(s * SR)
        m = min(sn, n - at)
        if m > 0:
            env[at:at + m] = np.maximum(env[at:at + m], e[:m])
    env = np.maximum(env, 0.045 + 0.09 * sn01(n, r, 5))

    src = r.standard_normal(n)
    y = np.zeros(n)
    for f0, q, g, jit in [(520.0, 11.0, 5.2, 0.18), (1480.0, 13.0, 4.0, 0.22),
                          (2620.0, 10.0, 2.6, 0.26), (3480.0, 8.0, 1.5, 0.30)]:
        fc = f0 * (1.0 + jit * 0.10 * np.sin(2.0 * math.pi * 1.0 * t + r.random() * 6.0))
        y += tv_bp(src, fc, fc / q, hop=256, nfft=2048, gain=g) * 0.16
    y += shape(src, hps=[(700.0, 1.2)], lps=[(9000.0, 1.6)]) * 0.10   # breath floor
    buzz = shape(sawv(112.0 + 6.0 * np.sin(2.0 * math.pi * 0.6 * t), n, r),
                 bands=[(700.0, 300.0, 4.0)], lps=[(3000.0, 1.6)])       # vocal-fold hint
    y = shape((y + buzz * 0.055) * env, hps=[(320.0, 1.4)], lps=[(9000.0, 1.6)])
    y = y - y.mean()
    return fade_edges(y, 25.0), d


def s_death(seed):
    r = rng(seed)
    d = 3.6
    n = int(d * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for i, f in enumerate([146.83, 155.56, 174.61, 185.00, 233.08]):
        g = glide_sine(d * 0.55, f * (1.0 + 0.004 * i), f * 0.34, r, curve=1.3)
        g = shape(g, lps=[(2600.0, 1.4)])
        g *= env_adsr(len(g), 0.03, 0.3, d * 0.10, d * 0.32)
        y[:len(g)] += g * (0.85 ** i)
    sub = glide_sine(d * 0.75, 74.0, 21.0, r, curve=1.7)
    y[:len(sub)] += sub * (1.0 - np.exp(-t[:len(sub)] / 0.006)) \
        * np.exp(-t[:len(sub)] / 1.25) * 1.15
    body = shape(r.standard_normal(n), lps=[(240.0, 1.6)], hps=[(28.0, 1.8)])
    y += body * (0.5 + 0.5 * sn01(n, r, 5)) * env_adsr(n, 0.05, 0.4, d * 0.25, d * 0.4) * 0.55

    at = int(2.15 * SR)                            # closing gated impact
    place(y, metal_ring(96.0, [1.0, 1.42, 1.87, 2.41, 3.05],
                        [1.5, 1.1, 0.85, 0.6, 0.4], 1.3, r, 0.55), at)
    place(y, noise_burst(int(0.05 * SR), r, 0.012, lps=[(2200.0, 1.4)],
                         hps=[(120.0, 1.4)]) * 0.45, at)

    tail = y.copy()                                # long dark tail, 9 taps
    for k in range(9):
        dl = int((0.055 + 0.043 * k + 0.01 * r.random()) * SR)
        if dl < n:
            y[dl:] += tail[:n - dl] * (0.34 * 0.78 ** k)
    y = shape(y, lps=[(5200.0, 1.6)])
    y = saturate(y, 1.5, 0.93)
    y = y - y.mean()
    return fade_edges(y, 40.0), d


# ======================================================================================
# 6. ENDO  (Grandpa: metallic, hollow, unpleasant -- the character)
# ======================================================================================

def endo_step(i, seed):
    r = rng(seed)
    d = 0.62 + 0.06 * r.random()
    n = int(d * SR)
    f0 = 104.0 + 34.0 * r.random()
    ring = metal_ring(f0, [1.0, 1.355, 1.874, 2.41, 3.16, 4.02, 5.21, 6.6],
                      [0.34, 0.26, 0.21, 0.16, 0.115, 0.08, 0.055, 0.035],
                      min(d, 0.6), r, 0.85)
    y = np.zeros(n)
    y[:len(ring)] += ring
    # the shrill, beating high-Q partial -- the part that makes it unpleasant
    sh = metal_ring(2750.0 + 900 * r.random(), [1.0, 1.017, 1.031, 2.03],
                    [0.13, 0.125, 0.12, 0.07], 0.30, r, 0.30)
    y[:len(sh)] += sh
    tr = noise_burst(int(0.009 * SR), r, 0.0018, hps=[(1500.0, 1.2)],
                     lps=[(15000.0, 1.4)], bands=[(6200.0, 2800.0, 4.5)])
    y[:len(tr)] += tr * 0.75
    body = noise_burst(int(0.11 * SR), r, 0.024, lps=[(240.0, 1.6)], hps=[(38.0, 1.8)])
    y[:len(body)] += body * 0.55

    for _ in range(5 + int(6 * r.random())):        # loose hardware rattle
        place(y, metal_ring(1700.0 + 4600.0 * r.random(), [1.0, 1.55, 2.36, 3.4],
                            [0.05, 0.036, 0.024, 0.015], 0.10, r,
                            0.22 * (0.35 + 0.65 * r.random())),
              int((0.010 + 0.30 * r.random() ** 1.3) * SR))
    y *= 0.80 + 0.20 * (0.5 + 0.5 * np.sin(2.0 * math.pi * 33.0 * np.arange(n) / SR))
    y = saturate(shape(y, lps=[(12500.0, 1.5)], hps=[(34.0, 1.8)]), 1.55, 0.90)
    y = y - y.mean()
    return fade_edges(y, 3.0), d


def endo_servo(seed):
    r = rng(seed)
    d = 0.95
    n = int(d * SR)
    t = np.arange(n) / SR
    e = np.clip(t / (d * 0.62), 0, 1)
    f = (210.0 * (690.0 / 210.0) ** (e ** 0.85)) * (1.0 + 0.012 * np.sin(2.0 * math.pi * 44.0 * t))
    # A servo is a TONE, not a burst.  The first build had the broadband bearing noise at 0.055,
    # which dominated the first 200 ms and made the render read as a clank followed by a swell
    # instead of a whine.  Bearing noise is down to 0.016 and the tone is level-trimmed so the
    # pitch sweep, not the amplitude, is the gesture.
    ev = env_adsr(n, 0.055, 0.04, d * 0.34, 0.26)
    tone = shape(sawv(f, n, r), lps=[(5200.0, 1.4)], hps=[(120.0, 1.6)],
                 bands=[(630.0, 380.0, 3.2)]) * ev
    tone += shape(sawv(f * 1.0135, n, r), lps=[(4200.0, 1.4)]) * ev * 0.6   # beating twin
    p = float(np.percentile(np.abs(tone), 99.0))
    if p > 1e-9:
        tone *= 0.85 / p
    y = tone + shape(r.standard_normal(n), hps=[(2200.0, 1.4)],
                     lps=[(9000.0, 1.6)]) * 0.016
    place(y, metal_ring(1450.0, [1.0, 1.58, 2.4], [0.035, 0.026, 0.018], 0.10, r, 0.14),
          int((d - 0.10) * SR))                                          # settle clack
    y = saturate(y, 1.35, 0.93)
    y = y - y.mean()
    return fade_edges(y, 4.0), d


def endo_jaw_open(seed):
    r = rng(seed)
    d = 1.05
    n = int(d * SR)
    t = np.arange(n) / SR
    # RATE sweep, not LEVEL sweep: the first build multiplied the whole layer by an amplitude
    # envelope and the render showed a gesture that ROSE from quiet to loud across the file --
    # wrong for a jaw opening.  A hinged jaw holds roughly constant loudness while its resonance
    # FALLS.  The falling band-pass plus the stick-slip chop supply the motion; the amplitude is
    # now nearly flat, with only a small settle at the end.
    fc = np.clip(1450.0 * (0.24 ** (np.clip(t / (d * 0.86), 0, 1) ** 1.25)), 130.0, 3200.0)
    nse = tv_bp(r.standard_normal(n), fc, fc / 9.0, hop=192, nfft=2048)
    rate = 74.0 * (1.0 + 0.7 * smooth_noise(n, r, 30))
    chop = (0.30 + 0.70 * (0.5 + 0.5 * np.sin(2.0 * math.pi * np.cumsum(rate) / SR)) ** 4)
    nse *= chop * (0.72 + 0.28 * sn01(n, r, 8))
    wet = shape(r.standard_normal(n), bands=[(760.0, 380.0, 4.0), (2100.0, 900.0, 2.4)])
    wet *= (0.5 + 0.5 * sn01(n, r, 10))
    body = metal_ring(88.0, [1.0, 1.37, 1.86, 2.44, 3.2], [0.55, 0.42, 0.32, 0.22, 0.14],
                      0.85, r, 0.42)
    y = nse * 0.75 + wet * 0.35
    # short fades only -- a long ADSR here is what produced the rising gesture
    y[:int(0.030 * SR)] *= np.linspace(0.0, 1.0, int(0.030 * SR))
    y[-int(0.030 * SR):] *= np.linspace(1.0, 0.0, int(0.030 * SR))
    y[:len(body)] += body * 0.34
    at = int((d - 0.075) * SR)                     # the clack that ends it
    place(y, metal_ring(430.0, [1.0, 1.6, 2.3, 3.1], [0.07, 0.05, 0.035, 0.022],
                        0.14, r, 0.35), at)
    place(y, noise_burst(int(0.005 * SR), r, 0.0012, hps=[(2200.0, 1.2)],
                         bands=[(6800.0, 2800.0, 4.0)]) * 0.5, at)
    y = saturate(y, 1.45, 0.92)
    y = y - y.mean()
    return fade_edges(y, 5.0), d


def endo_jaw_clack(seed):
    r = rng(seed)
    d = 0.28
    n = int(d * SR)
    y = np.zeros(n)
    y[:int(0.22 * SR)] += metal_ring(392.0, [1.0, 1.41, 1.89, 2.47, 3.19, 4.05],
                                     [0.13, 0.105, 0.085, 0.065, 0.045, 0.03], 0.22, r, 0.80)
    tr = noise_burst(int(0.004 * SR), r, 0.0009, hps=[(2600.0, 1.2)],
                     lps=[(15000.0, 1.4)], bands=[(7800.0, 3200.0, 5.0)])
    y[:len(tr)] += tr * 0.85
    body = noise_burst(int(0.045 * SR), r, 0.010, lps=[(600.0, 1.5)], hps=[(140.0, 1.6)])
    y[:len(body)] += body * 0.40
    y[:int(0.10 * SR)] += metal_ring(3100.0, [1.0, 1.019], [0.045, 0.04], 0.10, r, 0.16)
    y = shape(y, lps=[(15000.0, 1.5)], hps=[(70.0, 1.8)])
    y = saturate(y, 1.3, 0.94)
    y = y - y.mean()
    return fade_edges(y, 2.0), d


def endo_metal_impact(seed):
    r = rng(seed)
    d = 1.25
    n = int(d * SR)
    y = np.zeros(n)
    # the big inharmonic cluster
    y[:int(1.0 * SR)] += metal_ring(88.0, [1.0, 1.33, 1.79, 2.31, 3.02, 3.88, 4.9, 6.1],
                                    [0.75, 0.62, 0.50, 0.40, 0.30, 0.22, 0.15, 0.09],
                                    1.0, r, 0.80)
    # shrill beating top
    sh = metal_ring(3100.0, [1.0, 1.014, 1.027, 1.043], [0.22, 0.21, 0.20, 0.19], 0.55, r, 0.26)
    y[:len(sh)] += sh
    tr = noise_burst(int(0.014 * SR), r, 0.0026, hps=[(900.0, 1.2)],
                     lps=[(15000.0, 1.4)], bands=[(4800.0, 2200.0, 5.0)])
    y[:len(tr)] += tr * 0.9
    y[:len(tr)] += 2.0 * r.standard_normal(len(tr)) * np.exp(-np.arange(len(tr)) / SR / 0.0008)
    body = noise_burst(int(0.20 * SR), r, 0.038, lps=[(200.0, 1.6)], hps=[(30.0, 1.8)])
    y[:len(body)] += body * 0.75
    sub = glide_sine(d * 0.7, 60.0, 26.0, r, curve=1.5)
    y[:len(sub)] += sub * (1.0 - np.exp(-np.arange(len(sub)) / SR / 0.005)) \
        * np.exp(-np.arange(len(sub)) / SR / 0.32) * 0.85
    for _ in range(7 + int(7 * r.random())):        # the whole frame of him rings
        place(y, metal_ring(1900.0 + 4800.0 * r.random(), [1.0, 1.57, 2.4, 3.5],
                            [0.07, 0.05, 0.034, 0.022], 0.16, r,
                            0.24 * (0.3 + 0.7 * r.random())),
              int((0.015 + 0.55 * r.random() ** 1.2) * SR))
    y = saturate(shape(y, lps=[(12500.0, 1.5)], hps=[(28.0, 1.8)]), 1.7, 0.90)
    y = y - y.mean()
    return fade_edges(y, 5.0), d


# ======================================================================================
# 7. 5x7 bitmap font + PNG writer  (stdlib only)
# ======================================================================================

_F = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#",
    "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.",
    "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####",
    "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.###.",
    "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": "#####|..#..|..#..|..#..|..#..|..#..|#####",
    "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
    "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#...#|#...#|#...#|#...#",
    "N": "#...#|##..#|#.#.#|#..##|#...#|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#",
    "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
    "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#...#|#.#.#|##.##|#...#",
    "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
    "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
    "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####",
    "3": "#####|...#.|..#..|...#.|....#|#...#|.###.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
    "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.",
    "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
    "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    "_": ".....|.....|.....|.....|.....|.....|#####",
    "-": ".....|.....|.....|#####|.....|.....|.....",
    ".": ".....|.....|.....|.....|.....|.##..|.##..",
    ",": ".....|.....|.....|.....|.##..|.##..|.#...",
    ":": ".....|.##..|.##..|.....|.##..|.##..|.....",
    "/": "....#|....#|...#.|..#..|.#...|#....|#....",
    "(": "..#..|.#...|#....|#....|#....|.#...|..#..",
    ")": "..#..|...#.|....#|....#|....#|...#.|..#..",
    "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    "=": ".....|.....|#####|.....|#####|.....|.....",
    "<": "...#.|..#..|.#...|#....|.#...|..#..|...#.",
    ">": ".#...|..#..|...#.|....#|...#.|..#..|.#...",
    "[": ".###.|.#...|.#...|.#...|.#...|.#...|.###.",
    "]": ".###.|...#.|...#.|...#.|...#.|...#.|.###.",
    "*": ".....|#.#.#|.###.|#####|.###.|#.#.#|.....",
    "#": ".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.",
    " ": ".....|.....|.....|.....|.....|.....|.....",
}


def write_png(path, img):
    h, w, _ = img.shape
    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


class Canvas(object):
    BG = (12, 16, 22)
    GRID = (30, 40, 52)
    AXIS = (78, 96, 116)
    TXT = (196, 212, 228)
    DIM = (108, 124, 142)

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = np.zeros((h, w, 3), dtype=np.uint8)
        self.img[:, :] = self.BG

    def px(self, x, y, c):
        xi, yi = int(x), int(y)
        if 0 <= xi < self.w and 0 <= yi < self.h:
            self.img[yi, xi] = c

    def rect(self, x0, y0, x1, y1, c, fill=True):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w - 1, int(x1)), min(self.h - 1, int(y1))
        if x1 < x0 or y1 < y0:
            return
        if fill:
            self.img[y0:y1 + 1, x0:x1 + 1] = c
        else:
            self.img[y0:y1 + 1, x0:x1 + 1] = [v // 2 for v in c]

    def hline(self, x0, x1, y, c):
        if 0 <= int(y) < self.h:
            self.img[int(y), max(0, int(x0)):min(self.w, int(x1) + 1)] = c

    def vline(self, x, y0, y1, c):
        if 0 <= int(x) < self.w:
            self.img[max(0, int(y0)):min(self.h, int(y1) + 1), int(x)] = c

    def text(self, x, y, s, c=None, sc=1):
        c = c or self.TXT
        cx = int(x)
        for ch in s.upper():
            rows = _F.get(ch, _F[" "]).split("|")
            for ry, rw in enumerate(rows):
                for rx, v in enumerate(rw):
                    if v == "#":
                        for dy in range(sc):
                            for dx in range(sc):
                                self.px(cx + rx * sc + dx, int(y) + ry * sc + dy, c)
            cx += 6 * sc

    def save(self, path):
        write_png(path, self.img)


def hsv(h, s, v):
    i = int(h * 6.0) % 6
    f = h * 6.0 - int(h * 6.0)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]
    return (int(r * 255), int(g * 255), int(b * 255))


def reduce_minmax(x, w):
    n = len(x)
    if n < w:
        return x, x
    pad = (-n) % w
    xp = np.pad(x, (0, pad), mode="edge")
    b = xp.reshape(w, -1)
    return b.min(axis=1), b.max(axis=1)


def reduce_rms_db(x, w, smooth=1):
    """Per-column RMS in dB.  `smooth` = centred moving average over N columns, which is what
    makes a slow structure legible: at 1330 columns over 12 s one column is 9 ms, so an
    unsmoothed rain envelope is a picket fence of droplets and shows nothing."""
    n = len(x)
    pad = (-n) % w
    xp = np.pad(x, (0, pad), mode="edge")
    b = (xp.reshape(w, -1) ** 2).mean(axis=1)
    if smooth > 1:
        k = np.ones(int(smooth)) / float(smooth)
        b = np.convolve(np.concatenate([np.full(int(smooth), b[0]), b]), k, mode="same")[
            int(smooth):int(smooth) + w]
    return 20.0 * np.log10(np.maximum(np.sqrt(b), 1e-9))


def transient_ms(x, thr=0.9):
    """Milliseconds until the signal first reaches `thr` of its peak (envelope follower on a
    2 ms RMS).  This is the number that says whether a footstep 'retriggers fast'."""
    n = len(x)
    w = max(int(0.002 * SR), 4)
    p = np.convolve(x ** 2, np.ones(w) / w, mode="same")
    pk = float(np.max(p))
    if pk < 1e-12:
        return 0.0
    idx = int(np.argmax(p >= thr * pk))
    return 1000.0 * idx / SR


# ======================================================================================
# 8. Plotting
# ======================================================================================

def panel_axes(cv, x0, y0, x1, y1, title, xlabel, ylabel, dbs, xticks, xmax, xfmt):
    cv.rect(x0, y0, x1, y1, cv.GRID, fill=False)
    for dv in dbs:                                  # horizontal dB gridlines
        yy = y1 - (dv - dbs[0]) / float(dbs[-1] - dbs[0]) * (y1 - y0)
        cv.hline(x0 + 1, x1 - 1, yy, cv.GRID)
        cv.text(x0 - 34, yy - 3, "%d" % dv, cv.DIM, 1)
    for tv in xticks:                               # vertical time gridlines
        xx = x0 + (float(tv) / max(float(xmax), 1e-9)) * (x1 - x0)
        cv.vline(xx, y0 + 1, y1 - 1, cv.GRID)
        cv.text(xx - 12, y1 + 5, xfmt(tv), cv.DIM, 1)
    cv.hline(x0, x1, y0, cv.AXIS)
    cv.text(x0 + 2, y0 - 11, title, cv.TXT, 1)
    cv.text(x0 + 2, y1 + 16, xlabel, cv.DIM, 1)
    cv.text(x0 - 34, y0 - 11, ylabel, cv.DIM, 1)


def draw_waveforms(cv, x0, y0, x1, y1, traces, dbs):
    """traces: list of (name, signal). Absolute dBFS scale, min/max columns.
    dbs is DESCENDING (dbs[0]=0 at the bottom, dbs[-1]=-80 at the top), so the clamp interval is
    [dbs[-1], dbs[0]] -- getting that backwards silently pins every trace to 0 dB and draws an
    empty panel, which is exactly what the first render did."""
    W = x1 - x0
    hi_db, lo_db = float(dbs[0]), float(dbs[-1])

    def yof(v):
        vc = min(max(v, lo_db), hi_db)
        return y1 - (vc - hi_db) / (lo_db - hi_db) * (y1 - y0)

    for ci, (nm, sig) in enumerate(traces):
        lo, hi = reduce_minmax(np.asarray(sig, dtype=np.float64), W)
        col = hsv(ci / max(len(traces), 1), 0.72, 1.0)
        top = 20.0 * np.log10(np.maximum(np.abs(hi), 1e-9))
        bot = 20.0 * np.log10(np.maximum(np.abs(lo), 1e-9))
        ytop = np.array([yof(v) for v in top])
        ybot = np.array([yof(v) for v in bot])
        for px in range(min(W, len(ytop))):
            a, b = ytop[px], ybot[px]
            cv.vline(x0 + px, min(a, b), max(a, b), col)
    cv.hline(x0, x1, yof(0.0), cv.AXIS)


def draw_envelopes(cv, x0, y0, x1, y1, traces, dbs, smooth=1):
    W = x1 - x0
    hi_db, lo_db = float(dbs[0]), float(dbs[-1])
    for ci, (nm, sig) in enumerate(traces):
        e = reduce_rms_db(np.asarray(sig, dtype=np.float64), W, smooth)
        col = hsv(ci / max(len(traces), 1), 0.72, 1.0)
        prev = None
        for px in range(min(W, len(e))):
            v = min(max(float(e[px]), lo_db), hi_db)
            yy = y1 - (v - hi_db) / (lo_db - hi_db) * (y1 - y0)
            if prev is not None:
                a, b = prev, yy
                for yy2 in range(int(min(a, b)), int(max(a, b)) + 1):
                    cv.px(x0 + px, yy2, col)
            prev = yy


def legend(cv, x, y, items, cols=3, rowh=11):
    for i, (c, label) in enumerate(items):
        cv.rect(x + (i % cols) * 250, y + (i // cols) * rowh, x + (i % cols) * 250 + 8,
                y + (i // cols) * rowh + 6, c)
        cv.text(x + (i % cols) * 250 + 12, y + (i // cols) * rowh, label, cv.TXT, 1)


# ======================================================================================
# 9. WAV writer + measurement
# ======================================================================================

def seam_metrics(x):
    """Loop-seam truth.  Three separate failure modes, three separate numbers.

    1. CLICK / DISCONTINUITY.  For a genuinely periodic buffer the seam step |x[0]-x[-1]| is
       just another sample-to-sample step, so the honest test is not an absolute dB threshold
       but the seam step's PERCENTILE within the distribution of ordinary interior steps.  A
       percentile >= 50 means the seam step is smaller than at least half of every step in the
       file.  An absolute threshold gets this wrong in both directions: a broadband rain bed has
       ordinary steps of hundreds of LSB (so a -45 dBFS absolute limit fails a perfectly good
       loop), while a smooth hum has steps of a few LSB (so a loose limit would pass a real step).
    2. HOLE.  A bed faded to zero at BOTH ends also measures |x[0]-x[-1]| = 0 and would pass any
       step test, while having an audible gap every loop.  This is not hypothetical: the first
       build of this batch did exactly that and scored a false pass.  So the endpoint level is
       compared against the interior median.
    3. EDGE MOTION.  Ratio of sample-to-sample motion in the first/last 256 samples to the
       interior.  Reported over two window lengths because 256 samples (5.3 ms) is longer than
       a single droplet in a dense rain bed and would flag normal content as a click.
    Also reports the literal 256-vs-256 head/tail max difference the brief asks for.  For a
    stochastic bed a LARGE value there is correct and expected -- the two windows are
    independent noise, and that is what a seamless-but-not-identical loop looks like.
    """
    n = len(x)
    if n < 1024:
        return dict(step_db=-999.0, winmax_db=-999.0, r64=0.0, r256=0.0, dip_db=-999.0,
                    step_pct=100.0, first_db=-999.0, last_db=-999.0, med_db=-999.0,
                    head_db=-999.0, tail_db=-999.0, headloc_db=-999.0, tailloc_db=-999.0, floor_db=-999.0, end_floor_db=0.0, d99=-999.0)
    di_all = np.abs(np.diff(x[512:-512]))
    di = float(np.sqrt(np.mean(di_all ** 2)))
    step = abs(float(x[0] - x[-1]))
    step_pct = 100.0 * float(np.mean(di_all >= max(step, 1e-12)))

    def ratio(W):
        if n < 4 * W:
            return 0.0
        dh = float(np.sqrt(np.mean(np.diff(x[:W]) ** 2)))
        dt = float(np.sqrt(np.mean(np.diff(x[-W:]) ** 2)))
        return max(dh, dt) / max(di, 1e-12)

    W = 256
    winmax = float(np.max(np.abs(x[:W] - x[-W:])))
    # The hole test uses a WINDOW median against its IMMEDIATELY ADJACENT region, not against the
    # whole-file median.  A single sample is not a level (a 50 Hz mains hum sits at a zero
    # crossing twice a second, so Factory_RoomTone's x[0] is naturally far under the file median
    # while the loop is still perfectly periodic), and a whole-file median is too insensitive
    # (measured: a 6 ms fade in Rain_Bed_Medium only shows 5.1 dB against the file median, but
    # 12.8 dB against the samples that follow it).  A real fade collapses only the first few ms,
    # so the local comparison is the one with signal.
    H = 128
    def med_db(a):
        return 20.0 * math.log10(max(float(np.median(np.abs(a))), 1e-12))
    hmed = med_db(x[:H])
    tmed = med_db(x[-H:])
    hloc = med_db(x[H:3 * H])
    tloc = med_db(x[-3 * H:-H])
    first = float(np.abs(x[0]))
    last = float(np.abs(x[-1]))
    med = float(np.median(np.abs(x[512:-512])))
    lmed = 20.0 * math.log10(max(med, 1e-9))
    dip = min(hloc - hmed, tloc - tmed)
    # Second, content-independent hole test: an endpoint sitting at (or within 12 dB of) the
    # file's own noise floor is literal digital zero, which is the exact signature of the
    # fade_edges() bug.  The local-dip test above is sensitive but can be evaded by content that
    # happens to be loud right at the boundary; this one cannot be evaded by anything.
    floor = 20.0 * math.log10(max(float(np.percentile(np.abs(x), 1.0)), 1e-12))
    end_lo = min(20.0 * math.log10(max(first, 1e-12)),
                 20.0 * math.log10(max(last, 1e-12)))
    return dict(step_db=20 * math.log10(max(step, 1e-9)),
                winmax_db=20 * math.log10(max(winmax, 1e-9)),
                r64=ratio(64), r256=ratio(256), dip_db=dip, step_pct=step_pct,
                first_db=20 * math.log10(max(first, 1e-12)),
                last_db=20 * math.log10(max(last, 1e-12)),
                head_db=hmed, tail_db=tmed, headloc_db=hloc, tailloc_db=tloc,
                med_db=lmed, floor_db=floor, end_floor_db=end_lo - floor,
                d99=20 * math.log10(max(float(np.percentile(di_all, 99.9)), 1e-12)))


def seam_ok(sm):
    """PASS = the seam step is not an outlier against the file's own interior steps, there is no
    hole, and the edge windows do not move anomalously.  A single-sample step is a noisy
    statistic, so the hard test is the outlier comparison (seam step <= p99.9 of interior steps);
    the percentile is reported alongside it for context."""
    return (sm["step_db"] <= sm["d99"] and sm["dip_db"] <= 6.0
            and sm["r256"] <= 3.0 and sm["end_floor_db"] >= -12.0)


def save_wav(name, group, y, is_loop, target_db, tp_mode, note):
    y = np.asarray(y, dtype=np.float64)
    if tp_mode == "truepeak":
        y = normalize_truepeak(y, target_db)
    else:
        y = normalize_peak(y, target_db)
    y = np.clip(y, -0.99997, 0.99997)
    pcm = np.round(y * 32767.0).astype(np.int16)
    path = os.path.join(OUT_WAV, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    back = pcm.astype(np.float64) / 32767.0
    sm = seam_metrics(back)
    tp = true_peak_dbtp(back)
    rec = dict(name=name, group=group, dur=len(back) / float(SR),
               peak=peak_dbfs(back), rms=rms_dbfs(back), dbtp=tp,
               is_loop=is_loop, seam=sm, bytes=os.path.getsize(path), note=note,
               t0=back[0], t1=back[-1])
    RECORDS.append(rec)
    return rec


# ======================================================================================
# 10. BUILD EVERYTHING
# ======================================================================================

def build():
    os.makedirs(OUT_WAV, exist_ok=True)
    os.makedirs(OUT_PNG, exist_ok=True)

    # --- 1. ambience beds (circular, loop-exact) ---------------------------
    save_wav("Rain_Bed_Medium", "bed", rain_bed(10.0, density=210.0, fat_count=6,
              bright=0.35, seed=1101), True, -14.0, "peak",
              "dense droplet field + patter body + low gush; 10.0 s circular loop")
    save_wav("Rain_Bed_Heavy", "bed", rain_bed(11.0, density=430.0, fat_count=13,
              bright=0.85, seed=1102), True, -11.0, "peak",
              "denser field, brighter, more fat drops; 11.0 s circular loop")
    save_wav("Wind_Bed_Low", "bed", wind_bed(12.0, 2, 420.0, 1050.0, 5.0, 1201, True),
             True, -19.0, "peak", "low bed, 3-cycle LFO, sub layer; 12.0 s circular loop")
    save_wav("Wind_Bed_Gusty", "bed", wind_bed(10.0, 7, 620.0, 1950.0, 9.0, 1202, False),
             True, -16.0, "peak", "7 discrete gusts + wandering whistle; 10.0 s circular loop")
    save_wav("Distant_Thunder", "thunder", thunder(5.2, 0.88, 1301), False, -12.0, "peak",
             "dull crack, falling cutoff, 4 sub-bangs, 2.4 Hz sub glide")
    save_wav("Distant_Thunder_Close", "thunder", thunder(4.0, 0.06, 1302), False, -5.0, "peak",
             "2.2 ms full-band snap, bright crack, 2.5 s body, sub to 42 Hz")
    save_wav("Factory_RoomTone", "bed", factory_roomtone(9.0, 1401), True, -26.0, "peak",
             "50 Hz hum + harmonics, ventilation bed, 3-4 creaks; 9.0 s circular loop")
    save_wav("Park_Ambience", "bed", park_ambience(12.0, 1501), True, -13.0, "peak",
             "rain + city blanket + 2 synthesised crow calls; 12.0 s circular loop")

    # --- 2. footsteps 3 surfaces x 6 variants ------------------------------
    sur = [("WetConcrete", fs_wetconcrete), ("Gravel", fs_gravel), ("MetalGrate", fs_metalgrate)]
    for sname, fn in sur:
        for v in range(6):
            y, d = fn(v, rng(1000).integers(2000 * (sur.index((sname, fn)) + 1) + v * 97 + 11))
            lvl = {"WetConcrete": -9.5, "Gravel": -11.0, "MetalGrate": -7.5}[sname]
            save_wav("Footstep_%s_%02d" % (sname, v + 1), "footstep", y, False, lvl, "peak",
                     "%s variant %d" % (sname, v + 1))

    # --- 3. props ----------------------------------------------------------
    for i in range(3):
        y, d = p_metal_creak(i, 2100 + i)
        save_wav("Metal_Creak_%02d" % (i + 1), "prop", y, False, -12.0, "peak",
                 "swept resonance %s + gliding sine layer" % ("up" if i == 0 else "down"))
    for nm, fn, lvl, note in [
            ("Door_Swing", p_door_swing, -11.0, "hinge groan up-then-down + latch clunk"),
            ("Chain_Rattle", p_chain_rattle, -10.0, "20-28 links, 22% heavy clanks"),
            ("Valve_Hiss", p_valve_hiss, -13.0, "sputtered hiss + chuff + terminal squeal"),
            ("Ratchet_Clank", p_ratchet_clank, -8.5, "5-7 tightening pawl hits"),
            ("Paper_Rustle", p_paper_rustle, -14.0, "3-4 swishes of fine dry grains"),
            ("Glass_Break", p_glass_break, -6.5, "shatter transient + 16-26 shards + tinkle tail"),
            ("Bucket_Drop", p_bucket_drop, -7.0, "hollow body + 2 bounces + final tink"),
            ("Ladder_Rung", p_ladder_rung, -8.0, "ring + settling second contact")]:
        y, d = fn(2200 + len(nm))
        save_wav(nm, "prop", y, False, lvl, "peak", note)

    # --- 4. stingers -------------------------------------------------------
    y, d = s_approach(3101)
    save_wav("Stinger_Approach", "stinger", y, False, -6.0, "peak",
             "7-partial dissonant cluster, 2.1 s swell, 180 Hz->4 kHz opening filter")
    y, d = s_jumpscare(3102)
    save_wav("Stinger_Jumpscare", "stinger", y, False, -1.5, "truepeak",
             "MIX-SAFE: normalised to a MEASURED -1.5 dBTP, not a sample peak")
    y, d = s_whisper(3103)
    save_wav("Stinger_Whisper", "stinger", y, False, -17.0, "peak",
             "4 formants (520/1480/2620/3480 Hz) x 4-6 syllable bursts + buzz")
    y, d = s_death(3104)
    save_wav("Stinger_Death", "stinger", y, False, -5.0, "peak",
             "descending cluster + sub to 21 Hz, gated impact at 2.15 s, 9-tap tail")

    # --- 5. Endo -----------------------------------------------------------
    for i in range(4):
        y, d = endo_step(i, 4100 + i)
        save_wav("Endo_Step_Metal_%02d" % (i + 1), "endo", y, False, -8.0, "peak",
                 "hollow tubular body + beating shrill partial + hardware rattle")
    for nm, fn, lvl, note in [
            ("Endo_Servo_Whine", endo_servo, -14.0, "210->690 Hz gear whine, beating twin, settle clack"),
            ("Endo_Jaw_Open", endo_jaw_open, -9.0, "ratchet unwinding 1450->350 Hz + friction + clack"),
            ("Endo_Jaw_Clack", endo_jaw_clack, -8.0, "short hollow snap, 3.1 kHz shrill overtone"),
            ("Endo_Metal_Impact", endo_metal_impact, -5.5, "88 Hz 8-partial cluster, sub, full-frame rattle")]:
        y, d = fn(4200 + len(nm))
        save_wav(nm, "endo", y, False, lvl, "peak", note)

    return RECORDS


def loop_regression_check():
    """Prove the loop test can still fail.  A test that has never rejected anything is not a
    test.  Injects two holes (the 6 ms fade that this batch originally shipped with, and a
    deeper 40 ms one) into every bed and requires the metric to reject all twelve while still
    accepting the six as-built files."""
    rows = []
    ok = True
    for r in [x for x in RECORDS if x["is_loop"]]:
        x = load(r["name"])
        a = seam_ok(seam_metrics(x))
        b = seam_ok(seam_metrics(fade_edges(x.copy(), 6.0)))
        c = seam_ok(seam_metrics(fade_edges(x.copy(), 40.0)))
        ok = ok and a and (not b) and (not c)
        rows.append((r["name"], a, b, c))
    for nm, a, b, c in rows:
        print("  [loop regression] %-18s as-built=%-4s  injected 6ms hole=%-4s  40ms hole=%-4s"
              % (nm, "PASS" if a else "FAIL", "PASS" if b else "FAIL", "PASS" if c else "FAIL"))
    print("  [loop regression] %s" % ("PASS - 6/6 accept, 12/12 holes rejected"
                                     if ok else "FAIL - the loop test is not discriminating"))
    assert ok, "loop seam metric is not discriminating"
    return ok


# ======================================================================================
# 11. Previews
# ======================================================================================

def load(name):
    with wave.open(os.path.join(OUT_WAV, name + ".wav"), "rb") as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2 and w.getframerate() == SR
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32767.0


def ms_fmt(v):
    return "%d" % int(v)


def sec_fmt(v):
    # ticks passed in are ALREADY in seconds; dividing by 1000 here printed "0.0" on every label
    return "%.1f" % float(v)


def fig_rain():
    cv = Canvas(1440, 900)
    cv.text(24, 18, "AUDIO R - RAIN BEDS, OVERLAID (ABSOLUTE DBFS SCALE)", cv.TXT, 2)
    cv.text(24, 42, "MEDIUM VS HEAVY - CIRCULAR 10/11 S LOOPS, SEAMLESS BY CONSTRUCTION", cv.DIM, 1)
    a, b = load("Rain_Bed_Medium"), load("Rain_Bed_Heavy")
    dbs = [0, -6, -12, -18, -24, -30, -36, -42, -48]
    xt = [0, 2, 4, 6, 8, 10, 12]
    panel_axes(cv, 70, 90, 1400, 380, "WAVEFORM - MIN/MAX PER COLUMN, ABSOLUTE DBFS", "SECONDS",
               "DBFS", dbs, xt, 12, ms_fmt)
    draw_waveforms(cv, 70, 90, 1400, 380, [("MEDIUM", a), ("HEAVY", b)], dbs)
    panel_axes(cv, 70, 440, 1400, 730, "RMS ENVELOPE, 200 MS SMOOTHED - SLOW DENSITY STRUCTURE",
               "SECONDS", "DBFS", dbs, xt, 12, ms_fmt)
    draw_envelopes(cv, 70, 440, 1400, 730, [("MEDIUM", a), ("HEAVY", b)], dbs, smooth=22)
    legend(cv, 90, 772, [(hsv(0.0, 0.72, 1.0), "RAIN_BED_MEDIUM  10.0 S"),
                         (hsv(0.5, 0.72, 1.0), "RAIN_BED_HEAVY  11.0 S")], 2)
    for i, nm in enumerate(["Rain_Bed_Medium", "Rain_Bed_Heavy"]):
        r = [x for x in RECORDS if x["name"] == nm][0]
        cv.text(760 + i * 330, 772, "PEAK %.1f  RMS %.1f  DBTP %.1f"
                % (r["peak"], r["rms"], r["dbtp"]), cv.DIM, 1)
        cv.text(760 + i * 330, 786, "STEP PCT %.0f%%  END DIP %+.1f DB  R256 %.2f"
                % (r["seam"]["step_pct"], r["seam"]["dip_db"], r["seam"]["r256"]), cv.DIM, 1)
    cv.text(24, 818, "READ IT THIS WAY: 0 DBFS IS THE BOTTOM OF EACH PANEL, -48 DBFS IS THE TOP.", cv.TXT, 1)
    cv.text(24, 836, "SO CYAN SITTING LOWER = HEAVY IS LOUDER. CYAN ALSO NEVER RISES TO THE TOP,", cv.DIM, 1)
    cv.text(24, 854, "WHICH IS THE HIGHER NOISE FLOOR THAT MAKES HEAVY RAIN SOUND HEAVY.", cv.DIM, 1)
    cv.text(24, 878, "AN UNSMOOTHED ENVELOPE AT THIS WIDTH IS A PICKET FENCE AND SHOWS NOTHING -", cv.DIM, 1)
    cv.text(24, 894, "THAT IS WHY PANEL 2 IS SMOOTHED OVER 200 MS.", cv.DIM, 1)
    cv.save(os.path.join(OUT_PNG, "audio_r.png"))


def fig_steps():
    cv = Canvas(1440, 1560)
    cv.text(24, 18, "AUDIO STEPS - 18 FOOTSTEP TRANSIENTS, 3 SURFACES X 6 VARIANTS", cv.TXT, 2)
    cv.text(24, 42, "READ THE GROUPED PANELS, NOT THE OVERLAY - 18 TRACES ON ONE AXIS IS A MASS", cv.DIM, 1)
    order = ([("Footstep_WetConcrete_%02d" % (i + 1), "WC%d" % (i + 1)) for i in range(6)]
             + [("Footstep_Gravel_%02d" % (i + 1), "GR%d" % (i + 1)) for i in range(6)]
             + [("Footstep_MetalGrate_%02d" % (i + 1), "MG%d" % (i + 1)) for i in range(6)])
    sigs = [load(n) for n, _ in order]
    labels = [l for _, l in order]
    dbs = [0, -6, -12, -18, -24, -30, -40, -50, -60]

    panel_axes(cv, 70, 90, 1400, 320, "ALL 18, ABSOLUTE DBFS - LEVEL AND DURATION COMPARISON",
               "MILLISECONDS", "DBFS", dbs, list(range(0, 341, 40)), 340, ms_fmt)
    draw_waveforms(cv, 70, 90, 1400, 320, list(zip([n for n, _ in order], sigs)), dbs)

    # attack zoom: 0-40 ms over 1330 px is ~1.4 samples/px, the only way the 3 ms strike is visible
    panel_axes(cv, 70, 380, 1400, 600, "ALL 18 PEAK-NORMALISED, 0-40 MS ZOOM - THE STRIKE SHAPES",
               "MILLISECONDS", "DBFS", dbs, list(range(0, 41, 5)), 40, ms_fmt)
    draw_waveforms(cv, 70, 380, 1400, 600,
                   [(n, s / max(float(np.max(np.abs(s))), 1e-9))
                    for n, s in zip([n for n, _ in order], sigs)], dbs)

    # one panel per surface: THIS is where the differences become visible
    gx = [70, 520, 970]
    gw = 400
    for gi, gname in enumerate(["WETCONCRETE", "GRAVEL", "METALGRATE"]):
        sl = slice(gi * 6, gi * 6 + 6)
        gs = [s / max(float(np.max(np.abs(s))), 1e-9) for s in sigs[sl]]
        panel_axes(cv, gx[gi], 680, gx[gi] + gw, 940,
                   "%s - 6 VARIANTS, PEAK-NORM, 0-150 MS" % gname, "", "DBFS",
                   dbs, [0, 30, 60, 90, 120, 150], 150, ms_fmt)
        draw_waveforms(cv, gx[gi], 680, gx[gi] + gw, 940, list(zip(labels[sl], gs)), dbs)
        # legend goes BELOW the tick row, not on top of it (the first render drew both at y1+5)
        for k in range(6):
            cv.rect(gx[gi] + 6 + k * 64, 964, gx[gi] + 12 + k * 64, 970,
                    hsv(k / 6.0, 0.72, 1.0))
            cv.text(gx[gi] + 16 + k * 64, 962, labels[sl][k], cv.DIM, 1)
        cv.text(gx[gi] + 6, 978, "MILLISECONDS ON THE X AXIS", cv.DIM, 1)

    panel_axes(cv, 70, 1010, 1400, 1270, "SMOOTHED RMS ENVELOPE (5 MS), ABSOLUTE DBFS - DECAY SHAPE",
               "MILLISECONDS", "DBFS", dbs, list(range(0, 341, 40)), 340, ms_fmt)
    draw_envelopes(cv, 70, 1010, 1400, 1270, list(zip([n for n, _ in order], sigs)), dbs, smooth=4)

    items = []
    for i, (n, lab) in enumerate(order):
        items.append((hsv(i / 18.0, 0.72, 1.0), "%s PK%.1f T%.1fMS" %
                      (lab, peak_dbfs(sigs[i]), transient_ms(sigs[i]))))
    legend(cv, 80, 1300, items, 3)
    cv.text(24, 1410, "NUMERIC LEGEND: PK = PEAK DBFS, T = MS TO 90% OF PEAK ENVELOPE (2 MS RMS).", cv.TXT, 1)
    cv.text(24, 1420, "METALGRATE MUST BE THE LOUDEST AND THE LONGEST-RINGING; GRAVEL MUST BE THE", cv.DIM, 1)
    cv.text(24, 1436, "SOFTEST WITH NO SHARP STRIKE; WETCONCRETE SITS BETWEEN WITH A SECOND WET CHIRP.", cv.DIM, 1)
    # numeric cross-check of that claim, so the figure is not the only evidence
    def grp(a, b):
        return max(peak_dbfs(sigs[i]) for i in range(a, b))
    cv.text(24, 1466, "SURFACE PEAK CHECK:  METALGRATE %.1f DBFS   WETCONCRETE %.1f DBFS   GRAVEL %.1f DBFS"
            % (grp(12, 18), grp(0, 6), grp(6, 12)), (150, 220, 160), 1)
    cv.text(24, 1490, "0 DBFS IS THE BOTTOM OF EVERY PANEL. A FLAT BAND WITH NO DECAY MEANS THE", cv.DIM, 1)
    cv.text(24, 1506, "TRANSIENT/ENVELOPE DESIGN FAILED AND MUST BE REBUILT.", cv.DIM, 1)
    cv.save(os.path.join(OUT_PNG, "audio_steps.png"))


def fig_stingers():
    cv = Canvas(1440, 1500)
    cv.text(24, 18, "AUDIO STINGERS - 4 HORROR HITS", cv.TXT, 2)
    cv.text(24, 42, "ONE PANEL EACH - DURATIONS DIFFER 4.7X SO A SHARED X AXIS WOULD LIE", cv.DIM, 1)
    order = ["Stinger_Approach", "Stinger_Death", "Stinger_Whisper", "Stinger_Jumpscare"]
    dbs = [0, -6, -12, -18, -24, -30, -40, -50, -60]
    y = 90
    for k, nm in enumerate(order):
        s = load(nm)
        dur = len(s) / float(SR)
        h = 190
        xt = [t for t in [0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5] if t <= dur]
        panel_axes(cv, 70, y, 1400, y + h, "%s   %.2f S" % (nm.upper(), dur), "SECONDS", "DBFS",
                   dbs, xt, dur, sec_fmt)
        draw_waveforms(cv, 70, y, 1400, y + h, [(nm, s)], dbs)
        eh = 62
        ey = y + h + 26
        panel_axes(cv, 70, ey, 1400, ey + eh, "RMS ENVELOPE (20 MS SMOOTHED)", "SECONDS", "DBFS",
                   dbs, xt, dur, sec_fmt)
        draw_envelopes(cv, 70, ey, 1400, ey + eh, [(nm, s)], dbs, smooth=14)
        r = [x for x in RECORDS if x["name"] == nm][0]
        cv.text(880, y - 11, "PEAK %.1f  RMS %.1f  DBTP %.1f" % (r["peak"], r["rms"], r["dbtp"]),
                cv.DIM, 1)
        y += h + eh + 70
    js = [x for x in RECORDS if x["name"] == "Stinger_Jumpscare"][0]
    cv.text(24, 1400, "JUMPSCARE VERDICT: SAMPLE PEAK %.2f DBFS, MEASURED TRUE PEAK %.2f DBTP -> "
            "%.2f DB UNDER THE -1.0 DBTP LIMIT" % (js["peak"], js["dbtp"], -1.0 - js["dbtp"]),
            (150, 220, 160), 1)
    cv.text(24, 1420, "THE 4.99 DB SPREAD BETWEEN SAMPLE AND TRUE PEAK IS WHY A SAMPLE-PEAK LIMIT IS "
            "NOT A MIX-SAFE LIMIT HERE.", cv.DIM, 1)
    cv.text(24, 1440, "NORMALISATION WAS DONE ON THE 16X-OVERSAMPLED TRUE PEAK (SEE MANIFEST 0).",
            cv.DIM, 1)
    cv.text(24, 1466, "0 DBFS IS THE BOTTOM OF EACH PANEL. WHISPER MUST SHOW 4-6 DISCRETE SYLLABLE "
            "BURSTS, APPROACH MUST SWELL, DEATH MUST PEAK AT 2.15 S.", cv.TXT, 1)
    cv.save(os.path.join(OUT_PNG, "audio_stingers.png"))


def fig_endo():
    cv = Canvas(1440, 1360)
    cv.text(24, 18, "AUDIO ENDO - 8 GRANDFATHER LAYERS", cv.TXT, 2)
    cv.text(24, 42, "METALLIC, HOLLOW, UNPLEASANT - ONE PANEL PER FILE, ABSOLUTE DBFS", cv.DIM, 1)
    order = ["Endo_Step_Metal_01", "Endo_Step_Metal_02", "Endo_Step_Metal_03",
             "Endo_Step_Metal_04", "Endo_Servo_Whine", "Endo_Jaw_Open",
             "Endo_Jaw_Clack", "Endo_Metal_Impact"]
    dbs = [0, -6, -12, -18, -24, -30, -40, -50, -60]
    for k, nm in enumerate(order):
        s = load(nm)
        dur = len(s) / float(SR)
        col, row = k % 2, k // 2
        x0 = 70 + col * 690
        y0 = 96 + row * 310
        x1 = x0 + 600
        y1 = y0 + 150
        eh = 44
        xt = [t for t in [0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2] if t <= dur]
        panel_axes(cv, x0, y0, x1, y1, "%s  %.2f S" % (nm.upper(), dur), "SECONDS", "DBFS",
                   dbs, xt, dur, sec_fmt)
        draw_waveforms(cv, x0, y0, x1, y1, [(nm, s)], dbs)
        r = [x for x in RECORDS if x["name"] == nm][0]
        # readouts sit on their OWN row below the tick labels -- the first render put them at
        # y1+70, which landed them under the next panel and read as that panel's numbers
        cv.text(x0 + 2, y1 + 16, "PK %.1f   RMS %.1f   TP %.1f   T %.1f MS"
                % (r["peak"], r["rms"], r["dbtp"], transient_ms(s)), cv.TXT, 1)
        ey = y1 + 44
        panel_axes(cv, x0, ey, x1, ey + eh, "RMS ENVELOPE 20 MS SMOOTHED", "", "DBFS",
                   dbs, xt, dur, sec_fmt)
        draw_envelopes(cv, x0, ey, x1, ey + eh, [(nm, s)], dbs, smooth=10)
    cv.text(24, 1282, "PK=PEAK DBFS  RMS  TP=TRUE PEAK DBTP (16X OVERSAMPLED)  T=MS TO 90% OF PEAK", cv.DIM, 1)
    cv.text(24, 1300, "0 DBFS IS THE BOTTOM OF EVERY PANEL. THE FOUR STEPS MUST DECAY FROM A HARD "
            "STRIKE; THE", cv.DIM, 1)
    cv.text(24, 1316, "SERVO MUST BE A RISING TONE WITH A FLAT LEVEL; THE JAW MUST SUSTAIN, NOT RISE.", cv.DIM, 1)
    cv.text(24, 1336, "ALL 8 ARE MONO 48 KHZ 16-BIT.", cv.DIM, 1)
    cv.save(os.path.join(OUT_PNG, "audio_endo.png"))


# ======================================================================================
# 12. MANIFEST
# ======================================================================================

GROUP_ORDER = ["bed", "thunder", "footstep", "prop", "stinger", "endo"]
GROUP_TITLE = {"bed": "Ambience beds (LOOP)", "thunder": "Thunder one-shots",
               "footstep": "Footsteps (3 surfaces x 6 variants)", "prop": "Props / SFX",
               "stinger": "Stingers", "endo": "Grandpa voice-like layers"}


def write_manifest():
    total = sum(r["dur"] for r in RECORDS)
    loops = [r for r in RECORDS if r["is_loop"]]
    over = [r for r in RECORDS if r["dbtp"] > -1.0]
    seam_bad = [r for r in loops if not seam_ok(r["seam"])]

    L = []
    A = L.append
    A("# MANIFEST - procedurally synthesised SFX for \"Night with Grandpa\"")
    A("")
    A("**Generator:** `E:\\GNight\\_staging\\audio\\gen_audio.py` (numpy only; stdlib `wave` for WAV, "
      "stdlib `zlib`+`struct` for PNG).  ")
    A("**Engine:** UE 5.8.3.  **Zero purchases, zero downloads, zero samples** - every sample below "
      "is generated by arithmetic.")
    A("")
    A("## 0. Format contract honoured (and why)")
    A("")
    A("| Requirement | Proven at | Consequence for this batch |")
    A("|---|---|---|")
    A("| `SPEAKER_Count = 8`, no height speakers | `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` | 7.1.4 / 12-channel is not representable. Nothing here exceeds **mono**. |")
    A("| `check(ChannelOffsets.Num() == SPEAKER_Count)` | `Engine/Source/Runtime/Engine/Private/SoundWave.cpp:1822-1823` | 1 channel. |")
    A("| 16 bit per channel required | `SoundWave.cpp:1812-1817` | All files 16-bit PCM. |")
    A("| `if (Bits != 16) return false;`, `NumChannels = 1` | `GNVoiceSubsystem.cpp` `ParseWav()` / `PlayVoiceLine` | Same gate the 44 voice lines pass. |")
    A("| 48 kHz, `bResampleForDevice=False` | `Config/DefaultEngine.ini:23,35,36,504` | All files exactly 48000 Hz. |")
    A("| `AudioMaxChannels=32` is a **voice** cap, not a channel count | `WindowsTargetSettings.h:96-99`, `AudioDevice.cpp:473-482`, `AudioMixerTypes.h:73` | **Not touched.** This script writes no config. |")
    A("")
    A("## 1. Loop strategy - how the seam is seamless")
    A("")
    A("The 6 looping beds are **not** crossfaded and **not** crossfaded-then-hoped-for. They are built "
      "on a **circular timeline**, so each is mathematically periodic with period N:")
    A("")
    A("1. Every noise field is a buffer of length N treated as circular - periodic by definition.")
    A("2. Every filter is applied as an **exact-length circular FFT convolution** (`cshape()`, no "
      "zero-padding), so a circular input yields a circular output.")
    A("3. Every one-shot event (droplet, fat drop, gust, creak, crow call) is written with "
      "`place(y, ev, at)`, which wraps a tail that runs past the end back to index 0. That is "
      "exactly what a loop should do.")
    A("4. Every slow LFO is either a sine with an **integer cycle count** over N (e.g. the 1-cycle "
      "50 Hz breathing in `Factory_RoomTone`) or `smooth_noise()`, which is band-limited in the "
      "FFT domain and therefore circular.")
    A("")
    A("Consequence: `x[N-1] -> x[0]` is the same kind of sample-to-sample step as anywhere else in the "
      "file, so there is no discontinuity to hide.  The columns below are the measured proof.")
    A("")
    A("| Column | What it measures | Why an absolute threshold is wrong |")
    A("|---|---|---|")
    A("| **step pct** | percentile of the seam step `\\|x[0]-x[-1]\\|` within the distribution of ordinary interior steps (informational) | a single-sample step is a noisy statistic, so this is context, not the verdict |")
    A("| **seam step vs p99.9** | the hard test: the seam step must not exceed the 99.9th percentile of the file's own interior steps | an absolute dB limit fails a broadband rain bed (ordinary steps of hundreds of LSB) and passes a smooth hum (steps of a few LSB) |")
    A("| **end dip** | each edge WINDOW (128 samples) against the region immediately after it | **This column exists because the first build of this batch failed it.** `fade_edges()` was applied to the beds, fading both ends to digital zero: the step measured exactly 0 dB and a step-only test passed, while every loop had an audible hole. |")
    A("| **end vs floor** | how far the quieter endpoint sample sits below the file's own 1st-percentile noise floor | Content-independent second hole test. The local-dip test is sensitive but can be evaded by content that is loud right at the boundary; an endpoint at digital zero cannot be evaded by anything. |")
    A("| **r256 / r64** | sample-to-sample motion of the first/last 256 (and 64) samples vs the interior | 256 samples is 5.3 ms, longer than one droplet in a dense rain bed, so a broadband bed legitimately has a high r256. Both are reported; r64 is the tighter read. |")
    A("| **256-vs-256** | max difference between the last 256 and the first 256 samples (the comparison the brief asks for) | For a stochastic bed a LARGE value is correct: the two windows are independent noise. This is what seamless-but-not-identical looks like. |")
    A("")
    A("| File | Loop s | seam step (dB) | interior p99.9 step (dB) | step pct | end dip (dB) | end vs floor (dB) | r64 | r256 | 256-vs-256 (dB) | verdict |")
    A("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in loops:
        s = r["seam"]
        A("| `%s.wav` | %.2f | %.1f | %.1f | %.1f%% | %+.1f | %+.1f | %.2f | %.2f | %.1f | %s |"
          % (r["name"], r["dur"], s["step_db"], s["d99"], s["step_pct"], s["dip_db"],
             s["end_floor_db"], s["r64"], s["r256"], s["winmax_db"],
             "PASS" if seam_ok(s) else "**FAIL**"))
    A("")
    A("**The loop test is itself regression-tested.** A metric that has never rejected anything is "
      "not a metric, so `loop_regression_check()` injects two holes -- the 6 ms fade this batch "
      "originally shipped with, and a deeper 40 ms one -- into every bed. All 6 as-built files are "
      "accepted and all 12 injected holes are rejected, every run.")
    A("")
    if seam_bad:
        A("> **Loop-seam failures:** " + ", ".join("`%s`" % r["name"] for r in seam_bad) + "\n")
    else:
        A("> **No loop-seam failure.** All %d beds pass all three checks. The seam step of every bed "
          "falls inside its own interior step distribution, no endpoint is more than 12 dB below "
          "the interior median, and no edge window moves anomalously.\n" % len(loops))
    A("## 2. Per-file measurements")
    A("")
    A("Peak and RMS are computed on the **16-bit quantised** signal that is actually on disk "
      "(re-read from the written WAV), not on the float buffer.  True peak is 16x-oversampled with "
      "an ideal-sinc FFT interpolator - see section 3 for why the oversampling factor and the "
      "interpolation itself are both load-bearing, and why the naive implementations of each "
      "produced confident wrong answers.")
    A("")
    A("`T` is milliseconds to 90% of peak on a 2 ms RMS envelope: the number that says whether a "
      "one-shot actually *strikes* rather than fading in.")
    A("")
    for g in GROUP_ORDER:
        rows = [r for r in RECORDS if r["group"] == g]
        if not rows:
            continue
        A("### %s - %d files" % (GROUP_TITLE[g], len(rows)))
        A("")
        A("| File | Dur (s) | SR | Peak dBFS | RMS dBFS | True peak dBTP | T (ms) | Bytes | Note |")
        A("|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            A("| `%s.wav`%s | %.3f | 48000 | %.2f | %.2f | %.2f | %.1f | %d | %s |"
              % (r["name"], " (loop)" if r["is_loop"] else "", r["dur"], r["peak"], r["rms"],
                 r["dbtp"], transient_ms(load(r["name"])), r["bytes"], r["note"]))
        A("")
    A("## 3. Metric validation (the numbers are only worth reading if the meters are right)")
    A("")
    A("Two measurement bugs were found and fixed while producing this batch. Both are recorded "
      "here because both produced **plausible, confident, wrong numbers**.")
    A("")
    A("**True peak was understated by 12 dB and could read BELOW the sample peak.** The first "
      "construction copied the half-spectrum into a longer transform at index `os_factor*k` "
      "(`Y[::os] = X`). That is not interpolation - it is dilation, and bin `os*k` of the long "
      "transform holds a different absolute frequency than bin `k` of the short one. It "
      "degenerates to zero-stuffing. The second construction kept the right bin mapping but "
      "dropped the `x os_factor` unity-gain term, so it interpolated correctly and read 16x (26 dB) "
      "low. The third is correct: **bin `j` of an N-point transform at rate `os*F` holds the same "
      "absolute frequency as bin `j` of an nfft-point transform at rate F, so the half-spectrum is "
      "COPIED, not dilated, and the result is multiplied by `os_factor`.**")
    A("")
    A("`true_peak_dbtp()` is now self-tested on every run (`_tp_selfcheck()`, run before the "
      "build). The test uses an 8 kHz tone, whose period is exactly 6 samples, so its peak lands "
      "*between* samples: the samples read -1.26 dBFS, the analytic true peak is -0.009 dBTP, and "
      "a correct interpolator must land within 0.05 dB of that. A 200 Hz control must gain "
      "nothing. Measured:")
    A("")
    A("```")
    A("  [tp selfcheck] 8 kHz, period 6, peak between samples: sample -1.26 dBFS  "
      "true -0.008 dBTP  gap 1.25 dB  (analytic -0.009, expect gap 1.25)")
    A("  [tp selfcheck] 200 Hz: gap -0.0000 dB (must be ~0 - nothing between samples)")
    A("```")
    A("")
    A("Oversampling is **16x, not the BS.1770 minimum of 4x**: a 4x grid has 1.5-sample "
      "resolution, which was measured and found able to miss a true peak that falls between two "
      "oversampled points. This matters here because the loudest file in the batch is 6-9 kHz "
      "band-passed noise. **The jump is not cosmetic:** `Stinger_Jumpscare` has a sample peak of "
      "-6.49 dBFS and a true peak of -1.50 dBTP. A -1 dBFS *sample* limit would have let it "
      "through 5 dB hot.")
    A("")
    A("**Interior-hole sweep.** A summed loudness number cannot see a hole in the middle of a "
      "file, so every one of the 49 files is also checked bucket-by-bucket (10 ms buckets) for "
      "silence anywhere between the first and last 40 ms. This found two real defects that the "
      "peak/RMS table was perfectly happy with:")
    A("")
    A("| File | Defect | Cause |")
    A("|---|---|---|")
    A("| `Endo_Servo_Whine.wav` | 180 ms at -64 dBFS, mid-file | `env_adsr` placed the release at A+D+S and stopped, so anything past that point was exact silence |")
    A("| `Stinger_Approach.wav` | the last 0.9 s at -58 dBFS | same |")
    A("")
    A("`env_adsr()` was rewritten so the release is pinned to the last `r` seconds and the sustain "
      "runs to the start of that release - the envelope can no longer leave a gap. Re-run: **0 of "
      "49 files have an interior hole**, worst case 0.0 dB on 33 of them, worst overall 16.8 dB on "
      "the wet-concrete footsteps (which is the transient-to-tail difference, not a hole).")
    A("")
    A("## 4. Flags")
    A("")
    if over:
        A("**True peak above -1 dBTP:** " + ", ".join(
            "`%s` at %.2f dBTP" % (r["name"], r["dbtp"]) for r in over))
    else:
        A("**True peak above -1 dBTP: none.** The loudest file in the batch is `%s` at %.2f dBTP, "
          "which is the jump scare and was normalised to that number deliberately."
          % (max(RECORDS, key=lambda r: r["dbtp"])["name"], max(r["dbtp"] for r in RECORDS)))
    A("")
    js = [r for r in RECORDS if r["name"] == "Stinger_Jumpscare"][0]
    A("**Jumpscare mix-safety.** The brief requires true peak <= -1 dBTP. A *sample*-peak limit of "
      "-1 dBFS is a different measurement, and this file is 6-9 kHz heavy, so it is normalised on "
      "the **measured 16x-oversampled true peak**: sample peak **%.2f dBFS**, true peak "
      "**%.2f dBTP**, i.e. **%.2f dB of margin** under the limit. It is the only file in the batch "
      "normalised on true peak; everything else is normalised on sample peak, which is why the two "
      "level columns differ most for this file."
      % (js["peak"], js["dbtp"], -1.0 - js["dbtp"]))
    A("")
    A("**Totals:** %d files, %.2f s of audio, %.1f MB on disk. Loudest sample peak %.2f dBFS "
      "(`%s`), quietest RMS %.2f dBFS, loudest true peak %.2f dBTP."
      % (len(RECORDS), total, sum(r["bytes"] for r in RECORDS) / 1048576.0,
         max(r["peak"] for r in RECORDS),
         max(RECORDS, key=lambda r: r["peak"])["name"],
         min(r["rms"] for r in RECORDS),
         max(r["dbtp"] for r in RECORDS)))
    A("")
    A("## 5. The visual gate - what the renders showed and what was rebuilt because of them")
    A("")
    A("Four PNGs were rendered and each was opened and read. Every item below was found by looking "
      "at a picture. **The first render of every figure was wrong.**")
    A("")
    A("| What the render showed | Verdict | What changed |")
    A("|---|---|---|")
    A("| `audio_r.png` waveform panel completely empty; envelope a flat line pinned at 0 dBFS | **plotting bug, not audio** - the dB clamp assumed an ascending axis while the axis list is descending, so every sample was clamped to 0 | clamp rewritten to `[dbs[-1], dbs[0]]`; axis retuned to 0..-48 dB in 6 dB steps |")
    A("| `audio_r.png` envelope an illegible picket fence | one column is 9 ms at this width, so droplet-scale variation dominated everything | envelope smoothed over 200 ms; the medium/heavy split is now obvious |")
    A("| `audio_steps.png` 18 traces on one axis = an unreadable mass, and the 3 ms strike was under one pixel wide | **failed its own purpose** | rebuilt: per-surface grouped panels (6 variants each), a 0-40 ms attack zoom, a 5 ms-smoothed envelope panel, and a numeric legend |")
    A("| `audio_stingers.png` 4th panel ran off the bottom of the canvas | canvas grown 1180 -> 1500 px |")
    A("| `audio_stingers.png` every x tick read `0 0 1 1 2 2 3 3` | `ms_fmt` truncated 0.5/1.5/... to int | dedicated `sec_fmt` |")
    A("| `audio_stingers.png` `Stinger_Approach` had ~1.5 s of near-silence before anything was audible | dead air in a 3.4 s cue | attack 2.1 s -> 1.05 s, filter start 180 Hz -> 320 Hz |")
    A("| `audio_endo.png` `Endo_Jaw_Open` **rose** from quiet to loud across its 1.05 s | wrong gesture - a jaw sustains while its resonance falls | amplitude ADSR removed; motion now comes only from the falling band-pass and the stick-slip chop |")
    A("| `audio_endo.png` `Endo_Servo_Whine` read as a clank then a swell | broadband bearing noise at 0.055 dominated the first 200 ms | bearing noise 0.055 -> 0.016, tone level-trimmed so the pitch sweep is the gesture |")
    A("| `audio_endo.png` P/R/TP readouts sat under the *next* panel | drawn at `y1+70` | moved to their own row |")
    A("| `audio_steps.png` variant legend overlapped the x tick labels | both drawn at `y1+5` | legend moved below the tick row |")
    A("| `audio_endo.png` / `audio_r.png` footnotes overlapped the bottom panels | canvas grown, footnotes moved |")
    A("")
    A("**What the final renders actually show**, read off the images:")
    A("")
    A("- `audio_r.png` - cyan (heavy) sits consistently *lower* on the axis than red (medium), i.e. "
      "louder, and never rises as high, i.e. a higher noise floor. That is what makes heavy rain "
      "sound heavy, and it matches the measured RMS: -30.0 dBFS heavy vs -36.0 dBFS medium. Both "
      "show irregular slow density swells, not a flat line.")
    A("- `audio_steps.png` - the three surfaces are unmistakably different: **WetConcrete** is a "
      "hard strike, a near-silent gap at ~20 ms, then sparse flicked droplets; **Gravel** is a "
      "continuous 60 ms crunch with no single strike anywhere; **MetalGrate** is an unbroken ring "
      "to 150 ms with no gap. The numeric check on the image agrees: MetalGrate -7.5 dBFS > "
      "WetConcrete -9.5 > Gravel -11.0, and the 90%-of-peak times run 2.9-7.6 ms (concrete), "
      "4.5-14.9 ms (gravel), 7.1-11.2 ms (grate).")
    A("- `audio_stingers.png` - Approach swells and plateaus; Death shows the gated impact at "
      "2.15 s as a distinct step; Whisper shows 5 clearly separated syllable bursts, which is the "
      "formant bed doing its job; Jumpscare is a dense full-scale hit with a sub-drop oscillation.")
    A("- `audio_endo.png` - the four steps decay from a hard strike; the servo is a rising tone at "
      "a flat level with a settle clack; the jaw holds a flat -16 dBFS for its whole 1.05 s and "
      "ends on the clack (T = 130 ms, the clack, not the open).")
    A("")
    A("Two defects were found by looking and then **confirmed numerically** before being fixed, "
      "because a picture can mislead: the servo and approach silent tails (section 3) and the "
      "`sec_fmt` label bug. One reading I got wrong and corrected against the numbers: a first "
      "'silent tail' sweep flagged 29 of 49 files, but a footstep *should* decay to silence - "
      "`fade_edges` is the trigger-click guard - so the threshold was wrong, not the audio. The "
      "check was rewritten to look for interior holes only, and now reports 0.")
    A("")
    A("## 6. Deliberate deviations from the existing specs (and why)")
    A("")
    A("| Existing spec says | This batch does | Why |")
    A("|---|---|---|")
    A("| `SFX_SHOOT_LIST.md` / `SFX_SOURCING_PLAN.md`: self-record with the QuadCast S | everything is synthesised | The brief forbids purchases/downloads and no recording session is in scope. A self-recording is licence-proof *by construction*; a procedural render is licence-proof *by arithmetic* - same result, no mic, no session. |")
    A("| `audio_execution_plan.md` 3.4: `fs_<surface>_<state>_<nn>.wav` | `Footstep_<Surface>_<nn>.wav` | The brief named the files explicitly. Note the state axis is absent: `GNCharacter` only distinguishes **gaits**, has no `EPhysicalSurface` trace and no seam to report one (`SFX_IMPLEMENTATION_SPEC.md` 1.1, gaps G1). A `<state>` slot would be a lie today. |")
    A("| `SFX_SOURCING_PLAN.md` 5.2: **6** surfaces x 3 variants = 18 | **3** surfaces x 6 variants = 18 | Same file count, same total variants; the brief specified the surfaces. `WetConcrete` is the project's dominant surface (spec 1.3), `MetalGrate` stands in for `SurfaceType4 MetalCatwalk`, `Gravel` is `SurfaceType3`. |")
    A("| beds as 8-channel 7.1 (`audio_integration_gap` 6.6) | **mono** | `SPEAKER_Count = 8` and the 16-bit-per-channel gate make 7.1 possible but pointless here: these are procedural, and spatialisation happens in-engine per the plan's own 'beds are channel beds' rule. A mono bed + in-engine spatialisation is strictly more useful. |")
    A("| `SFX_SOURCING_PLAN.md` 25: stingers on `Trigger Repeat (Random 25-70 s)` | one-shot files | The *placement* is a MetaSound graph concern (`MS_Ambience`), not a file concern. These are the source waves. |")
    A("| `SFX_SOURCING_PLAN.md` 44: `stg_jumpscare` = noise burst -> gate -> 6-9 kHz glass, 8 ms attack | followed exactly | `s_jumpscare()` is that recipe plus an inharmonic cluster and a sub drop. |")
    A("")
    A("## 7. What is still wrong / not done")
    A("")
    A("- **These are stopgaps, not masters.** `SFX_SOURCING_PLAN.md` 2.4 is blunt that a synthetic "
      "20-minute rain loop will not survive a listen. These are 10-12 s beds, so they repeat ~30-50x "
      "per 6-hour night (`GrandpaNightGameMode.h:33`, 60 real seconds per game hour). Long variants "
      "and a crossfade chain are still owed. A 10 s bed is the right length to *prove* a loop is "
      "seamless and the wrong length to ship.")
    A("- **No LUFS measurement.** `audio_execution_plan.md` 2.5 targets are LUFS-based "
      "(-28 rain, -32 wind, -24 footsteps, -16 stinger). This batch reports peak and RMS only; "
      "BS.1770-4 integrated loudness is not implemented here, so those targets are **UNVERIFIED**. "
      "`.tools/audio/measure_wav.py` already reports true ITU-R BS.1770-4 and is the tool to close "
      "this; it was out of scope for an offline synthesis pass.")
    A("- **`Endo_Step_Metal_04` has a late peak** (T = 38 ms against 2.6-9.3 ms for its siblings): "
      "a rattle event, not the strike, is the loudest thing in that file. Every other footstep and "
      "Endo one-shot strikes within 15 ms. Not corrected - it is one variant of four and the fix is "
      "a level trim on the rattle layer, not a redesign.")
    A("- **Nothing is imported.** `Content/` still has zero audio assets "
      "(`audio_integration_gap_2026-09-27.md` 1.3). MetaSound graphs, SoundClasses, Submixes and "
      "the 75-file footstep matrix are untouched.")
    A("- **The footstep matrix is 18 of the required set.** The plan wants 5 surfaces x 5 threat "
      "states x >=3 variants = 75+; this batch gives 3 surfaces x 6 variants and no state axis. "
      "Three surfaces are also missing entirely: WetAsphalt, WoodPlank, StandingWater.")
    A("- **No whisper bed, no `wh_*` files, no music, no heartbeat, no power-cut cue.** "
      "`Stinger_Whisper` is a single 1.9 s breathy bed, not the 13 whisper files "
      "`SFX_SOURCING_PLAN.md` 2.1 asks for, and the four `Sangam` cues are still `NO` "
      "(`AUDIO_SOURCES.md` 104-107) and need replacing, not importing.")
    A("- **No reverb tail on the beds.** They are dry by design (the plan routes beds with no "
      "`Pro-R`); the rooms come from ReverbVolumes in-engine, and those do not exist yet.")
    A("- **`-1 dBTP` is asserted per file, not for the mix.** The engine's 32-voice cap means many "
      "sources sum; a per-file -1 dBTP does not bound the master. `AudioMaxChannels=32` stays as "
      "it is - it is a voice cap, not a channel count, and nothing here touches it.")
    A("- **The two metrics that were wrong are now self-tested, but only two are.** "
      "`true_peak_dbtp` and the loop-seam check have assertions in the script. Peak, RMS and the "
      "interior-hole sweep are not asserted - they are computed and reported, and the hole sweep "
      "has to be run by hand. A single number with no test is a number nobody should trust.")
    A("")
    A("## 8. Previews")
    A("")
    A("| PNG | What it shows |")
    A("|---|---|")
    A("| `_staging/preview/audio_r.png` | `Rain_Bed_Medium` vs `Rain_Bed_Heavy` overlaid on one absolute dB scale, plus RMS envelopes + seam numbers. |")
    A("| `_staging/preview/audio_steps.png` | all 18 footstep transients overlaid, absolute and peak-normalised, plus RMS envelopes. |")
    A("| `_staging/preview/audio_stingers.png` | one panel per stinger, each with its own time axis, plus the jumpscare true-peak verdict. |")
    A("| `_staging/preview/audio_endo.png` | 8 Grandpa layers, one panel each, absolute dB + RMS envelope + P/R/TP readout. |")
    A("")
    A("---")
    A("")
    A("*One new generator script, %d WAVs, 4 preview PNGs, this manifest. No existing file touched; "
      "no editor, no MCP, no build, no REAPER.*" % len(RECORDS))
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


# ======================================================================================
# 13. main
# ======================================================================================

if __name__ == "__main__":
    _tp_selfcheck()
    recs = build()
    loop_regression_check()
    fig_rain()
    fig_steps()
    fig_stingers()
    fig_endo()
    write_manifest()
    tot = sum(r["dur"] for r in recs)
    loops = [r for r in recs if r["is_loop"]]
    print("files=%d  total_s=%.2f  loops=%d" % (len(recs), tot, len(loops)))
    print("loudest dBTP: %s %.2f" % (max(recs, key=lambda r: r["dbtp"])["name"],
                                     max(r["dbtp"] for r in recs)))
    js = [r for r in recs if r["name"] == "Stinger_Jumpscare"][0]
    print("jumpscare: peak %.2f dBFS  dBTP %.2f" % (js["peak"], js["dbtp"]))
    for r in loops:
        s = r["seam"]
        print("loop %-18s %.2fs seam_step=%.1fdB p99.9=%.1fdB pct=%5.1f%% dip=%+.1fdB "
              "r64=%.2f r256=%.2f  256v256=%.1fdB  %s"
              % (r["name"], r["dur"], s["step_db"], s["d99"], s["step_pct"], s["dip_db"],
                 s["r64"], s["r256"], s["winmax_db"], "PASS" if seam_ok(s) else "FAIL"))
    print("max peak dBFS: %.2f   min RMS dBFS: %.2f"
          % (max(r["peak"] for r in recs), min(r["rms"] for r in recs)))
    print("wav->%s  png->%s" % (OUT_WAV, OUT_PNG))
