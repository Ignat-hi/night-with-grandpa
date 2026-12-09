# -*- coding: utf-8 -*-
"""Voice-identity probe: compare each pack's renders against the Silero
reference clip that ALL packs clone from, and against each other.

Metrics (all MEASURED, all proxies - none is a substitute for a human ear):
  f0_med / f0_p10 / f0_p90 : median and 10/90th-percentile fundamental (yin)
  mfcc_cos_ref             : cosine similarity of mean-MFCC (c0 excluded) to
                             the reference clip -> timbre channel proxy
  mfcc_cos_xtts            : cosine similarity to the shipped XTTS-v2 render
                             of the SAME line -> "did the voice move?"
  spec_centroid_hz         : spectral centroid, brightness proxy
"""
import sys, os, re, json, glob, argparse
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import soundfile as sf
import librosa

SR = 48000
BAK = r"E:\GNight\Audio\Archive\silero_backup"
PACKS = {
    "xtts_v2": r"E:\GNight\Audio\Voice",
    "voxcpm2": r"E:\GNight\Audio\Voice_Upgrade\voxcpm2",
    "chatterbox": r"E:\GNight\Audio\Voice_Upgrade\chatterbox",
}
REF = {
    ("grandpa", "ru"): "grandpa_04_ru.wav", ("grandpa", "en"): "grandpa_04_en.wav",
    ("ignat", "ru"): "ignat_05_ru.wav", ("ignat", "en"): "ignat_05_en.wav",
    ("grandma", "ru"): "grandma_01_ru.wav", ("grandma", "en"): "grandma_01_en.wav",
}


def feat(path, n_mfcc=20):
    y, sr = sf.read(path, dtype="float64")
    if y.ndim > 1:
        y = y.mean(axis=1)
    if sr != SR:
        y = librosa.resample(y, orig_sr=sr, target_sr=SR)
    if y.size < SR // 20:
        y = np.pad(y, (0, SR // 20 - y.size))
    f0 = librosa.yin(y, fmin=60, fmax=400, sr=SR, frame_length=2048)
    f0 = f0[np.isfinite(f0) & (f0 > 60) & (f0 < 400)]
    M = librosa.feature.mfcc(y=y, sr=SR, n_mfcc=n_mfcc)
    mf = M[1:].mean(axis=1)                      # drop c0 (energy, not timbre)
    mf = mf / (np.linalg.norm(mf) + 1e-9)
    cen = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=SR)))
    rms = float(np.mean(librosa.feature.rms(y=y)))
    return {
        "f0_med": round(float(np.median(f0)), 1) if f0.size else None,
        "f0_p10": round(float(np.percentile(f0, 10)), 1) if f0.size else None,
        "f0_p90": round(float(np.percentile(f0, 90)), 1) if f0.size else None,
        "mfcc": mf, "centroid": round(cen, 1), "rms": round(float(rms), 5),
    }


def cos(a, b):
    return round(float(np.dot(a, b)), 4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=r"E:\GNight\.tools\tts\logs\voice_identity.json")
    a = ap.parse_args()

    # reference embeddings
    refs = {k: feat(os.path.join(BAK, v)) for k, v in REF.items()}
    print("=== reference clips (Silero) ===")
    for k, v in sorted(refs.items()):
        print(f"  {k[0]:8s} {k[1]}  f0_med {v['f0_med']:6.1f} Hz  "
              f"f0_p10-p90 {v['f0_p10']:5.1f}-{v['f0_p90']:5.1f}  "
              f"centroid {v['centroid']:7.1f} Hz")

    table, emb = [], {}
    for pack, d in PACKS.items():
        for p in sorted(glob.glob(os.path.join(d, "*.wav"))):
            b = os.path.splitext(os.path.basename(p))[0]
            m = re.match(r"^([a-z]+)_(\d+)_([a-z]{2})$", b)
            if not m:
                continue
            ch, lang = m.group(1), m.group(3)
            rk = (ch, lang)
            if rk not in REF:
                continue
            f = feat(p)
            emb[(pack, b)] = f["mfcc"]
            row = {
                "pack": pack, "line": b, "char": ch, "lang": lang,
                "f0_med": f["f0_med"], "f0_p10": f["f0_p10"], "f0_p90": f["f0_p90"],
                "f0_ref": refs[rk]["f0_med"],
                "f0_ratio": round(f["f0_med"] / refs[rk]["f0_med"], 3) if f["f0_med"] else None,
                "centroid": f["centroid"],
                "mfcc_cos_ref": cos(f["mfcc"], refs[rk]["mfcc"]),
            }
            table.append(row)

    byline = {}
    for r in table:
        byline.setdefault(r["line"], {})[r["pack"]] = r
    for line, d in byline.items():
        for pack in ("voxcpm2", "chatterbox"):
            if pack in d and "xtts_v2" in d:
                d[pack]["mfcc_cos_xtts"] = cos(
                    emb[(pack, line)], emb[("xtts_v2", line)])

    json.dump(table, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    hdr = (f"{'line':14s} {'pack':11s} {'f0_med':>7s} {'f0_ref':>7s} {'ratio':>6s} "
           f"{'cent_hz':>8s} {'cos_ref':>8s} {'cos_xtts':>9s}")
    print("\n" + hdr)
    print("-" * len(hdr))
    for line in sorted(byline):
        for pack in ("xtts_v2", "voxcpm2", "chatterbox"):
            if pack not in byline[line]:
                continue
            r = byline[line][pack]
            cx = r.get("mfcc_cos_xtts")
            print(f"{line:14s} {pack:11s} {r['f0_med']:7.1f} {r['f0_ref']:7.1f} "
                  f"{r['f0_ratio']:6.3f} {r['centroid']:8.1f} {r['mfcc_cos_ref']:8.4f} "
                  f"{(f'{cx:9.4f}' if cx is not None else '        -')}")

    print("\n=== per-pack aggregate (Grandpa only, the character asset) ===")
    for pack in PACKS:
        rows = [r for r in table if r["pack"] == pack and r["char"] == "grandpa"]
        if not rows:
            continue
        ratios = [r["f0_ratio"] for r in rows if r["f0_ratio"]]
        cosr = [r["mfcc_cos_ref"] for r in rows]
        cosx = [r["mfcc_cos_xtts"] for r in rows if r.get("mfcc_cos_xtts") is not None]
        print(f"  {pack:11s} n={len(rows):2d}  f0_ratio mean {np.mean(ratios):.3f} "
              f"(min {min(ratios):.3f} max {max(ratios):.3f})  "
              f"cos_ref mean {np.mean(cosr):.4f}"
              + (f"  cos_xtts mean {np.mean(cosx):.4f}" if cosx else ""))


if __name__ == "__main__":
    main()
