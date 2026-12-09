# w19 audio-sources-fix receipt — 2026-12-09

Lane: **audio-sources-fix** (docs/data). Entry HEAD `820b5bf`. **No build, no UBT, no editor,
no MCP, no commit/push.** One file edited (`AUDIO_SOURCES.md`); this receipt is the only new file.
The generator `.tools\audio\build_audio_sources.py` was **not run** (the audit's rule: `--force` is
lossy, hand-edit is the rule).

## Verdicts

| # | Brief item | Verdict |
|---|---|---|
| 1 | `AUDIO_SOURCES.md:242-285` — 43 rows cite `Audio/Voice/silero_backup` | **FIXED.** 43 voice rows re-pointed to `Audio\Archive\silero_backup\` |
| 2 | `:523` — same class | **FIXED.** Residual paragraph re-pointed; one dated location note added |
| 3 | Search whole file for `_regen` | **NO-OP IN THIS FILE — 0 occurrences.** Nothing presents `_regen` as current/staged here. Repo-wide hits are historical/audit text → handoff |
| 4 | `Audio/Voice_Upgrade/_ab_data` roots | **VERIFIED, no edit needed.** Folder exists (23 entries) and every cited script exists. Residual: 6 `_ab_data` scripts hard-code the pre-move path → handoff |
| 5 | Licence verdicts / YES-NO-REPLACE counts untouched | **HELD.** Diff is 44 path strings + a 7-line dated note; no verdict, count or provenance statement changed |

## What changed in `AUDIO_SOURCES.md`

**Edit 1 — global path correction.** Exact fixed-string replacement
`Audio\Voice\silero_backup\` → `Audio\Archive\silero_backup\`, **44 occurrences on 44 lines**:

- `:242-285` — the 43 VoxCPM2/cloned voice rows (line `:251`, the procedural `grandpa_01_ru.wav`
  row, never carried the full path and is unchanged);
- `:523` — the §B residual paragraph ("cloned from a reference clip in …").

**Edit 2 — one dated note** after the §B residual block (now `:528-534`):

> 📁 **Location note — 2026-12-09.** The reference set was moved from
> `Audio\Voice\silero_backup\` to `Audio\Archive\silero_backup\` on **2026-10-04**
> (recorded in `Config\DefaultGame.ini:96-97`). Measured this session: **44 WAVs** at the
> new path, **0** at the old one, 44 tracked by git. The move changed no licence term —
> the set is still CC BY-NC-SA 4.0 and still not shipped. Every voice row above and the
> residual paragraph now cite the archive path.

Bare `silero_backup\` mentions in historical/correction prose (`:39`, `:160`, `:167`, `:169`,
`:177`, `:194`, `:355`, `:510`, `:530`) were deliberately **left as names, not paths** — they make
no location claim, and editing them would touch licence/provenance wording the brief protects.

## Evidence (every number from a command run this session)

**Disk state — old path gone, new path real:**

```
test -d Audio/Voice/silero_backup            → ABSENT
ls Audio/Archive/silero_backup | wc -l       → 44   (grandma_*/grandpa_*/ignat_* × RU/EN)
git ls-files Audio/Archive/silero_backup | wc -l → 44 (all tracked)
awk NR 90..120 Config/DefaultGame.ini        → :96-97 record the 2026-10-04 move
                                                ("MOVED to Audio\Archive\silero_backup\ on 2026-10-04")
```

**Edit is exactly the intended change:**

```
grep -Fc 'Audio\Archive\silero_backup\' AUDIO_SOURCES.md  → 45  (44 corrected lines + 1 new note)
grep -Fn 'Audio\Voice\silero_backup\'  AUDIO_SOURCES.md  →  1  (only the note's "moved from" history)
git diff --numstat -- AUDIO_SOURCES.md                    → 51 added / 44 removed
git diff added/removed line counts                        → 51 / 44  (44 swaps + 7 note lines)
git status --porcelain -- AUDIO_SOURCES.md                → " M AUDIO_SOURCES.md" (only this file)
```

**`_regen` search (brief item 3):** `grep -ni "_regen" AUDIO_SOURCES.md` → **0 hits**. The
case-insensitive `regen` hits in this file are the English word "regenerat*" (`:63`, `:111`,
`:436`, `:446`, `:449`, `:460`, `:462`, `:557`, `:583`) and refer to the live SRTs
(`Audio/Voice/subtitles.json`, `subtitles.srt`, `subtitles_en.srt` all exist; 4 `.bak-*` present),
not the deleted folder. **Nothing in this file to update** — the brief's premise holds for other
docs, not for `AUDIO_SOURCES.md`.

**`_ab_data` roots (brief item 4):** `Audio/Voice_Upgrade/_ab_data` exists with **23 entries**;
each cited file was tested present: `render_voxcpm2.py` YES, `procedural_tsss.py` YES,
`finalise_voice.py` YES, `render_chatterbox.py` YES. The other cited roots also exist:
`_archive_xttsv2_cpml_20260928` (44 files), `voxcpm2` (45 entries), `procedural`. The rows cite
these as **where the render happened**, which is true of the files on disk, so no correction and
no UNVERIFIED marking was needed.

## Handoffs (outside this lane's ownership — not edited)

1. **`README.md:1856`** — still reads `` `Audio\Voice\silero_backup\` — третий, самый старый
   пакет `` (re-measured this session). Same one-token fix.
2. **`GDD.md:173`** — still reads `Voice\silero_backup\` in the (retracted) CPML blocker block.
   Historical framing, but present-tense path.
3. **`Source/GrandpaNight/GNVoiceSubsystem.h:10`** — source comment "Audio/Voice/silero_backup/
   is a THIRD, older pack"; comment-only, source lane.
4. **`Audio/Voice_Upgrade/_ab_data` scripts hard-code the pre-move root** — a re-run would fail:
   `finalise_voice.py:20`, `render_chatterbox.py:17`, `render_voxcpm2.py:15`,
   `tsss_analysis.py:25`, `voice_identity.py:20` (`E:\GNight\Audio\Voice\silero_backup`), and the
   `swap_to_voxcpm2.py:18` docstring. Already listed by lane subtitle-hygiene; left untouched here.
5. **`docs/ROADMAP.md` still presents SUB-1 as open/staged** (subtitle-hygiene handoff #1, still
   true this session): `:461` and `:502` describe `Audio/Voice/_regen/subtitles.json` as a live
   snapshot and cite `DefaultGame.ini:70` (now `:116`); `:666` says "the staged `_regen/`
   pre-VoxCPM2 table is packaged", which the 2026-12-09 deletion made false. Docs lane needed.
6. **Historical mentions that should stay as history**: `Research/audio_coverage_gap_2026-09-28.md`
   (`:14`, `:321`), `Research/verify_wave2_24bit_module_2026-09-28.md:618`,
   `Research/voice_staging_fix_2026-10-04.md` (`:222`, `:415`), `_staging/roadmap/subtitle_audit.md`
   (`:267`, `:301`, `:330-333`). These describe pre-move / pre-deletion state and were not touched.
7. **`Audio/Voice/_durations.json` and the XTTS-era QA JSONs** remain staged (subtitle-hygiene
   handoff #5). `AUDIO_SOURCES.md` does not cite them, so no edit here.

## Files changed by this lane

- **`AUDIO_SOURCES.md`** — 44 path corrections + 7-line dated location note (51/44 line diff).
- **This receipt.**

## Verification performed

```
test -d Audio/Voice/silero_backup && echo PRESENT || echo ABSENT        # ABSENT
ls Audio/Archive/silero_backup | wc -l                                  # 44
git ls-files Audio/Archive/silero_backup | wc -l                        # 44
awk 'NR>=90 && NR<=120' Config/DefaultGame.ini | grep -i silero/archive # :96-97 move record
grep -Fc 'Audio\Archive\silero_backup\' AUDIO_SOURCES.md                # 45
grep -Fn 'Audio\Voice\silero_backup\' AUDIO_SOURCES.md                  # 1 (note's history)
git diff --numstat -- AUDIO_SOURCES.md                                  # 51 / 44
grep -ni "_regen" AUDIO_SOURCES.md                                      # 0 hits
ls Audio/Voice_Upgrade/_ab_data                                         # 23 entries, all cited scripts present
```
