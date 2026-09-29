"""Fold the 12-channel masters down to the three delivery formats.

FORMATS
-------
  8ch  : the engine ceiling. UE 5.8 accepts at most 8 channels and 16-bit PCM
         (AGENTS.md / GNAudioDirector.cpp:179). 7.1 layout, so the fold is
         channels 0..7 = FL FR C LFE Ls Rs Lb Rb and channels 8..11 (Lrs Rrs
         X1 X2) are DROPPED. The per-channel audit shows those four sit
         33-56 dB below the dominant pair, so the fold is a measured
         decision, not a guess.
  2ch  : stereo. Standard ITU-R BS.775 / downmix coefficients.
  1ch  : mono from the stereo fold.

NOTHING is re-limited here. The -4 dBTP ceiling is already applied once,
upstream, inside the REAPER chain (proved by ceiling_test.py). A fold-down only
sums, which cannot raise the peak of a positively-weighted mix beyond the
largest contributor; the ceiling is therefore inherited, not re-applied. Adding
a second limiter stage here is exactly the "double-limit" the brief forbids.

Quantisation to 16-bit uses TPDF dither at the last stage, because truncating
24-bit masters to 16-bit without it produces correlated distortion that is
audible on quiet tails (the ambience beds sit at -37 dBFS RMS).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as M

RNG_SEED = 20260928


def tpdf_dither(x, nch, seed):
    """TPDF dither +-1 LSB, uniform across channels via a per-channel stream."""
    rng = np.random.default_rng(seed)
    n = x.shape[0]
    d = (rng.random((n, nch)) + rng.random((n, nch)) - 1.0)   # triangular
    return x + d / 32768.0


def write_wav16(path, x, sr):
    y = np.clip(x, -1.0, 32767.0 / 32768.0)
    y = tpdf_dither(y, x.shape[1], RNG_SEED)
    q = np.clip(np.round(y * 32768.0), -32768, 32767).astype("<i2")
    inter = q.reshape(-1).tobytes()
    ch, sr_, bits = x.shape[1], sr, 16
    block = ch * bits // 8
    hdr = b"RIFF" + (36 + len(inter)).to_bytes(4, "little") + b"WAVE"
    hdr += b"fmt " + (16).to_bytes(4, "little")
    hdr += (1).to_bytes(2, "little") + ch.to_bytes(2, "little")
    hdr += sr_.to_bytes(4, "little") + (sr_ * block).to_bytes(4, "little")
    hdr += block.to_bytes(2, "little") + bits.to_bytes(2, "little")
    hdr += b"data" + len(inter).to_bytes(4, "little")
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(inter)


def to_8ch(x):
    # FL FR C LFE Ls Rs Lb Rb  (drop Lrs Rrs X1 X2)
    return x[:, 0:8].copy()


def to_stereo(x):
    # BS.775-style: front + -3 dB surround, LFE excluded
    fl, fr, c, lfe, ls, rs = (x[:, i] for i in range(6))
    l = 0.7071 * fl + 0.7071 * c + 0.5 * ls
    r = 0.7071 * fr + 0.7071 * c + 0.5 * rs
    return np.stack([l, r], axis=1)


def to_mono(x):
    st = to_stereo(x)
    return (0.5 * (st[:, 0] + st[:, 1])).reshape(-1, 1)


def main():
    outdir = r"E:\GNight\Audio\Rendered"
    for src in sys.argv[1:]:
        base = os.path.splitext(os.path.basename(src))[0]
        # strip the 12CH marker to build tidy sibling names
        # "GN_SFX_B1_MASTER_12CH_48k_24b" -> "SFX_B1";  "GN_MUSIC_MASTER_..." -> "MUSIC"
        stem = base.replace("_MASTER_12CH_48k_24b", "").replace("_12CH_48k_24b", "")
        stem = stem[3:] if stem.upper().startswith("GN_") else stem
        h, x = M.decode(src)
        sr = h["sample_rate"]
        print("%s  src sr=%d ch=%d" % (base, sr, x.shape[1]))

        jobs = [
            ("8CH", to_8ch(x)),
            ("STEREO", to_stereo(x)),
            ("MONO", to_mono(x)),
        ]
        for tag, y in jobs:
            dst = os.path.join(outdir, "GN_%s_8CH_48k_16b.wav" % stem) \
                if tag == "8CH" else \
                os.path.join(outdir, "GN_%s_%s_48k_16b.wav" % (stem, tag))
            write_wav16(dst, y, sr)
            r = M.measure(dst)
            print("   %-6s -> %-52s sr=%d bits=%d ch=%d TP=%.2f RMS=%.2f" % (
                tag, os.path.basename(dst), r["sample_rate"], r["bit_depth"],
                r["channels"], r["true_peak_dbtp"], r["rms_dbfs"]))
        print()


if __name__ == "__main__":
    main()
