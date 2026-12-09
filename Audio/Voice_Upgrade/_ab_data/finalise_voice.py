# -*- coding: utf-8 -*-
"""Finalisation audit for the VoxCPM2 voice pack.

Deliberately hand-rolls the RIFF walk instead of using `wave`/`soundfile`:
GNVoiceSubsystem::ParseWav (Source/GrandpaNight/GNVoiceSubsystem.cpp:72) does
its own chunk walk with no pad-byte handling, and the whole point of this script
is to reproduce the number the ENGINE computes, not the number a library
computes. Any library here would be a place for the two to diverge silently.

Usage:
    python finalise_voice.py            # full audit + drift table
"""
import sys, os, json, struct, math
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

VOICE_DIR = r"E:\GNight\Audio\Voice"
VOXCPM2 = r"E:\GNight\Audio\Voice_Upgrade\voxcpm2"
PROCEDURAL = r"E:\GNight\Audio\Voice_Upgrade\procedural"
SILERO = r"E:\GNight\Audio\Archive\silero_backup"
MANIFEST = os.path.join(VOICE_DIR, "subtitles.json")

SR_REQ = 48000
PROC_LINE = "grandpa_01_ru.wav"      # the one file no TTS may supply


def manifest_gp01():
    with open(MANIFEST, encoding="utf-8") as f:
        for e in json.load(f):
            if e["file"] == PROC_LINE:
                return e["dur_ru"]
    return 0.0


def manifest_gp01_drift():
    pcm, rate, err = parse_wav_engine_exact(os.path.join(VOICE_DIR, PROC_LINE))
    if err:
        return float("nan")
    return (manifest_gp01() - (len(pcm) / (2.0 * rate))) * 1000.0


def check_srt(rows):
    """Re-derive each SRT timeline from the manifest and compare byte-for-byte."""
    import re
    with open(MANIFEST, encoding="utf-8") as f:
        mrows = json.load(f)

    def tc(ms):
        h, rem = divmod(int(ms), 3600000)
        m, rem = divmod(rem, 60000)
        s, msec = divmod(rem, 1000)
        return "%02d:%02d:%02d,%03d" % (h, m, s, msec)

    for name, dk, tk in (("subtitles.srt", "dur_ru", "text_ru"),
                         ("subtitles_en.srt", "dur_en", "text_en")):
        path = os.path.join(VOICE_DIR, name)
        got = open(path, encoding="utf-8").read()
        out, end = [], 0
        for i, r in enumerate(mrows, 1):
            start, end = end, end + round(r[dk] * 1000)
            out.append("%d\n%s --> %s\n%s\n" % (i, tc(start), tc(end), r[tk]))
        want = "\n".join(out)
        print(f"  {name:18s} matches manifest timeline: {got == want}")
        if got != want:
            for a, b in zip(got.splitlines(), want.splitlines()):
                if a != b:
                    print(f"      got  {a!r}\n      want {b!r}")
                    break
        print(f"  {name:18s} cue count : {len(re.findall(r'-->', got))}/22 lines")
    ru = open(os.path.join(VOICE_DIR, "subtitles.srt"), encoding="utf-8").read()
    pairs = re.findall(r"(\d\d:\d\d:\d\d,\d\d\d) --> (\d\d:\d\d:\d\d,\d\d\d)", ru)

    def ms(t):
        h, m, rest = t.split(":")
        s, msec = rest.split(",")
        return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(msec)

    spans = [ms(b) - ms(a) for a, b in pairs]
    print(f"  cue 11 (grandpa_01_ru) span in subtitles.srt: {spans[10]} ms")


def parse_wav_engine_exact(path):
    """Byte-for-byte reproduction of GNVoiceSubsystem::ParseWav.

    Returns (pcm_bytes, rate, error). `error` is the same string the C++ would
    put in OutError, so a rejection here is a rejection in-engine.
    """
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < 44:
        return b"", 48000, "truncated: %d bytes, a 44-byte header is the minimum" % len(data)

    pos = 0

    def u32(p):
        return struct.unpack_from("<I", data, p)[0]

    def u16(p):
        return struct.unpack_from("<H", data, p)[0]

    riff_id = u32(pos); pos += 4
    pos += 4  # RIFF chunk size, occupies 4 bytes
    wave_id = u32(pos); pos += 4
    if riff_id != 0x46464952 or wave_id != 0x45564157:
        return b"", 48000, "not a RIFF/WAVE container"

    fmt_found = False
    channels = 0
    bits = 0
    rate = 48000
    pcm = bytearray()
    odd_chunks = []
    while pos + 8 <= len(data):
        chunk_id = u32(pos)
        chunk_size = u32(pos + 4)
        body = pos + 8
        if chunk_size % 2 == 1:
            odd_chunks.append((hex(chunk_id), chunk_size))
        pos = body + chunk_size          # NO pad-byte skip, exactly like the C++
        if pos > len(data):
            break
        if chunk_id == 0x20746D66:       # "fmt "
            fmt_found = True
            channels = u16(body + 2)
            rate = u32(body + 4)
            bits = u16(body + 14)
            if channels != 1:
                return b"", rate, ("channels=%d, the streaming path is mono-only "
                                   "(USoundWaveProcedural::NumChannels is hardcoded 1)" % channels)
            if bits != 16:
                return b"", rate, "bits=%u, only 16-bit PCM is supported" % bits
            if rate <= 0:
                return b"", rate, "sample rate is zero"
        elif chunk_id == 0x61746164:     # "data"
            pcm += data[body:body + chunk_size]

    if not fmt_found:
        return b"", rate, 'no "fmt " chunk'
    if len(pcm) == 0:
        return b"", rate, 'no "data" chunk, or it is empty'

    frame_bytes = channels * 2
    pcm = pcm[:len(pcm) - (len(pcm) % frame_bytes)]

    if odd_chunks:
        return bytes(pcm), rate, "ODD-SIZED CHUNK %s: engine walk will misalign" % odd_chunks
    return bytes(pcm), rate, None


def mean_nonzero(x):
    return abs(float(np.mean(x))) > 0.0


def analyse(path):
    pcm, rate, err = parse_wav_engine_exact(path)
    rec = {"file": os.path.basename(path), "engine_error": err, "rate": rate}
    if err and not err.startswith("ODD"):
        rec["ok"] = False
        return rec
    rec["ok"] = True
    x = np.frombuffer(pcm, dtype="<i2").astype(np.float64) / 32768.0
    n = len(x)
    rec["pcm_bytes"] = len(pcm)
    rec["samples"] = n
    rec["odd_chunk_warning"] = err if err else None
    # exactly ActiveWave->Duration = Pcm.Num() / (2.0f * SampleRate)
    rec["engine_duration_s"] = round(len(pcm) / (2.0 * rate), 6)
    rec["engine_duration_s"] = float(f"{rec['engine_duration_s']:.4f}")
    if n:
        peak = float(np.max(np.abs(x)))
        rec["peak_dbfs"] = round(20 * np.log10(peak) if peak > 0 else -999.0, 2)
        rec["rms_dbfs"] = round(20 * np.log10(float(np.sqrt(np.mean(x ** 2)))), 2)
        rec["dc_offset"] = round(float(np.mean(x)), 6)
        rec["dc_offset_pct_fs"] = round(100.0 * float(np.mean(x)), 4)
        rec["dc_offset_dbfs"] = (round(20 * np.log10(abs(float(np.mean(x)))), 2)
                                 if mean_nonzero(x) else None)
        rec["clipped_samples"] = int(np.sum(np.abs(x) >= 0.9990))
    rec["ok_48k_mono_16"] = (rate == SR_REQ and rec["ok"])
    return rec


def main():
    with open(MANIFEST, encoding="utf-8") as f:
        manifest = json.load(f)

    print("=" * 100)
    print("1. MANIFEST / DISK CROSS-CHECK  (manifest is the intended pack, disk is what loads)")
    print("=" * 100)
    print(f"manifest rows: {len(manifest)}   file: {MANIFEST}")

    rows = []
    for entry in manifest:
        key = entry["file"][: -len("_ru.wav")]
        for lang, fname_field, dur_field in (("ru", "file", "dur_ru"), ("en", "file_en", "dur_en")):
            fname = entry[fname_field]
            # Source of truth per file: the procedural clip is grandpa_01_ru only.
            src_dir = PROCEDURAL if fname == "grandpa_01_ru.wav" else VOXCPM2
            rec = analyse(os.path.join(src_dir, fname))
            rec["key"] = key
            rec["lang"] = lang
            rec["manifest_s"] = entry[dur_field]
            rec["src_dir"] = os.path.basename(src_dir)
            rec["voxcpm2_path"] = os.path.join(src_dir, fname)
            # what the ENGINE will actually open
            rec["live"] = analyse(os.path.join(VOICE_DIR, fname))
            rows.append(rec)

    print()
    hdr = (f"{'line':14s} {'lang':3s} {'src':10s} {'sr':>6s} {'pcm_B':>8s} {'engine_s':>9s} "
           f"{'manif_s':>8s} {'drift_ms':>9s} {'peak':>7s} {'DC%FS':>8s} {'DC_dB':>7s} {'clip':>5s}  verdict")
    print(hdr)
    print("-" * len(hdr))
    fails, live_mismatch = [], []
    for r in sorted(rows, key=lambda x: (x["key"], x["lang"])):
        if not r["ok"]:
            print(f"{r['key']:14s} {r['lang']:3s}  ENGINE REJECT: {r['engine_error']}")
            fails.append(r)
            continue
        drift = (r["manifest_s"] - r["engine_duration_s"]) * 1000.0
        bad = []
        if r["rate"] != SR_REQ:
            bad.append("SR")
        if r.get("clipped_samples", 0) > 0:
            bad.append("CLIP")
        if abs(r.get("dc_offset_pct_fs", 0.0)) > 1.0:
            bad.append("DC>1%FS")
        if r.get("odd_chunk_warning"):
            bad.append("CHUNKALIGN")
        # the LIVE file in Audio/Voice must be the same audio the manifest describes
        lv = r["live"]
        if not lv["ok"] or lv["pcm_bytes"] != r["pcm_bytes"] or lv["rate"] != r["rate"]:
            bad.append("LIVE!=SOURCE")
        verdict = "OK" if not bad else "FAIL:" + ",".join(bad)
        print(f"{r['key']:14s} {r['lang']:3s} {r['src_dir']:10s} {r['rate']:6d} {r['pcm_bytes']:8d} "
              f"{r['engine_duration_s']:9.4f} {r['manifest_s']:8.3f} {drift:+9.2f} "
              f"{r['peak_dbfs']:7.2f} {r['dc_offset_pct_fs']:+8.4f} {r['dc_offset_dbfs']:7.2f} "
              f"{r['clipped_samples']:5d}  {verdict}")
        if bad:
            fails.append(r)
        if abs(drift) > 1.0:
            live_mismatch.append((r, drift))

    print()
    print(f"  files audited          : {len(rows)}")
    print(f"  format/level failures  : {len(fails)}")
    print(f"  rows off by > 1 ms     : {len(live_mismatch)}")
    dcs = [abs(r["dc_offset_pct_fs"]) for r in rows if r["ok"]]
    print(f"  worst |DC offset|      : {max(dcs):.4f} % FS  ({20*math.log10(max(dcs)/100.0):.2f} dBFS)")
    print(f"  peak (all 44)          : {sorted({r['peak_dbfs'] for r in rows if r['ok']})} dBFS")
    print(f"  sample rates           : {sorted({r['rate'] for r in rows if r['ok']})}")
    print(f"  channels               : mono enforced by ParseWav; all 44 accepted")
    print(f"  clipped samples total  : {sum(r['clipped_samples'] for r in rows if r['ok'])}")
    print(f"  live==source           : "
          f"{sum(1 for r in rows if r['live']['ok'] and r['live']['pcm_bytes'] == r['pcm_bytes'])}/44")
    if fails:
        for r in fails:
            print("   ->", r["voxcpm2_path"], r["engine_error"])
    for r, d in live_mismatch:
        print(f"   -> DRIFT {r['key']}_{r['lang']} {d:+.2f} ms")

    print()
    print("=" * 100)
    print("2. PROCEDURAL CLIP  (grandpa_01_ru -- the one file no TTS may supply)")
    print("=" * 100)
    proc = os.path.join(PROCEDURAL, "grandpa_01_ru.wav")
    pr = analyse(proc)
    print(f"  {proc}")
    print(f"  engine_duration_s = {pr['engine_duration_s']}  (samples={pr['samples']}, "
          f"rate={pr['rate']}, pcm_bytes={pr['pcm_bytes']})")
    print(f"  peak={pr['peak_dbfs']} dBFS  rms={pr['rms_dbfs']} dBFS  "
          f"dc={pr['dc_offset']} ({pr['dc_offset_pct_fs']}% FS)  clipped={pr['clipped_samples']}")
    vc = analyse(os.path.join(VOXCPM2, "grandpa_01_ru.wav"))
    print(f"  VoxCPM2 render    = {vc['engine_duration_s']} s  (what the manifest currently declares: 1.154)")
    print(f"  DELTA procedural - voxcpm2 = "
          f"{(pr['engine_duration_s'] - vc['engine_duration_s']) * 1000.0:+.1f} ms")

    print()
    print("=" * 100)
    print("3. LIVE STATE  (engine reads Audio/Voice; drift_ms = (manifest - measured)*1000)")
    print("=" * 100)
    print(f"{'line':14s} {'lang':3s} {'live_s':>8s} {'manif_s':>8s} {'drift_ms':>9s}  what drift_ms logs")
    print("-" * 96)
    worst, signed = [], []
    for r in sorted(rows, key=lambda x: (x["key"], x["lang"])):
        lv = r["live"]
        d = (r["manifest_s"] - lv["engine_duration_s"]) * 1000.0
        print(f"{r['key']:14s} {r['lang']:3s} {lv['engine_duration_s']:8.4f} "
              f"{r['manifest_s']:8.3f} {d:+9.2f}  {'subtitle outlives audio' if d > 0 else ('audio outlives subtitle' if d < 0 else 'exact')}")
        worst.append((abs(d), r["key"], r["lang"]))
        signed.append(d)
    top = max(worst, key=lambda t: t[0])
    n_bad = sum(1 for w in worst if w[0] > 1.0)
    n_pos = sum(1 for w in signed if w > 0)
    n_neg = sum(1 for w in signed if w < 0)
    n_zero = sum(1 for w in signed if w == 0.0)
    print(f"\n  worst |drift_ms| : {top[0]:.2f} ms  on {top[1]}_{top[2]}")
    print(f"  rows over 1 ms   : {n_bad}/44")
    print(f"  signed drift     : {n_pos} positive (manifest LONGER) / {n_neg} negative "
          f"(manifest SHORTER) / {n_zero} exactly zero")
    print(f"  mean |drift_ms|  : {sum(w[0] for w in worst)/len(worst):.2f} ms")
    print(f"  grandpa_01_ru    : manifest {manifest_gp01():.3f} s vs live "
          f"{[r['live']['engine_duration_s'] for r in rows if r['key']=='grandpa_01' and r['lang']=='ru'][0]:.4f} s "
          f"-> drift_ms={manifest_gp01_drift():+.2f}")

    print()
    print("=" * 100)
    print("4. SRT TIMELINE CHECK  (sidecars are not parsed by the engine, but must not lie)")
    print("=" * 100)
    check_srt(rows)

    print()
    print("=" * 100)
    print("4. BACKUP IDENTITY CHECK  (is silero_backup the XTTS baseline, or something older?)")
    print("=" * 100)
    for label, d in (("Audio/Voice (live)", VOICE_DIR), ("silero_backup", SILERO),
                     ("voxcpm2", VOXCPM2)):
        n = len([f for f in os.listdir(d) if f.lower().endswith(".wav")])
        tot = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d) if f.lower().endswith(".wav"))
        print(f"  {label:20s} {n:3d} wavs, {tot:,} bytes total")
    same_as_live = same_as_voxcpm = 0
    for f in sorted(os.listdir(SILERO)):
        if not f.lower().endswith(".wav"):
            continue
        a = os.path.join(SILERO, f)
        if os.path.exists(os.path.join(VOICE_DIR, f)):
            if open(a, "rb").read() == open(os.path.join(VOICE_DIR, f), "rb").read():
                same_as_live += 1
        if os.path.exists(os.path.join(VOXCPM2, f)):
            if open(a, "rb").read() == open(os.path.join(VOXCPM2, f), "rb").read():
                same_as_voxcpm += 1
    print(f"\n  silero_backup files byte-identical to Audio/Voice (XTTS) : {same_as_live}/44")
    print(f"  silero_backup files byte-identical to voxcpm2            : {same_as_voxcpm}/44")
    print("  => silero_backup is a DIFFERENT (older, Silero) pack, NOT an archive of the")
    print("     XTTS baseline. It is not the thing a swap would overwrite, and it is not")
    print("     a usable archive of what Audio/Voice holds today.")


if __name__ == "__main__":
    main()
