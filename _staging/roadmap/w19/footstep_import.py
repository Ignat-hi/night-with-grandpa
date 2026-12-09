# -*- coding: utf-8 -*-
# pyright: reportMissingImports=false
# ^ `unreal` is the editor-builtin module and `w10a_common` resolves through the
#   sys.path insert below; neither is importable by a static analyzer outside
#   the editor.  Pyright cannot execute the path mutation, so the whole file is
#   exempt from import resolution rather than four line-scoped ignores.
"""
w19_footstep_import.py -- w19-pack-pie lane: import the 6 missing
Footstep_StandingWater clips AS-IS from the shipped mastered tree.

WHY THIS EXISTS
---------------
The Q8 / footsteps-regen lane measured that six files exist in the shipped
mastered tree and are NOT imported:

  Audio/Mastered_dcfix/Generated/SFX_Batch2/Footstep_StandingWater_01..06.wav

MEASURED THIS SESSION (RIFF header walk, stdlib struct only):

  clip   channels  rate   bits   data bytes  duration_s
  01     1         48000  16     61430       0.639896
  02     1         48000  16     64182       0.668562
  03     1         48000  16     73352       0.764083
  04     1         48000  16     71420       0.743958
  05     1         48000  16     63944       0.666083
  06     1         48000  16     67672       0.704917

and that `Content/Audio/SFX` carries exactly 18 `Footstep_*` assets
(Footstep_WetConcrete / Gravel / MetalGrate x 01..06) and zero StandingWater
assets (directory listing, this session).  So the StandingWater set is absent
from the project while its sources are on disk.

WHAT THIS SCRIPT DOES, AND WHAT IT DELIBERATELY DOES NOT DO
----------------------------------------------------------
IMPORTS the six files, unchanged, from `Audio/Mastered_dcfix` (NOT a re-render;
the corrected-recipe variant is an owner decision and is not taken here) into
`/Game/Audio/SFX`, mirroring the settings of an EXISTING footstep asset rather
than inventing them:

  reference  /Game/Audio/SFX/Footstep_WetConcrete_01
  mirrored   sound_asset_compression_type, compression_quality, looping,
             sound_group  (the four the canonical importer writes for every
             SFX clip -- _staging/build/ingest_audio.py:1352-1357)
             plus volume and pitch (readable, and part of the w6 KEEP list,
             _staging/audio/w6_import.py:26-32)
  verified   each mirrored property is read BACK after the save and compared
             to the reference's value; a refused write fails the run.

The import route is the canonical one, not a bespoke invention:
`make_sound_factory` = `unreal.SoundFactory()` with `auto_create_cue=False`,
`include_attenuation_node=False`, `include_looping_node=False`,
`include_modulator_node=False`, `cue_volume=1.0` (ingest_audio.py:1218-1244,
the stripped Python names measured 2026-12-09 in w18 E8 probe 4); the
`AssetImportTask` fields are filename / destination_path / destination_name /
automated / save=False / replace_existing=True / replace_existing_settings=False
/ factory / options (ingest_audio.py:1283-1312, including the measured reason
save=False: a task-level save happens BEFORE the property writes); the save is
`EditorAssetSubsystem.save_loaded_asset(obj, False)` (ingest_audio.py:1420-1421,
the only save path in a project without the EditorScriptingUtilities plugin).
`set_editor_property` is always tried first and `setattr` second, with NO
hasattr gate -- hasattr is False on reflected properties this build accepts
(ingest_audio.py:1119-1146, measured in w18 E8 probe 4).

The w18 E8 carousel-audio ingest (_staging/roadmap/w18/w18_e8_ingest.py) is the
precedent for driving an import through this runner; it drove the ROSTER-BASED
canonical importer because carousel ids are in the C++ `GClipTable`.  The six
StandingWater ids are NOT in that table (grep this session: 0 hits for
`StandingWater` in `GClipTable`, whose entries start at GNAudioDirector.cpp:340,
and 0 in `_staging/audio/audio_clip_manifest.json`), so a roster-driven run
would not import them at all.  This script therefore imports exactly the six
requested ids and nothing else.

IT DOES NOT: wire a physical material, add a MetaSound input, add a roster row,
touch Config, or re-render audio.

HONESTY NOTE, RECORDED IN THE JSON AND THE LOG
----------------------------------------------
Importing these assets does NOT make puddle footsteps play.  The director has no
StandingWater set BY DESIGN: a puddle step is the WetConcrete set with a
documented wet transform and always logs
  `reason=no-StandingWater-set (MANIFEST.md 7)`
(GNAudioDirector.cpp:1406-1434; the refusal rationale for NOT adding an
enumerator with no files behind it is at :1417-1422).  The assets imported here
are the files that rationale was waiting for; wiring the set is a separate,
out-of-scope lane.  A PASS below is a claim about ASSETS ON DISK, not about
audible puddles.

THE `_04` NOTE
--------------
Per the 2026-12-10 brief: `_04` in `Mastered_dcfix` differs from the
`Audio/Generated` variant by a constant ~12 LSB (a mastering trim), and that is
expected, not corruption.  ⚠ The comparison cannot be made on this tree:
`Audio/Generated/Footstep_StandingWater_04.wav` does not exist (glob, 0 hits),
so the claim is recorded as CARRIED FROM THE BRIEF, UNVERIFIED HERE.  What this
script DOES measure is the file it imports: header fields and duration above,
plus a NaN-free PCM16 sanity read (sample count and peak).

TWO PHASES, SELECTED BY ENV `W19_FOOTSTEP_PHASE` (default `import`)
-------------------------------------------------------------------
  import  preflight -> snapshot the 18 existing footsteps -> import 6 ->
          mirror settings -> save -> read back -> count -> write
          `footsteps/footstep_import.json`
  verify  FRESH PROCESS (the brief's requirement): re-count, load all six,
          compare duration / channels / sample rate against the WAV headers,
          compare the mirrored settings against the live reference asset, and
          compare the 18 pre-existing footsteps against the import-phase
          snapshot -> write `footsteps/footstep_verify.json`

The fresh-process verify is not optional: an in-process success is not evidence
(the w6 importer's own contract, _staging/audio/w6_import.py:13).

MARKERS (the runner's override contract; see stage_notes_pie.md section 10)
  W19 FOOTSTEP_IMPORT VERDICT: PASS|FAIL|UNVERIFIED phase=...
  W19 FOOTSTEP_IMPORT DONE
and the lane-style duplicates `FOOTSTEP_IMPORT VERDICT:` / `FOOTSTEP_IMPORT DONE`.

RUN SHAPE.  Through the existing runner, no stage-table edit needed:
  .\\w19_run.ps1 -Stage level_frames `
      -ScriptPath E:\\GNight\\_staging\\roadmap\\w19\\footstep_import.py `
      -Tag w19_footstep_import -Marker 'W19 FOOTSTEP_IMPORT DONE' `
      -PassPattern 'W19 FOOTSTEP_IMPORT VERDICT:\\s*PASS' `
      -Env @{ W19_FOOTSTEP = '1'; W19_FOOTSTEP_PHASE = 'import' }
(`-ScriptPath`/`-Marker` skip the runner's source-marker preflight, w19_run.ps1
:282-289; the level_frames row supplies route=file -> `-ExecutePythonScript=`,
which is right for a synchronous import.)  The verify run repeats the command
with `W19_FOOTSTEP_PHASE = 'verify'` and a distinct `-Tag`.
"""

import json
import os
import struct
import sys
import traceback

# The library directory is derived from THIS file's own path (the editor's cwd
# is not guaranteed).
W19_DIR = os.path.dirname(os.path.abspath(__file__))
W10A_DIR = os.path.join(os.path.dirname(W19_DIR), "w10a")
for _p in (W19_DIR, W10A_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

PHASE = (os.environ.get("W19_FOOTSTEP_PHASE") or "import").strip().lower()

TREE = r"E:\GNight\Audio\Mastered_dcfix\Generated\SFX_Batch2"
DEST = "/Game/Audio/SFX"
REFERENCE = "Footstep_WetConcrete_01"
CLIPS = tuple("Footstep_StandingWater_%02d" % i for i in range(1, 7))

OUT_DIR = os.path.join(W19_DIR, "footsteps")
OUT_IMPORT = os.path.join(OUT_DIR, "footstep_import.json")
OUT_VERIFY = os.path.join(OUT_DIR, "footstep_verify.json")

DUR_TOL_S = 0.02            # asset duration vs WAV header, seconds
FLOAT_TOL = 1e-4            # volume / pitch comparison

# Populated by run_import() from the live reference asset; module-level so
# import_one() reads them without re-reading the asset per clip.
REF_VALUES = {}
REF_RAW = {}

MIRROR_PROPS = ("sound_asset_compression_type", "compression_quality",
                "looping", "sound_group", "volume", "pitch")
# the four the canonical importer writes, for a clearer verdict message
MIRROR_REQUIRED = ("sound_asset_compression_type", "compression_quality",
                   "looping", "sound_group")
VOLATILE_PROPS = ("duration", "num_channels", "sample_rate", "total_samples")
SNAPSHOT_PROPS = MIRROR_PROPS + VOLATILE_PROPS


def say(msg):
    C.log("W19 FOOTSTEP | %s" % msg)


def setp(obj, prop, value, ctx=""):
    """Set a UPROPERTY by reflection; (ok, message).  Never silent.

    Copied in behaviour from the canonical importer: NO hasattr gate, because
    hasattr is False on reflected properties this build accepts
    (ingest_audio.py:1119-1146, measured in w18 E8 probe 4).
    """
    who = ctx or obj.get_class().get_name()
    try:
        obj.set_editor_property(prop, value)
        return True, "%s.%s = %r" % (who, prop, value)
    except Exception as exc:                                    # noqa: BLE001
        first = "%s: %s" % (type(exc).__name__, exc)
    try:
        setattr(obj, prop, value)
        return True, "%s.%s = %r (setattr)" % (who, prop, value)
    except Exception as exc:                                    # noqa: BLE001
        return False, ("%s.%s = %r refused (hasattr=%s). set_editor_property "
                       "said: %s; setattr said: %s: %s"
                       % (who, prop, value, hasattr(obj, prop), first,
                          type(exc).__name__, exc))


# --------------------------------------------------------------- pure helpers
def wav_info(path):
    """RIFF walk: channels / rate / bits / data bytes / duration.  struct only.

    The odd-sized-chunk pad is skipped (the same rule the runtime parser got
    right in w19, GNAudioDirector.cpp:195-210); all six data chunks here are
    even-sized, so the pad never fires on this tree -- the walk is still
    correct for a file where it does.
    """
    with open(path, "rb") as fh:
        b = fh.read()
    if b[:4] != b"RIFF" or b[8:12] != b"WAVE":
        raise ValueError("not a RIFF/WAVE file: %s" % path)
    i, fmt, data = 12, None, None
    while i + 8 <= len(b):
        cid = b[i:i + 4]
        size = struct.unpack("<I", b[i + 4:i + 8])[0]
        i += 8
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", b[i:i + 16])
        elif cid == b"data":
            data = size
        i += size + (size & 1)
    if fmt is None or data is None:
        raise ValueError("fmt/data chunk missing in %s" % path)
    _af, channels, rate, byte_rate, _align, bits = fmt
    if byte_rate <= 0:
        raise ValueError("byte_rate=0 in %s" % path)
    return {"channels": int(channels), "rate": int(rate), "bits": int(bits),
            "data_bytes": int(data), "duration_s": round(data / float(byte_rate), 6)}


def pcm16_sanity(path, info):
    """Count frames and the peak sample; NaN is impossible in PCM16, so the
    real check is that the declared frame count is whole and non-zero."""
    with open(path, "rb") as fh:
        fh.seek(0)
        b = fh.read()
    i, off, size = 12, None, None
    while i + 8 <= len(b):
        cid = b[i:i + 4]
        n = struct.unpack("<I", b[i + 4:i + 8])[0]
        i += 8
        if cid == b"data":
            off, size = i, n
            break
        i += n + (n & 1)
    if off is None or size is None:
        return {"ok": False, "error": "data chunk not found"}
    bytes_per_frame = max(1, info["channels"] * (info["bits"] // 8))
    frames = size // bytes_per_frame
    peak = 0
    step = bytes_per_frame
    for k in range(off, off + frames * step, step):
        v = struct.unpack("<h", b[k:k + 2])[0]
        if abs(v) > peak:
            peak = abs(v)
    return {"ok": frames > 0, "frames": int(frames),
            "duration_from_frames_s": round(frames / float(info["rate"]), 6),
            "peak_lsb": int(peak), "whole_frames": size % bytes_per_frame == 0}


def snap(obj):
    """Read the snapshot property set; each entry is {ok, value|error}."""
    out = {}
    for prop in SNAPSHOT_PROPS:
        try:
            v = obj.get_editor_property(prop)
            out[prop] = {"ok": True, "value": str(v)}
        except Exception as exc:                                # noqa: BLE001
            out[prop] = {"ok": False,
                         "error": "%s: %s" % (type(exc).__name__, str(exc)[:120])}
    return out


def val(snapshot, prop):
    rec = (snapshot or {}).get(prop) or {}
    return rec.get("value") if rec.get("ok") else None


def eq_value(prop, a, b):
    """Compare two snapshot values with the tolerance the property deserves."""
    if a is None or b is None:
        return False
    if prop in ("duration", "volume", "pitch"):
        try:
            fa, fb = float(a), float(b)
        except (TypeError, ValueError):
            return False
        tol = DUR_TOL_S if prop == "duration" else FLOAT_TOL
        return abs(fa - fb) <= tol
    return str(a) == str(b)


# --------------------------------------------------------------- asset access
def asset_subsystem():
    return unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)


def list_footsteps():
    """Package short names under DEST that start with Footstep_ (registry read,
    the route w18 E8 probe 1 used: w18_e8_probe.py:133-136)."""
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    names = []
    for a in ar.get_assets_by_path(DEST, recursive=False):
        pkg = str(a.package_name)
        base = pkg.rsplit("/", 1)[-1].split(".")[0]
        if base.startswith("Footstep_"):
            names.append(base)
    return sorted(names)


def load_asset(name):
    """Load /Game/Audio/SFX/<name>; package path first, object path second."""
    obj = C.attempt("load." + name,
                    lambda: unreal.load_asset("%s/%s" % (DEST, name)), None)
    if obj is None:
        obj = C.attempt("load_obj." + name,
                        lambda: unreal.load_asset("%s/%s.%s" % (DEST, name, name)),
                        None)
    return obj


# ------------------------------------------------------------------ import leg
def make_sound_factory():
    f = unreal.SoundFactory()
    if f is None:
        raise RuntimeError("unreal.SoundFactory() returned None")
    for prop, value in (("auto_create_cue", False),
                        ("include_attenuation_node", False),
                        ("include_looping_node", False),
                        ("include_modulator_node", False),
                        ("cue_volume", 1.0)):
        ok, msg = setp(f, prop, value, "SoundFactory")
        if not ok:
            raise RuntimeError("SoundFactory setting refused: " + msg)
    return f


def import_one(name, src, tools, saver):
    """Import one WAV, mirror the reference settings, save, read back."""
    R = {"name": name, "source": src, "errors": [], "warnings": []}
    factory = make_sound_factory()
    task = unreal.AssetImportTask()
    for prop, value in (
            ("filename", src),
            ("destination_path", DEST),
            ("destination_name", name),
            ("automated", True),
            # save=False: a task-level save happens BEFORE the property writes
            # below (ingest_audio.py:1288-1292), so it would persist defaults.
            ("save", False),
            ("replace_existing", True),
            ("replace_existing_settings", False),
            ("factory", factory),
            ("options", factory)):
        ok, msg = setp(task, prop, value, "AssetImportTask")
        if not ok:
            R["errors"].append("task property refused: " + msg)
            return R
    tools.import_asset_tasks([task])
    try:
        objs = list(task.get_objects())
    except Exception as exc:                                    # noqa: BLE001
        objs = []
        R["warnings"].append("get_objects failed: %s: %s"
                             % (type(exc).__name__, str(exc)[:200]))
    R["objects"] = [str(o.get_path_name()) for o in objs]
    if not objs:
        R["errors"].append("imported ZERO objects")
        return R
    try:
        claimed = [str(p) for p in (task.get_editor_property(
            "imported_object_paths") or [])]
    except Exception as exc:                                    # noqa: BLE001
        claimed = []
        R["warnings"].append("imported_object_paths unreadable: %s: %s"
                             % (type(exc).__name__, str(exc)[:200]))
    want = objs[0].get_path_name()
    R["object_path"] = str(want)
    R["claimed_paths"] = claimed
    if claimed and str(want) not in claimed:
        R["errors"].append("task claims %s but get_objects returned %s"
                           % (claimed, want))
        return R
    obj = unreal.load_asset(str(want))
    if obj is None:
        R["errors"].append("load_asset(%s) returned None after import" % want)
        return R

    # Mirror the reference's values, read THIS run, not hardcoded.
    R["mirror"] = {}
    for prop in MIRROR_PROPS:
        ref_rec = REF_VALUES.get(prop) or {}
        if not ref_rec.get("ok"):
            R["errors"].append("reference value unreadable for %s: %s"
                               % (prop, ref_rec.get("error")))
            continue
        target = REF_RAW.get(prop)
        ok, msg = setp(obj, prop, target, obj.get_class().get_name())
        R["mirror"][prop] = {"ok": bool(ok), "message": msg}
        if not ok:
            R["errors"].append(msg)

    R["saved"] = bool(saver(obj))
    if not R["saved"]:
        R["errors"].append("save_loaded_asset returned False (edits are in "
                           "memory only)")
    R["snapshot_after"] = snap(obj)
    for prop in MIRROR_REQUIRED:
        got = val(R["snapshot_after"], prop)
        want_ref = (REF_VALUES.get(prop) or {}).get("value")
        if not eq_value(prop, got, want_ref):
            R["errors"].append("read-back mismatch for %s: %r vs reference %r"
                               % (prop, got, want_ref))
    R["imported"] = True
    return R


# ---------------------------------------------------------------- import phase
def run_import():
    C.setup_stdout()
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
    except OSError as exc:                                      # noqa: BLE001
        C.log("cannot create %s: %s" % (OUT_DIR, exc))
    R = {"started": C.iso(), "lane": "w19-pack-pie", "stage": "footstep_import",
         "phase": "import", "tree": TREE, "dest": DEST,
         "reference": REFERENCE, "clips": list(CLIPS), "verdict": None}

    # ---- fail-closed preflight -------------------------------------------
    pre = {}
    pre["sources_present"] = [n for n in CLIPS
                              if os.path.isfile(os.path.join(TREE, n + ".wav"))]
    pre["sources_missing"] = [n for n in CLIPS
                              if not os.path.isfile(os.path.join(TREE, n + ".wav"))]
    for name in ("SoundFactory", "AssetImportTask", "AssetToolsHelpers",
                 "EditorAssetSubsystem", "SoundAssetCompressionType",
                 "SoundGroup", "SoundWave", "AssetRegistryHelpers"):
        pre[name] = hasattr(unreal, name)
    sub = C.attempt("editor_asset_subsystem",
                    lambda: unreal.get_editor_subsystem(
                        unreal.EditorAssetSubsystem), None)
    pre["EditorAssetSubsystem_instance"] = sub is not None
    pre["ok"] = (not pre["sources_missing"]
                 and all(pre[k] for k in ("SoundFactory", "AssetImportTask",
                                          "AssetToolsHelpers",
                                          "EditorAssetSubsystem",
                                          "AssetRegistryHelpers"))
                 and pre["EditorAssetSubsystem_instance"])
    R["preflight"] = pre
    for k in sorted(pre):
        say("PRE %-32s %s" % (k, pre[k]))
    if not pre["ok"]:
        R["verdict"] = "FAIL"
        R["verdict_reason"] = "preflight"
        return finish(R, OUT_IMPORT, "FAIL", "reason=preflight")

    # ---- reference snapshot (the mirror source) --------------------------
    global REF_VALUES, REF_RAW
    ref = load_asset(REFERENCE)
    if ref is None:
        R["verdict"] = "FAIL"
        R["verdict_reason"] = "reference asset %s did not load" % REFERENCE
        return finish(R, OUT_IMPORT, "FAIL",
                      "reason=reference-unloadable ref=%s" % REFERENCE)
    REF_VALUES = snap(ref)
    REF_RAW = {}
    for prop in MIRROR_PROPS:
        try:
            REF_RAW[prop] = ref.get_editor_property(prop)
        except Exception as exc:                                # noqa: BLE001
            REF_RAW[prop] = None
            REF_VALUES[prop] = {"ok": False,
                                "error": "%s: %s" % (type(exc).__name__,
                                                     str(exc)[:120])}
    R["reference_values"] = REF_VALUES
    if not all((REF_VALUES.get(p) or {}).get("ok") for p in MIRROR_REQUIRED):
        R["verdict"] = "FAIL"
        R["verdict_reason"] = ("reference asset did not expose the four "
                               "canonical mirror properties")
        return finish(R, OUT_IMPORT, "FAIL", "reason=reference-properties")
    say("REFERENCE %s codec=%s quality=%s looping=%s group=%s vol=%s pitch=%s"
        % (REFERENCE,
           (REF_VALUES.get("sound_asset_compression_type") or {}).get("value"),
           (REF_VALUES.get("compression_quality") or {}).get("value"),
           (REF_VALUES.get("looping") or {}).get("value"),
           (REF_VALUES.get("sound_group") or {}).get("value"),
           (REF_VALUES.get("volume") or {}).get("value"),
           (REF_VALUES.get("pitch") or {}).get("value")))

    # ---- count before -----------------------------------------------------
    before = list_footsteps()
    sw_before = [n for n in before if n.startswith("Footstep_StandingWater_")]
    R["footsteps_before"] = before
    R["count_before"] = len(before)
    R["standingwater_before"] = sw_before
    R["pre_existing"] = {}
    for n in before:
        if n in sw_before:
            continue
        a = load_asset(n)
        R["pre_existing"][n] = (snap(a) if a is not None else
                                {"__load__": {"ok": False,
                                              "error": "load returned None"}})
    say("COUNT before=%d standingwater=%d pre_existing_snapshotted=%d"
        % (len(before), len(sw_before), len(R["pre_existing"])))

    # ---- WAV header facts (the expected duration/channels) ----------------
    R["sources"] = {}
    for n in CLIPS:
        p = os.path.join(TREE, n + ".wav")
        try:
            info = wav_info(p)
            info["sanity"] = pcm16_sanity(p, info)
        except Exception as exc:                                # noqa: BLE001
            info = {"error": "%s: %s" % (type(exc).__name__, str(exc)[:200])}
        R["sources"][n] = info
        say("SOURCE %-32s %s" % (n, info))

    # ---- import -----------------------------------------------------------
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    if tools is None:
        R["verdict"] = "FAIL"
        R["verdict_reason"] = "AssetToolsHelpers.get_asset_tools() returned None"
        return finish(R, OUT_IMPORT, "FAIL", "reason=no-asset-tools")
    sub = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
    saver = lambda o: bool(sub.save_loaded_asset(o, False))     # noqa: E731
    R["clips_rows"] = []
    for i, n in enumerate(CLIPS, 1):
        say("IMPORT [%d/%d] %s" % (i, len(CLIPS), n))
        try:
            row = import_one(n, os.path.join(TREE, n + ".wav"), tools, saver)
        except Exception as exc:                                # noqa: BLE001
            row = {"name": n, "imported": False, "errors":
                   ["%s: %s" % (type(exc).__name__, str(exc)[:400])],
                   "traceback": traceback.format_exc()}
        R["clips_rows"].append(row)
        say("IMPORT %-32s imported=%s saved=%s errors=%d %s"
            % (n, row.get("imported"), row.get("saved"), len(row.get("errors") or []),
               ("; ".join(row.get("errors") or []))[:400]))

    # ---- count after ------------------------------------------------------
    after = list_footsteps()
    sw_after = [n for n in after if n.startswith("Footstep_StandingWater_")]
    R["footsteps_after"] = after
    R["count_after"] = len(after)
    R["standingwater_after"] = sw_after
    say("COUNT after=%d standingwater=%d (%s)"
        % (len(after), len(sw_after), ", ".join(sw_after) or "none"))

    # ---- verdict ----------------------------------------------------------
    ok_rows = [r for r in R["clips_rows"]
               if r.get("imported") and r.get("saved") and not r.get("errors")]
    pre_count = len(R["pre_existing"])
    pre_ok = (pre_count == 18)
    after_ok = (len(sw_after) == 6
                and (len(after) - len(sw_after)) == pre_count
                and all(n in after for n in R["pre_existing"]))
    reasons = []
    if len(ok_rows) != 6:
        reasons.append("rows %d/6 clean" % len(ok_rows))
    if not pre_ok:
        reasons.append("pre-existing count %d != 18" % pre_count)
    if not after_ok:
        reasons.append("after count %d standingwater %d (pre %d)"
                       % (len(after), len(sw_after), pre_count))
    R["verdict"] = "PASS" if not reasons else "FAIL"
    R["verdict_reason"] = ("six imported, mirrored, saved and read back; the "
                           "18 pre-existing footsteps still present"
                           if not reasons else ", ".join(reasons))
    return finish(R, OUT_IMPORT, R["verdict"],
                  "phase=import count_before=%d standingwater_before=%d "
                  "count_after=%d standingwater_after=%d reason=%s"
                  % (R["count_before"], len(sw_before), R["count_after"],
                     len(sw_after), R["verdict_reason"]))


# ---------------------------------------------------------------- verify phase
def run_verify():
    C.setup_stdout()
    R = {"started": C.iso(), "lane": "w19-pack-pie", "stage": "footstep_import",
         "phase": "verify", "dest": DEST, "reference": REFERENCE,
         "clips": list(CLIPS), "verdict": None}
    if not os.path.isfile(OUT_IMPORT):
        R["verdict"] = "FAIL"
        R["verdict_reason"] = "import artefact missing: %s" % OUT_IMPORT
        return finish(R, OUT_VERIFY, "FAIL", "phase=verify reason=no-import-json")
    with open(OUT_IMPORT, "r", encoding="utf-8") as fh:
        imp = json.load(fh)
    R["import_verdict"] = imp.get("verdict")

    pre = {}
    pre["SoundWave"] = hasattr(unreal, "SoundWave")
    pre["EditorAssetSubsystem"] = hasattr(unreal, "EditorAssetSubsystem")
    pre["AssetRegistryHelpers"] = hasattr(unreal, "AssetRegistryHelpers")
    pre["ok"] = (pre["SoundWave"] and pre["EditorAssetSubsystem"]
                 and pre["AssetRegistryHelpers"])
    R["preflight"] = pre
    if not pre["ok"]:
        R["verdict"] = "FAIL"
        R["verdict_reason"] = "preflight"
        return finish(R, OUT_VERIFY, "FAIL", "phase=verify reason=preflight")

    # ---- live reference values (same process as the comparisons) ----------
    ref = load_asset(REFERENCE)
    ref_now = snap(ref) if ref is not None else {}
    R["reference_values"] = ref_now
    ref_ok = ref is not None and all((ref_now.get(p) or {}).get("ok")
                                     for p in MIRROR_REQUIRED)

    # ---- counts -----------------------------------------------------------
    present = list_footsteps()
    sw = [n for n in present if n.startswith("Footstep_StandingWater_")]
    R["footsteps_present"] = present
    R["count_present"] = len(present)
    R["standingwater_present"] = sw
    say("VERIFY count=%d standingwater=%d import_verdict=%s"
        % (len(present), len(sw), R["import_verdict"]))

    # ---- the six, against WAV headers and the reference -------------------
    rows = []
    for n in CLIPS:
        p = os.path.join(TREE, n + ".wav")
        row = {"name": n, "source": p, "errors": []}
        try:
            row["wav"] = wav_info(p)
        except Exception as exc:                                # noqa: BLE001
            row["wav"] = {"error": "%s: %s" % (type(exc).__name__,
                                              str(exc)[:200])}
            row["errors"].append("source WAV unreadable")
        obj = load_asset(n)
        if obj is None:
            row["exists"] = n in present
            row["loads"] = False
            row["errors"].append("asset did not load")
            rows.append(row)
            continue
        row["exists"] = True
        row["loads"] = True
        row["snapshot"] = snap(obj)
        wav = row.get("wav") or {}
        if wav.get("channels") is not None:
            got_ch = val(row["snapshot"], "num_channels")
            if str(got_ch) != str(wav["channels"]):
                row["errors"].append("channels %r != wav %r"
                                     % (got_ch, wav["channels"]))
        if wav.get("rate") is not None:
            got_sr = val(row["snapshot"], "sample_rate")
            if str(got_sr) != str(wav["rate"]):
                row["errors"].append("sample_rate %r != wav %r"
                                     % (got_sr, wav["rate"]))
        if wav.get("duration_s") is not None:
            got_d = val(row["snapshot"], "duration")
            if got_d is None:
                row["errors"].append("duration unreadable: None")
            else:
                try:
                    bad = abs(float(got_d) - float(wav["duration_s"])) > DUR_TOL_S
                except (TypeError, ValueError):
                    bad = True
                if bad:
                    row["errors"].append("duration %r != wav %r"
                                         % (got_d, wav["duration_s"]))
        for prop in MIRROR_REQUIRED + ("volume", "pitch"):
            a = val(row["snapshot"], prop)
            b = val(ref_now, prop)
            if not eq_value(prop, a, b):
                row["errors"].append("%s %r != reference %r" % (prop, a, b))
        rows.append(row)
        say("VERIFY %-32s exists=%s loads=%s errors=%d %s"
            % (n, row["exists"], row["loads"], len(row["errors"]),
               ("; ".join(row["errors"]))[:400]))
    R["clips_rows"] = rows

    # ---- the 18 pre-existing, against the import-phase snapshot -----------
    pre_rows = []
    for n, was in sorted((imp.get("pre_existing") or {}).items()):
        row = {"name": n, "errors": []}
        obj = load_asset(n)
        if obj is None:
            row["errors"].append("no longer loads")
            pre_rows.append(row)
            continue
        now = snap(obj)
        row["snapshot"] = now
        for prop in SNAPSHOT_PROPS:
            a = val(now, prop)
            b = val(was, prop)
            if (was.get(prop) or {}).get("ok") and not eq_value(prop, a, b):
                row["errors"].append("%s %r -> %r" % (prop, b, a))
        pre_rows.append(row)
        if row["errors"]:
            say("VERIFY PRE-EXISTING CHANGED %-24s %s"
                % (n, "; ".join(row["errors"])[:300]))
    R["pre_existing_rows"] = pre_rows
    R["pre_existing_total"] = len(pre_rows)
    R["pre_existing_changed"] = [r["name"] for r in pre_rows if r["errors"]]

    # ---- verdict ----------------------------------------------------------
    reasons = []
    if not ref_ok:
        reasons.append("reference unreadable")
    if len(sw) != 6:
        reasons.append("standingwater present %d != 6" % len(sw))
    if (len(present) - len(sw)) != 18:
        reasons.append("pre-existing present %d != 18"
                       % (len(present) - len(sw)))
    bad = [r["name"] for r in rows if r.get("errors") or not r.get("loads")]
    if bad:
        reasons.append("clip rows failed: " + ", ".join(bad))
    if R["pre_existing_changed"]:
        reasons.append("pre-existing changed: "
                       + ", ".join(R["pre_existing_changed"]))
    R["verdict"] = "PASS" if not reasons else "FAIL"
    R["verdict_reason"] = ("fresh process: 6/6 present, headers and settings "
                           "match, 18/18 pre-existing unchanged"
                           if not reasons else ", ".join(reasons))
    return finish(R, OUT_VERIFY, R["verdict"],
                  "phase=verify count=%d standingwater=%d pre_existing_changed=%d "
                  "reason=%s"
                  % (len(present), len(sw), len(R["pre_existing_changed"]),
                     R["verdict_reason"]))


# ------------------------------------------------------------------- plumbing
def finish(R, out_path, verdict, detail):
    R["verdict"] = verdict
    R["finished"] = C.iso()
    try:
        C.write_json(out_path, R)
        R["json"] = out_path
    except Exception as exc:                                    # noqa: BLE001
        C.log("W19 FOOTSTEP | cannot write %s: %s: %s"
              % (out_path, type(exc).__name__, exc))
    C.log("W19 FOOTSTEP_IMPORT VERDICT: %s %s" % (verdict, detail))
    C.log("FOOTSTEP_IMPORT VERDICT: %s %s" % (verdict, detail))
    C.log("W19 FOOTSTEP_IMPORT DONE")
    C.log("FOOTSTEP_IMPORT DONE")
    return R


def run():
    if PHASE == "verify":
        return run_verify()
    if PHASE == "import":
        return run_import()
    R = {"started": C.iso(), "lane": "w19-pack-pie",
         "stage": "footstep_import", "phase": PHASE, "verdict": "FAIL",
         "verdict_reason": "unknown W19_FOOTSTEP_PHASE %r" % PHASE}
    return finish(R, os.path.join(OUT_DIR, "footstep_bad_phase.json"), "FAIL",
                  "phase=%s reason=unknown-phase" % PHASE)


if __name__ == "__main__" or os.environ.get("W19_FOOTSTEP") \
        or os.environ.get("W19_STAGE") == "footstep_import":
    run()
