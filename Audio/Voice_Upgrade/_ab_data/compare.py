# -*- coding: utf-8 -*-
"""Aggregate the three packs' measurements into one decision table."""
import sys, os, json, glob
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

LOGS = r"E:\GNight\.tools\tts\logs"
PACKS = ["xtts_v2_baseline", "voxcpm2", "chatterbox"]
OUT = r"E:\GNight\Audio\Voice_Upgrade\_comparison.json"

data = {}
for p in PACKS:
    f = os.path.join(LOGS, f"meas_{p}.json")
    if os.path.exists(f):
        data[p] = json.load(open(f, encoding="utf-8"))

common = None
for p, d in data.items():
    k = set(d)
    common = k if common is None else (common & k)
common = sorted(common)
print(f"comparable lines: {len(common)}\n")

# ---- headline aggregates -------------------------------------------------
print("=" * 104)
print(f"{'pack':18s} {'n':>3s} {'WER% mean':>9s} {'WER% med':>8s} {'WER=0%':>7s} "
      f"{'sim mean':>8s} {'sim<0.9':>7s} {'rms spread':>10s} {'max|DC|':>8s} "
      f"{'clip%':>6s} {'48k/mono/16':>12s}")
print("-" * 104)
summary = {}
for p in PACKS:
    d = data[p]
    wers = [d[k]["wer"] for k in common if d[k]["wer"] is not None]
    sims = [d[k]["sim"] for k in common]
    rms = [d[k]["rms_dbfs"] for k in common]
    dcs = [abs(d[k]["dc_offset"]) for k in common]
    clip = max(d[k]["clip_pct"] for k in common)
    okfmt = all(d[k]["ok_48k_mono_16"] for k in common)
    z = sum(1 for w in wers if w == 0)
    summary[p] = {
        "n": len(common), "wer_mean": round(float(np.mean(wers)), 4),
        "wer_median": round(float(np.median(wers)), 4), "wer_zero": z,
        "wer_n": len(wers), "sim_mean": round(float(np.mean(sims)), 4),
        "sim_below_0.9": sum(1 for s in sims if s < 0.9),
        "rms_spread_db": round(float(max(rms) - min(rms)), 2),
        "rms_min": round(float(min(rms)), 2), "rms_max": round(float(max(rms)), 2),
        "max_abs_dc": round(float(max(dcs)), 5), "max_clip_pct": clip,
        "all_48k_mono_pcm16": okfmt,
        "total_dur_s": round(float(sum(d[k]["dur"] for k in common)), 2),
    }
    s = summary[p]
    print(f"{p:18s} {s['n']:3d} {s['wer_mean']*100:8.2f}% {s['wer_median']*100:7.2f}% "
          f"{s['wer_zero']:3d}/{s['wer_n']:<3d} {s['sim_mean']:8.4f} "
          f"{s['sim_below_0.9']:7d} {s['rms_spread_db']:9.2f} {s['max_abs_dc']:8.5f} "
          f"{s['max_clip_pct']:6.4f} {str(okfmt):>12s}")

# ---- per-line WER matrix -------------------------------------------------
print("\n" + "=" * 104)
print("PER-LINE WER (%)  /  difflib sim      --  * = interjection, WER not meaningful")
print("-" * 104)
print(f"{'line':14s} " + "".join(f"{p[:11]:>13s}" for p in PACKS))
print("-" * 104)
matrix = {}
for k in common:
    cells = []
    for p in PACKS:
        r = data[p][k]
        cells.append((f"skipped" if r["skip_asr"]
                      else f"{r['wer']*100:5.1f}/{r['sim']:.3f}"))
    matrix[k] = {p: data[p][k] for p in PACKS}
    print(f"{k:14s} " + "".join(f"{c:>13s}" for c in cells))

# ---- per-character breakdown --------------------------------------------
print("\n" + "=" * 104)
print("PER-CHARACTER mean WER (Grandpa = the antagonist character asset)")
print("-" * 104)
for ch in ("grandpa", "grandma", "ignat"):
    ks = [k for k in common if k.startswith(ch)]
    if not ks:
        continue
    cells = []
    for p in PACKS:
        w = [data[p][k]["wer"] for k in ks if data[p][k]["wer"] is not None]
        cells.append(f"{np.mean(w)*100:6.2f}% (n={len(w)})")
    print(f"{ch:14s} " + "".join(f"{c:>13s}" for c in cells))

# ---- duration comparison -------------------------------------------------
print("\n" + "=" * 104)
print("DURATION (s) -- XTTS is the shipped timing; subtitles.json is built on it")
print("-" * 104)
print(f"{'line':14s} " + "".join(f"{p[:11]:>13s}" for p in PACKS))
for k in common:
    print(f"{k:14s} " + "".join(f"{data[p][k]['dur']:13.2f}" for p in PACKS))

# ---- the four designated test lines --------------------------------------
DESIGNATED = ["grandpa_01", "grandpa_03", "grandpa_08", "grandma_01"]
print("\n" + "=" * 104)
print("DESIGNATED TEST LINES (threat whisper / tsss / tender / calm narrator)")
print("-" * 104)
for k in DESIGNATED:
    for suf in ("ru", "en"):
        n = f"{k}_{suf}"
        if n not in common:
            continue
        print(f"\n  {n}")
        for p in PACKS:
            r = data[p][n]
            w = "n/a" if r["wer"] is None else f"{r['wer']*100:.1f}%"
            print(f"    {p:18s} dur {r['dur']:5.2f}s  sim {r['sim']:.3f}  WER {w:>7s}  "
                  f"rms {r['rms_dbfs']:7.2f}  |DC| {abs(r['dc_offset']):.5f}  "
                  f"clip {r['clip_pct']:.4f}%")
            print(f"      asr: {r['asr'] or '(interjection - not scoreable)'}")

json.dump({"summary": summary, "matrix": matrix, "common": common},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"\nwrote {OUT}")
