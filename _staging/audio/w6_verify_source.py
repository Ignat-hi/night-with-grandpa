"""W6 JOB 1.4/1.5 - FRESH-PROCESS proof the 61 SoundWaves hold the MASTERED audio.

LINE 1 - the engine's own record: AssetImportData.get_first_filename(). AssetImportData
         exposes no reflected properties (dir() shows only methods), which is why the first
         attempt reporting "no source_file on AssetImportData" was a wrong guess and not a
         missing record.

LINE 2 - the audio itself, by BYTE PROBE of the .uasset. UAssetImportData tells us a file was
         imported; only the samples tell us WHICH audio. USoundWave stores its samples as a
         contiguous payload, so if the import kept uncompressed PCM then a verbatim 4 KB slice
         from the middle of the mastered WAV must be found inside the .uasset and the same
         slice of the ORIGINAL must not. A slice present/absent result is decisive; "both
         absent" means the payload is compressed, which is reported as INCONCLUSIVE rather
         than quietly counted as a pass.

Metadata alone cannot substitute: masters and originals have identical durations and channel
counts (music total 596.12 s across all three trees), so they are indistinguishable that way.
"""
import json
import os
import wave

import unreal

MANIFEST = r"E:\GNight\_staging\audio\w6_verify_manifest.json"
TREE = r"E:\GNight\Audio\Mastered_dcfix"
TREE_FRAGMENT = "Mastered_dcfix"
SLICE = 4096


def P(*a):
    print("[W6]", *a, flush=True)


def wav_bytes(path):
    """Return (pcm_bytes) of the data chunk, parsed by the wave MODULE.

    The first attempt used raw.find(b"data") on the file bytes. That is wrong: "data" can
    occur inside another chunk, so the slice can be taken from the wrong offset - which is a
    broken instrument, not a finding, and it reported all 61 as INCONCLUSIVE.
    """
    with wave.open(path, "rb") as w:
        return w.readframes(w.getnframes())


def probe_slice(uasset_bytes, pcm):
    """Does a 4 KB slice from the middle of pcm appear verbatim in uasset_bytes?"""
    n = len(pcm)
    if n < SLICE * 3:
        return None
    mid = n // 2
    s = pcm[mid:mid + SLICE]
    return uasset_bytes.find(s) >= 0


names = []
for pkg in ("/Game/Audio/SFX", "/Game/Audio/Music"):
    names += sorted(unreal.EditorAssetLibrary.list_assets(pkg, recursive=False))
P("assets: %d" % len(names))
P("")
P("=== LINE 1: AssetImportData.get_first_filename() ===")
rows = []
l1 = 0
for full in names:
    a = unreal.EditorAssetLibrary.load_asset(full)
    base = full.split("/")[-1].split(".")[0]
    src, detail = None, ""
    try:
        aid = a.get_editor_property("asset_import_data")
        if aid is None:
            detail = "asset_import_data is None"
        else:
            try:
                src = aid.get_first_filename()
            except Exception as e:
                detail = "get_first_filename: %s" % str(e)[:60]
            if not src:
                try:
                    fn = aid.extract_filenames()
                    src = fn[0] if fn else None
                except Exception as e:
                    detail = detail or ("extract_filenames: %s" % str(e)[:60])
            src = str(src) if src else None
    except Exception as e:
        detail = "outer: %s" % str(e)[:60]
    fromtree = bool(src and TREE_FRAGMENT in src)
    if fromtree:
        l1 += 1
    rows.append({"asset": full, "base": base, "source_file": src,
                 "from_mastered_tree": fromtree, "detail": detail})
P("LINE 1 RESULT: %d/%d record a source inside Audio\\%s" % (l1, len(names), TREE_FRAGMENT))
for r in rows[:6] + rows[-4:]:
    P("   %-24s %s" % (r["base"], r["source_file"] or r["detail"]))

P("")
P("=== LINE 2: byte probe of the .uasset payload ===")
CONTENT = {"/Game/Audio/SFX": r"E:\GNight\Content\Audio\SFX",
           "/Game/Audio/Music": r"E:\GNight\Content\Audio\Music"}
l2_master = l2_orig = l2_inconclusive = l2_both = 0
for r in rows:
    full, base = r["asset"], r["base"]
    pkg = "/Game/Audio/Music" if "/Music/" in full else "/Game/Audio/SFX"
    ua = os.path.join(CONTENT[pkg], base + ".uasset")
    try:
        ub = open(ua, "rb").read()
    except Exception as e:
        r["probe"] = "UNREADABLE:%s" % str(e)[:50]
        l2_inconclusive += 1
        continue
    src = r["source_file"]
    if not src or not os.path.isfile(src):
        r["probe"] = "NO_SOURCE_FILE"
        l2_inconclusive += 1
        continue
    mp = wav_bytes(src)
    # the ORIGINAL it replaced
    op = os.path.join(r"E:\GNight\Audio\Generated", base + ".wav")
    if not os.path.isfile(op):
        op = os.path.join(r"E:\GNight\Audio\Music", base + ".wav")
    opcm = wav_bytes(op) if os.path.isfile(op) else b""
    inm = probe_slice(ub, mp)
    ino = probe_slice(ub, opcm) if opcm else None
    r["slice_in_master"] = inm
    r["slice_in_original"] = ino
    if inm is True and ino is not True:
        v = "MASTERED"
        l2_master += 1
    elif inm is not True and ino is True:
        v = "ORIGINAL"
        l2_orig += 1
    elif inm is True and ino is True:
        v = "BOTH(ambiguous)"
        l2_both += 1
    else:
        v = "INCONCLUSIVE(compressed?)"
        l2_inconclusive += 1
    r["probe"] = v
    P("   %-24s master=%-5s original=%-5s -> %s" % (base, inm, ino, v))

P("")
P("LINE 2 RESULT: mastered=%d  original=%d  both=%d  inconclusive=%d  (of %d)"
  % (l2_master, l2_orig, l2_both, l2_inconclusive, len(rows)))
P("LINE 1+2 BOTH say mastered: %d/%d"
  % (sum(1 for r in rows if r["from_mastered_tree"] and r.get("probe") == "MASTERED"),
     len(rows)))

with open(MANIFEST, "w", encoding="utf-8") as f:
    json.dump({"line1": l1, "line2_mastered": l2_master, "line2_original": l2_orig,
               "line2_both": l2_both, "line2_inconclusive": l2_inconclusive,
               "rows": rows}, f, indent=1)
P("written %s" % MANIFEST)