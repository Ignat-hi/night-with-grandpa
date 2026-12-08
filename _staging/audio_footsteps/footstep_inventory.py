#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
footstep_inventory.py -- measure every footstep WAV on disk, and prove whether the
project's own synthesis recipe reproduces the delivered files byte-for-byte.

Run:  python E:\\GNight\\_staging\\audio_footsteps\\footstep_inventory.py

Writes only:
  E:\\GNight\\_staging\\audio_footsteps\\inventory.json
  E:\\GNight\\_staging\\audio_footsteps\\repro.json
No audio is written. No file outside this directory is touched.
"""
import sys, os, json, hashlib, wave, struct, io

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"E:\GNight\_staging\audio")
sys.path.insert(0, r"E:\GNight\.tools\audio")

import numpy as np
import gen_audio as G          # the lane that produced the original 18
import sfx2_gen as S           # the lane that produced StandingWater (imports G's DSP)

SR = 48000
GEN = r"E:\GNight\Audio\Generated"
B2 = os.path.join(GEN, "SFX_Batch2")
TREES = {
    "generated":     GEN,
    "batch2":        B2,
    "mastered":      r"E:\GNight\Audio\Mastered\Generated",
    "mastered_714":  r"E:\GNight\Audio\Mastered_714\Generated",
    "mastered_dcfix": r"E:\GNight\Audio\Mastered_dcfix\Generated",
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_wav(path):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        sw = w.getsampwidth()
        fr = w.getframerate()
        n = w.getnframes()
        raw = w.readframes(n)
    pcm = np.frombuffer(raw, dtype="<i2").astype(np.int32)
    return dict(ch=ch, sw=sw, fr=fr, n=n, pcm=pcm)


def measure(path):
    d = read_wav(path)
    pcm = d["pcm"]
    x = pcm.astype(np.float64) / 32767.0
    peak = float(20.0 * np.log10(max(np.max(np.abs(x)), 1e-12)))
    dbtp = float(G.true_peak_dbtp(x))
    clips = int(np.count_nonzero(np.abs(pcm) >= 32767))
    near = int(np.count_nonzero(np.abs(pcm) >= 32766))
    seam = float(abs(int(pcm[0]) - int(pcm[-1]))) if len(pcm) else 0.0
    seam_db = float(20.0 * np.log10(max(seam / 32767.0, 1e-12)))
    return dict(
        path=path, bytes=os.path.getsize(path), sha256=sha256_file(path),
        sr=d["fr"], channels=d["ch"], bit_depth=d["sw"] * 8,
        frames=d["n"], dur=d["n"] / float(d["fr"]),
        peak_dbfs=round(peak, 2), true_peak_dbtp=round(dbtp, 2),
        clipped=clips, near_full_scale=near,
        first_lsb=int(pcm[0]), last_lsb=int(pcm[-1]),
        seam_lsb=seam, seam_db=round(seam_db, 1),
        min_lsb=int(np.min(pcm)), max_lsb=int(np.max(pcm)),
    )


# --------------------------------------------------------------------------
# Exact reproduction of the delivered 16-bit files, in memory.
# gen_audio.save_wav():  normalize_peak -> clip -> round -> wave 16-bit mono
# sfx2_gen.save():       normalize_peak -> fade_edges(0.3ms) -> tp_ceiling_trim
#                        -> dither -> clip -> custom RIFF 16-bit mono
# --------------------------------------------------------------------------

def pcm_from_gen_audio(name, fn, idx, v, level):
    seed = int(G.rng(1000).integers(2000 * (idx + 1) + v * 97 + 11))
    y, dur = fn(v, seed)
    y = np.asarray(y, dtype=np.float64)
    y = G.normalize_peak(y, level)
    y = np.clip(y, -0.99997, 0.99997)
    return np.round(y * 32767.0).astype(np.int16), seed


def bytes_from_gen_audio(pcm):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def pcm_from_sfx2(name):
    y = S.footstep_standing_water(int(name[-2:]))
    y = np.asarray(y, dtype=np.float64)
    y = G.normalize_peak(y, -9.0)
    y = G.fade_edges(y, 0.3)
    y = S.tp_ceiling_trim(y)
    y16 = np.clip(y + S.tpdf_dither(y.size, name), -0.99997, 0.99997)
    return np.round(y16 * 32767.0).astype("<i2")


def bytes_from_sfx2(pcm):
    raw = pcm.astype("<i2").tobytes()
    hdr = b"RIFF" + struct.pack("<I", 36 + len(raw)) + b"WAVE"
    hdr += b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, SR, SR * 2, 2, 16)
    hdr += b"data" + struct.pack("<I", len(raw))
    return hdr + raw


def reproduce():
    rows = []
    surfaces = [("WetConcrete", G.fs_wetconcrete, -9.5),
                ("Gravel",      G.fs_gravel,      -11.0),
                ("MetalGrate",  G.fs_metalgrate,  -7.5)]
    for idx, (sname, fn, lvl) in enumerate(surfaces):
        for v in range(6):
            name = "Footstep_%s_%02d" % (sname, v + 1)
            path = os.path.join(GEN, name + ".wav")
            pcm, seed = pcm_from_gen_audio(name, fn, idx, v, lvl)
            expected = bytes_from_gen_audio(pcm)
            on_disk = open(path, "rb").read()
            rows.append(dict(name=name, recipe="gen_audio.%s(v=%d, seed=%d)"
                                              % (fn.__name__, v, seed),
                             sha256_disk=hashlib.sha256(on_disk).hexdigest(),
                             sha256_repro=hashlib.sha256(expected).hexdigest(),
                             byte_identical=(expected == on_disk),
                             n_disk=len(on_disk), n_repro=len(expected)))
    for i in range(1, 7):
        name = "Footstep_StandingWater_%02d" % i
        path = os.path.join(B2, name + ".wav")
        pcm = pcm_from_sfx2(name)
        expected = bytes_from_sfx2(pcm)
        on_disk = open(path, "rb").read()
        rows.append(dict(name=name,
                         recipe="sfx2_gen.footstep_standing_water(%d), seed=crc32('%s#0')"
                                % (i, name),
                         sha256_disk=hashlib.sha256(on_disk).hexdigest(),
                         sha256_repro=hashlib.sha256(expected).hexdigest(),
                         byte_identical=(expected == on_disk),
                         n_disk=len(on_disk), n_repro=len(expected)))
    return rows


def main():
    print("=== format contract of every delivered footstep WAV ===")
    names = (["Footstep_%s_%02d" % (s, v) for s in ("WetConcrete", "Gravel", "MetalGrate")
              for v in range(1, 7)]
             + ["Footstep_StandingWater_%02d" % v for v in range(1, 7)])
    inv = []
    print("%-28s %6s %5s %5s %7s %8s %8s %7s %6s %7s"
          % ("name", "dur_s", "sr", "ch", "bits", "peak", "dBTP", "clips", "seam", "bytes"))
    for n in names:
        path = os.path.join(B2 if "StandingWater" in n else GEN, n + ".wav")
        m = measure(path)
        m["name"] = n
        inv.append(m)
        print("%-28s %6.3f %5d %5d %7d %8.2f %8.2f %7d %6d %7d"
              % (n, m["dur"], m["sr"], m["channels"], m["bit_depth"],
                 m["peak_dbfs"], m["true_peak_dbtp"], m["clipped"],
                 m["seam_lsb"], m["bytes"]))
    bad = [m for m in inv if not (m["sr"] == 48000 and m["channels"] == 1
                                  and m["bit_depth"] == 16 and m["clipped"] == 0)]
    print("contract violations (48k/mono/16-bit/0-clip): %d" % len(bad))

    print("\n=== tree identity (sha256 of the same filename per tree) ===")
    tree_rows = []
    for n in names:
        rel = os.path.join("SFX_Batch2", n + ".wav") if "StandingWater" in n else n + ".wav"
        row = {"name": n}
        for t, root in TREES.items():
            p = os.path.join(root, rel)
            row[t] = sha256_file(p) if os.path.exists(p) else None
        tree_rows.append(row)
        same = all(row[t] == row["generated"] for t in TREES
                   if t not in ("generated",) and row[t] is not None)
        row["all_trees_identical"] = same
        print("%-28s %s" % (n, "IDENTICAL across all trees that hold it"
                            if same else "DIFFERS across trees"))

    print("\n=== exact reproduction of the synthesis recipe (byte-for-byte) ===")
    rep = reproduce()
    ok = sum(1 for r in rep if r["byte_identical"])
    for r in rep:
        print("%-28s %-4s %s" % (r["name"], "PASS" if r["byte_identical"] else "FAIL",
                                 r["recipe"]))
    print("byte-identical: %d of %d" % (ok, len(rep)))

    with open(os.path.join(HERE, "inventory.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(files=inv, trees=tree_rows), fh, indent=2)
    with open(os.path.join(HERE, "repro.json"), "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=2)
    print("\njson -> %s, %s" % (os.path.join(HERE, "inventory.json"),
                                os.path.join(HERE, "repro.json")))
    return 0 if ok == len(rep) and not bad else 1


if __name__ == "__main__":
    sys.exit(main())
