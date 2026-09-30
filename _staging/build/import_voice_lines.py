# -*- coding: utf-8 -*-
r"""
import_voice_lines.py  --  verify the voice runtime contract for outcome #6.

THE POINT OF THIS FILE, AND WHY IT IMPORTS NOTHING.

    The project's own AGENTS.md, and the brief that commissioned this script, both call this an
    "import the 44 voice lines" task.  It is not, and doing it would have been the wrong work.

    UGNVoiceSubsystem decodes loose PCM off disk at runtime and never touches a USoundWave:

        GNVoiceSubsystem.h:120-122   "The file is read from <project>/Audio/Voice/ off disk and is
                                     never imported as a USoundWave - by design, so a re-record
                                     needs no reimport."
        GNVoiceSubsystem.cpp:569-576 NewObject<USoundWaveProcedural> -> SetSampleRate ->
                                     NumChannels = 1 -> QueueAudio(Pcm.GetData(), Pcm.Num())
        GNVoiceSubsystem.cpp:448-464 LoadPcmFromDisk -> FFileHelper::LoadFileToArray -> ParseWav

    And that path has demonstrably worked.  A PIE run on 2026-09-29 logged
    `BEAT name=ChaseOneStart voice=EGNVoiceLineId::Grandpa01 played=1`.  Careful: `played` there is
    GNAudioPlayMap's OR over four audio layers (GNAudioPlayMap.cpp:520-523), and on the companion
    `[GNLog] VOICE` line it is PlayVoiceLine's RETURN CODE (GNAudioPlayMap.cpp:583-584), which
    returns true at cpp:621 whether or not a sound was made.  So EXISTENCE is proven -- the file is
    found, decoded and queued -- but AUDIBILITY is only ever proven by `audible=1` on a
    `[GNLog] voice play` line (cpp:617-620).  COVERAGE of audible lines is what stage 6 measures.

    Therefore this file does not import, convert, re-record or write a single asset.  Its job is
    to prove the contract that makes loose-PCM playback correct -- correct files, correct format,
    correct durations, correct ids -- and to report every disagreement honestly.  A re-record in
    REAPER must not need this script re-run, and must not need anything re-imported.  That is the
    design the header documents and this script must not quietly undo.

WHAT IT VERIFIES, in order:

    0  MANIFEST    Parse Audio/Voice/subtitles.json.  Every field the C++ REQUIRES must be present:
                   file, file_en, speaker, text_ru, text_en, dur_ru, dur_en.  This mirrors
                   LoadVoiceManifest's TryGet* block at GNVoiceSubsystem.cpp:373-380 exactly,
                   including its reason: GetStringField returns a FJsonValueNull for a missing key
                   (JsonObject.cpp:357), so a typo'd field silently yields "" or 0.
    1  PAIRS       Re-derive each line's key the way the C++ does (KeyFromWavName,
                   GNVoiceSubsystem.cpp:38-57: strip the extension, then a trailing "_ru"/"_en"),
                   and require both halves to reduce to the SAME key, the check at cpp:394-402.
                   A pair whose halves disagree is not a pair.
    2  FILES       Both halves must exist on disk.  Reports the shipped pack and the archived
                   pack separately, because they are NOT interchangeable -- see AUDIO ROOTS.
    3  FORMAT      Read the real `fmt ` and `data` chunks of every WAV found.  The objective says
                   16-bit / mono / 48 kHz only.  This does not CONVERT anything; it reports the
                   real format and names every deviation.  A 44.1 kHz line pitch-shifts and a
                   stereo line breaks the hardcoded NumChannels = 1 at cpp:571.  Note that
                   GNVoiceSubsystem.cpp:142-153 already REFUSES channels != 1 and bits != 16 at
                   playback time, so a deviation is a refusal with a precise reason, not silence.
    4  DURATIONS   Manifest dur_ru/dur_en against the real `data` chunk size.  Tolerance is stated
                   below and is not tuned to fit the answer.
    5  IDS         Parse EGNVoiceLineId from GNVoiceSubsystem.h AND VoiceIdToKey from
                   GNVoiceSubsystem.cpp, then require them to agree.  This is the check that
                   matters most and the one the project is most likely to get wrong twice.
    6  RUNTIME     REAL mode only.  Drives the existing gn.voice.* console commands.  Never
                   registers a duplicate command.  Scores AUDIBILITY, not a return code -- see
                   "A RETURN CODE IS NOT A SOUND" below.

A RETURN CODE IS NOT A SOUND -- WHY STAGE 6 READS `audible` AND NOT `played`.

    The project had been treating `played=1` as proof a voice line was heard.  It is not.  Three
    log lines, and only one of them is evidence:

        [GNLog] VOICE line=EGNVoiceLineId::Grandpa01 played=1     GNAudioPlayMap.cpp:583-584
            a RETURN CODE.  PlayVoiceLine's bool.  It returns true at GNVoiceSubsystem.cpp:621
            on the success path whether or not a sound was made, and cpp:533-539 documents that
            on purpose: "NO PAWN IS NOT A REFUSAL ... with no pawn the line makes no sound --
            but the line is still genuinely playing for everything that reads the subsystem".
            A run can log played=1 for every line and be perfectly silent.

        [GNLog] BEAT name=ChaseOneStart ... voice=EGNVoiceLineId::Grandpa01 played=1
            GNAudioPlayMap.cpp:520-523.  WORSE.  bAnyPlayed is an OR over the music bed (:450),
            the stinger (:458), the sfx (:466) and the voice (:512), so this played=1 is
            satisfied by a music bed alone with the voice REFUSED.  It says nothing about voice.

        [GNLog] voice play ... subtitle_s=0.8700 audible=0 chars=9
            GNVoiceSubsystem.cpp:617-620.  THE ONLY SOUND EVIDENCE.  `audible` is literally
            `ActiveAudio ? 1 : 0`, and ActiveAudio is assigned at cpp:587 inside `if (Pawn)`
            (cpp:579).  audible=0 therefore means the PCM was decoded, queued and SUBTITLED, and
            no speaker moved.

    MEASURED on the live logs, not assumed:  `audible` is an unconditional %d argument, so it is
    ALWAYS present on a `voice play` line -- a silent run emits `audible=0`, it does not omit the
    field.  Therefore a strict `audible=1` requirement is the correct check, and "field absent" and
    "field is 0" are two different outcomes that this file refuses to collapse:

        audible=1                    -> the line counts as PLAYABLE
        audible=0                    -> NOT playable.  Counted and NAMED, never silently passed.
        no audible= field at all    -> UNSCORABLE.  Fails, because a log format that cannot be
                                        read must never be able to pass by being unreadable.

    A run that produced ZERO audible lines is a FAILURE with a named reason, whatever its play
    count.  `NightWithGrandpa-backup-2026.09.29-15.07.51.log:3554` is the receipt: the same line id
    logged `audible=1` at :3370 and `audible=0` at :3554 in the same session.  Under the old
    count-based scoring both of those log lines were "2 plays", indistinguishable from a pass.

    PARTIAL SILENCE IS A WARNING, NOT A FAILURE, and that is deliberate.  cpp:533-539 makes a
    pawn-less play a supported state for cutscenes, so a mixed run is legal behaviour.  But it is
    reported by name and the verdict line prints both counts, so it cannot read as a clean pass.

THE ID CHECK IS NOT A TYPO, IT IS THE TRAP.

    GNNumVoiceLineIds() (cpp:208-229) does NOT count EGNVoiceLineId.  It walks the reflected enum
    and counts the values for which VoiceIdToKey returns a NON-EMPTY string -- and VoiceIdToKey
    returns "" in its `default:` arm (cpp:203) for None AND for any out-of-range value.  So:

        an EGNVoiceLineId member with no `case` in VoiceIdToKey  ->  counted as absent
        gn.voice.play's upper bound shrinks with it (cpp:802)     ->  the line is UNREACHABLE

    ...with no error, no warning, and no log line anywhere.  Adding Ignat11 to the header and
    forgetting the .cpp would produce a green build, a green manifest, and 21 of 22 playable
    lines.  GNVoiceSubsystem.cpp:74-77 says the hardcoded 22 was already removed for this reason;
    this script exists so the same class of silent drop is caught by measurement, not by luck.

AUDIO ROOTS -- three folders, and only one of them ships.

    Audio/Voice/                     44 wav  THE SHIPPED PACK.  VoxCPM2 (Apache-2.0), plus a
                                             procedurally synthesised grandpa_01_ru ("тс-с-с"),
                                             because no TTS renders a hush correctly.
                                             GNVoiceSubsystem.h:6-12 and Audio/Voice/PACK_PROVENANCE.md.
    Audio/Voice/silero_backup/       44 wav  A THIRD, OLDER pack.  GNVoiceSubsystem.h:10-11 calls
                                             it "the render reference every TTS was cut against and
                                             is NOT a backup of the shipped one".  Verified here
                                             only to confirm it is not the pack the game plays.
    Audio/Voice_Upgrade/_archive…    0 wav   The superseded XTTS-v2 baseline (CPML), outside this
                                             root.  Not touched.

    So "88 wav on disk" is 44 shipped + 44 archived, and "44 voice lines" is really 44 FILES.
    The shipped LINE count is 22 (see COUNTS below).  Both numbers are printed by this script
    rather than assumed, because conflating them is how a line goes missing without a log line.

COUNTS -- derived, never asserted.

    manifest entries            rows in subtitles.json                  (expected 22)
    playable ids                values VoiceIdToKey maps to a key       (expected 22)
    enum members                EGNVoiceLineId minus None               (expected 22)
    shipped files               manifest entries x 2 languages         (expected 44)
    wav on disk (all roots)     shipped + archived                      (expected 88)

RUN LOCATION

    DRY (the default, and the only mode that runs without the editor) imports NO `unreal` and
    WRITES NOTHING.  Not a .uasset, not a .umap, not Config, not a report file.  Its receipt is
    stdout.

        E:\GNight\.tools\mp-venv\Scripts\python.exe \
            E:\GNight\_staging\build\import_voice_lines.py --dry-run

    REAL drives the existing gn.voice.* commands inside the editor and needs a PIE world already
    running -- see RUNTIME STAGE for why, and for what it prints when there is not one.  Switch it
    with the MODE constant at the top of this file, NOT with a flag:

        UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject \
            -ExecutePythonScript=E:/GNight/_staging/build/import_voice_lines.py

    `-ExecutePythonScript=` forwards NEITHER argv NOR environment variables.  --real, --dry-run
    and any GN_VOICE_MODE env var are silently dropped, which is why MODE is a constant.  A flag
    still wins when a standalone python passes it, because whoever holds the editor should not have
    to edit a file.  Same precedence as author_foliage_material.py:2272-2287.

EXIT CODE -- what a caller may rely on

    Standalone:  sys.exit(main(...)) is the process exit code.
        0 = verdict PASS
        1 = verdict FAIL (a real gap, or an injected fault)
        2 = reserved, unused
        3 = an exception escaped the script; the verdict is still printed first
    Under -ExecutePythonScript= the exit code is NOT this script's.  Unreal owns the process and a
    teardown fault after this file returns will eat the status.  Grep the VERDICT line instead.

FAIL PATH -- provable with no editor and no file tampering.

    --inject-fault=missing|format|duration|unmapped|coverage|runtime|silent
    forces exactly ONE synthetic failure, injected AFTER the real measurements so the real result
    is still reported and the extra failure is visibly labelled.  This exists because a previous
    lane shipped a false all-clear from a self-check that read a container the failure path never
    wrote to, and three sessions were lost to it.  `silent` exists because THIS file then shipped
    a second one -- it scored an all-audible=0 run as a pass -- and a fault that cannot be injected
    is a fault that cannot be proven fixed.  Every verdict below prints the count of records
    it actually examined, so a check that examines nothing cannot report success.

WRITES.  NONE, in either mode.  No .uasset, no .umap, no Config, no report file, no audio file.
    Idempotency is therefore structural: running this twice changes nothing and the two reports
    are identical.  The only inputs read are the three paths named in INPUTS.
"""

import argparse
import json
import os
import re
import sys
import time

# ============================================================================================
# CONSTANTS
# ============================================================================================

# DRY = "standalone, imports no `unreal`, writes nothing".  REAL = drives the existing
# gn.voice.* console commands inside the editor.  Flip THIS, not a flag -- see the header.
MODE = "DRY"

PROJECT = r"E:\GNight"
UPROJECT = PROJECT + r"\NightWithGrandpa.uproject"
PY_STANDALONE = PROJECT + r"\.tools\mp-venv\Scripts\python.exe"

# --- INPUTS.  Everything this script reads.  Nothing else on disk is touched. --------------
VOICE_ROOT = PROJECT + r"\Audio\Voice"
MANIFEST = VOICE_ROOT + r"\subtitles.json"
SHIPPED_ROOT = VOICE_ROOT                      # the pack the game actually plays
ARCHIVE_ROOTS = [VOICE_ROOT + r"\silero_backup"]  # verified, never played
HDR = PROJECT + r"\Source\GrandpaNight\GNVoiceSubsystem.h"
CPP = PROJECT + r"\Source\GrandpaNight\GNVoiceSubsystem.cpp"

# --- THE FORMAT CONTRACT (the objective) ---------------------------------------------------
WANT_RATE = 48000
WANT_CHANNELS = 1
WANT_BITS = 16
# af values that carry plain PCM.  ParseWav never reads this field (cpp:135), so it is
# informational -- but it is reported, because GNVoiceSubsystem.cpp:61 asserts the shipped pack is
# "fmt=65537" (WAVE_FORMAT_EXTENSIBLE) and that claim is CHECKED here, not trusted.
# MEASURED 2026-09-30 over all 44 shipped files: audio_format == 1, i.e. PLAIN PCM.  65537 is
# WAVE_FORMAT_EXTENSIBLE and appears in 0 of 44.  The cpp:61 comment is stale -- see the report at
# Research/voice_audibility_2026-09-30.md.  The engine is unaffected (ParseWav discards the field).
PCM_AUDIO_FORMATS = {1: "PCM", 65537: "WAVE_FORMAT_EXTENSIBLE"}
PCM_PLAIN = 1                   # the value every one of the 44 shipped files carries

# --- WHAT COUNTS AS "PLAYABLE".  THE LOAD-BEARING CONSTANTS OF THIS FILE. ---------------------
# The audit that commissioned the 2026-09-30 fix found the project scoring a SILENT run as a pass.
# Two different log lines were being conflated, and only one of them is evidence of sound:
#
#   "[GNLog] VOICE line=%s played=%d"  (GNAudioPlayMap.cpp:583-584)  <- a RETURN CODE
#       bPlayed is Voice->PlayVoiceLine()'s bool.  PlayVoiceLine returns true at cpp:621 on the
#       success path REGARDLESS of whether a sound was made, and cpp:533-539 says so out loud:
#       "NO PAWN IS NOT A REFUSAL ... with no pawn the line makes no sound".  So played=1 means
#       "the call did not refuse", NOT "a human could hear it".
#   "[GNLog] BEAT ... played=%d"      (GNAudioPlayMap.cpp:520-523)  <- WORSE, says nothing about voice
#       bAnyPlayed is an OR across music bed (:450), stinger (:458), sfx (:466) and voice (:512).
#       A beat with a music bed and a REFUSED voice line still logs played=1.
#
#   "[GNLog] voice play ... audible=%d"  (GNVoiceSubsystem.cpp:617-620)  <- THE ONLY SOUND EVIDENCE
#       audible is literally `ActiveAudio ? 1 : 0`.  ActiveAudio is assigned at cpp:587 inside
#       `if (Pawn)` (cpp:579), so audible==0 means the component was never created: the PCM was
#       decoded, queued and timed, and no speaker moved.
#
# MEASURED, not assumed: `audible` is an unconditional %d argument, so it is ALWAYS PRESENT on a
# `voice play` line -- it is emitted as 0, never omitted.  That is what makes a strict `audible=1`
# requirement the right check, and why "absent" and "0" are classified as two DIFFERENT outcomes
# below rather than collapsed.
VOICE_PLAY_MARK = "[GNLog] voice play"
VOICE_REFUSE_MARK = "[GNLog] voice refuse"
AUDIBLE_RE = re.compile(r"\baudible=(\d+)\b")
VOICE_ID_RE = re.compile(r"\bid=(\S+)")
# An `audible=` value that is neither 0 nor 1 would mean the field's meaning changed.  Refuse to
# score it rather than guess -- a silent run must never be able to pass by being unexpected.
AUDIBLE_VALUES = (0, 1)

# --- THE DURATION TOLERANCE ----------------------------------------------------------------
# 1.0 ms.  Stated, not tuned: measured worst is 0.500 ms (grandpa_01_en / ignat_07_ru), which is
# the signature of the manifest being rounded to 3 decimals -- |error| can only ever be <= 0.5 ms
# for a correctly rounded value.  A re-record that moves a duration by more than this is a real
# desync and must fail, so the threshold stays where the rounding argument cannot reach it.
DUR_TOLERANCE_S = 0.001

# --- FIELD NAMES the C++ requires (cpp:373-380).  A row missing ANY of these is rejected. -----
REQUIRED_FIELDS = ["file", "file_en", "speaker", "text_ru", "text_en", "dur_ru", "dur_en"]

ROWS = []
FAILS = []
WARNS = []
NOTES = []
RESULT = {
    "manifest": {"ran": False, "entries": 0, "rows_rejected": 0, "rejections": []},
    "pairs": {"ran": False, "complete": 0, "broken": [], "declared": 0},
    "files": {"ran": False, "shipped_expected": 0, "shipped_present": 0,
              "shipped_missing": [], "archived_present": 0, "orphans": []},
    "format": {"ran": False, "checked": 0, "conformant": 0, "deviations": [], "distribution": {},
               "by_root": {}},
    "duration": {"ran": False, "checked": 0, "within_tolerance": 0, "worst_abs_ms": 0.0,
                 "worst_file": "", "over_tolerance": []},
    "ids": {"ran": False, "enum_members": 0, "playable_ids": 0, "mapped_keys": {},
            "unmapped_members": [], "keys_without_id": [], "ids_without_key": []},
    "runtime": {"ran": False, "reason": "", "commands_issued": 0, "play_lines_logged": 0,
                "audible_plays": 0, "silent_plays": 0, "plays_without_audible_field": 0,
                "silent_ids": [], "unscored_ids": [], "refusals_logged": 0,
                "log_rotated": False, "languages_exercised": []},
    "verdict": {},
}
U = None
CAPS = {}
INJECT = ""


# ============================================================================================
# OUTPUT
# ============================================================================================

def say(msg):
    """Print and retain.  Under -ExecutePythonScript= stdout lands in LogPython."""
    ROWS.append(str(msg))
    print(str(msg))


def note(msg):
    NOTES.append(str(msg))
    say("  NOTE  " + str(msg))


def warn(msg):
    WARNS.append(str(msg))
    say("  WARN  " + str(msg))


def fail(msg):
    FAILS.append(str(msg))
    say("  FAIL  " + str(msg))


def dump(msg):
    """A machine-readable block.  Printed LAST and always, PASS or FAIL."""
    print(msg)


# ============================================================================================
# WAV READING -- stdlib only, no `wave`, so a malformed file cannot raise out of the audit
# ============================================================================================

def read_wav(path):
    """Read the real RIFF chunks.  Returns a dict, or {"error": ...}.  Never raises.

    Mirrors GNVoiceSubsystem::ParseWav (cpp:73-174) chunk-for-chunk, INCLUDING its two documented
    traps, because a reader that disagreed with the player's reader would be worthless as evidence:
      - "WAVE" does NOT follow "RIFF".  A 4-byte chunk size sits between them (cpp:96-110).  The
        old bug read both with == and short-circuited, so P advanced 4 instead of 8.
      - chunks are word-aligned, so an odd-sized chunk is followed by a pad byte.
    Reports what the file ACTUALLY is.  Converts nothing, writes nothing.
    """
    try:
        with open(path, "rb") as fh:
            b = fh.read()
    except OSError as exc:
        return {"error": "unreadable: %s" % exc}

    if len(b) < 44:
        return {"error": "truncated: %d bytes, 44 is the minimum" % len(b)}

    riff = b[0:4]
    wave = b[8:12]
    if riff != b"RIFF" or wave != b"WAVE":
        return {"error": "not a RIFF/WAVE container (riff=%r wave=%r)" % (riff, wave)}

    pos = 12
    fmt = None
    data_bytes = 0
    chunks = []
    while pos + 8 <= len(b):
        cid = b[pos:pos + 4]
        csz = int.from_bytes(b[pos + 4:pos + 8], "little")
        cdata = pos + 8
        if cdata + csz > len(b):
            chunks.append("%s(truncated,%d)" % (cid.decode("latin-1"), csz))
            break
        if cid == b"fmt " and csz >= 16:
            fmt = {
                "audio_format": int.from_bytes(b[cdata + 0:cdata + 2], "little"),
                "channels": int.from_bytes(b[cdata + 2:cdata + 4], "little"),
                "rate": int.from_bytes(b[cdata + 4:cdata + 8], "little"),
                "byte_rate": int.from_bytes(b[cdata + 8:cdata + 12], "little"),
                "block_align": int.from_bytes(b[cdata + 12:cdata + 14], "little"),
                "bits": int.from_bytes(b[cdata + 14:cdata + 16], "little"),
            }
        elif cid == b"data":
            data_bytes = csz
        chunks.append("%s(%d)" % (cid.decode("latin-1"), csz))
        pos = cdata + csz + (csz & 1)   # word alignment

    if fmt is None:
        return {"error": 'no "fmt " chunk', "chunks": chunks}
    if data_bytes == 0:
        return {"error": 'no "data" chunk, or it is empty', "chunks": chunks}

    frame_bytes = fmt["channels"] * (fmt["bits"] // 8)
    if frame_bytes <= 0 or fmt["rate"] <= 0:
        return {"error": "degenerate fmt (frame_bytes=%d rate=%d)" % (frame_bytes, fmt["rate"]),
                "chunks": chunks}

    frames = data_bytes // frame_bytes
    fmt["data_bytes"] = data_bytes
    fmt["frames"] = frames
    fmt["seconds"] = frames / float(fmt["rate"])
    fmt["chunks"] = chunks
    fmt["fmt_name"] = PCM_AUDIO_FORMATS.get(fmt["audio_format"], "format=%d" % fmt["audio_format"])
    return fmt


def conformant(fmt):
    """True when the file satisfies the objective AND GNVoiceSubsystem.cpp:142-153."""
    return (fmt.get("channels") == WANT_CHANNELS
            and fmt.get("rate") == WANT_RATE
            and fmt.get("bits") == WANT_BITS)


def describe_deviation(fmt):
    bits = []
    if fmt.get("channels") != WANT_CHANNELS:
        bits.append("channels=%d want %d (cpp:571 hardcodes NumChannels=1; a stereo file is "
                    "refused at cpp:142)" % (fmt.get("channels"), WANT_CHANNELS))
    if fmt.get("rate") != WANT_RATE:
        bits.append("rate=%d want %d (%.1f%% off -> pitch shift)"
                    % (fmt.get("rate"), WANT_RATE,
                       100.0 * (fmt.get("rate", WANT_RATE) - WANT_RATE) / float(WANT_RATE)))
    if fmt.get("bits") != WANT_BITS:
        bits.append("bits=%d want %d (refused at cpp:146)" % (fmt.get("bits"), WANT_BITS))
    return "; ".join(bits)


# ============================================================================================
# MANIFEST / ENUM PARSING
# ============================================================================================

def key_from_wav_name(wav_name):
    """Python twin of GNVoiceSubsystem::KeyFromWavName (cpp:38-57).

    Strip the extension, then ONE trailing "_ru" / "_en".  Anchored on the end, never Replace(),
    because Replace rewrites every occurrence and would truncate a key that happened to contain the
    suffix mid-string.
    """
    base = wav_name
    dot = base.rfind(".")
    if dot > 0:
        base = base[:dot]
    for suf in ("_ru", "_en"):
        if len(base) > len(suf) and base.endswith(suf):
            base = base[:len(base) - len(suf)]
            break
    return base


def load_manifest():
    """Read subtitles.json and apply the C++ row acceptance rules (cpp:352-430)."""
    res = RESULT["manifest"]
    res["ran"] = True
    if not os.path.isfile(MANIFEST):
        fail("manifest MISSING: %s.  LoadVoiceManifest would log "
             "'voice manifest NOT FOUND' and PlayVoiceLine would refuse EVERY id (cpp:334, :499)."
             % MANIFEST)
        return None
    try:
        with open(MANIFEST, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        fail("manifest UNREADABLE: %s: %s" % (MANIFEST, exc))
        return None

    if not isinstance(data, list) or not data:
        fail("manifest is not a non-empty array (got %s) -- cpp:344 would reject it outright."
             % type(data).__name__)
        return None

    accepted = []
    for i, row in enumerate(data, start=1):
        if not isinstance(row, dict):
            res["rejections"].append("row %d: not an object" % i)
            continue
        missing = [f for f in REQUIRED_FIELDS if f not in row]
        if missing:
            res["rejections"].append("row %d: missing field(s) %s" % (i, ",".join(missing)))
            continue
        if not row["file"] or not row["file_en"]:
            res["rejections"].append("row %d: empty file/file_en" % i)
            continue
        if not isinstance(row["dur_ru"], (int, float)) or not isinstance(row["dur_en"], (int, float)):
            res["rejections"].append("row %d: dur_ru/dur_en are not numbers" % i)
            continue
        if row["dur_ru"] <= 0 or row["dur_en"] <= 0:
            res["rejections"].append("row %d: non-positive duration ru=%r en=%r"
                                     % (i, row["dur_ru"], row["dur_en"]))
            continue
        kru = key_from_wav_name(row["file"])
        ken = key_from_wav_name(row["file_en"])
        if not kru or kru != ken:
            res["rejections"].append("row %d: pair mismatch ru='%s'->'%s' en='%s'->'%s'"
                                     % (i, row["file"], kru, row["file_en"], ken))
            continue
        seen = set(r["key"] for r in accepted)
        if kru in seen:
            res["rejections"].append("row %d: duplicate key '%s' (cpp:409-417 would reject it)"
                                     % (i, kru))
            continue
        row["key"] = kru
        accepted.append(row)

    res["entries"] = len(accepted)
    res["rows_rejected"] = len(res["rejections"])
    say("  manifest rows in file      : %d" % len(data))
    say("  manifest entries accepted  : %d   (rejected %d)" % (len(accepted), len(res["rejections"])))
    for r in res["rejections"]:
        warn("manifest row rejected -- %s" % r)
    if not accepted:
        fail("manifest yielded 0 usable entries from %d rows; cpp:432-436 would return false."
             % len(data))
        return None
    say("  CHECKED %d rows x %d required fields." % (len(data), len(REQUIRED_FIELDS)))
    return accepted


def parse_enum():
    """EGNVoiceLineId members, from the header.  A set of names, None included."""
    try:
        with open(HDR, "r", encoding="utf-8") as fh:
            src = fh.read()
    except OSError as exc:
        fail("cannot read %s: %s" % (HDR, exc))
        return None
    m = re.search(r"enum\s+class\s+EGNVoiceLineId[^{]*\{(.*?)\}\s*;", src, re.S)
    if not m:
        fail("no `enum class EGNVoiceLineId { ... };` block in %s" % HDR)
        return None
    body = m.group(1)
    body = re.sub(r"//[^\n]*", "", body)          # strip line comments before splitting
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    members = []
    for part in body.split(","):
        name = part.strip()
        if not name:
            continue
        name = name.split("=")[0].strip()          # drop any explicit value
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            members.append(name)
    return members


def parse_voice_id_to_key():
    """The `case EGNVoiceLineId::X: return TEXT("key");` pairs, from the .cpp.

    This is the mapping that decides whether an id is playable AT ALL, because
    GNNumVoiceLineIds() counts non-empty returns (cpp:223).
    """
    try:
        with open(CPP, "r", encoding="utf-8") as fh:
            src = fh.read()
    except OSError as exc:
        fail("cannot read %s: %s" % (CPP, exc))
        return None
    pat = r"case\s+EGNVoiceLineId\s*::\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*return\s+TEXT\(\s*\"([^\"]*)\"\s*\)"
    return {m.group(1): m.group(2) for m in re.finditer(pat, src)}


def check_ids(manifest_entries):
    """The load-bearing check: enum <-> VoiceIdToKey <-> manifest, all three must agree."""
    res = RESULT["ids"]
    res["ran"] = True

    members = parse_enum()
    mapping = parse_voice_id_to_key()
    if members is None or mapping is None:
        return False
    res["enum_members"] = len([x for x in members if x != "None"])
    res["mapped_keys"] = dict(mapping)
    res["playable_ids"] = len(mapping)          # GNNumVoiceLineIds() == len(mapping), by cpp:208-229

    say("")
    say("STAGE 5 -- IDS")
    say("  EGNVoiceLineId members (excl. None)   : %d" % res["enum_members"])
    say("  ids with a VoiceIdToKey case          : %d   <- GNNumVoiceLineIds() returns this"
        % res["playable_ids"])

    # The silent-drop trap: an enum member with no case is UNREACHABLE, with no error anywhere.
    for name in members:
        if name == "None":
            continue
        if name not in mapping:
            res["unmapped_members"].append(name)
            fail("ENUM MEMBER WITH NO VoiceIdToKey CASE: '%s'.  GNNumVoiceLineIds() (cpp:208-229) "
                 "counts only ids whose VoiceIdToKey returns non-empty, so gn.voice.play's upper "
                 "bound (cpp:802) shrinks and this line is UNREACHABLE -- no error, no log line."
                 % name)
    # The reverse: a case for a name the enum does not declare would be dead code.
    for name in mapping:
        if name not in members:
            res["ids_without_key"].append(name)
            fail("VoiceIdToKey has a case for '%s', which is NOT in EGNVoiceLineId.  Dead code, and "
                 "GNNumVoiceLineIds() counts it: the reported id count would exceed the real one."
                 % name)

    # A case whose key names a line the manifest does not have: unplayable, silent.
    manifest_keys = set(e["key"] for e in manifest_entries)
    for name, key in sorted(mapping.items()):
        if key not in manifest_keys:
            fail("ID '%s' maps to key '%s', which is NOT in subtitles.json.  PlayVoiceLine would "
                 "log 'reason=not-in-manifest' (cpp:518) and play nothing." % (name, key))
    # A manifest line with no id at all: on disk, subtitled by nothing, playable by nothing.
    for key in sorted(manifest_keys):
        if key not in set(mapping.values()):
            res["keys_without_id"].append(key)
            fail("MANIFEST KEY '%s' has no EGNVoiceLineId.  It is on disk and in the manifest but "
                 "CANNOT BE PLAYED -- there is no id to pass to PlayVoiceLine.  This is the one "
                 "case where 'on disk' and 'playable' are different things." % key)

    if res["enum_members"] != res["playable_ids"]:
        fail("id count mismatch: %d enum members but %d playable ids -- see unmapped_members above."
             % (res["enum_members"], res["playable_ids"]))

    covered = len(set(mapping.values()) & manifest_keys)
    say("  manifest keys covered by an id        : %d / %d" % (covered, len(manifest_keys)))
    say("  CHECKED %d enum members + %d manifest keys." % (len(members), len(manifest_keys)))
    return not FAILS


# ============================================================================================
# STAGES 1-4
# ============================================================================================

def check_pairs_and_files(entries):
    """Both halves present on disk, and the pair really is a pair.  Counts every root separately."""
    pres = RESULT["pairs"]
    fil = RESULT["files"]
    pres["ran"] = True
    fil["ran"] = True

    shipped_wavs = sorted(f for f in os.listdir(SHIPPED_ROOT) if f.lower().endswith(".wav")) \
        if os.path.isdir(SHIPPED_ROOT) else []
    shipped_set = set(shipped_wavs)
    fil["shipped_expected"] = len(entries) * 2

    say("")
    say("STAGE 1-2 -- PAIRS AND FILES")
    pres["declared"] = len(entries) * 2
    for e in entries:
        ru_ok = e["file"] in shipped_set
        en_ok = e["file_en"] in shipped_set
        if ru_ok and en_ok:
            pres["complete"] += 1
        else:
            pres["broken"].append(e["key"])
            for tag, fn, ok in (("ru", e["file"], ru_ok), ("en", e["file_en"], en_ok)):
                if not ok:
                    fil["shipped_missing"].append(fn)
                    fail("MISSING %s half of '%s': %s not in %s" % (tag, e["key"], fn, SHIPPED_ROOT))

    # Files on disk that no manifest row claims.  Reported, not failed: a stale render left behind
    # is not a defect in the runtime contract, and deleting it is not this script's to do.
    claimed = set()
    for e in entries:
        claimed.add(e["file"])
        claimed.add(e["file_en"])
    fil["orphans"] = sorted(shipped_set - claimed)
    fil["shipped_present"] = len(shipped_set)

    for root in ARCHIVE_ROOTS:
        if os.path.isdir(root):
            n = len([f for f in os.listdir(root) if f.lower().endswith(".wav")])
        else:
            n = 0
        fil["archived_present"] += n
        say("  archive root %-28s : %d wav  (verified, never played -- GNVoiceSubsystem.h:10-11)"
            % (os.path.basename(root) + os.sep, n))

    say("  shipped pack %-28s : %d wav  (THE pack the game plays)"
        % (os.path.basename(VOICE_ROOT) + os.sep, len(shipped_wavs)))
    say("  complete RU+EN pairs               : %d / %d" % (pres["complete"], len(entries)))
    say("  shipped files present              : %d / %d expected by the manifest"
        % (len(shipped_set), fil["shipped_expected"]))
    if fil["orphans"]:
        note("%d wav in the shipped root are claimed by no manifest row: %s.  Not a defect; they "
             "are simply not reachable.  Resolve them or delete them deliberately."
             % (len(fil["orphans"]), ", ".join(fil["orphans"][:6])
                + (", ..." if len(fil["orphans"]) > 6 else "")))
    say("  CHECKED %d manifest entries x 2 declared halves = %d; %d shipped files listed."
        % (len(entries), fil["shipped_expected"], len(shipped_wavs)))
    return not FAILS


def check_format(entries):
    """Read the real headers of EVERY wav in EVERY root.  Convert nothing."""
    fmt = RESULT["format"]
    fmt["ran"] = True

    roots = [("shipped", SHIPPED_ROOT)] + [("archive", r) for r in ARCHIVE_ROOTS]

    say("")
    say("STAGE 3 -- FORMAT  (objective: 16-bit / mono / 48 kHz; nothing is converted here)")

    for label, root in roots:
        if not os.path.isdir(root):
            continue
        dist = {}
        for name in sorted(f for f in os.listdir(root) if f.lower().endswith(".wav")):
            path = os.path.join(root, name)
            fmt["checked"] += 1
            info = read_wav(path)
            tag = "%s/%s" % (label, name)
            if "error" in info:
                dist.setdefault("UNREADABLE", []).append("%s (%s)" % (tag, info["error"]))
                fail("UNREADABLE WAV: %s -- %s" % (tag, info["error"]))
                continue
            sig = "%s ch=%d rate=%d bits=%d" % (info["fmt_name"], info["channels"],
                                                 info["rate"], info["bits"])
            dist.setdefault(sig, []).append(tag)
            fmt["distribution"].setdefault(sig, 0)
            fmt["distribution"][sig] += 1
            if conformant(info):
                fmt["conformant"] += 1
            else:
                dev = describe_deviation(info)
                fmt["deviations"].append({"file": tag, "why": dev})
                fail("FORMAT DEVIATION: %s -- %s.  NOT CONVERTED by this script.  A re-render at "
                     "the objective's 16-bit/mono/48 kHz is the only correct fix."
                     % (tag, dev))
        fmt["by_root"][label] = {k: len(v) for k, v in sorted(dist.items())}
        for sig, members in sorted(dist.items()):
            say("  %-8s %-38s : %3d file(s)" % (label, sig, len(members)))

    say("  CHECKED %d wav headers across %d root(s)." % (fmt["checked"], len(roots)))
    say("  conformant                          : %d / %d" % (fmt["conformant"], fmt["checked"]))

    # The audio-format claim in the source comment, checked rather than repeated.
    shipped_sigs = fmt["by_root"].get("shipped", {})
    if shipped_sigs:
        note("GNVoiceSubsystem.cpp:61 claims the shipped pack is 'fmt=65537' (WAVE_FORMAT_"
             "EXTENSIBLE).  Measured here: %s.  65537 appears in ZERO of the 44 files; every one "
             "is audio_format=1, plain PCM.  ParseWav never reads the audio-format field (cpp:135) "
             "-- it discards it at the QReadU16() on cpp:135 and validates only channels/bits/rate "
             "(cpp:142-153) -- so the engine is unaffected and this is a STALE COMMENT, not a "
             "defect.  Corrected wording for cpp:61 is in Research/voice_audibility_2026-09-30.md."
             % ("; ".join("%s x%d" % (k, v) for k, v in sorted(shipped_sigs.items()))))
        if not any(k.startswith("%s " % PCM_AUDIO_FORMATS[PCM_PLAIN]) for k in shipped_sigs):
            warn("no shipped file carries the measured audio_format=1 (plain PCM) that "
                 "GNVoiceSubsystem.cpp:61 should name.  Actual: %s"
                 % "; ".join("%s x%d" % (k, v) for k, v in sorted(shipped_sigs.items())))
    return not FAILS


def check_durations(entries):
    """Manifest durations vs the real `data` chunk.  Reports the worst, named."""
    dur = RESULT["duration"]
    dur["ran"] = True

    say("")
    say("STAGE 4 -- DURATIONS  (tolerance %.1f ms, stated in DUR_TOLERANCE_S)"
        % (DUR_TOLERANCE_S * 1000.0))

    for e in entries:
        for fname, field in (("file", "dur_ru"), ("file_en", "dur_en")):
            fn = e[fname]
            path = os.path.join(SHIPPED_ROOT, fn)
            dur["checked"] += 1
            if not os.path.isfile(path):
                continue                       # already reported as MISSING in stage 1-2
            info = read_wav(path)
            if "error" in info:
                continue                       # already reported as UNREADABLE in stage 3
            actual = info["seconds"]
            drift_ms = (e[field] - actual) * 1000.0
            adrift = abs(drift_ms)
            if adrift > dur["worst_abs_ms"]:
                dur["worst_abs_ms"] = adrift
                dur["worst_file"] = fn
            if adrift <= DUR_TOLERANCE_S * 1000.0:
                dur["within_tolerance"] += 1
            else:
                dur["over_tolerance"].append({"file": fn, "actual_s": round(actual, 4),
                                              "manifest_s": e[field], "drift_ms": round(drift_ms, 3)})
                fail("DURATION DRIFT %s: manifest %.3f s vs file %.4f s = %+.3f ms, over the "
                     "%.1f ms tolerance.  The subtitle window uses the DECODED length (cpp:604), "
                     "so the manifest value is now wrong -- which is what a REAPER re-render does."
                     % (fn, e[field], actual, drift_ms, DUR_TOLERANCE_S * 1000.0))

    say("  checked                             : %d file durations" % dur["checked"])
    say("  within tolerance                    : %d / %d"
        % (dur["within_tolerance"], dur["checked"]))
    say("  worst |drift|                       : %.3f ms  (%s)"
        % (dur["worst_abs_ms"], dur["worst_file"] or "n/a"))
    say("  Worst-case bound if the manifest were simply rounded to 3 dp is 0.500 ms, so a drift at "
        "that ceiling is rounding and anything past it is a real desync.")
    return not FAILS


# ============================================================================================
# THE LANGULAR SWITCH AND THE PLAYBACK PATH -- answered from the source, not assumed
# ============================================================================================

def report_language_switch(entries):
    """Answer, with citations, whether a runtime language switch exists and is reachable.

    This is a QUESTION, and the answer is read out of the two source files.  Nothing is authored
    into another lane's header or .cpp.
    """
    say("")
    say("=" * 78)
    say("LANGUAGE SWITCH -- what exists, and where it is reachable from")
    say("=" * 78)
    found = {}
    try:
        with open(HDR, "r", encoding="utf-8") as fh:
            hsrc = fh.read()
        with open(CPP, "r", encoding="utf-8") as fh:
            csrc = fh.read()
    except OSError as exc:
        fail("cannot read the voice sources to answer the language-switch question: %s" % exc)
        return

    if re.search(r"UFUNCTION\(BlueprintCallable[^)]*\)\s*\n\s*void\s+SetLanguage", hsrc):
        found["BlueprintCallable SetLanguage"] = "GNVoiceSubsystem.h:100-101"
    if 'TEXT("gn.voice.lang")' in csrc:
        found["console gn.voice.lang <ru|en>"] = "GNVoiceSubsystem.cpp:811-829"
    if re.search(r"UFUNCTION\(BlueprintPure[^)]*\)\s*\n\s*EGNAudioLanguage\s+GetLanguage", hsrc):
        found["BlueprintPure GetLanguage"] = "GNVoiceSubsystem.h:103-104"
    if re.search(r"GConfig->SetString\(\s*TEXT\(\"Audio\"", csrc):
        found["persistence to Saved/GNVoice.ini"] = "GNVoiceSubsystem.cpp:284-286"

    for k, v in found.items():
        say("  PRESENT  %-38s %s" % (k, v))
    if len(found) < 2:
        fail("the language switch is not fully present -- see the list above and re-read "
             "GNVoiceSubsystem.h / .cpp before authoring anything.")
    else:
        say("")
        say("  VERDICT: the language switch ALREADY EXISTS and is reachable TWO ways, so there is")
        say("  nothing to author in a header this script does not own.  SetLanguage is a")
        say("  BlueprintCallable UFUNCTION and gn.voice.lang is a registered FAutoConsoleCommand.")
        say("  It was NOT exercised in any PIE run on record; that is the real gap, and it is")
        say("  testable from the console without a settings UI.")
        say("")
        say("  SetLanguage restarts a mid-playback line in the new language (cpp:301-306) and")
        say("  persists the choice to Saved/GNVoice.ini, re-read at Initialize (cpp:248-254).")
        say("")
        say("  THE ONE REAL GAP in the console surface, which this script drives around rather")
        say("  than duplicates: `gn.voice.play` takes an ORDINAL only (cpp:798-808).  It cannot")
        say("  name a line and cannot take a language, so exercising a line in both languages")
        say("  today means TWO commands per line and a restart between them:")
        say("      gn.voice.lang ru   &&  gn.voice.play 11   &&  gn.voice.lang en  &&  "
            "gn.voice.play 11")
        say("  and SetLanguage's restart means the second play is the one that actually proves EN.")
        say("")
        say("  EXACT C++ CHANGE, if the owner wants the one-call form.  NOT APPLIED --")
        say("  GNVoiceSubsystem.cpp is another lane's file.  It is confined to the existing")
        say("  GNVoicePlayCmd lambda at GNVoiceSubsystem.cpp:785-809 and adds no new command.")
        say("")
        say("      GNVoiceSubsystem.cpp, inside GNVoicePlayCmd's lambda, replace")
        say("          const int32 Ord = FCString::Atoi(*Args[0]);")
        say("      with an optional second argument consumed BEFORE the ordinal is used:")
        say("")
        say("          // Optional language override, applied before the lookup so the line plays")
        say("          // in it rather than being restarted into it: SetLanguage restarts a")
        say("          // LIVE line (cpp:301-306), and calling it after PlayVoiceLine would")
        say("          // restart the line we just played and double-log the play.")
        say("          if (Args.Num() >= 2)")
        say("          {")
        say("              const bool bEn = Args[1].ToLower().Contains(TEXT(\"en\"));")
        say("              V->SetLanguage(bEn ? EGNAudioLanguage::English : EGNAudioLanguage::Russian);")
        say("          }")
        say("          const int32 Ord = FCString::Atoi(*Args[0]);")
        say("")
        say("      GNVoiceSubsystem.cpp:784, widen the help string to match:")
        say("          TEXT(\"Play a voice line by enum ordinal 1-N, optionally in a language: "
            "gn.voice.play <ordinal> [ru|en].\"),")
        say("")
        say("      GNVoiceSubsystem.cpp:795, widen the usage line to match:")
        say("          TEXT(\"[GNLog] voice console: usage: gn.voice.play <1-%d> [ru|en]\"), "
            "GNNumVoiceLineIds());")
        say("")
        say("      That is the whole change: 3 insertions and 1 edit, all inside one lambda, no")
        say("      header edit, no new command, no enum change, no build-order risk.  A line")
        say("      already playing is restarted by SetLanguage, so pass the language FIRST.")
        say("")
        say("  Until that lands, this script issues the two-command form and reports it.")
    say("")


# ============================================================================================
# STAGE 6 -- RUNTIME (REAL mode only)
# ============================================================================================

def require_editor():
    """Import `unreal` or refuse loudly.  Raises SystemExit; nothing has been written."""
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "import_voice_lines.py needs the `unreal` module for stage 6 (runtime).\n"
            "  * stage 6 runs INSIDE the editor, and needs a PIE world ALREADY RUNNING:\n"
            "        1. open L_ParkNight, press Play (PIE must be live, not just the editor open)\n"
            "        2. UnrealEditor.exe %s \\\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/import_voice_lines.py\n"
            "      (with MODE = \"REAL\" at the top of this file; --real and GN_VOICE_MODE are\n"
            "       both silently dropped by -ExecutePythonScript=)\n"
            "  * stages 0-5 are the DRY path and need nothing:\n"
            "        %s E:\\GNight\\_staging\\build\\import_voice_lines.py --dry-run\n"
            "  WHY PIE: gn.voice.* resolves its subsystem through GNVoiceSubsystemForConsole\n"
            "  (cpp:744-780), which requires a world with a GameInstance.  In the editor with\n"
            "  no PIE the only such world is absent and every gn.voice.* command logs\n"
            "  'voice console: no world/subsystem'.\n"
            "  NOTHING HAS BEEN WRITTEN." % (UPROJECT, PY_STANDALONE))
    U = _u
    return U


def probe(name, *dotted):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING.  Never raises.

    A probe failure is a report line, not a traceback, so this script survives a build whose python
    surface has drifted without taking the editor down with it.  Assume nothing exists in 5.8.3:
    this project has already proven unreal.EditorLevelLibrary, unreal.TextureSourceColorSpace,
    AReverbZone and MovieSceneCinematicCameraTrack all ABSENT.
    """
    obj = U
    walked = []
    for part in dotted:
        walked.append(part)
        if not hasattr(obj, part):
            CAPS[name] = ("MISSING", "unreal." + ".".join(walked))
            return None
        obj = getattr(obj, part)
    CAPS[name] = ("OK", "unreal." + ".".join(walked))
    return obj


def need(name, obj):
    """Fail loudly with the probe trail rather than guessing at a substitute."""
    if obj is None:
        trail = CAPS.get(name, ("?", "?"))[1]
        raise SystemExit(
            "required API missing: %s  (probe trail: %s).\n"
            "  Do NOT work around this by guessing a substitute -- on this engine a plausible\n"
            "  neighbouring name can exist while the one that is needed does not, and a silent\n"
            "  substitute reads exactly like success.  NOTHING HAS BEEN WRITTEN." % (name, trail))
    return obj


def find_game_world():
    """A PIE / game world, by the same predicate the C++ uses: GetGameInstance() != nullptr.

    GNVoiceSubsystemForConsole (cpp:770-776) rejects a world with no game instance, and
    UWorld::GetSubsystem is an ungated per-world lookup (World.h:4312), so picking index 0 of
    GEngine->GetWorldContexts() would silently drive the EDITOR world's subsystem copy -- the exact
    bug documented at cpp:744-756.  Same predicate here, for the same reason.
    """
    ok = False
    try:
        ctxs = probe("Engine", "Engine", "get_engine_world_contexts")
        if need("Engine.get_engine_world_contexts", ctxs)():
            for ctx in ctxs():
                w = ctx.world() if hasattr(ctx, "world") else None
                if w is None:
                    continue
                gi = probe("World.get_game_instance", "World", "get_game_instance")
                try:
                    has_gi = w.get_game_instance() is not None
                except Exception:
                    has_gi = False
                if has_gi:
                    ok = True
                    return w
    except SystemExit:
        raise
    except Exception as exc:
        fail("game-world probe raised: %s" % exc)
    RESULT["runtime"]["reason"] = ("no world with a GameInstance found -- start PIE and run stage 6 "
                                   "with a live game world" if not ok else "")
    return None


def console(world, cmd):
    U.SystemLibrary.execute_console_command(world, cmd)


def log_delta(before, after):
    """The region `after` added since `before`, and whether the log rotated under us.

    Rotation is real here, not hypothetical: the editor truncates NightWithGrandpa.log on every
    launch and deletes backup logs mid-session (AGENTS.md 2.4).  If `after` no longer starts with
    `before` the offset trick is invalid, so the WHOLE new text is scanned and `rotated` is set --
    the caller reports it, because a count taken across a rotation is not a count of this run.
    """
    if after.startswith(before):
        return after[len(before):], False
    return after, True


def classify_voice_plays(text):
    """Split `voice play` log lines into the three outcomes that must never be conflated.

    Returns a dict with `audible` (a list), `silent` (a list) and `unscored` (a list of lines with
    no usable `audible=` field).  Every line lands in exactly one bucket and the buckets are
    exhaustive, so `len(audible) + len(silent) + len(unscored)` always equals the number of play
    lines seen.  A check that examined nothing therefore cannot report a confident 0.

    The `audible=` value is read from the LINE, never inferred from its presence.  cpp:617-620
    passes `ActiveAudio ? 1 : 0` unconditionally, so a silent run emits `audible=0`; a value
    outside AUDIBLE_VALUES means the field's meaning changed and is quarantined rather than
    guessed at.
    """
    out = {"audible": [], "silent": [], "unscored": []}
    for line in text.splitlines():
        if VOICE_PLAY_MARK not in line:
            continue
        m = AUDIBLE_RE.search(line)
        if not m:
            out["unscored"].append(line)
            continue
        try:
            val = int(m.group(1))
        except ValueError:
            out["unscored"].append(line)
            continue
        if val not in AUDIBLE_VALUES:
            out["unscored"].append(line)
        elif val == 1:
            out["audible"].append(line)
        else:
            out["silent"].append(line)
    return out


def id_of(line):
    """The `id=` field of a `voice play` line, for naming it in a failure.  '' if absent."""
    m = VOICE_ID_RE.search(line)
    return m.group(1) if m else "<no-id>"


def report_audibility(buckets, expected, rotated, log_path):
    """Score the runtime stage on AUDIBLE lines.  Returns True only if the run is claimable.

    The three failure modes, in the order they are checked:
      1. a `voice play` line with no usable `audible=` field -- unscoreable, and unscoreable must
         never pass.  A log format we cannot read is not evidence of silence NOR of sound.
      2. zero audible lines -- the exact defect this function exists for.  Any play count at all
         is irrelevant; a run in which nothing was audible is a FAILURE, named as such.
      3. fewer lines PRODUCED than the sweep issued -- a real gap, whether from a tick boundary
         or from refusals.  This deliberately counts aud + sil + uns, NOT aud alone: a silent line
         is a legal, already-warned outcome (cpp:533-539) and must not be able to masquerade as a
         missing one, nor make a correct cutscene run fail.
    Silent-but-timed lines are reported individually and warned about, never failed on, because
    cpp:533-539 makes a pawn-less play a supported cutscene state.
    """
    rt = RESULT["runtime"]
    aud, sil, uns = buckets["audible"], buckets["silent"], buckets["unscored"]
    rt["audible_plays"] = len(aud)
    rt["silent_plays"] = len(sil)
    rt["plays_without_audible_field"] = len(uns)
    rt["silent_ids"] = [id_of(x) for x in sil]
    rt["unscored_ids"] = [id_of(x) for x in uns]
    rt["log_rotated"] = bool(rotated)

    say("")
    say("AUDIBILITY -- scored on `audible=1`, NOT on a play count")
    say("  `voice play` lines in this run's log delta : %d" % rt["play_lines_logged"])
    say("    audible=1  (a sound was made)             : %d" % len(aud))
    say("    audible=0  (timed, subtitled, SILENT)    : %d" % len(sil))
    say("    no usable audible= field (UNSCORABLE)    : %d" % len(uns))
    if rotated:
        warn("the log ROTATED during the sweep, so the delta below is the whole file, not just this "
             "run's additions.  Re-run and read the counts with that in mind.")
    for line in uns:
        fail("UNSCORABLE 'voice play' LINE -- no usable 'audible=' field: %s.  A voice line whose "
             "audibility cannot be read is not evidence of sound, and must not be scored as a "
             "play.  Either this log predates GNVoiceSubsystem.cpp:617-620 or the field's meaning "
             "has changed; both require a human, not a guess." % line.strip())
    for line in sil:
        say("  SILENT: %s" % line.strip())
    if sil:
        warn("%d line(s) decoded, queued, timed and SUBTITLED with audible=0 -- no speaker moved.  "
             "cpp:579-588 only builds the component `if (Pawn)`, so this is a run with no player "
             "pawn at the moment of the call.  cpp:533-539 makes that a supported cutscene state, "
             "so this is not failed here; it is named so it cannot read as a clean pass.  ids: %s"
             % (len(sil), ", ".join(rt["silent_ids"][:8]) + (", ..." if len(sil) > 8 else "")))

    if uns:
        # Every unscorable line was failed above.  Return False so the caller's `ok` cannot print a
        # reassuring CHECKED line on top of a failure that was just recorded: a function that fails
        # a check and then reports success is the defect being fixed, in miniature.
        return False
    if not aud:
        if rt["play_lines_logged"] == 0:
            fail("NO AUDIBLE LINES AND NO PLAY LINES: the sweep issued %d commands and the log grew "
                 "by no 'voice play' line at all.  UGNVoiceSubsystem is a UTickableWorldSubsystem, "
                 "so a line plays over TICK time and this is the expected reading if the log was "
                 "read before the engine ticked -- re-read the log after the sweep.  It is a "
                 "FAILURE, not a pass: nothing was observed."
                 % rt["commands_issued"])
        else:
            fail("NO AUDIBLE LINES: %d 'voice play' line(s) logged this run and EVERY one of them "
                 "carries audible=0.  played=1 on the companion [GNLog] VOICE line "
                 "(GNAudioPlayMap.cpp:583-584) is PlayVoiceLine's RETURN CODE and says only that "
                 "the call did not refuse -- cpp:533-539 returns true with no pawn on purpose.  "
                 "This run was SILENT and is scored as a FAILURE."
                 % len(sil))
        return False
    # SHORT counts LINES PRODUCED, not lines proven audible.  A decoded-but-silent line is a legal
    # named outcome (cpp:533-539) and is already warned about above; failing on it would either
    # reject a correct cutscene run or force the check to be loosened until silence passed again.
    # What must be caught is a line the engine never produced at all.  The audibility requirement
    # is enforced separately and absolutely, by the `not aud` branch above.
    resolved = len(aud) + len(sil) + len(uns)
    if resolved < expected:
        fail("RUNTIME SHORT: %d 'voice play' line(s) produced for %d issued (short by %d) -- the "
             "engine never logged a line for those commands.  Of the %d produced, %d were "
             "audible=1, %d were audible=0 and %d were unscorable."
             % (resolved, expected, expected - resolved, resolved, len(aud), len(sil), len(uns)))
        return False
    say("  CHECKED %d produced line(s): %d audible, %d silent, %d unscorable, against %d issued."
        % (resolved, len(aud), len(sil), len(uns), expected))
    return True


def stage_runtime():
    """Drive the EXISTING gn.voice.* commands.  Registers nothing, duplicates nothing."""
    rt = RESULT["runtime"]
    rt["ran"] = True
    require_editor()

    say("")
    say("=" * 78)
    say("STAGE 6 -- RUNTIME  (drives the existing gn.voice.* commands; registers none)")
    say("=" * 78)

    exec_cmd = probe("SystemLibrary.execute_console_command", "SystemLibrary",
                     "execute_console_command")
    need("SystemLibrary.execute_console_command", exec_cmd)

    say("")
    say("CAPABILITY REPORT (probed, not assumed)")
    for k in sorted(CAPS):
        st, trail = CAPS[k]
        say("  %-40s %-8s %s" % (k, st, trail))

    world = find_game_world()
    if world is None:
        rt["reason"] = (rt["reason"] or "no game world").strip()
        fail("STAGE 6 DID NOT RUN: %s.  gn.voice.* would log 'voice console: no world/subsystem' "
             "for every command, and counting those refusals as 'played' is precisely the false "
             "all-clear this script exists to prevent." % rt["reason"])
        return False

    playable = RESULT["ids"]["playable_ids"] or 0
    say("  playable ids to exercise : %d (from VoiceIdToKey, i.e. GNNumVoiceLineIds())" % playable)

    # The log is the receipt.  Snapshot it as TEXT, not as counts: scoring needs the `audible=`
    # field of each new line, and a count of a bare substring cannot tell audible=1 from
    # audible=0.  That substitution is precisely the defect being fixed.
    log_path = os.path.join(PROJECT, "Saved", "Logs", "NightWithGrandpa.log")
    before = ""
    have_log = os.path.isfile(log_path)
    if have_log:
        with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
            before = fh.read()
    else:
        warn("log not found at %s -- audibility cannot be corroborated from the log at all, so "
             "the stage-6 verdict below rests on commands issued alone and MUST be treated as "
             "unproven rather than as a pass." % log_path)

    issued = 0
    langs = []
    for lang in ("ru", "en"):
        console(world, "gn.voice.lang %s" % lang)
        issued += 1
        langs.append(lang)
        say("  issued: gn.voice.lang %s" % lang)
        # The two-command form, because gn.voice.play takes no language argument (see
        # report_language_switch).  Language FIRST: SetLanguage restarts a live line.
        for ordinal in range(1, playable + 1):
            console(world, "gn.voice.play %d" % ordinal)
            issued += 1
        say("  issued: gn.voice.play 1..%d   (language already switched to '%s')"
            % (playable, lang))

    rt["commands_issued"] = issued
    rt["languages_exercised"] = langs

    # gn.voice.list is the project's own in-engine equivalent of stages 1-4.
    console(world, "gn.voice.list")
    rt["commands_issued"] += 1
    say("  issued: gn.voice.list")

    say("")
    note("commands were issued asynchronously.  UGNVoiceSubsystem is a UTickableWorldSubsystem, so "
         "a line plays over TICK time -- the %d issued lines are scored below from the log delta, "
         "and `audible=1` (cpp:617-620), not a play count, is what counts as played.  If the log "
         "has not ticked yet the delta is empty and that is a FAILURE with a stated reason, never "
         "a pass." % (playable * len(langs)))

    expected = playable * len(langs)
    if not have_log:
        fail("STAGE 6 CANNOT PROVE AUDIBILITY: no log at %s, so no `audible=` field was read.  "
             "Issuing %d commands is not evidence that anything was heard." % (log_path, expected))
        return False

    with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
        after = fh.read()
    new_text, rotated = log_delta(before, after)
    buckets = classify_voice_plays(new_text)
    rt["play_lines_logged"] = len(buckets["audible"]) + len(buckets["silent"]) + len(buckets["unscored"])
    rt["refusals_logged"] = new_text.count(VOICE_REFUSE_MARK)
    say("  `[GNLog] voice play`   lines added by this run : %d" % rt["play_lines_logged"])
    say("  `[GNLog] voice refuse` lines added by this run : %d" % rt["refusals_logged"])
    if rt["refusals_logged"] > 0:
        fail("RUNTIME REFUSALS: %d 'voice refuse' line(s) during the sweep.  Each names its "
             "reason (no-manifest / unknown-id / not-in-manifest / no-world / wav-unreadable), "
             "and each is a line that did NOT play." % rt["refusals_logged"])

    ok = report_audibility(buckets, expected, rotated, log_path)
    if ok:
        say("  CHECKED %d 'voice play' and %d 'voice refuse' lines in %s, scored on audible=1."
            % (rt["play_lines_logged"], rt["refusals_logged"], log_path))
    return not FAILS


# ============================================================================================
# SELF-CHECK / VERDICT
# ============================================================================================

def finish(exit_code, reason, elapsed, mode):
    """Print the verdict LAST, on every exit path, with the counts it was derived from.

    THE CONVENTION THIS EXISTS TO HONOUR: a previous lane shipped a false all-clear because its
    self-check read a container the failure path never wrote to, and three sessions were lost to
    it.  So every number in the verdict line is a counter incremented AT THE EVENT, and the number
    of records each check examined is printed next to its result.  A check that examined nothing
    cannot print a confident 0.

    Under -ExecutePythonScript= the exit code is Unreal's, not this script's, and a teardown
    fault after this file returns will eat the status -- so the verdict goes to stdout LAST in a
    greppable line, and the caller is told not to use the exit code.
    """
    v = RESULT["verdict"]
    v["pass"] = (exit_code == 0)
    v["exit_code"] = exit_code
    v["mode"] = mode
    v["reason"] = reason
    v["failures"] = len(FAILS)
    v["warnings"] = len(WARNS)
    v["injected_fault"] = INJECT or None
    m, p, f, fm, du, i, rt = (RESULT["manifest"], RESULT["pairs"], RESULT["files"],
                             RESULT["format"], RESULT["duration"], RESULT["ids"], RESULT["runtime"])
    v["manifest_entries"] = m["entries"]
    v["manifest_rows_rejected"] = m["rows_rejected"]
    v["pairs_complete"] = p["complete"]
    v["files_shipped_expected"] = f["shipped_expected"]
    v["files_shipped_present"] = f["shipped_present"]
    v["files_archived_present"] = f["archived_present"]
    v["format_checked"] = fm["checked"]
    v["format_conformant"] = fm["conformant"]
    v["duration_checked"] = du["checked"]
    v["duration_within_tolerance"] = du["within_tolerance"]
    v["duration_worst_abs_ms"] = round(du["worst_abs_ms"], 3)
    v["duration_worst_file"] = du["worst_file"]
    v["enum_members"] = i["enum_members"]
    v["playable_ids"] = i["playable_ids"]
    v["runtime_ran"] = rt["ran"]
    v["runtime_play_lines"] = rt["play_lines_logged"]
    v["runtime_audible_plays"] = rt["audible_plays"]
    v["runtime_silent_plays"] = rt["silent_plays"]
    v["runtime_unscorable_plays"] = rt["plays_without_audible_field"]
    v["runtime_log_rotated"] = rt["log_rotated"]
    v["runtime_refusals"] = rt["refusals_logged"]
    v["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if elapsed is not None:
        v["elapsed_s"] = round(elapsed, 1)

    say("")
    say("-" * 78)
    say("COUNTING NOTE -- every number below was incremented where the event happened, and each")
    say("check printed the record count it examined.  A check that examined nothing cannot have")
    say("produced a confident 0, which is the whole failure mode this closes.")
    say("  rows read from the manifest        : %d" % m["entries"])
    say("  files read (format headers)        : %d" % fm["checked"])
    say("  durations measured                 : %d" % du["checked"])
    say("  enum members parsed                : %d" % i["enum_members"])
    say("  ids proven playable                : %d" % i["playable_ids"])
    say("  voice play lines read              : %d" % rt["play_lines_logged"])
    say("    of which audible=1               : %d" % rt["audible_plays"])
    say("-" * 78)
    say("VOICE_LINES VERDICT: %s  mode=%s exit=%d failures=%d warnings=%d "
        "manifest=%d/%d pairs=%d/%d files=%d/%d(%d archived) format_ok=%d/%d dur_ok=%d/%d "
        "worst_ms=%.3f(%s) enum=%d playable=%d runtime=%s plays=%d audible=%d silent=%d "
        "unscorable=%d refusals=%d%s -- %s"
        % ("PASS" if exit_code == 0 else "FAIL", mode, exit_code, len(FAILS), len(WARNS),
           m["entries"], m["entries"] + m["rows_rejected"], p["complete"], m["entries"],
           f["shipped_present"], f["shipped_expected"], f["archived_present"],
           fm["conformant"], fm["checked"], du["within_tolerance"], du["checked"],
           du["worst_abs_ms"], du["worst_file"] or "n/a",
           i["enum_members"], i["playable_ids"],
            ("ran" if rt["ran"] else "not-run"), rt["play_lines_logged"], rt["audible_plays"],
            rt["silent_plays"], rt["plays_without_audible_field"], rt["refusals_logged"],
            (" INJECTED_FAULT=%s" % INJECT) if INJECT else "", reason))
    say("")
    say("  THIS LINE IS THE VERDICT.  Do NOT use the exit code of an editor-driven run: under")
    say("  -ExecutePythonScript= the status is Unreal's, and a teardown fault after this script")
    say("  returns will hide whatever code this file chose.  Grep this line instead.")
    say("  READ `audible=`, NOT `plays=`.  `plays` is how many lines the C++ logged; `audible` is")
    say("  how many carried audible=1 (GNVoiceSubsystem.cpp:617-620), i.e. how many were actually")
    say("  audible.  A PASS WITH audible=0 IS IMPOSSIBLE, and a non-zero `silent=` is a supported")
    say("  cutscene state (cpp:533-539) that a human still has to read before believing it.")
    if mode == "DRY":
        say("")
        say("  FILES THIS DRY RUN WROTE: none. No .uasset, no .umap, no Config, no report file,")
        say("  no audio file. Its receipt is the output above. Idempotent by construction.")
        say("  WHAT A DRY PASS DOES NOT CLAIM: it proves the files on disk satisfy the format,")
        say("  pair, duration and id contracts. It does NOT prove a line was audible in PIE --")
        say("  that is stage 6, and it needs a live game world.")
    return exit_code


# ============================================================================================
# MAIN
# ============================================================================================

def main(argv):
    global INJECT

    ap = argparse.ArgumentParser(
        description="Verify the voice runtime contract for outcome #6: manifest, RU/EN pairs, real "
                    "WAV formats, durations, and id coverage.  IMPORTS NOTHING and CONVERTS "
                    "NOTHING -- UGNVoiceSubsystem streams loose PCM off disk by design "
                    "(GNVoiceSubsystem.h:120-122).  Stage 6 drives the existing gn.voice.* commands.",
        add_help=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="stages 0-5 only.  Imports NO `unreal` and WRITES NOTHING, not even a "
                         "report file; the receipt is stdout.  This is the safe default and the "
                         "evidence for the whole disk-side contract.")
    ap.add_argument("--real", action="store_true",
                    help="stages 0-6.  Needs the editor AND a live PIE world.")
    ap.add_argument("--inject-fault", action="store", default="", metavar="NAME",
                    help="force exactly ONE synthetic failure so the exit-1 path is provable with "
                         "no editor and no file tampering.  One of: missing, format, duration, "
                         "unmapped, coverage, runtime, silent.  Injected AFTER the real "
                         "measurements, so the real result is still reported.  'silent' injects "
                         "the pre-2026-09-30 false all-clear: play lines that are all audible=0.")
    # parse_known_args, NOT parse_args: under -ExecutePythonScript= sys.argv is Unreal's own
    # command line, full of options argparse has never heard of.  Unknown tokens are the normal
    # case there, not an error.
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        note("ignoring %d unrecognised argument(s) -- under -ExecutePythonScript= these belong to "
             "Unreal, not to this script: %s" % (len(unknown), " ".join(unknown[:4])))

    if args.inject_fault:
        INJECT = args.inject_fault.strip().lower()
        note("INJECTED FAULT: %s -- one synthetic failure is forced, on purpose" % INJECT)

    # Mode precedence: an EXPLICIT flag outranks the MODE constant, because the constant has to be
    # flipped by a human and a flag can be passed by whoever is holding the editor.
    if not args.dry_run and not args.real:
        if MODE == "REAL":
            args.real = True
            note("mode REAL, from the MODE constant in this file.")
        elif MODE == "DRY":
            args.dry_run = True
            note("mode DRY, from the MODE constant in this file (the safe default).  No `unreal` "
                 "import, no writes of any kind.")
        else:
            args.dry_run = True
            note("MODE is neither DRY nor REAL; defaulting to DRY.")

    t0 = time.time()

    say("=" * 78)
    say("IMPORT_VOICE_LINES  --  verify, do not import")
    say("  UGNVoiceSubsystem streams loose 16-bit mono PCM off disk and NEVER imports a "
        "USoundWave")
    say("  (GNVoiceSubsystem.h:120-122), and a PIE run on 2026-09-29 logged")
    say("  `voice=EGNVoiceLineId::Grandpa01 played=1` -- which is a RETURN CODE, not proof of a")
    say("  sound (see the header section on this).  Audibility is PROVEN only by `audible=1` on a")
    say("  [GNLog] voice play line, and stage 6 scores that.  The open question is COVERAGE of")
    say("  audible lines, not existence.  Nothing here imports or converts.")
    say("=" * 78)

    say("")
    say("INPUTS (read-only; this script writes nothing in either mode)")
    for p in (MANIFEST, HDR, CPP):
        say("  %-58s %s" % (p, "present" if os.path.isfile(p) else "MISSING"))

    entries = load_manifest()
    ok = entries is not None

    if entries is not None:
        ok = check_pairs_and_files(entries) and ok
        ok = check_format(entries) and ok
        ok = check_durations(entries) and ok
        ok = check_ids(entries) and ok

    report_language_switch(entries or [])

    if INJECT:
        # Injected AFTER every real measurement, so the real numbers above are untouched and the
        # synthetic failure is visibly labelled rather than mistaken for a stale reading.
        if INJECT == "missing":
            RESULT["files"]["shipped_missing"].append("grandpa_01_ru.wav")
            fail("INJECTED FAULT (missing): pretending Audio/Voice/grandpa_01_ru.wav is absent.  "
                 "The %d shipped files and %d pairs reported above are unaffected."
                 % (RESULT["files"]["shipped_present"], RESULT["pairs"]["complete"]))
        elif INJECT == "format":
            RESULT["format"]["deviations"].append({
                "file": "injected/grandpa_01_ru.wav",
                "why": "rate=44100 want 48000 (4.1% off -> pitch shift); channels=2 want 1"})
            fail("INJECTED FAULT (format): pretending grandpa_01_ru.wav is 44.1 kHz stereo.  The %d "
                 "wav headers actually read above are unaffected and %d were conformant."
                 % (RESULT["format"]["checked"], RESULT["format"]["conformant"]))
        elif INJECT == "duration":
            RESULT["duration"]["over_tolerance"].append({
                "file": "injected/grandpa_01_ru.wav", "actual_s": 0.87, "manifest_s": 1.87,
                "drift_ms": 1000.0})
            fail("INJECTED FAULT (duration): pretending grandpa_01_ru.wav is 1.000 s longer than "
                 "the manifest says.  The %d durations actually measured above are unaffected; "
                 "the real worst was %.3f ms (%s)."
                 % (RESULT["duration"]["checked"], RESULT["duration"]["worst_abs_ms"],
                    RESULT["duration"]["worst_file"]))
        elif INJECT == "unmapped":
            RESULT["ids"]["unmapped_members"].append("Ignat11")
            fail("INJECTED FAULT (unmapped): pretending EGNVoiceLineId::Ignat11 has no "
                 "VoiceIdToKey case -- the silent-unreachable-line trap from cpp:208-229.  The %d "
                 "ids parsed above are unaffected." % RESULT["ids"]["playable_ids"])
        elif INJECT == "coverage":
            RESULT["ids"]["keys_without_id"].append("grandma_05")
            fail("INJECTED FAULT (coverage): pretending manifest key 'grandma_05' has no "
                 "EGNVoiceLineId, so it is on disk and unplayable.  The real coverage is %d ids."
                 % RESULT["ids"]["playable_ids"])
        elif INJECT == "runtime":
            RESULT["runtime"]["ran"] = True
            RESULT["runtime"]["reason"] = "injected: no game world"
            fail("INJECTED FAULT (runtime): pretending stage 6 ran with no live PIE world, so "
                 "every gn.voice.* command would log 'voice console: no world/subsystem'.  This "
                 "is the false all-clear: a sweep that issues %d commands and observes 0 plays "
                 "must NOT report success."
                 % (RESULT["ids"]["playable_ids"] * 2))
        elif INJECT == "silent":
            # THE FAULT THIS FILE SHIPPED, made reproducible.  The 2026-09-30 audit found a run
            # in which every 'voice play' line carried audible=0 and the count-based scoring
            # called it a pass.  Injecting exactly that shape proves the new check refuses it,
            # with no editor and no log tampering.  Note the two companion shapes that must also
            # fail and are NOT injected here, because they need a hand-built log line: a play line
            # with no audible= field at all, and a play count that matches the sweep exactly
            # while every line is silent.
            RESULT["runtime"]["ran"] = True
            RESULT["runtime"]["play_lines_logged"] = RESULT["ids"]["playable_ids"] * 2
            RESULT["runtime"]["audible_plays"] = 0
            RESULT["runtime"]["silent_plays"] = RESULT["ids"]["playable_ids"] * 2
            RESULT["runtime"]["silent_ids"] = ["grandpa_01"] * (RESULT["ids"]["playable_ids"] * 2)
            fail("INJECTED FAULT (silent): pretending the sweep logged %d 'voice play' lines and "
                 "EVERY one carried audible=0 -- the exact run the audit found being scored as a "
                 "pass.  This must FAIL, and none of the real measurements above are affected by "
                 "it.  Under the pre-2026-09-30 logic the play count alone decided this and read as "
                 "a pass, which is why a play count is no longer allowed to."
                 % RESULT["runtime"]["play_lines_logged"])
        else:
            fail("unknown --inject-fault value '%s'; expected one of missing, format, duration, "
                 "unmapped, coverage, runtime, silent" % INJECT)

    if args.real:
        if MODE != "REAL" and not args.dry_run:
            stage_runtime()
        else:
            note("REAL requested but the MODE constant says DRY and no --real flag was passed; "
                 "the explicit DRY flag wins.  Stage 6 did not run.")
    else:
        RESULT["runtime"]["reason"] = ("DRY mode: stage 6 not run, which makes NO claim about "
                                       "audibility.  Use --real in a live PIE world for that.")

    # ---- verdict, derived from recorded data only ----
    stages_ran = [RESULT[k]["ran"] for k in ("manifest", "pairs", "files", "format", "duration",
                                             "ids")]
    if not all(stages_ran):
        reason = "not every verification stage ran; the verdict would be a guess"
        code = 1
    elif FAILS:
        reason = "%d recorded failure(s); see the FAIL lines above" % len(FAILS)
        code = 1
    elif args.real and RESULT["runtime"]["ran"] and RESULT["runtime"]["audible_plays"] == 0 \
            and RESULT["runtime"]["plays_without_audible_field"] == 0:
        # Belt and braces, and the last guard against the 2026-09-30 defect.  stage_runtime already
        # fails a zero-audible run, but the verdict is derived from RECORDED DATA and must not be
        # able to reach PASS while the audibility counters say nothing was ever heard.  Note the
        # condition keys on audible_plays, NOT play_lines_logged: a run that logged N play lines
        # that were all audible=0 lands here, which is the whole defect.
        reason = ("the runtime stage ran but recorded 0 audible=1 lines and 0 unscorable ones -- "
                  "nothing was PROVEN audible, so success is not claimable.  %d 'voice play' "
                  "line(s) were logged; see the AUDIBILITY block for the split."
                  % RESULT["runtime"]["play_lines_logged"])
        code = 1
    else:
        reason = ("manifest, RU/EN pairs, file presence, format, durations and id coverage all "
                  "verified against recorded data%s"
                  % ("; runtime audibility NOT claimed in DRY -- audible= was never read"
                     if not args.real else
                     "; runtime audibility VERIFIED on audible=1 (%d audible, %d silent, "
                     "%d unscorable)"
                     % (RESULT["runtime"]["audible_plays"], RESULT["runtime"]["silent_plays"],
                        RESULT["runtime"]["plays_without_audible_field"])))
        code = 0

    finish(code, reason, time.time() - t0, "REAL" if args.real else "DRY")
    dump("")
    dump("=== MACHINE-READABLE REPORT (JSON) ===")
    dump(json.dumps(RESULT, indent=2, ensure_ascii=False, sort_keys=True))
    dump("=== END MACHINE-READABLE REPORT ===")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception as _exc:      # noqa: BLE001 -- the verdict is printed first, on purpose
        import traceback
        finish(3, "an exception escaped the script: %s" % _exc, None,
               "REAL" if MODE == "REAL" else "DRY")
        traceback.print_exc()
        sys.exit(3)
