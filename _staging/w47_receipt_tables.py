"""Emit the per-file audio tables for the Beta1 receipt as markdown.

The receipt must carry a per-file table with verdicts, and hand-transcribing 56
rows from JSON is exactly how a receipt acquires a number nobody measured. So
this reads the gate tables and prints markdown that can be pasted verbatim.

Usage: python _staging/w47_receipt_tables.py > _staging/w48_audio_tables.md
"""
import json

LANES = [
    ("Music", "_staging/w47_music_verify.json", "48000 Hz / 24-bit / 2 ch"),
    ("Voice", "_staging/w49_installed_voice16.json", "48000 Hz / 16-bit / 1 ch"),
]


def table(title, path, container):
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    rows = d["rows"]
    worst = max(rows, key=lambda r: r["true_peak_dbtp"])
    best = min(rows, key=lambda r: r["true_peak_dbtp"])
    print("### %s - %d/%d PASS, worst **%.3f dBTP**, best %.3f dBTP (%s)\n"
          % (title, d.get("pass_", d.get("pass")), d["count"],
             worst["true_peak_dbtp"], best["true_peak_dbtp"], container))
    print("| file | dur s | sample peak dBFS | true peak dBTP | verdict |")
    print("|---|---|---|---|---|")
    for r in rows:
        print("| `%s` | %.2f | %.2f | **%.3f** | %s |"
              % (r["file"], r["dur_s"], r["sample_peak_dbfs"],
                 r["true_peak_dbtp"], r["verdict"]))
    print()


for title, path, container in LANES:
    table(title, path, container)
