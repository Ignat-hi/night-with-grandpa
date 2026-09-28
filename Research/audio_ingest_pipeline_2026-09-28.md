# Audio Ingest Pipeline — getting 61 clips into `Content/`

**Date:** 2026-09-28 · **Scope:** build the import path, validate it, do not run it
· **One script, one manifest, nothing in `Source/` or `Config/` touched**
· **Reads** `Research/audio_coverage_gap_2026-09-28.md` §5 and honours it.

## 0. What exists now, and what this changes

| | Before | After |
|---|---|---|
| Script | — | `_staging/build/ingest_audio.py` (this lane's file) |
| Dry run | — | **61 found · 61 would import · 0 refused · 0 warnings · 9.6 s** |
| Real import | impossible | one command, editor-gated (see §5) |
| `Content/` audio | **0 assets** | 0 assets *still* — the import has not been run, by design (§7) |
| Manifest | — | `_staging/audio/audio_clip_manifest.json` (61 rows) + a paste-ready C++ table |

`Content/` is untouched. The orchestrator runs the import in a later window; this
lane holds no editor lane and did not try to take one.

---

## 1. Design decision: a new file, not an extension of `ingest_assets.py`

`ingest_assets.py` raises `SystemExit` when `import unreal` is missing
(`ingest_assets.py:38-44`). That is correct for it and fatal for this task: the
*validation* is precisely the half that must run **without** an editor, because
the editor is one shared resource and the project's own rule is one editor lane
per wave. A dry run that needs the editor is not a dry run.

It also separates blast radius. `ingest_assets.py` owns `/Game/Art`. This owns
`/Game/Audio` and `/Game/Audio_Lossy`. Editing an unrelated 1234-line script to
add a second content root and a second WAV parser is how one agent breaks
another agent's ingest.

**What was reused instead:** the fail-loud plumbing pattern (`probe`/`require`/
`enum_member`/`set_prop` in `ingest_assets.py:102-162`) and the house
verified-call-with-source-line comment style. `_staging/audio/measure_audio.py`'s
self-tested true peak is *imported*, not re-derived — see §4.

---

## 2. The two content roots, and the one convention that makes the tier work

`UGNGameUserSettings::ResolveAudioTierWave` swaps the tier root and keeps the
tail (`GNGameUserSettings.cpp:2369-2375`, `RightChop` at `:2375`). So:

```
/Game/Audio/SFX/Foo          <->  /Game/Audio_Lossy/SFX/Foo
/Game/Audio/Music/Foo        <->  /Game/Audio_Lossy/Music/Foo
```

`IsPathUnderAudioRoot` (`GNGameUserSettings.cpp:2061-2076`) is separator-aware
precisely because `"/Game/Audio"` is a plain prefix of `"/Game/Audio_Lossy"` — the
two roots must stay disjoint and this script never writes an asset that is not
wholly under one of them. `IsLossyAudioTierImported()` (`:2083-2136`) queries
`/Game/Audio_Lossy` recursively for `USoundWave` **with
`bIncludeOnlyOnDiskAssets = true`**, so the tier only becomes "selectable" once
the lossy assets are actually **saved to disk**. That is why the script saves
each package itself (§3) instead of leaving it dirty for the editor to prompt.

Subfolder `SFX` / `Music` is a free choice; the tail is identical in both roots
so the swap is exact. `Music` is used rather than `Generated` because the C++
enumerator is `EGNClipLane::Generated` while the content lane is called SFX, and
collapsing them would make an SFX folder look like a lane name.

### Import settings per asset

| Property | Lossless | Lossy | Source of the value |
|---|---|---|---|
| `SoundAssetCompressionType` | `PCM` | `OPUS` (default) | §3 of this doc |
| `CompressionQuality` | `100` | `100` | `SoundWave.h:427` |
| `bLooping` | from `GClipTable` | same | `GNAudioDirector.cpp:250-330` |
| `SoundGroup` | `MUSIC` / `EFFECTS` | same | `GNAudioDirector.cpp:1532-1534`, `:1548-1550` |
| `bAutoCreateCue` | `False` | `False` | `SoundFactory.h:32`; see below |
| `bIncludeLoopingNode` | `False` | `False` | see below |

`bLooping` is **11 of 61**, read out of the C++ table, not guessed: 6 SFX beds
(`GNAudioDirector.cpp:253-258`) and 5 music cues (`:318-322`). `CS_FINALE` is in
the one-shot group and the file says why at `:311-316`.

`bAutoCreateCue=False` and `bIncludeLoopingNode=False` are load-bearing, not
tidiness. `UGNAudioDirector` loops by re-queueing the PCM on a circular timeline
(`GNAudioDirector.cpp:794-804`); a looping node inside a SoundCue would loop the
same buffer a second time, and a SoundCue per clip is content nobody asked for.
(For the record the factory already defaults to `False` — `SoundFactory.cpp:164`
— so this pins a value that happens to match rather than changing one.)

### The clip table is parsed out of the `.cpp`, never hand-copied

`GClipTable` (`GNAudioDirector.cpp:250-330`) is the authority for id, lane and
`bLooped`. The script regexes it out at run time and **refuses to plan** if the
parse does not yield the expected shape. The dry run re-derives
`Generated=49, Music=12, looped=11, one-shot=50` on every execution, so a C++
edit surfaces here as a changed count instead of as a quietly missing asset.

---

## 3. ⛔ There is no `OGG` codec in UE 5.8 — the C++ instruction cannot be followed

**This is the one thing in this report that contradicts an instruction, and the
engine is the authority.**

`ESoundAssetCompressionType` is declared at `SoundWave.h:347-372` and has
exactly seven members:

```
BinkAudio, ADPCM, PCM, Opus, PlatformSpecific, ProjectDefined, RADAudio
```

**There is no `OGG`.** OGG was removed as a per-asset codec in UE 5.5 and
replaced by Opus. Three places in this project still name it:

| Where | What it says |
|---|---|
| `GNGameUserSettings.h:931` | "Lossy tier: … with `SoundAssetCompressionType = OGG`" |
| `GNGameUserSettings.cpp:2238` | the player-facing warning string: `"…with SoundAssetCompressionType=OGG…"` |
| `GNGameUserSettings.h:347` | the enum's own DisplayName: `Lossy UMETA(DisplayName = "Lossy (Vorbis / OGG)")` |

None of them can be satisfied. The script therefore defaults to **`OPUS`**, and
`--lossy-codec OGG` is **rejected by argparse** rather than silently mapped —
a silent mapping is how a wrong codec ships as a right one.

OGG is *not* gone from the engine, which is what makes the error easy to miss:

- `Engine/Source/Developer/AudioFormatOgg/` exists, `NAME_OGG` at
  `AudioFormatOgg.cpp:25`, and `+AllWaveFormats=OGG` at `BaseEngine.ini:1780`.
- `Engine/Binaries/Win64/UnrealEditor-AudioFormatOgg.dll` is present.

But it is only reachable as a **platform** encoding format
(`[AudioPlatformSettings_*] StagingFormat`), never as a per-asset
`SoundAssetCompressionType`. Per-asset the lossless choice is `PCM` and the only
modern lossy choice is `Opus`. Verified loadable in this build:
`UnrealEditor-AudioFormatOpus.dll`, `-AudioFormatADPCM.dll`, `-AudioFormatOgg.dll`.

**Recommendation for the C++ lane:** the display name, the two comments and the
runtime warning string should all say Opus. This lane did not touch them —
`Source/` is not this lane's file.

### `CompressionQuality` direction — and a second stale comment

`SoundWave.h:427`, verbatim:

> "Platform agnostic compression quality. 1..100 with 1 being best compression
> and 100 being best quality. ADPCM and PCM sound asset compression types ignore
> this parameter."

So **100 = best quality (biggest file)**, 1 = smallest. Corroborated by the
Vorbis path: `QualityInfo.Quality * VORBIS_QUALITY_MODIFIER / 100.0f` →
`vorbis_encode_init_vbr` (`AudioFormatOgg.cpp:79-84`, modifier `0.85` at `:20`),
where a higher int is a higher VBR quality. The script writes **100** on both
tiers; PCM ignores it (same header line), and pinning it means a later flip to a
lossy codec is already at best quality rather than at the CDO default of **80**
(`SoundWave.cpp:1057`).

**Correction to the brief's premise.** The brief said "the project's own ini
comment has this INVERTED and is wrong." It is not. `DefaultEngine.ini:625-637`
carries a dated self-correction:

> `; CORRECTION 2026-09-28: the previous revision of this line read "1 = BEST
>  QUALITY". That was BACKWARDS. The engine is the authority…`

The ini is right. `GNGameUserSettings.h:933-935` is the stale one — it still
repeats the old claim *and blames the Config lane for it*. Worth a line in the
C++ lane's backlog, not in this one.

---

## 4. Sources: which file is actually imported

| Lane | Imported from | Count | Why |
|---|---|---|---|
| Generated | `Audio/Generated/*.wav` (16-bit masters) | 49 | no alternative exists |
| Music | `Audio/Music/PCM16/*.wav` | 12 | see below |
| Music fallback | `Audio/Music/*.wav` (24-bit masters) | 0 used | recorded as a warning if a PCM16 copy is missing |

The PCM16 lane is preferred for three **measured** reasons, not taste:

1. `USoundFactory` hard-requires 16 bits and reaches 24-bit only through
   libsndfile: `check(*WaveInfo.pBitsPerSample == 16)` at `SoundFactory.cpp:426`,
   with the conversion at `:392-415` inside `#if WITH_SNDFILE_IO` (`:394`).
   Importing a 24-bit master depends on a platform-gated third-party path.
2. `GNAudioDirector` **already prefers PCM16 when it exists**
   (`GNAudioDirector.cpp:1747-1772`). Importing the same file the runtime reads
   means an A/B between the disk path and the asset path compares like with like
   instead of comparing a conversion against a master.
3. The PCM16 set is true-peak limited to **−4.5 dBTP** on all 12 files
   (`Audio/Music/_build/_delivery.json`, `delivered_true_peak_dbtp: -4.5`,
   cross-checked against `ffmpeg ebur128` to 0.04 dB). That is the REAPER master
   ceiling the project mixes to (`GNGameUserSettings.cpp:1855-1856`). The 24-bit
   masters are the five files `Research/audio_coverage_gap_2026-09-28.md` §3b
   flagged at 0.00 dBFS. Importing the masters would ship 4 dB over the
   project's own ceiling into a set the mixer cannot clip.

### `LOSSY_TIER_OGG/*.ogg` is deliberately NOT used

12 `.ogg` reference renders exist on disk and look like the obvious lossy-tier
input. They are not, and cannot be:

- `FWaveModInfo::IsFormatSupported()` accepts only
  PCM / ADPCM / DVI_ADPCM / IEEE_FLOAT / OODLE_WAVE, so the SoundWave importer
  cannot read `.ogg` at all. Recorded in the music lane's own manifest
  (`MUSIC_MANIFEST.md:180-186`).
- They were encoded by ffmpeg's native Vorbis; the engine's tier is libvorbis
  with a different quality mapping. They are an **A/B reference target**, not an
  input. `MUSIC_MANIFEST.md:202-207` says exactly this.

**This is the single most likely wrong move for whoever does the import by hand.**

### What is deliberately excluded, and why

The **44 voice lines** in `Audio/Voice/` are not in the plan. They are
`USoundWaveProcedural` streams built by `UGNVoiceSubsystem` from disk PCM and
**never become `SoundWave` assets** — `ResolveAudioTierWave` early-returns on
`USoundWaveProcedural` precisely so they do not raise a spurious refusal
(`GNGameUserSettings.cpp:2277-2296`). No asset can exist for them; the dry run
prints the count (44) so a reader does not mistake the absence for a bug.

---

## 5. Validation — and the proof that it can reject

`Audio/Generated/MANIFEST.md:215` sets the project's bar:

> "Peak, RMS and the interior-hole sweep are not asserted … A single number with
> no test is a number nobody should trust."

A validator that has never rejected anything is not a validator. So
`--self-test` synthesises one deliberately-broken file per refusal rule and
asserts the rule fires. **8/8 fired** on this machine:

| Case | Fired on |
|---|---|
| not-a-riff | `ValueError: not a RIFF/WAVE file` at read |
| silence | `digital silence: peak -inf dBFS <= -80 dBFS` |
| hard-clip | `hard clipping: 99.9792 % of samples at full scale` + `true peak 2.19 dBTP` |
| wrong-rate | `sample rate 44100 != 48000` |
| three-channel | `3 channels; this project is mono/stereo` |
| too-short | `duration 0.000 s < 0.05 s` |
| dead-channel | `dead channel(s) [2]` |
| odd-depth | `unsupported bit depth 32 for measurement` |

### Thresholds

**REFUSE** (not imported, reason printed): non-RIFF / missing `fmt` / missing
`data` · `wFormatTag` ∉ {1, 0xFFFE} · depth ∉ {16, 24} · rate ≠ 48 000 ·
channels ∉ {1, 2} · 0 frames · duration < 0.05 s or > 300 s · any dead channel
· peak ≤ −80 dBFS · RMS ≤ −80 dBFS while peak is above it · ≥ 0.1 % of samples
at full scale · true peak > +0.5 dBTP.

**WARN** (imported, reported, never blocks): any full-scale sample ·
true peak > −1.0 dBTP (the lane's −1.5 dBTP policy) · crest > 45 dB ·
lane/channel mismatch · an SFX one-shot over 30 s · exact-duplicate channels ·
a looped bed failing the seam test.

Two channel rules worth naming:

- **> 2 channels is a refusal, not a warning.** 7.1.4 is impossible in this
  project — the engine caps a `SoundWave` at `SPEAKER_Count = 8`, and
  `GNAudioDirector.cpp:179` refuses > 8 ch. A 3-channel file in this tree is a
  mis-wired export.
- **Duration is checked against the lane.** A 30 s limit on *one-shots* would
  have fired three false warnings on the 60/45/86 s cutscene cues. Those three
  are **listed** instead (§6) so a human confirms each is where the GDD puts it,
  which is a judgement worth making visible and not worth automating.

### The loop seam uses the lane's own test

`MANIFEST.md:30-32`: *"An absolute dB limit fails a broadband rain bed and
passes a smooth hum"* — the test is the seam step against the file's **own**
99.9th-percentile interior step. Reimplemented as that, not as a dB limit. All 11
looped cues pass; the worst ratio is **0.58×** (`Factory_RoomTone`), the music
beds are sample-exact (ratio 0.00, `seam dBFS = -inf`).

### True peak is imported, not re-derived

`_staging/audio/measure_audio.py` already carries an exact bandlimited FFT true
peak with a 3-case self-test that aborts rather than publishing wrong numbers
(`measure_audio.py:110-141`). The ingest imports it and **runs the self-test**.
Re-deriving it is exactly the duplication `GNAudioDirector.cpp:43-54` documents.
If the import fails, the script warns loudly, falls back to sample peak, and says
in the report that the inter-sample clipping refusal is therefore off — never a
silent downgrade.

---

## 6. Dry-run result — the numbers

```
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\ingest_audio.py --dry-run --self-test
```

```
  clip ids parsed from GNAudioDirector.cpp :: GClipTable : 61  (Generated=49, Music=12)
  looped 11  ·  one-shot 50  ·  orphan files with no clip id 0
  44 voice line(s) EXCLUDED (USoundWaveProcedural — cannot be assets)
  EXCLUDED by design: Audio\Music\LOSSY_TIER_OGG\*.ogg — not an importer input

  files found ............................... 61
  ACCEPTED (would import) ................... 61
  REFUSED ................................. 0
  warnings ................................. 0
  assets a real run creates (61 x 2 tiers) .. 122
  wall time ................................. 9.6 s
```

Every clip is 48 000 Hz / 16-bit. SFX: 49 mono. Music: 12 stereo, durations
5.12 – 86.00 s. Peak range −5.00 to −26.00 dBFS; true peak −1.50 to −26.00 dBTP.
The loudest true peak in the whole set is `Stinger_Jumpscare` at **−1.50 dBTP**,
which is exactly the SFX lane's published policy (`MANIFEST.md:161-163`) — the
import needs no gain change, and the REAPER master ceiling is untouched.

**Music-lane one-shots, listed not warned:** `CS_INTRO_Arrival` (60.0 s),
`CS_MIDPOINT_Discovery` (45.0 s), `CS_FINALE_Escape_Dawn` (86.0 s),
`STG_Jumpscare`, `STG_Death`, `STG_Lose`, `STG_Win_Dawn`.

Full report: `_staging/audio/audio_ingest_dryrun.txt` (verbatim console log).
Per-clip validation record + the gate values as data:
`_staging/audio/audio_ingest_plan.json` — 14 published thresholds, the import
contract, and every accepted clip's measurement including the loop-seam triple
(seam step, interior p99.9 step, ratio) and the edge-dip figure.

### The manifest

`_staging/audio/audio_clip_manifest.json` — one row per clip: id, lane, `looped`,
sound group, **import source path + SHA-256 + byte size + mtime**, measured
format and levels, and the two package paths. The SHA-256 is what makes the run
reproducible: a changed master changes the hash, and the manifest diff says so.

`_staging/audio/audio_clip_manifest_cpp.txt` — a paste-ready
`static const FGNClipAssetEntry GClipAssetTable[]` for the C++ lane. It is a
**`.txt`** on purpose: this lane does not write into `Source/`.

---

## 7. Running the real import

Not run here — no editor lane this wave. The command, for the orchestrator:

```powershell
# in the editor's Python console
exec(open(r"E:\GNight\_staging\build\ingest_audio.py").read())
main(mode="execute")
```

```powershell
# or headless — this STILL needs an editor session, because the import path is
# unreal.SoundFactory + UEditorAssetSubsystem, not a commandlet
E:\GNight\.tools\mp-venv\Scripts\python.exe E:\GNight\_staging\build\ingest_audio.py --execute
```

Running `--execute` outside the editor **exits with an error**, it does not
degrade to a dry run. A script whose whole job is trustworthiness cannot fail
open.

**Duration: roughly 4–8 minutes for 122 assets.** Sizing: 61 files / 105 MB of
source, imported twice. The `FactoryCreateBinary` body is a memcpy plus a
DDC-backed chunk build (`SoundFactory.cpp:372-415`, `:671-675`); the lossy tier
additionally encodes to Opus, so `/Game/Audio_Lossy` will be the slower half and
the 86 s stereo beds the slowest items. **This is an estimate from the code path
and the byte count, not a measurement** — the first run is the measurement, and
the script prints a running per-asset line and a total.

Two things to watch on the first run, both handled loudly by the script:

- **Zero objects imported** → almost always the destination folders. The engine
  creates `/Game/Audio/SFX` on the first successful import, so a first run on a
  clean `Content/` is the one to watch. The script raises on `GetObjects()`
  returning empty rather than reporting a success.
- **A property write refused** → recorded per property and printed. The read-back
  (`sound_asset_compression_type`, `looping`) re-reads from the reloaded asset and
  **raises** if the value did not take, so a silently-ignored setting is a hard
  failure, not a green tick.

---

## 8. ⛔ Not verified without the editor — read this before trusting a green run

Everything above is verified **on disk and in engine source**. The following is
not, and is the honest limit of this lane:

1. **`unreal.SoundFactory` resolves and accepts a `.wav`.** The C++ class exists
   (`SoundFactory.h:26`) and the file lists the extension, but that no python
   wrapper is generated has not been observed. `preflight_editor()` probes it and
   **aborts** if it is missing rather than falling back.
2. **`USoundWave::CompressionQuality` is writable from python.** It is a
   `private:` UPROPERTY (`SoundWave.h:425-429`). Reflection does not care about
   C++ access and `set_editor_property` should reach it, but this has not been
   observed. `setp()` tries `set_editor_property` then `setattr`, and records a
   refusal if both fail — which would leave the lossy tier at the **CDO default of
   80** (`SoundWave.cpp:1057`) rather than 100. That would be audible, not
   silent, and the read-back catches it.
3. **`unreal.SoundGroup` / `unreal.SoundAssetCompressionType` python spellings.**
   `ESoundGroup` is a plain `UENUM()` (`SoundGroups.h:9-38`), not `BlueprintType`.
   `enum_of()` tries several spellings and **raises** rather than guessing. The
   integer values (1 = Effects, 3 = Music) are a documented fallback but are not
   used, because a wrong guess that raises is better than a wrong guess that
   doesn't.
4. **`unreal.EditorAssetSubsystem` is reachable.** It is core `UnrealEd`
   (`EditorAssetSubsystem.h:37-38`), reached via
   `unreal.get_editor_subsystem()` (`EditorSubsystemBlueprintLibrary.h:16`), so
   it should not be plugin-gated — but "should not be" is not "is". This matters
   more than usual: **`EditorAssetLibrary` is not available on this project at
   all** (`EditorScriptingUtilities` is `EnabledByDefault: false` and absent from
   `NightWithGrandpa.uproject:16-77`), so `EditorAssetSubsystem` is the *only*
   save path in reach. If it returns `None`, the properties are in memory only
   and the script raises instead of letting the editor prompt on close.
5. **That the codec actually takes at cook time.** Import-time acceptance of
   `Opus` is not proof that the cook picks it. The proof is a cooked build's
   platform audio settings, and this lane cooks nothing.
6. **Opus and seeking.** `PlatformSpecific` is documented as not supporting seek
   (`SoundWave.h` enum comment); whether a compressed `SoundWave` seeks well
   enough for a spatialised one-shot is a runtime question. The current runtime
   uses procedural `QueueAudio`, which has no seek problem at all — so this is a
   risk the asset migration would *introduce*, not one it inherits. See §9.
7. **Actual import wall time**, as above.
8. **`/Game/Audio` folder creation** on a clean `Content/` tree.

---

## 9. Should the runtime stop loading from disk? — the recommendation

**Recommendation: NO. Keep `GNAudioDirector`'s disk path as the runtime, and
import the assets as the tier-aware fallback, not as a replacement. Migrate
last, one clip class at a time, and only for the reason below.**

### The case for stopping (assets win)

1. **The lossy tier is unreachable without assets.** This is not a preference,
   it is the decisive fact. `CompressionQuality` is read at import/cook
   (`DefaultEngine.ini:640`, `GNGameUserSettings.h:917-921`), and
   `USoundWave::SetSoundAssetCompressionType` is an empty function outside
   `WITH_EDITOR` (`SoundWave.cpp:1565-1592`, `#if` at `:1567`). A disk-loaded
   `USoundWaveProcedural` is handed PCM **by the game itself**, so it is
   bit-exact whatever any setting says — it is *the most lossless audio in the
   project*, and no tier can touch it. The whole point of this import is to make
   `EGN_AudioQuality::Lossy` mean something, and it can only mean something for
   assets.
2. **Cook, pak, and platform streaming.** Disk-loading works because this
   project ships loose files from `FPaths::ProjectDir()`
   (`GNAudioDirector.cpp:1696-1775`) and the `ClipFilePath` comment says so
   outright at `:1701-1705`: *"there is no pak and no /Game/ mount for
   Audio/Generated, so a /Game/ path would resolve to nothing."* That is a
   property of a **development tree**, not of a shipped build. A packaged build
   on Steam needs the audio in a pak; the disk path cannot get there, and the
   failure is a silent `cannot read %s` at runtime, not a build error.
3. **The 9.5 MB library is loaded into process memory as raw PCM.**
   `GNAudioDirector.cpp:1800-1802` says the cache is bounded by the source
   folder, and `TrimMusicCache` exists precisely because it got too big. Assets
   stream from disk with the platform's own chunking and decode cache; a
   procedural queue holds the whole clip in RAM.
4. **No re-decode cost on the audio thread.** `QueueAudio` copies PCM into the
   procedural wave every re-queue (`:794-804`) — on a 6-minute night with a
   looping bed, that is a memcpy loop for the whole night. An imported `SoundWave`
   with `bLooping` hands the mixer a seek-and-loop it already knows how to do.

### The case for keeping it (disk wins, and the wins are not small)

5. **The 44 voice lines make it non-negotiable as a system, not a preference.**
   They are procedural and always will be (`GNVoiceSubsystem` builds them from
   disk PCM; `ResolveAudioTierWave` early-returns on `USoundWaveProcedural`,
   `GNGameUserSettings.cpp:2277-2296`). Any migration leaves two loading paths
   alive forever. A half-migrated director — 49 clips from assets, 44 from disk,
   one `QueueAudio` ring between them — is *more* complex than either endpoint,
   and the tier would apply to the game's emotional core not at all. The gap
   report reached the same conclusion at §5c-3: *"a naive 'just lower
   CompressionQuality' approach silently does nothing for the game's emotional
   core."*
6. **The disk path is measured working.** It has a hand-rolled WAV parser, a
   bounded cache with a trim, a use-after-free guard around the trim
   (`GNAudioDirector.cpp:1841-1848`), a traversal guard, and a lane enum that
   makes `Audio/Voice/` structurally unreachable rather than merely filtered
   (`:1719-1721`). Rewriting it means re-proving all of that, and **PIE has never
   run on this machine** — 0 PIE markers across all 12 logs — so there is no
   runtime evidence that a rewrite would be an improvement rather than a lateral
   move.
7. **A tier is worth little for a 9.5 MB library.** The owner's third
   requirement is real, but the whole non-voice set is 9.5 MB on disk and ~105 MB
   of source. On a machine that is presumably not shipping to consoles, the win
   is a smaller download. The reason to do this is packaging (point 2), not
   bytes.
8. **Import is a new failure surface.** 122 assets, each with codec, quality,
   loop and group settings that must be *right*; a reimport with
   `replace_existing` can silently reset a hand-tuned value; the lossy tier's
   Opus has never been cooked here. Every one of those is a new thing that can
   break. The disk path has none of them.

### What that adds up to

Both sides are right about different things, and they are not actually in
conflict: **the import is a prerequisite, not a replacement.**

| | Now | Recommended |
|---|---|---|
| Voice (44) | disk, procedural | **unchanged, forever** |
| SFX one-shots (43) | disk, procedural | migrate last, if at all |
| Loop beds (11) | disk, procedural | **migrate first** — they are the long-lived, always-resident audio, and `bLooping` is exactly the feature procedural waves have to reimplement |
| Music (12) | disk, procedural | migrate when the tier matters |
| Packaging | **broken** — loose files | **this is the actual blocker**, and the import is the only fix |

So: run the import, keep the disk path, and spend the migration on the loop beds
first. If the owner later wants the tier live for everything, the 11 looped cues
are the right first cut because they are the ones a 6-minute night replays
dozens of times. And the moment anyone packages a build, the disk path stops
being a choice.

---

## 10. Files this lane wrote

| Path | What |
|---|---|
| `_staging/build/ingest_audio.py` | the pipeline. `--dry-run` (default), `--execute`, `--self-test`, `--no-measure`, `--lossy-codec`, `--lossy-quality` |
| `_staging/audio/audio_ingest_dryrun.txt` | the last dry run, verbatim console log |
| `_staging/audio/audio_ingest_plan.json` | 14 gates as data + the import contract + per-clip measurements incl. loop seams |
| `_staging/audio/audio_clip_manifest.json` | 61 rows: id → source (+SHA-256) → both package paths |
| `_staging/audio/audio_clip_manifest_cpp.txt` | paste-ready C++ table for the `GNAudioDirector` lane |

Nothing under `Source/`, `Config/`, `Content/`, `Audio/` or the engine was
modified. No editor, no UBT, no build, no purchase.
