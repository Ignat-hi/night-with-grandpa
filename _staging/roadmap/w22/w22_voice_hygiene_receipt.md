# w22 voice-hygiene handoff receipt — 2026-12-10

Lane: docs/data lane closing the residual handoffs of the w19 subtitle-hygiene lane
(`_staging/roadmap/w19_subtitle_hygiene_receipt.md` §Handoffs 2–7). **No build, no UBT, no
editor, no MCP, nothing committed or pushed.** Entry HEAD `5198563`, working tree clean except
pre-existing untracked `_staging/` artifacts.

## Verdicts

| Deliverable | Verdict |
|---|---|
| 1. Stale source comments | **Already closed at HEAD in `7203739`.** Verified line-by-line this session against `Config/DefaultGame.ini`; **no edit was needed or made** |
| 2. Move XTTS-era QA files | **Already closed at HEAD in `7203739`** as 8 pure git renames into `Audio/Archive/legacy_voice_audits/` — **25 994 B**. Verified; not re-moved |
| 3. Doc label / path fixes | **One real residual fixed this session: `Audio/Voice/TTS_REPORT.md`.** `AUDIO_SOURCES.md`, `README.md`, `GDD.md` re-grepped clean — no stale `Audio\Voice\silero_backup` path claim survives |
| Receipt | This file |

The brief's premise that these handoffs were still open was written against the pre-`7203739`
state; that commit ("w19 gate + editor pack + w20 LevelMats fix", 2026-12-10 04:48:55 +0500)
already carried both the archive renames and the source-comment corrections. This lane
re-verified every claim instead of trusting either the brief or the commit message.

## 1. Source comments — before / after / verified current line

All four sites were re-read this session at HEAD. Each "after" text is the current file text;
the line is the current line. The fixes are in `7203739` (confirmed with
`git log -S'DefaultGame.ini:116' -- Source/GrandpaNight/...` → only that commit).

| Site | Stale text (per w19 receipt) | Current text at HEAD | Verified line |
|---|---|---|---|
| `GNVoiceSubsystem.cpp` `LoadVoiceManifest()` | ``Config/DefaultGame.ini:70`` | ``Config/DefaultGame.ini:116 (re-read 2026-12-09)`` | **`:362`** |
| `GNVoiceSubsystem.cpp` `ResolveVoiceFile()` | ``DefaultGame.ini:70`` | ``DefaultGame.ini:116 stages it as NonUFS`` | **`:536`** |
| `GNSubtitleWidget.h` packaging block | ``DefaultGame.ini:34-51`` for the `..` explanation | ``Config\DefaultGame.ini:116`` at `:26`; ``DefaultGame.ini:65-86`` at `:28` | **`:26`, `:28`** |
| `GNVoiceSubsystem.cpp` sync comment | "agree to within 0.5 ms on all 44 files today" + "worst \|drift_ms\| = 0.50 (grandma_01_en)" | ``worst \|drift\| = 0.000000 s`` at `:645-646`; the 0.50 ms now sits under an explicit ``// History:`` at `:651-654` | **`:640-657`** |
| `GNVoiceSubsystem.h` provenance header | ``Audio/Voice/silero_backup/`` is a THIRD, older pack | ``Audio/Archive/silero_backup/ (moved out of Audio/Voice/ on 2026-10-04, so packaging no longer stages it)`` | **`:10`** |

**Config truth re-measured this session** (not inherited):

- `Config/DefaultGame.ini:116` = `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")`
  — the directive the comments name.
- The leading-`..` explanation block is **`:65-86`**: `:65` opens
  `; WHY THE LEADING "..", which is NOT a typo and is the whole subtlety here.` and `:86` is
  `; built from ShortProjectName (DeploymentContext.cs:531).`; `:88-93` is the separate
  AsNonUFS/recursion note.
- The folder invariant is **`:95`** (`; ⛔ THIS FOLDER MUST CONTAIN ONLY THE 44 WAVs AND subtitles.json.`).
- Extra pointers verified while there: `GNSubtitleWidget.h:24` cites
  `GNVoiceSubsystem.cpp:504` and that is exactly where `FFileHelper::LoadFileToArray` is
  (`GNVoiceSubsystem.cpp:504`); the path builds are at `:366-367` and `:541-542` as the
  comment says.

## 2. QA-file move — already committed; verified

`7203739` moved the eight XTTS-era QA/snapshot files; git records them as renames, so history
is preserved (whether the command itself was literal `git mv` is not recoverable from the
commit — the rename detection is the evidence that matters). Evidence:
`git show --numstat 7203739 -- Audio/Voice Audio/Archive` shows eight `0 0` rename lines
(`Audio/{Voice => Archive/legacy_voice_audits}/…`) plus the four `_regen/` deletions.

| Old path | New path | Bytes |
|---|---|---|
| `Audio/Voice/_durations.json` | `Audio/Archive/legacy_voice_audits/_durations.json` | 1 232 |
| `Audio/Voice/_asr_audit.json` | `Audio/Archive/legacy_voice_audits/_asr_audit.json` | 5 337 |
| `Audio/Voice/_sweep.json` | `Audio/Archive/legacy_voice_audits/_sweep.json` | 1 110 |
| `Audio/Voice/_xtts_log.json` | `Audio/Archive/legacy_voice_audits/_xtts_log.json` | 3 518 |
| `Audio/Voice/subtitles.json.bak-20260925-213738` | `Audio/Archive/legacy_voice_audits/subtitles.json.bak-20260925-213738` | 5 478 |
| `Audio/Voice/subtitles.json.bak-pre-retime-20260928` | `Audio/Archive/legacy_voice_audits/subtitles.json.bak-pre-retime-20260928` | 5 878 |
| `Audio/Voice/subtitles.srt.bak-20260925-213738` | `Audio/Archive/legacy_voice_audits/subtitles.srt.bak-20260925-213738` | 1 889 |
| `Audio/Voice/subtitles_en.srt.bak-20260925-213738` | `Audio/Archive/legacy_voice_audits/subtitles_en.srt.bak-20260925-213738` | 1 552 |
| **Total** | **8 files** | **25 994 B** |

**Target-directory deviation, stated on purpose:** the brief proposed
`Audio/Archive/xtts_era/`; the committed destination is
`Audio/Archive/legacy_voice_audits/`. That name is broader and more accurate — the folder also
holds pre-retime manifest/SRT snapshots that are not XTTS renders — and renaming an
already-committed archive would churn the very history the move exists to preserve. The
deliverable ("out of the staged folder, history kept, byte total stated") is met; no second
move was made.

**Shipped-pack effect (arithmetic, not a cook):** `Config/DefaultGame.ini:116` stages
`../Audio/Voice` recursively (the ini's own engine references at `:88-93`:
`StageFilesSearch.AllDirectories`, `CopyBuildToStagingDirectory.Automation.cs:854/:860`), so a
future staged build no longer carries these 8 files — **−25 994 B** from the staged NonUFS
set. No cook was run by this lane, so this is a size statement, not a pak measurement.

**Read-path verification** (the brief's stop-condition). Grepped all tracked files; no code,
Config or C++ reads any of the eight paths. Remaining mentions and their disposition:

| File:line | What it is | Disposition |
|---|---|---|
| `Audio/Voice/TTS_REPORT.md:31,165-172` | QA-artifact inventory | **Fixed this session** (§3) |
| `Source/GrandpaNight/Tests/GNSubtitleTests.cpp:1046` | Comment calling `_durations.json` "the XTTS-era … superseded 2026-09-28" — history, not a read | Correct as written; not this lane's file |
| `docs/ROADMAP.md:538` | Q11 still lists the residuals as open | Stale; **orchestrator owns the row** (see §4) |
| `Audio/Voice_Upgrade/_ab_data/measure.py:6`, `.tools/tts/measure.py:6` | Docstring says its metric is "comparable with `Audio\Voice\_asr_audit.json`" — no file open | Stale docstring, **not owned** (see §4) |
| `Config/**`, `Source/**` (C++) | — | **No matches**; nothing reads the archived paths |

## 3. TTS_REPORT.md — the one real edit this session

`git diff --stat`: **1 file changed, 23 insertions(+), 6 deletions(-)**. Surgical; the
SUPERSEDED banner and all historical content are kept.

1. **§"QA artifacts (kept in the folder)" → "QA artifacts (XTTS era — ARCHIVED 2026-12-10)".**
   Added a dated correction: these files used to be staged into every packaged build because
   `Config\DefaultGame.ini:116` copies `Audio\Voice\` recursively; they now live at
   `Audio\Archive\legacy_voice_audits\` (8 files, 25 994 B), and the staged folder holds only
   the 44 WAVs, the live manifest and its two SRTs.
2. **`_durations.json` label fixed.** Old: "`_durations.json` - final measured durations."
   New: ⛔ **NOT "final measured durations"** — XTTS-era durations superseded 2026-09-28,
   **0 of 44 values within 5 ms of the live VoxCPM2 manifest** (e.g. `ignat_01_ru` 3.72 s here
   vs 1.838 s live), equal to the archived XTTS WAVs rounded to 2 dp; live durations are
   `subtitles.json`'s `dur_ru`/`dur_en`.
3. **The four `.bak-*` snapshots are now listed by name** so the archive inventory is complete.
4. **Line 31** (`_sweep.json`, the Silero F0 sweep sentence) now carries
   "now archived at `Audio\Archive\legacy_voice_audits\`".
5. The `silero_backup\` correction block (already correct since 2026-12-07) is retained
   unchanged.

**Docs re-grepped clean — no edit needed:**

- `AUDIO_SOURCES.md` — the 43 per-file voice rows (`:242-285`), the residual paragraph
  (`:523`) and the location note (`:529-534`) already say
  `Audio\Archive\silero_backup\`; `:160` uses the bare folder name inside a historical
  sentence and is covered by the location note. No stale path form remains.
- `README.md` — `:1872` names the archive path; `:1875-1876` is the dated correction stating
  the old path is gone; `:1951` names the archive. Clean.
- `GDD.md:173` — now reads `Audio\Archive\silero_backup\` (44 файла; moved 2026-10-04). Clean.
- `Source/GrandpaNight/GNVoiceSubsystem.h:10` — archive path (see §1). Clean.

Verification grep (all tracked files): the only `Audio\Voice\silero_backup` hits left are
**correction text that states the old path is gone** — `AUDIO_SOURCES.md:530`,
`PACK_PROVENANCE.md:43`, `TTS_REPORT.md:37/40/180`, `Config/DefaultGame.ini:96`,
`README.md:1875-1876`, `docs/topic/audio-and-music.md:568`. None is a present-tense path claim.

## 4. Out-of-scope residuals (reported, not edited)

1. **`docs/ROADMAP.md:538` Q11 is now stale.** It still lists as open: comments citing
   `DefaultGame.ini:70` / `:34-51`, the 0.5 ms drift comment, "XTTS-era QA JSONs still staged
   in `Audio/Voice/`", and "`TTS_REPORT.md:157-160` still calls `_durations.json` 'final
   measured durations'". Every one of those is closed at HEAD / by this receipt. The
   orchestrator owns ROADMAP.
2. **`.tools/audio/build_audio_sources.py:177`** — the `_VOICE_PROV` literal still embeds
   `Audio\Voice\silero_backup\`. It is a generator string, not a file read, but regenerating
   `AUDIO_SOURCES.md` would re-emit the stale path (AGENTS §4 Audio docs already says prefer
   hand edits; the script is not this lane's file).
3. **`Audio/Voice_Upgrade/_ab_data/measure.py:6` and `.tools/tts/measure.py:6`** — docstrings
   name `Audio\Voice\_asr_audit.json` as the comparison baseline; that file is now archived.
   Docstring only (no open/read in either script), and not owned.
4. `_staging/roadmap/subtitle_audit.md` §5 still says "All five are non-runtime" against a
   six-row table (w19 handoff 7) — noted, untouched.

## 5. `git status --porcelain` summary

- **Modified: 1** — `M Audio/Voice/TTS_REPORT.md` (this lane's only tree change).
- **Untracked: 28** — all pre-existing `_staging/` artifacts from earlier waves (w12/w17/w19/w20
  logs, patches, `.bak` copies, `w19_footsteps_scratch/`, `w19_pre_spatial.i`, …). None created
  by this lane except this receipt's own directory.
- **Staged / renamed: 0** — the QA move is already committed in `7203739`, so it does not
  appear in `git status`.
- No commit, no push.

## 6. Verification performed (commands run this session)

```
git log -S'DefaultGame.ini:116' --oneline -- Source/GrandpaNight/GNVoiceSubsystem.cpp \
    Source/GrandpaNight/GNSubtitleWidget.h          # -> only 7203739
git show --numstat --find-renames 7203739 -- Audio/Voice Audio/Archive
                                                   # 8 x "0 0 Audio/{Voice => Archive/legacy_voice_audits}/..."
stat -c '%s %n' Audio/Archive/legacy_voice_audits/*  # 8 files, TOTAL 25994
git ls-files Audio/Voice | wc -l                    # 49 = 44 WAV + subtitles.json + 2 SRT + 2 docs
ls Audio/Voice | grep -E '^_|bak'                   # none
git grep -nE 'Audio.Voice.silero_backup'            # only correction text (see §3)
git grep -nE '_durations\.json|_asr_audit\.json|_sweep\.json|_xtts_log\.json'
                                                   # TTS_REPORT (fixed), tests comment, ROADMAP, script docstrings
sed -n '65p;86p;95p;116p' Config/DefaultGame.ini     # block bounds / invariant / directive
grep -n 'LoadFileToArray' Source/GrandpaNight/GNVoiceSubsystem.cpp   # :504
git diff --stat                                     # TTS_REPORT.md | 23 +, 6 -
git status --porcelain                              # 1 M, 28 ??
```

## 7. Follow-up 2026-12-10 — tool-script residual paths (fixed on request)

The three residuals reported in §4 as out-of-scope were brought into scope and are now fixed.
Two are comments/docstrings; two are generator strings (they change only the text a future
`build_audio_sources.py` run would emit into `AUDIO_SOURCES.md`), so **no runtime behaviour
changed**. Location verified before editing: `Audio/Archive/silero_backup` **exists** with
**44 tracked WAVs**; `Audio/Voice/silero_backup` **does not exist** and has **0 tracked paths**.

| File:line | Before | After |
|---|---|---|
| `.tools/audio/build_audio_sources.py:157` | `# silero_backup\. See Audio\Voice\PACK_PROVENANCE.md:9-17 and AUDIO_SOURCES.md:17-54.` | `# Audio\Archive\silero_backup\. See Audio\Voice\PACK_PROVENANCE.md:9-17 and AUDIO_SOURCES.md:17-54.` |
| `.tools/audio/build_audio_sources.py:177` | `"voice-cloned from a reference clip in Audio\\Voice\\silero_backup\\, whose "` | `"voice-cloned from a reference clip in Audio\\Archive\\silero_backup\\, whose "` |
| `.tools/audio/build_audio_sources.py:308` | ``| `silero_backup\\` (44) | **CC BY-NC-SA 4.0 -- oldest pack, does not ship** | …`` | ``| `Audio\\Archive\\silero_backup\\` (44) | **CC BY-NC-SA 4.0 -- oldest pack, does not ship** | …`` |
| `Audio/Voice_Upgrade/_ab_data/measure.py:6` | `Audio\\Voice\\_asr_audit.json. True Levenshtein WER is added on top because` | `Audio\\Archive\\legacy_voice_audits\\_asr_audit.json. True Levenshtein WER is added on top because` |
| `.tools/tts/measure.py:6` | `Audio\\Voice\\_asr_audit.json. True Levenshtein WER is added on top because` | `Audio\\Archive\\legacy_voice_audits\\_asr_audit.json. True Levenshtein WER is added on top because` |

The two references on the `:157` line were checked before keeping them: `PACK_PROVENANCE.md:9-17`
is still the live-pack table (`Audio/Voice/*.wav`, 44 files, VoxCPM2) and `AUDIO_SOURCES.md:17-54`
is still the VoxCPM2 correction block. Both paths/ranges valid.

**Grep confirmation after the edits** — every remaining hit names the Archive location:

```
.tools/audio/build_audio_sources.py:157  Audio\Archive\silero_backup\
.tools/audio/build_audio_sources.py:177  Audio\\Archive\\silero_backup\\
.tools/audio/build_audio_sources.py:308  Audio\\Archive\\silero_backup\\
Audio/Voice_Upgrade/_ab_data/measure.py:6   Audio\\Archive\\legacy_voice_audits\\_asr_audit.json
.tools/tts/measure.py:6                     Audio\\Archive\\legacy_voice_audits\\_asr_audit.json
```

5 hits, 5 with the archive path; zero remaining `Audio\Voice\silero_backup` or
`Audio\Voice\_asr_audit.json` forms. Syntax verified, not assumed:
`python -I -c "ast.parse(...)"` → **`AST OK 3 files`** over `build_audio_sources.py`,
`_ab_data/measure.py` and `.tools/tts/measure.py`.

**Diff stat (follow-up):**
- `Audio/Voice_Upgrade/_ab_data/measure.py` | **2 +-** (1 line; tracked).
- `.tools/audio/build_audio_sources.py` and `.tools/tts/measure.py` — **no git diff by
  design**: `.tools/` is gitignored (`.gitignore:42`), so both edits exist on disk
  (mtime 2026-12-10 15:26) and `git status --porcelain -- .tools` is empty. Recorded here
  because git cannot record them.
- Full non-untracked status at follow-up time: `M Audio/Voice/TTS_REPORT.md`,
  `M Audio/Voice_Upgrade/_ab_data/measure.py`, plus two **concurrent-lane** files this lane
  never touched: `M Source/GrandpaNight/GNCutsceneEndpoint.h` and
  `M Source/GrandpaNight/Tests/GNSpatialDownmixTests.cpp`. Still no commit, no push.
