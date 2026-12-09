# -*- coding: utf-8 -*-
r"""
ingest_audio.py -- get the 61 non-voice clips INTO the Unreal project as
SoundWave assets, in two mirrored content roots, with a dry run that imports
nothing.

==============================================================================
WHY A NEW FILE AND NOT AN EXTENSION OF ingest_assets.py
==============================================================================
`ingest_assets.py` (52 KB, 1234 lines) requires `import unreal` at MODULE
SCOPE and raises SystemExit if it is missing (ingest_assets.py:38-44).  That is
correct for that script -- every job it does is an editor operation -- and it is
the reason it CANNOT be used for the validation half of this task: the
validation is exactly the part that must be runnable from a bare interpreter
with numpy and no editor, because the editor is a single shared resource and the
AGENTS.md rules say one agent owns it per wave.

Splitting it also keeps the two lanes' blast radius separate.  `ingest_assets.py`
owns the /Game/Art tree (textures + meshes).  This file owns /Game/Audio and
/Game/Audio_Lossy.  Editing an unrelated 1200-line script to add a second
content root and a WAV parser is how one agent breaks another agent's ingest.

==============================================================================
THE ONE ENGINE FACT THAT DETERMINES THE WHOLE DESIGN
==============================================================================
`USoundWave::CompressionQuality` is read at IMPORT/COOK time, not at runtime
(Config/DefaultEngine.ini:640, and the same conclusion at
GNGameUserSettings.h:917-921).  So a "lossy" tier cannot be a settings toggle:
it has to be a SECOND IMPORT of the same masters under a SECOND content root,
with the same package name, so the runtime can swap one for the other by path.

The rule the C++ already implements is "same package name, different root"
(GNGameUserSettings.cpp:326-327, `RightChop` at :2375).  This script honours it
exactly:

    /Game/Audio/SFX/Foo        <->  /Game/Audio_Lossy/SFX/Foo
    /Game/Audio/Music/Foo      <->  /Game/Audio_Lossy/Music/Foo

and the two trees are byte-for-byte mirrored in everything except the codec.

==============================================================================
CORRECTION TO THE BRIEF: THERE IS NO `OGG` CODEC IN UE 5.8
==============================================================================
The brief, GNGameUserSettings.h:931 and the runtime log string at
GNGameUserSettings.cpp:2238 all say the lossy tier should be
"SoundAssetCompressionType=OGG".  That is not possible in 5.8.

  ESoundAssetCompressionType is declared at SoundWave.h:347-372 and has exactly
  seven members: BinkAudio, ADPCM, PCM, Opus, PlatformSpecific, ProjectDefined,
  RADAudio.  There is no OGG.  OGG was removed as a per-asset codec in UE 5.5 and
  replaced by Opus.

  OGG is still a real encoder in this install
  (Engine/Source/Developer/AudioFormatOgg, NAME_OGG at AudioFormatOgg.cpp:25,
  and `+AllWaveFormats=OGG` at BaseEngine.ini:1780) but it is only reachable as
  a PLATFORM encoding format (`[AudioPlatformSettings_*] StagingFormat`), never
  as a per-asset `SoundAssetCompressionType`.

  Verified present and loadable in this editor build:
    Engine/Binaries/Win64/UnrealEditor-AudioFormatOpus.dll
    Engine/Binaries/Win64/UnrealEditor-AudioFormatOgg.dll
    Engine/Binaries/Win64/UnrealEditor-AudioFormatADPCM.dll

So the default here is OPUS, and `--lossy-codec` can be set to ADPCM or PCM.
The C++ string is stale and belongs to whoever owns that file; this script does
not touch it.

==============================================================================
CompressionQuality DIRECTION -- AND A CORRECTION TO THE BRIEF'S PREMISE
==============================================================================
SoundWave.h:427, verbatim:

    "Platform agnostic compression quality. 1..100 with 1 being best
     compression and 100 being best quality. ADPCM and PCM sound asset
     compression types ignore this parameter."

So 100 = best quality (biggest file), 1 = smallest. This script writes 100.

The brief says "the project's own ini comment has this INVERTED and is wrong".
It is not.  Config/DefaultEngine.ini:625-637 carries a dated self-correction:

    ; CORRECTION 2026-09-28: the previous revision of this line read
    ; "1 = BEST QUALITY". That was BACKWARDS. The engine is the authority...

GNGameUserSettings.h:933-935 still repeats the stale claim and blames the Config
lane for it. The ini is right; the header comment is the stale one. Not this
file's to fix -- reported.

==============================================================================
SOURCES: WHICH FILE ACTUALLY GETS IMPORTED
==============================================================================
SFX lane   Audio/Generated/*.wav                 49 files, 48 kHz/16-bit/mono
Music      Audio/Music/PCM16/*.wav               12 files, 48 kHz/16-bit/stereo
  fallback Audio/Music/*.wav                     24-bit masters, engine-converted

The PCM16 lane is preferred for three measured reasons, not taste:
  1. USoundFactory hard-requires 16 bits and reaches 24-bit only through
     libsndfile: `check(*WaveInfo.pBitsPerSample == 16)` at SoundFactory.cpp:426,
     with the conversion at :392-415 inside `#if WITH_SNDFILE_IO` (:394).
  2. GNAudioDirector already prefers PCM16 when it exists
     (GNAudioDirector.cpp:1747-1772), so disk-loading and asset-loading would
     then agree sample-for-sample and an A/B between the two paths is meaningful.
  3. The PCM16 set is TP-limited to -4.5 dBTP
     (Audio/Music/_build/_delivery.json, `delivered_true_peak_dbtp: -4.5` on
     every file), which is the REAPER master ceiling the project actually mixes
     to (GNGameUserSettings.cpp:1855-1856).  The 24-bit masters are the five
     files Research/audio_coverage_gap_2026-09-28.md §3b flagged at 0.00 dBFS.
     Importing the masters would ship content 4 dB over the project's own
     ceiling into a set the mixer cannot clip.

Audio/Music/LOSSY_TIER_OGG/*.ogg is deliberately NOT used.  FWaveModInfo only
accepts PCM / ADPCM / DVI_ADPCM / IEEE_FLOAT / OODLE_WAVE, so the SoundWave
importer cannot read .ogg at all -- recorded in the music lane's own manifest
(MUSIC_MANIFEST.md:180-186).  Those files are an ffmpeg reference render with a
different encoder, useful only as an A/B target.

==============================================================================
THE CLIP TABLE IS PARSED OUT OF THE C++, NEVER HAND-COPIED
==============================================================================
`GClipTable` at GNAudioDirector.cpp:250-330 is the authority for clip id, lane
and the bLooped flag.  Duplicating 61 rows by hand is a drift bug waiting to
happen, so this script regexes the table out of the .cpp at run time and REFUSES
to plan if the parse does not yield exactly the expected shape.  The resulting
counts are re-derived on every dry run, so a C++ edit shows up here as a changed
count rather than as a silently missing asset.

==============================================================================
VALIDATION THRESHOLDS -- what is a REFUSAL and what is a WARNING
==============================================================================
REFUSE (the file is not imported, and the reason is printed):
  * not RIFF/WAVE, or no fmt chunk, or no data chunk
  * wFormatTag not 1 (PCM) / 0xFFFE (extensible)
  * bit depth not 16 or 24
  * sample rate != 48000            (the project is 48 kHz end to end:
                                      DefaultEngine.ini:23, :653)
  * channels not 1 or 2             (7.1.4 is impossible here -- the engine caps
                                      a SoundWave at SPEAKER_Count = 8 and the
                                      hardware box is 7.1; GNAudioDirector.cpp:179
                                      refuses > 8 ch and :1806 reports it)
  * zero frames, or duration < 0.05 s, or duration > 300 s
  * digital silence: any channel with peak = -inf, or peak <= -80 dBFS
  * effectively-silent: RMS <= -80 dBFS while peak is above it
  * hard clipping: >= 0.1 % of samples at or within 1 LSB of full scale
  * inter-sample clipping: true peak > +0.5 dBTP

WARN (imported, reported, never blocks):
  * any sample at full scale (below the 0.1 % refusal line)
  * true peak above the project's own -1.5 dBTP SFX policy
  * crest factor > 45 dB
  * lane/channel mismatch (a stereo file in the SFX lane, or mono in Music)
  * one-shot longer than 30 s, music shorter than 5 s
  * an SFX bed whose loop seam fails the lane's own regression-tested criterion
  * the 24-bit master was used because no PCM16 copy exists
  * exact-duplicate channels (mono filed as stereo)

  The loop test is the SFX lane's own rule, not one invented here
  (Audio/Generated/MANIFEST.md:30-32): the seam step must not exceed the file's
  OWN 99.9th-percentile interior step.  An absolute dB limit fails a broadband
  rain bed and passes a smooth hum, which is exactly why the lane rejected it.

==============================================================================
EVERY unreal.* CALL USED, WITH ITS 5.8 SOURCE
==============================================================================
  unreal.SoundFactory                     SoundFactory.h:26
      b_auto_create_cue                   SoundFactory.h:32   (set False: a
                                          SoundCue per clip is content nobody
                                          asked for)
      b_include_attenuation_node          SoundFactory.h:36   (False)
      b_include_looping_node              SoundFactory.h:40   (False: the
                                          DIRECTOR loops, and a looping node
                                          would double-loop)
  unreal.AssetImportTask                  AssetImportTask.h:25
      filename / destination_path / destination_name / automated / save
      replace_existing / replace_existing_settings / options
  unreal.AssetToolsHelpers.get_asset_tools()   IAssetTools.h:892,:898
      .import_asset_tasks([...])          IAssetTools.h:542
  unreal.SoundAssetCompressionType        SoundWave.h:347-372   (BINK_AUDIO,
                                          ADPCM, PCM, OPUS, PLATFORM_SPECIFIC,
                                          PROJECT_DEFINED, RADAUDIO)
  unreal.SoundGroup                       SoundGroups.h:9-38    (DEFAULT=0,
                                          EFFECTS=1, UI=2, MUSIC=3, VOICE=4)
  USoundWave.SoundAssetCompressionType    SoundWave.h:467-468
  USoundWave.CompressionQuality           SoundWave.h:428-429  (PRIVATE member;
                                          reflection does not care, but see the
                                          refusal path in setp())
  USoundWave.bLooping                    SoundWave.h:450-451
  USoundWave.SoundGroup                  SoundWave.h:446-447
  unreal.EditorAssetSubsystem             EditorAssetSubsystem.h:37-38
      .save_loaded_asset(obj, only_if_dirty)   EditorAssetSubsystem.h:277
      reached through unreal.get_editor_subsystem() --
      EditorSubsystemBlueprintLibrary.h:16
      *** CORE UnrealEd.  NOT the EditorScriptingUtilities plugin, which is
      EnabledByDefault:false and absent from NightWithGrandpa.uproject:16-77.
      That is why this file has a save path at all: EditorAssetLibrary would
      have been the usual answer and it does not exist here. ***

THE SAVE ORDER MATTERS and is the reason `save` is False on the task:
USoundFactory never reads CompressionQuality from a template during an
automated import -- the template path is Content-Browser-selection-only
(SoundFactory.cpp:896-901) and `AutomatedImportSettings` is honoured by
TextureFactory and CSVImportFactory only.  So the codec/quality/loop/group must
be written onto the asset AFTER the import, and the package saved after that, or
they are lost.  That is the whole reason this is not a one-line task setup.

==============================================================================
RUN
==============================================================================
  # dry run: validates all 61 + plans both tiers, imports NOTHING
  E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\ingest_audio.py --dry-run

  # real import: must be INSIDE the editor, refuses to run outside it
  E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\ingest_audio.py --execute
    or, from the editor's Python console:
      exec(open(r"E:\GNight\_staging\build\ingest_audio.py").read())
      main(mode="execute")
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import sys
import time
import traceback

# ---------------------------------------------------------------------------
# 0.  CONSTANTS
# ---------------------------------------------------------------------------

PROJECT = r"E:\GNight"
BUILD_DIR = os.path.join(PROJECT, "_staging", "build")
STAGING_AUDIO = os.path.join(PROJECT, "_staging", "audio")
RESEARCH = os.path.join(PROJECT, "Research")

AUDIO_GENERATED = os.path.join(PROJECT, "Audio", "Generated")
AUDIO_MUSIC = os.path.join(PROJECT, "Audio", "Music")
AUDIO_MUSIC_PCM16 = os.path.join(AUDIO_MUSIC, "PCM16")
AUDIO_VOICE = os.path.join(PROJECT, "Audio", "Voice")

# The C++ file is READ, never written. It is the authority for the clip table.
CLIP_TABLE_CPP = os.path.join(PROJECT, "Source", "GrandpaNight", "GNAudioDirector.cpp")

# MODE -- LOAD-BEARING, NOT COSMETIC
#
# This script imports 61 SoundWave assets into /Game/Audio and /Game/Audio_Lossy.
# The switch that decides whether to do that must be one that actually arrives.
#
# It did not.  Until now the ONLY write switch was the --execute flag, and under
# Tools > Execute Python Script... (equivalently -ExecutePythonScript=<file>) UE
# forwards NEITHER trailing command-line arguments NOR the environment block into
# the script's process.  sys.argv there is Unreal's own command line, so
# --execute is never present and the import could not be requested that way at
# all -- while a bare argparse.parse_args() on UE's tokens raised and exited 2.
# Neither outcome is a working interface.
#
# The constant is the only channel that reliably arrives, and DRY is the default,
# so forgetting to set it means "import nothing", never "import everything".
# Set MODE = "REAL" for a real import.  The --execute flag is still honoured for
# standalone use, but it can no longer ALONE authorise a write under the editor.
# Same convention as setup_rain.py, setup_cloak_cloth.py, rebuild_physics.py.
MODE = "DRY"

# Content roots. The lossy root is a LITERAL, and IsPathUnderAudioRoot()
# (GNGameUserSettings.cpp:2061-2076) is separator-aware precisely because
# "/Game/Audio" is a plain prefix of "/Game/Audio_Lossy".
ROOT_LOSSLESS = "/Game/Audio"
ROOT_LOSSY = "/Game/Audio_Lossy"
SUBDIR = {"Generated": "SFX", "Music": "Music"}

# Lane -> source directory. Music prefers the 16-bit delivery.
LANE_DIRS = {
    "Generated": (AUDIO_GENERATED, None),
    "Music": (AUDIO_MUSIC, AUDIO_MUSIC_PCM16),
}

# Import contract per lane/tier. SoundGroup mirrors what GNAudioDirector assigns
# to its procedural waves at GNAudioDirector.cpp:1532-1534 and :1548-1550, so an
# asset-loaded cue lands on the same bus a disk-loaded one does.
#
# MEASURED 2026-12-09 (w18 E8 probe 3, log w18_e8_probe3_20261209-102311Z.log
# .copy:2852/2864/2868): the 5.9 Python glue UPPER-CASES this plain enum's
# enumerators -- the members are SOUNDGROUP_DEFAULT/EFFECTS/UI/MUSIC/VOICE.
# The C++ spelling (SOUNDGROUP_Effects, SoundGroups.h:12-16) does NOT exist in
# Python and neither does the DisplayName ("Effects"): E8I attempt 2 tried
# "EFFECTS" and was refused with "unreal.SoundGroup has none of ['EFFECTS']".
# The tuple is ordered measured-first, C++-source spelling second; the first
# two entries of SOUNDGROUP_BY_LANE remain the LOGICAL bus names (stable, they
# are what the manifest JSON records), SOUNDGROUP_PY is the reflection bridge.
SOUNDGROUP_BY_LANE = {"Generated": "EFFECTS", "Music": "MUSIC"}
SOUNDGROUP_PY = {
    "EFFECTS": ("SOUNDGROUP_EFFECTS", "SOUNDGROUP_Effects"),
    "MUSIC": ("SOUNDGROUP_MUSIC", "SOUNDGROUP_Music"),
}
LOSSY_DEFAULT_CODEC = "OPUS"        # see the header: OGG is not a member
LOSSY_DEFAULT_QUALITY = 100         # SoundWave.h:427 -- 100 is BEST quality
LOSSY_CODEC_CHOICES = ("OPUS", "ADPCM", "PCM", "PLATFORM_SPECIFIC", "BINK_AUDIO")

# Refusal / warning gates. Named so the report can print the number it used.
TARGET_SR = 48000
MIN_DUR_S = 0.05
MAX_DUR_S = 300.0
SILENCE_PEAK_DBFS = -80.0
SILENCE_RMS_DBFS = -80.0
CLIP_HARD_FRACTION = 0.001          # 0.1 % of samples at full scale
CLIP_WARN_FRACTION = 0.0            # any full-scale sample at all
TRUE_PEAK_REFUSE_DBTP = 0.5
TRUE_PEAK_WARN_DBTP = -1.0          # the SFX lane's own -1.5 dBTP policy
CREST_WARN_DB = 45.0
ONESHOT_WARN_MAX_S = 30.0
MUSIC_WARN_MIN_S = 5.0
SEAM_PCTL = 99.9

REPORT_TXT = os.path.join(STAGING_AUDIO, "audio_ingest_dryrun.txt")
REPORT_JSON = os.path.join(STAGING_AUDIO, "audio_ingest_plan.json")
MANIFEST_JSON = os.path.join(STAGING_AUDIO, "audio_clip_manifest.json")
MANIFEST_CPP = os.path.join(STAGING_AUDIO, "audio_clip_manifest_cpp.txt")

LINES: list[str] = []
WARNINGS: list[str] = []
NOTES: list[str] = []
REFUSALS: list[dict] = []
CAPS: dict[str, str] = {}


# ---------------------------------------------------------------------------
# 1.  OUTPUT PLUMBING
# ---------------------------------------------------------------------------

def say(msg=""):
    LINES.append(str(msg))
    print(str(msg), flush=True)


def warn(msg):
    WARNINGS.append(str(msg))
    say("  WARN   " + str(msg))


def note(msg):
    NOTES.append(str(msg))
    say("  NOTE   " + str(msg))


def refuse(where, reason, detail=None):
    row = {"where": where, "reason": reason}
    if detail:
        row["detail"] = detail
    REFUSALS.append(row)
    say("  REFUSE %s :: %s" % (where, reason))
    if detail:
        say("         %s" % detail)


class IngestError(RuntimeError):
    """An assumption in this script that turned out to be wrong."""


# ---------------------------------------------------------------------------
# 2.  MEASUREMENT
# ---------------------------------------------------------------------------
# True peak is NOT reimplemented here.  _staging/audio/measure_audio.py already
# carries an exact bandlimited FFT true-peak with a 3-case self-test that
# aborts rather than publishing wrong numbers (measure_audio.py:110-141), and
# re-deriving it would be exactly the duplication GNAudioDirector.cpp:43-54
# documents.  If that module cannot be imported, sample peak still works and the
# loss is reported as a warning -- never as a silent downgrade.

_TP_OK = False


def _load_true_peak():
    global _TP_OK
    if _TP_OK:
        return True
    try:
        if STAGING_AUDIO not in sys.path:
            sys.path.insert(0, STAGING_AUDIO)
        import measure_audio                                   # noqa: F401
        measure_audio.selfcheck()                              # raises on failure
        say("  true-peak: reused _staging/audio/measure_audio.py "
            "(3/3 self-test cases PASS)")
        _TP_OK = True
    except Exception as exc:                                    # noqa: BLE001
        warn("true peak NOT measured (%s: %s). Sample peak is still "
             "checked; the inter-sample clipping refusal is therefore OFF and "
             "the report says so. Do not read a clean result as a clean file."
             % (type(exc).__name__, exc))
    return _TP_OK


def dbfs(x):
    import math
    if x is None or x <= 0:
        return float("-inf")
    return 20.0 * math.log10(x)


def read_wav_header(path):
    """Return a dict of the RIFF container facts. Never loads the payload."""
    with open(path, "rb") as fh:
        head = fh.read(12)
        if len(head) < 12 or head[0:4] != b"RIFF" or head[8:12] != b"WAVE":
            raise ValueError("not a RIFF/WAVE file (first 12 bytes: %r)"
                             % (head[:12],))
        fmt = None
        data_bytes = 0
        pos = 12
        while True:
            fh.seek(pos)
            ch = fh.read(8)
            if len(ch) < 8:
                break
            cid = ch[0:4]
            csize = struct.unpack_from("<I", ch, 4)[0]
            if cid == b"fmt ":
                body = fh.read(min(csize, 40))
                if len(body) < 16:
                    raise ValueError("fmt chunk is %d bytes, need >= 16" % len(body))
                tag, nch, sr, byterate, align, bits = struct.unpack_from(
                    "<HHIIHH", body, 0)
                fmt = {"tag": tag, "channels": nch, "sample_rate": sr,
                       "byte_rate": byterate, "block_align": align,
                       "bits": bits}
            elif cid == b"data":
                data_bytes = csize
            pos += 8 + csize + (csize & 1)
    if fmt is None:
        raise ValueError("no fmt chunk")
    if data_bytes == 0:
        raise ValueError("no data chunk, or it is empty")
    fmt["data_bytes"] = data_bytes
    return fmt


def read_wav_samples(path, channels):
    """Load the payload as float64 [frames, channels]. 16 or 24 bit only."""
    import numpy as np
    with open(path, "rb") as fh:
        fh.seek(0)
        blob = fh.read()
    pos = 12
    pcm = None
    fmt = None
    while pos + 8 <= len(blob):
        cid = blob[pos:pos + 4]
        csize = struct.unpack_from("<I", blob, pos + 4)[0]
        body = pos + 8
        if body + csize > len(blob):
            csize = len(blob) - body
        if cid == b"fmt ":
            tag, nch, sr, _br, _al, bits = struct.unpack_from("<HHIIHH", blob, body)
            fmt = (nch, sr, bits)
        elif cid == b"data":
            pcm = blob[body:body + csize]
        pos = body + csize + (csize & 1)
    if fmt is None or pcm is None:
        raise ValueError("missing fmt or data")
    _nch, _sr, bits = fmt
    if bits == 16:
        x = np.frombuffer(pcm, dtype="<i2").astype(np.float64) / 32768.0
    elif bits == 24:
        raw = np.frombuffer(pcm, dtype=np.uint8)[: (len(pcm) // 3) * 3].reshape(-1, 3)
        as_i32 = (raw[:, 0].astype(np.int32)
                  | (raw[:, 1].astype(np.int32) << 8)
                  | (raw[:, 2].astype(np.int8).astype(np.int32) << 16))
        x = as_i32.astype(np.float64) / 8388608.0
    else:
        raise ValueError("unsupported bit depth %d for measurement" % bits)
    usable = (len(x) // channels) * channels
    return x[:usable].reshape(-1, channels)


def measure(path, want_loop):
    """Full measurement record for one file. Raises ValueError on a bad container."""
    import numpy as np
    hdr = read_wav_header(path)
    ch = hdr["channels"]
    x = read_wav_samples(path, ch)
    frames = int(x.shape[0])
    dur = frames / float(hdr["sample_rate"]) if hdr["sample_rate"] else 0.0
    full_scale = 32767.0 / 32768.0 if hdr["bits"] == 16 else 0.9999695
    absx = np.abs(x)

    peak = float(absx.max()) if absx.size else 0.0
    rms = float(np.sqrt(np.mean(x ** 2))) if x.size else 0.0
    n_full = int(np.count_nonzero(absx >= full_scale))
    total_samples = int(absx.size)
    per_ch_peak = [float(absx[:, c].max()) if frames else 0.0 for c in range(ch)]

    tp_db = None
    if _load_true_peak():
        import measure_audio
        tps = [measure_audio.true_peak(x[:, c]) for c in range(ch)]
        tp_db = max(measure_audio.DBFS(t) for t in tps)

    rec = {
        "path": path,
        "bytes": os.path.getsize(path),
        "mtime": time.strftime("%Y-%m-%dT%H:%M:%S",
                               time.localtime(os.path.getmtime(path))),
        "format_tag": hdr["tag"],
        "sample_rate": hdr["sample_rate"],
        "bits": hdr["bits"],
        "channels": ch,
        "frames": frames,
        "duration_s": round(dur, 4),
        "peak_dbfs": round(dbfs(peak), 3),
        "rms_dbfs": round(dbfs(rms), 3),
        "crest_db": (round(dbfs(peak) - dbfs(rms), 3)
                     if rms > 0 else float("inf")),
        "per_channel_peak_dbfs": [round(dbfs(p), 3) for p in per_ch_peak],
        "true_peak_dbtp": (None if tp_db is None else round(tp_db, 3)),
        "n_full_scale": n_full,
        "pct_full_scale": (100.0 * n_full / max(total_samples, 1)),
        "dead_channels": [i + 1 for i, p in enumerate(per_ch_peak) if p <= 0.0],
    }
    if ch > 1:
        dup = []
        for i in range(ch):
            for j in range(i + 1, ch):
                if np.array_equal(x[:, i], x[:, j]):
                    dup.append([i + 1, j + 1])
        rec["duplicate_channels"] = dup
    if want_loop and frames > 1:
        seam = float(np.max(np.abs(x[0] - x[-1])))
        step = np.abs(np.diff(x, axis=0))
        interior = float(np.percentile(step, SEAM_PCTL))
        edge_n = min(128, frames // 8)
        edge = float(np.max(np.abs(np.concatenate(
            [x[:edge_n], x[-edge_n:]]))))
        body = x[edge_n:frames - edge_n]
        interior_med = float(np.median(np.abs(body))) if body.size else 0.0
        rec["loop"] = {
            "seam_step": seam,
            "seam_step_dbfs": round(dbfs(seam), 3),
            "interior_p%.1f_step" % SEAM_PCTL: round(interior, 9),
            "seam_vs_interior_ratio": (seam / interior) if interior > 0 else None,
            "edge_max_abs": round(edge, 6),
            "interior_median_abs": round(interior_med, 6),
            "edge_dip_db": (round(20.0 * np.log10(interior_med / edge), 3)
                            if edge > 0 and interior_med > 0 else None),
        }
    return rec


# ---------------------------------------------------------------------------
# 3.  CLIP TABLE, PARSED FROM THE C++
# ---------------------------------------------------------------------------

_ROW = re.compile(
    r'\{\s*TEXT\("([^"]+)"\)\s*,\s*(true|false)\s*,\s*EGNClipLane::(\w+)\s*\}')


def read_clip_table():
    """Extract GClipTable rows from GNAudioDirector.cpp. Read-only."""
    if not os.path.isfile(CLIP_TABLE_CPP):
        raise IngestError("cannot read the clip table: %s is missing" % CLIP_TABLE_CPP)
    with open(CLIP_TABLE_CPP, "r", encoding="utf-8", errors="replace") as fh:
        src = fh.read()
    i = src.find("GClipTable[] =")
    j = src.find("GClipTableCount", i if i >= 0 else 0)
    if i < 0 or j < 0 or j <= i:
        raise IngestError(
            "could not locate the GClipTable array in %s. The regex below is "
            "pinned to `{ TEXT(\"id\"), bool, EGNClipLane::X }`; if the C++ "
            "table changed shape, FIX THE REGEX HERE rather than hand-listing "
            "the rows -- a stale copy is how assets and clip ids drift apart."
            % CLIP_TABLE_CPP)
    rows = _ROW.findall(src[i:j])
    if not rows:
        raise IngestError("GClipTable found but zero rows parsed from it")
    out = []
    for name, looped, lane in rows:
        if lane not in LANE_DIRS:
            raise IngestError("GClipTable row %r has an unknown lane %r; this "
                              "script only knows %s" % (name, lane,
                                                       sorted(LANE_DIRS)))
        out.append({"id": name, "looped": looped == "true", "lane": lane})
    ids = [r["id"] for r in out]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise IngestError("GClipTable contains duplicate ids: %s" % dupes)
    return out


# ---------------------------------------------------------------------------
# 4.  SOURCE PICKING
# ---------------------------------------------------------------------------

def pick_source(clip_id, lane):
    """Return (path, note) for the file that will actually be imported.

    Music prefers the 16-bit delivery in Audio/Music/PCM16/ and falls back to
    the 24-bit master with a recorded warning.  Generated has no such lane, so
    the 16-bit master is the only candidate.
    """
    _master_dir, preferred_dir = LANE_DIRS[lane]
    candidates = []
    if preferred_dir:
        candidates.append(os.path.join(preferred_dir, clip_id + ".wav"))
    candidates.append(os.path.join(_master_dir, clip_id + ".wav"))
    for path in candidates:
        if os.path.isfile(path):
            if path == candidates[0] and preferred_dir and path != candidates[-1]:
                return path, "16-bit delivery (Audio/Music/PCM16)"
            if lane == "Generated":
                return path, "16-bit master (Audio/Generated)"
            return path, ("24-bit master (Audio/Music) -- no PCM16 copy; the "
                          "importer will convert through libsndfile")
    return None, "NO CANDIDATE FILE (%s)" % "; ".join(candidates)


# ---------------------------------------------------------------------------
# 5.  VALIDATION
# ---------------------------------------------------------------------------

def validate(rec, clip):
    """Turn a measurement into accept/refuse + warnings. Returns (ok, reasons)."""
    bad = []
    w = []

    if rec["format_tag"] not in (1, 0xFFFE):
        bad.append("wFormatTag=%d is not PCM(1) or extensible(0xFFFE); "
                   "USoundFactory would reject it" % rec["format_tag"])
    if rec["bits"] not in (16, 24):
        bad.append("bit depth %d is not 16 or 24; SoundFactory.cpp:426 "
                   "`check`s for 16 after conversion" % rec["bits"])
    if rec["sample_rate"] != TARGET_SR:
        bad.append("sample rate %d != %d (the project is 48 kHz end to end: "
                   "DefaultEngine.ini:23, :653)"
                   % (rec["sample_rate"], TARGET_SR))
    if rec["channels"] not in (1, 2):
        bad.append("%d channels; this project is mono/stereo and 7.1.4 is "
                   "impossible here (SoundWave.cpp caps at SPEAKER_Count=8, "
                   "GNAudioDirector.cpp:179 refuses >8, and :1806 reports it)"
                   % rec["channels"])
    if rec["frames"] == 0:
        bad.append("zero frames")
    if rec["duration_s"] < MIN_DUR_S:
        bad.append("duration %.3f s < %.2f s -- a click is not a cue"
                   % (rec["duration_s"], MIN_DUR_S))
    if rec["duration_s"] > MAX_DUR_S:
        bad.append("duration %.1f s > %.0f s" % (rec["duration_s"], MAX_DUR_S))

    if rec["dead_channels"]:
        bad.append("dead channel(s) %s: a silent channel in the file is a "
                   "mis-wired export, not content"
                   % rec["dead_channels"])
    if rec["peak_dbfs"] <= SILENCE_PEAK_DBFS:
        bad.append("digital silence: peak %.2f dBFS <= %.0f dBFS"
                   % (rec["peak_dbfs"], SILENCE_PEAK_DBFS))
    if rec["rms_dbfs"] <= SILENCE_RMS_DBFS and rec["peak_dbfs"] > SILENCE_PEAK_DBFS:
        bad.append("effectively silent: RMS %.2f dBFS with peak %.2f dBFS -- "
                   "one transient in a dead file" % (rec["rms_dbfs"],
                                                     rec["peak_dbfs"]))
    if rec["pct_full_scale"] >= CLIP_HARD_FRACTION * 100.0:
        bad.append("hard clipping: %.4f %% of samples at full scale "
                   "(>= %.2f %%)" % (rec["pct_full_scale"],
                                     CLIP_HARD_FRACTION * 100.0))
    tp = rec["true_peak_dbtp"]
    if tp is not None and tp > TRUE_PEAK_REFUSE_DBTP:
        bad.append("inter-sample clipping: true peak %.2f dBTP > %.1f dBTP"
                   % (tp, TRUE_PEAK_REFUSE_DBTP))

    # ---- warnings ----
    if rec["n_full_scale"] > 0 and rec["pct_full_scale"] < CLIP_HARD_FRACTION * 100.0:
        w.append("%d sample(s) at full scale (%.4f %%) -- hot but below the "
                 "refusal line" % (rec["n_full_scale"], rec["pct_full_scale"]))
    if tp is not None and tp > TRUE_PEAK_WARN_DBTP:
        w.append("true peak %.2f dBTP is above the project's -1.5 dBTP SFX "
                 "policy" % tp)
    if rec["crest_db"] == float("inf") or rec["crest_db"] > CREST_WARN_DB:
        w.append("crest factor %.1f dB" % rec["crest_db"])
    want_ch = 1 if clip["lane"] == "Generated" else 2
    if rec["channels"] != want_ch:
        w.append("lane %s expects %d channel(s), file has %d -- check the "
                 "export, GNAudioDirector does negotiate channels so this is "
                 "not fatal" % (clip["lane"], want_ch, rec["channels"]))
    if not clip["looped"] and clip["lane"] == "Generated" \
            and rec["duration_s"] > ONESHOT_WARN_MAX_S:
        w.append("one-shot is %.1f s (> %.0f s)"
                 % (rec["duration_s"], ONESHOT_WARN_MAX_S))
    if clip["looped"] and rec["duration_s"] < MUSIC_WARN_MIN_S:
        w.append("looped cue is only %.1f s" % rec["duration_s"])
    if rec.get("duplicate_channels"):
        w.append("channels %s are bit-identical -- mono filed as stereo"
                 % rec["duplicate_channels"])
    if "loop" in rec:
        ratio = rec["loop"].get("seam_vs_interior_ratio")
        if ratio is not None and ratio > 1.0:
            w.append("loop seam step is %.2fx the file's own p%.1f interior "
                     "step -- the seam is audible (MANIFEST.md:30-32)"
                     % (ratio, SEAM_PCTL))
    return (not bad), bad, w


def validate_container_only(rec, clip):
    """Header-only subset of validate(), for --no-measure triage mode.

    Deliberately narrow: it cannot see silence, clipping, duration sanity or a
    loop seam, so it says so rather than pretending to be the real gate.
    """
    bad = []
    if rec["format_tag"] not in (1, 0xFFFE):
        bad.append("wFormatTag=%d is not PCM(1) or extensible(0xFFFE)"
                   % rec["format_tag"])
    if rec["bits"] not in (16, 24):
        bad.append("bit depth %d is not 16 or 24" % rec["bits"])
    if rec["sample_rate"] != TARGET_SR:
        bad.append("sample rate %d != %d" % (rec["sample_rate"], TARGET_SR))
    if rec["channels"] not in (1, 2):
        bad.append("%d channels; this project is mono/stereo" % rec["channels"])
    if rec["duration_s"] < MIN_DUR_S:
        bad.append("duration %.3f s < %.2f s" % (rec["duration_s"], MIN_DUR_S))
    if rec["duration_s"] > MAX_DUR_S:
        bad.append("duration %.1f s > %.0f s" % (rec["duration_s"], MAX_DUR_S))
    return (not bad), bad, []


def lossy_codec_default():
    return LOSSY_DEFAULT_CODEC


# ---------------------------------------------------------------------------
# 6.  PLANNING
# ---------------------------------------------------------------------------

def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def build_plan(measurements=True):
    say("=" * 78)
    say("AUDIO INGEST -- PLAN / DRY RUN  (imports nothing)")
    say("=" * 78)

    say()
    say("-- 0. environment --")
    say("  project          %s" % PROJECT)
    say("  interpreter      %s" % sys.executable)
    try:
        import numpy
        say("  numpy            %s" % numpy.__version__)
    except Exception as exc:                                     # noqa: BLE001
        raise IngestError("numpy is required (the `python` on PATH lacks it; "
                          "use E:\\GNight\\.tools\\mp-venv\\Scripts\\python.exe): "
                          "%s" % exc)
    say("  wav sources      %s" % AUDIO_GENERATED)
    say("                    %s (preferred, 16-bit)" % AUDIO_MUSIC_PCM16)
    say("                    %s (fallback, 24-bit)" % AUDIO_MUSIC)
    say("  clip table       %s  (READ ONLY)" % CLIP_TABLE_CPP)

    say()
    say("-- 1. clip table, parsed from GNAudioDirector.cpp --")
    clips = read_clip_table()
    by_lane = {}
    for c in clips:
        by_lane.setdefault(c["lane"], []).append(c)
    say("  %d rows parsed: %s" % (
        len(clips),
        ", ".join("%s=%d" % (k, len(v)) for k, v in sorted(by_lane.items()))))
    say("  looped=%d  one-shot=%d"
        % (sum(1 for c in clips if c["looped"]),
           sum(1 for c in clips if not c["looped"])))

    # Voice is deliberately out of scope. Say so out loud so a reader does not
    # count 44 missing files as 44 bugs.
    voice_n = 0
    if os.path.isdir(AUDIO_VOICE):
        voice_n = len([f for f in os.listdir(AUDIO_VOICE)
                       if f.lower().endswith(".wav")])
    say("  EXCLUDED: %d voice line(s) in Audio/Voice -- they are "
        "USoundWaveProcedural streams built by GNVoiceSubsystem, never "
        "SoundWave assets, and ResolveAudioTierWave() early-outs on them by "
        "design (GNGameUserSettings.cpp:2277-2296). No asset can exist for "
        "them." % voice_n)
    ogg_dir = os.path.join(AUDIO_MUSIC, "LOSSY_TIER_OGG")
    if os.path.isdir(ogg_dir):
        ogg_n = len([f for f in os.listdir(ogg_dir) if f.lower().endswith(".ogg")])
        say("  EXCLUDED by design: %d file(s) in Audio\\Music\\LOSSY_TIER_OGG -- "
            "NOT an importer input. FWaveModInfo accepts only PCM / ADPCM / "
            "DVI_ADPCM / IEEE_FLOAT / OODLE_WAVE, so USoundFactory cannot read "
            ".ogg at all (MUSIC_MANIFEST.md:180-186), and they are ffmpeg "
            "Vorbis while the engine's tier is libvorbis. They are an A/B "
            "reference target. The lossy TIER is a second import of the same "
            "16-bit WAV under a different root, not a different file."
            % ogg_n)

    say()
    say("-- 2. source discovery --")
    plan = []
    missing = []
    for clip in clips:
        path, src_note = pick_source(clip["id"], clip["lane"])
        if path is None:
            missing.append((clip, src_note))
            refuse(clip["id"], src_note,
                   "the C++ clip table names this id but no file backs it")
            continue
        plan.append({"clip": clip, "source": path, "source_note": src_note})
    say("  %d/%d clip ids have a file on disk"
        % (len(plan), len(clips)))

    # Files on disk that no clip id claims. An orphan is a content bug in the
    # other direction -- it is reachable from nothing.
    on_disk = {}
    for lane, (master_dir, _pref) in LANE_DIRS.items():
        if not os.path.isdir(master_dir):
            continue
        for f in sorted(os.listdir(master_dir)):
            if f.lower().endswith(".wav") and os.path.isfile(
                    os.path.join(master_dir, f)):
                on_disk[(lane, os.path.splitext(f)[0])] = os.path.join(master_dir, f)
    claimed = {(c["lane"], c["id"]) for c in clips}
    orphans = sorted(set(on_disk) - claimed)
    if orphans:
        for lane, stem in orphans:
            warn("orphan: Audio has %s/%s.wav but no GClipTable row names it, "
                 "so nothing in the engine can play it"
                 % ("Music" if lane == "Music" else "Generated", stem))
    say("  %d orphan file(s) on disk with no clip id" % len(orphans))

    say()
    say("-- 3. measurement + validation --")
    accepted = []
    if not measurements:
        # Header-only mode: containers are checked, audio is not. Every file is
        # reported as IMPORTABLE-UNVERIFIED rather than ACCEPTED, because an
        # unmeasured file has not passed a single gate and saying "would import"
        # would be a number nobody earned. It is a triage aid, not a plan.
        say("  MEASUREMENT DISABLED (--no-measure). Container facts only; NO "
            "clip is actually validated for silence, clipping or duration. "
            "Treat every row below as IMPORTABLE-UNVERIFIED.")
        for row in plan:
            clip = row["clip"]
            try:
                hdr = read_wav_header(row["source"])
                rec = {
                    "clip": clip,
                    "source": row["source"],
                    "source_note": row["source_note"],
                    "format_tag": hdr["tag"], "sample_rate": hdr["sample_rate"],
                    "bits": hdr["bits"], "channels": hdr["channels"],
                    "data_bytes": hdr["data_bytes"],
                    "duration_s": round(hdr["data_bytes"] / float(
                        max(hdr["sample_rate"] * hdr["channels"]
                            * (hdr["bits"] // 8), 1)), 4),
                    "verdict": "IMPORTABLE-UNVERIFIED",
                }
            except Exception as exc:                             # noqa: BLE001
                refuse(clip["id"], "container check failed",
                       "%s: %s" % (type(exc).__name__, exc))
                continue
            ok, bad, _w = validate_container_only(rec, clip)
            if not ok:
                refuse(clip["id"], "; ".join(bad))
                continue
            accepted.append(rec)
        say()
        say("  %-30s %-9s %5s %6s %8s  %s"
            % ("clip id", "lane", "ch", "bits", "dur s", "verdict"))
        for rec in accepted:
            say("  %-30s %-9s %5d %6d %8.2f  %s"
                % (rec["clip"]["id"], rec["clip"]["lane"], rec["channels"],
                   rec["bits"], rec["duration_s"], rec["verdict"]))
        say()
        say("-- 4. the two content trees --")
        say("  LOSSLESS  %s/<{SFX,Music}/<Id>   SoundAssetCompressionType=PCM"
            % ROOT_LOSSLESS)
        say("  LOSSY     %s/<{SFX,Music}/<Id>   SoundAssetCompressionType=%s, "
            "CompressionQuality=%d" % (ROOT_LOSSY, lossy_codec_default(),
                                       LOSSY_DEFAULT_QUALITY))
        say()
        say("-- 5. counts --")
        say("  clip ids named by GClipTable          : %d" % len(clips))
        say("  IMPORTABLE-UNVERIFIED (would import)  : %d" % len(accepted))
        say("  REFUSED at container check            : %d" % len(REFUSALS))
        return accepted, clips, by_lane

    _load_true_peak()
    for row in plan:
        clip = row["clip"]
        rec = None
        err = None
        try:
            rec = measure(row["source"], clip["looped"])
        except Exception as exc:                                 # noqa: BLE001
            err = "%s: %s" % (type(exc).__name__, exc)

        if rec is None:
            refuse(clip["id"], "could not be measured", err)
            continue

        ok, bad, w = validate(rec, clip)
        if not ok:
            refuse(clip["id"], "; ".join(bad),
                   "%s  %d ch / %d Hz / %d-bit / %.2f s / peak %.2f dBFS / "
                   "rms %.2f dBFS / tp %s"
                   % (os.path.basename(row["source"]), rec["channels"],
                      rec["sample_rate"], rec["bits"], rec["duration_s"],
                      rec["peak_dbfs"], rec["rms_dbfs"],
                      ("%.2f dBTP" % rec["true_peak_dbtp"])
                      if rec["true_peak_dbtp"] is not None else "n/m"))
            continue
        for msg in w:
            warn("%s: %s" % (clip["id"], msg))
        if "no PCM16" in row["source_note"]:
            warn("%s: %s" % (clip["id"], row["source_note"]))
        rec["source"] = row["source"]
        rec["source_note"] = row["source_note"]
        rec["clip"] = clip
        rec["verdict"] = "ACCEPT"
        accepted.append(rec)

    # ---- print the table ----
    say()
    say("  %-30s %-9s %5s %6s %8s %9s %9s %8s  %s"
        % ("clip id", "lane", "ch", "bits", "dur s", "peak dBFS",
           "rms dBFS", "tp dBTP", "loop"))
    for rec in accepted:
        say("  %-30s %-9s %5d %6d %8.2f %9.2f %9.2f %8s  %s"
            % (rec["clip"]["id"], rec["clip"]["lane"], rec["channels"],
               rec["bits"], rec["duration_s"], rec["peak_dbfs"],
               rec["rms_dbfs"],
               ("%.2f" % rec["true_peak_dbtp"])
               if rec["true_peak_dbtp"] is not None else "n/m",
               "LOOP" if rec["clip"]["looped"] else "-"))
    for r in REFUSALS:
        say("  %-30s %-9s  REFUSED: %s" % (r["where"], "-", r["reason"]))

    looped = [r for r in accepted if r["clip"]["looped"]]
    if looped:
        say()
        say("  -- loop seam, the lane's own test (MANIFEST.md:30-32: the seam "
            "step must not exceed the file's OWN p%.1f interior step) --" % SEAM_PCTL)
        say("  %-30s %10s %12s %9s %10s"
            % ("clip id", "seam dBFS", "interior p%", "ratio", "edge dip dB"))
        for rec in looped:
            lp = rec["loop"]
            ratio = lp.get("seam_vs_interior_ratio")
            say("  %-30s %10.2f %12.3g %9s %10s"
                % (rec["clip"]["id"], lp["seam_step_dbfs"],
                   lp["interior_p%.1f_step" % SEAM_PCTL],
                   ("%.2fx" % ratio) if ratio is not None else "n/a",
                   lp["edge_dip_db"] if lp["edge_dip_db"] is not None else "n/a"))

    music_oneshots = [r["clip"]["id"] for r in accepted
                      if r["clip"]["lane"] == "Music" and not r["clip"]["looped"]]
    if music_oneshots:
        say()
        say("  -- %d Music-lane one-shots, listed not warned: %s --"
            % (len(music_oneshots), ", ".join(music_oneshots)))
        say("     These are the 3 cutscene cues (GDD: ~60/~45/~90 s) and 5 "
            "stingers, so their length is the DESIGN, not a defect. A length "
            "warning here would be noise; they are printed so a human confirms "
            "each one is where GDD says it belongs.")

    say()
    say("-- 4. the two content trees --")
    say("  LOSSLESS  %s/<%s>/<Id>   SoundAssetCompressionType=PCM, "
        "CompressionQuality=%d (ignored by PCM, set anyway so a later flip is "
        "already at best quality)" % (ROOT_LOSSLESS, "{SFX,Music}",
                                       LOSSY_DEFAULT_QUALITY))
    say("  LOSSY     %s/<%s>/<Id>   SoundAssetCompressionType=%s, "
        "CompressionQuality=%d (100 = BEST quality per SoundWave.h:427; "
        "OGG is NOT a member of ESoundAssetCompressionType in 5.8)"
        % (ROOT_LOSSY, "{SFX,Music}", LOSSY_DEFAULT_CODEC,
           LOSSY_DEFAULT_QUALITY))
    say("  SoundGroup mirrors the director: Music lane -> MUSIC, everything "
        "else -> EFFECTS (GNAudioDirector.cpp:1532-1534, :1548-1550)")
    say("  bLooping comes from the C++ table, not from a guess: %d looped, %d "
        "one-shot. The director re-queues procedurally today, so a looping "
        "node in the SoundCue would double-loop; bAutoCreateCue is therefore "
        "False." % (sum(1 for r in accepted if r["clip"]["looped"]),
                    sum(1 for r in accepted if not r["clip"]["looped"])))

    say()
    say("-- 5. counts --")
    files_found = len(plan) + len(missing)
    say("  files found under the two lanes and named by GClipTable : %d" % files_found)
    say("  measured and ACCEPTED (would import)                      : %d" % len(accepted))
    say("  REFUSED                                                    : %d" % len(REFUSALS))
    say("  clip ids with no file at all                              : %d" % len(missing))
    say("  assets a real run would create (accepted x 2 tiers)      : %d"
        % (len(accepted) * 2))
    say("  warnings                                                   : %d" % len(WARNINGS))
    say("  by lane: %s" % ", ".join(
        "%s=%d" % (k, sum(1 for r in accepted if r["clip"]["lane"] == k))
        for k in sorted(by_lane)))
    return accepted, clips, by_lane


# ---------------------------------------------------------------------------
# 7.  MANIFEST
# ---------------------------------------------------------------------------

def write_manifest(accepted, clips, lossy_codec=LOSSY_DEFAULT_CODEC,
                   lossy_quality=LOSSY_DEFAULT_QUALITY):
    os.makedirs(STAGING_AUDIO, exist_ok=True)
    entries = []
    for rec in accepted:
        clip = rec["clip"]
        sub = SUBDIR[clip["lane"]]
        name = clip["id"]
        src = rec["source"]
        entry = {
            "clip_id": name,
            "lane": clip["lane"],
            "looped": clip["looped"],
            "sound_group": SOUNDGROUP_BY_LANE[clip["lane"]],
            "verdict": rec.get("verdict", "ACCEPT"),
            "import_source": src,
            "import_source_note": rec["source_note"],
            "import_source_sha256": sha256_of(src),
            "import_source_bytes": rec["bytes"] if "bytes" in rec
            else os.path.getsize(src),
            "sample_rate": rec["sample_rate"],
            "bits": rec["bits"],
            "channels": rec["channels"],
            "duration_s": rec["duration_s"],
            "lossless_package": "%s/%s/%s" % (ROOT_LOSSLESS, sub, name),
            "lossy_package": "%s/%s/%s" % (ROOT_LOSSY, sub, name),
        }
        # The three audio metrics are absent in --no-measure mode. They are
        # omitted, not filled with a placeholder that would read as a number.
        for k in ("peak_dbfs", "rms_dbfs", "true_peak_dbtp",
                  "n_full_scale", "pct_full_scale", "mtime"):
            if k in rec:
                entry[k] = rec[k]
        entries.append(entry)
    entries.sort(key=lambda e: e["clip_id"])

    refused_ids = sorted({r["where"] for r in REFUSALS})
    absent_ids = sorted({c["id"] for c in clips} - {e["clip_id"] for e in entries})

    manifest = {
        "generated_by": "_staging/build/ingest_audio.py",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "clip_table_source": "Source/GrandpaNight/GNAudioDirector.cpp :: GClipTable",
        "roots": {"lossless": ROOT_LOSSLESS, "lossy": ROOT_LOSSY},
        "tier_rule": ("same package name, different root; "
                      "UGNGameUserSettings::ResolveAudioTierWave swaps the root "
                      "and keeps the tail (GNGameUserSettings.cpp:2375)"),
        "lossless_codec": "PCM",
        "lossy_codec": lossy_codec,
        "lossy_quality": lossy_quality,
        "quality_semantics": ("USoundWave::CompressionQuality, SoundWave.h:427: "
                              "1..100, 1 = best compression (smallest file), "
                              "100 = best quality. PCM and ADPCM IGNORE it "
                              "(same line). Read at import/cook, not runtime."),
        "ogg_unavailable": ("ESoundAssetCompressionType (SoundWave.h:347-372) has "
                            "no OGG member in 5.8. OGG survives only as a "
                            "PLATFORM format (BaseEngine.ini:1780 "
                            "+AllWaveFormats=OGG). Opus is the lossy per-asset "
                            "codec here."),
        "voice_excluded": ("%d lines in Audio/Voice are USoundWaveProcedural "
                           "streams and can never be SoundWave assets"
                           % (len([f for f in os.listdir(AUDIO_VOICE)
                                   if f.lower().endswith(".wav")])
                              if os.path.isdir(AUDIO_VOICE) else 0)),
        "counts": {
            "clip_ids_in_cpp": len(clips),
            "imported": len(entries),
            "refused": len(REFUSALS),
            "no_file": len(absent_ids),
            "assets_per_tier": len(entries),
        },
        "clips": entries,
        "refused": REFUSALS,
        "clip_ids_without_a_file": absent_ids,
    }
    with open(MANIFEST_JSON, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)

    # Paste-ready C++ for the lane that owns GNAudioDirector.cpp. It is a TEXT
    # file on purpose: this lane does not write into Source/.
    cpp = [
        "// GENERATED by _staging/build/ingest_audio.py -- do not hand-edit.",
        "// %d/%d clip ids, lossless tier. The lossy tier is the same package" % (
            len(entries), len(clips)),
        "// name under %s (see audio_clip_manifest.json)." % ROOT_LOSSY,
        "//",
        "// Package names below are the paths that ResolveAudioTierWave() swaps.",
        "// Verify a swap with:",
        "//   /Game/Audio/SFX/Foo  ->  /Game/Audio_Lossy/SFX/Foo",
        "",
        "static const FGNClipAssetEntry GClipAssetTable[] =",
        "{",
    ]
    for e in entries:
        cpp.append('\t{ TEXT("%s"), TEXT("%s") },'
                   % (e["clip_id"], e["lossless_package"]))
    cpp += [
        "};",
        "",
        "constexpr int32 GClipAssetTableCount = UE_ARRAY_COUNT(GClipAssetTable);",
        "",
    ]
    with open(MANIFEST_CPP, "w", encoding="utf-8") as fh:
        fh.write("\n".join(cpp))
    return manifest


# ---------------------------------------------------------------------------
# 8.  THE IMPORT (editor only)
# ---------------------------------------------------------------------------

def setp(obj, prop, value, ctx=""):
    """Set a UPROPERTY by reflection. Returns (ok, message). Never silent.

    NO hasattr() GATE, and that is measured rather than taste: `hasattr` is
    False on reflected properties this build nonetheless accepts.  Probe 4
    (log w18_e8_probe4_20261209-103256Z.log.copy:2898-2914) read
    hasattr(SoundFactory(), "auto_create_cue") False while
    set_editor_property("auto_create_cue", False) succeeded and read back.
    The project already recorded the same rule for SoundWave -- "hasattr() on
    the CLASS is NOT a valid test for whether get_editor_property() works"
    (_staging/audio/w6_probe_props.py:3-5).  E8I run 3 refused through this
    gate with "SoundFactory.b_auto_create_cue DOES NOT EXIST in this build"
    while the property existed.  The try/except pair below IS the existence
    test."""
    who = ctx or obj.get_class().get_name()
    try:
        obj.set_editor_property(prop, value)
        return True, "%s.%s = %r" % (who, prop, value)
    except Exception as exc:                                     # noqa: BLE001
        first = "%s: %s" % (type(exc).__name__, exc)
    try:
        setattr(obj, prop, value)
        return True, "%s.%s = %r (setattr)" % (who, prop, value)
    except Exception as exc:                                     # noqa: BLE001
        return False, ("%s.%s = %r refused (hasattr=%s). set_editor_property "
                       "said: %s; setattr said: %s: %s"
                       % (who, prop, value, hasattr(obj, prop), first,
                          type(exc).__name__, exc))


def enum_of(holder_name, *candidates):
    """Resolve an unreal enum member by trying python spellings. Loud on miss."""
    import unreal
    holder = getattr(unreal, holder_name, None)
    if holder is None:
        return None, "unreal.%s is missing" % holder_name
    for c in candidates:
        if hasattr(holder, c):
            return getattr(holder, c), "unreal.%s.%s" % (holder_name, c)
    return None, ("unreal.%s has none of %s; inspect it in the editor and add "
                  "the right spelling here" % (holder_name, list(candidates)))


def preflight_editor():
    """Capability probe. Missing optional APIs are RECORDED, never guessed."""
    import unreal
    required = [
        ("SoundFactory", ("SoundFactory",)),
        ("AssetImportTask", ("AssetImportTask",)),
        ("AssetToolsHelpers", ("AssetToolsHelpers",)),
        # MEASURED 2026-12-09 on 5.9 (w18 E8 probe, log w18_e8_probe_2026
        # 1209-100442Z.log.copy:2802/2804): `unreal.SoundAssetCompressionType`
        # EXISTS with members ADPCM/BINK_AUDIO/OPUS/PCM/PLATFORM_SPECIFIC/
        # PROJECT_DEFINED/RAD_AUDIO, and `SoundCompressionType` does not exist
        # and never did.  The old two-name tuple was WALKED AS AN ATTRIBUTE
        # PATH by the loop below (hasattr on each element in turn), so it
        # demanded a member named SoundCompressionType ON the enum object and
        # could never pass -- the capability report literally read
        # `MISSING unreal.SoundAssetCompressionType.SoundCompressionType`.
        # One spelling here; alternative-name resolution is enum_of()'s job.
        ("SoundAssetCompressionType", ("SoundAssetCompressionType",)),
        ("SoundGroup", ("SoundGroup",)),
        ("EditorAssetSubsystem", ("EditorAssetSubsystem",)),
        ("get_editor_subsystem", ("get_editor_subsystem",)),
        ("SoundWave", ("SoundWave",)),
    ]
    missing = []
    for name, path in required:
        obj = unreal
        ok = True
        for part in path:
            if not hasattr(obj, part):
                ok = False
                break
            obj = getattr(obj, part)
        CAPS[name] = ("OK" if ok else "MISSING") + "  unreal." + ".".join(path)
        if not ok:
            missing.append(name)
    try:
        ver = unreal.SystemLibrary.get_engine_version()
        say("  engine version       %s" % ver)
        if not ver.startswith("5.8"):
            warn("engine is %s but every citation in this file is against 5.8 "
                 "source. Re-verify before trusting the plan." % ver)
    except Exception as exc:                                     # noqa: BLE001
        warn("could not read the engine version: %s" % exc)

    say("  -- capability report --")
    for k in sorted(CAPS):
        say("    %s" % CAPS[k])
    if missing:
        raise IngestError(
            "preflight failed: %s missing. This is a plugin or engine-version "
            "problem, not something to code around. Do NOT fall back to "
            "unverified defaults." % ", ".join(missing))
    say("  preflight OK")
    return True


def make_sound_factory():
    import unreal
    f = unreal.SoundFactory()
    if f is None:
        raise IngestError("unreal.SoundFactory() returned None")
    settings = [
        # A SoundCue per clip is content nobody asked for, and a looping node
        # inside it would fight the director's own re-queue loop.
        #
        # MEASURED SPELLINGS 2026-12-09 (probe 4, log w18_e8_probe4_20261209
        # -103256Z.log.copy:2906-2914): the Python names of these bitfield
        # booleans STRIP the leading `b` (C++ bAutoCreateCue ->
        # auto_create_cue, SoundFactory.h:32-44) -- the same rule under which
        # bLooping is `looping` (probe 3 round-trip).  The stripped forms are
        # the ones that set AND read back; note hasattr is False for BOTH
        # spellings, which is why setp() no longer gates on it.
        ("auto_create_cue", False),
        ("include_attenuation_node", False),
        ("include_looping_node", False),
        ("include_modulator_node", False),
        ("cue_volume", 1.0),
    ]
    for prop, value in settings:
        ok, msg = setp(f, prop, value, "SoundFactory")
        if not ok:
            raise IngestError(msg)
    return f


def import_one(accepted, lossy_codec, lossy_quality, tools, saver):
    """Import one clip into both roots, apply settings, save, verify."""
    import unreal

    clip = accepted["clip"]
    sub = SUBDIR[clip["lane"]]
    name = clip["id"]
    group_candidates = SOUNDGROUP_PY[SOUNDGROUP_BY_LANE[clip["lane"]]]
    group_value, group_where = enum_of("SoundGroup", *group_candidates)
    if group_value is None:
        raise IngestError("cannot resolve SoundGroup %s: %s"
                          % (list(group_candidates), group_where))

    for tier, root, codec_name, quality in (
            ("lossless", ROOT_LOSSLESS, "PCM", LOSSY_DEFAULT_QUALITY),
            ("lossy", ROOT_LOSSY, lossy_codec, lossy_quality)):
        codec_value = None
        if tier == "lossless":
            codec_value, where = enum_of("SoundAssetCompressionType", "PCM")
            if codec_value is None:
                raise IngestError("cannot resolve PCM: %s" % where)
        else:
            codec_value, where = enum_of(
                "SoundAssetCompressionType",
                lossy_codec, lossy_codec.replace("_", ""), lossy_codec.title())
            if codec_value is None:
                raise IngestError(
                    "cannot resolve SoundAssetCompressionType.%s: %s. Pass "
                    "--lossy-codec with one of %s. NOTE: OGG is not available "
                    "in 5.8 (SoundWave.h:347-372) even though GNGameUserSettings"
                    ".h:931 asks for it." % (lossy_codec, where,
                                             list(LOSSY_CODEC_CHOICES)))

        dest = "%s/%s" % (root, sub)
        factory = make_sound_factory()
        task = unreal.AssetImportTask()
        for prop, value in (
                ("filename", accepted["source"]),
                ("destination_path", dest),
                ("destination_name", name),
                ("automated", True),
                # save=False: the codec/quality/loop/group are written AFTER the
                # import, and a task-level save would happen before that and
                # write the defaults. AssetTools.cpp:2990 saves inside the task
                # loop, i.e. before this script can touch the asset. See the
                # header, THE SAVE ORDER MATTERS.
                ("save", False),
                ("replace_existing", True),
                # bReplaceExistingSettings has ZERO readers in AssetTools.cpp
                # (grepped: no hit). Setting it True would be a line that reads
                # like a fix and does nothing, so it is set False and recorded.
                ("replace_existing_settings", False),
                # `factory` is the one that matters: AssetTools.cpp:2980 does
                # `Params.SpecifiedFactory = ImportTask->Factory` and
                # ImportAssetsInternal prefers it (AssetTools.cpp:4005-4007).
                # `options` is a separate UObject* (AssetImportTask.h:70-72) and
                # is only consulted for Interchange pipelines
                # (AssetTools.cpp:3954,:3963) -- but it is set too, because
                # ignoring it would be guessing at a second code path.
                ("factory", factory),
                ("options", factory)):
            ok, msg = setp(task, prop, value, "AssetImportTask")
            if not ok:
                raise IngestError(msg)

        tools.import_asset_tasks([task])
        objs = list(task.get_objects())
        if not objs:
            raise IngestError(
                "imported ZERO objects for %s -> %s/%s. If the destination "
                "folders do not exist yet this is the usual cause; the engine "
                "creates them on the first successful import, so a first run "
                "on a clean Content/ tree is the one to watch."
                % (name, dest, name))
        obj = objs[0]

        # Cross-check against the two reads the house pattern calls trustworthy
        # (ingest_gap_props.py:30-31): ImportedObjectPaths is filled by the
        # IMPORTER at AssetTools.cpp:2989, and load_asset is a core builtin that
        # does not need EditorScriptingUtilities. If the object we are about to
        # mutate is not the object the importer claims, the write below would
        # land on the wrong asset.
        try:
            claimed = list(task.imported_object_paths)
        except Exception as exc:                                 # noqa: BLE001
            claimed = []
            warn("imported_object_paths unreadable for %s: %s" % (name, exc))
        want = obj.get_path_name()
        if claimed and want not in claimed:
            raise IngestError(
                "%s: the task claims it imported %s but GetObjects() returned "
                "%s. Refusing to edit an asset the importer did not name."
                % (name, claimed, want))
        reloaded = None
        try:
            reloaded = unreal.load_asset(want)
        except Exception as exc:                                 # noqa: BLE001
            warn("load_asset(%s) failed: %s" % (want, exc))
        if reloaded is None:
            raise IngestError(
                "load_asset(%s) returned None right after a successful import. "
                "The package is not addressable, so the property writes below "
                "cannot be verified or saved." % want)
        obj = reloaded

        problems = []
        for prop, value in (
                ("sound_asset_compression_type", codec_value),
                ("compression_quality", quality),
                ("looping", accepted["clip"]["looped"]),
                ("sound_group", group_value)):
            ok, msg = setp(obj, prop, value, obj.get_class().get_name())
            say("      %s" % msg)
            if not ok:
                problems.append(msg)

        # NO modify() / mark_package_dirty() / post_edit_change() CALLS HERE, and
        # that is deliberate rather than an omission. unreal's set_editor_property
        # already fires the pre/post change notifications -- its own docstring is
        # "set the value of any property visible to the editor, ENSURING THAT THE
        # PRE/POST CHANGE NOTIFICATIONS ARE CALLED"
        # (PyWrapperObject.cpp:1133, PostEditChange at :997) -- and
        # PostEditChangeProperty marks the package dirty itself. Calling them
        # again from python would either duplicate the notification or, if the
        # methods are not exposed at all (UObject::Modify and
        # UObject::MarkPackageDirty are not UFUNCTIONs), produce 122 identical
        # "no such attribute" warnings that bury the real output.

        if not saver(obj):
            raise IngestError(
                "EditorAssetSubsystem.save_loaded_asset(%s/%s) returned False. "
                "The property edits are in memory only and will be lost. Do "
                "NOT close the editor; re-run with --execute."
                % (dest, name))

        # Read back from disk-adjacent state, not from the local variable, so
        # "it stuck" is a measurement rather than an assumption.
        back = obj.get_editor_property("sound_asset_compression_type")
        got_loop = bool(obj.get_editor_property("looping"))
        if str(back) != str(codec_value) or got_loop != accepted["clip"]["looped"]:
            raise IngestError(
                "%s/%s did not take: codec=%s looping=%s"
                % (dest, name, back, got_loop))
        say("    OK %-34s -> %s.%s  codec=%s quality=%d looping=%s group=%s"
            % (name, dest, name, codec_name, quality,
               accepted["clip"]["looped"],
               SOUNDGROUP_BY_LANE[clip["lane"]]))
        if problems:
            for p in problems:
                warn("PROPERTY REFUSED and the asset is in the tier anyway: %s"
                     % p)
    return True


def run_import(accepted, lossy_codec, lossy_quality):
    import unreal
    say()
    say("=" * 78)
    say("AUDIO INGEST -- REAL IMPORT")
    say("=" * 78)
    preflight_editor()

    saver_subsystem = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
    if saver_subsystem is None:
        raise IngestError(
            "unreal.get_editor_subsystem(unreal.EditorAssetSubsystem) returned "
            "None. This is the ONLY save path available here: "
            "EditorAssetLibrary lives in the EditorScriptingUtilities plugin, "
            "which is EnabledByDefault:false and absent from "
            "NightWithGrandpa.uproject:16-77. If this is also None, the import "
            "must be done by hand in the editor and this script's execute path "
            "is not usable on this project as configured.")

    def saver(obj):
        return bool(saver_subsystem.save_loaded_asset(obj, False))

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    if tools is None:
        raise IngestError("AssetToolsHelpers.get_asset_tools() returned None")

    # SYNCHRONOUS AUDIO COMPRESSION -- a mitigation, and its measured status
    # is NARROWER than "a crash fix".  Three consecutive E8I runs died inside
    # an audio/DDC build worker with the identical signature
    #   "Runnable thread Background Worker #N crashed ... EXCEPTION_ACCESS_
    #    VIOLATION writing address 0x0000000000000024"
    # after 15, 40 and 58 saved assets (logs w18_e8_import_20261209-103733Z
    # .log.copy:3355, w18_e8_import_20261209-104552Z.log.copy:4026,
    # w18_e8_import_20261209-104833Z.log.copy:4453); the crash frames map
    # (via the DLL export table) into Engine's audio band and are reached
    # from UnrealEditor-DerivedDataCache.  The first two ran with async
    # compression ON (the default); the third ran with this CVar set to 0 and
    # STILL crashed in the same two Engine frames -- so the switch alone is
    # NOT sufficient.  What the fourth run had that the first three lacked
    # was a warmed DDC: this loop reimports OVER existing packages
    # (replace_existing=True), every first visit rebuilds several derived-
    # data variants per wave, and the crash landed in that fresh-build
    # burst each time.  The switch is kept because it serialises the burst
    # (cost: import speed only) and costs nothing when the DDC is warm, but
    # the receipt must say what was measured: attempt 7 passed after the
    # cache warmed, not because of this line.  au.compression.
    # AsyncCompression is declared at AudioDerivedData.cpp:44-50; the build
    # thread-safety gate it feeds is :2338-2341.
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = ues.get_editor_world() if ues is not None else None
    try:
        unreal.SystemLibrary.execute_console_command(
            world, "au.compression.AsyncCompression 0")
        readback = unreal.SystemLibrary.execute_console_command(
            world, "au.compression.AsyncCompression")
        say("async compression OFF for this import: readback=%r" % (readback,))
    except Exception as exc:                                     # noqa: BLE001
        warn("could not set au.compression.AsyncCompression 0: %s: %s"
             % (type(exc).__name__, exc))

    say()
    say("-- importing %d clips x 2 tiers = %d assets --"
        % (len(accepted), len(accepted) * 2))
    t0 = time.time()
    done = 0
    for i, rec in enumerate(accepted, 1):
        say("  [%2d/%2d] %s" % (i, len(accepted), rec["clip"]["id"]))
        try:
            import_one(rec, lossy_codec, lossy_quality, tools, saver)
            done += 1
        except IngestError:
            raise
        except Exception as exc:                                 # noqa: BLE001
            raise IngestError("%s: %s: %s\n%s"
                              % (rec["clip"]["id"], type(exc).__name__, exc,
                                 traceback.format_exc()))
    say()
    say("imported %d/%d clips (%d assets) in %.1f s"
        % (done, len(accepted), done * 2, time.time() - t0))
    return done


# ---------------------------------------------------------------------------
# 8b.  THE PLAN / VALIDATION RECORD
# ---------------------------------------------------------------------------

# The gate values, published as data. A threshold that only exists inside an
# `if` is a threshold nobody can check, and this is the record a reviewer reads
# instead of re-deriving the rules from the source.
GATES = {
    "target_sample_rate_hz": TARGET_SR,
    "min_duration_s": MIN_DUR_S,
    "max_duration_s": MAX_DUR_S,
    "silence_peak_dbfs": SILENCE_PEAK_DBFS,
    "silence_rms_dbfs": SILENCE_RMS_DBFS,
    "hard_clip_fraction_of_samples": CLIP_HARD_FRACTION,
    "true_peak_refuse_dbtp": TRUE_PEAK_REFUSE_DBTP,
    "true_peak_warn_dbtp": TRUE_PEAK_WARN_DBTP,
    "crest_warn_db": CREST_WARN_DB,
    "oneshot_warn_max_s_generated_lane": ONESHOT_WARN_MAX_S,
    "loop_seam_percentile": SEAM_PCTL,
    "loop_seam_rule": ("seam step must not exceed the file's OWN p99.9 interior "
                       "step -- Audio/Generated/MANIFEST.md:30-32, which "
                       "rejects an absolute dB limit for exactly this reason"),
    "true_peak_implementation": (
        "imported from _staging/audio/measure_audio.py, 3-case self-test run "
        "on every run (measure_audio.py:110-141). NOT reimplemented here."),
    "measurement_enabled": True,
}


def write_plan(accepted, clips, lossy_codec, lossy_quality, measurement):
    os.makedirs(STAGING_AUDIO, exist_ok=True)
    payload = {
        "generated_by": "_staging/build/ingest_audio.py",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "interpreter": sys.executable,
        "measurement_enabled": bool(measurement),
        "mode": "plan-only; NOTHING was imported by this run",
        "gates": dict(GATES, measurement_enabled=bool(measurement)),
        "import_contract": {
            "lossless_root": ROOT_LOSSLESS,
            "lossy_root": ROOT_LOSSY,
            "lossless_codec": "PCM",
            "lossy_codec": lossy_codec,
            "lossy_compression_quality": lossy_quality,
            "quality_direction": ("100 = BEST quality, 1 = smallest -- "
                                  "SoundWave.h:427; PCM/ADPCM ignore it"),
            "ogg_unavailable": ("ESoundAssetCompressionType (SoundWave.h:347-372) "
                                "has no OGG member in 5.8"),
            "sound_group_rule": ("Music lane -> MUSIC, everything else -> EFFECTS "
                                 "(GNAudioDirector.cpp:1532-1534, :1548-1550)"),
            "save_order": ("task.save=False; the codec/quality/loop/group are "
                           "written after the import and the package is saved "
                           "by UEditorAssetSubsystem::SaveLoadedAsset "
                           "(EditorAssetSubsystem.h:277). EditorAssetLibrary is "
                           "unavailable -- EditorScriptingUtilities is "
                           "EnabledByDefault:false and absent from "
                           "NightWithGrandpa.uproject:16-77."),
        },
        "counts": {
            "clip_ids_in_cpp": len(clips),
            "accepted": len(accepted),
            "refused": len(REFUSALS),
            "warnings": len(WARNINGS),
            "assets_a_real_run_creates": len(accepted) * 2,
        },
        "accepted": accepted,
        "refused": REFUSALS,
        "warnings": WARNINGS,
        "notes": NOTES,
        "capabilities": CAPS,
    }
    with open(REPORT_JSON, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, default=str)
    return payload


# ---------------------------------------------------------------------------
# 9.  SELF-TEST -- the validator must be able to reject
# ---------------------------------------------------------------------------
# Audio/Generated/MANIFEST.md:46 and :215 make this a project rule, not a
# preference: "A metric that has never rejected anything is not a metric, so
# loop_regression_check() injects two holes [...] and every run". The same
# applies to the gates below. Each case synthesises a file that trips exactly
# one rule, runs the REAL validate() over it, and asserts the rule fired. A
# silent pass here is a failure, not a success.

def _write_wav(path, channels, rate, bits, fill):
    """Write a canonical PCM WAV whose payload is `fill` scaled to `bits`."""
    import numpy as np
    if bits == 16:
        data = (np.asarray(fill) * 32767.0).astype("<i2").tobytes()
    else:
        raw = (np.asarray(fill) * 8388607.0).astype(np.int32).reshape(-1, 1)
        b = np.empty((raw.shape[0], 3), dtype=np.uint8)
        b[:, 0] = (raw[:, 0] & 0xFF).astype(np.uint8)
        b[:, 1] = ((raw[:, 0] >> 8) & 0xFF).astype(np.uint8)
        b[:, 2] = ((raw[:, 0] >> 16) & 0xFF).astype(np.uint8)
        data = b.tobytes()
    block = channels * (bits // 8)
    hdr = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVE"
    hdr += b"fmt " + struct.pack("<I", 16) + struct.pack(
        "<HHIIHH", 1, channels, rate, rate * block, block, bits)
    hdr += b"data" + struct.pack("<I", len(data))
    with open(path, "wb") as fh:
        fh.write(hdr + data)


def self_test():
    import numpy as np
    import tempfile

    say()
    say("=" * 78)
    say("SELF-TEST -- every refusal rule must fire on a synthetic file")
    say("=" * 78)
    _load_true_peak()

    clip = {"id": "SYNTH", "looped": False, "lane": "Generated"}
    n = 4800
    tone = 0.3 * np.sin(2 * np.pi * 440.0 * np.arange(n) / 48000.0)

    cases = [
        # (name, kwargs, fill, expected substring in the refusal reasons)
        ("not-a-riff", dict(), None, "not a RIFF"),
        ("silence", dict(channels=1, rate=48000, bits=16), np.zeros(n), "digital silence"),
        ("hard-clip", dict(channels=1, rate=48000, bits=16),
         np.sign(tone) * 1.0, "hard clipping"),
        ("wrong-rate", dict(channels=1, rate=44100, bits=16), tone, "sample rate"),
        ("three-channel", dict(channels=3, rate=48000, bits=16),
         np.repeat(tone[:, None], 3, axis=1), "channels"),
        ("too-short", dict(channels=1, rate=48000, bits=16), tone[:4], "duration"),
        ("dead-channel", dict(channels=2, rate=48000, bits=16),
         np.stack([tone, np.zeros(n)], axis=1), "dead channel"),
        ("odd-depth", dict(channels=1, rate=48000, bits=32), tone, "bit depth"),
    ]

    # 8-bit / 32-bit payloads are not representable by _write_wav, so the
    # odd-depth case uses a hand-built header with no payload claim.
    tmp = tempfile.mkdtemp(prefix="gn_audio_selftest_")
    say("  scratch: %s" % tmp)
    passed = 0
    for name, kw, fill, expect in cases:
        path = os.path.join(tmp, name + ".wav")
        if name == "not-a-riff":
            with open(path, "wb") as fh:
                fh.write(b"NOTARIFF" + b"\x00" * 64)
        elif name == "odd-depth":
            with open(path, "wb") as fh:
                fh.write(b"RIFF" + struct.pack("<I", 36) + b"WAVE")
                fh.write(b"fmt " + struct.pack("<I", 16)
                         + struct.pack("<HHIIHH", 1, 1, 48000, 192000, 4, 32))
                fh.write(b"data" + struct.pack("<I", 4) + b"\x00" * 4)
        else:
            _write_wav(path, fill=fill, **kw)
        meas_err = ""
        try:
            rec = measure(path, want_loop=False)
        except Exception as exc:                                 # noqa: BLE001
            rec = None
            meas_err = "%s: %s" % (type(exc).__name__, exc)
        if rec is None:
            ok = expect in meas_err
            detail = "refused at READ: %s" % meas_err
        else:
            ok_ok, bad, _w = validate(rec, clip)
            ok = (not ok_ok) and any(expect in b for b in bad)
            detail = "reasons: %s" % ("; ".join(bad) if bad else "NONE (BUG)")
        say("  %-14s %s  %s" % (name, "PASS" if ok else "FAIL", detail))
        passed += 1 if ok else 0

    say()
    say("  %d/%d refusal rules fired" % (passed, len(cases)))
    if passed != len(cases):
        raise IngestError(
            "self-test failed: %d of %d refusal rules did NOT fire. A gate "
            "that cannot reject is not a gate. Fix the rule before trusting a "
            "clean dry run." % (len(cases) - passed, len(cases)))
    say("  self-test PASS")
    return True


# ---------------------------------------------------------------------------
# 10.  MAIN
# ---------------------------------------------------------------------------

def main(mode="dry", lossy_codec=LOSSY_DEFAULT_CODEC,
         lossy_quality=LOSSY_DEFAULT_QUALITY, measure=True, selftest=False):
    if mode == "execute" and lossy_codec not in LOSSY_CODEC_CHOICES:
        raise IngestError("--lossy-codec %r is not one of %s. OGG is "
                          "deliberately not offered: it is not a member of "
                          "ESoundAssetCompressionType in UE 5.8."
                          % (lossy_codec, list(LOSSY_CODEC_CHOICES)))
    t0 = time.time()
    # Globals are per-run, not per-session. main() is called twice in the
    # editor (dry, then execute) and without this reset the report would carry
    # the dry run's warnings into the real one and the counts would be doubled.
    del LINES[:]
    del WARNINGS[:]
    del NOTES[:]
    del REFUSALS[:]
    CAPS.clear()
    say("################ AUDIO INGEST START (%s) ################" % mode.upper())
    try:
        if selftest:
            self_test()
        accepted, clips, _by_lane = build_plan(measurements=measure)
        manifest = write_manifest(accepted, clips, lossy_codec, lossy_quality)
        write_plan(accepted, clips, lossy_codec, lossy_quality, measure)
        say()
        say("-- 6. artefacts --")
        say("  %s   (%d clips)" % (MANIFEST_JSON, len(manifest["clips"])))
        say("  %s   (paste-ready C++, %d rows)"
            % (MANIFEST_CPP, len(manifest["clips"])))
        say("  %s   (per-clip validation record)" % REPORT_JSON)

        if mode == "execute":
            run_import(accepted, lossy_codec, lossy_quality)
        else:
            say()
            say("-- 7. to actually import --")
            say("  This run imported NOTHING. That was the point.")
            say("  Inside the editor:")
            say('    exec(open(r"%s").read())' % os.path.abspath(__file__))
            say('    main(mode="execute")')
            say("  Or headless (this still needs an editor session, because the")
            say("  import path is unreal.SoundFactory + UEditorAssetSubsystem):")
            say('    %s %s --execute'
                % (sys.executable, os.path.abspath(__file__)))
    finally:
        say()
        say("################ AUDIO INGEST END (%.1f s) ################"
            % (time.time() - t0))
        if WARNINGS:
            say("---- %d WARNING(S) ----" % len(WARNINGS))
            for w in WARNINGS:
                say("  W: " + w)
        if NOTES:
            say("---- %d NOTE(S) ----" % len(NOTES))
            for n in NOTES:
                say("  N: " + n)
        if REFUSALS:
            say("---- %d REFUSAL(S) ----" % len(REFUSALS))
            for r in REFUSALS:
                say("  R: %s :: %s" % (r["where"], r["reason"]))
        os.makedirs(STAGING_AUDIO, exist_ok=True)
        try:
            with open(REPORT_TXT, "w", encoding="utf-8") as fh:
                fh.write("\n".join(LINES) + "\n")
            say("report: %s" % REPORT_TXT)
        except Exception as exc:                                 # noqa: BLE001
            print("could not write %s: %s" % (REPORT_TXT, exc))
    return {"accepted": len(accepted), "refused": len(REFUSALS)}


if __name__ == "__main__":
    _ap = argparse.ArgumentParser(
        description="Import the 61 non-voice clips as SoundWave assets into "
                    "/Game/Audio and /Game/Audio_Lossy. Dry run by default.")
    _ap.add_argument("--dry-run", action="store_true",
                     help="validate and plan, import nothing (THE DEFAULT)")
    _ap.add_argument("--execute", action="store_true",
                     help="really import. Requires the Unreal editor's Python "
                          "interpreter (the `unreal` module).")
    _ap.add_argument("--lossy-codec", default=LOSSY_DEFAULT_CODEC,
                    choices=list(LOSSY_CODEC_CHOICES),
                    help="per-asset SoundAssetCompressionType for the lossy "
                         "tier. OGG is not offered: 5.8 has no OGG member in "
                         "ESoundAssetCompressionType (SoundWave.h:347-372).")
    _ap.add_argument("--lossy-quality", type=int, default=LOSSY_DEFAULT_QUALITY,
                    help="USoundWave::CompressionQuality, 1..100, 100 = best "
                         "quality (SoundWave.h:427).")
    _ap.add_argument("--no-measure", action="store_true",
                     help="skip the audio measurement pass (structure only)")
    _ap.add_argument("--self-test", action="store_true",
                     help="synthesise one bad file per refusal rule and assert "
                          "the rule fires. Runs before the plan. A gate that "
                          "cannot reject is not a gate (MANIFEST.md:215).")
    # parse_known_args, NOT parse_args.  Under -ExecutePythonScript= sys.argv is
    # Unreal's own command line, and a strict parser exits 2 with a usage error
    # on the first token it does not recognise.  Every sibling script in this
    # tree already uses parse_known_args for exactly this reason
    # (author_cutscenes.py:1363, setup_cloak_cloth.py:1969,
    # ingest_level_materials.py:2387, fix_doubled_texture_refs.py:701); this
    # file was the one outlier.  Unknown tokens are reported, not fatal.
    _args, _unknown = _ap.parse_known_args()
    if _unknown:
        say("NOTE: %d unrecognised argument(s) ignored (this is expected under "
            "-ExecutePythonScript=, where sys.argv is Unreal's own command "
            "line): %s" % (len(_unknown), " ".join(_unknown[:6])))

    # MODE is the authority.  --execute can only ever ADD a write on top of
    # MODE = "REAL"; on its own it can no longer authorise one, because the
    # editor cannot deliver it and a flag that arrives only sometimes is not a
    # guard.
    execute = bool(_args.execute)
    if MODE == "DRY" and execute:
        say("!! MODE = \"DRY\" at the top of ingest_audio.py, so --execute is "
            "REFUSED: nothing will be imported.")
        say("!! Set MODE = \"REAL\" in the file to import. Do not do that until "
            "the dry-run report has been read.")
        execute = False

    if MODE not in ("DRY", "REAL"):
        raise SystemExit('MODE must be "DRY" or "REAL", got %r' % (MODE,))

    _mode = "execute" if execute else "dry"
    if execute:
        # Deliberate hard stop: `unreal` only exists inside the editor, and an
        # "execute" that silently degraded into a dry run would be the worst
        # possible failure for a script whose whole job is to be trustworthy.
        # Note this tests the EFFECTIVE flag, not _args.execute, so the
        # SystemExit cannot fire after MODE = "DRY" already refused the write.
        try:
            import unreal                                          # noqa: F401
        except ImportError:
            raise SystemExit(
                "An import needs the Unreal editor's Python. Run it from the "
                "editor's Python console instead:\n"
                '  exec(open(r"%s").read())\n'
                '  main(mode="execute")' % os.path.abspath(__file__))
    main(mode=_mode, lossy_codec=_args.lossy_codec,
         lossy_quality=_args.lossy_quality, measure=not _args.no_measure,
         selftest=_args.self_test)
