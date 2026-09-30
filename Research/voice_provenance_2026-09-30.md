# Voice provenance — the 44 lines are VoxCPM2, and the licence is Apache-2.0

**Lane:** voice-provenance. **Date:** 2026-09-30.
**Files owned and written:** `AUDIO_SOURCES.md`, `Research/voice_provenance_2026-09-30.md`.
**No editor, `UnrealEditor-Cmd` or build was run. No audio was played. No WAV was modified.**

**Verdict in one line:** the audio was always VoxCPM2; the paperwork said XTTS-v2/CPML; the
CPML verdict was therefore void *and so was the "must not ship" row that followed from it* —
and the licence that actually applies is **Apache-2.0**, read off the model's own card.

**Status of the licence question a prior lane declined to answer: CLOSED**, with one named
residual that is an owner decision, not an agent's (§4.3).

---

## 1. The model distribution, re-derived here

I did not take the summary on trust. I hashed every file in `Audio\Voice\` and matched it
against **seven** candidate packs, requiring the match to be *unique*.

| Pack | Files | Distinct hashes |
|---|---|---|
| `Audio\Voice\` (**live**) | 44 | 44 |
| `Voice_Upgrade\voxcpm2\` | 44 | 44 |
| `Voice_Upgrade\procedural\` | 1 | 1 |
| `Voice_Upgrade\_archive_xttsv2_cpml_20260928\` | 44 | 44 |
| `Voice_Upgrade\chatterbox\` | 44 | 44 |
| `Voice\Voice\silero_backup\` | 44 | 44 |
| `Voice_Upgrade\voxcpm2_pilot\` + `chatterbox_pilot\` | 4 + 4 | — |

### 1.1 Result

| Match | Count |
|---|---|
| live file byte-identical to `voxcpm2\` | **43** |
| live file byte-identical to `procedural\` | **1** (`grandpa_01_ru.wav`) |
| live file byte-identical to the **archived XTTS** pack | **0** |
| live file byte-identical to `chatterbox\` | **0** |
| live file byte-identical to `silero_backup\` | **0** |
| **unmatched** | **0** |
| **ambiguous** (matched more than one pack) | **0** |

**43 VoxCPM2 + 1 procedural, 0 XTTS-v2.** Confirmed. The zero-ambiguity result matters as
much as the distribution: because no live hash occurs in two packs, the mapping is a
*proof*, not a best guess.

### 1.2 The archive is genuinely the rejected pack

- `live == _archive_xttsv2_cpml_20260928` → **0 / 44**. The swap happened; this is not a rename.
- The archive holds 44 distinct hashes, **13 293 676 bytes**, all mtime **2026-09-13** —
  the original render date, preserved by `shutil.copy2` in the swap script.
- The archive is **disjoint from `silero_backup`** (0 shared hashes), confirming they are
  two different packs and that `silero_backup` is *not* a backup of the shipped one.
- The mechanism is on disk and self-documenting:
  `Audio\Voice_Upgrade\_ab_data\swap_to_voxcpm2.py` archives the baseline, verifies every
  archive copy by SHA256 *before* overwriting, installs 43 VoxCPM2 + 1 procedural, then
  re-verifies on disk. The docstring states the archive is "deliberately OUTSIDE
  `Audio/Voice`" so 13 MB of dead audio is not staged by packaging.

### 1.3 Sample rate — 48 kHz native, and any 24 kHz/22.05 kHz assumption is wrong

RIFF `fmt ` walk over all 44 live files:

```
(rate, channels, bits) histogram: {(48000, 1, 16): 44}
files NOT 48000/mono/16bit: 0
rates present: [48000]
any 22050/24000 present: False
```

**VoxCPM2 is a 48 kHz model** and there is **no resample stage**. The model card: *"48kHz
Studio-Quality Output — Accepts 16kHz reference; outputs 48kHz via AudioVAE V2's built-in
super-resolution"*, and the table row *"Audio VAE | AudioVAE V2 (asymmetric encode/decode,
16kHz in → 48kHz out)"*. The project's own render script says it outright —
`Audio\Voice_Upgrade\_ab_data\render_voxcpm2.py`: `raw_sr = 48000  # VoxCPM2 is 48 kHz native`.

**This is a real difference from the old pipeline, not a cosmetic one.** The archived XTTS
pack *was* 24 kHz upsampled to 48 kHz (`Audio\Voice\TTS_REPORT.md:39`, inside that report's
correctly-marked superseded block). So any document describing a 24 kHz stage, a 22.05 kHz
rate, or a resample step describes a pipeline that no longer runs. `AUDIO_SOURCES.md` had no
wrong rate — it said 48 kHz throughout — but it did imply a resample by naming XTTS, and
that is now corrected.

### 1.4 Two more stale facts found in the table I own

The old `AUDIO_SOURCES.md` voice rows carried the **archived** pack's numbers, not the live
files'. This is a second, independent defect that a model-label fix alone would not catch:

| | Old table said | Actually on disk |
|---|---|---|
| `grandma_01_en.wav` | 381 450 B | **299 420 B** |
| `grandpa_01_ru.wav` | 149 822 B, 0:02 | **83 564 B, 0.870 s** (procedural) |
| RU/EN mean divergence | ≈ 798 ms | **486 ms** |
| Worst divergence | 2857 ms on `grandpa_04` (5.93 vs 3.07 s) | **1667 ms on `grandma_03`** (2.039 vs 3.706 s); `grandpa_04` is now 2.360 vs 2.771 s |
| Per-language total | RU 76.253 s / EN 62.203 s | **RU 49.191 s / EN 54.545 s** |

Every byte count in the old voice block matched `_archive_xttsv2_cpml_20260928\`. The table
was a description of files that have not been in `Audio\Voice\` since 2026-09-28. All 44
rows are now re-measured from the delivered files (total **9 960 616 B**, **103.74 s**).

---

## 2. Why two project sources already disagreed

`Source\GrandpaNight\GNVoiceSubsystem.h:6-9` and `Audio\Voice\PACK_PROVENANCE.md:13-17`
were already correct before this lane ran. They say VoxCPM2, 43 + 1 procedural, Apache-2.0.
`AUDIO_SOURCES.md` said XTTS-v2, CPML, must-not-ship. **The code comments were right and the
provenance ledger was wrong**, which is the least comfortable order for a ledger to be in,
because the ledger is the document people trust on licence questions.

`PACK_PROVENANCE.md` was also right about a second thing the ledger got wrong: `:43` calls
`silero_backup\` **CC BY-NC-SA 4.0**, while `AUDIO_SOURCES.md:56` called it UNVERIFIED
because "the HF model card returned HTTP 401". I resolved that in §4.2 — and the ledger's
version was the wrong one.

---

## 3. What I changed in `AUDIO_SOURCES.md`

Only that file. Nothing else in the repo was touched.

| # | Change | Where |
|---|---|---|
| 1 | New headline correction: the pack is VoxCPM2/Apache-2.0, and the CPML verdict was void **in both directions** (an earlier version said YES, the next said NO — both wrong about the same files) | new §after the ZERO-PURCHASES rule |
| 2 | The SHA256 re-derivation table (43+1, 0 unmatched, 0 ambiguous, 0 vs archive, 0 vs silero) | same block |
| 3 | The 48 kHz-native point, and that any 24/22.05 kHz assumption describes a dead pipeline | same block |
| 4 | A warning that the **generator still hardcodes the defect** (§5) | same block |
| 5 | New `YES*` verdict defined — permissive on the model, with a named residual | "How to read this table" |
| 6 | Summary counts: **0 YES → 44 YES\***; **48 NO → 4 NO**; headline retitled "the voice is now licence-clear; the music is not" | "Summary" |
| 7 | The 2026-09-25 CPML pass demoted to **"Superseded history"**, kept verbatim and marked void — rows 1–3 were sound reasoning on a false premise; deleting the argument would be indistinguishable from never making it | "HEADLINE" |
| 8 | Four new correction rows (7–10): the model, the void CPML verdict, the mis-fetched Silero licence, and the surviving residual | new subsection |
| 9 | Licence-bases table: voice row → **Apache-2.0** with primary source and revision-pinned chain of custody; `silero_backup\` row → **CC BY-NC-SA 4.0** with primary source | "Licence bases" |
| 10 | All **44 voice rows** rewritten: true model, true licence, true renderer, true bytes, true durations, `YES*` instead of `NO`, and a replacement column that no longer demands a re-record | inventory |
| 11 | `grandpa_01_ru.wav` gets its own cell — **procedural, no TTS model at all** | inventory |
| 12 | Every voice row now carries the ⚠ residual and the model card's impersonation clause | inventory |
| 13 | Voice timing contract: divergence figures re-measured, with ⚠ that the old ones were the archived pack's | "Voice timing contract" |
| 14 | Section B rewritten: the inherited error **named** ("a licence check proves a licence, never that the licence is the right one"), Silero now actually verified, XTTS row marked MOOT, the surviving residual stated | Addendum B |
| 15 | Replacement option 4 ("Keep XTTS and ship non-commercially") **withdrawn** | Addendum B |
| 16 | New audibility section (§6) | new |
| 17 | "Voice (44 lines)" category row → VoxCPM2/Apache-2.0 + residual | "Categories" |

Verified after writing: 44/44 voice rows carry `Shippable? = **YES\***`; **all 10 tables in
the file are well-formed** (I introduced and then fixed two ragged rows — a missing trailing
cell and a stray extra pipe; a broken table row is invisible in a rendered diff and it was
worth the check).

**The net effect on the project's own headline:** the project's audio licensing position is
*better*, not worse. What remains uncleared is the **music** — 4 commercial-album tracks and
3 untagged ambience beds — and that blocker never involved the voice.

---

## 4. The licence truth, with primary sources

### 4.1 VoxCPM2 — Apache-2.0, established

The prior lane declined to substitute this because it could not evidence it, and suggested
the answer might be recoverable from the archive. **It is not in the archive.** A filesystem
sweep for `*licen*`, `*LICENSE*`, `*COPYING*`, `*NOTICE*`, `*terms*`, `*EULA*` across
`E:\GNight\Audio\` returns **nothing**. The reason is mechanical and worth recording:

> `E:\GNight\.tools\tts\download_voxcpm2.py` fetched the weights with an explicit
> `allow_patterns` list of **seven** files — `config.json`, `model.safetensors`,
> `audiovae.pth`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`,
> `tokenization_voxcpm2.py`. **No licence file was ever requested.** The gap is a
> consequence of how the model was downloaded, not evidence that the licence is absent.

**Primary source — the model card**, `huggingface.co/openbmb/VoxCPM2`:

- YAML front matter: `license: apache-2.0`
- HF API `cardData.license`: `apache-2.0`; tags include `license:apache-2.0`
- Closing section, verbatim: *"Released under the Apache-2.0 license, free for commercial
  use."*
- Highlight bullet: *"Fully Open-Source & Commercial-Ready — Apache-2.0 license, free for
  commercial use"*

**Chain of custody — the licence attaches to the exact bytes on disk:**

- The weights in `.tools\tts\models\VoxCPM2\` are HF revision
  **`32279effe8c19989596f05d353d1447f51d9e915`**, recorded in
  `.cache\huggingface\download\*.metadata` and in the repo tree JSON
  `.cache\huggingface\trees\32279eff….json`.
- That revision is the **current `sha` of `openbmb/VoxCPM2` today**.
- `model.safetensors` SHA256
  `f7f964cfa9da23653baec6e6f7750719977ad944ed9f95fe52fe3a620506891d`
  (4 580 080 592 B) matches the tree's `lfs_sha256` exactly.

So the licence read from the card provably describes the model that rendered these files.
**A re-cut is reproducible, not a re-roll.** That is recorded in the ledger rows.

**One precision note.** The repo ships **no `LICENSE` file** — the HF `siblings` list and the
on-disk tree both contain exactly nine entries, none of them a licence. The declaration is
the model card's `license:` metadata plus its prose. That is the normal and accepted way HF
declares a licence, and it is a real primary source, but it is a *declaration* rather than a
retrieved licence text, and the ledger should not pretend otherwise. I have written it that
way.

### 4.2 `silero_backup\` — CC BY-NC-SA 4.0, now actually verified

This closes the `AUDIO_SOURCES.md:56` / `PACK_PROVENANCE.md:43` contradiction. **`PACK_PROVENANCE.md`
was right.**

- `raw.githubusercontent.com/snakers4/silero-models/master/LICENSE`, line 1, verbatim:
  **"Attribution-NonCommercial-ShareAlike 4.0 International"**
- The GitHub API reports the repo as `NOASSERTION` / "Other" — because of exactly the
  inconsistency below.
- ⚠ **The source contradicts itself on ShareAlike.** `LICENSE` says **SA**. The README badge
  says "CC BY-NC 4.0". The README prose says "CC-NC-BY". So: **NonCommercial is
  unambiguous; ShareAlike is ambiguous in the source itself.** Recorded as CC BY-NC-SA 4.0
  (the operative file) with the SA question flagged rather than resolved by guess.
- The only MIT carve-out is the `v5_cis_base*` "CIS Base Models" group (README §"V5 CIS Base
  Models" → `LICENSE_CIS`). The package actually used is **`v4_ru`** (`models.yml:206-209`,
  `v4_ru.pt`, speakers `eugene` / `aidar` / `kseniya`), which is **not** in that group, and
  README:419 is explicit that the MIT exception covers only the base CIS models.

**So the earlier "UNVERIFIED" was an artefact of a failed fetch.** The HF API returns
`HTTP 401` for these repos *from this environment* — I reproduced that, while the same
client read `openbmb/VoxCPM2` without difficulty, so it is repo-specific, not a network
wall. Conflating "the API refused me" with "no licence exists" is what produced the gap.

### 4.3 ⚠ The residual that survives — and it is an owner decision

Apache-2.0 covers the model **and its outputs**. But every one of the 44 lines was
**cloned from a reference clip** in `Audio\Voice\silero_backup\`, and that generator is
**CC BY-NC-SA 4.0**. Apache-2.0 does not obviously relicense a *cloned voice identity*, and
the **NonCommercial** term is unambiguous in every reading of the source.

**I am not resolving this, and I did not mark the rows a flat `YES`.** They are `YES*`:
permissive on the model, with this named. Options that are the owner's to weigh:

1. **Accept it.** The distribution decision on record is *for friends, not commercially
   shipped*, which the NC term permits.
2. **Re-record** with the installed HyperX QuadCast S. Closes the residual *and* the
   audibility gap in §6, because a human performance carries no cloned identity.
3. **Get an owner's ruling on whether a cloned timbre inherits the reference's terms.** That
   is a legal question, not an engineering one.

Two things that *do* reduce the concern, recorded so the decision is informed: the reference
voices are **synthetic Silero TTS speakers**, not recordings of real people (`v4_ru`:
eugene/aidar/kseniya; `v3_en`: en_46/en_21/en_11), so no identifiable human is being cloned.
And the VoxCPM2 card's own limitations clause — forbidding "impersonation, fraud, or
disinformation" — is not engaged by a horror antagonist with a fictional voice.

---

## 5. 🔴 The generator will put the defect back

**`E:\GNight\.tools\audio\build_audio_sources.py` is the script that writes
`AUDIO_SOURCES.md`, and it still hardcodes the CPML text.** Anyone re-running the documented
command in the file's own header (`python …\build_audio_sources.py`) overwrites my
correction with the XTTS/CPML rows.

| Line | Content |
|---|---|
| `.tools\audio\build_audio_sources.py:95` | `# --- the 44 XTTS voice lines ---` |
| `:97-100` | the hardcoded "Coqui XTTS-v2 … CPML — confirmed on the model card at huggingface.co/coqui/XTTS-v2" prose |
| `:215` | `\| 44 x voice WAV \| **CPML, non-commercial** \| HF model card coqui/XTTS-v2 …` |
| `:221` | `> freesound does require a logged-in account to download; and XTTS/Silero are …` |
| `:247` | `\| Voice (44 lines) \| PRESENT \| …; CPML non-commercial \|` |
| `:268` | `text is longer and XTTS paces differently.` |

**I do not own that file and did not edit it.** Flagging it as the highest-priority
follow-up, because it is the only thing standing between the project and a silent
regression of the correction. The ledger now says so in its own header, so a reader who
regenerates will at least be warned.

The deeper issue is that the generator derives the licence column from a **hardcoded string**
rather than from a **measured fact**. A provenance ledger that regenerates from constants
cannot detect that its subject changed underneath it. Whatever replaces the string should
read the model identity from the render log / pack metadata, so the ledger fails loudly when
the pack changes.

---

## 6. 🔊 The audibility finding — a correct licence is not a correct sound

Stated plainly because it is provenance-adjacent and it is easy to lose behind a green
licence row: **a pack can be correctly licensed, correctly generated, correctly imported and
still be unverified as audio.**

I re-derived the mechanism independently and it holds:

- `played=1` is a **return code**. `GNVoiceSubsystem.cpp:621` returns `true` on the success
  path regardless of whether any sound was made — after the PCM is queued into the procedural
  wave at `:576`, which happens either way. The source says this is deliberate, at
  `:535-539`: *"NO PAWN IS NOT A REFUSAL … the subtitle and its timing must keep running."*
- The only sound evidence is `audible=`, and it is literally `ActiveAudio ? 1 : 0`
  (`:619`). `ActiveAudio` is assigned in exactly one place — `:587`, **inside `if (Pawn)` at
  `:579`**. So **`audible=0` ⇔ no pawn existed**, and no audio component was ever created
  or played.
- **One session shows both.** In
  `Saved\Logs\NightWithGrandpa-backup-2026.09.29-15.07.51.log` (3589 lines):
  - `:3370` → `voice play id=grandpa_01 … file=grandpa_01_ru.wav audio_s=0.8700 … audible=1`
  - `:3554` → `voice play id=grandpa_01 … file=grandpa_01_ru.wav audio_s=0.8700 … audible=0`
  - **Same id, same file, same measured duration, same session** — 15:04:22 and 15:07:14.
  - Whole-log count: exactly **one** `audible=1` and exactly **one** `audible=0`.
- An importer that scores "did a `voice play` line appear" therefore scores an **all-silent
  run as a pass**. That importer has since been fixed by another lane; the scoreboard it
  produced is still sitting in the logs, which is why this belongs in a provenance document.

**Net: exactly 1 of 44 lines has ever been observed `audible=1`, and no human has listened
to any of them.** The pack is **provenance-clear and audibility-unproven.**

Incidental corroboration, free from the same log line: `audio_s=0.8700` for
`grandpa_01_ru.wav` matches the **procedural** clip's measured 0.870 s, not the VoxCPM2
render's 1.154 s. The engine was demonstrably playing the new pack.

Full treatment, and the fix, in `Research/voice_audibility_2026-09-30.md` (owned by the
voice-audibility lane) and `Research/voice_playback_audit_2026-09-30.md`. My independent
derivation agrees with both on every line number.

---

## 7. ⚑ Every OTHER file still carrying the wrong label — for the owning lanes

**I did not edit any of these.** Grouped by how much it matters.

### 7.1 Live code and config — loaded at runtime, not documentation

| File:line | Text |
|---|---|
| `Config\DefaultEngine.ini:632` | `;  - The 44 XTTS lines are ALREADY LOSSLESS on disk.` |
| `Source\GrandpaNight\GNAudioDirector.h:79` | `// The 44 XTTS lines are owned by UGNVoiceSubsystem and must never enter the` |
| `Source\GrandpaNight\GNAudioDirector.h:191` | `* hard structural guarantee is exactly what kept the 44 XTTS lines out of the` |
| `Source\GrandpaNight\GNAudioDirector.h:868` | `* lane at all - so the 44 XTTS lines are unreachable from this subsystem by` |

### 7.2 The generator (§5)

`.tools\audio\build_audio_sources.py:95, 97-100, 215, 221, 247, 268`.

### 7.3 Research and derived docs still asserting XTTS as current

| File:line | Text |
|---|---|
| `Research\ARCHITECTURE.md:34` | `… streams 44 XTTS WAVs off disk as procedural PCM …` |
| `Research\ARCHITECTURE.md:477` | `44 x *.wav  48 kHz / 16-bit / mono PCM  (XTTS-v2 output)` |
| `Research\audio_execution_plan.md:30` | `Voice WAVs exist on disk in XTTS format …` |
| `Research\audio_execution_plan.md:160` | `**Voice (44 XTTS lines) - Pro-Q 3 → Pro-DS → Pro-MB → Pro-R → Pro-L 2**` |
| `Research\audio_execution_plan.md:161` | `-2 dB @ 300 Hz, Q 1.2 (XTTS mud); … optional LPF 16 kHz (XTTS hiss).` |
| `Research\audio_execution_plan.md:162` | `range ~5.5-9 kHz … "only sibilants" - XTTS output is sibilant-heavy …` |
| `Research\audio_execution_plan.md:270` | `on-disk XTTS WAV header confirmation.` |
| `Research\ASSET_LICENSING_DECISION.md:333` | `The 4 Sangam tracks and the 44 XTTS-v2 voice lines are out of my scope …` |
| `Research\ASSET_LICENSING_DECISION.md:394` | `\| XTTS-v2 x44 - CPML non-commercial \| …` |
| `Research\FOR_RESEARCHER.md:178` | `the 44 XTTS-v2 lines are a re-record script, not a shippable asset set.` |
| `Research\LO_INTENT_SUMMARY.md:442` | `all 44 XTTS lines in-engine with synced subtitles and a language switch.` |
| `Research\CLAIMS_LEDGER.md:54` | row 12 — the CPML finding itself, now void as applied |
| `Research\CLAIMS_LEDGER.md:197` | `Strengthen the XTTS-v2 finding: CPML restricts **outputs** …` |
| `Research\tts_evaluation_2026-09-28.md:77` | `\| **XTTS-v2 (shipped)** \| 8.89 % \| …` — "shipped" is now false |
| `Research\tts_evaluation_2026-09-28.md:173` | `\| **XTTS-v2 (shipped)** \| 1.50 s \| …` |
| `Research\tts_evaluation_2026-09-28.md:225` | `\| **XTTS-v2 (shipped)** \| CPML 1.0.0 \| non-commercial …` |
| `Research\tts_evaluation_2026-09-28.md:275` | `The shipped subtitle timings are built on XTTS durations and will desync.` |
| `_staging\build\INGEST.md:510` | `… but the 4 Sangam tracks and the 44 XTTS-v2` |
| `_staging\build\download_log.md:341` | `licence blockers - the 4 Sangam tracks and the XTTS-v2 non-commercial voice lines` |

### 7.4 One corrective doc is now itself stale

`Research\docs_contradictions_2026-09-28.md` §F-09 (`:279-347`) is the doc that **found** the
problem and listed 21 XTTS locations. Those line numbers have moved or been fixed since, and
two of its statements are now wrong in their own direction:

- `:304-324` — the 21-row list cites `AGENTS.md:29`, `README.md:141/:719/:729/:774/:843/:1033/:1036`,
  `BUILD_REPORT.md:236/:250/:546/:719`, `docs/topic/audio-and-music.md:264/:281/:289`,
  `docs/topic/build-and-toolchain.md:211/:242`, `docs/topic/licensing-and-provenance.md:11/:35/:135`.
  **Re-derive before citing any of them** — most no longer say what the list claims.
- `:366` — `"43 files present, 1 short of the 44-line set"` is **not** the current state. All
  44 are present; the 44th is procedural.

### 7.5 Already correct — do **not** "fix" these

Verified this pass. Listed so nobody re-opens settled ground:

`AGENTS.md:31` · `README.md:56-57, 300-301, 1334-1342, 1429-1430, 1715, 1913` ·
`GDD.md:9, 131, 145` · `docs/topic/audio-and-music.md:308, 323-327, 342` ·
`docs/topic\licensing-and-provenance.md:17-24` · `docs/topic\known-false-claims.md:806-809, 834` ·
`docs/topic\build-and-toolchain.md:283-284` · `Audio\Voice\TTS_REPORT.md:4-18` (correctly
marked SUPERSEDED) · `Audio\Voice\PACK_PROVENANCE.md:13-17, 42-43` ·
`Source\GrandpaNight\GNVoiceSubsystem.h:6-11` · `Source\GrandpaNight\GNVoiceSubsystem.cpp:603` ·
`_staging\build\import_voice_lines.py:127` · `_staging\build\wave3_findings_2026-09-29.md:29`

The `Audio\Voice\TTS_REPORT.md` XTTS mentions are **correct historical record** — that report
documents how the baseline was produced and is explicitly marked as not describing what ships.
Same for the `_ab_data\*.json` measurement files, the `_xtts_log.json`, and the
`.tts\Lib\site-packages\TTS\**` tree (that is the Coqui library itself, legitimately named).

### 7.6 Two open questions this lane's evidence closes

| File:line | Was | Now |
|---|---|---|
| `docs\topic\licensing-and-provenance.md:47` | `**❌ UNVERIFIED - the coqui/XTTS-v2 CPML verdict does not apply** (wrong model); the real VoxCPM2 licence is unread.` | **Apache-2.0, read from the model's own card.** ⚠ residual of §4.3 remains. |
| `docs\topic\audio-and-music.md:358` | `3. ❌ Re-verify the voice licence against the real model (VoxCPM2), not coqui/XTTS-v2.` | **Done** — this file is the receipt. |

Also for the licensing lane: `docs\topic\licensing-and-provenance.md:17-24` says the row's
status "now rests on nothing established". It rests on something now: Apache-2.0 for the
model, with the §4.3 residual as the honest remainder.

---

## 8. ⚑ The objective text names XTTS-v2 — a human decision, flagged not normalised

**The project's own objective/spec text named XTTS-v2 as the voice model.** I did not touch
it, and I am deliberately not normalising it silently.

What I found, so the decision is informed:

- `GDD.md` is **modified in the worktree and uncommitted** (`git status` → ` M GDD.md`), and
  `GDD.md:9` and `GDD.md:131` now already read "VoxCPM2, **не** XTTS-v2" — i.e. a sibling lane
  has already restated the objective. `AGENTS.md` and `README.md` are in the same state.
- So the question is no longer "should the objective change" but "**was that restatement
  authorised, and does the objective's intent survive the model change?**"

That second half is the real question, and it is not mine. Two readings:

1. The objective was *"the 44 lines are produced by XTTS-v2"*. Then the restatement is a
   factual correction and the objective is satisfied — VoxCPM2 delivers the same artefact
   under a better licence.
2. The objective was *"use XTTS-v2"*, i.e. a **tooling choice with reasons** (local
   generation, RU+EN, cloning from fixed references). Then swapping the model changed a
   decision that was made deliberately, and the reasons should be re-examined rather than
   assumed transferred. `Research\tts_evaluation_2026-09-28.md:254` records that the
   evaluation *did* weigh staying on XTTS and preferred VoxCPM2 — so there is a record — but
   it is a research record, not an owner decision.

**Recommendation for LO:** confirm the objective reads as a *deliverable* (44 RU/EN cloned
voice lines, locally generated, free of purchase) rather than a *toolchain*, and the
correction is complete. If any part of the intent was XTTS-specific, say which, and it
becomes a real open question rather than a documentation nit.

---

## 9. Method and limits

**What I ran:** SHA256 over 141 WAVs in 7 packs; a RIFF chunk walk for rate/channels/bits
and PCM length; PowerShell `Get-FileHash`; HF and GitHub API reads; raw file fetches of the
model card, the `LICENSE` and `models.yml`. No editor, no `UnrealEditor-Cmd`, no build, no
audio playback, no WAV modified.

**Counting discipline, per the project's standing rule:** `rg` is not installed; all searches
were per-line over `[System.IO.File]::ReadAllLines`, never `Select-String -AllMatches`
`.Matches.Count`. The repo-wide sweep enumerated 86306 candidate files, narrowed by
extension and directory to 75874, and every one was read line-by-line. No "no matches" is
reported from a run that timed out — the two runs that did fail (a PowerShell `H`/`Get-History`
alias collision and a WAV parser overrun) were fixed and re-run, not reported as zero.

**Left UNVERIFIED, deliberately:**

- **Whether a cloned voice identity inherits the reference clip's CC BY-NC-SA terms.** Not a
  question this pass can answer by evidence. §4.3.
- **Whether ShareAlike binds** on `snakers4/silero-models`. The source contradicts itself;
  I recorded the contradiction instead of picking a side.
- **The audibility of 43 of 44 lines.** §6. No human has listened.
- **`antag.png`** is still an unattributed photograph of an identifiable person. The
  VoxCPM2 card's impersonation clause is not engaged by a synthetic antagonist voice, so this
  lane does not touch it — but it is the project's remaining identity-provenance gap and it
  belongs to whoever holds `licensing-and-provenance.md`.
