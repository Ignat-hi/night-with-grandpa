# -*- coding: utf-8 -*-
"""Print the per-line ASR transcripts for the lines that fail identically
across all three packs - to separate TTS error from ASR/reference error."""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
LOG = r"E:\GNight\.tools\tts\logs\meas_%s.json"
packs = {p: json.load(open(LOG % p, encoding="utf-8"))
         for p in ("xtts_v2_baseline", "voxcpm2", "chatterbox")}

for line in ("ignat_10_ru", "ignat_04_en", "ignat_03_ru", "ignat_09_en",
             "grandpa_02_en", "ignat_06_ru", "ignat_06_en"):
    if line not in packs["xtts_v2_baseline"]:
        continue
    print("=" * 78)
    print(f"{line}   REF: {packs['xtts_v2_baseline'][line]['ref']}")
    for p, d in packs.items():
        r = d[line]
        w = "n/a" if r["wer"] is None else f"{r['wer']*100:5.1f}%"
        print(f"  {p:17s} WER {w:>7s}  {r['asr']}")
