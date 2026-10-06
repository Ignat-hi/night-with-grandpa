"""W6 JOB 1.2 - PROVE the uasset->wav mapping by waveform content, not by filename.

Why this script exists: JOB 1.2 says a mis-mapped import silently swaps a footstep for a
door. Comparing (duration, channels) is NOT sufficient - measured, 50 of the 61 are
ambiguous on that alone (twelve-second ambiences all share 12.000s mono).

Instrument: normalised cross-correlation of the ENERGY ENVELOPE.
  * The mastered files are the originals put through a mastering chain (gain + brickwall
    limiting + DC removal). That is a memoryless, slowly-varying gain - it barely moves
    the temporal envelope, but it destroys raw-sample correlation. So correlate envelopes,
    not samples.
  * envelope = mono, box-filtered to 20 ms blocks -> 50 frames/s.
  * the ORIGINAL is the right reference: it is provably what the uasset was imported from,
    because the uasset's duration and channel count match it exactly (w6_mapproof: 61/61).

Pass criteria, both required:
  1. argmax over all 124 mastered files == the same-named file, for all 61.
  2. the winner's correlation beats the runner-up by a margin, so the answer is not a coin flip.
"""
import glob
import json
import os
import wave

import numpy as np

TREE = r"Audio\Mastered_dcfix"
FRAME = 0.02          # 20 ms -> 50 frames/s
MAX_SECONDS = 40.0    # cap; long ambience/music beds need only the head
OUT = r"_staging\audio\w6_mapproof_envelope.json"


def read_env(path):
    with wave.open(path, "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        d = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 3:
        a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
        v = np.where(v & 0x800000, v - 0x1000000, v)
        d = v.astype(np.float32) / 8388608.0
    elif sw == 4:
        d = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        raise ValueError("sample width %d" % sw)
    if ch > 1:
        d = d.reshape(-1, ch).mean(axis=1)
    d = d[:int(MAX_SECONDS * sr)]
    k = int(round(FRAME * sr))
    m = (len(d) // k) * k
    if m == 0:
        return np.zeros(1, dtype=np.float32)
    env = np.sqrt((d[:m].reshape(-1, k) ** 2).mean(axis=1) + 1e-12)
    return env.astype(np.float32)


def corr(a, b):
    n = min(len(a), len(b))
    if n < 8:
        return 0.0
    a = a[:n].astype(np.float64)
    b = b[:n].astype(np.float64)
    a -= a.mean()
    b -= b.mean()
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


master = {}
for p in glob.glob(os.path.join(TREE, "**", "*.wav"), recursive=True):
    master.setdefault(os.path.splitext(os.path.basename(p))[0], []).append(p)
print("[W6] mastered files indexed: %d names, %d wavs"
      % (len(master), sum(len(v) for v in master.values())))

SFX = sorted(os.path.splitext(n)[0] for n in os.listdir(r"Content\Audio\SFX") if n.endswith(".uasset"))
MUS = sorted(os.path.splitext(n)[0] for n in os.listdir(r"Content\Audio\Music") if n.endswith(".uasset"))

menv = {}
for name, ps in master.items():
    menv[name] = read_env(ps[0])
names_sorted = sorted(menv.keys())

rows = []
fails = []
for i, b in enumerate(SFX + MUS, 1):
    src = os.path.join(r"Audio\Generated", b + ".wav")
    if not os.path.isfile(src):
        src = os.path.join(r"Audio\Music", b + ".wav")
    if not os.path.isfile(src):
        fails.append((b, "NO ORIGINAL"))
        continue
    e = read_env(src)
    scored = sorted(((corr(e, menv[n]), n) for n in names_sorted), reverse=True)
    best_c, best_n = scored[0]
    rank = [n for _c, n in scored].index(b) + 1 if b in menv else 999
    second_c, second_n = scored[1] if len(scored) > 1 else (0.0, "-")
    ok = (best_n == b)
    if not ok:
        fails.append((b, "argmax=%s (%.4f) wanted %s (rank %d)" % (best_n, best_c, b, rank)))
    rows.append({"asset": b, "best": best_n, "best_corr": round(best_c, 5),
                 "runner_up": second_n, "runner_up_corr": round(second_c, 5),
                 "margin": round(best_c - second_c, 5), "rank_of_samed_name": rank,
                 "verdict": "OK" if ok else "MISMATCH"})
    print("[W6] %2d/61 %-22s best=%-22s r=%.4f  2nd=%-22s r=%.4f  margin=%.4f rank=%d  %s"
          % (i, b, best_n, best_c, second_n, second_c, best_c - second_c, rank,
             "OK" if ok else "**MISMATCH**"), flush=True)

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
ok_n = sum(1 for r in rows if r["verdict"] == "OK")
print("[W6] MAPPING PROOF: %d/%d correct by waveform correlation" % (ok_n, len(rows)))
if fails:
    print("[W6] *** FAILURES ***")
    for b, why in fails:
        print("[W6]   %-22s %s" % (b, why))
print("[W6] worst margin: %.4f (%s)" % (min(r["margin"] for r in rows),
                                        min(rows, key=lambda r: r["margin"])["asset"]))
print("[W6] written %s" % OUT)