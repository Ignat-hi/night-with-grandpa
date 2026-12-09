# -*- coding: utf-8 -*-
"""Swap Audio/Voice from the XTTS-v2 baseline to VoxCPM2 (+ procedural grandpa_01_ru).

Mechanism: option (b) — replace the CONTENTS of Audio/Voice/ rather than
repointing the subsystem's root.

Why (b) and not (a):
  * `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")` is the packaging
    fix another lane is about to author. Under (a) that would stage the
    manifest and NOT the audio -> silent in every packaged build.
  * LoadVoiceManifest (:327) and ResolveVoiceFile (:483) read the same folder.
    Under (a) the manifest root and the audio root diverge.
  * Tests/GNAudioDirectorTests.cpp:1277 asserts Audio/Voice/ignat_01_en.wav
    exists, and README/docs/packaging all name Audio/Voice.

The XTTS baseline is archived to Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/
— deliberately OUTSIDE Audio/Voice, because packaging stages that whole folder
and 13 MB of dead audio would ship. Audio/Archive/silero_backup is a DIFFERENT,
older pack (verified 0/44 byte-identical) and is left completely untouched.
"""
import sys, os, shutil, hashlib
sys.stdout.reconfigure(encoding="utf-8")

VOICE = r"E:\GNight\Audio\Voice"
VOXCPM2 = r"E:\GNight\Audio\Voice_Upgrade\voxcpm2"
PROCEDURAL = r"E:\GNight\Audio\Voice_Upgrade\procedural"
ARCHIVE = r"E:\GNight\Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928"
PROC_LINE = "grandpa_01_ru.wav"      # the one file no TTS may supply


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


wavs = sorted(f for f in os.listdir(VOICE) if f.lower().endswith(".wav"))
print(f"live Audio/Voice top-level wavs: {len(wavs)}")

# ---- 1. archive the baseline -------------------------------------------
os.makedirs(ARCHIVE, exist_ok=True)
for f in wavs:
    src, dst = os.path.join(VOICE, f), os.path.join(ARCHIVE, f)
    shutil.copy2(src, dst)                 # copy2 keeps mtime: archive is faithful
print(f"archived {len(wavs)} baseline wavs -> {ARCHIVE}")

# verify the archive BEFORE anything is overwritten
bad = [f for f in wavs if sha(os.path.join(VOICE, f)) != sha(os.path.join(ARCHIVE, f))]
if bad:
    sys.exit(f"ABORT: archive verification failed for {bad}")
print("archive verified byte-identical for all 44")

# ---- 2. install VoxCPM2, procedural for the one cue --------------------
installed, procedural = [], []
for f in wavs:
    if f == PROC_LINE:
        src = os.path.join(PROCEDURAL, f)
        procedural.append(f)
    else:
        src = os.path.join(VOXCPM2, f)
        installed.append(f)
    if not os.path.exists(src):
        sys.exit(f"ABORT: source missing {src}")
    shutil.copy2(src, os.path.join(VOICE, f))
print(f"installed {len(installed)} VoxCPM2 wavs + {len(procedural)} procedural "
      f"({', '.join(procedural)}) -> Audio/Voice/")

# ---- 3. verify what is now on disk ------------------------------------
mism, missing = [], []
for f in wavs:
    want = os.path.join(PROCEDURAL, f) if f == PROC_LINE else os.path.join(VOXCPM2, f)
    got = os.path.join(VOICE, f)
    if not os.path.exists(got):
        missing.append(f)
    elif sha(got) != sha(want):
        mism.append(f)
print(f"post-install: {len(wavs) - len(missing)}/{len(wavs)} present, "
      f"{len(mism)} mismatched, {len(missing)} missing")
if mism or missing:
    sys.exit(f"ABORT: mism={mism} missing={missing}")

extra = sorted(f for f in os.listdir(VOICE)
               if f.lower().endswith(".wav") and f not in wavs)
print(f"unexpected extra wavs in Audio/Voice: {extra if extra else 'none'}")
print("OK")
