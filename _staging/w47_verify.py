"""W47 audio gate verifier.

Measures every WAV in the given directory tree with .tools/audio/measure_wav.py
(the project's stdlib RIFF / BS.1770 instrument) and gates each file on:
  * container  : 48000 Hz, 24-bit, 2 channels
  * true peak  : 4x-oversampled true peak <= -4.00 dBTP
  * clipping   : no sample above full scale
Writes a JSON record and a markdown table.

Usage: python _staging/w47_verify.py <dir> <out_prefix>
"""
import json
import os
import subprocess
import sys

MEASURE = os.path.join(".tools", "audio", "measure_wav.py")
CEIL = -4.0


def measure(path):
    out = subprocess.run(
        [sys.executable, MEASURE, path, "--json"],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)


def main():
    root = sys.argv[1]
    prefix = sys.argv[2]
    recursive = "--recursive" in sys.argv

    # Top level only by default, and that is deliberate. Audio/Music has sibling
    # delivery lanes (PCM16/, LOSSY_TIER_OGG/) that are NOT what the game loads:
    # a packaged run logs
    #   loaded .../Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz, source 24-bit -> 16-bit
    # i.e. the top-level 24-bit masters. Walking the whole tree silently mixed 24
    # rows into a gate whose subject is 12, and every PCM16 row then failed the
    # 24-bit container check -- a "12 of 24 FAIL" that reads like broken audio and
    # is actually the instrument measuring two different lanes as one.
    files = []
    skipped_dirs = []
    if recursive:
        for dirpath, _dirnames, filenames in os.walk(root):
            for fn in sorted(filenames):
                if fn.lower().endswith(".wav"):
                    files.append(os.path.join(dirpath, fn))
    else:
        for entry in sorted(os.listdir(root)):
            full = os.path.join(root, entry)
            if os.path.isdir(full):
                if any(f.lower().endswith(".wav") for f in os.listdir(full)):
                    skipped_dirs.append(entry)
                continue
            if entry.lower().endswith(".wav"):
                files.append(full)
        for name in skipped_dirs:
            print("note: skipped alternate delivery lane %s/ (not the path the game loads;"
                  " pass --recursive to include it)" % name)
    files.sort()

    rows = []
    for path in files:
        m = measure(path)
        c = m["container"]
        lv = m["levels"]
        ld = m.get("loudness", {})
        tp = lv["true_peak_4x_dbfs"]
        sp = lv["sample_peak_dbfs"]
        over = [ch for ch in lv["per_channel"] if ch["peak_dbfs"] > 0.0]
        container_ok = (
            c["sample_rate_hz"] == 48000 and c["bit_depth"] == 24 and c["channels"] == 2
        )
        rows.append({
            "file": os.path.basename(path),
            "dir": os.path.basename(os.path.dirname(path)),
            "rate": c["sample_rate_hz"],
            "bits": c["bit_depth"],
            "ch": c["channels"],
            "dur_s": c["duration_s"],
            "sample_peak_dbfs": sp,
            "true_peak_dbtp": tp,
            "integrated_lufs": ld.get("integrated_lufs"),
            "lra_lu": ld.get("loudness_range_lu"),
            "channels_clipping": len(over),
            "container_ok": container_ok,
            "tp_ok": tp is not None and tp <= CEIL,
            "verdict": "PASS" if (container_ok and tp is not None and tp <= CEIL and not over) else "FAIL",
        })

    payload = {
        "ceiling_dbtp": CEIL,
        "instrument": ".tools/audio/measure_wav.py (4x oversampled true peak)",
        "count": len(rows),
        "pass": sum(1 for r in rows if r["verdict"] == "PASS"),
        "fail": sum(1 for r in rows if r["verdict"] == "FAIL"),
        "rows": rows,
    }
    with open(prefix + ".json", "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)

    lines = [
        "| file | dir | rate | bits | ch | dur s | sample peak dBFS | true peak dBTP | LUFS-I | LRA | clip ch | verdict |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            "| {file} | {dir} | {rate} | {bits} | {ch} | {dur_s:.2f} | {sample_peak_dbfs:.2f} | "
            "{true_peak_dbtp:.2f} | {integrated_lufs:.2f} | {lra_lu:.1f} | {channels_clipping} | **{verdict}** |".format(**r)
        )
    with open(prefix + ".md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(json.dumps({"count": payload["count"], "pass": payload["pass"], "fail": payload["fail"],
                      "worst_tp": max(r["true_peak_dbtp"] for r in rows) if rows else None,
                      "json": prefix + ".json", "md": prefix + ".md"}, indent=2))


if __name__ == "__main__":
    main()
