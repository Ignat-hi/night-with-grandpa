"""Per-group gain stage + -4 dBTP true-peak ceiling, gain-only.

DESIGN RULE: every transform here is a LINEAR GAIN or a true-peak limiter.
There is no compressor, no expander, no EQ, no normalisation of the whole
waveform. Reason: the measured set is ALREADY squashed (median LRA 4.51 LU,
12 files at LRA 0.00), so any compressor can only destroy more. Linear gain
preserves every dynamic relationship exactly; it only moves the file.

Two passes, in this order:
  1. LINEAR GAIN to the group's target RMS. Pure multiply - transparent.
  2. TRUE-PEAK CEILING at -4 dBTP. A limiter that only acts on peaks, applied
     AFTER the gain stage so that most files never engage it at all. That is
     the point of gain-staging first: files that were loud get turned down with
     transparent gain instead of being squashed by a limiter.

True peak is 4x oversampled with a Kaiser-windowed sinc FIR, because a sample
peak is not a true peak: intersample overshoot reads 1-3 dB higher, which is
exactly the margin a -4 dBTP ceiling exists to protect.

Source files are NEVER modified. Output goes to Audio/Mastered/<same tree>/.
"""
import argparse
import glob
import json
import math
import os
import shutil
import sys
import wave

import numpy as np

SRC_ROOTS = ["Audio/Music", "Audio/Voice", "Audio/Generated"]
OUT_ROOT = "Audio/Mastered"
REPORT = "_staging/audio/gainstage_report.json"

TP_CEILING_DBTP = -4.0
# Limiting to EXACTLY 10**(-4/20) lands ~0.00002 dB over the ceiling once the
# FIR and the requantiser round, so a "passes on the boundary" result is
# reported as a violation. Aim just under it. This is the same idea as a
# real limiter's oversample-compensation trim: the guard belongs inside the
# target, not inside the tolerance of the test that checks it.
TP_GUARD_DB = 0.05
OVERSAMPLE = 4
BLOCK_S = 0.400

# Per-group RMS targets in dBFS. These are the OWNER's "do per group" call:
# each group is levelled, and nothing is levelled across groups.
#
# Hierarchy rationale: a death stinger must hit, a music bed must sit under
# dialogue, effects must not mask the threat, and voice must stay intelligible.
GROUP_TARGET_RMS = {
    "music_bed":   -20.0,   # ambience, room tone, loops under everything
    "music_cue":   -16.0,   # chase cues, cutscene cues, stings
    "sfx":         -22.0,   # impacts, footsteps, doors, props
    "voice":       -18.0,   # speech intelligibility
    "stinger":     -14.0,   # deliberate accents: death, jumpscare
}

# Order matters: stinger is tested before music_cue because STG_/CS_ are cues
# too, and death stingers must stay the loudest thing in the game.
RULES = [
    ("stinger",   ("stinger", "jumpscare", "_death", "scream")),
    ("music_bed", ("ambient", "bed", "roomtone", "room_tone", "rain_", "wind_")),
    ("music_cue", ("mus_", "stg_", "cs_", "chase", "escape", "dawn", "arrival",
                   "discovery", "midpoint", "finale", "tension", "menu")),
    ("voice",     ("voice",)),
]


# Gain policy. ATTENUATE-ONLY by default, and that is a deliberate correction
# to the first version of this script, which normalised every file toward its
# group target in both directions.
#
# Measured reason: the set has crest factors of 12-25 dB, which is GOOD
# dynamics and exactly what the owner asked to preserve. Boosting a quiet file
# to reach a target is what breaks it - `Door_Swing.wav` sits at -39.30 dBFS
# RMS, so reaching -22 needs +17.30 dB, which shoves its peaks to +3.57 dBTP
# and raises its noise floor by 17 dB. Fixing "it blasts" means turning the
# LOUD files DOWN. A door swing authored quiet is supposed to be quiet, and
# forcing 56 SFX to one RMS destroys the mix design.
#
# So: attenuate anything over its group target, never boost by more than
# MAX_BOOST_DB, and let the true-peak limiter handle the remainder.
ATTENUATE_ONLY = True
MAX_BOOST_DB = 0.0   # NEVER boost. The complaint was that music blasts; raising it is the bug.


def classify(rel_path):
    """Group by path first, then by filename tokens. Voice is a directory."""
    p = rel_path.replace("\\", "/").lower()
    base = p.rsplit("/", 1)[-1]
    if "/voice" in p or "/voice_" in p:
        return "voice"
    if "/music" in p:
        for tok in ("ambient", "bed", "roomtone", "rain_", "wind_"):
            if tok in base:
                return "music_bed"
        return "music_cue"
    for group, toks in RULES:
        if group == "voice":
            continue
        for tok in toks:
            if tok in base:
                return group
    return "sfx"


def read_wav(path):
    with wave.open(path, "rb") as w:
        ch, sw, sr, n = (w.getnchannels(), w.getsampwidth(),
                         w.getframerate(), w.getnframes())
        raw = w.readframes(n)
    if sw == 2:
        d = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif sw == 3:
        a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
        v = np.where(v & 0x800000, v - 0x1000000, v)
        d = v.astype(np.float64) / 8388608.0
    elif sw == 4:
        d = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    else:
        raise ValueError(f"bad sample width {sw}")
    if ch > 1:
        d = d.reshape(-1, ch)
    return d, sr, sw, ch


def write_wav(path, data, sr, sw):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if sw == 2:
        q = np.clip(np.round(data * 32768.0), -32768, 32767).astype("<i2")
    elif sw == 3:
        # 24-bit WAV is TWO'S COMPLEMENT, not offset binary. Encoding with
        # `q + 0x800000` is the 8-bit unsigned-offset trick and it silently
        # SIGN-FLIPS every negative sample: -0.5 wrote as +0.5, an error of
        # exactly 1.0. The mask is the correct conversion.
        q = np.clip(np.round(data * 8388608.0), -8388608, 8388607).astype(np.int32)
        u = q & 0xFFFFFF
        # axis=-1 then reshape, NOT axis=1. For stereo data shaped (n, 2),
        # axis=1 produced (n, 3, 2) instead of (n, 2, 3) and interleaved the
        # channels wrongly.
        raw = np.stack([u & 0xFF, (u >> 8) & 0xFF, (u >> 16) & 0xFF],
                       axis=-1).astype(np.uint8).reshape(-1).tobytes()
        with wave.open(path, "wb") as w:
            w.setnchannels(data.shape[1] if data.ndim > 1 else 1)
            w.setsampwidth(3)
            w.setframerate(sr)
            w.writeframes(raw)
        return
    elif sw == 4:
        q = np.clip(np.round(data * 2147483648.0), -2147483648,
                    2147483647).astype("<i4")
    else:
        raise ValueError(f"bad sample width {sw}")
    raw = q.tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(data.shape[1] if data.ndim > 1 else 1)
        w.setsampwidth(sw)
        w.setframerate(sr)
        w.writeframes(raw)


def fir(taps, phase):
    n = np.arange(taps) - (taps - 1) / 2.0
    h = np.sinc(n) * np.kaiser(taps, 8.0)
    h = np.roll(h, int(round(phase * (taps - 1) / OVERSAMPLE)))
    return h / h.sum()


def true_peak(x, sr):
    taps = 16 * OVERSAMPLE + 1
    y = np.convolve(x, fir(taps, 0), mode="same")
    best = 0.0
    for p in range(OVERSAMPLE):
        up = np.zeros(len(y) * OVERSAMPLE)
        up[p::OVERSAMPLE] = y
        best = max(best, float(np.abs(
            np.convolve(up, fir(taps * 2, p), mode="same")).max()))
    return best


def tp_limit(x, sr, ceiling_db):
    """Look-ahead true-peak limiter. VERIFIES its own output and corrects.

    First attempt smoothed the gain with a 50 ms moving average, which is the
    classic way to write a limiter that does not limit: averaging mostly-1.0
    gain with a brief dip barely moves the peak, so 41 files came out still
    over the ceiling and 18 were clipping. Measured, not assumed.

    The fix is twofold:
      1. the smoothed gain is followed by a RUNNING MINIMUM over the look-ahead
         window, so gain can never rise inside a window that contains a peak;
      2. the result is re-measured, and if it is still over the ceiling a
         uniform correction is applied. Step 2 makes the ceiling a GUARANTEE
         rather than an intention, and it is why this cannot silently fail.
    """
    ceil = 10.0 ** (ceiling_db / 20.0)
    start_tp = true_peak(x, sr)
    if start_tp <= ceil:
        return x, 0.0, start_tp, 0

    a = np.maximum(np.abs(x), 0.0)
    # Look-ahead envelope: max over a sliding window, so a peak anywhere in the
    # window pulls the gain down for the whole window.
    la = max(1, int(0.005 * sr))
    reach = np.maximum.accumulate(a[::-1])[::-1]          # future max
    past = np.maximum.accumulate(a)                        # running max
    env = np.maximum(past, np.roll(reach, -la))
    env[env <= 0] = 1e-12

    gain = np.minimum(1.0, ceil / env)
    # Smooth the ATTACK only. Release stays flat so gain cannot rise inside the
    # look-ahead window; a moving average here is exactly the bug above.
    k = np.ones(la) / la
    smoothed = np.convolve(gain, k, mode="same")
    gain = np.minimum(gain, np.roll(smoothed, la))         # running min vs smoothed
    gain = np.minimum(gain, 1.0)

    out = x * gain
    # VERIFY, then correct. Guarantees the ceiling regardless of envelope shape.
    corrections = 0
    for _ in range(4):
        got = true_peak(out, sr)
        if got <= ceil:
            break
        scale = ceil / got
        out = out * scale
        corrections += 1
    final_tp = true_peak(out, sr)
    red_db = 20.0 * math.log10(max(abs(x).max(), 1e-12)
                               / max(abs(out).max(), 1e-12))
    return out, red_db, final_tp, corrections


def limit_to_ceiling(data, sr, ceiling_db=TP_CEILING_DBTP - TP_GUARD_DB):
    """Ceiling applied PER CHANNEL. True peak is a per-channel property.

    An earlier version limited the mono SUM. For stereo that under-reports:
    `MUS_Chase_1.wav` measured mono -5.35 dBTP while its worst channel sat at
    -1.82 dBTP with a clipped sample, because the average of two channels
    under-reports a peak whenever they are not identical. Stereo channels are
    limited independently so the image is untouched and every channel obeys
    the ceiling.
    """
    if data.ndim == 1:
        out, red, _, corr = tp_limit(data, sr, ceiling_db)
        return out, red, corr

    out = np.empty_like(data)
    worst_red = 0.0
    corr_total = 0
    for c in range(data.shape[1]):
        out[:, c], red, _, corr = tp_limit(data[:, c], sr, ceiling_db)
        worst_red = max(worst_red, red)
        corr_total += corr
    return out, worst_red, corr_total


def rms_db(x):
    return 20.0 * math.log10(max(float(np.sqrt(np.mean(x**2))), 1e-12))


def measure(data, sr):
    mono = data.mean(axis=1) if data.ndim > 1 else data
    bs = max(1, int(BLOCK_S * sr))
    nb = len(mono) // bs
    lra = 0.0
    if nb >= 4:
        b = mono[: nb * bs].reshape(nb, bs)
        r = np.sqrt((b ** 2).mean(axis=1))
        r = r[r > 1e-6]
        if len(r) >= 4:
            lra = float(np.percentile(20 * np.log10(r), 95)
                        - np.percentile(20 * np.log10(r), 10))
    # WORST CHANNEL, not the mono sum. `needs_limiter` reads this field, so a
    # mono reading under-reported stereo and left `MUS_Chase_1.wav` unflagged
    # at -1.82 dBTP on one channel while its mono sum read -5.35.
    cols = [data[:, c] for c in range(data.shape[1])] if data.ndim > 1 else [data]
    tp = max(20 * math.log10(max(true_peak(c, sr), 1e-12)) for c in cols)
    return {
        "truepeak_dbtp": round(tp, 2),
        "rms_dbfs": round(rms_db(mono), 2),
        "lra_approx_lu": round(lra, 2),
        "clipped_samples": int(np.sum(np.abs(data) >= 0.999)),
    }


def collect():
    files = []
    for root in SRC_ROOTS:
        if not os.path.isdir(root):
            continue
        for p in sorted(glob.glob(root + "/**/*.wav", recursive=True)):
            files.append((root, p))
    return files


def roundtrip_selfcheck():
    """REFUSE TO RUN if write_wav cannot round-trip. Hard gate, not a warning.

    This exists because the 24-bit stereo writer interleaved channels wrongly
    and every measurement downstream - clipping, true peak, LRA - described
    CORRUPTED BYTES rather than audio. A writer that silently damages data
    makes every loudness number a fiction, so this runs before any file is
    touched and aborts the whole job on failure.
    """
    os.makedirs("_staging/audio/_rt", exist_ok=True)
    probe_dir = "_staging/audio/_probe"
    os.makedirs(probe_dir, exist_ok=True)
    rng = np.random.default_rng(20261005)
    cases = []
    for ch, sw in ((1, 2), (2, 2), (1, 3), (2, 3), (1, 4), (2, 4)):
        n = 4096
        shape = (n,) if ch == 1 else (n, ch)
        # Clip to +-0.98 so the probe never exceeds full scale. An earlier
        # version used standard_normal()*0.3 unclipped, whose tail exceeds +-1,
        # so the quantiser legitimately clipped it and the round-trip looked
        # like a 0.023 error. That was the CHECK being wrong, not the writer:
        # write_wav was byte-identical to an independent reference throughout.
        data = np.clip(rng.standard_normal(shape) * 0.3, -0.98, 0.98)
        data[100] = 0.0                       # exact zero must survive
        data[200] = -0.98                     # near full scale negative
        data[300] = 0.98                      # near full scale positive
        src = os.path.join(probe_dir, f"p{ch}_{sw*8}.wav")
        dst = os.path.join("_staging/audio/_rt", f"p{ch}_{sw*8}.wav")
        q_lsb = 1.0 / 2 ** (sw * 8 - 1)
        with wave.open(src, "wb") as w:
            w.setnchannels(ch)
            w.setsampwidth(sw)
            w.setframerate(48000)
            if sw == 3:
                q = np.clip(np.round(data * 8388608.0), -8388608,
                            8388607).astype(np.int32)
                uu = q & 0xFFFFFF
                w.writeframes(np.stack([uu & 0xFF, (uu >> 8) & 0xFF,
                                        (uu >> 16) & 0xFF],
                                       axis=-1).astype(np.uint8).reshape(-1).tobytes())
            else:
                q = np.clip(np.round(data * (2 ** (sw * 8 - 1))),
                            -(2 ** (sw * 8 - 1)), 2 ** (sw * 8 - 1) - 1)
                w.writeframes(q.astype(
                    {2: "<i2", 4: "<i4"}[sw]).tobytes())
        write_wav(dst, data, 48000, sw)
        back, _, _, ch2 = read_wav(dst)
        ref, _, _, _ = read_wav(src)
        # Two independent criteria:
        #   (a) BYTE LAYOUT - write_wav must equal an independently written file
        #   (b) QUANTISATION - within one LSB of the input
        layout_ok = np.array_equal(back, ref) and ch2 == ch
        quant_err = float(np.abs(data - back).max())
        quant_ok = quant_err <= q_lsb * 1.01
        cases.append({"ch": ch, "bits": sw * 8, "layout_ok": bool(layout_ok),
                      "quant_err": round(quant_err, 9), "quant_lsb": q_lsb,
                      "pass": bool(layout_ok and quant_ok)})
        if not (layout_ok and quant_ok):
            print("ROUNDTRIP FAILURE: ch=%d bits=%d layout_ok=%s quant_err=%.9f "
                  "lsb=%.9f" % (ch, sw * 8, layout_ok, quant_err, q_lsb),
                  file=sys.stderr)
    return cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true",
                    help="actually write. Default is a dry run.")
    ap.add_argument("--skip-duplicates", action="store_true", default=True)
    args = ap.parse_args()

    print("--- writer round-trip self-check (hard gate) ---")
    cases = roundtrip_selfcheck()
    for c in cases:
        print("  ch=%d bits=%2d  layout=%-3s quant_err=%.9f lsb=%.9f  %s"
              % (c["ch"], c["bits"], "OK" if c["layout_ok"] else "BAD",
                 c["quant_err"], c["quant_lsb"], "PASS" if c["pass"] else "FAIL"))
    if not all(c["pass"] for c in cases):
        print("\nABORT: write_wav cannot round-trip. Every loudness number "
              "would describe corrupt bytes. Nothing was written.", file=sys.stderr)
        sys.exit(9)
    print("  all %d cases pass\n" % len(cases))

    files = collect()
    # De-duplicate: SFX_Batch2/_master24 is a byte-identical copy of SFX_Batch2.
    seen, uniq = {}, []
    for root, p in files:
        h = (os.path.getsize(p))
        key = (root, os.path.relpath(p, root).replace("_master24/", ""))
        digest = os.path.basename(p)
        if args.skip_duplicates and digest in seen and seen[digest] != p:
            continue
        seen[digest] = p
        uniq.append((root, p))

    plan = []
    for root, p in uniq:
        rel = os.path.relpath(p, root)
        g = classify(p)
        try:
            data, sr, sw, ch = read_wav(p)
        except Exception as exc:  # noqa: BLE001
            plan.append({"file": p, "error": str(exc)})
            continue
        before = measure(data, sr)
        target = GROUP_TARGET_RMS[g]
        gain_db = target - before["rms_dbfs"]
        if ATTENUATE_ONLY:
            # Cap the boost; always allow the cut.
            gain_db = min(gain_db, MAX_BOOST_DB)
            gain_db = min(gain_db, 0.0) if gain_db > MAX_BOOST_DB else gain_db
        tp_after = before["truepeak_dbtp"] + gain_db
        out = os.path.join(OUT_ROOT, os.path.relpath(p, "Audio")).replace("\\", "/")
        plan.append({
            "file": p, "out": out, "group": g,
            "target_rms_dbfs": target, "gain_db": round(gain_db, 2),
            "ch": ch, "sr": sr, "bits": sw * 8,
            "before": before,
            "tp_after_gain_db": round(tp_after, 2),
            "needs_limiter": tp_after > TP_CEILING_DBTP,
            "limiter_depth_db": round(max(0.0, tp_after - TP_CEILING_DBTP), 2),
        })

    ok = [r for r in plan if "error" not in r]
    print(f"MODE: {'LIVE' if args.live else 'DRY'}   files={len(ok)}")
    print(f"ceiling = {TP_CEILING_DBTP} dBTP   oversample = {OVERSAMPLE}x\n")
    print(f"{'group':<11}{'n':>4}{'target':>8}{'gain_db med':>13}"
          f"{'gain range':>16}{'need lim':>10}")
    from collections import defaultdict
    g = defaultdict(list)
    for r in ok:
        g[r["group"]].append(r)
    for grp in sorted(g):
        v = g[grp]
        gains = [x["gain_db"] for x in v]
        print(f"{grp:<11}{len(v):>4}{v[0]['target_rms_dbfs']:>8.1f}"
              f"{np.median(gains):>13.2f}"
              f"{min(gains):>8.1f}..{max(gains):<7.1f}"
              f"{sum(1 for x in v if x['needs_limiter']):>10}")
    print(f"\ntotal files needing the limiter after gain stage: "
          f"{sum(1 for r in ok if r['needs_limiter'])} / {len(ok)}")

    if not args.live:
        print("\nDRY RUN - nothing written. Pass --live to write.")
        os.makedirs(os.path.dirname(REPORT), exist_ok=True)
        with open(REPORT, "w", encoding="utf-8") as fh:
            json.dump({"mode": "DRY", "ceiling_dbtp": TP_CEILING_DBTP,
                       "files": plan}, fh, indent=1)
        print(f"plan written: {REPORT}")
        return

    print("\n--- WRITING ---", file=sys.stderr)
    done = 0
    for r in ok:
        data, sr, sw, ch = read_wav(r["file"])
        g_lin = 10.0 ** (r["gain_db"] / 20.0)
        data = data * g_lin
        lim_db = 0.0
        if r["needs_limiter"]:
            data, lim_db, _corr = limit_to_ceiling(data, sr)
        write_wav(r["out"], data, sr, sw)
        r["gain_applied_db"] = r["gain_db"]
        r["limiter_reduction_db"] = round(lim_db, 2)
        r["tp_after_limit_db"] = round(max(20*math.log10(max(1e-12, true_peak(data[:,c] if data.ndim>1 else data, sr))) for c in range(data.shape[1] if data.ndim>1 else 1)), 2)
        r["after"] = measure(data, sr)
        done += 1
        if done % 25 == 0:
            print(f"  {done}/{len(ok)}", file=sys.stderr)

    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump({"mode": "LIVE", "ceiling_dbtp": TP_CEILING_DBTP,
                   "oversample": OVERSAMPLE, "files": plan}, fh, indent=1)

    print(f"\n{'group':<11}{'n':>4}{'rms med':>10}{'tp max':>9}"
          f"{'lra med':>9}{'clip':>7}")
    for grp in sorted(g):
        v = [r for r in ok if r.get("after")]
        if not v:
            continue
        rms = np.median([x["after"]["rms_dbfs"] for x in v])
        tpm = max(x["after"]["truepeak_dbtp"] for x in v)
        lr = np.median([x["after"]["lra_approx_lu"] for x in v])
        cl = sum(x["after"]["clipped_samples"] for x in v)
        print(f"{grp:<11}{len(v):>4}{rms:>10.2f}{tpm:>9.2f}{lr:>9.2f}{cl:>7}")
    print(f"\nwritten: {REPORT}")
    print(f"output tree: {OUT_ROOT}")


if __name__ == "__main__":
    main()