# -*- coding: utf-8 -*-
"""Verify every numeric claim in the report against the raw measurement JSON."""
import json, sys, os, glob
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import soundfile as sf

L = r"E:\GNight\.tools\tts\logs"
P = {p: json.load(open(os.path.join(L, f"meas_{p}.json"), encoding="utf-8"))
     for p in ("xtts_v2_baseline", "voxcpm2", "chatterbox")}
ok = fail = 0


def chk(label, got, want, tol=0.0):
    """Report values are rounded for the table, so allow a rounding tolerance."""
    global ok, fail
    if isinstance(got, float) and isinstance(want, float) and tol == 0.0:
        tol = 0.5 * 10 ** (-max(0, len(str(want).split(".")[-1]) if "." in str(want) else 0))
    good = abs(got - want) <= tol + 1e-9 if isinstance(got, (int, float)) else got == want
    print(f"  [{'OK ' if good else 'BAD'}] {label:52s} got {got!r:>12}  report {want!r}")
    ok, fail = (ok + 1, fail) if good else (ok, fail + 1)


def wer(pack, line):
    return P[pack][line]["wer"] * 100


print("== headline table ==")
for pack, mwer, z, sim, nlow, dc in (
        ("xtts_v2_baseline", 8.89, 32, 0.9619, 5, 0.01170),
        ("voxcpm2", 7.03, 35, 0.9808, 3, 0.00303),
        ("chatterbox", 23.96, 25, 0.9330, 9, 0.01648)):
    d = P[pack]
    w = [v["wer"] for v in d.values() if v["wer"] is not None]
    chk(f"{pack} mean WER", round(float(np.mean(w)) * 100, 2), mwer)
    chk(f"{pack} WER=0 count", sum(1 for x in w if x == 0), z)
    chk(f"{pack} n scored", len(w), 43)
    chk(f"{pack} mean sim", round(float(np.mean([v['sim'] for v in d.values()])), 4), sim)
    chk(f"{pack} sim<0.9", sum(1 for v in d.values() if v["sim"] < 0.9), nlow)
    chk(f"{pack} max abs DC", round(max(abs(v["dc_offset"]) for v in d.values()), 5), dc)
    chk(f"{pack} n files", len(d), 44)

print("\n== per-character mean WER ==")
for ch, xs, vb, cb in (("grandpa", 16.22, 10.67, 31.22),
                       ("grandma", 4.17, 0.00, 43.25),
                       ("ignat", 5.28, 7.11, 10.79)):
    for pack, want in (("xtts_v2_baseline", xs), ("voxcpm2", vb), ("chatterbox", cb)):
        w = [v["wer"] for k, v in P[pack].items() if k.startswith(ch) and v["wer"] is not None]
        chk(f"{pack} {ch} WER", round(float(np.mean(w)) * 100, 2), want)

print("\n== designated test lines ==")
for pack, line, dur, sim, w in (("xtts_v2_baseline", "grandpa_01_ru", 1.56, 0.174, 100.0),
                                 ("voxcpm2", "grandpa_01_ru", 1.15, 0.800, 100.0),
                                 ("chatterbox", "grandpa_01_ru", 1.05, 0.727, 100.0),
                                 ("xtts_v2_baseline", "grandpa_08_en", 2.83, 0.871, 20.0),
                                 ("voxcpm2", "grandpa_08_en", 2.70, 0.935, 10.0),
                                 ("xtts_v2_baseline", "grandpa_06_ru", 3.33, 0.933, 50.0),
                                 ("voxcpm2", "grandpa_06_ru", 2.11, 1.000, 0.0),
                                 ("chatterbox", "grandma_01_ru", 3.72, 0.989, 28.6)):
    chk(f"{pack} {line} dur", P[pack][line]["dur"], dur)
    chk(f"{pack} {line} sim", P[pack][line]["sim"], sim)
    chk(f"{pack} {line} WER", wer(pack, line), w)

print("\n== durations (totals) ==")
for name, d, want in (("xtts", r"E:\GNight\Audio\Voice", 138.46),
                      ("voxcpm2", r"E:\GNight\Audio\Voice_Upgrade\voxcpm2", 104.02),
                      ("chatterbox", r"E:\GNight\Audio\Voice_Upgrade\chatterbox", 135.29)):
    t = sum(sf.info(p).frames / sf.info(p).samplerate for p in glob.glob(os.path.join(d, "*.wav")))
    chk(f"{name} total dur", round(t, 2), want, tol=0.05)
chk("grandpa_04_ru xtts", P["xtts_v2_baseline"]["grandpa_04_ru"]["dur"], 5.93)
chk("grandpa_04_ru voxcpm2", P["voxcpm2"]["grandpa_04_ru"]["dur"], 2.36)

print("\n== format contract, all 132 renders ==")
bad = [(p, k) for p, d in P.items() for k, v in d.items() if not v["ok_48k_mono_16"]]
chk("non-conforming files", len(bad), 0)
clipmax = max(v["clip_pct"] for d in P.values() for v in d.values())
chk("max clip %", clipmax, 0.0, tol=1e-9)

print("\n== RMS spread per pack ==")
for pack, want in (("xtts_v2_baseline", 6.76), ("voxcpm2", 7.62), ("chatterbox", 12.07)):
    r = [v["rms_dbfs"] for v in P[pack].values()]
    chk(f"{pack} rms spread", round(max(r) - min(r), 2), want, tol=0.01)

print("\n== voice identity (Grandpa) ==")
V = json.load(open(os.path.join(L, "voice_identity.json"), encoding="utf-8"))
for pack, ratio, lo, hi, cx in (("xtts_v2", 1.014, 0.907, 1.294, None),
                                ("voxcpm2", 1.003, 0.814, 1.274, 0.9578),
                                ("chatterbox", 1.109, 0.894, 1.475, 0.9532)):
    rr = [r["f0_ratio"] for r in V if r["pack"] == pack and r["char"] == "grandpa"]
    chk(f"{pack} f0_ratio mean", round(float(np.mean(rr)), 3), ratio)
    chk(f"{pack} f0_ratio min", round(min(rr), 3), lo)
    chk(f"{pack} f0_ratio max", round(max(rr), 3), hi)
    chk(f"{pack} n grandpa", len(rr), 16)
    if cx is not None:
        c = [r["mfcc_cos_xtts"] for r in V if r["pack"] == pack and r["char"] == "grandpa"
             and r.get("mfcc_cos_xtts") is not None]
        chk(f"{pack} cos_xtts mean", round(float(np.mean(c)), 4), cx)

print("\n== tsss physics ==")
T = json.load(open(os.path.join(L, "tsss_analysis.json"), encoding="utf-8"))
for name, cont, pad, fric, pk in (("xtts_v2 (shipped)", 1.50, 0.12, 0.250, 2),
                                  ("voxcpm2", 1.09, 0.15, 0.042, 4),
                                  ("chatterbox", 0.77, 0.35, 0.795, 3),
                                  ("procedural (no TTS)", 0.87, 0.11, 0.838, 4)):
    chk(f"{name} content_s", T[name]["content_s"], cont)
    chk(f"{name} pad_s", T[name]["pad_s"], pad)
    chk(f"{name} fric_ratio", T[name]["fric_ratio"], fric)
    chk(f"{name} n_peaks", T[name]["n_peaks"], pk)

print("\n== reference F0 ==")
for name, f0 in (("grandpa en", 78.5), ("grandpa ru", 77.7), ("ignat en", 250.4),
                 ("ignat ru", 134.3), ("grandma ru", 222.3), ("grandma en", 226.7)):
    chk(f"ref {name} f0", [r["f0_ref"] for r in V if r["char"] == name.split()[0]
                           and r["lang"] == name.split()[1]][0], f0)

print("\n== ASR artifact lines ==")
for line, want in (("ignat_10_ru", 33.3), ("ignat_04_en", 22.2)):
    for pack in ("xtts_v2_baseline", "voxcpm2"):
        chk(f"{pack} {line} WER", round(wer(pack, line), 1), want, tol=0.05)
    if line == "ignat_10_ru":
        # Chatterbox differs here and that IS a real (extra) TTS error
        chk("chatterbox ignat_10_ru WER (real error, not artifact)",
            round(wer("chatterbox", line), 1), 50.0, tol=0.05)

print(f"\n{'='*70}\n{ok} checks passed, {fail} FAILED")
sys.exit(1 if fail else 0)
