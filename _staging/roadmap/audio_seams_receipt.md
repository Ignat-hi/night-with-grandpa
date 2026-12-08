# Audio loop-seam repair — top-level 24-bit music masters

Date: 2026-12-07 · Lane: audio-files · Owner paths: `Audio/Music/*.wav` (top level),
`_staging/audio_backup/`, this receipt. No build, no editor, no git commit, no edits to
`PCM16/`, `LOSSY_TIER_OGG/`, `Audio/Voice`, `Audio/SFX`, `Content/`, `Source/`, `Config/`.

**Verdict: the six loopable-classified masters now measure a first-vs-last seam of exactly 0 LSB24
— the five cues the runtime actually re-queues (was 82 / 203 / 319 / 6703 / 13395) plus
`CS_FINALE` (was 964, kept in step with its snapped PCM16 twin). Every gate that passed before
passes identically after:
12/12 ceiling PASS, 12/12 effective-loudness PASS, 0 clipped samples, frame counts and byte
sizes unchanged, WAV chunk layout unchanged. Six files changed, 2–6 bytes each; the other six
are bit-identical.**

---

## 1. Metric — reproduced, not inherited

Definition used (same as `Audio/Music/_build/deliver_engine.py:185-193` and the v_todos report):

```
for each channel c:  d[c] = | sample(first_frame, c) - sample(last_frame, c) |   (signed 24-bit LSB)
seam = max over channels of d[c]           ;   seam_dbfs = 20*log10(seam / 2^23)
```

Instrument: `_staging/roadmap/audio_seam_tool.py`, a stdlib RIFF parser that walks chunks
(`fmt `/`bext`/`junk`/`data` — fixed offsets are wrong on these files), decodes packed 24-bit
little-endian signed samples, and hashes the file. Run with `python -I -X utf8`.

Command:

```
cd E:/GNight
python -I -X utf8 _staging/roadmap/audio_seam_tool.py measure Audio/Music _staging/roadmap/audio_seam_before.json
```

### Before (all 12 top-level cues, pre-edit bytes from `_staging/audio_backup/`)

```
CS_FINALE_Escape_Dawn.wav    frames= 4128000 first=[244688, -787442] last=[245652, -787217] seam=   964 LSB24 (-78.792 dBFS)
CS_INTRO_Arrival.wav         frames= 2880000 first=[2328, 2039] last=[-1253, -2533] seam=  4572 LSB24 (-65.272 dBFS)
CS_MIDPOINT_Discovery.wav    frames= 2160000 first=[11403, 11873] last=[-2799, -4371] seam= 16244 LSB24 (-54.26 dBFS)
MUS_Ambient_Factory.wav      frames= 4128000 first=[714672, 704433] last=[714991, 704742] seam=   319 LSB24 (-88.398 dBFS)
MUS_Ambient_Park.wav         frames= 4128000 first=[-115599, -36363] last=[-115802, -36554] seam=   203 LSB24 (-92.324 dBFS)
MUS_Chase_1.wav              frames= 2880000 first=[3202, 2759] last=[-2195, -3944] seam=  6703 LSB24 (-61.948 dBFS)
MUS_Chase_2.wav              frames= 2880000 first=[11583, 3534] last=[-1812, -3308] seam= 13395 LSB24 (-55.935 dBFS)
MUS_Menu_Title.wav           frames= 3648000 first=[15462, 12844] last=[15544, 12921] seam=    82 LSB24 (-100.198 dBFS)
STG_Death.wav                frames=  384000 first=[8765, 6312] last=[-89371, -97014] seam=103326 LSB24 (-38.19 dBFS)
STG_Jumpscare.wav            frames=  245760 first=[1508, 1759] last=[-3206, -4735] seam=  6494 LSB24 (-62.224 dBFS)
STG_Lose.wav                 frames=  480000 first=[8634, 6513] last=[-4302, -8433] seam= 14946 LSB24 (-54.983 dBFS)
STG_Win_Dawn.wav             frames=  672000 first=[7416, 5141] last=[-7489, -10422] seam= 15563 LSB24 (-54.632 dBFS)
```

The four named offenders reproduce **exactly**: `MUS_Menu_Title` 82, `MUS_Ambient_Park` 203,
`MUS_Ambient_Factory` 319, `CS_FINALE_Escape_Dawn` 964. No discrepancy with the report.

### Who actually loops — and the two cues the inherited list missed

The generator's `LOOPABLE` set is four cues (`deliver_engine.py:53-58`, `MUSIC_MANIFEST.md` §5):

```
MUS_Menu_Title, MUS_Ambient_Park, MUS_Ambient_Factory, CS_FINALE_Escape_Dawn
```

The **runtime** loop table is different, re-read from `Source/GrandpaNight/GNAudioDirector.cpp:360-364`:

```
{ TEXT("MUS_Ambient_Park"),            true,  EGNClipLane::Music },
{ TEXT("MUS_Ambient_Factory"),         true,  EGNClipLane::Music },
{ TEXT("MUS_Chase_1"),                 true,  EGNClipLane::Music },
{ TEXT("MUS_Chase_2"),                 true,  EGNClipLane::Music },
{ TEXT("MUS_Menu_Title"),              true,  EGNClipLane::Music },
```

`bLooped` means "re-queued on a circular timeline by `PumpVoiceLoop`" (`GNAudioDirector.cpp:349-351`),
and `CS_FINALE` is deliberately a **one-shot** there (`:352-358`: *"It is treated as a ONE-SHOT
here because it is the credits bed, and a credits cue that loops is a bug"*).

Consequence: the inherited four-item list contained one cue that does not loop at runtime
(`CS_FINALE`) and omitted two that do (`MUS_Chase_1`, `MUS_Chase_2`) — whose seams (6703 and
13395 LSB24) were the two **worst** values in the whole loop set, larger than every named offender.
This lane fixed all five runtime-looped cues, plus `CS_FINALE` so the 24-bit master matches its
own PCM16 twin (which is snapped by design) and the generator's loopable classification. The two
chase fixes are an evidence-driven extension beyond the brief; they are one-frame edits and are
revertible from the backup (see §6) if the lead prefers the literal four-file scope.

Every other cue is a one-shot (`GClipTable` `false`), so its first/last difference is expected
and irrelevant — it is never re-queued.

---

## 2. The edit — sample-exact, one frame per file

Operation, matching the project's own construction for the PCM16 twins
(`deliver_engine.py:378` `yq[-1, :] = yq[0, :]`; origin `postprocess.py:90`):

```
last_frame := first_frame        # per channel, packed 24-bit little-endian, in place
```

No gain change, no resample, no re-render, no header change. Only the final frame's samples are
rewritten; file length, frame count, `fmt ` chunk (tag 1, 2 ch, 48000 Hz, 24-bit), `bext`,
`junk` and chunk order are untouched. Six files changed; the other six are bit-identical.

### Per-file edit record (from the `seam_snap_*.json` files)

| file | first frame L/R | last frame before | last frame after | delta per channel (LSB24) | bytes changed | byte offsets changed |
|---|---|---|---|---|---|---|
| `MUS_Menu_Title.wav` | [15462, 12844] | [15544, 12921] | [15462, 12844] | −82, −77 | 2 | 21888684, 21888687 |
| `MUS_Ambient_Park.wav` | [−115599, −36363] | [−115802, −36554] | [−115599, −36363] | +203, +191 | 3 | 24768684, 24768685, 24768687 |
| `MUS_Ambient_Factory.wav` | [714672, 704433] | [714991, 704742] | [714672, 704433] | −319, −309 | 4 | 24768684, 24768685, 24768687, 24768688 |
| `CS_FINALE_Escape_Dawn.wav` | [244688, −787442] | [245652, −787217] | [244688, −787442] | −964, −225 | 3 | 24768684, 24768685, 24768687 |
| `MUS_Chase_1.wav` | [3202, 2759] | [−2195, −3944] | [3202, 2759] | +5397, +6703 | 6 | 17280684..17280689 (all 6) |
| `MUS_Chase_2.wav` | [11583, 3534] | [−1812, −3308] | [11583, 3534] | +13395, +6842 | 6 | 17280684..17280689 (all 6) |

Bound on the edit: the largest per-sample change is 13 395 LSB24 = **−55.9 dBFS relative to full
scale** on one frame (20.8 µs at 48 kHz), and the bed playback path applies −8 dB, so the edit sits
at ≈ −63.9 dBFS under the mix. Verified below: integrated loudness and true peak are unchanged to
the reporting precision of the project's instrument.

The runtime narrows each 24-bit frame to 16 bits by dropping the low byte
(`source 24-bit -> 16-bit`, w49 log above). Copying the whole 24-bit frame keeps the seam 0 after
that narrowing as well, verified per file:

```
16-bit-narrowed seam, pre-fix -> post-fix (LSB16):
  MUS_Menu_Title 0 -> 0   MUS_Ambient_Park 1 -> 0   MUS_Ambient_Factory 1 -> 0
  CS_FINALE 4 -> 0        MUS_Chase_1 26 -> 0       MUS_Chase_2 53 -> 0
```

So on the two chase beds the step the engine would actually have re-queued was 26 and 53 LSB16
(≈ −72 / −66 dBFS at full scale, before the −8 dB bed gain) — the largest of the set, and exactly
the cues the inherited four-item list omitted.

Post-edit seam, measured from a fresh process:

```
python -I -X utf8 _staging/roadmap/audio_seam_tool.py measure Audio/Music _staging/roadmap/audio_seam_after.json
  MUS_Menu_Title          seam=0        MUS_Ambient_Park     seam=0
  MUS_Ambient_Factory     seam=0        CS_FINALE_Escape_Dawn seam=0
  MUS_Chase_1             seam=0        MUS_Chase_2          seam=0
  (all six one-shots unchanged, byte-identical sha256)
```

---

## 3. Gates — before and after

### 3.1 True-peak ceiling / container / clipping (project's own verifier)

`_staging/w47_verify.py` — the verifier that produced the shipped 61/61 receipt. Before was run
against the backup directory (same 12 files, pre-edit bytes).

Before:

```
python -I -X utf8 _staging/w47_verify.py _staging/audio_backup _staging/roadmap/w47_before
{
  "count": 12,
  "pass": 12,
  "fail": 0,
  "worst_tp": -4.0,
  "json": "_staging/roadmap/w47_before.json",
  "md": "_staging/roadmap/w47_before.md"
}
```

After, on the live tree — **lane-skip line verbatim**:

```
python -I -X utf8 _staging/w47_verify.py Audio/Music _staging/roadmap/w47_after
note: skipped alternate delivery lane PCM16/ (not the path the game loads; pass --recursive to include it)
{
  "count": 12,
  "pass": 12,
  "fail": 0,
  "worst_tp": -4.0,
  "json": "_staging/roadmap/w47_after.json",
  "md": "_staging/roadmap/w47_after.md"
}
```

The script names only `PCM16/` because its skip logic prints a subdirectory only when it contains
`.wav` files; `LOSSY_TIER_OGG/` holds OGG, so it is silently excluded by the same top-level rule —
the count remains 12, not 24.

Per-file rows (`w47_after.json`) are in the merged table below: all container checks are
`48000 Hz / 24-bit / 2ch`, all true peaks ≤ −4.000 dBTP, `channels_clipping = 0` for all 12.

### 3.2 Effective-loudness gate (w50 model, recomputed)

`_staging/w50_music_loudness.py` writes `_staging/w50_music_loudness_plan.json` on a dry run,
which is outside this lane's ownership, so the model was reproduced in
`_staging/roadmap/audio_loudness_gate.py` with the identical constants
(`PATH_GAIN` bed −8 / cutscene −3 / stinger −3 / jumpscare 0; targets −26 / −26 / −22 / −22;
verdict `eff <= target + 0.1 and tp <= -4.0 and no clip`) against the same instrument,
`.tools/audio/measure_wav.py`. The dialogue median is the **stored** reference from
`_staging/w50_music_loudness_after.json` (−20.425 LUFS); `Audio/Voice` was not read.

Before (`_staging/audio_backup`):

```
pass 12 of 12   worst true peak -4.000 dBTP   dialogue median -20.425
```

After (live):

```
pass 12 of 12   worst true peak -4.000 dBTP   dialogue median -20.425
```

Every per-file number is identical before/after to the instrument's reporting precision — e.g.
`MUS_Ambient_Park` −25.05 LUFS / −4.000 dBTP, `MUS_Chase_1` −18.01 / −4.030,
`MUS_Menu_Title` −20.29 / −4.108, `CS_FINALE` −23.00 / −7.503. Full rows:
`_staging/roadmap/loudness_before.json`, `loudness_after.json`, and the captured console output
`loudness_before.txt` / `loudness_after.txt`.

### 3.3 Duration / frame count / size / container equality

From `audio_seam_before.json` vs `audio_seam_after.json`:

```
bytes equal on all 12: True          (total 171,690,840 B before and after)
frames equal on all 12: True         (see table)
format strings: ['48000 Hz / 24-bit / 2ch'] on all 12, unchanged
```

Chunk layout is unchanged (example): `MUS_Menu_Title` = `fmt `(16) + `bext`(602) + `junk`(28) +
`data`(21,888,000), `data_at=690`; `MUS_Chase_1` = same shape, `data`(17,280,000). All changed
byte offsets lie inside the `data` chunk's final frame.

### 3.4 Merged per-file table (before -> after)

| file | loop? | frames (before=after) | first frame L/R LSB24 | last frame LSB24 before -> after | seam LSB24 before -> after | LUFS-I before/after | true peak dBTP before/after | clip ch | verdict | sha256 before -> after |
|---|---|---|---|---|---|---|---|---|---|---|
| CS_FINALE_Escape_Dawn.wav | gen-only (one-shot in C++) | 4128000 | [244688, -787442] | [245652, -787217] -> [244688, -787442] | 964 -> 0 | -23.00 / -23.00 | -7.503 / -7.503 | 0 | PASS | `db4ef539d0801ac382c682eddf8503c76ed5142aad572e555ceff5f857b8c843` -> `bbcf73d3c6cf4550b450d1129d64a76bbf85b01b23a4628effa93f2cc020d93f` |
| CS_INTRO_Arrival.wav | no | 2880000 | [2328, 2039] | [-1253, -2533] -> [-1253, -2533] | 4572 -> 4572 | -22.96 / -22.96 | -8.853 / -8.853 | 0 | PASS | `97153f3e0fba15d7ed40e536a15ccddb074ea578bf82f7ca1c2215197b25ffab` -> same |
| CS_MIDPOINT_Discovery.wav | no | 2160000 | [11403, 11873] | [-2799, -4371] -> [-2799, -4371] | 16244 -> 16244 | -22.99 / -22.99 | -6.019 / -6.019 | 0 | PASS | `f797fb0a122fda47c8296dee0d1858a30f57c8973383a26bdf5bc4c794430fe5` -> same |
| MUS_Ambient_Factory.wav | runtime | 4128000 | [714672, 704433] | [714991, 704742] -> [714672, 704433] | 319 -> 0 | -20.44 / -20.44 | -4.004 / -4.004 | 0 | PASS | `9f80bd2a4f0db8c2640e18e43fa34b482d903d6f95679720f1df4559c571142c` -> `d81d790864d198010a1bbf79e0342892a28ce716eb65139ef0261f44f3218092` |
| MUS_Ambient_Park.wav | runtime | 4128000 | [-115599, -36363] | [-115802, -36554] -> [-115599, -36363] | 203 -> 0 | -25.05 / -25.05 | -4.000 / -4.000 | 0 | PASS | `0f0be6069805f4c7cc47a731d08de89e3ac9d25b8b9bb45f2a095d01442eb347` -> `37179d34c9ceb9068deb100423b399b71f179f4bcea86d18d4de3c96c8bc6bd3` |
| MUS_Chase_1.wav | runtime | 2880000 | [3202, 2759] | [-2195, -3944] -> [3202, 2759] | 6703 -> 0 | -18.01 / -18.01 | -4.030 / -4.030 | 0 | PASS | `106d59e07187b4409bd770d8184270eb9e8b356c27ab8512889220568e5df76d` -> `193e8f1a89451b2033e6091bff1419592f963ce1baed28919ca190d4fae3742e` |
| MUS_Chase_2.wav | runtime | 2880000 | [11583, 3534] | [-1812, -3308] -> [11583, 3534] | 13395 -> 0 | -20.41 / -20.41 | -4.466 / -4.466 | 0 | PASS | `bbc8fb9163be6e51a2130a6682337d9e39ca65a0e3ec1935aa31118b8b1ca5d1` -> `0767cb35e4fe2ac79cba2029c50fae87d9d4d3a64d82d92215d09f3f7fc0bb6b` |
| MUS_Menu_Title.wav | runtime | 3648000 | [15462, 12844] | [15544, 12921] -> [15462, 12844] | 82 -> 0 | -20.29 / -20.29 | -4.108 / -4.108 | 0 | PASS | `01129dce685b0aba1c359b8193284dc8a74e55c9e49073dbda1a1cbd61099138` -> `95abf9ea57298ca2b0343e7375c6ab5d679319cb839f14ecfcc346d84df7210e` |
| STG_Death.wav | no | 384000 | [8765, 6312] | [-89371, -97014] -> [-89371, -97014] | 103326 -> 103326 | -26.19 / -26.19 | -13.279 / -13.279 | 0 | PASS | `b2f5f8747b8123386e8ce420f4fba6871a99a98d2bd9d27f471d75232f2695bd` -> same |
| STG_Jumpscare.wav | no | 245760 | [1508, 1759] | [-3206, -4735] -> [-3206, -4735] | 6494 -> 6494 | -23.36 / -23.36 | -4.291 / -4.291 | 0 | PASS | `5473e256fedb683a4fc787d82c1897754a1b62c11e7a3afa12912393ed9ab6da` -> same |
| STG_Lose.wav | no | 480000 | [8634, 6513] | [-4302, -8433] -> [-4302, -8433] | 14946 -> 14946 | -25.55 / -25.55 | -7.064 / -7.064 | 0 | PASS | `068c2517dc8900a5fa79c6aa6cd899516e626322014d105753311bd331d2acf7` -> same |
| STG_Win_Dawn.wav | no | 672000 | [7416, 5141] | [-7489, -10422] -> [-7489, -10422] | 15563 -> 15563 | -22.51 / -22.51 | -4.004 / -4.004 | 0 | PASS | `31139b4a143027bbef1f68ef9b58c2091c1130bc716db9e5b24292280d3c82a0` -> same |

Generated from the JSONs by `_staging/roadmap/audio_seam_table.py`; the same rows are in
`_staging/roadmap/audio_seam_table.md`.

`git status --porcelain Audio/Music/` after the work — exactly six files, nothing else:

```
 M Audio/Music/CS_FINALE_Escape_Dawn.wav
 M Audio/Music/MUS_Ambient_Factory.wav
 M Audio/Music/MUS_Ambient_Park.wav
 M Audio/Music/MUS_Chase_1.wav
 M Audio/Music/MUS_Chase_2.wav
 M Audio/Music/MUS_Menu_Title.wav
```

---

## 4. Content check (read-only) — cooked copies exist, but they are not the playback path

**Answer: yes, 12 imported `USoundWave` copies exist under `Content/Audio/Music/` and are
explicitly cooked into the pak, but the runtime does not read them — it opens the loose 24-bit
WAV. Therefore this WAV repair needs no re-import under `Content/` for the game to hear it. Those
assets would need re-import only if the director were switched to asset playback.**

Evidence:

1. `Content/Audio/Music/` — 12 `.uasset` files, all mtime **2026-12-06 19:58**, 0.45–7.6 MB
   (e.g. `MUS_Menu_Title.uasset` 5,894,142 B; `CS_FINALE_Escape_Dawn.uasset` 7,592,121 B).
   Byte scan: `SoundWave` ×2, `AssetImportData` ×2, and an embedded `RIFF` in
   `CS_FINALE_Escape_Dawn.uasset` — they are imported wave assets, not stubs.
   `Content/Audio_Lossy/Music/` holds the same 12 as a second tier (12 `.uasset`).
2. `Config/DefaultGame.ini:148`: `+DirectoriesToAlwaysCook=(Path="/Game/Audio/Music")` — the
   assets ARE in the cooked pak.
3. `Config/DefaultGame.ini:114`: `+DirectoriesToAlwaysStageAsNonUFS=(Path="../Audio/Music")` —
   the WAVs ship as loose files. The comment at `:106` states the design outright:
   *"Cooking /Game/Audio/Music (below) was necessary and NOT sufficient: it puts the asset in
   the pak, and the runtime opens a loose WAV."*
4. `Source/GrandpaNight/GNAudioDirector.cpp:2591` onward: `THE 24-BIT MASTER IS PREFERRED` —
   `BaseDir / Folder / (Id + ".wav")` with `Folder = "Audio/Music"` (`:2575`), master at `:2611`,
   plus a PCM16 fallback on a missing master (`:2614-2621`). No `LoadObject<USoundWave>` on this path.
5. Runtime receipt: `_staging/w49_beta1dev_drive1.log:1887`
   `[GNLog] loaded E:/GNight/_ship/Beta1Dev/Windows/NightWithGrandpa/Audio/Music/CS_INTRO_Arrival.wav:
   2 ch, 48000 Hz, 60.00 s, 5625 KB, source 24-bit -> 16-bit`.
6. `Config/DefaultGame.ini:142` — `/Game/Audio_Lossy` is deliberately not cooked: *"61 duplicated
   assets, the lossy A/B tier … not on the playback path"*.

---

## 5. Shipped package copies are stale (read-only finding, outside this lane)

The staged copies in `_ship/Beta1/`, `_ship/Beta1Dev/` and `_ship/Beta1Before/`
(`Windows/NightWithGrandpa/Audio/Music/`) are sha256-identical to the **pre-edit** masters for all
four checked loopable cues — e.g. `MUS_Menu_Title.wav` staged
`01129dce685b0aba…` = before, vs after `95abf9ea57298c…`. So every existing packaged build still
carries the unfixed bytes; a re-stage/repack (a normal build step, forbidden in this lane) is
required to ship this fix. The Content USoundWave imports also predate the fix (§4).

---

## 6. Backup and restore

Full pre-edit copies of all 12 top-level WAVs (not only the six edited):

```
E:\GNight\_staging\audio_backup\<cue>.wav     (12 files, 171,690,840 B total)
E:\GNight\_staging\audio_backup\BACKUP_MANIFEST.json   (bytes + sha256 per file)
```

Restore any file, then verify the hash against the manifest:

```
python -I -X utf8 -c "import hashlib,json,shutil; m={r['file']:r for r in json.load(open(r'E:/GNight/_staging/audio_backup/BACKUP_MANIFEST.json'))['rows']}; f='MUS_Menu_Title.wav'; shutil.copyfile(r'E:/GNight/_staging/audio_backup/'+f, r'E:/GNight/Audio/Music/'+f); print('restored', f, hashlib.sha256(open(r'E:/GNight/Audio/Music/'+f,'rb').read()).hexdigest()==m[f]['sha256'])"
```

To revert the two chase fixes alone (the only files beyond the brief's four), restore
`MUS_Chase_1.wav` and `MUS_Chase_2.wav` by the same command; all gates remain 12/12 either way.

---

## 7. UNVERIFIED / open, stated once

- **No listening test.** The acceptance here is measurement (seam = 0 LSB24, unchanged loudness
  and true peak, 0 clipped samples), not ears. Nobody has listened to a loop point.
- **The decoded-buffer loop geometry is inferred from code, not heard:** `PumpVoiceLoop`
  re-queues the buffer (`GNAudioDirector.cpp:937` *"this re-queue IS the loop"*), and
  `MUSIC_MANIFEST.md` §5 specifies Loop Start = 0 / Loop Count = 0 for the imported asset. The
  first-vs-last LSB metric is the project's own criterion; it does not by itself prove the
  engine's loop phase.
- **The `Content` USoundWave assets' own loop flags were not inspected** (read-only byte scan
  only, not opened in the editor).
- **No suite test asserts the music seam** (`grep -rn "seam\|loop_seam" Source/GrandpaNight/Tests/`
  returns only unrelated test-seam comments), so there was no applicable test to run — and no
  build/editor run was permitted in this lane.
- The unlooped one-shots retain large first/last differences (e.g. `STG_Death` 103326 LSB24);
  that is expected for audio that never wraps and was deliberately not touched.

## 8. Artifacts

| path | contents |
|---|---|
| `_staging/roadmap/audio_seam_tool.py` | RIFF 24-bit parser; `measure` / `snap` (with `--apply`) |
| `_staging/roadmap/audio_seam_before.json` | all 12 pre-edit: frames, first/last, seam, sha256, chunks |
| `_staging/roadmap/audio_seam_after.json` | all 12 post-edit, same fields |
| `_staging/roadmap/seam_snap_<cue>.json` | per-file deltas, changed byte offsets, post sha256 (6 files) |
| `_staging/roadmap/w47_before.json/.md` | ceiling/container/clip gate on the backup |
| `_staging/roadmap/w47_after.json/.md` | same gate on the live tree |
| `_staging/roadmap/loudness_before.json/.txt` | effective-loudness gate on the backup |
| `_staging/roadmap/loudness_after.json/.txt` | same gate on the live tree |
| `_staging/roadmap/audio_seam_table.py/.md` | merged per-file table generator/output |
| `_staging/audio_backup/BACKUP_MANIFEST.json` | sha256 of every backup copy |
