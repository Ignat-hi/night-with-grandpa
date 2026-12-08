# AUDIO_SOURCES.md — rain replacement integration record

**Date:** 2026-12-07 · **Lane:** audio-sources-rain (integration of the completed
replacement research) · **HEAD:** `b0cb55e` · **Working tree:** dirty (other lanes active;
unrelated entries were already modified before this lane started).

**Files written by this lane (the only writes):**

1. `E:\GNight\AUDIO_SOURCES.md` — provenance registry, edited in place.
2. `E:\GNight\_staging\roadmap\audio_sources_rain_update.md` — this record.

**Not done, by instruction:** nothing under `Source/`, `Config/`, `Content/` or `Audio/`
was moved, deleted, renamed or re-rendered; no build, no editor, no git operation; no
`DefaultGame.ini` edit. No replacement is claimed to ship.

**Research input:** `_staging\roadmap\audio_replacements_receipt.md` (read in full).
**State:** the three old `Audio\Raw\` rain beds remain the files in the project. Three
licence-clean replacement candidates exist only under `_staging\audio_replacements\`,
pending owner approval of the swap + REAPER re-render + re-import.

---

## 1. What changed in AUDIO_SOURCES.md

File grew from **511** to **541** lines. `git diff --stat` = `44 insertions(+), 14 deletions(-)`.

| # | Location (post-edit lines) | Change |
|---|---|---|
| 1 | `:78-87` | "Shippable?" legend gains `REPLACEMENT SELECTED`; `NO` now names the three rain beds; `REPLACE` states no row is in that state any more |
| 2 | `:117-125` | Summary counts rewritten: 51 inventoried (unchanged — candidates are not project files) · 44 YES* · **7 NO** · **0 open REPLACE** · **3 replacements selected, pending swap** · 0 unclassified · 6 format contradictions |
| 3 | `:127-131` | Added warning that the 3 candidates are NOT shipped assets and nothing under `Audio\` moved; points at both receipts |
| 4 | `:133-139` | Paragraph under the table updated: no licence-clear path **in the project** for the music; the 3 ambience beds have selected candidates pending approval |
| 5 | `:143-149` | "HEADLINE" paragraph updated: no licence-clear music or ambience **in the project**; replacements selected 2026-12-07 but unshipped |
| 6 | `:220-229` | New note in the batch re-encode section: replacements researched and selected, none swapped in |
| 7 | `:235` | `PuddleSplash_60s.flac` row: `REPLACE` → `REPLACEMENT SELECTED` + candidate details |
| 8 | `:236` | `RainOnBlinds_16min.flac` row: same |
| 9 | `:237` | `RainStorm_Night_Poland.flac` row: same |
| 10 | `:321-322` | Categories table: rain = 2 files (not 3 — the puddle file was double-counted before) and puddle = 1 file, both non-shippable with replacements selected |

The first six cells of each inventory row (File / Path / Bytes / Real format / Content /
Provenance) are **unchanged**; only the last two cells (Shippable? / Replacement source)
changed.

### The mapping recorded

| Old row | Old file (still in `Audio\Raw\`) | Status now | Selected candidate |
|---|---|---|---|
| `:235` | `PuddleSplash_60s.flac` | **REPLACEMENT SELECTED** (not in project) | `Rain_droplets_on_surface.flac` — PDM 1.0 — 96 kHz/24-bit FLAC, 91.308 s — SHA-256 `ad446b9c…f6ab` |
| `:236` | `RainOnBlinds_16min.flac` | **REPLACEMENT SELECTED** (not in project) | `Storm_in_Quebec_2023-08-10.flac` — CC0 1.0 — 48 kHz/16-bit FLAC, 1563.842 s — SHA-256 `56999c99…742a` |
| `:237` | `RainStorm_Night_Poland.flac` | **REPLACEMENT SELECTED** (not in project) | `Tempete_Quebec_ville_2023-08-12.flac` — CC0 1.0 — 44.1 kHz/24-bit FLAC, 4190.417 s — SHA-256 `599a0e18…cd8d` |

The summary counts these three as part of **7 NO** because the files in the project are
still the old, non-shippable ones; `REPLACEMENT SELECTED` is the path out, not a ship
state. This is why the inventory count stays **51** and does not become the 54 the
research receipt's §5.1 sketched: that sketch assumed new YES rows added after the swap,
which has not happened and is not this lane's call.

---

## 2. Old → new text (verbatim fragments)

Long inventory rows are quoted as changed-cell fragments; the unchanged leading cells are
omitted for readability and are byte-identical to pre-edit.

### 2.1 Legend — pre-edit `:78-81` → post-edit `:78-87`

Old:

```
- **Shippable?** YES / NO / REPLACE.
  - **NO** — must not ship at all (the four commercial-album tracks).
  - **REPLACE** — licence is undocumented/unverifiable, so it cannot ship until
    provenance is re-established, even though the file itself may be fine.
```

New (post-edit `:78-87`): adds `REPLACEMENT SELECTED` to the key; `NO` now reads
"(the four commercial-album tracks, and the three rain beds whose provenance is
destroyed)"; `REPLACE` adds "No row is in this state any more: all three have a
replacement selected."; the new bullet reads "a licence-clear candidate has been
downloaded to `_staging\audio_replacements\`, but the swap into `Audio\Raw` and the
REAPER re-render await owner approval. The file in the project is still the old,
non-shippable one; nothing has been replaced yet."

### 2.2 Summary — pre-edit `:111-118` → post-edit `:117-125`

Old:

```
| 51 | audio source files inventoried |
| **44** | **YES\* — the 44 voice lines: VoxCPM2, Apache-2.0** (was 0 YES, then 44 NO) |
| 4 | **NO** — must not ship (the 4 commercial-album tracks) |
| 3 | **REPLACE** — provenance destroyed, must not ship until re-recorded |
| 0 | unclassified (should be 0) |
| 6 | files whose real format contradicts a documented claim |
```

New:

```
| 51 | audio source files inventoried — still the old `Audio\Raw\` rain files; the replacement candidates live in `_staging\audio_replacements\` and are not part of the project |
| **44** | **YES\* — the 44 voice lines: VoxCPM2, Apache-2.0** (was 0 YES, then 44 NO) |
| 7 | **NO** — must not ship: the 4 commercial-album tracks and the 3 untagged rain beds below (their provenance is destroyed, so they stay non-shippable until a replacement is swapped in and the bed re-rendered) |
| 0 | **open REPLACE** — every `REPLACE` row now has a replacement selected (2026-12-07) |
| 3 | **REPLACEMENT SELECTED, pending swap** — licence-clear candidates downloaded to `_staging\audio_replacements\`; swap into `Audio\Raw` + REAPER re-render await owner approval; not yet in the project, none ships today |
| 0 | unclassified (should be 0) |
| 6 | files whose real format contradicts a documented claim |
```

### 2.3 Inventory row tails

`PuddleSplash_60s.flac` (post-edit `:235`) — old tail:

```
| **REPLACE** | Self-record (see SFX_SOURCING_PLAN.md 'Puddles') or re-acquire the same freesound CC0 file and record its sound-page URL + licence in this table. Format is already correct (48k/24) so it can be re-licensed in place without a re-record. |
```

New tail:

```
| **REPLACEMENT SELECTED** (candidate downloaded to _staging/audio_replacements; swap into Audio/Raw + REAPER re-render await owner approval; not yet in the project) | `Rain_droplets_on_surface.flac` — `_staging\audio_replacements\item2_splash_detail\droplets\Rain_droplets_on_surface.flac` — Varun Venugopal, via Internet Archive (https://archive.org/details/rain-droplets-on-surface). Licence, archive metadata verbatim: `licenseurl: http://creativecommons.org/publicdomain/mark/1.0/` (CC Public Domain Mark 1.0). FLAC 96 000 Hz / 24-bit / 2 ch, 91.308 s (1:31), 38 000 620 B, SHA-256 `ad446b9c20708b6265958ec214a33e1262dcbfa560b72d120f1440756104f6ab` (recomputed 2026-12-07). Resample 96 → 48 kHz before the mix. |
```

`RainOnBlinds_16min.flac` (post-edit `:236`) — old tail:

```
| **REPLACE** | Best candidate for a free re-acquisition: a freesound CC0 rain recording resampled to 48 kHz. Self-recording rain on a real window with a real microphone is the zero-licence-risk answer and is trivially better than any 96 kHz upsample of an unknown source. |
```

New tail:

```
| **REPLACEMENT SELECTED** (candidate downloaded to _staging/audio_replacements; swap into Audio/Raw + REAPER re-render await owner approval; not yet in the project) | `Storm_in_Quebec_2023-08-10.flac` — `_staging\audio_replacements\item1_rain_on_window\quebec_storm\Storm_in_Quebec_2023-08-10.flac` — Wilfredo Rodríguez (Wilfredor), via Wikimedia Commons (https://commons.wikimedia.org/wiki/File:Storm_in_Quebec_on_August_10,_2023.flac). Licence, Commons file page verbatim: "This file is made available under the Creative Commons **CC0 1.0 Universal Public Domain Dedication**." — `extmetadata` `LicenseShortName=CC0`. FLAC 48 000 Hz / 16-bit / 2 ch, 1563.842 s (26:04), 155 729 858 B, SHA-256 `56999c9903161ba44429d4b6cb4f5ef54b6e94197e2513b37e83daf4ca01742a` (recomputed 2026-12-07). Only shortfall: 16-bit. |
```

`RainStorm_Night_Poland.flac` (post-edit `:237`) — old tail:

```
| **REPLACE** | Re-acquire as freesound CC0, or self-record. 44.1k/16 is the weakest asset of the three ambience beds (16-bit + 44.1 kHz + no provenance). |
```

New tail:

```
| **REPLACEMENT SELECTED** (candidate downloaded to _staging/audio_replacements; swap into Audio/Raw + REAPER re-render await owner approval; not yet in the project) | `Tempete_Quebec_ville_2023-08-12.flac` — `_staging\audio_replacements\item3_storm_bed\tempete_quebec\Tempete_Quebec_ville_2023-08-12.flac` — Wilfredo Rodríguez (Wilfredor), via Wikimedia Commons (https://commons.wikimedia.org/wiki/File:Tempete_Quebec_ville_12_Aug_2023.flac). Licence, Commons file page verbatim: "This file is made available under the Creative Commons **CC0 1.0 Universal Public Domain Dedication**." — `extmetadata` `LicenseShortName=CC0`. FLAC 44 100 Hz / 24-bit / 2 ch, 4190.417 s (1:09:50), 520 295 050 B, SHA-256 `599a0e18028a50b6d222de36faeeeb9ba23023e40bf87aa600cf7a8ceac2cd8d` (recomputed 2026-12-07). Resample 44.1 → 48 kHz before the mix; 70 min gives ample trim/loop room. |
```

### 2.4 Categories — pre-edit `:291-292` → post-edit `:321-322`

Old:

```
| Rain ambience | PARTIAL | 3 files, all licence-undocumented → REPLACE |
| Puddle / water | PARTIAL | 1 file, licence-undocumented → REPLACE |
```

New:

```
| Rain ambience | PARTIAL | 2 files (`RainOnBlinds_16min`, `RainStorm_Night_Poland`), both licence-undocumented → non-shippable. **2 licence-clear replacements selected 2026-12-07** (CC0 1.0) — candidates in `_staging\audio_replacements\`; swap + REAPER re-render await owner approval, not in the project. ⚠ The previous "3 files" here counted the puddle file too; the inventory separates it below. |
| Puddle / water | PARTIAL | 1 file (`PuddleSplash_60s`), licence-undocumented → non-shippable. **1 replacement selected 2026-12-07** (`Rain_droplets_on_surface.flac`, Public Domain Mark 1.0) — candidate in `_staging\audio_replacements\`; swap + REAPER re-render await owner approval, not in the project. |
```

The "3 files" correction is derived from the inventory: exactly three `REPLACE` rows exist
(`PuddleSplash`, `RainOnBlinds`, `RainStorm`), and `PuddleSplash` is the water file, so
rain ambience = 2 and puddle = 1. No other file is involved.

---

## 3. Verification commands and output

### 3.1 Nine candidates exist, byte sizes match the research receipt

Command:

```
find "E:/GNight/_staging/audio_replacements" -mindepth 2 -type f -printf '%s\t%p\n' | sort
```

Output:

```
13707471	.../item2_splash_detail/rain_pipe/1748kelmechurchtube.flac
1508202	.../item1_rain_on_window/corrugated_iron/corrugated_iron.ogg
155729858	.../item1_rain_on_window/quebec_storm/Storm_in_Quebec_2023-08-10.flac
1615978	.../item1_rain_on_window/tin_roof/Rainonatinroof.ogg
38000620	.../item2_splash_detail/droplets/Rain_droplets_on_surface.flac
42295240	.../item3_storm_bed/light_rain_distant_thunder/Light_Rain_Distant_Thunder.wav
520295050	.../item3_storm_bed/tempete_quebec/Tempete_Quebec_ville_2023-08-12.flac
8449900	.../item3_storm_bed/thunder_gentle_rain/ThunderGentleRain.ogg
91187572	.../item2_splash_detail/urban_street/Urban_Street_on_a_Rainy_Afternoon.flac
```

All nine byte counts equal the receipt's §6 "Download integrity" list, and the sum is
**872 789 891 B**, exactly the receipt header's figure.

### 3.2 SHA-256 of the three recommended files (recomputed this lane)

Command:

```
sha256sum item1_rain_on_window/quebec_storm/Storm_in_Quebec_2023-08-10.flac \
          item2_splash_detail/droplets/Rain_droplets_on_surface.flac \
          item3_storm_bed/tempete_quebec/Tempete_Quebec_ville_2023-08-12.flac
```

Output:

```
56999c9903161ba44429d4b6cb4f5ef54b6e94197e2513b37e83daf4ca01742a *.../Storm_in_Quebec_2023-08-10.flac
ad446b9c20708b6265958ec214a33e1262dcbfa560b72d120f1440756104f6ab *.../Rain_droplets_on_surface.flac
599a0e18028a50b6d222de36faeeeb9ba23023e40bf87aa600cf7a8ceac2cd8d *.../Tempete_Quebec_ville_2023-08-12.flac
```

Each matches the receipt's first-16 prefix (`56999c9903161ba4`, `ad446b9c20708b62`,
`599a0e18028a50b6`) and is recorded in full in AUDIO_SOURCES.md.

### 3.3 Table integrity after editing

```
awk -F'|' 'NR>=234 && NR<=238 {print NR": fields="NF}' AUDIO_SOURCES.md
234: fields=10
235: fields=10
236: fields=10
237: fields=10
238: fields=10
```

Header (234) and the three edited rows (235-237) all carry the same 10 fields, so no
cell delimiter was introduced or lost. Categories rows (321-322) both have 5 fields,
matching their 3-column table.

```
grep -c "| **REPLACE** |" AUDIO_SOURCES.md
0
```

No inventory row is left in the old state.

### 3.4 Diff

```
git diff --stat -- AUDIO_SOURCES.md
 AUDIO_SOURCES.md | 58 ++++++++++++++++++++++++++++++++++++++++++--------------
 1 file changed, 44 insertions(+), 14 deletions(-)
```

`wc -l AUDIO_SOURCES.md` → **541** (was 511).

---

## 4. Constraints honoured

- Only `AUDIO_SOURCES.md` (tracked) and this file (untracked staging record) were written.
- No file under `Audio/` was moved, deleted, renamed, re-rendered or re-imported.
  The six `Audio/Music/*.wav` entries already modified in `git status` before this lane
  started were **not** touched by it (no write command in this lane targets `Audio/`).
- No build, editor, git commit/push, `Source/`, `Config/`, `Content/` or
  `DefaultGame.ini` change.
- No replacement is described as shipping anywhere in the ledger; all three stay
  non-shippable until the swap + re-render + re-import happen under owner approval.

---

## 5. UNVERIFIED / residuals

1. **No human has listened to any candidate.** Character is inherited from the research
   receipt's acoustic analysis and uploader descriptions, not from an audition.
2. **Format and duration are inherited from the research receipt's local probe**
   (`audit_audio.probe_flac` etc.). This lane re-verified byte size and SHA-256 only; it
   did not re-probe the audio headers. Any mismatch between a recorded format and the
   file would need a fresh probe, not a re-read of the receipt.
3. **Licence strings are copied verbatim from the receipt**, not re-fetched from
   Wikimedia Commons / Internet Archive by this lane. The receipt records them as read
   from the file pages / `licenseurl` metadata on 2026-12-07.
4. **Public Domain Mark 1.0 is a mark, not a licence**, and its deed states the work "may
   not be free of known copyright restrictions in all jurisdictions" (receipt §2). The
   `Rain_droplets_on_surface` row therefore records the mark honestly and does not claim
   a licence grant.
5. **The replacements are not proven in the mix.** Nothing has been resampled, trimmed,
   looped, re-rendered or re-imported; the 96→48 and 44.1→48 resample notes are
   instructions, not work done. Seamlessness/loop behavior of all three is unknown.
6. **`Audio\audio_audit.json` was not regenerated.** The research receipt §5.1 suggested
   re-running `audit_audio.py` after a swap; since no swap happened, regenerating it now
   would not change anything and was not run.
7. **The category split correction (rain 3→2, puddle 1) is derived from the inventory
   rows**, not from a new disk audit of `Audio/Raw`; the inventory itself was not
   re-measured this lane (the old rows' byte counts/formats are unchanged, untouched).

---

## 6. Supplemental — footstep section correction (same lane, same date)

The footstep section of `AUDIO_SOURCES.md` was stale (`Footsteps (25 groups) | ABSENT |
no file anywhere`). It is rewritten as a dated correction citing
`_staging\roadmap\footsteps_generate_receipt.md`, and the receipt's key claims were
re-verified against disk and source before writing, not inherited.

### 6.1 Post-edit locations

| Location | Content |
|---|---|
| `:313` | Heading renamed `## Categories with NO source asset on disk` → `## Categories with no complete source asset on disk` |
| `:315-319` | Intro paragraph: whispers/stingers/wind still absent; footsteps now partly exist |
| `:321-345` | New dated correction block (24 WAVs, 18 imported, 6 StandingWater unimported/not in play map, formats, 25-group reading, no listening test) |
| `:352` | Table row `Footsteps (25 groups)` → `PARTIAL — 24 WAVs, 18 imported` with the same facts in brief |

File is now **569** lines (was 541 after the rain edits, 511 before this lane).

### 6.2 Verification performed before writing (2026-12-07, this lane)

```
find Content/Audio/SFX -maxdepth 1 -name 'Footstep_*.uasset' | wc -l          → 18
find Content/Audio/SFX -maxdepth 1 -name '*StandingWater*' | wc -l            → 0
find Audio/Generated -maxdepth 1 -name 'Footstep_*.wav' | wc -l               → 18
find Audio/Generated/SFX_Batch2 -maxdepth 1 -name 'Footstep_StandingWater_*.wav' | wc -l  → 6
```

Play map: `sed -n '298,315p' Source/GrandpaNight/GNAudioDirector.cpp` shows exactly the
18 `Footstep_{WetConcrete,Gravel,MetalGrate}_01..06` rows under the comment
`--- 18 footsteps: 3 surfaces x 6 variants (MANIFEST.md §2) ---`; no `StandingWater` row.

`grep -c "StandingWater" Source/GrandpaNight/GNAudioDirector.cpp` → **8**, and that count
is a trap: all eight are comments or log strings about the set being missing
(`:1137`, `:1138`, `:1145`, `:1160`, `:1269`, `:1404`, `:1405`, `:1489`). The accurate
statement is **"no `StandingWater` row in the play map"**, not "zero references in the
file".

WAV header + sample scan (stdlib `wave`/`array`, all 24 files):

```
files 24
format violations: 0            # every file 48000 Hz / 1 ch / 16-bit
clipped samples: 0 in every file
durations: 0.300-0.347 s (18) and 0.640-0.764 s (6)
```

Cross-check of the receipt's Peak dBFS column from the measured int16 peak LSB:
Gravel 9235 → −11.00 dBFS; MetalGrate 13818 → −7.50 dBFS; WetConcrete 10976 →
−9.50 dBFS; StandingWater 11626 → −9.00 dBFS — all four match receipt §7 exactly.

### 6.3 Constraints honoured

Only `AUDIO_SOURCES.md` and this record were written. No `Content/`, `Audio/`, `Source/`
or config change; the 6 StandingWater WAVs were **not** imported and nothing was moved.

### 6.4 UNVERIFIED (supplemental)

1. **True peaks (−6.64…−11.00 dBTP) are inherited from receipt §7** (16× oversampled via
   the project's own `gen_audio.true_peak_dbtp`). This lane measured int16 sample peaks
   only, which cross-check the receipt's sample-peak dBFS column, not the true-peak
   column.
2. **No listening test** exists for any of the 24 files (receipt §10). The correction
   says so.
3. **The 25-cell/15-file reading is inherited from the receipt's §3-§4 analysis** of
   `Research/audio_execution_plan.md:65` and `.tools/audio/SFX_SOURCING_PLAN.md:59`;
   this lane did not re-read those two documents.
4. **Stale in `Source/` (not this lane's file, not edited):** the runtime comments at
   `GNAudioDirector.cpp:1137-1145`, `:1404-1405` and `:1489` still say
   `MANIFEST.md §7` lists StandingWater as missing, and the log line at `:1160` still
   reads `reason=no-StandingWater-set`. The latter is accurate for the current binding
   state (nothing imported), but the comments will need a Source/ lane after the import.
5. **Which tree the 18 `.uasset` files were imported from** remains UNVERIFIED per the
   footstep receipt §10; the ledger row does not claim one.
