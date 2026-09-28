# -*- coding: utf-8 -*-
"""Procedural 'тс-с-с' demonstrator.

Argument under test: grandpa_01 is not speech, it is a vocal gesture. Asking a
TTS to pronounce the literal characters 'Тс-с-с' gives you a spoken word-ish
sound (measured fric_ratio 0.04-0.25 = mostly low-frequency energy, i.e. not a
sibilant). A hush is cheaper and more controllable synthesised directly.

Three events: tongue-teeth click, then two sibilant releases, in Grandpa's
register (F0 ~78 Hz per the Silero reference), wet, behind the rain.
Output matches the engine contract: 48 kHz / mono / PCM_16 / peak 0.85.
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
OUT = r"E:\GNight\Audio_Upgrade_placeholder"   # replaced below
OUT = r"E:\GNight\Audio\Voice_Upgrade\procedural_tsсs"   # keep ASCII dir
OUT = r"E:\GNight\Audio\Voice_Upgrade\procedural"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1979)          # fixed seed: reproducible artefact

F0 = 78.0                                  # Grandpa's measured median F0


def fricative(dur, f_lo, f_hi, tilt_db, amp, breath=0.0):
    """Band-limited noise with a falling spectral tilt - one sibilant release."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    b, a = signal.butter(4, [f_lo / (SR / 2), f_hi / (SR / 2)], btype="band")
    y = signal.lfilter(b, a, noise)
    # falling tilt: emphasise the low end of the band, roll off the top
    tilt = np.exp(-t * tilt_db / max(dur, 1e-6))
    y *= tilt
    if breath > 0:                          # wet/breathy floor
        y += breath * rng.standard_normal(n)
    y /= (np.abs(y).max() + 1e-12)
    return amp * y


def voiced_growl(dur, amp, f0=F0, jitter=0.02):
    """Low pitched, slightly unstable tone - the 'wet old man' underneath."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = f0 * (1 + jitter * np.sin(2 * np.pi * 5.5 * t + rng.random() * 6.28))
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.18 * np.sin(3 * ph)
    env = np.exp(-t / (dur * 0.55))
    y *= env
    y /= (np.abs(y).max() + 1e-12)
    return amp * y


def burst(dur, f_lo, f_hi, tilt_db, amp, attack=0.006, decay=0.35):
    """One event with a sharp tongue-teeth attack and an exponential tail."""
    n = int(SR * dur)
    t = np.arange(n) / SR
    y = fricative(dur, f_lo, f_hi, tilt_db, amp)
    env = np.exp(-t / (dur * decay))
    env[:int(SR * attack)] *= np.linspace(0, 1, int(SR * attack))
    return y * env


def build():
    # the gesture itself: click -> gap -> s -> gap -> s
    gesture = [
        burst(0.060, 5000, 11000, 14, 0.95, attack=0.0015, decay=0.30),
        np.zeros(int(SR * 0.060)),
        burst(0.30, 3600, 9500, 9, 0.80, attack=0.010, decay=0.45) + voiced_growl(0.30, 0.075),
        np.zeros(int(SR * 0.110)),
        burst(0.34, 3000, 8000, 8, 0.62, attack=0.014, decay=0.50) + voiced_growl(0.34, 0.055),
    ]
    segs = ["click", "gap", "s1+growl", "gap", "s2+growl"]
    y = np.concatenate(gesture)
    # wet room floor UNDER the whole gesture, not appended after it
    y = y + fricative(len(y) / SR, 250, 2600, 0, 0.020, breath=0.9)
    n = int(SR * 0.015)
    ramp = np.linspace(0, 1, n)
    y[:n] *= ramp
    y[-n:] *= ramp[::-1]
    y = y / (np.abs(y).max() + 1e-12) * 0.85
    return y, segs


y, segs = build()
sf.write(os.path.join(OUT, "grandpa_01_ru.wav"), y, SR, subtype="PCM_16")
print(f"wrote grandpa_01_ru.wav  {len(y)/SR:.2f} s   events={segs}")
print(f"dir: {OUT}")
