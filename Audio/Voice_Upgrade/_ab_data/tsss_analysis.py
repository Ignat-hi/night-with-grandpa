# -*- coding: utf-8 -*-
"""Objective analysis of the тс-с-с line (grandpa_01_ru) across packs.

A hush is not a word, so ASR cannot score it. These are physical measurements:
  fric_ratio   energy above 4 kHz / total energy. A real /s/ or /ts/ sits high;
               0.3-0.7 is fricative, <0.1 is voiced/low, >0.85 is hiss/noise.
  voiced_frac  fraction of frames with a strong periodic peak (autocorr peak
               >0.5) -> how much voice is leaking into a supposed whisper.
  dur_voiced   seconds of contiguous voiced material (a real "тс-с-с" ~0.3-0.9 s)
  mod_db       frame-energy dynamic range (a held hush is steady, a word is not)
  n_syl_est    syllable nuclei count from an energy-envelope peak count
"""
import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import soundfile as sf
import librosa

SR = 48000
PATHS = {
    "xtts_v2 (shipped)": r"E:\GNight\Audio\Voice\grandpa_01_ru.wav",
    "voxcpm2": r"E:\GNight\Audio\Voice_Upgrade\voxcpm2\grandpa_01_ru.wav",
    "chatterbox": r"E:\GNight\Audio\Voice_Upgrade\chatterbox\grandpa_01_ru.wav",
    "procedural (no TTS)": r"E:\GNight\Audio\Voice_Upgrade\procedural\grandpa_01_ru.wav",
    "silero ref (grandpa_04_ru)": r"E:\GNight\Audio\Archive\silero_backup\grandpa_04_ru.wav",
}


def analyse(p):
    y, sr = sf.read(p, dtype="float64")
    if y.ndim > 1:
        y = y.mean(axis=1)
    if sr != SR:
        y = librosa.resample(y, orig_sr=sr, target_sr=SR)
    dur = len(y) / SR

    # finish() zero-pads short files to a 1.05 s floor. Analysing the pad makes
    # every ratio meaningless, so measure the CONTENT only and report the pad.
    thr = 10 ** (-50 / 20.0)
    loud = np.abs(y) > thr
    if loud.any():
        idx = np.where(loud)[0]
        pad_s = (len(y) - len(idx)) / SR
        y = y[idx[0]:idx[-1] + 1]
    else:
        pad_s = dur
    content = len(y) / SR
    if y.size < 4096:
        y = np.pad(y, (0, 4096 - y.size))

    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)) ** 2
    freqs = librosa.fft_frequencies(sr=SR, n_fft=2048)
    hi = freqs >= 4000
    # ignore the lowest octave where most energy can sit, to avoid rumble bias
    body = freqs >= 150
    fric = float(S[hi].sum() / (S[body].sum() + 1e-20))

    # voicing: autocorrelation peak per frame
    hop = 512
    frames = librosa.util.frame(y, frame_length=2048, hop_length=hop)
    voiced = []
    for fr in frames:
        fr = fr - fr.mean()
        ac = np.correlate(fr, fr, mode="full")[len(fr) - 1:]
        if ac[0] <= 0:
            voiced.append(0.0); continue
        acn = ac / ac[0]
        lo, hi_ = int(SR / 400), int(SR / 60)
        voiced.append(float(acn[lo:hi_].max()) if hi_ < len(acn) else 0.0)
    voiced = np.array(voiced)
    vmask = voiced > 0.5
    vfrac = float(vmask.mean())
    # longest contiguous voiced run
    best = cur = 0
    for v in vmask:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    dur_voiced = best * hop / SR

    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=hop)[0]
    rms_db = 20 * np.log10(rms + 1e-12)
    mod = float(np.percentile(rms_db, 95) - np.percentile(rms_db, 5))

    # syllable nuclei: peaks in smoothed dB envelope above median
    sm = np.convolve(rms_db, np.ones(5) / 5, mode="same")
    peaks = librosa.util.peak_pick(sm, pre_max=12, post_max=12, pre_avg=12,
                                  post_avg=12, delta=2.0, wait=8)
    return {"dur": round(dur, 3), "content_s": round(content, 3),
            "pad_s": round(pad_s, 3),
            "fric_ratio": round(fric, 3),
            "voiced_frac": round(vfrac, 3), "dur_voiced": round(dur_voiced, 3),
            "mod_db": round(mod, 2), "n_peaks": int(len(peaks))}


print(f"{'pack':30s} {'file':>6s} {'content':>7s} {'pad':>5s} {'fric>4k':>8s} "
      f"{'voiced%':>8s} {'dur_voiced':>11s} {'mod dB':>7s} {'peaks':>6s}")
print("-" * 96)
res = {}
for name, p in PATHS.items():
    if not os.path.exists(p):
        print(f"{name:30s}  MISSING")
        continue
    r = analyse(p)
    res[name] = r
    print(f"{name:30s} {r['dur']:6.2f} {r['content_s']:7.2f} {r['pad_s']:5.2f} "
          f"{r['fric_ratio']:8.3f} {r['voiced_frac']*100:7.1f}% "
          f"{r['dur_voiced']:11.3f} {r['mod_db']:7.2f} {r['n_peaks']:6d}")

print("""
READING
  fric_ratio  high = sibilant/whisper.  voiced_frac  low = no words leaking.
  dur_voiced  how long a pitched vowel is held.  For a real "тс-с-с" you want
  a SHORT voiced_frac, a HIGH fric_ratio, and NO pitched vowel of real length.""")
json.dump(res, open(r"E:\GNight\.tools\tts\logs\tsss_analysis.json", "w",
                    encoding="utf-8"), ensure_ascii=False, indent=1)
