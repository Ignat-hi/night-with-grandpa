# Footsteps generation lane — receipt

**Date:** 2026-12-07
**Lane:** audio-footsteps (roadmap P2 Audio: "footstep matrix 18 of 75 (5 surfaces × 5 states)")
**Brief:** inventory the footstep matrix, find the synthesis recipe, generate the missing variants
with the same recipe, or STOP with evidence rather than generate approximation audio.
**Outputs:** this receipt + `_staging/audio_footsteps/footstep_inventory.py` (the measurement tool),
`_staging/audio_footsteps/inventory.json`, `_staging/audio_footsteps/repro.json`.
**Generated audio: 0 files.** The reason is §6, and it is the brief's own stop rule, not a skipped step.

---

## 1. Verdict in one paragraph

The project's footstep audio is a headless Python/numpy synthesis pipeline, and it is **exactly
reproducible** — all **18** imported `Footstep_*` WAVs regenerate **byte-identically** (sha256, §5.2).
The matrix is not 18-of-75 in any cell sense: **4 of the 5 planned surface rows have a 6-variant set
(24 WAVs on disk, 18 imported), 0 of the 25 surface×state cells has a state-specific set, and the
5th surface (`WoodPlank`) has no recipe, no physical material and no code slot anywhere in the
repository.** The 6 `Footstep_StandingWater` files exist on disk and in the shipped mastered tree
but are **not importable as-is and, more importantly, are not reproducible**: the current
`.tools/audio/sfx2_gen.py` no longer produces its own 2026-09-28 delivery for that one function
(§5.3). Because every genuinely missing cell would require inventing a recipe (wood) or inventing
a gain table that the plan references but does not contain (states), **no audio was generated**.

---

## 2. Inventory — measured, not quoted

Tool: `_staging/audio_footsteps/footstep_inventory.py` (stdlib `wave` + `numpy`; true peak via the
project's own `gen_audio.true_peak_dbtp`, 16× oversampled). Raw output: `inventory.json`.

### 2.1 Delivered 16-bit WAVs

| Tree | Footstep WAVs | Format |
|---|---|---|
| `Audio/Generated/` | **18** (`WetConcrete` 6, `Gravel` 6, `MetalGrate` 6) | 48 000 Hz / 16-bit / **mono**, 0 clipped |
| `Audio/Generated/SFX_Batch2/` | **6** (`StandingWater` 1–6) | 48 000 Hz / 16-bit / **mono**, 0 clipped |
| **Total delivered** | **24** | |

All 24 measured: sample rate 48 000, 1 channel, 16-bit, **0 clipped samples** (§7 table).
Durations: 0.300–0.347 s (the 18), 0.640–0.764 s (the 6). True peaks: −6.64…−11.00 dBTP — every
file already under the brief's −4 dBTP ceiling and under `MANIFEST.md` §4's own per-file
≤ −1 dBTP policy.

Mastered trees hold the same 24 filenames, sample-different (mastering pass) and format-different
per tree:

| Tree | Format measured | Role |
|---|---|---|
| `Audio/Mastered_dcfix/Generated/` | 48 k / 16-bit / mono | **shipped tree** (AGENTS.md §4) |
| `Audio/Mastered/Generated/` | 48 k / 16-bit / mono | earlier master |
| `Audio/Mastered_714/Generated/` | 48 k / **24-bit** / mono | 24-bit master lane |

### 2.2 Imported assets (`Content/Audio/SFX`)

- **49** `.uasset` total = 49 SFX; of these **18** are `Footstep_*` and **0** are `StandingWater`
  (`ls Content/Audio/SFX | grep -c '^Footstep_'` → 18; `grep -c StandingWater` → 0).
- The `.uasset` files are compressed (10 303 B for a 29 736 B WAV), so **which tree they were
  imported from is UNVERIFIED**; both candidate trees are 16-bit mono 48 k, so the import contract
  is unambiguous even though the source tree is not.

### 2.3 Play map and every table that names footsteps

| Where | Count | Citation |
|---|---|---|
| `UGNAudioDirector::GClipTable` footstep rows | **18** | `Source/GrandpaNight/GNAudioDirector.cpp:302-311` |
| `SurfaceToPrefix` — surfaces with a WAV set | **3** (`WetConcrete`, `Gravel`, `MetalGrate`) | `GNAudioDirector.cpp:379-387` |
| `BuildFootstepTable` — `FootstepVariants.SetNum(3)` | **3 surfaces** | `GNAudioDirector.cpp:966-990` (SetNum at `:971`) |
| `EGNSurface` enum | **3** values | `GNAudioDirector.h:241-248` |
| `SurfaceTypeToFootstepSurface` | SurfaceType1/2/3 → 3 surfaces, default → WetConcrete | `GNAudioDirector.cpp:1484-1514` |
| `_staging/build/setup_metasound.py` `CLIPS` footstep rows | **18** | `setup_metasound.py:243-260` |
| `_staging/build/setup_metasound.py` `SURFACE_TRIM_DB` | **3** entries | `setup_metasound.py:305` |
| `_staging/audio/fold/gen_folddown.py` footstep rows | **18** | `gen_folddown.py:406-423` |
| `_staging/build/build_metasound_chooser.py` | **1** chooser `MS_GN_Footstep`, prefix `Footstep_WetConcrete`, expect 6; plus `MS_GN_EndoStep` (4) | `build_metasound_chooser.py:483-516` |

The runtime's "state" model is **not a file axis**. `FGNStepContext`
(`GNAudioDirector.h:383-423`) carries `bCrouched`, `bSprinting`, `bInPuddle` + `PuddleStrength`,
and `PlaySurfaceStep` turns them into playback trims: `CrouchGainDb −5.0`
(`GNAudioDirector.h:980`) with pitch ×0.94, `SprintGainDb +2.0` (`:984`) with pitch ×1.06,
`PuddleGainDb +3.5` (`:988`) with `PuddlePitchScale 1.35` (`:996`) applied on the
**WetConcrete set as a documented substitution** (`GNAudioDirector.cpp:1119-1162`). There is no
per-state file set, and the puddle block's own comment (`:1134-1150`) says why: the StandingWater
set was never imported or bound.

### 2.4 `AUDIO_SOURCES.md` is stale on this point

`AUDIO_SOURCES.md:294` still says **"Footsteps (25 groups) | ABSENT | no file anywhere"**. That
section is a generated "categories with no source asset" table (`AUDIO_SOURCES.md:500-502` says it
is generated from `audio_audit.json`), and it predates the generated batches. It is a doc defect,
not a fact; this lane does not own the file and did not edit it.

---

## 3. The 5×5 matrix (before)

Plan definition: `Research/audio_execution_plan.md:134` — "5 surfaces × 5 states = 25 groups,
≥3 variants each → 75 files minimum", naming `fs_<surface>_<state>_<NN>.wav`
(`audio_execution_plan.md:193`). Surfaces corrected for this setting in
`.tools/audio/SFX_SOURCING_PLAN.md:53-54` to `gravel, concrete_wet, puddle_water, wood_plank,
metal_rust`; states `wander, stalk, charge, attack, retreat`.

The matrix below shows what actually exists. `S` = a **state-agnostic** 6-variant set exists for
that surface (no file carries any state label). `—` = nothing.

| surface \ state | wander | stalk | charge | attack | retreat |
|---|---|---|---|---|---|
| **Gravel** | S | S | S | S | S |
| **WetConcrete** (concrete_wet) | S | S | S | S | S |
| **StandingWater** (puddle_water) | S* | S* | S* | S* | S* |
| **WoodPlank** | — | — | — | — | — |
| **MetalGrate** (metal_rust / catwalk stand-in) | S | S | S | S | S |

`*` StandingWater exists on disk and in the shipped mastered tree but is **not imported** and
**not reproducible from the current generator** (§5.3).

Second reading — cells with a **state-specific** file (`fs_<surface>_<state>_<NN>.wav` or any
equivalent): **0 of 25**. Not one file on disk carries a state in its name, its metadata or its
recipe.

---

## 4. Re-derivation of "18 of 75"

`docs/ROADMAP.md:253` and `MANIFEST.md:211` both say "18 of 75 (5 surfaces × 5 states)".
The arithmetic is a **file count against a plan-minimum denominator**, and it is right only in
that one sense:

| Reading | Count | Basis |
|---|---|---|
| Files **imported** toward 75 | **18 / 75** | 18 `Footstep_*` `.uasset`, 3 surfaces × 6 |
| Files **on disk** toward 75 | **24 / 75** | + 6 `Footstep_StandingWater` WAVs (`Audio/Generated/SFX_Batch2`) |
| Surface rows with ≥3 variants | **4 / 5** | Gravel, WetConcrete, MetalGrate, StandingWater; WoodPlank absent |
| Surface×state cells with a state-specific set | **0 / 25** | no state axis exists at file level |
| States implemented at playback | **0 / 5** (threat states) | the runtime has gait trims, not threat-state footstep trims |

Two corrections to the claim:

1. **18 understates the disk.** 24 footstep WAVs exist; 6 of them (StandingWater) were mastered into
   `Mastered_dcfix` but never imported into `Content` (0 `.uasset`) and never added to the play map
   (`GNAudioDirector.cpp:302-311` has no `StandingWater` row).
2. **The 75-file denominator is contradicted by the same plan.** `audio_execution_plan.md:65`
   defines `MS_Footstep` with `InSurface` Int 0–4 and `InThreatState` Int 0–4, and §1.2 of
   `SFX_SOURCING_PLAN.md:59` says the states are "the *same physical recording* re-levelled/
   re-pitched", i.e. **states are a playback transform, not 25 recording groups**. Under the
   plan's own MetaSound contract the file deliverable is 5 surface sets (≥3 variants each =
   **15 files minimum**), not 75. The project has 4 of those 5 sets at 6 variants each.

So: **18 of 75 is a valid imported-file count; it is not a coverage measure. The honest coverage
statement is "4 of 5 surface sets exist (24 WAVs, 18 imported), 0 of 25 state cells exist."**

---

## 5. The synthesis recipe and its reproducibility

### 5.1 Where the recipe is — headless Python/numpy, no editor, no REAPER

| Surface | Function | File |
|---|---|---|
| WetConcrete | `fs_wetconcrete(i, seed)` | `_staging/audio/gen_audio.py:563` |
| Gravel | `fs_gravel(i, seed)` | `_staging/audio/gen_audio.py:593` |
| MetalGrate | `fs_metalgrate(i, seed)` | `_staging/audio/gen_audio.py:616` |
| StandingWater | `footstep_standing_water(i, seed=None)` | `.tools/audio/sfx2_gen.py:1230` (imports `gen_audio` for DSP) |

Delivery path for the 18: `save_wav()` (`gen_audio.py:1461-1483`) →
`normalize_peak(target)` → clip → round to int16 → mono 48 kHz `wave` file. Seeds are explicit
(`gen_audio.py:1518`: `rng(1000).integers(2000*(surface_index+1) + v*97 + 11)`).
Delivery path for the 6: `sfx2_gen.save()` (`sfx2_gen.py:363-409`) → `normalize_peak(−9.0)` →
`fade_edges(0.3 ms)` → `tp_ceiling_trim(−5 dBTP)` → deterministic TPDF dither
(`sfx2_gen.py:247-253`, seeded from `crc32(name + "#0")`) → custom RIFF 16-bit mono.
**No editor, no REAPER, no plugin is involved.** The pipeline is `python` + `numpy`.

### 5.2 Reproduction result: the 18 are byte-identical

`python E:\GNight\_staging\audio_footsteps\footstep_inventory.py` → `repro.json`.

```
byte-identical: 18 of 24
```

All 18 `Footstep_WetConcrete/Gravel/MetalGrate_01..06` regenerate to the **exact bytes on disk**
(sha256 equal, full file including header). This is an exact-recipe proof, not a similarity check:
the file is rebuilt into an in-memory buffer and compared byte-for-byte, header included.

### 5.3 The 6 StandingWater files are NOT reproducible from the current generator

All six FAIL byte-identity while matching on duration and seed:

- Same frame counts (e.g. 30 715 frames for `_01`, both disk and reproduction) — so the seed and the
  first RNG draw (`r.uniform(0.52, 0.78)`) are right.
- Segment analysis: some segments correlate at **1.000** with the reproduction (identical waveform,
  only gain differs), others (the squelch region, 0.06–0.24 s) correlate at **0.44–0.76** with
  ±3–5 dB level differences, and the reproduction places squelch content at 0.28 s where the disk
  is digital silence.
- The delivered files **are** the 2026-09-28 batch: `sfx2_results.json` records
  `dur/bytes/peak/rms/dbtp/clips` that match the disk WAVs exactly (`sfx2_results.json`,
  `Footstep_StandingWater_01..06`), and the WAVs were committed in `0e650c1` (2026-09-28 13:58:11,
  `git show --stat 0e650c1`) and are unmodified since.
- `.tools/audio/sfx2_gen.py` is **not tracked** (`.gitignore:42` — `.tools/`), its mtime is
  **2026-12-06 21:48**, and no copy or `.pyc` of it exists anywhere in the repo
  (`find E:/GNight -name "sfx2_gen*"` → one file). So the version that produced the Sep-28 batch
  is **unrecoverable**.
- Control: the same script *does* reproduce two non-footstep batch-2 files byte-exactly
  (`Clock_Tick`, `Flashlight_Click`), and the same save/dither path is used. The divergence is
  therefore localised to `footstep_standing_water` / its helpers (`plosh`, `squelch`) — not the
  delivery step. (`Player_Breath_Idle` also fails, which matches the generator's own comment that
  the high-pass fix changed the breath shape.)

**Consequence:** any *new* StandingWater variant generated today would come from a revised recipe
that cannot be shown to match the six shipped files. That is approximation audio by the brief's
definition, so none was made.

---

## 6. Why zero files were generated (the brief's stop rule)

The brief: *"If the recipe cannot be reproduced exactly, STOP at step 2 and report that with
evidence rather than generating approximation audio."*

Every missing matrix cell fails that condition, for a different, evidenced reason:

1. **WoodPlank (5 cells, the whole missing surface row)** — no recipe exists.
   `grep -rn -i "wood" _staging/audio/gen_audio.py .tools/audio/sfx2_gen.py` returns only
   carousel/clock *timbres* (`tick_core(wood=…)`), never a footstep function. There is also no game
   surface for it: `Content/GrandpaNight/PhysicalMaterials/` holds exactly four materials
   (`PM_GN_Default`, `PM_GN_WetConcrete`, `PM_GN_Gravel`, `PM_GN_MetalGrate`), and
   `SurfaceTypeToFootstepSurface` (`GNAudioDirector.cpp:1484-1514`) has no wood slot. Generating
   wood audio would require inventing the recipe *and* a physical material *and* a C++ mapping —
   the first is forbidden by the brief, the other two are outside this lane.
2. **The 5 threat states (all 25 cells as state-specific files)** — no implemented modifier and no
   gain table. The plan's `MS_Footstep` row says "state gain table (see §3.3)"
   (`audio_execution_plan.md:65`), but **§3.3 contains no state gain table** — it is the FabFilter
   chain (`audio_execution_plan.md:165-186`), and a grep of the whole plan for
   `Wander|Stalk|Retreat` returns only line 65. The only documented state data is the pitch spread
   in that same line (Wander ±10 %, Stalk −2 % ±4 %, Charge ±3 %, Attack ±2 %, Retreat ±6 %).
   A state set built from pitch alone, with an invented or zero gain, would make "Charge" no louder
   than "Wander" — wrong by the plan's own definition ("re-levelled/re-pitched **and gain-shaped**",
   `SFX_SOURCING_PLAN.md:59`). And the runtime does not consume a state axis for footsteps at all
   (§2.3), so the files would have no player.
3. **StandingWater (5 cells)** — recipe not reproducible (§5.3), and the existing six are not even
   imported (§2.2).
4. **The three reproducible surfaces (WetConcrete, Gravel, MetalGrate)** — nothing is missing.
   Each already has 6 variants, all imported, all in the play map; extra variants would be
   "extras", which the brief forbids.

**Generated file count: 0.** The alternative — 75 files, 51 of them invented — would have passed a
file count and failed the project's own truth rule.

---

## 7. Validation table — the 24 existing files (what the import lane is actually importing)

Measured by `footstep_inventory.py`; true peak = 16× oversampled (`gen_audio.true_peak_dbtp`);
"seam" = |first sample − last sample| in LSB (all files fade to silence at both edges by design).

| File | Dur (s) | SR | Ch | Bits | Peak dBFS | True peak dBTP | Clipped | Seam LSB | Bytes |
|---|---|---|---|---|---|---|---|---|---|
| Footstep_WetConcrete_01 | 0.309 | 48000 | 1 | 16 | −9.50 | −9.45 | 0 | 0 | 29736 |
| Footstep_WetConcrete_02 | 0.317 | 48000 | 1 | 16 | −9.50 | −9.45 | 0 | 0 | 30432 |
| Footstep_WetConcrete_03 | 0.327 | 48000 | 1 | 16 | −9.50 | −8.68 | 0 | 0 | 31404 |
| Footstep_WetConcrete_04 | 0.324 | 48000 | 1 | 16 | −9.50 | −9.42 | 0 | 0 | 31132 |
| Footstep_WetConcrete_05 | 0.300 | 48000 | 1 | 16 | −9.50 | −9.50 | 0 | 0 | 28882 |
| Footstep_WetConcrete_06 | 0.325 | 48000 | 1 | 16 | −9.50 | −9.47 | 0 | 0 | 31280 |
| Footstep_Gravel_01 | 0.302 | 48000 | 1 | 16 | −11.00 | −10.46 | 0 | 0 | 29046 |
| Footstep_Gravel_02 | 0.303 | 48000 | 1 | 16 | −11.00 | −10.23 | 0 | 0 | 29180 |
| Footstep_Gravel_03 | 0.310 | 48000 | 1 | 16 | −11.00 | −11.00 | 0 | 0 | 29784 |
| Footstep_Gravel_04 | 0.318 | 48000 | 1 | 16 | −11.00 | −10.64 | 0 | 0 | 30560 |
| Footstep_Gravel_05 | 0.335 | 48000 | 1 | 16 | −11.00 | −10.79 | 0 | 0 | 32212 |
| Footstep_Gravel_06 | 0.307 | 48000 | 1 | 16 | −11.00 | −10.76 | 0 | 0 | 29518 |
| Footstep_MetalGrate_01 | 0.317 | 48000 | 1 | 16 | −7.50 | −6.82 | 0 | 0 | 30450 |
| Footstep_MetalGrate_02 | 0.343 | 48000 | 1 | 16 | −7.50 | −7.29 | 0 | 0 | 32956 |
| Footstep_MetalGrate_03 | 0.347 | 48000 | 1 | 16 | −7.50 | −6.64 | 0 | 0 | 33348 |
| Footstep_MetalGrate_04 | 0.328 | 48000 | 1 | 16 | −7.50 | −7.43 | 0 | 0 | 31556 |
| Footstep_MetalGrate_05 | 0.333 | 48000 | 1 | 16 | −7.50 | −7.38 | 0 | 0 | 32012 |
| Footstep_MetalGrate_06 | 0.334 | 48000 | 1 | 16 | −7.50 | −7.50 | 0 | 0 | 32150 |
| Footstep_StandingWater_01 | 0.640 | 48000 | 1 | 16 | −9.00 | −8.70 | 0 | 0 | 61474 |
| Footstep_StandingWater_02 | 0.669 | 48000 | 1 | 16 | −9.00 | −8.43 | 0 | 1 | 64226 |
| Footstep_StandingWater_03 | 0.764 | 48000 | 1 | 16 | −9.00 | −9.00 | 0 | 0 | 73396 |
| Footstep_StandingWater_04 | 0.744 | 48000 | 1 | 16 | −9.00 | −8.79 | 0 | 0 | 71464 |
| Footstep_StandingWater_05 | 0.666 | 48000 | 1 | 16 | −9.00 | −8.89 | 0 | 0 | 63988 |
| Footstep_StandingWater_06 | 0.705 | 48000 | 1 | 16 | −9.00 | −8.91 | 0 | 1 | 67716 |

Contract check (48 000 Hz / mono / 16-bit / 0 clipped): **violations 0 of 24.**
Every true peak is ≤ −6.64 dBTP, i.e. under the brief's −4 dBTP ceiling with ≥2.64 dB of margin.
The two `StandingWater` seam readings of 1 LSB are a first-vs-last sample difference of one
quantisation step on files that fade to silence — not a click; all other seams are exactly 0.

Cross-check: these measurements reproduce the numbers already published in
`Audio/Generated/MANIFEST.md` §2 and `Research/sfx_batch2_2026-09-28.md:290` exactly (peak, true
peak, duration, bytes), which is why the inventory is trustworthy.

---

## 8. What remains for the import step

### 8.1 The one unblocked item: import the six StandingWater files

The six WAVs exist and are mastered (`Audio/Mastered_dcfix/Generated/SFX_Batch2/Footstep_StandingWater_01..06.wav`,
16-bit mono 48 k). Importing them is **not sufficient to make them playable**, because the game
side has no slot for a 4th surface:

1. Editor lane: import `Content/Audio/SFX/Footstep_StandingWater_01..06` (same import settings as
   the existing 18) and fill the corresponding `MS_GN_Footstep`-style chooser if the MetaSound
   branch is revived.
2. C++ lane (needs owner sign-off, `Source/` is not this lane's):
   `EGNSurface::StandingWater` (`GNAudioDirector.h:241-248`), `SurfaceToPrefix`
   (`GNAudioDirector.cpp:379-387`), `BuildFootstepTable`'s `SetNum(3)` → 4 (`:971`) and the prefix
   table, `SurfaceTypeToFootstepSurface` (`:1484-1514`), and `FGNStepContext`'s
   `bInPuddle` substitution path (`:1134-1162`) which currently routes puddles to WetConcrete and
   logs the gap on every step.
3. Content lane: a `PM_GN_StandingWater` physical material with its own `SurfaceType` ordinal, and
   the level meshes pointed at it. Only then does the puddle mechanic become audible.

**Name collisions to avoid:** the asset IDs `Footstep_WetConcrete_01..06`,
`Footstep_Gravel_01..06`, `Footstep_MetalGrate_01..06` already exist and are looked up by exact
stem (`GNAudioDirector.cpp:302-311`, file path built at `:1064-1066`). `Footstep_StandingWater_01..06`
are **currently free in `Content/`** (0 hits). The `Endo_Step_Metal_01..04` IDs and the four
`MS_GN_*` MetaSound assets are separate families — do not reuse their names.

### 8.2 WoodPlank

Blocked on a decision that is not an audio-lane decision: it needs (a) a recipe — an owner/
design call on what the wood footstep should be, since none exists in the pipeline or any receipt,
(b) a physical material and a `SurfaceType` ordinal, (c) a C++ mapping slot. Until then, any wood
files would be dead assets; that is why this lane did not invent them.

### 8.3 The state axis

Blocked on a written gain table. `MS_Footstep`'s state pitch values are documented
(`audio_execution_plan.md:65`); its "state gain table (see §3.3)" is a dangling reference. The
four MetaSound assets currently have **0** contract parameters bound and **0** C++ references
(AGENTS.md §4 "MetaSounds" row), so even a perfect wave set would not be reached by the game.
The runtime path that *is* wired (director WAV playback) applies gait trims, not threat states.

### 8.4 A note on the threat's own footsteps

`Endo_Step_Metal_01..04` (the antagonist's 4 variants) are in the clip table
(`GNAudioDirector.cpp:326-327`) but **nothing in gameplay plays them**: `PlayEndoOneShot`'s only
non-test caller is the console command `gn.audio.endo <clipid>` (`GNAudioDirector.cpp:3359`). That
is an integration gap, not a generation gap, and it is outside this lane; it is recorded here
because it is the reason a "threat state" footstep set currently has no consumer.

---

## 9. Commands used

```
python E:\GNight\_staging\audio_footsteps\footstep_inventory.py
git show --stat 0e650c1                      # the batch-2 commit (StandingWater WAVs)
grep -rn -i "wood" _staging/audio/gen_audio.py .tools/audio/sfx2_gen.py
grep -n "Wander|Stalk|Retreat" Research/audio_execution_plan.md      # only line 65
ls Content/Audio/SFX | grep -c '^Footstep_'                          # 18
ls Content/Audio/SFX | grep -c 'StandingWater'                       # 0
find E:/GNight -name "sfx2_gen*"                                     # one file
```

## 10. Residual / UNVERIFIED

- **Which tree the 18 `.uasset` files were imported from** (`Audio/Generated` vs
  `Mastered_dcfix`) is UNVERIFIED — the imported assets are compressed (10 303 B vs 29 736 B), so
  a raw-PCM search cannot settle it. Both trees are 16-bit mono 48 k; the numbers in
  `setup_metasound.py:243-260` match `MANIFEST.md`'s measurements of `Audio/Generated`, which is
  the best available evidence that `Audio/Generated` was the import source.
- **The exact 2026-09-28 version of `sfx2_gen.py` is unrecoverable** (`.tools/` is gitignored, no
  `.pyc`, no copy). Statements about the StandingWater recipe are therefore about the *current*
  file: it does not reproduce the delivered six. Whether the difference is a helper (`plosh`,
  `squelch`) or the function body cannot be attributed further without the old file.
- **`AUDIO_SOURCES.md:294` is stale** ("Footsteps … ABSENT"). Reported, not edited (not this
  lane's file).
- No listening test was performed. Everything above is measurement; "sounds right" is still
  unproven for all 24 files, exactly as `MANIFEST.md` §7 says.
