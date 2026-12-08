#!/usr/bin/env python3
"""Five-cue census across every tree that holds the carousel WAVs (lane w19).

Every number is read from the file: bytes from stat, SHA256 from the bytes, format from
the RIFF header.  No filename is trusted for anything but locating the file.
"""
import hashlib
import json
import os
import wave

ROOT = r"E:\GNight\Audio"
TREES = [
    ("Generated", os.path.join(ROOT, r"Generated\SFX_Batch2")),
    ("Generated/_master24", os.path.join(ROOT, r"Generated\SFX_Batch2\_master24")),
    ("Mastered", os.path.join(ROOT, r"Mastered\Generated\SFX_Batch2")),
    ("Mastered_714", os.path.join(ROOT, r"Mastered_714\Generated\SFX_Batch2")),
    ("Mastered_714/_master24", os.path.join(ROOT, r"Mastered_714\Generated\SFX_Batch2\_master24")),
    ("Mastered_dcfix", os.path.join(ROOT, r"Mastered_dcfix\Generated\SFX_Batch2")),
]
CUES = ["Carousel_HorseCreak", "Carousel_OrganStrain", "Carousel_Running",
        "Carousel_SpinUp", "Carousel_Stop"]


def probe(path):
    with open(path, "rb") as fh:
        blob = fh.read()
    with wave.open(path, "rb") as w:
        fmt = {
            "ch": w.getnchannels(), "sr": w.getframerate(),
            "bits": w.getsampwidth() * 8,
            "dur_s": round(w.getnframes() / float(w.getframerate()), 4),
        }
    fmt.update({"path": path, "bytes": len(blob),
                "sha256": hashlib.sha256(blob).hexdigest()})
    return fmt


def main():
    rows = []
    for cue in CUES:
        for tree, d in TREES:
            p = os.path.join(d, cue + ".wav")
            if not os.path.isfile(p):
                rows.append({"cue": cue, "tree": tree, "path": p, "missing": True})
                continue
            r = probe(p)
            r.update(cue=cue, tree=tree)
            rows.append(r)

    print("| Cue | Tree | Bytes | Format | SHA256 |")
    print("|---|---|---|---|---|")
    for r in rows:
        if r.get("missing"):
            print("| %s | %s | MISSING | - | - |" % (r["cue"], r["tree"]))
        else:
            print("| %s | %s | %d | %d ch / %d Hz / %d-bit / %.3f s | `%s` |"
                  % (r["cue"], r["tree"], r["bytes"], r["ch"], r["sr"], r["bits"],
                     r["dur_s"], r["sha256"]))

    print("\nEquality groups (same cue, same SHA256):")
    for cue in CUES:
        by = {}
        for r in rows:
            if r["cue"] == cue and not r.get("missing"):
                by.setdefault(r["sha256"], []).append(r["tree"])
        for sha, trees in by.items():
            print("  %-22s %s  <- %s" % (cue, sha[:16], ", ".join(trees)))

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "census.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"trees": [t for t, _ in TREES], "cues": CUES, "rows": rows}, fh, indent=1)
    print("\nJSON:", out)


if __name__ == "__main__":
    main()
