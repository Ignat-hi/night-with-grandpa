#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
w19_footsteps_measure.py -- lane footsteps-regen (roadmap Q8).

Measure the six shipped Footstep_StandingWater WAVs, regenerate them from the
current .tools/audio/sfx2_gen.py into a scratch dir, and compare byte-for-byte
and sample-for-sample.  Iterative and rerunnable.

Usage (all paths absolute; never writes outside _staging/roadmap/):
    python w19_footsteps_measure.py            # measure + regen + compare
    python w19_footsteps_measure.py measure    # measure shipped trees only
    python w19_footsteps_measure.py regen      # render scratch copies only
    python w19_footsteps_measure.py compare    # compare scratch vs shipped
    python w19_footsteps_measure.py diff       # per-window forensic diff

Outputs:
    _staging/roadmap/w19_footsteps_scratch/          regenerated 16-bit + 24-bit
    _staging/roadmap/w19_footsteps_measure.json      every measurement, machine-readable
"""
import sys
sys.dont_write_bytecode = True          # must precede every import: no .pyc writes

import os
import json
import math
import wave
import hashlib
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"E:\GNight"
sys.path.insert(0, os.path.join(ROOT, "_staging", "audio"))
sys.path.insert(0, os.path.join(ROOT, ".tools", "audio"))

import numpy as np
import gen_audio as G                    # project's own true-peak instrument

SR = 48000
NAMES = ["Footstep_StandingWater_%02d" % i for i in range(1, 7)]
B2 = os.path.join(ROOT, "Audio", "Generated", "SFX_Batch2")
TREES = {
    "generated": B2,
    "mastered_dcfix": os.path.join(ROOT, "Audio", "Mastered_dcfix", "Generated", "SFX_Batch2"),
    "mastered": os.path.join(ROOT, "Audio", "Mastered", "Generated", "SFX_Batch2"),
    "mastered_714": os.path.join(ROOT, "Audio", "Mastered_714", "Generated", "SFX_Batch2"),
}
SCRATCH = os.path.join(HERE, "w19_footsteps_scratch")
SCRATCH_MASTER24 = os.path.join(SCRATCH, "_master24")
OUT_JSON = os.path.join(HERE, "w19_footsteps_measure.json")


# ----------------------------------------------------------------------------- io
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_wav(path):
    """Return (float64 mono [-1,1], int64 pcm, header dict) for 16- or 24-bit PCM."""
    with wave.open(path, "rb") as w:
        ch, sw, fr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        pcm = np.frombuffer(raw, dtype="<i2").astype(np.int64)
        scale = 32767.0
    elif sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        v = np.where(v & 0x800000, v - 0x1000000, v)
        pcm = v.astype(np.int64)
        scale = 8388607.0
    else:
        raise ValueError("unsupported sampwidth %d in %s" % (sw, path))
    if ch != 1:
        pcm = pcm.reshape(-1, ch)[:, 0]
    return pcm.astype(np.float64) / scale, pcm, dict(ch=ch, sw=sw, fr=fr, n=n)


def measure(path):
    x, pcm, hdr = read_wav(path)
    peak = 20.0 * math.log10(max(float(np.max(np.abs(x))), 1e-12))
    rms = 20.0 * math.log10(max(float(np.sqrt(np.mean(x ** 2))), 1e-12))
    dbtp = float(G.true_peak_dbtp(x))
    full = 32767 if hdr["sw"] == 2 else 8388607
    clips = int(np.count_nonzero(np.abs(pcm) >= full))
    return dict(
        path=path, sha256=sha256_file(path), bytes=os.path.getsize(path),
        sr=hdr["fr"], channels=hdr["ch"], bit_depth=hdr["sw"] * 8,
        frames=hdr["n"], dur=hdr["n"] / float(hdr["fr"]),
        peak_dbfs=round(peak, 4), rms_dbfs=round(rms, 4),
        true_peak_dbtp=round(dbtp, 4), clipped=clips,
        first_lsb=int(pcm[0]), last_lsb=int(pcm[-1]),
        min_lsb=int(np.min(pcm)), max_lsb=int(np.max(pcm)),
    )


# ----------------------------------------------------------------------------- measure
def cmd_measure():
    rows = {}
    print("=== shipped Footstep_StandingWater measurements ===")
    print("%-26s %-15s %7s %5s %5s %7s %8s %9s %8s %7s"
          % ("name", "tree", "dur_s", "sr", "bits", "peak", "rms", "truepk", "clips", "bytes"))
    for name in NAMES:
        rows[name] = {}
        for tree, root in TREES.items():
            path = os.path.join(root, name + ".wav")
            if not os.path.exists(path):
                continue
            m = measure(path)
            rows[name][tree] = m
            print("%-26s %-15s %7.3f %5d %5d %7.2f %8.2f %9.2f %8d %7d"
                  % (name, tree, m["dur"], m["sr"], m["bit_depth"], m["peak_dbfs"],
                     m["rms_dbfs"], m["true_peak_dbtp"], m["clipped"], m["bytes"]))
        m24 = os.path.join(B2, "_master24", name + ".wav")
        if os.path.exists(m24):
            m = measure(m24)
            rows[name]["source24"] = m
            print("%-26s %-15s %7.3f %5d %5d %7.2f %8.2f %9.2f %8d %7d"
                  % (name, "source24", m["dur"], m["sr"], m["bit_depth"], m["peak_dbfs"],
                     m["rms_dbfs"], m["true_peak_dbtp"], m["clipped"], m["bytes"]))
    return rows


# ----------------------------------------------------------------------------- regen
def cmd_regen():
    os.makedirs(SCRATCH, exist_ok=True)
    os.makedirs(SCRATCH_MASTER24, exist_ok=True)
    import sfx2_gen as S
    # Redirect the generator's two delivery roots.  Nothing under Audio/ is touched.
    S.OUT = SCRATCH
    S.MASTER24 = SCRATCH_MASTER24
    S.RECORDS = []
    print("=== regenerating with current sfx2_gen.py (scratch) ===")
    print("sfx2_gen.py sha256 = %s" % sha256_file(os.path.join(ROOT, ".tools", "audio", "sfx2_gen.py")))
    print("gen_audio.py sha256 = %s" % sha256_file(os.path.join(ROOT, "_staging", "audio", "gen_audio.py")))
    print("OUT     = %s" % S.OUT)
    print("MASTER24= %s" % S.MASTER24)
    for i, name in enumerate(NAMES, 1):
        y = S.footstep_standing_water(i)
        S.save(name, y, "footstep", False, -9.0,
               "w19 regen probe (lane footsteps-regen)")
    print("regenerated %d files" % len(S.RECORDS))
    return [dict(r) for r in S.RECORDS]


# ----------------------------------------------------------------------------- compare
def _corr(a, b):
    a = a - a.mean()
    b = b - b.mean()
    den = float(np.sqrt(np.sum(a * a) * np.sum(b * b)))
    if den < 1e-20:
        return 1.0 if np.allclose(a, b) else 0.0
    return float(np.sum(a * b) / den)


def compare_pair(path_disk, path_repro, win_s=0.010):
    xd, pd, hd = read_wav(path_disk)
    xr, pr, hr = read_wav(path_repro)
    n = min(len(xd), len(xr))
    d = xr[:n] - xd[:n]
    lsb = 32767.0 * d
    same = (hd["n"] == hr["n"]) and (len(pd) == len(pr)) and np.array_equal(pd, pr)
    win = int(round(win_s * SR))
    windows = []
    for s in range(0, n - win + 1, win):
        a = xd[s:s + win]
        b = xr[s:s + win]
        c = _corr(a, b) if float(np.max(np.abs(b))) > 1e-9 or float(np.max(np.abs(a))) > 1e-9 else 1.0
        ra = math.sqrt(max(float(np.mean(a * a)), 1e-24))
        rb = math.sqrt(max(float(np.mean(b * b)), 1e-24))
        windows.append(dict(
            t0=round(s / float(SR), 4),
            corr=round(c, 5),
            rms_disk_db=round(20 * math.log10(ra), 2),
            rms_repro_db=round(20 * math.log10(rb), 2),
            gain_db=round(20 * math.log10(rb / ra), 2),
        ))
    bad = [w for w in windows if w["corr"] < 0.999]
    return dict(
        name=os.path.basename(path_disk)[:-4],
        frames_disk=hd["n"], frames_repro=hr["n"],
        byte_identical=open(path_disk, "rb").read() == open(path_repro, "rb").read(),
        pcm_identical=same,
        max_abs_diff_lsb=round(float(np.max(np.abs(lsb))), 3),
        rms_diff_lsb=round(float(np.sqrt(np.mean(lsb ** 2))), 3),
        samples_diff=int(np.count_nonzero(pd[:n] != pr[:n])),
        windows=len(windows), windows_corr_below_999=len(bad),
        first_bad_windows=bad[:12],
        third_bad_windows=bad[len(bad) // 3: len(bad) // 3 + 6] if bad else [],
    )


def cmd_compare():
    rows = {}
    print("=== disk vs scratch reproduction ===")
    print("%-26s %-5s %10s %12s %12s %8s %8s"
          % ("name", "same", "maxdiffLSB", "rmsdiffLSB", "samplesdiff", "frames", "bytes"))
    for name in NAMES:
        disk = os.path.join(B2, name + ".wav")
        repro = os.path.join(SCRATCH, name + ".wav")
        if not os.path.exists(repro):
            print("%-26s MISSING scratch render" % name)
            continue
        r = compare_pair(disk, repro)
        rows[name] = r
        print("%-26s %-5s %10.1f %12.1f %12d %8d %8d"
              % (name, "YES" if r["byte_identical"] else "no",
                 r["max_abs_diff_lsb"], r["rms_diff_lsb"], r["samples_diff"],
                 r["frames_disk"], os.path.getsize(repro)))
    return rows


def _envelope(x, win_s=0.005):
    win = int(round(win_s * SR))
    out = []
    for s in range(0, len(x) - win + 1, win):
        out.append(20 * math.log10(max(float(np.sqrt(np.mean(x[s:s + win] ** 2))), 1e-12)))
    return np.array(out)


def cmd_diff():
    """Human-readable per-50 ms forensic table of the disk and the current render."""
    print("=== 50 ms forensic envelope (dBFS), disk | repro | delta, and correlation ===")
    win_s = 0.050
    for name in NAMES:
        disk = os.path.join(B2, name + ".wav")
        repro = os.path.join(SCRATCH, name + ".wav")
        xd, pd, hd = read_wav(disk)
        xr, pr, hr = read_wav(repro)
        n = min(len(xd), len(xr))
        win = int(round(win_s * SR))
        print("\n-- %s  frames=%d  bytes=%d" % (name, hd["n"], os.path.getsize(disk)))
        print("   t0     disk    repro     gain    corr   maxdiffLSB")
        for s in range(0, n - win + 1, win):
            a, b = xd[s:s + win], xr[s:s + win]
            ra = math.sqrt(max(float(np.mean(a * a)), 1e-24))
            rb = math.sqrt(max(float(np.mean(b * b)), 1e-24))
            c = _corr(a, b)
            print("  %5.2f  %6.1f  %6.1f  %+7.1f  %8.4f  %10.1f"
                  % (s / float(SR), 20 * math.log10(ra), 20 * math.log10(rb),
                     20 * math.log10(rb / ra), c,
                     float(np.max(np.abs(32767.0 * (b - a))))))


# ----------------------------------------------------------------------------- legacy
def cmd_legacy():
    """Regenerate the six files with the DELIVERED recipe through the real save() chain,
    into a scratch dir, and compare sha256 with the shipped files.

    After the w19 source fix this uses the generator's own `delivered_recipe=True`
    argument -- no monkeypatching -- so the comparison verifies the shipped source, not
    a test harness reimplementation."""
    import sfx2_gen as S
    out = os.path.join(SCRATCH, "legacy")
    m24 = os.path.join(out, "_master24")
    os.makedirs(m24, exist_ok=True)
    S.OUT, S.MASTER24, S.RECORDS = out, m24, []
    print("=== delivered-recipe regeneration through save() (real API) ===")
    for i, name in enumerate(NAMES, 1):
        S.save(name, S.footstep_standing_water(i, delivered_recipe=True), "footstep",
               False, -9.0, "w19 delivered-recipe reproduction probe")
    rows = {}
    print("%-26s %-10s %-8s %-10s %-8s" % ("name", "16bit", "sha16", "24bit", "sha24"))
    for name in NAMES:
        p16d = os.path.join(B2, name + ".wav")
        p16r = os.path.join(out, name + ".wav")
        p24d = os.path.join(B2, "_master24", name + ".wav")
        p24r = os.path.join(m24, name + ".wav")
        ok16 = open(p16d, "rb").read() == open(p16r, "rb").read()
        ok24 = open(p24d, "rb").read() == open(p24r, "rb").read()
        rows[name] = dict(
            sha16_disk=sha256_file(p16d), sha16_repro=sha256_file(p16r),
            sha24_disk=sha256_file(p24d), sha24_repro=sha256_file(p24r),
            byte_identical_16=ok16, byte_identical_24=ok24)
        print("%-26s %-10s %-8s %-10s %-8s"
              % (name, "EXACT" if ok16 else "DIFF", rows[name]["sha16_repro"][:8],
                 "EXACT" if ok24 else "DIFF", rows[name]["sha24_repro"][:8]))
    return rows


def cmd_corrected():
    """Prove `delivered_recipe=False` still renders the pre-fix (corrected) recipe.

    Reference: the render made BEFORE the w19 source fix, archived in
    `w19_footsteps_scratch/_pre_fix_current/_master24` (sha256 of its 16-bit file 01
    was f6281a90... at archive time, matching the pre-fix reproduce.json entry)."""
    import sfx2_gen as S
    ref_dir = os.path.join(SCRATCH, "_pre_fix_current", "_master24")
    print("=== corrected path (delivered_recipe=False) vs pre-fix current render ===")
    print("%-26s %8s %8s %12s %8s"
          % ("name", "exact", "samples", "maxdiffLSB24", "corr"))
    rows = []
    for i, name in enumerate(NAMES, 1):
        y = np.asarray(S.footstep_standing_water(i, delivered_recipe=False), dtype=np.float64)
        y = G.normalize_peak(y, -9.0)
        y = G.fade_edges(y, 0.3)
        y = S.tp_ceiling_trim(y)
        _, ref, _ = read_wav(os.path.join(ref_dir, name + ".wav"))
        q = np.round(y * 8388607.0).astype(np.int64)
        n = min(len(q), len(ref))
        d = q[:n] - ref[:n]
        r = dict(name=name, exact=int(np.count_nonzero(d == 0)), samples=n,
                 max_abs_lsb24=int(np.max(np.abs(d))) if n else -1,
                 corr=round(_corr(y[:n], ref[:n].astype(np.float64)), 6))
        rows.append(r)
        print("%-26s %8d %8d %12d %8.6f"
              % (r["name"], r["exact"], r["samples"], r["max_abs_lsb24"], r["corr"]))
    return rows


# ----------------------------------------------------------------------------- probe
def _render_variant(zero_plosh=False, zero_squelch=False):
    """Render the six files with optional zeroing of the plosh / squelch layers.

    The wrapper CALLS the original helper (so the RNG stream consumes exactly the same
    draws) and multiplies by 0.0 -- which is the observable behaviour of the documented
    `peak_gain=0.0` bug, without changing the draw sequence."""
    import sfx2_gen as S
    op, oq = S.plosh, S.squelch
    if zero_plosh:
        S.plosh = lambda *a, **k: 0.0 * op(*a, **k)
    if zero_squelch:
        S.squelch = lambda *a, **k: 0.0 * oq(*a, **k)
    try:
        out = []
        for i, name in enumerate(NAMES, 1):
            y = np.asarray(S.footstep_standing_water(i), dtype=np.float64)
            y = G.normalize_peak(y, -9.0)
            y = G.fade_edges(y, 0.3)
            y = S.tp_ceiling_trim(y)
            out.append((name, y))
        return out
    finally:
        S.plosh, S.squelch = op, oq


def _master24_pcm(name):
    path = os.path.join(B2, "_master24", name + ".wav")
    _, pcm, _ = read_wav(path)
    return pcm


def _compare_to_master24(name, y):
    ref = _master24_pcm(name)
    q = np.round(y * 8388607.0).astype(np.int64)
    n = min(len(q), len(ref))
    d = q[:n] - ref[:n]
    c = _corr(y[:n], ref[:n].astype(np.float64))
    return dict(
        name=name,
        frames_ref=len(ref), frames_var=len(y),
        exact=int(np.count_nonzero(d == 0)), samples=n,
        max_abs_lsb24=int(np.max(np.abs(d))) if n else -1,
        rms_lsb24=round(float(np.sqrt(np.mean(d.astype(np.float64) ** 2))), 2),
        corr=round(c, 6),
    )


def cmd_probe():
    variants = [
        ("current", dict()),
        ("zero_plosh+squelch", dict(zero_plosh=True, zero_squelch=True)),
        ("zero_plosh_only", dict(zero_plosh=True)),
        ("zero_squelch_only", dict(zero_squelch=True)),
    ]
    rows = {}
    for label, kw in variants:
        rendered = _render_variant(**kw)
        rows[label] = [_compare_to_master24(name, y) for name, y in rendered]
        print("\n=== variant: %s ===" % label)
        print("%-26s %8s %8s %12s %10s %8s"
              % ("name", "frames", "exact", "maxdiffLSB24", "rmsLSB24", "corr"))
        for r in rows[label]:
            print("%-26s %8d %8d %12d %10.2f %8.6f"
                  % (r["name"], r["frames_ref"], r["exact"], r["max_abs_lsb24"],
                     r["rms_lsb24"], r["corr"]))
    return rows


# ----------------------------------------------------------------------------- main
def main(argv):
    mode = argv[1] if len(argv) > 1 else "all"
    result = {}
    if mode in ("measure", "all"):
        result["measured"] = cmd_measure()
    if mode in ("regen", "all"):
        result["regen"] = cmd_regen()
    if mode in ("compare", "all"):
        result["compare"] = cmd_compare()
    if mode == "diff":
        cmd_diff()
        return 0
    if mode == "probe":
        result["probe"] = cmd_probe()
    if mode == "legacy":
        result["legacy"] = cmd_legacy()
    if mode == "corrected":
        result["corrected"] = cmd_corrected()
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    print("\njson -> %s" % OUT_JSON)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
