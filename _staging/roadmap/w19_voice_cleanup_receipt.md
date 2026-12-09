# w19 voice-cleanup receipt — 2026-12-09

Lane: voice-cleanup (handoff items 2-5 of `_staging/roadmap/w19_subtitle_hygiene_receipt.md`).
Source/data lane: **comments and file hygiene only** — no build, no UBT, no editor, no MCP,
no commit. Entry HEAD `820b5bf`. All line numbers below were read this session.

## Verdicts

| # | Defect | Verdict |
|---|---|---|
| 1 | `GNVoiceSubsystem.cpp:362` cites `DefaultGame.ini:70` (now `:116`) | **FIXED** — comment re-pointed, date bumped |
| 2 | `GNVoiceSubsystem.cpp:536` cites `DefaultGame.ini:70` | **FIXED** |
| 3 | `GNVoiceSubsystem.cpp:640-653` claims "agree to within 0.5 ms"; conform measured 0.000 ms | **FIXED** — re-measured **0.000000000 s** this session by a RIFF walk over 44/44 files; the 0.50 is kept as explicitly-labelled history |
| 4 | `GNSubtitleWidget.h:28` cites `DefaultGame.ini:34-51` (now `:65-86`); `:26` cites `:70`; two adjacent stale `GNVoiceSubsystem.cpp` pointers at `:24-25` | **FIXED** |
| 5 | `GNVoiceSubsystem.h:10` names `Audio/Voice/silero_backup/` (moved 2026-10-04) | **FIXED** (handoff item 6 subset) |
| 6 | 8 XTTS-era files still inside the recursively-staged `Audio/Voice/` | **MOVED** — `git mv` to `Audio/Archive/legacy_voice_audits/`, every decision recorded in §3 |
| 7 | Staged folder composition | **STATED** — §4 |

Comment diffs are proven comment-only: every changed line in the three source files begins
with `//` (verification §6 step 2; no executable line touched).

## 1 — Config pointers (hygiene handoff #2)

Measured this session in `Config/DefaultGame.ini` (218 lines):

| Fact | Line |
|---|---|
| Directive `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Voice")` | **`:116`** |
| "WHY THE LEADING `..`" explanation block | **`:65-86`** |
| "⛔ THIS FOLDER MUST CONTAIN ONLY THE 44 WAVs AND subtitles.json" | **`:95`** |

Edits (comments only):

- `GNVoiceSubsystem.cpp:362` — `Config/DefaultGame.ini:70 (re-read 2026-12-06)` →
  `Config/DefaultGame.ini:116 (re-read 2026-12-09)`.
- `GNVoiceSubsystem.cpp:536` — `DefaultGame.ini:70 stages it as` →
  `DefaultGame.ini:116 stages it as`.
- `GNSubtitleWidget.h:26` — `Config\DefaultGame.ini:70` → `Config\DefaultGame.ini:116`.
- `GNSubtitleWidget.h:28` — `DefaultGame.ini:34-51` → `DefaultGame.ini:65-86`.
- `GNSubtitleWidget.h:24-25` — two extra stale pointers found in the same block and fixed:
  `GNVoiceSubsystem.cpp:496` → `:504` (`FFileHelper::LoadFileToArray`), and
  "built at :358-359 and :533" → ":366-367 and :541-542" (the two `ProjectDir()/Audio/Voice`
  constructions; re-read 2026-12-09 marker added).
- `GNVoiceSubsystem.h:10` — `Audio/Voice/silero_backup/` → `Audio/Archive/silero_backup/
  (moved out of Audio/Voice/ on 2026-10-04, so packaging no longer stages it)`.

## 2 — The drift comment (hygiene handoff #4 / SUB-5 residual)

**Re-measured this session, independently of the old receipts**: a Python (`python -I`) RIFF
walk over all 44 WAVs against `Audio/Voice/subtitles.json`:

```
files checked: 44
containers: [(1, 16, 48000)]
worst |declared - measured| = 0.000000000 s  (ignat_01_ru.wav, declared 1.838, measured 1.838000000)
within 0.5 ms: 44 / 44
within 5 ms: 44 / 44
declared == measured to 3dp: 44 / 44
```

Cross-check, `_staging/w49_duration_audit_stdout.txt` (last line, written 2026-10-26):

```
frame delta: min -22  max +24   files changed: 37/44
|HEAD - manifest| worst 0.500 ms   |now - manifest| worst 0.000 ms
```

and `_staging/w49_conform_stdout.txt`: `files: 44   not on target: 0`.

So the true number is **0.000 ms**, and it is structural rather than lucky: the conform
(`_staging/w49_voice_conform.py`, 2026-10-26) rewrote every file to
`round(dur x 48000)` frames, and at 48 kHz a 3-decimal duration is a whole number of frames
by construction (1 ms = 48 samples). The old `0.50` was the **pre-conform** worst
(`grandma_01_en`, `-0.500 ms` — the manifest's 3-decimal rounding of a length that was not a
whole millisecond). The comment block at `GNVoiceSubsystem.cpp:640-657` now states the
measured 0.000000 s with its source, keeps the 0.50 as history labelled as such, and keeps the
older pre-swap `-911 ms` mean / `-3570 ms` worst as history.

## 3 — Stale files moved out of the staged folder (hygiene handoff #5)

**Method.** For each file: (a) `rg --hidden -n` over the repo for the filename, plus
`rg -uu` over `.tts/` and `.tools/` (hidden/ignored) for writers; (b) read the file's own
content; (c) decide per the two precedents — `Audio/Archive/silero_backup/` (moved out
2026-10-04) and `_regen/` (deleted 2026-12-09) — because `Audio/Voice` is staged
**recursively with no exclusion** (`ProjectPackagingSettings.h:591-615`;
`CopyBuildToStagingDirectory.Automation.cs:854/:860`) and the config's own invariant
(`DefaultGame.ini:95`) forbids extra content.

**No runtime reader exists for any of the 8.** The game's only manifest read is
`Audio/Voice/subtitles.json` (`GNVoiceSubsystem.cpp:367`), and no file under `Source/` or
`Config/` opens any of these. The only writers are the **superseded** `.tts/` XTTS/Silero
pipeline (`OUT = r'E:\GNight\Audio\Voice'`, `.tts/gen_voice.py:12`, `.tts/finalize.py:9`),
which the live VoxCPM2 pack does not use. Because the files are referenced by shipped docs as
provenance (`TTS_REPORT.md`, `AUDIO_SOURCES.md`), they were **moved, not deleted** — the
`Audio/Archive/silero_backup/` treatment.

| File (size) | What it is | Readers / writers (measured) | Decision |
|---|---|---|---|
| `_durations.json` (1 232 B) | Dict of 44 `filename -> 2-dp seconds`; values equal `_xtts_log.json`'s `dur` fields — the XTTS-era durations | Writers `.tts/gen_voice.py:125`, `.tts/finalize.py:56`, both into `Audio/Voice/`, both superseded. Readers: none. Named in `TTS_REPORT.md:159`, `Research/{level_tower_spec_2026-09-27:126, voice_staging_fix_2026-10-04:414, ARCHITECTURE:479, outcome_audit_2026-10-05:125}`, and `GNSubtitleTests.cpp:1046` (comment: "the XTTS-era `_durations.json`, superseded 2026-09-28") | **MV** |
| `_asr_audit.json` (5 337 B) | Whisper-small transcripts + `sim` per file (XTTS-era QA) | Writer `.tts/asr_audit.py:71` (superseded). Readers: none — `.tools/tts/measure.py:6` and `Audio/Voice_Upgrade/_ab_data/measure.py:6` only *name* it in a docstring, and `measure.py`'s own cache default is `.tools\tts\logs\asr_cache.json` (`:202`). Named in `TTS_REPORT.md:157`, `Research/{tts_evaluation_2026-09-28:69, voice_staging_fix:414, ARCHITECTURE:479}` | **MV** |
| `_sweep.json` (1 110 B) | Silero EN F0 sweep, 50 candidates `{en_N: [F0_Hz, ...]}`; `en_46` = 101.9 Hz matches TTS_REPORT's "101 Hz" | Writer: none in the tree. Named in `TTS_REPORT.md:31,159`; report-text mentions in `.tts/gen_voice.py:178`, `.tts/finalize.py:96` | **MV** |
| `_xtts_log.json` (3 518 B) | Per-file `{dur, src:"xtts", att}` provenance of the XTTS renders | Read/written only by the superseded pipeline: `.tts/gen_xtts_fix.py:51,84`, `.tts/gen_xtts.py:149`, `.tts/gen_fix2.py:68,101`, `.tts/finalize.py:74`. Named in `TTS_REPORT.md:158`, `Research/{voice_provenance_2026-09-30:382, ARCHITECTURE:479}` | **MV** |
| `subtitles.json.bak-20260925-213738` (5 478 B) | Pre-promotion manifest snapshot | No code reads it. `AUDIO_SOURCES.md:448` states "Pre-promotion copies are kept as `subtitles.*.bak-20260925-213738`"; `Research/ARCHITECTURE.md:480` lists "3 × `*.bak-20260925-213738`" | **MV** |
| `subtitles.json.bak-pre-retime-20260928` (5 878 B) | Manifest snapshot from before the 2026-09-28 VoxCPM2 retime — the "before" evidence for the retime story | No code reads it; no doc names it by this exact name (referenced collectively by `AUDIO_SOURCES.md:448`) | **MV** |
| `subtitles.srt.bak-20260925-213738` (1 889 B) | Pre-promotion RU SRT snapshot | No code reads it; `AUDIO_SOURCES.md:448` / `Research/ARCHITECTURE.md:480` as above | **MV** |
| `subtitles_en.srt.bak-20260925-213738` (1 552 B) | Pre-promotion EN SRT snapshot | Same | **MV** |

**Reference tally (the count behind each decision):** runtime readers **0 / 8 files** — the
only writer set is the superseded pipeline (`_durations.json` 2 call sites, `_asr_audit.json`
1, `_xtts_log.json` 6 lines in 4 scripts, `_sweep.json` 0 writers). Evidence mentions outside
`_staging` snapshots: `_durations.json` **6** (TTS_REPORT 1 + Research 4 + a test comment),
`_asr_audit.json` **6** (TTS_REPORT 1 + Research 3 + 2 measure.py docstrings), `_xtts_log.json`
**3** (TTS_REPORT 1 + Research 2), `_sweep.json` **2** (TTS_REPORT) + 2 report-text mentions,
and the four `.bak-*` are covered collectively by **2** docs (`AUDIO_SOURCES.md:448`,
`Research/ARCHITECTURE.md:480`). Each file also appears in 9 stored tree snapshots (3 blocks
in `_staging/beta1_compare/tree_hashes.json` + 6 `_staging/w8b_tree_*.txt`). The mentions are
why these are provenance; the zero runtime readers are why they do not belong in the staged
folder.

Stale-file verdict, measured on `_durations.json`: **0 of 44 values within 5 ms of the live
manifest**; largest gap `grandpa_04_ru` legacy 5.93 s vs live 2.360 s (**2.51x**). The file is
the 2-dp copy of the `_regen` report the previous lane deleted, and `TTS_REPORT.md:159`'s
"final measured durations" label is misleading against the live pack — see handoffs.

Receipt for the move: `git status --porcelain` shows all 8 as staged renames (`R `), byte
content unchanged:

```
R  Audio/Voice/_asr_audit.json -> Audio/Archive/legacy_voice_audits/_asr_audit.json
R  Audio/Voice/_durations.json -> Audio/Archive/legacy_voice_audits/_durations.json
R  Audio/Voice/_sweep.json -> Audio/Archive/legacy_voice_audits/_sweep.json
R  Audio/Voice/_xtts_log.json -> Audio/Archive/legacy_voice_audits/_xtts_log.json
R  Audio/Voice/subtitles.json.bak-20260925-213738 -> ...
R  Audio/Voice/subtitles.json.bak-pre-retime-20260928 -> ...
R  Audio/Voice/subtitles.srt.bak-20260925-213738 -> ...
R  Audio/Voice/subtitles_en.srt.bak-20260925-213738 -> ...
```

`Audio/Archive/legacy_voice_audits/` is **not** any staging path: the only
`DirectoriesToAlwaysStageAs*` entries are `../Audio/Voice` (`:116`), `../Audio/Generated`
(`:134`), `../Audio/Music` (`:160`) and `../CutsceneScripts` (`:217`).

## 4 — Staged folder state after cleanup

`Audio/Voice/` now holds **49 tracked files + `peaks/`** (50 top-level entries; `git ls-files`
= 49):

| Content | Count | Note |
|---|---|---|
| `*.wav` | **44** | all `(1 ch, 16-bit, 48 000 Hz)`, verified by the same RIFF walk |
| `subtitles.json` | 1 | the live manifest — the only file the runtime reads (`GNVoiceSubsystem.cpp:367`) |
| `subtitles.srt`, `subtitles_en.srt` | 2 | the **live** sidecars (not owned by this lane; `TTS_REPORT.md:146-154`) |
| `PACK_PROVENANCE.md`, `TTS_REPORT.md` | 2 | folder provenance docs (not owned by this lane) |
| `peaks/` | 1 dir, 44 `.reapeaks` | REAPER peak cache; **untracked**, ignored via `.gitignore:87` (`*.reapeaks`), but still copied by the recursive staging step because it exists on disk — see handoffs |

No second `subtitles.json` and no XTTS-era audit file remains in `Audio/Voice/`.

## 5 — Handoffs (files this lane does not own)

1. **`AUDIO_SOURCES.md:448`** — "Pre-promotion copies are kept as
   `subtitles.*.bak-20260925-213738`": still true, but they now live at
   `Audio/Archive/legacy_voice_audits/`. The path needs updating (doc lane).
2. **`TTS_REPORT.md:156-160`** — "QA artifacts (kept in the folder)" is now false (they were
   moved out), and `:159`'s "`_durations.json` - final measured durations" is misleading
   against the live pack (0/44 within 5 ms; XTTS-era). Needs a dated correction.
3. **`.tts/gen_voice.py:12,125` and `.tts/finalize.py:9,56`** still write `_durations.json`
   into `Audio/Voice/`, and `.tts/gen_xtts*.py` / `gen_fix2.py` write `_xtts_log.json` there.
   Re-running the superseded XTTS pipeline would re-pollute the staged folder. The live pack
   comes from `Audio/Voice_Upgrade/voxcpm2/`; these scripts are off the live path.
4. **`peaks/`** — 44 `.reapeaks` files (ignored in git, present on disk) are still staged by
   `DirectoriesToAlwaysStageAsNonUFS` recursively. Recommendation: delete the cache or give
   it an out-of-folder home in a later lane; not touched here.
5. `docs/ROADMAP.md` Q11 and the rest of the hygiene receipt's handoffs are unchanged by this
   lane.

## 6 — Files changed by this lane

- `Source/GrandpaNight/GNVoiceSubsystem.cpp` — **comments only**, 3 hunks (two pointer fixes,
  the drift block rewrite). No executable line.
- `Source/GrandpaNight/GNVoiceSubsystem.h` — **comments only**, 1 hunk.
- `Source/GrandpaNight/GNSubtitleWidget.h` — **comments only**, 1 hunk (3 pointers).
- 8 staged renames `Audio/Voice/<file>` → `Audio/Archive/legacy_voice_audits/<file>`.
- This receipt.

## 7 — Verification performed

```
git status --porcelain -- Audio/ Source/GrandpaNight/GNVoiceSubsystem.cpp \
    Source/GrandpaNight/GNVoiceSubsystem.h Source/GrandpaNight/GNSubtitleWidget.h
  # 8 staged renames, the previous lane's 4 staged _regen deletions, 3 modified sources
git diff -U0 -- <the three source files> | rg '^[+-][^+-]' | rg -v '^[+-][[:space:]]*//'
  # empty  -> every changed line is a comment
rg -n "DefaultGame\.ini:70|DefaultGame\.ini:34-51|GNVoiceSubsystem\.cpp:496|:358-359|Audio/Voice/silero_backup" <the three files>
  # empty  -> no stale pointer left
wc -l Config/DefaultGame.ini                      # 218
sed -n '65p;86p;95p;116p' Config/DefaultGame.ini  # WHY THE LEADING ".." / block end / MUST CONTAIN ONLY / +Directories...
git ls-files Audio/Voice | wc -l                  # 49  (44 wav + manifest + 2 live srt + 2 md)
git ls-files "Audio/Voice/*.wav" | wc -l          # 44
git ls-files Audio/Archive/legacy_voice_audits | wc -l   # 8
python -I  # RIFF walk over 44 WAVs vs subtitles.json: worst 0.000000000 s, 44/44 exact
python -I  # _durations.json vs live: 0/44 within 5 ms, largest gap 2.51x (grandpa_04_ru)
```
