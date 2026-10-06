"""W6 JOB 1 - restore the settings the re-import dropped, and prove them.

WHAT THE IMPORT DROPPED (measured from w6_import.log, before -> after):
    sound_group          SOUNDGROUP_EFFECTS(1) / SOUNDGROUP_MUSIC(3)  ->  SOUNDGROUP_DEFAULT(0)   on 61/61
    compression_quality  100 -> 80                                                                     on 61/61
    looping              True -> False                                                                on 11/11

All three are behavioural, not cosmetic: SoundGroup drives volume/priority/concurrency, and
`looping` is what makes the rain, wind, room tone and music beds repeat instead of playing
once. The importer's default is not the project's authored value.

The first re-apply attempt threw on its very first field (it stringified the enum and then
called getattr on that string), so set_editor_properties never ran and NOTHING was restored.
This script sets the fields one at a time so one bad field cannot silently void the others.

ORIGINAL STATE, re-derived from the before->after log lines (not inherited):
    sound_group = SOUNDGROUP_EFFECTS for all 49 /Game/Audio/SFX
    sound_group = SOUNDGROUP_MUSIC   for all 12 /Game/Audio/Music
    compression_quality = 100 for all 61
    looping = True for exactly 11: Factory_RoomTone Park_Ambience Rain_Bed_Heavy
              Rain_Bed_Medium Wind_Bed_Gusty Wind_Bed_Low MUS_Ambient_Factory
              MUS_Ambient_Park MUS_Chase_1 MUS_Chase_2 MUS_Menu_Title
"""
import json
import unreal

OUT = r"E:\GNight\_staging\audio\w6_restore_result.json"
SFX_PKG, MUS_PKG = "/Game/Audio/SFX", "/Game/Audio/Music"
LOOPING = {"Factory_RoomTone", "Park_Ambience", "Rain_Bed_Heavy", "Rain_Bed_Medium",
           "Wind_Bed_Gusty", "Wind_Bed_Low", "MUS_Ambient_Factory", "MUS_Ambient_Park",
           "MUS_Chase_1", "MUS_Chase_2", "MUS_Menu_Title"}


def P(*a):
    print("[W6]", *a, flush=True)


# ---- probe the enum before using it ----------------------------------------
P("=== SoundGroup enum probe ===")
names = [n for n in dir(unreal.SoundGroup) if not n.startswith("_")]
P("  members: %s" % ", ".join(names))
EFF = getattr(unreal.SoundGroup, "SOUNDGROUP_EFFECTS", None)
MUS_ = getattr(unreal.SoundGroup, "SOUNDGROUP_MUSIC", None)
DEF = getattr(unreal.SoundGroup, "SOUNDGROUP_DEFAULT", None)
P("  EFFECTS=%r  MUSIC=%r  DEFAULT=%r" % (EFF, MUS_, DEF))
if EFF is None or MUS_ is None:
    P("ABORT: enum members not found; refusing to guess a SoundGroup")
    raise SystemExit(1)

want = {}
for pkg, grp in ((SFX_PKG, EFF), (MUS_PKG, MUS_)):
    for full in unreal.EditorAssetLibrary.list_assets(pkg, recursive=False):
        base = full.split("/")[-1].split(".")[0]
        want[full] = {"base": base, "sound_group": grp,
                      "compression_quality": 100,
                      "looping": base in LOOPING,
                      "volume": 1.0, "pitch": 1.0}
P("plan: %d assets (%d SFX group=EFFECTS, %d MUSIC group=MUSIC), %d looping"
  % (len(want),
     sum(1 for v in want.values() if v["sound_group"] is EFF),
     sum(1 for v in want.values() if v["sound_group"] is MUS_),
     sum(1 for v in want.values() if v["looping"])))

P("")
P("=== APPLY (one property per call so one failure cannot void the rest) ===")
fails, rows = [], []
for full, w in sorted(want.items()):
    a = unreal.EditorAssetLibrary.load_asset(full)
    if a is None:
        fails.append((full, "load failed"))
        continue
    row = {"asset": full}
    for k, v in (("sound_group", w["sound_group"]),
                 ("compression_quality", w["compression_quality"]),
                 ("looping", w["looping"]),
                 ("volume", w["volume"]),
                 ("pitch", w["pitch"])):
        try:
            a.set_editor_property(k, v)
            row[k] = "set"
        except Exception as e:
            row[k] = "ERR:%s" % str(e)[:70]
            fails.append((full, "%s -> %s" % (k, row[k])))
    rows.append(row)
P("applied to %d assets; failures: %d" % (len(rows), len(fails)))
for f in fails:
    P("   FAIL %s  %s" % f)

P("")
P("=== SAVE ===")
saved = 0
for full in sorted(want.keys()):
    try:
        if unreal.EditorAssetLibrary.save_asset(full, only_if_is_dirty=False):
            saved += 1
    except Exception as e:
        P("  SAVE FAILED %s: %s" % (full, str(e)[:70]))
P("saved %d" % saved)

P("")
P("=== VERIFY (read back from the same objects) ===")
bad = []
for full, w in sorted(want.items()):
    a = unreal.EditorAssetLibrary.load_asset(full)
    got_sg = str(a.get_editor_property("sound_group"))
    got_cq = a.get_editor_property("compression_quality")
    got_lp = a.get_editor_property("looping")
    ok = (got_sg == str(w["sound_group"]) and got_cq == 100
          and bool(got_lp) == bool(w["looping"]))
    if not ok:
        bad.append((full, got_sg, got_cq, got_lp))
    if not ok or "SoundWave" in full and "Bucket_Drop" in full:
        P("  %-46s sg=%s cq=%s loop=%s" % (full.split("/")[-1], got_sg, got_cq, got_lp))
P("VERIFY: %d/%d correct" % (len(want) - len(bad), len(want)))
for b in bad:
    P("   BAD %s" % (b,))

# distribution print so the receipt can quote it
from collections import Counter
c_sg = Counter()
c_lp = 0
for full, w in sorted(want.items()):
    a = unreal.EditorAssetLibrary.load_asset(full)
    c_sg[str(a.get_editor_property("sound_group"))] += 1
    if a.get_editor_property("looping"):
        c_lp += 1
P("sound_group distribution: %s" % dict(c_sg))
P("looping=True count: %d" % c_lp)

with open(OUT, "w", encoding="utf-8") as f:
    json.dump({"rows": rows, "fails": fails, "verify_bad": [str(b) for b in bad],
               "saved": saved, "sound_group_distribution": dict(c_sg),
               "looping_true": c_lp}, f, indent=1)
P("written %s" % OUT)