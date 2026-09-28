# -*- coding: utf-8 -*-
"""Are the renders reproducible? The pilot and the full run used identical
parameters and identical reference clips, so any difference is sampling noise.
VoxCPM2 is a diffusion/AR model; Chatterbox is AR with a temperature knob.
"""
import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import soundfile as sf

UP = r"E:\GNight\Audio\Voice_Upgrade"


def load(p):
    x, sr = sf.read(p, dtype="float64")
    if x.ndim > 1:
        x = x.mean(axis=1)
    return x, sr


for pack, pilot in (("voxcpm2", "voxcpm2_pilot"), ("chatterbox", "chatterbox_pilot")):
    print("=" * 78)
    print(pack)
    a_dir, b_dir = os.path.join(UP, pilot), os.path.join(UP, pack)
    for f in sorted(os.listdir(a_dir)):
        if not f.endswith(".wav"):
            continue
        pa, pb = os.path.join(a_dir, f), os.path.join(b_dir, f)
        if not os.path.exists(pb):
            continue
        xa, sra = load(pa)
        xb, srb = load(pb)
        da, db = len(xa) / sra, len(xb) / srb
        n = min(len(xa), len(xb))
        rms_d = 20 * np.log10(
            (np.sqrt(np.mean((xa[:n] - xb[:n]) ** 2)) + 1e-12) /
            (np.sqrt(np.mean(xa[:n] ** 2)) + 1e-12))
        print(f"  {f:20s} pilot {da:6.2f}s   full {db:6.2f}s   "
              f"delta {100*(db-da)/da:+6.1f}%   waveform delta {rms_d:6.1f} dB")
