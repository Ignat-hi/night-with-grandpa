#!/usr/bin/env python3
"""Measure the three carousel cue candidates for lane w19.

Every number printed here comes from a file on disk, read back after it was written.
True peak and LUFS use the project's own independent verifier
(.tools/audio/sfx2_verify.py: true_peak_dbtp = ideal-sinc FFT oversampling at 16x;
lufs = ITU-R BS.1770-4 with the K-weighting + absolute/relative gates).
Creak-event detection is this script's own: band-limit, analytic envelope, peak pick.
"""
import importlib.util
import json
import math
import os
import sys
import wave

import numpy as np

CAND = r"E:\GNight\Audio\Candidates\Carousel"
OUT_JSON = r"E:\GNight\_staging\audio\carousel\measurements.json"
VERIFIER = r"E:\GNight\.tools\audio\sfx2_verify.py"

spec = importlib.util.spec_from_file_location("sfx2_verify", VERIFIER)
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)


def read_wav16(path):
    with wave.open(path, "rb") as w:
        assert w.getsampwidth() == 2, path
        ch, sr, n = w.getnchannels(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    a = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    return (a.reshape(-1, ch) if ch > 1 else a), sr, ch, n


def db(v):
    return -999.0 if v <= 0 else 20.0 * math.log10(v)


def band_envelope(x, sr, lo, hi, smooth_s=0.020):
    """Band-limit by FFT mask, then analytic-signal envelope, then moving mean."""
    n = x.size
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    X[(freqs < lo) | (freqs > hi)] = 0.0
    xb = np.fft.irfft(X, n)
    # analytic signal via FFT (hilbert)
    Xf = np.fft.fft(xb)
    h = np.zeros(n)
    if n % 2 == 0:
        h[0] = h[n // 2] = 1.0
        h[1:n // 2] = 2.0
    else:
        h[0] = 1.0
        h[1:(n + 1) // 2] = 2.0
    env = np.abs(np.fft.ifft(Xf * h))
    k = max(1, int(round(smooth_s * sr)))
    kernel = np.ones(k) / k
    return np.convolve(env, kernel, mode="same")


def pick_events(env, sr, min_gap_s=0.8, floor_db=-20.0):
    """Greedy peak pick on the envelope, peaks within floor_db of the max."""
    e = env / max(env.max(), 1e-12)
    edb = 20.0 * np.log10(np.maximum(e, 1e-12))
    idx = np.where(edb >= floor_db)[0]
    if idx.size == 0:
        return []
    # local maxima among the above-floor region
    cand = []
    for i in idx:
        if i == 0 or i == env.size - 1:
            continue
        if env[i] >= env[i - 1] and env[i] > env[i + 1]:
            cand.append(i)
    cand.sort(key=lambda i: env[i], reverse=True)
    chosen = []
    for i in cand:
        if all(abs(i - j) >= min_gap_s * sr for j in chosen):
            chosen.append(i)
    chosen.sort()
    return [(float(i) / sr, float(edb[i])) for i in chosen]


def loop_metrics(x):
    d = np.abs(np.diff(x))
    seam = abs(float(x[0]) - float(x[-1]))
    peak = float(np.abs(x).max())
    return {
        "seam_abs": seam,
        "seam_db_rel_peak": db(seam / max(peak, 1e-12)),
        "seam_percentile_of_adjacent_deltas": float(100.0 * np.mean(d < seam)),
        "adjacent_median": float(np.median(d)),
        "adjacent_p999": float(np.percentile(d, 99.9)),
        "adjacent_max": float(d.max()),
    }


def measure(path):
    x, sr, ch, n = read_wav16(path)
    mono = x if x.ndim == 1 else x.mean(axis=1)
    tp = V.true_peak_dbtp(mono, os_factor=16)
    lufs, blocks = V.lufs(mono, rate=sr)
    rec = {
        "file": os.path.basename(path),
        "path": path,
        "sample_rate": sr,
        "channels": ch,
        "bit_depth": 16,
        "frames": n,
        "duration_s": n / float(sr),
        "sample_peak_dbfs": db(float(np.abs(mono).max())),
        "rms_dbfs": db(float(np.sqrt(np.mean(mono ** 2)))),
        "true_peak_dbtp_16x": tp,
        "integrated_lufs": lufs,
        "lufs_blocks": blocks,
        "dc_offset": float(mono.mean()),
        "dc_frac_of_peak": abs(float(mono.mean())) / max(float(np.abs(mono).max()), 1e-12),
        "clipped_samples": int(np.count_nonzero(np.abs(mono) >= 32767.0 / 32768.0)),
    }
    if "Running" in path:
        rec["loop"] = loop_metrics(mono)
        env = band_envelope(mono, sr, 1400.0, 2250.0)
        rec["creak_events"] = pick_events(env, sr, floor_db=-12.0, min_gap_s=0.6)
        rec["creak_band"] = "1.4-2.25 kHz analytic envelope, 20 ms smoothing, -12 dB floor, 0.6 s min gap"
        rec["creak_intervals_s"] = [
            round(rec["creak_events"][i + 1][0] - rec["creak_events"][i][0], 3)
            for i in range(len(rec["creak_events"]) - 1)
        ]
    else:
        env = band_envelope(mono, sr, 1200.0, 4500.0)
        rec["transient_events_creak_band"] = pick_events(env, sr, floor_db=-15.0)
    return rec


def main():
    files = [
        os.path.join(CAND, "Carousel_SpinUp.wav"),
        os.path.join(CAND, "Carousel_Running.wav"),
        os.path.join(CAND, "Carousel_Stop.wav"),
        os.path.join(CAND, "Carousel_HorseCreak.wav"),
        os.path.join(CAND, "Carousel_OrganStrain.wav"),
        os.path.join(CAND, "Carousel_Running.delivery-mix.wav"),
    ]
    recs = [measure(p) for p in files]
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump({"ceiling_enforced_dbtp": -5.0, "files": recs}, fh, indent=1)

    print("| file | dur s | sr | ch | bits | peak dBFS | true peak dBTP | LUFS | DC | seam |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in recs:
        seam = ("%.4f (%.3f%% of |d|)" % (
            r["loop"]["seam_abs"], r["loop"]["seam_percentile_of_adjacent_deltas"])
            if "loop" in r else "-")
        print("| %s | %.3f | %d | %d | %d | %.2f | %.2f | %.2f | %+.6f | %s |" % (
            r["file"], r["duration_s"], r["sample_rate"], r["channels"], r["bit_depth"],
            r["sample_peak_dbfs"], r["true_peak_dbtp_16x"], r["integrated_lufs"],
            r["dc_offset"], seam))
    r = recs[1]
    print("\nRunning creak events (s, envelope dB):")
    for t, e in r["creak_events"]:
        print("  %.3f s  %.1f dB" % (t, e))
    print("intervals:", r["creak_intervals_s"])
    print("\nJSON:", OUT_JSON)


if __name__ == "__main__":
    main()
