#!/usr/bin/env python
"""deliver_engine.py -- make the 12 ACE-Step music masters usable as UE 5.8 assets.

Scope (deliberately narrow):
  1. 24-bit / 48 kHz  ->  16-bit / 48 kHz  (the contract in Config/DefaultEngine.ini:616)
  2. true-peak-limited gain so nothing exceeds -4.5 dBTP (ceiling is -4.0, 0.5 dB margin)
  3. byte-identical loop seams preserved for the 4 loopable cues
  4. an OGG Vorbis reference tier

Masters are NEVER modified. Everything is written to new paths.

The measurement code is lifted from the project's own validated tools so the numbers
are comparable with Audio/Generated/MANIFEST.md:
  * 24-bit sign-extended decode  <- _staging/audio/measure_audio.py:65-71
  * true peak, exact bandlimited  <- _staging/audio/measure_audio.py:85-107
    (measure_audio.py documents that zero-padding before the rfft over-reports by
     ~0.43 dB, so that bug from gen_audio.py:67-93 is NOT reproduced here)
Validation runs before any file is written and aborts the run on failure.

Python: E:/GNight/.tools/mp-venv/Scripts/python.exe (numpy only, stdlib wave).
"""

import json
import math
import os
import struct
import subprocess
import sys
import wave
import zlib

import numpy as np

ROOT = r"E:\GNight\Audio\Music"
SRC = ROOT                      # 24-bit masters live here, untouched
OUT_PCM16 = os.path.join(ROOT, "PCM16")
OUT_OGG = os.path.join(ROOT, "LOSSY_TIER_OGG")
EVIDENCE = os.path.join(ROOT, "_build")

TARGET_SR = 48000
CEILING_DBTP = -4.0             # Config/DefaultEngine.ini contract
SAFETY_DB = 0.5
DELIVER_DBTP = CEILING_DBTP - SAFETY_DB     # -4.5

TP_OS_MAIN = 16                 # primary oversampling factor
TP_OS_SET = (4, 8, 16, 32, 64)  # convergence check
TP_CHUNK = 1 << 19              # 524288 samples per FFT block
TP_MARGIN = 512 * TP_OS_MAIN    # 8192 samples (171 ms) discarded per block edge

FFMPEG = r"C:\Program Files\Topaz Labs LLC\Topaz Video AI\ffmpeg.exe"

# loopable = safe to play back-to-back; same set as postprocess.py:25-30
LOOPABLE = {
    "MUS_Menu_Title",
    "MUS_Ambient_Park",
    "MUS_Ambient_Factory",
    "CS_FINALE_Escape_Dawn",
}

# fixed seed base so a re-run is bit-reproducible (project convention, gen_score.py)
DITHER_SEED_BASE = 19790100


# ------------------------------------------------------------------ db helpers
def db(x):
    a = abs(float(x))
    return -999.0 if a <= 0.0 else 20.0 * math.log10(a)


# ------------------------------------------------------------------ RIFF I/O
def read_wav(path):
    """Return (float64 [frames, ch], rate, bits, nch).

    24-bit decode sign-extends via int8 on the top byte (measure_audio.py:65-71).
    The previous agent's verifier zero-extended bit 23 and reported impossible
    +6.02 dBFS peaks; T-A in selfcheck() below exists to make that impossible here.
    """
    with open(path, "rb") as f:
        blob = f.read()
    if blob[0:4] != b"RIFF" or blob[8:12] != b"WAVE":
        raise ValueError("not RIFF/WAVE: %s" % path)

    pos, fmt, pcm = 12, None, None
    while pos + 8 <= len(blob):
        cid = blob[pos:pos + 4]
        csize = struct.unpack_from("<I", blob, pos + 4)[0]
        body = pos + 8
        if cid == b"fmt ":
            tag, nch, sr, _br, align, bits = struct.unpack_from("<HHIIHH", blob, body)
            fmt = (tag, nch, sr, align, bits)
        elif cid == b"data":
            pcm = blob[body:body + csize]
        pos = body + csize + (csize & 1)
    if fmt is None or pcm is None:
        raise ValueError("missing fmt/data: %s" % path)

    tag, nch, sr, align, bits = fmt
    if bits == 16:
        x = np.frombuffer(pcm, dtype="<i2").astype(np.float64) / 32768.0
    elif bits == 24:
        raw = np.frombuffer(pcm, dtype=np.uint8).reshape(-1, 3)
        v = (raw[:, 0].astype(np.int32)
             | (raw[:, 1].astype(np.int32) << 8)
             | (raw[:, 2].astype(np.int8).astype(np.int32) << 16))
        x = v.astype(np.float64) / 8388608.0
    else:
        raise ValueError("unsupported bit depth %d in %s" % (bits, path))

    usable = (len(x) // nch) * nch
    return x[:usable].reshape(-1, nch), sr, bits, nch


def write_wav16(path, x, sr=TARGET_SR):
    """Write 16-bit PCM. `x` is float in [-1, 1]; 32768 is the positive scale so that
    -1.0 maps to -32768 exactly and only +1.0 clips."""
    v = np.clip(np.round(np.asarray(x, dtype=np.float64) * 32768.0), -32768, 32767)
    v = v.astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(v.tobytes())
    return v


# ------------------------------------------------------------------ true peak
def _ideal_upsample(x, L):
    """Exact bandlimited Lx interpolation (measure_audio.py:85-102)."""
    n = x.size
    X = np.fft.rfft(x).astype(np.complex128)
    if n % 2 == 0:
        X[0] = X[0].real
        X[-1] = X[-1].real
    up = np.zeros((L * n) // 2 + 1, dtype=complex)
    up[: n // 2 + 1] = X
    return np.fft.irfft(up * L, n=L * n)


def true_peak_1d(x, L=TP_OS_MAIN):
    """Peak of the Lx oversampled signal. Edges are ALWAYS excluded.

    The replicated-spectrum interpolant reconstructs a *circular* signal, so a
    discontinuity at a block edge Gibbs-rings and over-reports the peak.  Measured:
    a 997 Hz tone over 12000 samples holds 249.25 cycles, so its periodic extension
    has a 0.25-cycle step at the wrap and the transform reads +1.06 dB ABOVE the
    tone's own amplitude.  (997 is prime and gcd(997,48000)=1, so 997 Hz cannot be
    made periodic in any usable window -- EBU Tech 3341 test 1a is an analogue/DAC
    measurement, not a DFT reconstruction.  See selfcheck() T-B.)

    Ring amplitude decays as 1/distance, so discarding TP_MARGIN samples at every
    edge bounds the error at ~1/8192 of the step.  Excluding edges unconditionally
    -- not just when chunking -- is what makes the result path-independent; T-C
    checks that the chunked and single-block answers agree exactly.
    """
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    if n == 0:
        return 0.0

    def window(seg, s_at_edge, e_at_edge):
        y = _ideal_upsample(seg, L)
        lo = (m if s_at_edge else 0) * L
        hi = y.size - ((m if e_at_edge else 0) * L)
        return float(np.max(np.abs(y[lo:hi]))) if hi > lo else float(np.max(np.abs(y)))

    # a short signal must not be eaten by its own margin
    m = min(TP_MARGIN, n // 8)
    if n <= 4 * TP_MARGIN:                       # single block
        return window(x, True, True)

    best = 0.0
    for s in range(0, n, TP_CHUNK):
        e = min(s + TP_CHUNK + TP_MARGIN, n)
        if e - s <= 2 * TP_MARGIN:
            continue
        best = max(best, window(x[s:e], s > 0, e < n))
    return best


def true_peak_db(x2d, L=TP_OS_MAIN):
    return db(max(true_peak_1d(x2d[:, c], L) for c in range(x2d.shape[1])))


# ------------------------------------------------------------------ seam
def seam_metrics(x2d):
    """First-vs-last frame difference, same frame on both sides (not L vs R)."""
    d = np.abs(x2d[0, :] - x2d[-1, :])
    return dict(
        first_frame=[round(float(v), 10) for v in x2d[0, :]],
        last_frame=[round(float(v), 10) for v in x2d[-1, :]],
        max_abs_diff=float(d.max()),
        max_abs_diff_db=db(float(d.max())),
    )


# ------------------------------------------------------------------ selfcheck
def selfcheck():
    """Known-value validation. Aborts the run on any failure."""
    global TP_CHUNK, TP_MARGIN
    lines = []
    ok = True

    def rec(cond, label, detail):
        nonlocal ok
        ok = ok and bool(cond)
        lines.append("  [%s] %-46s %s" % ("PASS" if cond else "FAIL", label, detail))

    # T-A  24-bit sign extension. Values chosen to break a zero-extending decoder:
    #      0x800000 is full-scale negative, 0xFFFFFF is -1 LSB, 0x7FFFFF is +max.
    probe = [0x000000, 0x7FFFFF, 0x800000, 0xFFFFFF, 0x400000, 0xC00000, 0x000001]
    expect = [0.0, 8388607 / 8388608.0, -1.0, -1 / 8388608.0, 0.5, -0.5, 1 / 8388608.0]
    pcm = bytearray()
    for v in probe:
        v &= 0xFFFFFF
        pcm += bytes((v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF))
    tmp = os.path.join(EVIDENCE, "_probe24.wav")
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(3)
        w.setframerate(TARGET_SR)
        w.writeframes(bytes(pcm))
    got, _, bits, _ = read_wav(tmp)
    err = float(np.max(np.abs(got[:, 0] - np.array(expect))))
    rec(err == 0.0, "T-A 24-bit sign extension exact",
        "7 probes incl 0x800000/0xFFFFFF, max err %.3g" % err)
    pk = db(float(np.max(np.abs(got))))
    rec(abs(pk) < 1e-9, "T-A probe reads 0.000 dBFS not +6.02",
        "peak %.9f dBFS" % pk)
    os.remove(tmp)

    # T-B  true peak against analytic values. Every case below sits in a window
    #      holding a WHOLE number of cycles, so the periodic extension is continuous
    #      and the only expected error is the interpolator's.
    sr, n = TARGET_SR, TARGET_SR // 4
    t = np.arange(n) / sr
    cases = [
        ("8 kHz @ -2.25 dBFS (peak between samples)", 1.25, -2.25,
         10 ** (-2.25 / 20.0) * np.sin(2 * np.pi * 8000 * t)),
        ("200 Hz @ -1.00 dBFS (nothing between)", 0.00, -1.00,
         10 ** (-1.00 / 20.0) * np.sin(2 * np.pi * 200 * t)),
        ("3 kHz @ -6.00 dBFS, 90 deg phase", 0.00, -6.00,
         10 ** (-6.00 / 20.0) * np.sin(2 * np.pi * 3000 * t + np.pi / 2)),
    ]
    for label, egap, etp, sig in cases:
        sp = float(np.max(np.abs(sig)))
        tp = true_peak_1d(sig, 16)
        gap, tpd = db(tp) - db(sp), db(tp)
        rec(abs(gap - egap) < 0.02 and abs(tpd - etp) < 0.02, "T-B " + label,
            "sample %.3f  true %.3f dBTP  gap %+.3f (want %+.2f / %.2f)"
            % (db(sp), tpd, gap, egap, etp))

    # T-B2 crest-offset sweep. Period 48 samples, 4224-sample window = 88 whole
    # periods, crest displaced d samples off the sample grid. Analytic true peak is
    # the amplitude A at every d; this is the test that would fail if the tool
    # measured sample peaks, since the gap ranges 0 -> 37 dB across d.
    A = 10 ** (-6.0 / 20.0)
    P, NW = 48, 4224
    for d in (0.0, 0.1, 0.25, 0.4, 0.5):
        sig = A * np.sin(2 * np.pi * (np.arange(NW) - d) / P)
        sp = float(np.max(np.abs(sig)))
        tp = true_peak_1d(sig, 16)
        rec(abs(db(tp) - (-6.0)) < 0.02, "T-B2 crest offset %.2f sample" % d,
            "sample %.3f dBFS (gap %+.2f dB)  true %.3f dBTP  (want -6.000)"
            % (db(sp), db(tp) - db(sp), db(tp)))

    # T-B3 a real tone the DFT cannot make periodic: documents the expected
    #      over-report instead of pretending it away.
    n997 = TARGET_SR // 4
    s997 = 10 ** (-6.0 / 20.0) * np.sin(2 * np.pi * 997 * np.arange(n997) / TARGET_SR)
    cyc = n997 * 997 / float(TARGET_SR)
    t997 = true_peak_1d(s997, 16)
    rec(t997 > db(float(np.max(np.abs(s997)))),
        "T-B3 997 Hz over %.0f cycles (non-periodic)" % cyc,
        "reads %.3f dBTP, %.2f dB above its %.3f dBFS amplitude -- ring, not signal"
        % (db(t997), db(t997) + 6.0, db(float(np.max(np.abs(s997))))))

    # T-C  the chunked path must equal a single whole-file transform. Forces a
    #      small chunk so the loop actually runs more than one iteration.
    x, sr, bits, nch = read_wav(os.path.join(SRC, "STG_Jumpscare.wav"))
    whole = {c: float(np.max(np.abs(_ideal_upsample(
        x[TP_MARGIN:-TP_MARGIN, c], 16)))) for c in range(nch)}
    saved = (TP_CHUNK, TP_MARGIN)
    TP_CHUNK, TP_MARGIN = 1 << 15, 4096
    for c in range(nch):
        chunked = true_peak_1d(x[:, c], 16)
        rec(abs(db(chunked) - db(whole[c])) < 0.001,
            "T-C chunked==single-block, ch%d" % (c + 1),
            "single %.4f  chunked(%d-blk) %.4f dBTP  delta %.5f dB"
            % (db(whole[c]), (x.shape[0] // (1 << 15)) + 1,
               db(chunked), db(chunked) - db(whole[c])))
    TP_CHUNK, TP_MARGIN = saved

    # T-D  oversampling convergence. A biased interpolator would keep rising with L.
    x, _, _, _ = read_wav(os.path.join(SRC, "MUS_Chase_1.wav"))
    seg = x[: TARGET_SR * 3, 0]
    dbs = {L: db(true_peak_1d(seg, L)) for L in TP_OS_SET}
    spread = max(dbs.values()) - min(dbs.values())
    rec(spread < 0.05, "T-D 4x..64x converge (3 s, real music)",
        " ".join("%dx %.3f" % (L, dbs[L]) for L in TP_OS_SET) + "  spread %.4f dB" % spread)

    # T-E  gain arithmetic: applying g must move the reported peak by exactly g.
    g = -5.123
    a = true_peak_db(x, 16)
    b = true_peak_db(x * (10.0 ** (g / 20.0)), 16)
    rec(abs((b - a) - g) < 0.002, "T-E gain applied exactly",
        "before %.4f  after %.4f  delta %.4f dB (applied %.3f)" % (a, b, b - a, g))

    # T-F  16-bit round trip is transparent
    t16 = write_wav16(os.path.join(EVIDENCE, "_rt.wav"), x, TARGET_SR)
    back, _, b2, _ = read_wav(os.path.join(EVIDENCE, "_rt.wav"))
    rec(b2 == 16 and back.shape == x.shape, "T-F 16-bit write/read shape",
        "bits=%d shape=%s" % (b2, back.shape))
    os.remove(os.path.join(EVIDENCE, "_rt.wav"))

    lines.append("  [selfcheck] %s" % ("ALL PASS" if ok else "FAILED -- ABORT"))
    return ok, lines


# ------------------------------------------------------------------ processing
def tpdf_dither(shape, seed, lsb=1.0 / 32768.0):
    """Triangular-PDF dither from two independent uniform streams, +/-1 LSB peak."""
    r = np.random.default_rng(seed)
    a = r.random(shape) - 0.5
    b = r.random(shape) - 0.5
    return (a + b) * lsb


def seed_for(stem):
    """Stable across processes. Python's hash() is salted by PYTHONHASHSEED, so
    using it here would give different dither on every run and the delivery would
    not be reproducible. crc32 of the name is fixed forever."""
    return DITHER_SEED_BASE + (zlib.crc32(stem.encode("utf-8")) % 100000)


def process(stem, path):
    x, sr, bits, nch = read_wav(path)
    rec = dict(
        stem=stem,
        source=os.path.relpath(path, ROOT).replace("\\", "/"),
        src_format="%d Hz / %d-bit / %dch" % (sr, bits, nch),
        frames=int(x.shape[0]),
        src_sample_peak_dbfs=db(float(np.max(np.abs(x)))),
    )
    if sr != TARGET_SR:
        raise SystemExit("%s is %d Hz, contract is %d" % (stem, sr, TARGET_SR))
    if bits != 24:
        raise SystemExit("%s is %d-bit, expected the 24-bit master" % (stem, bits))

    rec["src_true_peak_dbtp"] = round(true_peak_db(x, TP_OS_MAIN), 3)
    rec["src_rms_dbfs"] = round(db(float(np.sqrt(np.mean(x ** 2)))), 3)
    rec["src_seam"] = seam_metrics(x)
    # 24-bit full scale is exactly 1.0 and unreachable except for code 0x800000,
    # so "samples >= 0 dBFS" on a 24-bit file is nearly always 0 by construction.
    # The meaningful figure is how close the file gets: within 1 LSB of full scale
    # (|x| >= 1 - 2^-23) is what reads as "0.00 dBFS" in a 2-decimal table.
    peak_per_frame = np.max(np.abs(x), axis=1)
    rec["n_at_full_scale_code"] = int(np.count_nonzero(peak_per_frame >= 1.0))
    rec["n_within_1lsb_of_full_scale"] = int(
        np.count_nonzero(peak_per_frame >= 1.0 - 1.0 / 8388608.0))

    # gain: reduction only, never an increase. Relative balance is the mix's call.
    gain_db = min(0.0, DELIVER_DBTP - rec["src_true_peak_dbtp"])
    rec["gain_db"] = round(gain_db, 4)

    y = x * (10.0 ** (gain_db / 20.0))
    is_loop = stem in LOOPABLE
    rec["is_loop"] = is_loop

    dither = tpdf_dither(x.shape, seed_for(stem))
    yq = y + dither

    if is_loop:
        # dither is independent noise, so it breaks the byte-identical first/last
        # frame that postprocess.py:90 established. Re-apply that snap: it is the
        # inverse of the same operation, and it is what makes "seam == 0.0" checkable.
        pre = seam_metrics(yq)
        rec["loop_seam_after_dither_before_resnap"] = round(pre["max_abs_diff"], 10)
        yq[-1, :] = yq[0, :]
        rec["loop_resnap_applied"] = True
    else:
        rec["loop_resnap_applied"] = False

    dst = os.path.join(OUT_PCM16, stem + ".wav")
    write_wav16(dst, yq, TARGET_SR)

    # every delivered number is re-read from the bytes on disk, matching the
    # convention stated in Audio/Generated/MANIFEST.md:52
    z, zsr, zbits, znch = read_wav(dst)
    rec["delivered"] = os.path.relpath(dst, ROOT).replace("\\", "/")
    rec["dst_format"] = "%d Hz / %d-bit / %dch" % (zsr, zbits, znch)
    rec["dst_frames"] = int(z.shape[0])
    rec["dst_bytes"] = os.path.getsize(dst)
    rec["duration_s"] = round(z.shape[0] / float(zsr), 6)
    rec["dst_sample_peak_dbfs"] = round(db(float(np.max(np.abs(z)))), 3)
    rec["dst_true_peak_dbtp"] = round(true_peak_db(z, TP_OS_MAIN), 3)
    rec["dst_rms_dbfs"] = round(db(float(np.sqrt(np.mean(z ** 2)))), 3)
    rec["dst_true_peak_dbtp_converged"] = {
        str(L): round(true_peak_db(z, L), 3) for L in TP_OS_SET
    }
    rec["delivered_under_ceiling"] = bool(rec["dst_true_peak_dbtp"] <= CEILING_DBTP)
    rec["measured_vs_predicted_delta_db"] = round(
        rec["dst_true_peak_dbtp"] - (rec["src_true_peak_dbtp"] + gain_db), 4)

    # The engine's import gate, checked against the delivered bytes:
    #   SoundFactory.cpp:392  requires pBitsPerSample == 16  (else it goes via
    #                          libsndfile, which this project does not need)
    #   Audio.cpp:2216       IsFormatSupported() must be true -> PCM tag 1
    #   SoundFactory.cpp:426 check(*WaveInfo.pBitsPerSample == 16)
    with open(dst, "rb") as f:
        hdr = f.read(64)
    tag, ch, rate, _br, align, bits_ = struct.unpack_from("<HHIIHH", hdr, 20)
    rec["container"] = dict(wFormatTag=tag, channels=ch, rate=rate,
                            block_align=align, bits=bits_)
    rec["engine_import_gate_ok"] = bool(
        bits_ == 16 and tag == 1 and rate == TARGET_SR and ch == 2
        and align == 4)

    if is_loop:
        s = seam_metrics(z)
        rec["dst_seam"] = s
        rec["loop_seam_exact_zero"] = bool(s["max_abs_diff"] == 0.0)
        # the 4 s crossfade at the head must have survived intact
        head = x[: int(4.0 * TARGET_SR)]
        g = 10.0 ** (gain_db / 20.0)
        err = float(np.max(np.abs(z[: head.shape[0]] - (head * g))))
        rec["crossfade_region_max_err"] = round(err, 9)
        rec["crossfade_region_err_lsb"] = round(err * 32768.0, 4)
    return rec


# ------------------------------------------------------------------ ogg tier
def _ff(args):
    p = subprocess.run([FFMPEG, "-hide_banner", "-nostdin", "-y"] + args,
                       capture_output=True, text=True)
    return p.returncode, p.stderr or ""


def ffmpeg_true_peak(path):
    """Independent true peak from ffmpeg's ebur128 (ITU-R BS.1770-4). Used to
    cross-check our own measurement on the same file.

    Two sources: the running "TPK: <a> <b> dBFS" on each progress line, and the
    final "True peak:\\n    Peak: <a> dBFS" summary. ffmpeg prints one decimal, so
    the best possible agreement with a 2-decimal reading is +/-0.05 dB.
    """
    rc, err = _ff(["-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"])
    running, summary = [], None
    in_block = False
    for line in err.splitlines():
        s = line.strip()
        if s.startswith("True peak:"):
            in_block = True
            continue
        if in_block and s.startswith("Peak:"):
            for tok in s.split():
                try:
                    summary = float(tok)
                    break
                except ValueError:
                    pass
            in_block = False
        if "TPK:" in s:
            after = s.split("TPK:", 1)[1]
            for tok in after.split():
                try:
                    running.append(float(tok))
                    break
                except ValueError:
                    pass
    cands = [v for v in (max(running) if running else None, summary) if v is not None]
    return max(cands) if cands else None


def ogg_tier(recs):
    """Reference OGG Vorbis tier.

    Target-bitrate mode (-b:a 192k).  Measured output is NOT sample-exact CBR: the
    native vorbis encoder lands 122-239 kbps depending on content.  That range is
    the honest figure and it is a few hundred kbps at the top, which is what was
    asked for.

    IMPORTANT: this is ffmpeg's NATIVE vorbis encoder.  The engine uses libvorbis
    via a different code path (AudioFormatOgg.cpp:84 vorbis_encode_init_vbr with
    quality = CompressionQuality * 0.85 / 100), so these files are a reference for
    A/B and rough sizing, NOT a bit-exact prediction of the engine's cook.
    """
    if not os.path.exists(FFMPEG):
        return {"ok": False, "why": "ffmpeg not found at %s" % FFMPEG}
    out = []
    for r in recs:
        src = os.path.join(ROOT, r["delivered"].replace("/", os.sep))
        dst = os.path.join(OUT_OGG, r["stem"] + ".ogg")
        tmp = os.path.join(EVIDENCE, "_vbr.ogg")
        # -strict -2 is an OUTPUT option and the native vorbis encoder needs it,
        # otherwise ffmpeg refuses with "Experimental feature" and writes 0 bytes.
        rc, err = _ff(["-i", src, "-c:a", "vorbis", "-strict", "-2",
                       "-b:a", "192k", "-ar", "48000", "-ac", "2", dst])
        if rc != 0 or not os.path.exists(dst) or os.path.getsize(dst) == 0:
            out.append(dict(stem=r["stem"], ok=False, err=err[-400:]))
            continue

        dur = r["duration_s"]
        size = os.path.getsize(dst)
        entry = dict(
            stem=r["stem"], ok=True,
            file=os.path.relpath(dst, ROOT).replace("\\", "/"),
            bytes=size,
            kbps=round(size * 8.0 / 1000.0 / dur, 1) if dur else None,
            src_bytes=r["dst_bytes"],
            ratio_vs_pcm16=round(r["dst_bytes"] / float(size), 2) if size else None,
        )

        # the same encoder at VBR q=0.85, for comparison
        rc2, _ = _ff(["-i", src, "-c:a", "vorbis", "-strict", "-2",
                      "-q:a", "0.85", "-ar", "48000", "-ac", "2", tmp])
        if rc2 == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 0:
            entry["kbps_vbr_q085"] = round(
                os.path.getsize(tmp) * 8.0 / 1000.0 / dur, 1) if dur else None
        if os.path.exists(tmp):
            os.remove(tmp)

        # a lossy codec can push true peak back up over the ceiling; prove it did not
        dec = os.path.join(EVIDENCE, "_dec.wav")
        rc3, _ = _ff(["-i", dst, "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", dec])
        if rc3 == 0 and os.path.exists(dec):
            z, _, _, _ = read_wav(dec)
            entry["decoded_true_peak_dbtp"] = round(true_peak_db(z, TP_OS_MAIN), 3)
            entry["decoded_under_ceiling"] = bool(entry["decoded_true_peak_dbtp"] <= CEILING_DBTP)
            os.remove(dec)
        out.append(entry)
    return {"ok": True,
            "mode": "target bitrate -b:a 192k (measured 122-239 kbps, not exact CBR)",
            "encoder": "ffmpeg NATIVE vorbis",
            "ffmpeg": FFMPEG,
            "engine_note": "the engine's own OGG tier is libvorbis "
                           "(AudioFormatOgg.cpp:84, quality = CompressionQuality * 0.85 / 100), "
                           "a different encoder, so this is a reference not a prediction",
            "import_note": "NOT an importer input. FWaveModInfo::IsFormatSupported() "
                           "(Audio.cpp:2216-2223) accepts only PCM / ADPCM / DVI_ADPCM / "
                           "IEEE_FLOAT / OODLE_WAVE, so the SoundWave importer cannot read "
                           ".ogg. The engine lossy tier is made by importing the PCM16 WAV "
                           "as a second asset with an OGG compression setting.",
            "files": out}


# ------------------------------------------------------------------ main
def main():
    os.makedirs(EVIDENCE, exist_ok=True)
    os.makedirs(OUT_PCM16, exist_ok=True)

    print("=== selfcheck (known values, runs before anything is written) ===")
    ok, lines = selfcheck()
    print("\n".join(lines))
    with open(os.path.join(EVIDENCE, "_selfcheck.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    if not ok:
        raise SystemExit("selfcheck failed; nothing written")

    masters = sorted(f for f in os.listdir(SRC) if f.lower().endswith(".wav"))
    print("\n=== %d masters, ceiling %.1f dBTP (deliver %.1f) ===" % (
        len(masters), CEILING_DBTP, DELIVER_DBTP))

    recs = []
    for f in masters:
        r = process(os.path.splitext(f)[0], os.path.join(SRC, f))
        recs.append(r)
        print("  %-28s %7.2f -> %7.2f dBTP  gain %+7.3f  seam %s"
              % (r["stem"], r["src_true_peak_dbtp"], r["dst_true_peak_dbtp"],
                 r["gain_db"],
                 ("0.0 exact" if r.get("loop_seam_exact_zero") else "n/a")
                 if r["is_loop"] else "n/a"))

    os.makedirs(OUT_OGG, exist_ok=True)
    ogg = ogg_tier(recs)

    # Independent cross-check of our true-peak numbers on the delivered PCM16 files
    # using ffmpeg's ebur128 (ITU-R BS.1770-4). Two unrelated implementations of
    # the same standard agreeing is the check; neither is trusted alone.
    print("\n=== ffmpeg ebur128 cross-check on delivered PCM16 ===")
    xcheck = []
    for r in recs:
        p = os.path.join(ROOT, r["delivered"].replace("/", os.sep))
        ff = ffmpeg_true_peak(p)
        d = None if ff is None else round(r["dst_true_peak_dbtp"] - ff, 3)
        xcheck.append(dict(stem=r["stem"], ours_dbtp=r["dst_true_peak_dbtp"],
                           ffmpeg_dbtp=ff, delta_db=d))
        ffs = "n/a" if ff is None else "%7.2f" % ff
        dss = "n/a" if d is None else "%+.3f" % d
        print("  %-26s ours %7.2f  ffmpeg %s  delta %s"
              % (r["stem"], r["dst_true_peak_dbtp"], ffs, dss))
    deltas = [abs(x["delta_db"]) for x in xcheck if x["delta_db"] is not None]
    print("  max |delta| = %.3f dB over %d files" % (max(deltas), len(deltas)))

    payload = dict(
        generated_by="Audio/Music/_build/deliver_engine.py",
        contract=dict(target_sample_rate=TARGET_SR, target_bit_depth=16,
                      channels=2, ceiling_dbtp=CEILING_DBTP,
                      safety_margin_db=SAFETY_DB, delivered_ceiling_dbtp=DELIVER_DBTP),
        true_peak=dict(
            method="exact bandlimited oversampling (replicated rfft spectrum, "
                   "unity-gain restored by the xL term)",
            source="moved from _staging/audio/measure_audio.py:85-107",
            primary_oversample=TP_OS_MAIN,
            convergence_oversample=list(TP_OS_SET),
            chunk=TP_CHUNK, margin=TP_MARGIN,
            cross_check="ffmpeg ebur128 peak=true (ITU-R BS.1770-4)",
        ),
        dither=dict(kind="TPDF", lsb=1.0 / 32768.0, seed_base=DITHER_SEED_BASE,
                    applied_before_quantisation=True),
        files=recs,
        ogg=ogg,
        ffmpeg_ebur128_crosscheck=dict(
            tool="ffmpeg -af ebur128=peak=true (ITU-R BS.1770-4)",
            max_abs_delta_db=round(max(deltas), 3) if deltas else None,
            files=xcheck,
        ),
    )
    with open(os.path.join(EVIDENCE, "_delivery.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    bad = [r["stem"] for r in recs if not r["delivered_under_ceiling"]]
    loops = [r for r in recs if r["is_loop"]]
    loopbad = [r["stem"] for r in loops if not r["loop_seam_exact_zero"]]
    ogbad = [f["stem"] for f in ogg.get("files", []) if not f.get("ok")]
    ogceil = [f["stem"] for f in ogg.get("files", [])
              if f.get("ok") and f.get("decoded_under_ceiling") is False]
    gatebad = [r["stem"] for r in recs if not r["engine_import_gate_ok"]]
    print("\n=== gates ===")
    print("  all <= %.1f dBTP        : %s" % (
        CEILING_DBTP, "PASS" if not bad else "FAIL " + str(bad)))
    print("  4 loops seam 0.0 exact  : %s" % (
        "PASS" if not loopbad else "FAIL " + str(loopbad)))
    print("  measured==predicted gain: max %.4f dB" % max(
        abs(r["measured_vs_predicted_delta_db"]) for r in recs))
    print("  engine import gate      : %s" % (
        "PASS (PCM/16/48k/stereo x12)" if not gatebad else "FAIL " + str(gatebad)))
    print("  ogg encoded             : %s" % (
        "PASS (12/12)" if not ogbad and len(ogg.get("files", [])) == len(recs)
        else "FAIL " + str(ogbad)))
    print("  ogg decoded under ceil  : %s" % (
        "PASS" if not ogceil else "FAIL " + str(ogceil)))
    print("  ffmpeg cross-check      : max |delta| %.3f dB" % max(deltas))
    print("  evidence -> _build/_delivery.json")
    return 0 if not (bad or loopbad or ogbad or ogceil or gatebad) else 1


if __name__ == "__main__":
    sys.exit(main())
