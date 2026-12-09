# w19 subtitle-hygiene receipt — 2026-12-09

Lane: subtitle-hygiene (brief SUB-1…SUB-6, sourced from `_staging/roadmap/subtitle_audit.md`
§5-§6). Source/data lane: **no build, no UBT, no editor, no MCP**. Nothing committed or pushed.
Entry HEAD `820b5bf`; the audit was written at `b0cb55e`, and the doc/test corrections it asked
for landed in `58cd0f6` — so half of the defect list was already closed before this lane started
(`git log --oneline b0cb55e..HEAD -- <path>` for each file below).

## Verdicts

| ID | Verdict |
|---|---|
| SUB-1 | **FIXED this session.** `Audio/Voice/_regen/` (4 tracked files, 17 745 B) **deleted**; no second subtitle table can be staged any more |
| SUB-2 | **Already fixed at HEAD `58cd0f6`, verified.** Remaining stale path claims are outside this lane's ownership → handoff list below |
| SUB-3 | **Already fixed at HEAD `58cd0f6`, verified.** One stale pointer inside the owned test comment re-pointed this session |
| SUB-4 | **Already fixed at HEAD `58cd0f6`, verified.** No further edit needed |
| SUB-5 | **Shipped doc already fixed at HEAD `58cd0f6`, verified.** Stale `GNVoiceSubsystem.cpp` comment remains → handoff |
| SUB-6 | **Already fixed at HEAD `58cd0f6`, verified.** SRT numbers independently re-measured |
| U1–U5 | Untouched — outside this lane's scope by design |

## SUB-1 — FIXED: `Audio/Voice/_regen/` deleted

**Measured this session (python -I, JSON/RIFF/read-only):**

- Live manifest vs `_regen/subtitles.json`: **0 of 44 duration fields identical**.
  Worst ratio **2.803×** — `grandpa_03_ru` 4.278 s (regen) vs 1.526 s (live).
  The audit's cited row `ignat_01_ru` is 3.723 vs 1.838 = 2.026× (real, but not the maximum;
  the audit said "up to 2.03×" — the true maximum is 2.803×).
- `_regen` SRTs: 22 blocks each, totals **RU 76.253 s / EN 62.203 s**, vs the live
  **RU 49.193 s / EN 54.547 s** (both live files 22 blocks, no BOM, first bytes `31 0a 30`).
- `_regen/_regen_report.json` is XTTS-era, frame-exact: its `ignat_01_ru` 3.722979 s =
  178 703 frames, `ignat_01_en` 3.45575 s = 165 876 frames, both matching
  `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` (44 files present).
- The 2026-10-04 staging-fix lane had already counted it: `Research/voice_staging_fix_2026-10-04.md:413-415`
  lists "`_regen\` (4 files, 17 745 B)" among the dev detritus the packaging setting stages —
  exactly the byte total deleted below.

**Deleted (tracked at HEAD, recoverable via `git show HEAD:Audio/Voice/_regen/<file>`):**

| File | Blob | Size |
|---|---|---|
| `_regen_report.json` | `cc8f1a6a5c0d6c7c3ee9f0c47e346fdd7607c6ce` | 8 434 B |
| `subtitles.json` | `3cf33078be6277183d769dba111287ccb56e3df7` | 5 878 B |
| `subtitles.srt` | `84d6202d2d2c8a020dbcd5b0d35875c13daf63eb` | 1 885 B |
| `subtitles_en.srt` | `5cdcf302300a0972b03212b5e0efb0eaf17c7aec` | 1 548 B |

**Why delete rather than regenerate.** The brief asked for the option that cannot drift again.
Regenerating `_regen/subtitles.json` from the shipped manifest produces a second copy that the
next voice re-render falsifies again — the precise mechanism that created SUB-1 — and the stale
SRTs and `_regen_report.json` would remain wrong beside it. The only way to stop staging it is
to remove it from the folder, and the engine source confirms there is no exclusion mechanism to
use instead (re-read this session in `E:\fortnite\UE_5.9`):

- `ProjectPackagingSettings.h:591-615` — the only staging arrays are
  `DirectoriesToAlwaysStageAsUFS / NonUFS / UFSServer / NonUFSServer`; there is no
  "never stage" or per-subfolder exclusion.
- `CopyBuildToStagingDirectory.Automation.cs:845` resolves the path against the content root,
  `:848` warns-and-skips if absent, `:854`/`:860` copy **`StageFilesSearch.AllDirectories`**
  recursively.

This also restores the invariant the config itself states at `Config/DefaultGame.ini:95`
("THIS FOLDER MUST CONTAIN ONLY THE 44 WAVs AND subtitles.json") for the *table* class:
`Audio/Voice/` now holds 58 top-level entries — 44 WAVs + the live manifest + 2 live SRTs +
`PACK_PROVENANCE.md` + `TTS_REPORT.md` + 4 QA/era JSONs + 4 `.bak-*` — and **no second
`subtitles.json`**.

**Config change (comment only, directive untouched):** a dated note above
`+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")` records the deletion and why.
That directive is now at `Config/DefaultGame.ini:116`; the `..` explanation block is `:65-86`;
the folder invariant is `:95`. The pre-existing `:852` pointer for the recursive staging call
was re-measured and corrected to `:854/:860` (5.9 tree).

**Runtime path unchanged** — `GNVoiceSubsystem.cpp:367`
`BaseDir / TEXT("Audio/Voice/subtitles.json")`, as measured this session.

## SUB-2 — already fixed at HEAD; remaining claims handed off

Measured: `Audio/Voice/silero_backup/` **does not exist** (disk: absent) and **0 paths tracked**;
`Audio/Archive/silero_backup/` holds **44 tracked WAVs**. The corrections are already in
`Audio/Voice/PACK_PROVENANCE.md:43` and `Audio/Voice/TTS_REPORT.md:13-14,33-40,161-163`
(committed in `58cd0f6`).

Stale **path** claims that survive elsewhere (do not edit — outside this lane's ownership):

| File:line | Current text (measured) | Note |
|---|---|---|
| `AUDIO_SOURCES.md:242-285` (43 per-file table rows) | "cloned from a reference clip in `Audio\Voice\silero_backup\`" | should be `Audio\Archive\silero_backup\` |
| `AUDIO_SOURCES.md:523` | "a reference clip** in `Audio\Voice\silero_backup\`" | same |
| `README.md:1856` | "`Audio\Voice\silero_backup\` — третий, самый старый пакет" | same |
| `GDD.md:173` | "Фолбэк-набор `Voice\silero_backup\` (44 файла)" | inside a retracted CPML block, but the path is stated present-tense |
| `Source/GrandpaNight/GNVoiceSubsystem.h:10` | "Audio/Voice/silero_backup/ is a THIRD, older pack" | source comment, not this lane's file |
| `Audio/Voice_Upgrade/_ab_data/finalise_voice.py:20`, `render_chatterbox.py:17`, `render_voxcpm2.py:15`, `tsss_analysis.py:25`, `voice_identity.py:20`; docstring `swap_to_voxcpm2.py:18` | hard-coded `E:\GNight\Audio\Voice\silero_backup` | scripts would fail if re-run; move the constant to the archive root |

Already-correct mentions (the grep hits are the correction text itself): `PACK_PROVENANCE.md:43`,
`TTS_REPORT.md:36,39,163`, `Config/DefaultGame.ini:96-97` (records the 2026-10-04 move).
Historical research mentions that describe the pre-move state and should stay as history:
`Research/{audio_coverage_gap_2026-09-28, audio_integration_gap_2026-09-27,
audio_provenance_script_2026-10-01, audio_script_licence_defect_2026-10-04,
audio_voice_audit_2026-10-01, docs_contradictions_2026-09-28, mouth_trigger_decision_2026-10-04,
provenance_gap_2026-10-04, tts_evaluation_2026-09-28, voice_playback_audit_2026-09-30,
voice_provenance_2026-09-30, voice_staging_defect_2026-10-04, voice_staging_fix_2026-10-04}.md`.
`Audio/Voice/_regen/_regen_report.json` also named `silero_backup` as an excluded subdir — gone
with SUB-1.

## SUB-3 — already fixed at HEAD; one stale pointer corrected

- The audit's finding was true at `b0cb55e`: `git grep -n "audible=" b0cb55e --
  Source/GrandpaNight/Tests/GNSubtitleTests.cpp` returns `:47`, `:49`, `:50`, `:999`.
  It is false at HEAD: the header now documents
  `component=1 playing=1 buffered_bytes=` and explains the rename; the only `audible=` left in
  `Source/` is the explanatory comment in `GNVoiceSubsystem.cpp:670` and the header's history note.
- The rename claim was re-verified from source, not inherited: the parent of `ce1fa9e` emits
  `… subtitle_s=%.4f audible=%d chars=%d` (`GNVoiceSubsystem.cpp:617` in that revision) and
  `ce1fa9e` emits `… component=%d playing=%d buffered_bytes=%d chars=%d` (`:666` in that
  revision). The rename did land in `ce1fa9e`.
- Product line measured this session: `_staging/testrun_gate_baseline_nullrhi.log.copy:4127`
  `[GNLog] voice play id=grandpa_02 … audio_s=1.0500 manifest_s=1.050 drift_ms=+0.00
  subtitle_s=1.0500 component=0 playing=0 buffered_bytes=100800 chars=12`.
- **Edit (comments only):** the paragraph cited `GNVoiceSubsystem.cpp:662-669, emitted at :670`;
  this session's read puts the field-semantics comment at `:666-673` and the `UE_LOG` at `:674`.
  Re-pointed with a "re-read 2026-12-09" marker. No assertion changed.

## SUB-4 — already fixed at HEAD; verified, no edit

`GNSubtitleTests.cpp:1041-1047` and `:1085-1089` now state grandpa_04 = 2.360 s RU / 2.771 s EN
(0.411 s) and grandma_03 = 2.039 / 3.706 (1.667 s). Re-measured from
`Audio/Voice/subtitles.json` this session — exact. Top RU/EN gaps: grandma_03 1.667,
ignat_09 1.163, ignat_05 1.054. `GNSubtitleWidget.h:83-86`, cited by the comment, carries the
same numbers and was read. (At `b0cb55e` the old "5.93 s against 3.07 s" text was at `:853`,
`:1035`, `:1076`; all three were rewritten in `58cd0f6`.)

## SUB-5 — doc fixed at HEAD; residual source comment handed off

`PACK_PROVENANCE.md:56-67` now reads **0.000000 s** with the conform receipt. Independent
re-measurement this session: RIFF walk over all **44/44** WAVs gives
`|declared − measured| = 0.000000000 s`. Suite evidence for the same fact:
`_staging/testrun_gate_baseline_nullrhi.log.copy:4127` `drift_ms=+0.00`.

⛔ **Residual, outside ownership:** `GNVoiceSubsystem.cpp:640-653` still says "The two agree to
within 0.5 ms on all 44 files today" (`:642`) and "worst |drift_ms| = 0.50 (grandma_01_en)"
(`:650`). That is the pre-conform baseline and is now false — hand to the source lane.

## SUB-6 — already fixed at HEAD; verified

`TTS_REPORT.md:146-154` carries the correction ("3 s each / 00:00:00 -> 00:01:06" replaced by
per-line, millisecond-exact wording). Independent re-measurement: RU `subtitles.srt` 22 blocks,
total **49.193 s**; EN `subtitles_en.srt` 22 blocks, total **54.547 s**; neither has a BOM.

## Handoffs (files this lane does not own)

1. **`docs/ROADMAP.md`** — `:496` Q11 still presents SUB-1 as open and cites
   `DefaultGame.ini:70` (now `:116`); `:651` still says the staged `_regen/` table "is packaged"
   (now false — deleted); `:455` summarises the audit as open defects. All three need a docs pass.
2. **`GNVoiceSubsystem.cpp:362` and `:536`** — both cite `Config/DefaultGame.ini:70`, which is
   now `:116` (`:70` was correct at `b0cb55e`; the w16 checkpoint added 31 lines above it).
3. **`GNSubtitleWidget.h:28`** — cites `DefaultGame.ini:34-51` for the `..` explanation; that
   block is `:65-86` at HEAD and was already stale before this lane's edits.
4. **`GNVoiceSubsystem.cpp:640-653`** — the stale 0.5 ms drift comment (SUB-5 residual).
5. **Staged stale QA files in `Audio/Voice/`** (outside the `_regen` glob; NOT touched):
   `_durations.json` is XTTS-era — **0 of 44 values within 5 ms of the live manifest**
   (e.g. `ignat_01_ru` 3.72 vs 1.838; it is the `_regen` report rounded to 2 dp);
   `_asr_audit.json`, `_sweep.json`, `_xtts_log.json`, 4 `.bak-*` snapshots, and the two docs
   are also staged by the same recursive directive. Recommendation: move the XTTS-era JSONs to
   `Audio/Archive/` (the `silero_backup` precedent) or delete them, by the same "cannot drift
   again" argument. `TTS_REPORT.md:157-160` still labels `_durations.json` "final measured
   durations" — misleading against the live pack.
6. **`AUDIO_SOURCES.md` / `README.md` / `GDD.md` / `GNVoiceSubsystem.h`** — stale
   `Audio/Voice/silero_backup` paths, table in §SUB-2 above.
7. `_staging/roadmap/subtitle_audit.md` §5's intro says "All five are non-runtime" while the
   table has six rows (SUB-1…SUB-6). Noted here; left as written.

## Files changed by this lane

- **Deleted:** `Audio/Voice/_regen/{_regen_report.json, subtitles.json, subtitles.srt,
  subtitles_en.srt}` (staged deletions; recoverable from git).
- **`Config/DefaultGame.ini`** — comments only; both staging directives untouched. Diff:
  a dated SUB-1 note above the `../Audio/Voice` line and the `:852` → `:854/:860` pointer fix.
- **`Source/GrandpaNight/Tests/GNSubtitleTests.cpp`** — comments only; **no assertion, no test
  name, no code changed** (verified by `git diff`: 3 hunks, all `//` lines).
- **`_staging/roadmap/subtitle_audit.md`** — appended §8 (follow-up status).
- **This receipt.**

## Verification performed

```
git status --porcelain -- Audio/Voice/            # 4 staged deletions, nothing else under Audio/Voice
git diff -- Config/DefaultGame.ini                # comment-only hunks; directive bytes unchanged
git diff -- Source/GrandpaNight/Tests/GNSubtitleTests.cpp   # comment-only hunks
git grep -n "DirectoriesToAlwaysStageAsNonUFS" -- Config/DefaultGame.ini   # :116 / :134 / :160
git grep -n "audible=" b0cb55e -- Source/GrandpaNight/Tests/GNSubtitleTests.cpp  # :47 :49 :50 :999 (old state)
git show ce1fa9e^:Source/GrandpaNight/GNVoiceSubsystem.cpp | grep -n "voice play id="  # audible=%d at :617
git show ce1fa9e:Source/GrandpaNight/GNVoiceSubsystem.cpp  | grep -n "voice play id="  # component=… at :666
python -I  # live vs _regen durations (0/44), SRT totals, 44-file RIFF walk (0.000000000 s),
           # XTTS-archive frame match, _durations.json vs live (0/44 within 5 ms)
git ls-files "Audio/Voice/silero_backup" | wc -l  # 0
git ls-files "Audio/Archive/silero_backup" | wc -l # 44
```
