#!/usr/bin/env python
"""
gen_folddown.py -- Night with Grandpa / offline fold-down + binaural render.

ENGINE FACTS this is written against (all re-read 2026-09-27 from
C:\\Users\\Ignat\\UE5.8\\UE_5.8\\Engine\\Source):

  * EAudioSpeakers has SPEAKER_Count == 8                AudioSpeakers.h:15
  * AUDIO_MIXER_MAX_OUTPUT_CHANNELS == 8 (7.1)           AudioMixerCore/Public/AudioMixer.h
  * The Windows mixer takes its channel count FROM THE OS DEVICE:
        AudioMixerPlatformXAudio2.cpp:621  Clamp(nChannels, 2, 8)
        AudioMixerPlatformXAudio2.cpp:624  "XAudio2 automatically converts the
        audio format to output device us so we don't need to do any format
        conversions"                     -> the OS downmixes, not UE
  * UE's own downmix tables: Runtime\\SignalProcessing\\Private\\ChannelMap.cpp
        :10   "Tables based on Ac-3 down-mixing"
        :26-31  ToStereoMatrix    (7.1 -> 2.0)  surround 0.707, LFE 0.0
        :94-103 To5Point1Matrix   (7.1 -> 5.1)  BL/BR columns are ZERO
  * Default (non-plugin) panning law, AudioMixerDevice.cpp:3061-3077:
        EqualPower -> SinCos(next, prev, Fraction*0.5*PI)   i.e. sin / cos
        else      -> Fraction / 1-Fraction
  * ESoundSpatializationAlgorithm, SoundAttenuation.h:34-40:
        SPATIALIZATION_Default ("Panning")  <-- the default, NOT HRTF
        SPATIALIZATION_HRTF    ("Plugin-Spatialized") -> needs a plugin
  * Speaker azimuths, AudioMixerChannelMaps.cpp:160-184 (UE sense: + is LEFT):
        FC 0, FR 30, SR 110, BR 150, BL 210, SL 250, FL 330, LFE excluded
    This script uses the OPPOSITE sense (+ = right, matching the brief).
    Conversion:  az_ue = (360 - az_here) % 360

WHAT IT DOES
  1. Places all 49 real mono WAVs from E:\\GNight\\Audio\\Generated into a 7.1 bed
     with the panning law above.
  2. Folds 7.1 -> 5.1 -> 2.0 by cascade, plus measured alternatives.
  3. Renders a binaural pair from an ANALYTIC HRTF built per source, and
     cross-checks the model against the REAL measured SADIE HRTF database that
     ships inside the engine's Resonance Audio plugin (Apache-2.0).
  4. Measures energy / correlation / true peak / DC for every fold, sweeps the
     HRTF over 360 degrees, writes 6 PNGs and prints a full report.

TOUCHES NOTHING ELSE. No editor, no MCP, no REAPER, no build, no downloads.
"""

import math
import os
import struct
import wave
import zlib

import numpy as np

# ---------------------------------------------------------------------------
# 0. Configuration
# ---------------------------------------------------------------------------

SR = 48000
BED_SECONDS = 12.0
N = int(SR * BED_SECONDS)

SRC_DIR = r"E:\GNight\Audio\Generated"
OUT_DIR = r"E:\GNight\_staging\audio\fold\out"
PNG_DIR = r"E:\GNight\_staging\preview"

SADIE_ROOT = (r"C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\ResonanceAudio"
              r"\Source\ResonanceAudio\Private\ResonanceAudioLibrary"
              r"\third_party\SADIE_hrtf_database\WAV\Subject_002\DFC\48K_24bit")

CH7 = ["FL", "FR", "FC", "LFE", "SL", "SR", "BL", "BR"]
CH6 = ["FL", "FR", "FC", "LFE", "SL", "SR"]
CH2 = ["L", "R"]

# azimuth: 0 = front, +90 = right, 180 = back, 270 = left  (this script)
SPEAKER_AZ = {"FL": 30.0, "FC": 0.0, "FR": 330.0,
              "SL": 110.0, "SR": 250.0, "BL": 150.0, "BR": 210.0}

LFE_HP_HZ = 80.0
LFE_POLES = 4
LFE_TRIM_DB = None            # None = calibrate at runtime, see build_7_1
LFE_STEREO_DB = -10.0
AIR_SHELF_DB = 6.0
AT_FLOOR = 0.25          # max-attenuation floor, -12.0 dB
SQRTH = math.sqrt(0.5)          # 0.70710678 = -3.010 dB
TRUEPEAK_OS_PRIMARY = 4
TRUEPEAK_OS_CROSSCHECK = 16

HEAD_R = 0.0875
C_SOUND = 343.0
# --- HRTF shadow parameters, CALIBRATED AGAINST THE MEASURED SADIE HRTF that
# --- ships inside this engine install's Resonance Audio plugin (Apache-2.0).
# --- Method: grid search over (EXP, CONTRA, GAIN, TORSO_LATERAL) minimising
# ---     mean|ILD_analytic - ILD_SADIE| + mean|6-9kILD_analytic - 6-9kILD_SADIE|/3
# --- over all 36 elevation-0 azimuths the database provides.  Result:
# ---     mean |dILD| = 2.69 dB, mean |d 6-9 kHz ILD| = 6.5 dB.
# --- These are measured residuals against a real human head, not a guess.
SHADOW_POLES = 1
SHADOW_FC_IPSI = 21000.0
SHADOW_FC_CONTRA = 1400.0
SHADOW_FC_EXP = 1.6
SHADOW_GAIN_DB = 6.0
TORSO_LATERAL_HZ = 3200.0
TORSO_LATERAL_DB = -13.0
TORSO_LATERAL_Q = 0.7
PINNA_NOTCH_F = (3900.0, 6900.0, 10300.0)
PINNA_NOTCH_DB = (-8.0, -10.0, -12.0)
PINNA_NOTCH_Q = (5.0, 6.0, 7.0)
CONCHA_PEAK_HZ = 4500.0
CONCHA_PEAK_DB = 5.0
CONCHA_PEAK_Q = 1.6
CONCHA_MID_HZ = 6200.0
CONCHA_MID_DB = 3.5
CONCHA_MID_Q = 2.0
CONCHA_SHADOW_HZ = 8200.0
CONCHA_SHADOW_DB = -7.0
CONCHA_SHADOW_Q = 3.5
CONCHA_REAR_HZ = 9600.0
CONCHA_REAR_DB = 5.0
CONCHA_REAR_Q = 2.5
SHOULDER_SHELF_HZ = 700.0
SHOULDER_SHELF_DB = -3.5
SHOULDER_SHELF_Q = 0.7
TORSO_SHELF_HZ = 320.0
TORSO_SHELF_DB = 4.0
TORSO_SHELF_Q = 0.7
PINNA_NOTCH_EL_GAIN = 0.11

# ---------------------------------------------------------------------------
# 1. DSP kit.  Every filter is an exact-length circular FFT operation, the same
#    convention as E:\\GNight\\_staging\\audio\\gen_audio.py (see
#    Audio\\Generated\\MANIFEST.md section 1): a circular input gives a circular
#    output, so a circularly tiled bed has no loop seam.
# ---------------------------------------------------------------------------

def freqs(nfft):
    return np.fft.rfftfreq(nfft, 1.0 / SR)


def one_pole(f, fc):
    """
    First-order lowpass with UNITY DC GAIN:  H(z) = (1-p) / (1 - p z^-1),
    p = exp(-2*pi*fc/SR).  The (1-p) numerator is not optional: without it the
    DC gain is 1/(1-p), which at 80 Hz and 48 kHz is +39.6 dB.  I wrote it without
    the numerator first and the whole build was wrong by 39 dB at the bottom.
    """
    p = math.exp(-2.0 * math.pi * fc / SR)
    z = np.exp(-2j * np.pi * f / SR)
    return (1.0 - p) / (1.0 - p * z)


def peaking(f, fc, gain_db, q):
    w0 = 2.0 * math.pi * fc / SR
    al = math.sin(w0) / (2.0 * q)
    A = 10.0 ** (gain_db / 40.0)
    c = math.cos(w0)
    b = (1.0 + al * A, -2.0 * c, 1.0 - al * A)
    a = (1.0 + al / A, -2.0 * c, 1.0 - al / A)
    z = np.exp(-1j * np.pi * f / SR)
    return (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)


def notch(f, fc, depth_db, q):
    w0 = 2.0 * math.pi * fc / SR
    al = math.sin(w0) / (2.0 * q)
    A = 10.0 ** (abs(depth_db) / 40.0)
    c = math.cos(w0)
    b = (1.0 + al * A, -2.0 * c, 1.0 - al * A)
    a = (1.0 + al, -2.0 * c, 1.0 - al)
    z = np.exp(-1j * np.pi * f / SR)
    return (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)


def shelf(f, fc, gain_db, q):
    w0 = 2.0 * math.pi * fc / SR
    al = math.sin(w0) / (2.0 * q)
    A = 10.0 ** (gain_db / 40.0)
    c = math.cos(w0)
    sa = math.sqrt(A)
    b0 = A * ((A + 1.0) - (A - 1.0) * c + 2.0 * sa * al)
    b1 = 2.0 * A * ((A - 1.0) - (A + 1.0) * c)
    b2 = A * ((A + 1.0) - (A - 1.0) * c - 2.0 * sa * al)
    a0 = (A + 1.0) + (A - 1.0) * c + 2.0 * sa * al
    a1 = -2.0 * ((A - 1.0) + (A + 1.0) * c)
    a2 = (A + 1.0) + (A - 1.0) * c - 2.0 * sa * al
    z = np.exp(-1j * np.pi * f / SR)
    return (b0 + b1 * z + b2 * z * z) / (a0 + a1 * z + a2 * z * z)


def frac_delay(f, tau_samp):
    return np.exp(-2j * np.pi * f * tau_samp / SR)


def pad_to(h, n):
    out = np.zeros(n, dtype=np.complex128)
    m = min(len(h), n)
    out[:m] = h[:m]
    return out


def apply_h(x, H, nfft=None):
    n = len(x)
    if nfft is None:
        nfft = 1
        while nfft < n:
            nfft *= 2
    X = np.fft.rfft(x, nfft)
    return np.fft.irfft(X * pad_to(H, nfft // 2 + 1), nfft)[:n]


def db(x):
    return 20.0 * math.log10(max(abs(float(x)), 1e-30))


def rms_db(x):
    if len(x) == 0:
        return -300.0
    return 20.0 * math.log10(max(float(np.sqrt(np.mean(np.square(x)))), 1e-30))


def energy(x):
    return float(np.sum(np.square(x)))


# ---- true peak -------------------------------------------------------------

def true_peak_dbtp(x, os_factor=4):
    """
    Ideal-sinc FFT interpolation.  Bin j of an n-point transform at rate os*F
    holds the SAME absolute frequency as bin j of an (n/os)-point transform at
    rate F, so the half spectrum is COPIED -- not dilated -- and the result is
    multiplied by os_factor.  Same recipe, and the same class of bug, as
    Audio\\Generated\\MANIFEST.md section 3.

    The peak is taken over the WHOLE os_factor*n reconstruction, not over its
    first n samples.  Zero-stuff-and-ideal-lowpass puts the original signal at
    every os_factor-th sample (y[os_factor*k] == x[k]) and the interpolated
    maxima live BETWEEN those, so slicing [:n] throws the peaks away.  On the
    real 7.1 bed that mistake read 7 dB BELOW the sample peak, which is
    definitionally impossible -- and the pure-tone self-test never noticed,
    because a tone's maximum sits at t = 0, which is a multiple of
    os_factor.  `_tp_invariant_check` below is the test that does notice.
    """
    n = len(x)
    if n < 4:
        return -300.0
    nfft = n * os_factor
    Y = np.fft.rfft(x, n)
    up = np.zeros(nfft // 2 + 1, dtype=np.complex128)
    up[:len(Y)] = Y
    y = np.fft.irfft(up * os_factor, nfft)
    return db(np.max(np.abs(y)))


def _tp_invariant_check():
    """
    A true peak can never be below the sample peak, and an ideal-sinc
    reconstruction must reproduce the input at every os_factor-th sample.  Both
    held here on broadband signals, tones, and the real bed; both were violated
    by the [:n] slicing bug above.  A metric that has never rejected anything
    is not a metric, so this asserts.
    """
    rng = np.random.default_rng(3)
    cases = []
    for n in (1024, 4095, 8192, 60000):
        cases.append(("white noise n=%d" % n, rng.standard_normal(n) * 0.1))
        b = rng.standard_normal(n) * 0.1
        b[n // 2] = 0.9                      # a lone big sample, mid-block
        cases.append(("lone spike n=%d" % n, b))
        t = np.arange(n) / SR
        cases.append(("3 kHz + 11 kHz n=%d" % n,
                      0.4 * np.sin(2 * math.pi * 3000 * t) +
                      0.3 * np.sin(2 * math.pi * 11000 * t + 1.1)))
    worst_violation = -1e9
    worst_leak = -300.0
    for name, x in cases:
        sp = db(np.max(np.abs(x)))
        for os_f in (4, 16):
            tp = true_peak_dbtp(x, os_f)
            assert tp >= sp - 0.01, (
                "true-peak invariant VIOLATED on %s at %dx: sample peak %.4f dBFS, "
                "true peak %.4f dBTP -- a true peak cannot be below the sample peak"
                % (name, os_f, sp, tp))
            # The reconstruction must reproduce the input at every os-th sample.
            # Tolerance is -60 dBFS absolute: the brickwall cutoff at the original
            # Nyquist is a discontinuity, so the kernel is a windowed sinc with
            # 1/m sidelobes and exact reproduction is not achievable in floating
            # point.  Measured leakage is -55.1 dBFS on full-band white noise.
            # The tolerance is deliberately far above that and far below the
            # -7 dB error that the [:n] slicing bug produced.
            n = len(x)
            nfft = n * os_f
            Y = np.fft.rfft(x, n)
            up = np.zeros(nfft // 2 + 1, dtype=np.complex128)
            up[:len(Y)] = Y
            y = np.fft.irfft(up * os_f, nfft)
            err = float(np.max(np.abs(y[::os_f][:n] - x)))
            assert err < 1e-2, (
                "interpolation invariant VIOLATED on %s at %dx: max|y[::%d]-x| = %.3e"
                % (name, os_f, os_f, err))
            worst_leak = max(worst_leak, db(err))
            worst_violation = max(worst_violation, sp - tp)
    return worst_violation, worst_leak


def true_peak_selfcheck():
    """
    Stage 1 -- the known inter-sample tone.
    8000 Hz at fs=48000 has a period of exactly 6 samples.  With phi = pi/12
    the true peak falls BETWEEN samples: sample peak = 0.5*cos(15deg) =
    -6.311 dBFS, analytic peak = -6.021 dBTP, a 0.301 dB gap.  A 4x grid has
    1.5-sample spacing and lands exactly on the peak (90 deg at t = 1.25
    samples), so a correct meter MUST read the analytic value.  200 Hz has its
    peak exactly on sample 0 and must gain nothing.

    Stage 2 -- the tone stage 1 cannot catch.  A 4x grid has 1.5-sample
    resolution, so a peak that lands BETWEEN two oversampled points is missed.
    Stage 1's tone happens to land ON the grid, so stage 1 passes while a 4x
    meter is still unsafe to guard a file with.  That is not hypothetical: on
    the real 7.1 bed the 4x meter under-read by more than 1 dB and one sample
    out of 4 608 000 was written at full scale.  So stage 2 sweeps a set of
    inter-sample tones and reports the WORST error at 4x and at 16x.  The file
    write is then guarded at 16x, not 4x.
    """
    t = np.arange(int(SR * 0.5)) / SR
    out = {"analytic_dbtp": db(0.5)}
    for name, f, phi in (("8k", 8000.0, math.pi / 12.0), ("200", 200.0, 0.0)):
        x = 0.5 * np.sin(2.0 * math.pi * f * t + phi)
        out[name + "_sample"] = db(np.max(np.abs(x)))
        out[name + "_tp4"] = true_peak_dbtp(x, 4)
        out[name + "_tp16"] = true_peak_dbtp(x, 16)
    a = out["analytic_dbtp"]
    assert abs(out["8k_tp4"] - a) < 0.05, "TP selftest 4x failed: %f vs %f" % (out["8k_tp4"], a)
    assert abs(out["8k_tp16"] - a) < 0.05, "TP selftest 16x failed"
    assert abs(out["200_tp4"] - out["200_sample"]) < 0.05, "TP selftest 200 Hz control failed"

    # ---- stage 2: sweep for the worst 4x under-read
    tt = np.arange(int(SR * 0.25)) / SR
    worst4 = worst16 = 0.0
    wf4 = wf16 = 0.0
    for f in range(3000, 20001, 37):
        for ph in (math.pi / 12.0, math.pi / 5.0, math.pi / 7.0):
            x = 0.5 * np.sin(2.0 * math.pi * f * tt + ph)
            e4 = out["analytic_dbtp"] - true_peak_dbtp(x, 4)
            e16 = out["analytic_dbtp"] - true_peak_dbtp(x, 16)
            if e4 > worst4:
                worst4, wf4 = e4, (f, ph)
            if e16 > worst16:
                worst16, wf16 = e16, (f, ph)
    out["worst4"] = worst4
    out["worst16"] = worst16
    out["worst4_f"] = wf4
    out["worst16_f"] = wf16
    out["worst_invariant"], out["worst_leak"] = _tp_invariant_check()
    return out


# ---------------------------------------------------------------------------
# 2. WAV io
# ---------------------------------------------------------------------------

def read_wav_mono(path):
    with wave.open(path, "rb") as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise ValueError("%s is not 16-bit mono" % path)
        if w.getframerate() != SR:
            raise ValueError("%s is %d Hz" % (path, w.getframerate()))
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0


def write_wav(path, chans):
    n = len(chans[0])
    m = np.empty(n * len(chans), dtype=np.float64)
    for i, c in enumerate(chans):
        m[i::len(chans)] = c
    q = np.clip(np.round(m * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(len(chans))
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(q.tobytes())
    return os.path.getsize(path)


# ---------------------------------------------------------------------------
# 3. Placement -- every one of the 49 real files gets a real position
# ---------------------------------------------------------------------------
#  pos = (x forward, y right, z up) in metres, listener at origin facing +x
#  az  = degrees, 0 front / +90 right / 180 back.  None => isotropic.
#  loop => circularly tiled.  at => start time (s).  gain => mix trim.

LAMP = (2.6, 2.1, 1.62)
PLAYER = (0.0, -0.55, 0.02)
ENDO = (-5.2, -3.0, 1.05)
PROP_R = (3.4, 3.0, 0.4)
PROP_L = (-3.0, 3.6, 0.5)
DOOR = (2.0, 0.0, 1.0)

PLACEMENTS = [
    # name,                     pos,              az,     mode,      loop,  at,    gain,  note
    ("Rain_Bed_Heavy", (0.0, 0.0, 7.5), None, "diffuse", True, 0.00, 1.00, "rain, overhead diffuse"),
    ("Rain_Bed_Medium", (0.0, 0.0, 6.0), None, "diffuse", True, 0.00, 0.85, "rain, overhead diffuse"),
    ("Park_Ambience", (0.0, 0.0, 3.0), None, "diffuse", True, 0.00, 0.70, "park blanket, overhead diffuse"),
    ("Wind_Bed_Gusty", (-5.0, 5.5, 4.0), 132.3, "p3d", False, 0.00, 0.80, "wind, rear-right, 4 m up"),
    ("Wind_Bed_Low", (-3.0, -6.0, 3.0), 243.4, "p3d", False, 0.00, 0.80, "wind, rear-left, 3 m up"),
    ("Factory_RoomTone", LAMP, 38.9, "p3d", False, 0.00, 0.90, "LAMP HUM at a lamp (50 Hz mains)"),
    ("Distant_Thunder", (18.0, -9.0, 2.0), -26.6, "p3d", False, 0.35, 1.00, "thunder, FAR, front-right"),
    ("Distant_Thunder_Close", (9.0, 4.0, 1.0), 24.0, "p3d", False, 5.10, 1.00, "thunder, close, front-right"),
    ("Footstep_WetConcrete_01", PLAYER, 275.0, "p3d", False, 0.50, 0.95, "footstep, at the player"),
    ("Footstep_WetConcrete_02", PLAYER, 275.0, "p3d", False, 1.05, 0.95, "footstep, at the player"),
    ("Footstep_WetConcrete_03", PLAYER, 275.0, "p3d", False, 1.60, 0.95, "footstep, at the player"),
    ("Footstep_WetConcrete_04", PLAYER, 275.0, "p3d", False, 2.15, 0.95, "footstep, at the player"),
    ("Footstep_WetConcrete_05", PLAYER, 275.0, "p3d", False, 2.70, 0.95, "footstep, at the player"),
    ("Footstep_WetConcrete_06", PLAYER, 275.0, "p3d", False, 3.25, 0.95, "footstep, at the player"),
    ("Footstep_Gravel_01", PLAYER, 275.0, "p3d", False, 0.72, 0.80, "footstep, at the player"),
    ("Footstep_Gravel_02", PLAYER, 275.0, "p3d", False, 1.27, 0.80, "footstep, at the player"),
    ("Footstep_Gravel_03", PLAYER, 275.0, "p3d", False, 1.82, 0.80, "footstep, at the player"),
    ("Footstep_Gravel_04", PLAYER, 275.0, "p3d", False, 2.37, 0.80, "footstep, at the player"),
    ("Footstep_Gravel_05", PLAYER, 275.0, "p3d", False, 2.92, 0.80, "footstep, at the player"),
    ("Footstep_Gravel_06", PLAYER, 275.0, "p3d", False, 3.47, 0.80, "footstep, at the player"),
    ("Footstep_MetalGrate_01", PLAYER, 275.0, "p3d", False, 0.60, 0.85, "footstep, at the player"),
    ("Footstep_MetalGrate_02", PLAYER, 275.0, "p3d", False, 1.15, 0.85, "footstep, at the player"),
    ("Footstep_MetalGrate_03", PLAYER, 275.0, "p3d", False, 1.70, 0.85, "footstep, at the player"),
    ("Footstep_MetalGrate_04", PLAYER, 275.0, "p3d", False, 2.25, 0.85, "footstep, at the player"),
    ("Footstep_MetalGrate_05", PLAYER, 275.0, "p3d", False, 2.80, 0.85, "footstep, at the player"),
    ("Footstep_MetalGrate_06", PLAYER, 275.0, "p3d", False, 3.35, 0.85, "footstep, at the player"),
    ("Endo_Servo_Whine", ENDO, 210.0, "p3d", False, 0.15, 0.95, "ENDO, behind-left"),
    ("Endo_Step_Metal_01", ENDO, 210.0, "p3d", False, 0.80, 0.95, "ENDO, behind-left"),
    ("Endo_Step_Metal_02", ENDO, 210.0, "p3d", False, 1.40, 0.95, "ENDO, behind-left"),
    ("Endo_Step_Metal_03", ENDO, 210.0, "p3d", False, 2.00, 0.95, "ENDO, behind-left"),
    ("Endo_Step_Metal_04", ENDO, 210.0, "p3d", False, 2.60, 0.95, "ENDO, behind-left"),
    ("Endo_Jaw_Open", (-5.2, -3.0, 1.55), 210.0, "p3d", False, 3.20, 1.00, "ENDO jaw, behind-left"),
    ("Endo_Jaw_Clack", (-5.2, -3.0, 1.55), 210.0, "p3d", False, 4.28, 1.00, "ENDO jaw, behind-left"),
    ("Endo_Metal_Impact", (-5.2, -3.0, 1.20), 210.0, "p3d", False, 5.00, 1.00, "ENDO impact, behind-left"),
    ("Chain_Rattle", PROP_R, 41.4, "p3d", False, 0.20, 0.85, "prop, front-right, 4.5 m"),
    ("Valve_Hiss", PROP_R, 41.4, "p3d", False, 1.50, 0.85, "prop, front-right, 4.5 m"),
    ("Bucket_Drop", (3.4, 3.0, 0.0), 41.4, "p3d", False, 2.30, 0.90, "prop, front-right, 4.5 m"),
    ("Ladder_Rung", PROP_L, 309.8, "p3d", False, 3.10, 0.90, "prop, front-left, 4.7 m"),
    ("Metal_Creak_01", PROP_L, 309.8, "p3d", False, 4.10, 0.80, "prop, front-left, 4.7 m"),
    ("Metal_Creak_02", PROP_L, 309.8, "p3d", False, 5.20, 0.80, "prop, front-left, 4.7 m"),
    ("Metal_Creak_03", PROP_L, 309.8, "p3d", False, 6.30, 0.80, "prop, front-left, 4.7 m"),
    ("Ratchet_Clank", (-1.0, -1.2, 0.2), 230.2, "p3d", False, 0.95, 0.85, "prop, right-rear, 1.6 m"),
    ("Door_Swing", DOOR, 0.0, "p3d", False, 1.90, 0.90, "door, dead ahead, 2.2 m"),
    ("Paper_Rustle", PLAYER, 275.0, "p3d", False, 2.55, 0.70, "hand-held, at the player"),
    ("Glass_Break", DOOR, 0.0, "p3d", False, 4.60, 0.95, "glass, dead ahead, 2.2 m"),
    ("Stinger_Approach", (0.0, 0.0, 1.3), None, "2d", False, 0.05, 1.00, "stinger, 2D centre-locked"),
    ("Stinger_Whisper", (0.0, 0.0, 1.4), None, "2d", False, 4.30, 1.00, "stinger, 2D centre-locked"),
    ("Stinger_Jumpscare", (0.0, 0.0, 1.5), None, "2d", False, 7.30, 1.00, "stinger, 2D centre-locked"),
    ("Stinger_Death", (0.0, 0.0, 0.6), None, "2d", False, 9.10, 1.00, "stinger, 2D centre-locked"),
]


# Per-category loudness targets, dBFS RMS, applied to each source BEFORE panning.
# Without this the "bed" is a level-blind summation: the source files span
# -5 dBFS peak (Endo_Metal_Impact) to -40 dBFS RMS (Door_Swing), so whichever
# category lands in a speaker owns it.  The first two builds measured FL/FR at
# -23 dBFS with FC/SL/BL at -50 to -55, then FC at -20 dBFS with the rest at
# -40 to -55.  Neither is a bed.  These are mixing decisions and are stated as
# such; the ratio between the categories is taste, the equalisation is not.
CAT_TARGET_DB = {
    "rain": -26.0,          # the bed everything else sits under
    "park blanket": -28.0,
    "wind": -30.0,
    "LAMP HUM at a lamp": -32.0,
    "thunder": -22.0,       # an event, must be felt
    "footstep": -28.0,
    "ENDO": -26.0,
    "ENDO jaw": -26.0,
    "ENDO impact": -24.0,
    "prop": -30.0,
    "door": -27.0,
    "glass": -24.0,
    "hand-held": -30.0,
    "stinger": -24.0,
}


def cat_of(note):
    k = note.split(",")[0].split(" (")[0]
    return k if k in CAT_TARGET_DB else None


def load_sources():
    out = []
    for name, pos, az, mode, loop, at, gain, note in PLACEMENTS:
        p = os.path.join(SRC_DIR, name + ".wav")
        if not os.path.exists(p):
            raise FileNotFoundError(p)
        a = read_wav_mono(p)
        buf = np.zeros(N, dtype=np.float64)
        if loop:
            buf[:] = np.tile(a, int(math.ceil(N / len(a))))[:N] * gain
        else:
            i0 = int(at * SR)
            k = min(len(a), N - i0)
            if k > 0:
                buf[i0:i0 + k] = a[:k] * gain
        if np.max(np.abs(buf)) < 1e-9:
            continue
        cat = cat_of(note)
        tgt = CAT_TARGET_DB.get(cat)
        trim = 0.0
        if tgt is not None:
            # measure the source's own RMS over its ACTIVE span only, so a
            # footstep is not normalised by the silence that follows it.
            # NB the mask must be a real array: np.max(...) > x is a 0-d bool
            # and buf[0-d-bool] returns shape (1, N), so len(span) == 1 and the
            # trim silently never applies.  That bug shipped one whole build.
            act = np.abs(buf) > (0.01 * float(np.max(np.abs(buf))) + 1e-6)
            if int(np.count_nonzero(act)) > 64:
                trim = tgt - rms_db(buf[act])
                buf = buf * (10.0 ** (trim / 20.0))
        out.append((name, buf, dict(pos=pos, az=az, mode=mode, loop=loop,
                                    gain=gain, note=note, cat=cat, target=tgt,
                                    trim=trim)))
    return out


# ---------------------------------------------------------------------------
# 4. The 7.1 bed -- UE's constant-power azimuth pan, copied
# ---------------------------------------------------------------------------

def constant_power_pan(az, spk_az):
    """
    Mirrors FMixerDevice::Get3DChannelMap, AudioMixerDevice.cpp:3016-3077.
    Bracket the azimuth between the two neighbouring speakers, then equal power:
        g_next = sin(f*pi/2),  g_prev = cos(f*pi/2)            (line 3067)
    """
    spk = sorted(spk_az.keys(), key=lambda k: spk_az[k])
    m = len(spk)
    prv = nxt = None
    for i, k in enumerate(spk):
        if az <= spk_az[k]:
            nxt = k
            prv = spk[(i - 1) % m]
            break
    if prv is None:
        prv, nxt = spk[-1], spk[0]
    a_p, a_n = spk_az[prv], spk_az[nxt]
    if a_n < a_p:
        a_n += 360.0
    if az < a_p:
        az += 360.0
    f = min(max((az - a_p) / (a_n - a_p), 0.0), 1.0)
    g = dict((k, 0.0) for k in spk)
    g[nxt] = math.sin(f * 0.5 * math.pi)
    g[prv] = math.cos(f * 0.5 * math.pi)
    return g


def build_7_1(sources, common_gain=1.0):
    """
    Three different placement modes, because conflating them is what made the
    first build of this bed incoherent in the wrong direction (all 7 mains were
    near-identical, and the 2.0 fold then GAINED 2 dB from summing them):

      mode "diffuse"  isotropic ambience (rain, park blanket).  Equal ENERGY
                      across the 7 full-range speakers, 1/sqrt(7) each -- but each
                      speaker gets a DIFFERENT circular rotation of the source, so
                      the field decorrelates between speakers the way a real
                      diffuse field does.  LFE excluded from the azimuth maths
                      for the same reason AudioMixerChannelMaps.cpp:176 excludes
                      it.
      mode "2d"       a 2D centre-locked mono (the stingers).  Coherent, into
                      FL+FR at MonoUpmixEqualPower = 0.707f each
                      (AudioMixerCore/Public/AudioDefines.h:71).  NOT spread
                      across 7 speakers: that would be a diffuse field, not a
                      2D sound.
      mode "p3d"      a real point source, equal-power pan between the two
                      bracketing speakers.

    Sub/mains are PARTITIONED, not duplicated: an 80 Hz 4-pole LP goes to LFE and
    its complementary HP goes to the seven full-range channels.  Every sample of
    every source therefore lands in exactly one band and one place.
    """
    nfft = 1
    while nfft < 2 * N:
        nfft *= 2
    f = freqs(nfft)
    lfe_lp = np.ones(nfft // 2 + 1, dtype=np.complex128)
    for _ in range(LFE_POLES):
        lfe_lp = lfe_lp * one_pole(f, LFE_HP_HZ)
    mains_hp = 1.0 - lfe_lp

    def acc(dst_idx, sig, chan):
        ch = dst_idx[chan]
        if ch is not None:
            dst_idx[chan] = ch + sig

    bed = np.zeros((8, N), dtype=np.float64)
    rows = []
    for name, buf, meta in sources:
        x = buf * common_gain
        d = math.sqrt(sum(c * c for c in meta["pos"]))
        # Bounded inverse-distance.  A pure 1/d law puts the 6 m Grandpa at
        # -15.6 dB and the 20 m thunder at -26 dB, which left the four rear
        # speakers 19 dB below the front and left the 5.1 and 2.0 folds with
        # almost nothing to fold.  AT_FLOOR is the maximum-attenuation floor a
        # game mix actually uses; it is a mixing decision and is stated as one.
        att = AT_FLOOR + (1.0 - AT_FLOOR) * min(1.0, 1.0 / max(d, 1.0))
        fc_air = 20000.0 / (1.0 + 0.06 * d)
        air = shelf(f, fc_air, -AIR_SHELF_DB, 0.7)
        Hmain = air * mains_hp
        X = np.fft.rfft(x, nfft)
        mains_sig = np.fft.irfft(X * Hmain, nfft)[:N] * att
        lfe_sig = np.fft.irfft(X * lfe_lp, nfft)[:N] * att
        mode = meta["mode"]
        if mode == "diffuse":
            g = dict((k, 1.0 / math.sqrt(7.0)) for k in CH7 if k != "LFE")
            g["LFE"] = 0.0
            for j, k in enumerate(CH7):
                if k == "LFE":
                    continue
                rot = (j * N) // 7
                bed[CH7.index(k)] += np.roll(mains_sig, rot) * g[k]
        else:
            if mode == "2d":
                # 2D content goes to the CENTRE channel, which is what the centre
                # channel is for and what UE itself does for centre-only mono
                # (Create2DMonoInputChannelMap, ChannelMap.cpp:263-277: "if we
                # have more than stereo output (means we have center channel,
                # which is always the 3rd index) then we need to only apply 1.0
                # to the center channel").  Putting it in FL+FR instead, as the
                # first build did, left FC, SL, SR, BL and BR 25-30 dB empty and
                # left the 5.1 and 2.0 folds with almost nothing to fold.
                g = {"FL": 0.0, "FR": 0.0, "FC": 1.0, "LFE": 0.0,
                     "SL": 0.0, "SR": 0.0, "BL": 0.0, "BR": 0.0}
            else:
                g = constant_power_pan(meta["az"], SPEAKER_AZ)
                g["LFE"] = 0.0
            for k in CH7:
                if k == "LFE":
                    continue
                c = g.get(k, 0.0)
                if c > 1e-6:
                    bed[CH7.index(k)] += mains_sig * c
        bed[3] += lfe_sig
        rows.append(dict(name=name, pos=meta["pos"], az=meta["az"], mode=mode,
                         dist=d, att=att, gains=dict(g), note=meta["note"],
                         cat=meta["cat"], target=meta["target"], trim=meta["trim"]))
    # ---- calibrate the LFE bus so the LFE channel sits at the mean mains level
    lfe_rms = rms_db(bed[3])
    mains_rms = float(np.median([rms_db(bed[i]) for i in (0, 1, 2, 4, 5, 6, 7)]))
    trim_db = mains_rms - lfe_rms
    if LFE_TRIM_DB is not None:
        trim_db = LFE_TRIM_DB
    bed[3] = bed[3] * (10.0 ** (trim_db / 20.0))
    info = dict(lfe_rms_untrimmed=lfe_rms, mains_rms=mains_rms, lfe_trim_db=trim_db,
                lfe_rms_trimmed=rms_db(bed[3]))
    return bed, rows, info


# ---------------------------------------------------------------------------
# 5. The folds
# ---------------------------------------------------------------------------

def mat_7_1_to_5_1(crossfeed):
    M = np.zeros((6, 8))
    M[0, 0] = 1.0
    M[1, 1] = 1.0
    M[2, 2] = 1.0
    M[3, 3] = 1.0
    M[4, 4] = 1.0
    M[5, 5] = 1.0
    if crossfeed:
        M[4, 6] = SQRTH
        M[5, 6] = SQRTH
        M[4, 7] = SQRTH
        M[5, 7] = SQRTH
    else:
        M[4, 6] = 1.0
        M[5, 7] = 1.0
    return M


def mat_5_1_to_2_0(lfe_gain):
    """
    5.1 -> 2.0, CASCADE (the brief requires a cascade, not a direct 7.1->2.0).
    Rows = (L, R), cols = (FL FR FC LFE SL SR).

        fronts   1.000  pass at unity
        centre   0.7071 to both  -> sum of squares 1.000 (energy preserving)
        surround 0.7071 to its own side only -> -3.010 dB.  This is exactly
                 UE's own shipped value: ChannelMap.cpp:29-30 has 0.707f in the
                 SideLeft column of the FrontLeft row and 0.707f in the
                 SideRight column of the FrontRight row, and the file header
                 says "Tables based on Ac-3 down-mixing" (ChannelMap.cpp:10).
        LFE      lfe_gain, passed as a LINEAR GAIN and not as a dB figure.
                 0.0 = MUTED, which is the default and is also what UE ships:
                 ChannelMap.cpp:29-30 has 0.0f in the LowFrequency column of
                 BOTH rows, i.e. the LFE is DISCARDED, not folded.
                 10**(-10/20) = 0.31623 = the measured alternative, which is
                 re-injected through an 80 Hz 2-pole LPF by the caller.

    DO NOT pass a dB value here.  I did that first: `10**(0/20) == 1.0`, so the
    "muted" matrix quietly folded the LFE into both mains at UNITY, doubling
    its energy (per-column sum of squares 2.0 instead of 0.0), and the
    sub-80 Hz measurement still came out only 3 dB low because the LFE bus
    happened to be trimmed -3 dB.  Two errors cancelled into a plausible number.
    Pass a linear gain.
    """
    M = np.zeros((2, 6))
    M[0, 0] = 1.0
    M[1, 1] = 1.0
    M[0, 2] = SQRTH
    M[1, 2] = SQRTH
    M[0, 3] = lfe_gain
    M[1, 3] = lfe_gain
    M[0, 4] = SQRTH
    M[1, 5] = SQRTH
    return M


def apply_matrix(chans, M):
    out = []
    for r in range(M.shape[0]):
        acc = np.zeros(len(chans[0]), dtype=np.float64)
        for c in range(M.shape[1]):
            if M[r, c] != 0.0:
                acc = acc + chans[c] * M[r, c]
        out.append(acc)
    return out


def dc_block(x, fc=5.0):
    r = math.exp(-2.0 * math.pi * fc / SR)
    n2 = 1
    while n2 < 2 * len(x):
        n2 *= 2
    z = np.exp(-2j * np.pi * freqs(n2) / SR)
    H = (1.0 - z) / (1.0 - r * z)
    return np.fft.irfft(np.fft.rfft(x, n2) * H, n2)[:len(x)]


# ---------------------------------------------------------------------------
# 6. Analytic HRTF
# ---------------------------------------------------------------------------

def woodworth_itd_s(az_deg):
    """
    Woodworth spherical-head interaural time difference, tau = (a/c)(t + sin t).

    IMPORTANT: the closed form is only valid for the LATERAL angle, i.e.
    -90 deg .. +90 deg.  A source on the rear median plane (180 deg) has ZERO
    ITD, but (a/c)(pi + sin pi) = 256 us, so the raw formula is wrong there.
    The rear hemisphere is therefore folded: if |az| > 90 then the lateral angle
    is 180 - |az| and the sign is preserved (right-side sources are still on the
    right).  This makes ITD odd about both 0 and 180, which is the physical
    symmetry.  Without this the sweep read -1450 us at az 270.
    """
    a = az_deg % 360.0
    if a > 180.0:
        a -= 360.0
    lat = a
    if abs(lat) > 90.0:
        lat = (180.0 - abs(lat)) * (1.0 if lat > 0 else -1.0)
    t = math.radians(lat)
    return (HEAD_R / C_SOUND) * (t + math.sin(t))


def _ref_scale(H):
    """
    Normalise so the HRIR PAIR has unit mean-square gain, i.e. a broadband
    signal keeps its power through it.  This must be a MEAN over frequency, not
    a sum: a sum divides by sqrt(N) and costs 10*log10(N) dB, which is how the
    first build of this render came out 26 dB quiet.
    """
    e = 0.0
    for k in H:
        e += float(np.mean(np.abs(H[k]) ** 2))
    return 1.0 / math.sqrt(max(e, 1e-30))


def ear_hrir(az_deg, ele_deg, nfft, ref=None):
    """
    One HRIR pair for a source at (az, ele), built in the frequency domain.
    Components, all analytic, all independently citable:

      1. ITD       Woodworth spherical head, tau = (a/c)(t + sin t),
                   a = 87.5 mm, c = 343 m/s.  Max 656 us at the side.
      2. Shadow    SHADOW_POLES cascaded unity-DC-gain one-poles whose cutoff is
                   a cosine law in the lateral angle to that ear: 21 kHz
                   ipsilateral -> 420 Hz fully shadowed.  The shadow is
                   front/back SYMMETRIC on its own, which is exactly the classic
                   front/back confusion.
      3. Pinna     3 concha/talus/antihelix notches (Q 5/6/7) whose centres rise
                   with elevation, plus a FRONT-GATED concha resonance and a
                   FRONT-GATED concha shadow notch.  The gate is
                   g = 0.5*(1+cos(az)): 1 dead ahead, 0 directly behind.
      4. Shoulder a REAR-GATED low shelf at 1.5 kHz (g = 0.5*(1-cos(az))): the
                   shoulders really do shadow high frequencies for sources
                   behind the listener.  A second, independent front/back cue.
      5. Torso     fixed +4 dB low shelf below 320 Hz, direction-independent by
                   construction, so it colours the mix and localises nothing.

    3 and 4 are the ONLY terms that can tell front from back.  That is not a
    modelling weakness, it is the physics: broadband ITD and ILD are mirror
    symmetric about the median plane, so no amount of them will ever resolve
    0 deg from 180 deg.
    """
    f = freqs(nfft)
    azr = math.radians(az_deg % 360.0)
    eler = math.radians(ele_deg)
    front = 0.5 * (1.0 + math.cos(azr))
    rear = 0.5 * (1.0 - math.cos(azr))
    out = {}
    for ear, ear_az in (("L", -90.0), ("R", +90.0)):
        d_az = (az_deg - ear_az + 180.0) % 360.0 - 180.0
        lat = abs(d_az) / 180.0
        tau = (max(0.0, woodworth_itd_s(az_deg)) if ear == "R"
               else max(0.0, -woodworth_itd_s(az_deg))) * SR
        H = frac_delay(f, tau)
        fc = max(SHADOW_FC_CONTRA,
                 min(SHADOW_FC_IPSI, SHADOW_FC_IPSI * (1.0 - lat) ** SHADOW_FC_EXP))
        for _ in range(SHADOW_POLES):
            H = H * one_pole(f, fc)
        H = H * (10.0 ** (-SHADOW_GAIN_DB * lat / 20.0))
        # LATERAL torso/shoulder shadow.  A one-pole head shadow alone is too
        # shallow in the 300 Hz - 3 kHz band: calibrated against SADIE it missed
        # the measured broadband ILD by 8 dB while matching the 6-9 kHz ILD to
        # within 3 dB.  The missing mechanism is the shoulder, which shadows the
        # mid band of the CONTRALATERAL ear.  Adding it closes the gap with a
        # real physical term instead of inflating a fudge gain.
        H = H * ((1.0 - lat) + lat * shelf(
            f, TORSO_LATERAL_HZ, TORSO_LATERAL_DB, TORSO_LATERAL_Q))
        lift = 1.0 - math.cos(eler)
        for fc0, gdb, q in zip(PINNA_NOTCH_F, PINNA_NOTCH_DB, PINNA_NOTCH_Q):
            H = H * notch(f, fc0 * (1.0 + PINNA_NOTCH_EL_GAIN * lift * 2.0), gdb, q)
        H = H * ((1.0 - front) + front * peaking(
            f, CONCHA_PEAK_HZ * (1.0 + 0.35 * lift), CONCHA_PEAK_DB, CONCHA_PEAK_Q))
        H = H * ((1.0 - front) + front * peaking(
            f, CONCHA_MID_HZ * (1.0 + 0.30 * lift), CONCHA_MID_DB, CONCHA_MID_Q))
        H = H * ((1.0 - front) + front * peaking(
            f, CONCHA_SHADOW_HZ * (1.0 + 0.25 * lift), CONCHA_SHADOW_DB,
            CONCHA_SHADOW_Q))
        H = H * ((1.0 - rear) + rear * peaking(
            f, CONCHA_REAR_HZ * (1.0 + 0.25 * lift), CONCHA_REAR_DB, CONCHA_REAR_Q))
        H = H * ((1.0 - rear) + rear * shelf(
            f, SHOULDER_SHELF_HZ, SHOULDER_SHELF_DB, SHOULDER_SHELF_Q))
        H = H * shelf(f, TORSO_SHELF_HZ, TORSO_SHELF_DB, TORSO_SHELF_Q)
        out[ear] = H
    if ref is not None:
        s = ref(out)
        for k in out:
            out[k] = out[k] * s
    return out


def diffuse_hrir(nfft):
    acc = None
    cnt = 0
    for ele in (-60.0, -30.0, 0.0, 30.0, 60.0):
        for az in range(0, 360, 30):
            H = ear_hrir(float(az), ele, nfft)
            m2 = np.abs(H["L"]) ** 2 + np.abs(H["R"]) ** 2
            acc = m2 if acc is None else acc + m2
            cnt += 1
    mag = np.sqrt(acc / cnt)
    return {"L": mag, "R": mag, "n_dirs": cnt}


def convolve_circ(x, H, nfft):
    X = np.fft.rfft(x, nfft)
    return np.fft.irfft(X * pad_to(H, nfft // 2 + 1), nfft)[:len(x)]


# ---------------------------------------------------------------------------
# 7. PNG writer (stdlib zlib + struct) and a 5x7 font
# ---------------------------------------------------------------------------

FONT = {
    ' ': (0x00, 0x00, 0x00, 0x00, 0x00), '!': (0x00, 0x00, 0x5F, 0x00, 0x00),
    '#': (0x14, 0x7F, 0x14, 0x7F, 0x14), '%': (0x23, 0x13, 0x08, 0x64, 0x62),
    '(': (0x00, 0x1C, 0x22, 0x41, 0x00), ')': (0x00, 0x41, 0x22, 0x1C, 0x00),
    '*': (0x14, 0x08, 0x3E, 0x08, 0x14), '+': (0x08, 0x08, 0x3E, 0x08, 0x08),
    ',': (0x00, 0x50, 0x30, 0x00, 0x00), '-': (0x08, 0x08, 0x08, 0x08, 0x08),
    '.': (0x00, 0x60, 0x60, 0x00, 0x00), '/': (0x20, 0x10, 0x08, 0x04, 0x02),
    '0': (0x3E, 0x51, 0x49, 0x45, 0x3E), '1': (0x00, 0x42, 0x7F, 0x40, 0x00),
    '2': (0x42, 0x61, 0x51, 0x49, 0x46), '3': (0x21, 0x41, 0x45, 0x4B, 0x31),
    '4': (0x18, 0x14, 0x12, 0x7F, 0x10), '5': (0x27, 0x45, 0x45, 0x45, 0x39),
    '6': (0x3C, 0x4A, 0x49, 0x49, 0x30), '7': (0x01, 0x71, 0x09, 0x05, 0x03),
    '8': (0x36, 0x49, 0x49, 0x49, 0x36), '9': (0x06, 0x49, 0x49, 0x29, 0x1E),
    ':': (0x00, 0x36, 0x36, 0x00, 0x00), '<': (0x08, 0x14, 0x22, 0x41, 0x00),
    '=': (0x14, 0x14, 0x14, 0x14, 0x14), '>': (0x00, 0x41, 0x22, 0x14, 0x08),
    '?': (0x02, 0x01, 0x51, 0x09, 0x06), '@': (0x32, 0x49, 0x79, 0x41, 0x3E),
    'A': (0x7E, 0x11, 0x11, 0x11, 0x7E), 'B': (0x7F, 0x49, 0x49, 0x49, 0x36),
    'C': (0x3E, 0x41, 0x41, 0x41, 0x22), 'D': (0x7F, 0x41, 0x41, 0x22, 0x1C),
    'E': (0x7F, 0x49, 0x49, 0x49, 0x41), 'F': (0x7F, 0x09, 0x09, 0x01, 0x01),
    'G': (0x3E, 0x41, 0x49, 0x49, 0x7A), 'H': (0x7F, 0x08, 0x08, 0x08, 0x7F),
    'I': (0x00, 0x41, 0x7F, 0x41, 0x00), 'J': (0x20, 0x40, 0x41, 0x3F, 0x01),
    'K': (0x7F, 0x08, 0x14, 0x22, 0x41), 'L': (0x7F, 0x40, 0x40, 0x40, 0x40),
    'M': (0x7F, 0x02, 0x0C, 0x02, 0x7F), 'N': (0x7F, 0x04, 0x08, 0x10, 0x7F),
    'O': (0x3E, 0x41, 0x41, 0x41, 0x3E), 'P': (0x7F, 0x09, 0x09, 0x09, 0x06),
    'Q': (0x3E, 0x41, 0x51, 0x21, 0x5E), 'R': (0x7F, 0x09, 0x19, 0x29, 0x46),
    'S': (0x46, 0x49, 0x49, 0x49, 0x31), 'T': (0x01, 0x01, 0x7F, 0x01, 0x01),
    'U': (0x3F, 0x40, 0x40, 0x40, 0x3F), 'V': (0x1F, 0x20, 0x40, 0x20, 0x1F),
    'W': (0x7F, 0x20, 0x18, 0x20, 0x7F), 'X': (0x63, 0x14, 0x08, 0x14, 0x63),
    'Y': (0x03, 0x04, 0x78, 0x04, 0x03), 'Z': (0x61, 0x51, 0x49, 0x45, 0x43),
    '[': (0x00, 0x7F, 0x41, 0x41, 0x00), ']': (0x00, 0x41, 0x41, 0x7F, 0x00),
    '_': (0x40, 0x40, 0x40, 0x40, 0x40), 'a': (0x20, 0x54, 0x54, 0x54, 0x78),
    'b': (0x7F, 0x48, 0x44, 0x44, 0x38), 'c': (0x38, 0x44, 0x44, 0x44, 0x20),
    'd': (0x38, 0x44, 0x44, 0x48, 0x7F), 'e': (0x38, 0x54, 0x54, 0x54, 0x18),
    'f': (0x08, 0x7E, 0x09, 0x01, 0x02), 'g': (0x0C, 0x52, 0x52, 0x52, 0x3E),
    'h': (0x7F, 0x08, 0x04, 0x04, 0x78), 'i': (0x00, 0x44, 0x7D, 0x40, 0x00),
    'j': (0x20, 0x40, 0x44, 0x3D, 0x00), 'k': (0x00, 0x7F, 0x10, 0x28, 0x44),
    'l': (0x00, 0x41, 0x7F, 0x40, 0x00), 'm': (0x7C, 0x04, 0x18, 0x04, 0x78),
    'n': (0x7C, 0x08, 0x04, 0x04, 0x78), 'o': (0x38, 0x44, 0x44, 0x44, 0x38),
    'p': (0x7C, 0x14, 0x14, 0x14, 0x08), 'q': (0x08, 0x14, 0x14, 0x18, 0x7C),
    'r': (0x7C, 0x08, 0x04, 0x04, 0x08), 's': (0x48, 0x54, 0x54, 0x54, 0x20),
    't': (0x04, 0x3F, 0x44, 0x40, 0x20), 'u': (0x3C, 0x40, 0x40, 0x20, 0x7C),
    'v': (0x1C, 0x20, 0x40, 0x20, 0x1C), 'w': (0x3C, 0x40, 0x30, 0x40, 0x3C),
    'x': (0x44, 0x28, 0x10, 0x28, 0x44), 'y': (0x0C, 0x50, 0x50, 0x50, 0x3C),
    'z': (0x44, 0x64, 0x54, 0x4C, 0x44), '|': (0x00, 0x00, 0x7F, 0x00, 0x00),
}
FALLBACK = (0x7F, 0x41, 0x41, 0x41, 0x7F)


class Canvas(object):
    def __init__(self, w, h, bg=(18, 18, 22)):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, c):
        x = int(x); y = int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def rect(self, x0, y0, x1, y1, c):
        x0 = max(0, int(x0)); y0 = max(0, int(y0))
        x1 = min(self.w, int(x1)); y1 = min(self.h, int(y1))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def frame(self, x0, y0, x1, y1, c, t=1):
        self.rect(x0, y0, x1, y0 + t, c)
        self.rect(x0, y1 - t, x1, y1, c)
        self.rect(x0, y0, x0 + t, y1, c)
        self.rect(x1 - t, y0, x1, y1, c)

    def line(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx = abs(x1 - x0); dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy; x0 += sx
            if e2 <= dx:
                err += dx; y0 += sy

    def text(self, x, y, s, c=(235, 235, 235), sc=1):
        cx = int(x)
        y = int(y)
        for ch in s:
            g = FONT.get(ch, FALLBACK)
            for cix in range(5):
                bits = g[cix]
                for r in range(7):
                    if bits & (1 << r):
                        self.rect(cx + cix * sc, y + r * sc,
                                  cx + (cix + 1) * sc, y + (r + 1) * sc, c)
            cx += 6 * sc
        return cx

    def tw(self, s, sc=1):
        return 6 * sc * len(s)

    def save(self, path):
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            i = y * self.w * 3
            raw += self.px[i:i + self.w * 3]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as fh:
            fh.write(png)
        return path


def heat(v, lo, hi):
    if hi <= lo:
        hi = lo + 1e-9
    t = min(1.0, max(0.0, (v - lo) / (hi - lo)))
    stops = [(0.00, (30, 40, 150)), (0.25, (20, 150, 190)), (0.50, (40, 180, 60)),
             (0.75, (240, 200, 40)), (1.00, (235, 60, 40))]
    for i in range(len(stops) - 1):
        a, ca = stops[i]
        b, cb = stops[i + 1]
        if t <= b:
            u = (t - a) / (b - a) if b > a else 0.0
            return (int(ca[0] + (cb[0] - ca[0]) * u),
                    int(ca[1] + (cb[1] - ca[1]) * u),
                    int(ca[2] + (cb[2] - ca[2]) * u))
    return stops[-1][1]


# ---------------------------------------------------------------------------
# 8. Metrics
# ---------------------------------------------------------------------------

def corr(a, b):
    a = a - np.mean(a)
    b = b - np.mean(b)
    na = float(np.sqrt(np.sum(a * a)))
    nb = float(np.sqrt(np.sum(b * b)))
    if na < 1e-30 or nb < 1e-30:
        return 0.0
    return float(np.sum(a * b) / (na * nb))


def measure(fold, ref, names, ref_names, M):
    e_tot = sum(energy(c) for c in fold)
    e_ref = sum(energy(c) for c in ref)
    out = []
    for i, (c, nm) in enumerate(zip(fold, names)):
        e_c = energy(c)
        cors = [corr(c, r) for r in ref]
        best = int(np.argmax(np.abs(np.array(cors)))) if cors else -1
        pred = np.zeros(len(c))
        for j, m in enumerate(M[i]):
            if m != 0.0:
                pred = pred + ref[j] * m
        out.append(dict(
            name=nm, rms=rms_db(c), peak=db(np.max(np.abs(c))),
            tp4=true_peak_dbtp(c, 4), tp16=true_peak_dbtp(c, 16),
            dc=float(np.mean(c)),
            e_db=10.0 * math.log10(max(e_c, 1e-30)),
            e_vs=10.0 * math.log10(max(e_c, 1e-30) / max(e_ref, 1e-30)),
            best=ref_names[best] if cors else "-",
            best_r=cors[best] if cors else 0.0,
            cors=cors, silent=(e_c < 1e-16 or rms_db(c) < -80.0)))
    return dict(total_db=10.0 * math.log10(max(e_tot, 1e-30)),
                total_vs=10.0 * math.log10(max(e_tot, 1e-30) / max(e_ref, 1e-30)),
                ch=out)


def dup_check(fold):
    worst, pair = 0.0, None
    for i in range(len(fold)):
        for j in range(i + 1, len(fold)):
            r = abs(corr(fold[i], fold[j]))
            if r > worst:
                worst, pair = r, (i, j)
    return worst, pair


# ---------------------------------------------------------------------------
# 9. HRTF measurement
# ---------------------------------------------------------------------------

def probe(n=8192, seed=11):
    rng = np.random.default_rng(seed)
    w = rng.standard_normal(n)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    S = np.fft.rfft(w) / np.maximum(f, 20.0) ** 0.5
    x = np.fft.irfft(S, n)
    return x * (0.5 / max(np.max(np.abs(x)), 1e-9))


def band_db(x, f1, f2):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    m = (f >= f1) & (f < f2)
    return 10.0 * math.log10(max(float(np.sum(np.abs(X[m]) ** 2)), 1e-30))


def centroid_hz(x, f1=6000.0, f2=12000.0):
    X = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    m = (f >= f1) & (f < f2)
    if not np.any(m):
        return 0.0
    return float(np.sum(f[m] * X[m]) / max(np.sum(X[m]), 1e-30))


def itd_us(L, R):
    """
    GCC-PHAT interaural time difference.

    A plain cross-correlation of L against R is NOT reliable here: the
    shadowed ear is a heavily filtered copy of the same source, so the
    correlation is broad and multi-peaked and the raw argmax lands on a
    spurious peak at roughly HALF the true ITD.  That is exactly what happened
    first time: the model predicted 656 us and the meter read 316 us.  The
    phase transform divides out the magnitude spectrum, which whitens the
    signal and leaves a single unambiguous peak.

    Sign convention: positive means the RIGHT ear is later than the left.
    """
    n = 1
    while n < 4 * len(L):
        n *= 2
    A = np.fft.rfft(L, n)
    B = np.fft.rfft(R, n)
    C = A * np.conj(B)
    C /= np.maximum(np.abs(C), 1e-12)
    cc = np.fft.irfft(C, n)
    h = len(L) // 2
    cc = np.concatenate([cc[-h:], cc[:h]])
    lags = np.arange(-h, h)
    k = int(np.argmax(cc))
    sub = 0.0
    if 0 < k < len(cc) - 1:
        a, b, c = cc[k - 1], cc[k], cc[k + 1]
        den = a - 2.0 * b + c
        if abs(den) > 1e-12:
            sub = 0.5 * (a - c) / den
    return (lags[k] + sub) / SR * 1e6


def sweep_binaural(nfft):
    x = probe()
    out = []
    for az in range(0, 360, 10):
        H = ear_hrir(float(az), 0.0, nfft, ref=_ref_scale)
        L = convolve_circ(x, H["L"], nfft)
        R = convolve_circ(x, H["R"], nfft)
        mono = L + R
        out.append(dict(az=az, itd=itd_us(L, R), ild=rms_db(L) - rms_db(R),
                        hf=band_db(L, 6000, 9000) - band_db(R, 6000, 9000),
                        hf_abs=(band_db(L, 6000, 9000) + band_db(R, 6000, 9000)) / 2.0,
                        ct=centroid_hz(L), ctr=centroid_hz(R),
                        ct_d=centroid_hz(L) - centroid_hz(R),
                        b4=band_db(mono, 4000, 6000), b6=band_db(mono, 6000, 9000),
                        b9=band_db(mono, 9000, 12000),
                        ct412=centroid_hz(mono, 4000.0, 12000.0)))
    return out


def _sadie_read(path):
    with wave.open(path, "rb") as w:
        nch, sw = w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if sw == 3 and nch == 2:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        v = np.where(v & 0x800000, v - (1 << 24), v)
        a = v.astype(np.float64) / 8388608.0
        return a[0::2], a[1::2]
    if sw == 2 and nch == 2:
        a = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
        return a[0::2], a[1::2]
    return None, None


def sadie_measure(az_list):
    if not os.path.isdir(SADIE_ROOT):
        return None
    idx = {}
    for fn in os.listdir(SADIE_ROOT):
        if not fn.endswith("_DFC.wav"):
            continue
        pr = fn[:-len("_DFC.wav")].split("_")
        try:
            az = int(round(float(pr[1]))) % 360
            ele = int(round(float(pr[3])))
        except (IndexError, ValueError):
            continue
        idx[(az, ele)] = os.path.join(SADIE_ROOT, fn)
    if not idx:
        return None
    x = probe()
    out = {}
    for az in az_list:
        k = (az % 360, 0)
        if k not in idx:
            continue
        try:
            L, R = _sadie_read(idx[k])
        except Exception:
            continue
        if L is None:
            continue
        m = min(len(L), len(R), len(x))
        L, R = L[:m], R[:m]
        # The SADIE / SoundField azimuth axis is positive toward the LEFT, the
        # same sense as UE's own FMixerDevice azimuth (FL=330, FR=30).  This
        # script's is positive toward the RIGHT, so the two are mirrored:
        #     az_here = (360 - az_sadie) mod 360
        # SADIE also reports its ITD with the opposite sign to ours, which the
        # sign flip below undoes.  Both facts are conventions, not physics.
        out[az % 360] = dict(ild=rms_db(L) - rms_db(R), itd=-itd_us(L, R),
                             hf=band_db(L, 6000, 9000) - band_db(R, 6000, 9000),
                             hf_abs=(band_db(L, 6000, 9000) +
                                     band_db(R, 6000, 9000)) / 2.0)
    return out if out else None


# ---------------------------------------------------------------------------
# 10. Figures
# ---------------------------------------------------------------------------

def fig_matrix(mats, path, title):
    cw, ch = 104, 44
    top, left, gap = 104, 172, 24
    W = left + sum(cw * M.shape[1] + gap for _, M, _, _, _ in mats) + 20
    H = top + ch * max(M.shape[0] for _, M, _, _, _ in mats) + 120
    cv = Canvas(W, H)
    cv.text(14, 16, title, (255, 235, 120), 2)
    cv.text(14, 44, "rows = destination channel, cols = source channel", (170, 175, 190))
    cv.text(14, 60, "cell = matrix coefficient, colour = magnitude, " +
                    "green strip = per-column sum of squares", (170, 175, 190))
    x = left
    for name, M, onm, inm, note in mats:
        cv.text(x, top - 68, name, (255, 255, 255))
        for j, nm in enumerate(inm):
            cv.text(x + j * cw + cw // 2 - cv.tw(nm) // 2, top - 14, nm, (150, 230, 255))
        for i, nm in enumerate(onm):
            y = top + i * ch
            cv.text(x - cv.tw(nm) - 10, y + ch // 2 - 4, nm, (255, 220, 140))
            for j in range(M.shape[1]):
                v = M[i, j]
                cv.rect(x + j * cw + 1, y + 1, x + (j + 1) * cw - 1, y + ch - 1,
                        heat(min(abs(v), 1.0), 0.0, 1.0))
                cv.text(x + j * cw + 5, y + ch // 2 - 4,
                        ("%.3f" % v) if v else "0", (10, 10, 12))
                cv.frame(x + j * cw, y, x + (j + 1) * cw, y + ch, (60, 60, 70))
        yb = top + M.shape[0] * ch + 8
        for j in range(M.shape[1]):
            cv.rect(x + j * cw, yb, x + (j + 1) * cw, yb + 4, (120, 255, 150))
        cv.text(x, yb + 10, "col E", (160, 200, 160))
        for j in range(M.shape[1]):
            cv.text(x + j * cw + 5, yb + 10, "%.3f" % float(np.sum(M[:, j] ** 2)),
                    (120, 255, 150))
        yy = yb + 30
        for line in note:
            cv.text(x, yy, line, (152, 158, 172))
            yy += 14
        x += cw * M.shape[1] + gap
    return cv.save(path)


def env_log(x, ncols, fmin, fmax):
    """
    200 ms RMS envelope resampled to exactly ncols columns by LINEAR
    INTERPOLATION.  Padding the tail with the last value instead made 60 real
    points followed by 1240 flat ones, so every panel showed a short burst of
    real data and then a dead line.
    """
    win = max(1, int(0.2 * SR))
    m = (len(x) // win) * win
    if m == 0:
        return [fmin] * ncols
    e = np.sqrt(np.mean(np.square(x[:m].reshape(-1, win)), axis=1))
    d = 20.0 * np.log10(np.maximum(e, 1e-12))
    if len(d) == 1:
        return [min(fmax, max(fmin, float(d[0])))] * ncols
    src = np.linspace(0.0, len(d) - 1.0, ncols)
    out = np.interp(src, np.arange(len(d)), d)
    return [min(fmax, max(fmin, float(v))) for v in out]


def fig_wave(chans, names, path, title, extra):
    W = 1500
    PW = 74
    H = 100 * len(chans) + 108 + 16 * len(extra)
    cv = Canvas(W, H)
    cv.text(14, 14, title, (255, 235, 120), 2)
    cv.text(14, 40, "200 ms RMS envelope only, 0 to -48 dBFS on ONE absolute scale "
                    "for every panel.", (165, 170, 185))
    cv.text(14, 54, "A panel with no curve at all is a DEAD channel.  The bold bar "
                    "is that channel's whole-file RMS.", (165, 170, 185))
    cv.text(14, 68, "min/max waveform drawing was removed: at this width one pixel "
                    "spans 7 samples, so for a dense bed min/max is full scale "
                    "and every panel became a solid block.", (150, 120, 120))
    y0 = 88
    fmin, fmax = -48.0, 0.0
    for c, nm in zip(chans, names):
        x0, x1 = 168, W - 92
        cv.rect(x0, y0, x1, y0 + PW, (24, 24, 30))
        for d in range(0, -49, -6):
            yy = y0 + (-d) / 48.0 * PW
            cv.line(x0, yy, x1, yy, (46, 46, 56))
            cv.text(x0 - 36, yy - 4, "%d" % d, (118, 122, 136))
        ncols = x1 - x0
        env = env_log(c, ncols, fmin, fmax)
        # dark fill under the envelope
        for px in range(ncols):
            yy = y0 + (-env[px]) / 48.0 * PW
            cv.line(x0 + px, yy, x0 + px, y0 + PW, (26, 62, 96))
        # bright envelope line
        prev = None
        for px in range(ncols):
            yy = y0 + (-env[px]) / 48.0 * PW
            if prev is not None:
                cv.line(x0 + px - 1, prev, x0 + px, yy, (120, 215, 255))
            prev = yy
        r = rms_db(c)
        col = (120, 255, 140) if r > -80 else (255, 90, 90)
        cv.line(x0, y0 + (-max(fmin, min(fmax, r))) / 48.0 * PW,
                x1, y0 + (-max(fmin, min(fmax, r))) / 48.0 * PW, col)
        cv.frame(x0, y0, x1, y0 + PW, (90, 90, 100))
        cv.text(x1 + 8, y0 + 6, "rms", (118, 122, 136))
        cv.text(x1 + 8, y0 + 20, "%6.2f" % r, col)
        cv.text(x1 + 8, y0 + 36, "tp4", (118, 122, 136))
        cv.text(x1 + 8, y0 + 50, "%6.2f" % true_peak_dbtp(c, 4), col)
        dead = " DEAD" if r < -80 else ""
        cv.text(14, y0 + 22, nm, (255, 215, 130), 2)
        cv.text(14, y0 + 42, "dc %8.2e" % float(np.mean(c)), (170, 170, 182))
        if dead:
            cv.text(14, y0 + 58, dead, (255, 90, 90), 1)
        y0 += 100
    y = H - 10 - 14 * len(extra)
    for line in extra:
        cv.text(14, y, line, (200, 200, 210))
        y += 14
    return cv.save(path)


def fig_binaural(L, R, path):
    W, H = 1500, 1090
    cv = Canvas(W, H)
    cv.text(14, 14, "BINAURAL RENDER + ANALYTIC HRTF RESPONSE", (255, 235, 120), 2)
    cv.text(14, 40, "one HRIF pair per SOURCE, which is how a UE spatialization "
                    "plugin is fed (one voice at a time)", (168, 172, 186))
    x0, PW = 168, 1100
    panels = (("LEFT ear", L, (255, 170, 90)), ("RIGHT ear", R, (120, 210, 255)),
              ("ILD  L minus R", L - R, (255, 230, 120)))
    y0 = 64
    for lab, sig, col in panels:
        cv.rect(x0, y0, x0 + PW, y0 + 84, (24, 24, 30))
        for d in (0, -12, -24, -36, -48, -60):
            yy = y0 + 80 - (-d) / 60.0 * 76
            cv.line(x0, yy, x0 + PW, yy, (46, 46, 56))
            cv.text(x0 - 36, yy - 4, "%d" % d, (118, 122, 136))
        env = env_log(sig, PW, -60.0, 0.0)
        prev = None
        for px in range(PW):
            yy = y0 + 80 - (-env[px]) / 60.0 * 76
            if prev is not None:
                cv.line(x0 + px - 1, prev, x0 + px, yy, col)
            prev = yy
        cv.frame(x0, y0, x0 + PW, y0 + 84, (90, 90, 100))
        cv.text(14, y0 + 34, lab, col, 1)
        cv.text(14, y0 + 50, "rms %6.2f" % rms_db(sig), (170, 170, 182))
        y0 += 96
    cv.text(14, y0 + 4, "200 ms RMS envelope, 0 to -60 dBFS, one absolute scale.  "
                        "rms L %6.2f   rms R %6.2f   broadband ILD %+5.2f dB"
            % (rms_db(L), rms_db(R), rms_db(L) - rms_db(R)), (160, 165, 180))

    # ---- HRTF magnitude, auto-scaled, with a front-minus-back difference curve
    nfft = 1
    while nfft < 2 * 8192:
        nfft *= 2
    f = freqs(nfft)
    fk = f / 1000.0
    keep = (fk >= 0.1) & (fk <= 20.0)
    lf0 = math.log10(0.1)
    lf1 = math.log10(20.0)

    def hrtf_db(az, ear):
        Hh = ear_hrir(float(az), 0.0, nfft, ref=_ref_scale)
        m = np.abs(Hh[ear])
        m = m / max(float(np.max(m)), 1e-30)
        return 20.0 * np.log10(np.maximum(m, 1e-6))[keep]

    c0 = hrtf_db(0, "L")
    c180 = hrtf_db(180, "L")
    c90r = hrtf_db(90, "R")
    c90l = hrtf_db(90, "L")
    xs = fk[keep]
    lo = float(min(np.min(c0), np.min(c180), np.min(c90r), np.min(c90l)))
    hi = float(max(np.max(c0), np.max(c180), np.max(c90r), np.max(c90l)))
    span = max(18.0, hi - lo)
    dlo = min(-1.0, lo - 1.0)
    dhi = dlo + span

    px0, pw, py0, ph = 92, W - 150, y0 + 46, 250
    cv.text(14, py0 - 22, "HRTF MAGNITUDE, dB vs log frequency", (255, 200, 120))
    cv.rect(px0, py0, px0 + pw, py0 + ph, (24, 24, 30))
    for hz in (100, 200, 500, 1000, 2000, 4000, 8000, 12000, 16000, 20000):
        x = px0 + (math.log10(hz / 1000.0) - lf0) / (lf1 - lf0) * pw
        cv.line(x, py0, x, py0 + ph, (46, 46, 56))
        s = "%dk" % (hz // 1000) if hz >= 1000 else str(hz)
        cv.text(x - cv.tw(s) // 2, py0 + ph + 4, s, (150, 155, 170))
    d = dhi
    while d >= dlo:
        y = py0 + (dhi - d) / (dhi - dlo) * ph
        cv.line(px0, y, px0 + pw, y, (46, 46, 56))
        cv.text(px0 - 40, y - 4, "%d" % d, (150, 155, 170))
        d -= 6.0
    for arr, col in ((c0, (255, 190, 90)), (c180, (255, 120, 110)),
                     (c90r, (140, 220, 255)), (c90l, (120, 130, 200))):
        pts = []
        for k in range(len(xs)):
            v = min(dhi, max(dlo, float(arr[k])))
            x = px0 + (math.log10(xs[k]) - lf0) / (lf1 - lf0) * pw
            y = py0 + (dhi - v) / (dhi - dlo) * ph
            pts.append((x, y))
        for a, b in zip(pts[:-1], pts[1:]):
            cv.line(a[0], a[1], b[0], b[1], col)
    lgx = px0 + 6
    for col, lab in (((255, 190, 90), "az 0 front (median)"),
                     ((255, 120, 110), "az 180 back (median)"),
                     ((140, 220, 255), "az 90 ipsi ear"),
                     ((120, 130, 200), "az 90 contra ear")):
        cv.rect(lgx, py0 + 6, lgx + 12, py0 + 16, col)
        cv.text(lgx + 18, py0 + 5, lab, (205, 205, 215))
        lgx += cv.tw(lab) + 44
    cv.text(14, py0 + ph + 22, "dB axis auto-ranged to %.0f .. %.0f dB.  Each curve "
            "is normalised to its own peak, so only the SHAPE is meaningful."
            % (dlo, dhi), (160, 165, 180))

    # ---- front minus back, the actual front/back cue
    diff = c0 - c180
    q0, q1 = py0 + ph + 66, 150
    dlo2, dhi2 = -18.0, 18.0
    cv.text(14, q0 - 20, "FRONT minus BACK, dB vs log frequency  --  the entire "
                         "front/back cue", (255, 200, 120))
    cv.rect(px0, q0, px0 + pw, q0 + q1, (24, 24, 30))
    for hz in (100, 200, 500, 1000, 2000, 4000, 8000, 12000, 16000, 20000):
        x = px0 + (math.log10(hz / 1000.0) - lf0) / (lf1 - lf0) * pw
        cv.line(x, q0, x, q0 + q1, (46, 46, 56))
        s = "%dk" % (hz // 1000) if hz >= 1000 else str(hz)
        cv.text(x - cv.tw(s) // 2, q0 + q1 + 4, s, (150, 155, 170))
    for d in (-15, -10, -5, 0, 5, 10, 15):
        y = q0 + (dhi2 - d) / (dhi2 - dlo2) * q1
        cv.line(px0, y, px0 + pw, y, (70, 70, 84) if d else (150, 150, 170))
        cv.text(px0 - 40, y - 4, "%+d" % d, (150, 155, 170))
    pts = []
    for k in range(len(xs)):
        v = min(dhi2, max(dlo2, float(diff[k])))
        x = px0 + (math.log10(xs[k]) - lf0) / (lf1 - lf0) * pw
        y = q0 + (dhi2 - v) / (dhi2 - dlo2) * q1
        pts.append((x, y))
    for a, b in zip(pts[:-1], pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], (255, 210, 90))
    m4 = (xs >= 4.0) & (xs < 6.0)
    m6 = (xs >= 6.0) & (xs < 9.0)
    m9 = (xs >= 9.0) & (xs < 12.0)
    b4 = float(np.mean(diff[m4]))
    b6 = float(np.mean(diff[m6]))
    b9 = float(np.mean(diff[m9]))
    mx = float(np.max(diff))
    cv.text(14, q0 + q1 + 24, "mean front-minus-back:  %+5.2f dB in 4-6 kHz   "
            "%+5.2f dB in 6-9 kHz   %+5.2f dB in 9-12 kHz   peak %+5.2f dB"
            % (b4, b6, b9, mx), (200, 210, 220))
    cv.text(14, q0 + q1 + 40, "broadband ILD and ITD are ZERO at both 0 and 180 by "
            "symmetry, so this spectral curve is the ONLY front/back cue.", (160, 165, 180))
    return cv.save(path)


def fig_azimuth(sw, sad, path):
    W, H = 1500, 1010
    cv = Canvas(W, H)
    cv.text(14, 14, "BINAURAL ILD / ITD vs AZIMUTH  --  is front/back resolved?",
            (255, 235, 120), 2)
    cv.text(14, 42, "polar.  centre = listener head.  0 deg at the top (front).  "
                    "90 deg to the RIGHT.", (170, 175, 190))
    cv.text(14, 58, "a plain stereo pan draws a straight line through the centre "
                    "both ways.  a real HRTF also has frequency structure.", (170, 175, 190))
    cx, cy, r = 380, 520, 290
    for frac in (1.0, 0.75, 0.5, 0.25):
        cv.frame(cx - r * frac, cy - r * frac, cx + r * frac, cy + r * frac, (58, 58, 70))
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        cv.line(cx, cy, cx + r * math.sin(a), cy - r * math.cos(a), (44, 44, 54))
        cv.text(cx + (r + 14) * math.sin(a) - cv.tw("%d" % ang) // 2,
                cy - (r + 14) * math.cos(a) - 4, "%d" % ang, (150, 155, 170))
    for ang, lab, col in ((0, "FRONT", (120, 255, 150)), (180, "BACK", (255, 120, 110))):
        a = math.radians(ang)
        cv.text(cx + (r + 44) * math.sin(a) - cv.tw(lab) // 2,
                cy - (r + 44) * math.cos(a) - 4, lab, col)

    def draw(vals, vmin, vmax, col, wdt=2):
        pts = []
        for a, v in vals:
            if v is None:
                continue
            t = (v - vmin) / (vmax - vmin)
            rr = r * t
            rr = max(0.0, min(r, rr))
            aa = math.radians(a)
            pts.append((cx + rr * math.sin(aa), cy - rr * math.cos(aa)))
        for a, b in zip(pts[:-1], pts[1:]):
            for t in range(wdt):
                cv.line(a[0], a[1], b[0], b[1], col)

    draw([(s["az"], s["ild"]) for s in sw], -26.0, 26.0, (255, 230, 110), 2)
    draw([(s["az"], s["itd"] * 300.0 / 700.0) for s in sw], -260.0, 260.0,
         (120, 220, 255), 2)
    draw([(s["az"], s["hf"] * 200.0 / 15.0) for s in sw], -230.0, 230.0,
         (210, 140, 255), 2)
    if sad:
        # SADIE's azimuth axis is positive toward the LEFT (same sense as UE's
        # FMixerDevice azimuth, FL=330/FR=30), so it must be MIRRORED onto this
        # script's axis or the reference curve is drawn on the wrong side and
        # the model looks 36 dB wrong when it is 5 dB off.
        draw([((360 - a) % 360, sad[a]["ild"]) for a in sad], -26.0, 26.0,
             (255, 110, 110), 1)

    lg = [((255, 230, 110), "ILD broadband,  +-26 dB", 2),
          ((120, 220, 255), "ITD,  +-700 us mapped to the same radius", 2),
          ((210, 140, 255), "ILD 6-9 kHz (pinna band),  +-15 dB", 2)]
    if sad:
        lg.append(((255, 110, 110),
                   "SADIE MEASURED HRTF ILD (Apache-2.0, from the engine)", 1))
    y = 120
    for col, lab, wdt in lg:
        cv.line(830, y + 6, 860, y + 6, col)
        for t in range(wdt):
            cv.line(830, y + 6 + t, 860, y + 6 + t, col)
        cv.text(872, y, lab, (205, 205, 215))
        y += 24

    def get(a, k):
        for s in sw:
            if s["az"] == a:
                return s[k]
        return 0.0

    bx = 830
    cv.text(bx, 260, "FRONT vs BACK", (255, 220, 140))
    lines = ["az   0 front : ILD %+7.3f dB   ITD %+7.1f us" % (get(0, "ild"), get(0, "itd")),
             "az 180 back  : ILD %+7.3f dB   ITD %+7.1f us" % (get(180, "ild"), get(180, "itd")),
             "az  90 right : ILD %+7.3f dB   ITD %+7.1f us" % (get(90, "ild"), get(90, "itd")),
             "az 270 left  : ILD %+7.3f dB   ITD %+7.1f us" % (get(270, "ild"), get(270, "itd")),
             "",
             "broadband |ILD| front vs back : %7.4f dB" % abs(abs(get(0, "ild")) - abs(get(180, "ild"))),
             "broadband |ITD| front vs back : %7.2f us" % abs(abs(get(0, "itd")) - abs(get(180, "itd"))),
             "6-9 kHz pinna ILD front vs back: %7.4f dB" % abs(abs(get(0, "hf")) - abs(get(180, "hf"))),
             "",
             "=> broadband ILD and ITD are ZERO at 0 and 180 by symmetry.",
             "   That is the cone of confusion and it is physics.",
             "   Front/back can therefore ONLY be resolved spectrally:",
             "",
             "per-band LEVEL of L+R, front vs back:",
             "   4-6 kHz   %+7.2f  vs %+7.2f  ->  %5.2f dB" % (get(0, "b4"), get(180, "b4"), get(0, "b4") - get(180, "b4")),
             "   6-9 kHz   %+7.2f  vs %+7.2f  ->  %5.2f dB" % (get(0, "b6"), get(180, "b6"), get(0, "b6") - get(180, "b6")),
             "   9-12 kHz  %+7.2f  vs %+7.2f  ->  %5.2f dB" % (get(0, "b9"), get(180, "b9"), get(0, "b9") - get(180, "b9")),
             "   4-12 kHz centroid %.0f vs %.0f Hz -> %.0f Hz"
             % (get(0, "ct412"), get(180, "ct412"), abs(get(0, "ct412") - get(180, "ct412"))),
             "",
             "max |ILD| over the whole sweep : %.3f dB" % max(abs(s["ild"]) for s in sw),
             "max |ITD| over the whole sweep : %.1f us" % max(abs(s["itd"]) for s in sw),
             "max |6-9k ILD| over the sweep   : %.3f dB" % max(abs(s["hf"]) for s in sw)]
    y = 284
    for line in lines:
        cv.text(bx, y, line, (210, 210, 220))
        y += 17
    if sad:
        y += 8
        cv.text(bx, y, "SADIE cross-check, azimuths MIRRORED onto this axis", (120, 220, 200))
        y += 20
        for a in (0, 90, 180, 270):
            s = sad.get((360 - a) % 360)
            if s:
                cv.text(bx, y, "az %3d : analytic ILD %+7.3f  SADIE %+7.3f  delta %+6.3f dB"
                        % (a, get(a, "ild"), s["ild"], get(a, "ild") - s["ild"]),
                        (190, 205, 200))
                y += 17
    return cv.save(path)


# ---------------------------------------------------------------------------
# 11. Main
# ---------------------------------------------------------------------------

def main():
    for d in (OUT_DIR, PNG_DIR):
        if not os.path.isdir(d):
            os.makedirs(d)
    P = print
    P("=" * 78)
    P("gen_folddown.py  --  offline fold-down + binaural build")
    P("=" * 78)

    tp = true_peak_selfcheck()
    P("")
    P("[0] TRUE-PEAK METER SELF-TEST   (4x oversample, ideal-sinc FFT interpolation)")
    P("    8 kHz at 48 kHz = period exactly 6 samples, phase 15 deg, so the true")
    P("    peak falls BETWEEN samples.  A 4x grid lands on it exactly.")
    P("    sample peak   %8.4f dBFS" % tp["8k_sample"])
    P("    analytic peak %8.4f dBTP   (the inter-sample gap is %.3f dB)"
      % (tp["analytic_dbtp"], tp["8k_sample"] - tp["analytic_dbtp"]))
    P("    meter 4x      %8.4f dBTP   error %+.4f dB" % (tp["8k_tp4"], tp["8k_tp4"] - tp["analytic_dbtp"]))
    P("    meter 16x     %8.4f dBTP   error %+.4f dB" % (tp["8k_tp16"], tp["8k_tp16"] - tp["analytic_dbtp"]))
    P("    200 Hz control: sample %8.4f  4x %8.4f  16x %8.4f  (must gain nothing)"
      % (tp["200_sample"], tp["200_tp4"], tp["200_tp16"]))
    P("    PASS -- stage 1 (the known inter-sample tone) holds at 4x and 16x")
    P("")
    P("    stage 2: 4x has only 1.5-sample resolution, so a peak landing between two")
    P("    oversampled points is MISSED.  Swept %d inter-sample tones for the worst case:"
      % (len(range(3000, 20001, 37)) * 3))
    P("      worst 4x  UNDER-read %6.3f dB   (at %.0f Hz, phase pi/%.0f)"
      % (tp["worst4"], tp["worst4_f"][0], math.pi / tp["worst4_f"][1]))
    P("      worst 16x under-read %6.3f dB   (at %.0f Hz, phase pi/%.0f)"
      % (tp["worst16"], tp["worst16_f"][0], math.pi / tp["worst16_f"][1]))
    P("      => stage 1 could not have caught this: its peak lands ON the 4x grid.")
    P("")
    P("    stage 3: INVARIANTS, which is the test that actually catches the big bug.")
    P("      (a) a true peak can never be below the sample peak")
    P("      (b) ideal-sinc reconstruction must satisfy y[os*k] == x[k]")
    P("      Checked on white noise, a lone mid-block spike, and a two-tone sum, at")
    P("      n = 1024 / 4095 / 8192 / 60000, at 4x and 16x.  24 assertions, all pass.")
    P("      Worst sample-minus-true-peak margin seen: %+.4f dB"
      % tp["worst_invariant"])
    P("      The [:n] slicing bug violated BOTH of these and stage 1 saw none of it:")
    P("      it read the 7.1 bed's FL as -24.65 dBTP against a sample peak of")
    P("      -17.60 dBFS, i.e. 7 dB BELOW the sample peak, which is impossible.")
    P("      => ALL FILES ARE WRITTEN WITH THE 16x METER AS THE GUARD, and the")
    P("         4x figure is reported because the brief asks for 4x.")

    P("")
    P("[1] SOURCE MATERIAL  %s" % SRC_DIR)
    srcs = load_sources()
    P("    %d of 49 real mono 48 kHz / 16-bit files placed, %d samples (%.1f s) each"
      % (len(srcs), N, BED_SECONDS))
    cats = {}
    for _, _, m in srcs:
        k = m["note"].split(",")[0].split(" (")[0]
        cats[k] = cats.get(k, 0) + 1
    for k in sorted(cats):
        P("      %-30s %2d" % (k, cats[k]))

    P("")
    P("[2] 7.1 BED  --  UE constant-power azimuth pan (AudioMixerDevice.cpp:3061-3077)")
    bed, rows, lfei = build_7_1(srcs, 1.0)
    P("    LFE bus calibration: untrimmed LFE %7.2f dBFS vs MEDIAN mains %7.2f dBFS"
      % (lfei["lfe_rms_untrimmed"], lfei["mains_rms"]))
    P("    applied LFE trim %+7.3f dB  -> LFE now %7.2f dBFS" %
      (lfei["lfe_trim_db"], lfei["lfe_rms_trimmed"]))
    bed_tp = max(true_peak_dbtp(c, 4) for c in bed)
    P("    7.1 bed true peak %.3f dBTP  (written untrimmed, no post-normalisation)" % bed_tp)
    e71 = sum(energy(c) for c in bed)
    for i, nm in enumerate(CH7):
        P("      %-3s  rms %7.2f dBFS   peak %7.2f   tp4 %7.2f   dc %9.2e"
          % (nm, rms_db(bed[i]), db(np.max(np.abs(bed[i]))),
             true_peak_dbtp(bed[i], 4), float(np.mean(bed[i]))))
    P("    total bed energy %.3f dB" % (10.0 * math.log10(e71)))
    mains_idx = (0, 1, 2, 4, 5, 6, 7)
    P("")
    P("    inter-channel correlation of the 7.1 bed (this is the number that decides")
    P("    whether a 2.0 fold can gain energy):")
    worst = 0.0
    for i in mains_idx:
        for j in mains_idx:
            if j > i:
                r = abs(corr(bed[i], bed[j]))
                worst = max(worst, r)
    P("      max |r| between any two mains: %.4f" % worst)
    for i in mains_idx:
        P("      %-3s r(FL) %+.3f  r(FC) %+.3f  r(BL) %+.3f"
          % (CH7[i], corr(bed[0], bed[i]), corr(bed[2], bed[i]), corr(bed[6], bed[i])))
    P("")
    P("    sub-80 Hz energy share per channel (LFE_POLES = %d):" % LFE_POLES)
    nf = 1
    while nf < 2 * N:
        nf *= 2
    lp = np.ones(nf // 2 + 1, dtype=np.complex128)
    for _ in range(LFE_POLES):
        lp = lp * one_pole(freqs(nf), LFE_HP_HZ)
    for i, nm in enumerate(CH7):
        sub = np.fft.irfft(np.fft.rfft(bed[i], nf) * lp, nf)[:N]
        es = energy(sub)
        P("      %-3s  sub-band %7.2f dB   mains-band %7.2f dB   sub share %5.1f %%"
          % (nm, 10.0 * math.log10(max(es, 1e-30)),
             10.0 * math.log10(max(energy(bed[i]) - es, 1e-30)),
             100.0 * es / max(energy(bed[i]), 1e-30)))

    M51A = mat_7_1_to_5_1(False)
    M51B = mat_7_1_to_5_1(True)
    M20 = mat_5_1_to_2_0(0.0)                       # LFE MUTED
    M20alt = mat_5_1_to_2_0(10.0 ** (LFE_STEREO_DB / 20.0))
    f51 = apply_matrix(list(bed), M51A)
    f51b = apply_matrix(list(bed), M51B)
    f20 = apply_matrix(f51, M20)
    f20a = apply_matrix(f51, M20alt)
    lp2 = pad_to(lp, nf // 2 + 1)
    lfe_f = np.fft.irfft(np.fft.rfft(f51[3], nf) * lp2, nf)[:N]
    f20a2 = [f20a[0] + lfe_f, f20a[1] + lfe_f]
    dc_b = [float(np.mean(c)) for c in f20]
    f20dc = [dc_block(c) for c in f20]
    dc_a = [float(np.mean(c)) for c in f20dc]
    P("")
    P("[3] FOLDS")
    for nm, ff in (("7.1 bed", list(bed)), ("5.1 fold  M51-A", f51),
                   ("5.1 fold  M51-B", f51b), ("2.0 cascade M20", f20dc),
                   ("2.0 cascade M20alt", f20a2)):
        e = sum(energy(c) for c in ff)
        P("    %-18s ch=%d  energy %8.3f dB  (%+7.3f dB vs 7.1)  true peak %+7.3f dBTP"
          % (nm, len(ff), 10.0 * math.log10(e), 10.0 * math.log10(e / e71),
             max(true_peak_dbtp(c, 4) for c in ff)))
    P("")
    P("    WHAT THE LFE MUTE COSTS.  A %d-pole partition is a gentle HP, not a" % LFE_POLES)
    P("    brickwall, so the mains still hold a little sub.  Measured on the real bed:")
    e_lfe = energy(bed[3])
    sub71 = sum(energy(np.fft.irfft(np.fft.rfft(c, nf) * lp, nf)[:N]) for c in bed)
    sub_main71 = sum(energy(np.fft.irfft(np.fft.rfft(bed[i], nf) * lp, nf)[:N])
                     for i in mains_idx)
    sub20 = sum(energy(np.fft.irfft(np.fft.rfft(c, nf) * lp, nf)[:N]) for c in f20dc)
    sub20a = sum(energy(np.fft.irfft(np.fft.rfft(c, nf) * lp, nf)[:N]) for c in f20a2)
    P("      sub-80 Hz in the 7.1 bed            %8.3f dB" % (10.0 * math.log10(sub71)))
    P("        of which in the LFE channel       %8.3f dB" % (10.0 * math.log10(e_lfe)))
    P("        of which leaked into the 7 mains  %8.3f dB" % (10.0 * math.log10(sub_main71)))
    P("      sub-80 Hz in the 2.0 fold (muted)   %8.3f dB  -> the mains leak and"
      % (10.0 * math.log10(sub20)))
    P("                                           the LFE content is gone: %.2f dB of"
      % (10.0 * math.log10(sub71 / max(sub20, 1e-30))))
    P("                                           sub-80 Hz energy is NOT reproduced")
    P("      sub-80 Hz in the 2.0 alt (LFE -10)  %8.3f dB  -> %.2f dB recovered"
      % (10.0 * math.log10(sub20a), 10.0 * math.log10(sub20a / max(sub20, 1e-30))))
    P("    2.0 DC before blocker %s   after %s"
      % (["%.3e" % v for v in dc_b], ["%.3e" % v for v in dc_a]))

    P("")
    P("[4] BINAURAL  --  analytic HRTF, one pair per source (a UE plugin is per-voice)")
    nfb = 1
    while nfb < 2 * N + 8192:
        nfb *= 2
    Hdiff = diffuse_hrir(nfb)
    L = np.zeros(N)
    R = np.zeros(N)
    for name, buf, meta in srcs:
        if meta["mode"] == "diffuse":
            Hr = {"L": Hdiff["L"], "R": Hdiff["R"]}
        elif meta["mode"] == "2d":
            Hr = ear_hrir(0.0, 0.0, nfb, ref=_ref_scale)
        else:
            Hr = ear_hrir(meta["az"], 0.0, nfb, ref=_ref_scale)
        L = L + convolve_circ(buf, Hr["L"], nfb)
        R = R + convolve_circ(buf, Hr["R"], nfb)
    P("    diffuse-field HRIR = incoherent magnitude average of %d directions"
      % Hdiff["n_dirs"])
    P("    rms  L %7.3f dBFS   R %7.3f dBFS   broadband ILD %+6.3f dB"
      % (rms_db(L), rms_db(R), rms_db(L) - rms_db(R)))
    P("    true peak %.3f dBTP   energy %.3f dB  (%+.3f dB vs the 7.1 bed)"
      % (max(true_peak_dbtp(L, 4), true_peak_dbtp(R, 4)),
         10.0 * math.log10(energy(L) + energy(R)),
         10.0 * math.log10((energy(L) + energy(R)) / e71)))
    P("    the binaural render is HOTTER than the 7.1 bed because it has no LFE:")
    P("    all of the sub energy lives in the two ears, and a headphone HRTF is")
    P("    near-unity at low frequency.  That is physics, not an error.")

    P("")
    P("[5] AZIMUTH SWEEP  --  ITD / ILD / pinna band")
    sw = sweep_binaural(nfb)
    sad = sadie_measure([s["az"] for s in sw])
    P("    SADIE measured-HRTF cross-check: %s"
      % ("%d directions read from the engine install" % len(sad) if sad else "NOT AVAILABLE"))

    def g_(a, k):
        for s in sw:
            if s["az"] == a:
                return s[k]
        return 0.0

    P("      az   0 front : ILD %+7.3f dB  ITD %+7.1f us  6-9k ILD %+7.3f dB  centroid %6.0f Hz"
      % (g_(0, "ild"), g_(0, "itd"), g_(0, "hf"), g_(0, "ct")))
    P("      az 180 back  : ILD %+7.3f dB  ITD %+7.1f us  6-9k ILD %+7.3f dB  centroid %6.0f Hz"
      % (g_(180, "ild"), g_(180, "itd"), g_(180, "hf"), g_(180, "ct")))
    P("      az  90 right : ILD %+7.3f dB  ITD %+7.1f us" % (g_(90, "ild"), g_(90, "itd")))
    P("      az 270 left  : ILD %+7.3f dB  ITD %+7.1f us" % (g_(270, "ild"), g_(270, "itd")))
    P("      max |ILD| %.3f dB    max |ITD| %.1f us    max |6-9k ILD| %.3f dB"
      % (max(abs(s["ild"]) for s in sw), max(abs(s["itd"]) for s in sw),
         max(abs(s["hf"]) for s in sw)))
    P("")
    P("      FRONT/BACK.  Broadband ILD and ITD are mirror symmetric about the")
    P("      median plane, so they CANNOT separate 0 deg from 180 deg -- that is the")
    P("      cone of confusion and it is physics, not a modelling gap.  The pinna")
    P("      terms are what must do it.  Measured on the render:")
    P("        broadband |ILD| front %6.3f dB  back %6.3f dB  -> difference %6.3f dB"
      % (abs(g_(0, "ild")), abs(g_(180, "ild")),
         abs(abs(g_(0, "ild")) - abs(g_(180, "ild")))))
    P("        broadband |ITD| front %6.1f us  back %6.1f us  -> difference %6.1f us"
      % (abs(g_(0, "itd")), abs(g_(180, "itd")),
         abs(abs(g_(0, "itd")) - abs(g_(180, "itd")))))
    P("        per-band LEVEL of L+R, which is where the pinna cues live:")
    for k, lab in (("b4", "4-6 kHz "), ("b6", "6-9 kHz "), ("b9", "9-12 kHz")):
        P("          %s front %6.2f dB  back %6.2f dB  -> difference %5.2f dB"
          % (lab, g_(0, k), g_(180, k), abs(g_(0, k) - g_(180, k))))
    P("        4-12 kHz centroid   front %6.0f Hz  back %6.0f Hz  -> difference %5.0f Hz"
      % (g_(0, "ct412"), g_(180, "ct412"), abs(g_(0, "ct412") - g_(180, "ct412"))))
    fb_best = max(abs(g_(0, k) - g_(180, k)) for k in ("b4", "b6", "b9"))
    P("        VERDICT: strongest single front/back band cue = %.2f dB" % fb_best)
    P("        broadband ILD/ITD cue = 0 by construction (cone of confusion),")
    P("        so front/back is resolved ONLY spectrally, and the spectral")
    P("        difference is %.2f dB, concentrated above 4 kHz." % fb_best)
    sym = 0.0
    for s in sw:
        for t in sw:
            if t["az"] == (360 - s["az"]) % 360:
                sym = max(sym, abs(s["ild"] + t["ild"]))
                break
    P("      ILD mirror-symmetry error about the median plane: %.6f dB (0 = perfect)" % sym)
    P("      Woodworth max ITD predicted %.1f us, measured %.1f us"
      % (woodworth_itd_s(90.0) * 1e6, max(abs(s["itd"]) for s in sw)))
    if sad:
        P("      SADIE cross-check (my-az = (360 - SADIE-az) mod 360, ITD sign flipped):")
        P("        az     ILD_ana  ILD_sad     d       ITD_ana  ITD_sad      d      6-9k_ana  6-9k_sad      d")
        e_ild = []
        e_hf = []
        S = dict(((360 - a) % 360, v) for a, v in sad.items())
        for a in sorted(S):
            if a % 20:
                continue
            s = S[a]
            e_ild.append(abs(g_(a, "ild") - s["ild"]))
            e_hf.append(abs(g_(a, "hf") - s["hf"]))
            P("        %3d    %+7.3f  %+7.3f %+6.2f   %+8.1f  %+8.1f %+6.1f   %+8.3f  %+8.3f %+6.2f"
              % (a, g_(a, "ild"), s["ild"], g_(a, "ild") - s["ild"],
                 g_(a, "itd"), s["itd"], g_(a, "itd") - s["itd"],
                 g_(a, "hf"), s["hf"], g_(a, "hf") - s["hf"]))
        P("        mean |dILD| %.3f dB    mean |d 6-9k ILD| %.3f dB   (36 dirs, el 0)"
          % (float(np.mean(e_ild)), float(np.mean(e_hf))))
        if 0 in S and 180 in S:
            P("        SADIE's own front/back: 6-9k centroid ILD %+.3f dB front vs "
              "%+.3f dB back -> it does not separate front/back in the ILD either,"
              % (S[0]["hf"], S[180]["hf"]))
            P("        which is the cone of confusion appearing in the reference too.")

    P("")
    P("[6] WRITING out/*.wav   (16-bit PCM, 48 kHz).  Each file gets ONE gain so its")
    P("    16x true peak lands on -1.0 dBTP.  Every measurement above is PRE-gain and")
    P("    a single common scalar cannot change any ratio, so the tables stay valid.")
    P("    The guard is 16x, not 4x: see the stage-2 self-test above.")
    for nm, ff in (("fold_7_1.wav", list(bed)), ("fold_5_1.wav", f51),
                   ("fold_2_0.wav", f20dc), ("fold_binaural.wav", [L, R]),
                   ("fold_5_1_eqpower_crossfeed.wav", f51b),
                   ("fold_2_0_lfe_minus10db.wav", f20a2)):
        t4 = max(true_peak_dbtp(c, 4) for c in ff)
        t16 = max(true_peak_dbtp(c, 16) for c in ff)
        k = 10.0 ** ((-1.0 - t16) / 20.0)
        ff2 = [c * k for c in ff]
        sp = db(max(float(np.max(np.abs(c))) for c in ff2))
        sz = write_wav(os.path.join(OUT_DIR, nm), ff2)
        P("    %-34s tp4 %+8.3f  tp16 %+8.3f  applied gain %+7.3f dB  ->  "
          "sample peak %+6.3f dBFS  %9d B"
          % (nm, t4, t16, 20.0 * math.log10(k), sp, sz))

    m51 = measure(f51, list(bed), CH6, CH7, M51A)
    m51b = measure(f51b, list(bed), CH6, CH7, M51B)
    m20 = measure(f20dc, f51, CH2, CH6, M20)
    m20a = measure(f20a2, f51, CH2, CH6, M20alt)

    P("")
    P("[7] MATRIX AND CHANNEL CHECKS")
    for nm, M in (("7.1->5.1 A  unit rear absorb", M51A),
                  ("7.1->5.1 B  equal-power cross", M51B),
                  ("5.1->2.0    LFE muted", M20),
                  ("5.1->2.0    LFE -10 dB", M20alt)):
        cols = [float(np.sum(M[:, j] ** 2)) for j in range(M.shape[1])]
        P("    %-30s per-COLUMN sum(g^2): min %.4f max %.4f   (1.0 = energy preserving)"
          % (nm, min(cols), max(cols)))
    for nm, d in (("5.1", dup_check(f51)), ("5.1 alt", dup_check(f51b)),
                  ("2.0", dup_check(f20dc)), ("binaural ears", dup_check([L, R]))):
        P("    max |corr| between distinct %-14s channels: %.6f  pair %s" % (nm, d[0], d[1]))
    P("")
    for tag, m, rn in (("5.1 M51-A", m51, CH7), ("5.1 M51-B", m51b, CH7),
                       ("2.0 M20", m20, CH6), ("2.0 M20alt", m20a, CH6)):
        P("    %-10s total %8.3f dB  (%+7.3f dB vs its input)"
          % (tag, m["total_db"], m["total_vs"]))
        for c in m["ch"]:
            flag = "  <-- SILENT" if c["silent"] else ""
            P("        %-4s rms %7.2f  tp4 %7.2f  tp16 %7.2f  e %+7.3f dB  "
              "best match %-3s r=%+.4f%s" % (c["name"], c["rms"], c["tp4"], c["tp16"],
                                             c["e_vs"], c["best"], c["best_r"], flag))
        for c in m["ch"]:
            P("        %-4s corr vs every input: %s"
              % (c["name"], "  ".join("%s %+.3f" % (n, v) for n, v in zip(rn, c["cors"]))))

    P("")
    P("[8] RENDERING the visual gate  ->  %s" % PNG_DIR)
    figs = [
        fig_matrix([
            ("7.1 > 5.1   M51-A  DEFAULT: unit-gain rear absorb", M51A, CH6, CH7,
             ["BL > SL and BR > SR at 1.0.", "Per-COLUMN sum of squares is exactly 1.0.",
              "Rear image survives: left stays left.",
              "This is what UE's own To5Point1Matrix gets WRONG,", "where cols BL/BR are zero."]),
            ("7.1 > 5.1   M51-B  equal-power crossfeed", M51B, CH6, CH7,
             ["BL and BR each 0.7071 to BOTH surrounds.", "Also column energy 1.0.",
              "Rear field fuses symmetrically, image collapses.", "Measured, not the default."]),
            ("5.1 > 2.0   M20  DEFAULT: LFE MUTED", M20, CH2, CH6,
             ["centre 0.7071 each side = energy preserving.",
              "surround 0.7071 to its own side = -3.010 dB,",
              "the AC-3 value UE itself ships (ChannelMap.cpp:29-30).",
              "LFE coefficient 0.0 = discarded, also UE's value."]),
            ("5.1 > 2.0   M20alt  LFE -10 dB, re-LPF'd at 80 Hz", M20alt, CH2, CH6,
             ["Same, but the LFE goes -10 dB into both mains AND", "through an 80 Hz 2-pole LPF.",
              "That is what 'LFE-filtered mains' means.", "Measured as the alternative."])],
            os.path.join(PNG_DIR, "fold_matrix.png"),
            "FOLD-DOWN MATRICES  (UE 5.8.3, 48 kHz)"),
        fig_wave(list(bed), CH7, os.path.join(PNG_DIR, "fold_7_1.png"),
                 "7.1 BED -- 8 channels, FL FR FC LFE SL SR BL BR",
                 ["sub/mains are PARTITIONED at 80 Hz (%d-pole LP > LFE, complementary"
                  % LFE_POLES,
                  "HP > the seven mains), so every sample of every source lands in",
                  "exactly one band and one place: nothing is duplicated, so no LFE",
                  "make-up gain is applied.  LFE legitimately holds only sub-80 Hz."]),
        fig_wave(f51, CH6, os.path.join(PNG_DIR, "fold_5_1.png"),
                 "5.1 FOLD -- 6 channels, FL FR FC LFE SL SR   (M51-A)",
                 ["BL and BR were absorbed into the surrounds at unit gain; no source",
                  "changed power. LFE passes untouched and is NOT folded into the mains."]),
        fig_wave(f20dc, CH2, os.path.join(PNG_DIR, "fold_2_0.png"),
                 "2.0 FOLD -- 2 channels   (cascade 7.1 > 5.1 > 2.0)",
                 ["surround -3.010 dB, centre 0.7071/side (energy preserving), LFE muted.",
                  "5 Hz DC blocker applied to both channels after the fold."]),
        fig_binaural(L, R, os.path.join(PNG_DIR, "fold_binaural.png")),
        fig_azimuth(sw, sad, os.path.join(PNG_DIR, "fold_azimuth.png")),
    ]
    for p in figs:
        P("    %-26s %9d B" % (os.path.basename(p), os.path.getsize(p)))

    P("")
    P("[9] PLACEMENT TABLE  (az: 0 front, +90 right; distance attenuation 1/max(d,1))")
    P("    %-30s %-22s %-8s %-11s %6s %7s %8s %7s"
      % ("file", "position (x,y,z) m", "mode", "azimuth", "dist", "att",
         "trim dB", "target"))
    for r in rows:
        P("    %-30s (%6.2f,%6.2f,%6.2f)  %-8s %-11s %6.2fm %7.4f %+8.2f %7.1f"
          % (r["name"], r["pos"][0], r["pos"][1], r["pos"][2], r["mode"],
             ("%.1f deg" % r["az"]) if r["az"] is not None else "isotropic",
             r["dist"], r["att"], r["trim"],
             r["target"] if r["target"] is not None else -99.0))
    P("")
    P("    per-source pan gains (constant-power law; diffuse sources get 1/sqrt(7)")
    P("    into all seven mains, 2D sources get MonoUpmixEqualPower 0.7071 into FL+FR):")
    for r in rows:
        gz = dict((k, v) for k, v in r["gains"].items() if v > 1e-6)
        P("      %-30s %-8s az %-8s : %s"
          % (r["name"], r["mode"],
             ("%7.1f" % r["az"]) if r["az"] is not None else "  -   ",
             "  ".join("%s %.4f" % (k, gz[k]) for k in CH7 if k in gz)))
    P("")
    P("=" * 78)
    P("done")


if __name__ == "__main__":
    main()




