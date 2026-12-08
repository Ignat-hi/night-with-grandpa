"""
w18_e8_carousel.py -- E8V: FRESH-PROCESS verifier for the three carousel cues.

HISTORY -- THE IMPORT LEG IS GONE, ON PURPOSE
---------------------------------------------
This file used to carry a bespoke import leg (stage E8I) transcribed from
_staging/build/ingest_audio.py.  It was superseded on 2026-12-09 by the lead's
route change, and the reason is structural, not stylistic: the roster and the
runtime registry are THE SAME C++ TABLE.  `GClipTable[]`
(Source/GrandpaNight/GNAudioDirector.cpp:292) is parsed by the canonical
importer (ingest_audio.py:540-573) and fills `KnownClips` (:400-407);
`ResolveClip` refuses unknown ids (:2698-2705) and `PlayOneShot` logs
`one-shot REFUSED clip='%s' reason=unknown-id` (:1545).  An asset imported
outside the table would exist and be unplayable.  The import leg was therefore
REMOVED rather than left disarmed -- a second writer for the same three assets
is how two owners appear.  E8I is now `w18_e8_ingest.py`, a thin driver around
the canonical `ingest_audio.main(mode="execute")`.

WHAT THIS STAGE PROVES, AND WHAT IT DOES NOT
--------------------------------------------
Proves, from a process that imported nothing: the three assets exist and load
under /Game/Audio/SFX and /Game/Audio_Lossy/SFX, carry the loop flag only on
Carousel_Running, and match their own tier's reference on compression quality
and codec.  It does NOT prove the runtime roster -- that is the headless
carousel test in the wave-3 build, which is the authority.  The editor stage
only proves the assets exist and load.

API -- EditorAssetSubsystem, NOT EditorAssetLibrary
---------------------------------------------------
`unreal.EditorAssetLibrary` lives in the EditorScriptingUtilities plugin, which
is `EnabledByDefault: false` (EditorScriptingUtilities.uplugin:13) and absent
from NightWithGrandpa.uproject -- the canonical importer says so and routes
around it (ingest_audio.py:1370-1376).  This file uses the same route:
`unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)`, whose methods are
verified in the engine source -- LoadAsset (EditorAssetSubsystem.h:54),
DoesAssetExist (:87), ListAssets (:361).  Every name is still probed and
printed at run time (PROBE lines); a probe that is absent is recorded, not
guessed around.

SOURCES (receipt 6; re-hashed here, read-only)
----------------------------------------------
  Carousel_SpinUp.wav   288 044 B  3.000 s  8705e0a8...
  Carousel_Running.wav  768 044 B  8.000 s  4d26537d...  (the 8 s loop)
  Carousel_Stop.wav     288 044 B  3.000 s  7a16bcb8...
All 48 kHz / mono / 16-bit, 0 clipped, true peaks -12.21 / -9.86 / -8.66 dBTP
(receipt 5).  The two bonus cues (Carousel_HorseCreak, Carousel_OrganStrain)
are NOT in scope and are never imported.

ACCEPTANCE LINES
----------------
  W18 E8 DIRECTORY root=/Game/Audio/SFX assets=<n> carousel_found=3/3
  W18 E8 ASSET name=Carousel_SpinUp path=/Game/Audio/SFX/Carousel_SpinUp.Carousel_SpinUp exists=True
  W18 E8 OPTIONS name=Carousel_SpinUp looping=False compression_quality=100 ...
  W18 E8 TIER root=/Game/Audio/SFX present=3/3 loop_only_on_running=True quality_ok=True codec_ok=True
  W18 E8 TIER root=/Game/Audio_Lossy/SFX present=3/3 ...
  W18 E8 ACCEPT present=3/3 loop_only_on_running=True quality_matches_reference=True lossy_twins=3/3
quality_ok / codec_ok compare against the reference read in the SAME tier
(/Game/Audio_Lossy/SFX/Bucket_Drop for the twin -- never the lossless one).
A missing reference is None, which can never PASS, except the lossless tier's
documented census fallback (quality 100 on 61/61, w6_census_before.json).

VERDICT
-------
  W18 E8 VERDICT: PASS|UNVERIFIED|FAIL   +   W18 E8 VERIFY DONE
UNVERIFIED means some carousel assets are present but the acceptance is short
of PASS -- reported as NOT DONE, never rounded up.  FAIL means none are present.

AUDIO_SOURCES.md:357-359 stay CANDIDATE.  Flipping them to YES is the owner's
decision after listening; this script does not touch them.
"""

import hashlib
import os
import sys
import wave

W18_DIR = r"E:\GNight\_staging\roadmap\w18"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"

MODE = (os.environ.get("W18_E8_MODE") or "verify").strip().lower()
TIERS = (os.environ.get("W18_E8_TIERS") or "both").strip().lower()
OUT_JSON = os.path.join(W18_DIR, "w18_e8_carousel.json")

SFX_LOSSLESS = "/Game/Audio/SFX"
SFX_LOSSY = "/Game/Audio_Lossy/SFX"
REFERENCE_BASE = "Bucket_Drop"          # w6_probe_props.py:14, w6_import.py:14
EXPECTED_QUALITY = 100                  # w6_census_before.json: 61/61
CAROUSEL = "Carousel_"

CLIPS = [
    {"name": "Carousel_SpinUp",
     "wav": r"E:\GNight\Audio\Candidates\Carousel\Carousel_SpinUp.wav",
     "bytes": 288044, "dur": 3.0, "loop": False,
     "sha256": "8705e0a87a14f6a554c472497bc6e215e4dd2254d1992070b5d8915cfc480b02"},
    {"name": "Carousel_Running",
     "wav": r"E:\GNight\Audio\Candidates\Carousel\Carousel_Running.wav",
     "bytes": 768044, "dur": 8.0, "loop": True,
     "sha256": "4d26537d6e09f5068b9440166268a570ad5f36758e6ce1aa14c6fb97d241af62"},
    {"name": "Carousel_Stop",
     "wav": r"E:\GNight\Audio\Candidates\Carousel\Carousel_Stop.wav",
     "bytes": 288044, "dur": 3.0, "loop": False,
     "sha256": "7a16bcb8636433ff373e6f1cf594dcadfb7acf43748a5f3af79be44c3b5976b3"},
]

if "--dry" in sys.argv:
    print("w18_e8_carousel.py --dry (E8V plan only; no unreal import)")
    print("  mode    : verify only -- the import leg was removed 2026-12-09")
    print("            (canonical import is w18_e8_ingest.py -> ingest_audio.py)")
    print("  tiers   : W18_E8_TIERS=both|lossless (default both)")
    print("  reads   : /Game/Audio/SFX, /Game/Audio_Lossy/SFX via EditorAssetSubsystem")
    print("  writes  : %s only" % OUT_JSON)
    raise SystemExit(0)

for p in (W18_DIR, W10A_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)


def say(msg=""):
    import w10a_common as C
    C.log("W18 E8V | %s" % msg)


# ------------------------------------------------------------------ pure helpers
def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def riff(path):
    """Header truth, not the filename: sr / channels / bits / frames / seconds."""
    with wave.open(path, "rb") as w:
        sr, ch, bits, frames = (w.getframerate(), w.getnchannels(),
                                w.getsampwidth() * 8, w.getnframes())
    return {"sr": sr, "ch": ch, "bits": bits, "frames": frames,
            "dur_s": round(frames / float(sr), 3)}


def check_sources():
    """Read-only re-hash of the three inputs. Recorded, not gated here: E8V
    verifies assets that were imported earlier, and a moved source is a
    finding about the tree, printed as SOURCE PROBLEM."""
    rows, problems = [], []
    for c in CLIPS:
        row = {"name": c["name"], "wav": c["wav"], "loop": c["loop"]}
        if not os.path.isfile(c["wav"]):
            row["error"] = "MISSING"
            problems.append("%s: file absent" % c["name"])
            rows.append(row)
            continue
        row["bytes"] = os.path.getsize(c["wav"])
        row["sha256"] = sha256_of(c["wav"])
        try:
            row["riff"] = riff(c["wav"])
        except Exception as exc:                                # noqa: BLE001
            row["riff"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
        r = row.get("riff") or {}
        row["hash_ok"] = row["sha256"] == c["sha256"]
        row["bytes_ok"] = row["bytes"] == c["bytes"]
        row["format_ok"] = (r.get("sr") == 48000 and r.get("ch") == 1
                            and r.get("bits") == 16)
        if not (row["hash_ok"] and row["bytes_ok"] and row["format_ok"]):
            problems.append("%s: hash_ok=%s bytes_ok=%s format_ok=%s (%s)"
                            % (c["name"], row["hash_ok"], row["bytes_ok"],
                               row["format_ok"], r))
        say("SOURCE name=%-18s bytes=%s sha256=%s sr=%s ch=%s bits=%s dur_s=%s"
            % (c["name"], row.get("bytes"),
               "OK" if row["hash_ok"] else "MISMATCH",
               r.get("sr"), r.get("ch"), r.get("bits"), r.get("dur_s")))
        rows.append(row)
    for p in problems:
        say("SOURCE PROBLEM %s" % p)
    return rows, problems


# ------------------------------------------------------------------ unreal side
def read_prop(obj, name):
    try:
        return True, obj.get_editor_property(name)
    except Exception as exc:                                    # noqa: BLE001
        return False, "%s: %s" % (type(exc).__name__, str(exc)[:80])


def asset_api(U):
    """The subsystem route the canonical importer uses (ingest_audio.py:1367).
    Returns (subsystem_or_None, probe_dict)."""
    P = {}
    for name in ("EditorAssetSubsystem", "get_editor_subsystem",
                 "EditorAssetLibrary"):
        P["has_" + name] = hasattr(U, name)
    cls = getattr(U, "EditorAssetSubsystem", None)
    sub = None
    if cls is not None and hasattr(U, "get_editor_subsystem"):
        try:
            sub = U.get_editor_subsystem(cls)
        except Exception as exc:                                # noqa: BLE001
            P["get_editor_subsystem"] = "RAISED: %s" % str(exc)[:100]
    P["subsystem"] = "None" if sub is None else sub.get_class().get_name()
    for m in ("does_asset_exist", "load_asset", "list_assets"):
        P["sub_" + m] = hasattr(sub, m) if sub is not None else "no subsystem"
    for k in sorted(P):
        say("PROBE %-28s = %s" % (k, P[k]))
    return sub, P


def reference_settings(U, sub, root, base=REFERENCE_BASE):
    """Copy the shipped settings from a live asset in the SAME tier -- read
    only; E8V compares against it and writes nothing."""
    path = "%s/%s.%s" % (root, base, base)
    out = {"asset": path, "found": False}
    if sub is None:
        out["error"] = "no EditorAssetSubsystem"
        return out
    if not sub.does_asset_exist(path):
        out["error"] = "reference asset absent"
        return out
    ref = sub.load_asset(path)
    if ref is None:
        out["error"] = "reference asset would not load"
        return out
    out["found"] = True
    for k in ("sound_asset_compression_type", "compression_quality",
              "sound_group", "volume", "pitch", "looping"):
        ok, v = read_prop(ref, k)
        out[k] = str(v)[:80] if ok else "UNREADABLE: %s" % v
        if ok:
            out["_" + k] = v            # the live value, used for the compare
    return out


def dump_directory(U, sub, root):
    """Directory listing from the subsystem -- corroborates the exact-path
    checks in options_block; it does not replace them."""
    if sub is None:
        return {"root": root, "error": "no EditorAssetSubsystem"}
    try:
        assets = sorted(str(x) for x in sub.list_assets(root, False, False))
    except Exception as exc:                                    # noqa: BLE001
        return {"root": root, "error": "%s: %s" % (type(exc).__name__, exc)}
    found = [p for p in assets if os.path.basename(p).startswith(CAROUSEL)]
    out = {"root": root, "assets": len(assets), "carousel": found}
    say("DIRECTORY root=%s assets=%d carousel_found=%d/3"
        % (root, len(assets), len(found)))
    for c in CLIPS:
        hit = [p for p in found if p.split("/")[-1].split(".")[0] == c["name"]]
        out[c["name"]] = hit[0] if hit else None
        say("ASSET name=%-18s path=%s exists=%s"
            % (c["name"], hit[0] if hit else "-", bool(hit)))
    return out


def tier_verdict(rows, ref_q, ref_c):
    """PURE acceptance logic for ONE tier -- offline-testable. `rows` maps the
    three names to readback dicts. A None reference can never PASS."""
    present = sum(1 for c in CLIPS if rows.get(c["name"], {}).get("exists") is True)
    loop_only = all(str(rows.get(c["name"], {}).get("looping")) == str(c["loop"])
                    for c in CLIPS)
    quals = [rows.get(c["name"], {}).get("compression_quality") for c in CLIPS]
    codecs = [rows.get(c["name"], {}).get("sound_asset_compression_type")
              for c in CLIPS]
    quality_ok = (None if ref_q is None
                  else all(q is not None and str(q) == str(ref_q) for q in quals))
    codec_ok = (None if ref_c is None
                else all(x is not None and str(x) == str(ref_c) for x in codecs))
    ok = (present == 3 and loop_only is True
          and quality_ok is True and codec_ok is True)
    return {"present": present, "loop_only_on_running": loop_only,
            "quality_ok": quality_ok, "codec_ok": codec_ok, "ok": ok}


def options_block(U, sub, root, ref=None):
    """The acceptance re-read: loop flag and settings, from a fresh load.
    quality/codec are compared against THIS TIER'S reference -- the lossy twin
    must equal /Game/Audio_Lossy/SFX/Bucket_Drop, never the lossless one."""
    ref_q = (ref or {}).get("_compression_quality")
    if ref_q is None and root == SFX_LOSSLESS:
        # Documented census fallback for the lossless tier only (61/61 = 100);
        # the lossy tier has no census fallback, so a missing reference there
        # stays None and the tier cannot PASS.
        ref_q = EXPECTED_QUALITY
    ref_c = (ref or {}).get("_sound_asset_compression_type")
    rows = {}
    for c in CLIPS:
        path = "%s/%s.%s" % (root, c["name"], c["name"])
        if sub is None or not sub.does_asset_exist(path):
            rows[c["name"]] = {"exists": False}
            say("OPTIONS name=%-18s MISSING at %s" % (c["name"], path))
            continue
        obj = sub.load_asset(path)
        if obj is None:
            rows[c["name"]] = {"exists": False, "error": "load failed"}
            say("OPTIONS name=%-18s load FAILED" % c["name"])
            continue
        r = {"exists": True}
        for k in ("looping", "compression_quality",
                  "sound_asset_compression_type", "sound_group", "volume",
                  "pitch", "duration", "num_channels", "sample_rate"):
            ok, v = read_prop(obj, k)
            r[k] = v if ok else "UNREADABLE"
        rows[c["name"]] = r
        say("OPTIONS name=%-18s looping=%s compression_quality=%s codec=%s "
            "group=%s dur=%s ch=%s sr=%s"
            % (c["name"], r.get("looping"), r.get("compression_quality"),
               r.get("sound_asset_compression_type"), r.get("sound_group"),
               r.get("duration"), r.get("num_channels"), r.get("sample_rate")))
    tv = tier_verdict(rows, ref_q, ref_c)
    say("TIER root=%-22s present=%d/3 loop_only_on_running=%s quality_ok=%s "
        "(ref %s) codec_ok=%s (ref %s)"
        % (root, tv["present"], tv["loop_only_on_running"], tv["quality_ok"],
           ref_q, tv["codec_ok"], ref_c))
    tv.update({"root": root, "rows": rows,
               "ref_quality": str(ref_q), "ref_codec": str(ref_c)})
    return tv


def accept_block(U, sub, roots):
    """One ACCEPT line across the tiers, each measured against its own reference."""
    tiers, refs = {}, {}
    for root in roots:
        ref = reference_settings(U, sub, root)
        refs[root] = {"asset": ref.get("asset"), "found": ref.get("found"),
                      "quality": ref.get("compression_quality"),
                      "codec": ref.get("sound_asset_compression_type"),
                      "group": ref.get("sound_group")}
        say("REFERENCE %s found=%s quality=%s codec=%s group=%s"
            % (root, ref.get("found"), ref.get("compression_quality"),
               ref.get("sound_asset_compression_type"), ref.get("sound_group")))
        tiers[root] = options_block(U, sub, root,
                                    ref if ref.get("found") else None)
    lossless = tiers[SFX_LOSSLESS]
    lossy = tiers.get(SFX_LOSSY)
    lossy_twins = ("%d/3" % lossy["present"]) if lossy is not None else "skipped"
    ok = all(t["ok"] for t in tiers.values())
    # The two ACCEPT fields are conjunctive across tiers: a lossy mismatch must
    # not print True here just because the lossless half was clean.
    q_all = all(t["quality_ok"] is True for t in tiers.values())
    loop_all = all(t["loop_only_on_running"] is True for t in tiers.values())
    say("ACCEPT present=%d/3 loop_only_on_running=%s quality_matches_reference=%s "
        "lossy_twins=%s"
        % (lossless["present"], loop_all, q_all, lossy_twins))
    return {"tiers": tiers, "refs": refs, "lossy_twins": lossy_twins,
            "loop_all": loop_all, "quality_all": q_all, "ok": ok}


# ----------------------------------------------------------------------- verify
def run_verify():
    import unreal
    import w10a_common as C
    C.setup_stdout()
    R = {"started": C.iso(), "mode": "verify", "tiers": TIERS,
         "note": "read-only: the import leg was removed 2026-12-09; E8I is "
                 "w18_e8_ingest.py around the canonical ingest_audio.py"}
    say("pid=%s (fresh process)" % os.getpid())

    sub, probe = asset_api(unreal)
    R["probe"] = probe
    roots = [SFX_LOSSLESS] + ([SFX_LOSSY] if TIERS == "both" else [])
    R["directory"] = dump_directory(unreal, sub, SFX_LOSSLESS)
    if TIERS == "both":
        R["directory_lossy"] = dump_directory(unreal, sub, SFX_LOSSY)
    if sub is None:
        R["error"] = ("unreal.get_editor_subsystem(unreal.EditorAssetSubsystem) "
                      "returned None -- no read path; nothing can be verified")
        say(R["error"])
        R["options"] = {"ok": False, "tiers": {SFX_LOSSLESS: {"present": 0}},
                        "lossy_twins": "skipped", "loop_all": False,
                        "quality_all": False}
    else:
        R["options"] = accept_block(unreal, sub, roots)
    R["sources"] = check_sources()[0]
    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)

    A = R["options"]
    dump_err = ("error" in R["directory"]
                or ("error" in R.get("directory_lossy") or {}))
    if A["ok"] and not dump_err:
        verdict = "PASS"
    elif A["tiers"][SFX_LOSSLESS]["present"] > 0:
        verdict = "UNVERIFIED"
    else:
        verdict = "FAIL"
    if dump_err:
        say("directory dump error: %s"
            % (R["directory"].get("error")
               or R.get("directory_lossy", {}).get("error")))
    C.log("W18 E8 VERDICT: %s" % verdict)
    C.log("W18 E8 VERIFY DONE")
    return R


if __name__ == "__main__":
    if MODE != "verify":
        print("w18_e8_carousel.py: W18_E8_MODE=%r is not supported -- the "
              "bespoke import leg was removed on 2026-12-09. The canonical "
              "import is _staging/build/ingest_audio.py via w18_e8_ingest.py."
              % MODE)
        raise SystemExit(0)
    run_verify()
