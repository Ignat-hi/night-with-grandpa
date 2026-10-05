"""Census every shipped WAV: channels, rate, bits, bytes.

Purpose: the project's docs carry a claim that the 44 voice WAVs are
"12-channel" and therefore "archive-only". A census is cheaper than an
argument, and a wrong premise costs a whole lane.
"""
import glob
import os
import wave
from collections import defaultdict

ROOTS = [
    "Audio/Music",
    "Audio/Voice",
    "Audio/Generated",
    "Audio/Voice_Upgrade/voxcpm2",
    "Audio/Voice_Upgrade/chatterbox",
    "Audio/Rendered",
]


def census():
    agg = defaultdict(lambda: [0, 0])
    for root in ROOTS:
        if not os.path.isdir(root):
            continue
        for path in sorted(glob.glob(root + "/**/*.wav", recursive=True)):
            try:
                with wave.open(path, "rb") as w:
                    key = (root, w.getnchannels(), w.getsampwidth() * 8, w.getframerate())
            except Exception as exc:  # noqa: BLE001 - census must survive one bad file
                key = (root, "ERR", str(exc)[:24], 0)
            agg[key][0] += 1
            agg[key][1] += os.path.getsize(path)
    return agg


def main():
    rows = census()
    print(f"{'root':<34}{'ch':>4}{'bits':>6}{'sr':>8}{'files':>7}{'MB':>9}")
    for key in sorted(rows, key=lambda k: (k[0], str(k[1]))):
        count, size = rows[key]
        print(
            f"{key[0]:<34}{str(key[1]):>4}{key[2]:>6}{key[3]:>8}"
            f"{count:>7}{size / 1048576:>9.1f}"
        )
    total = sum(v[0] for v in rows.values())
    print(f"{'TOTAL':<34}{'':>18}{total:>7}{sum(v[1] for v in rows.values()) / 1048576:>9.1f}")


if __name__ == "__main__":
    main()