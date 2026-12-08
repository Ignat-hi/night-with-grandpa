# w20 carousel audio — APPLY-READY PATCH SET

Lane: `w-carousel-audio`. **Nothing here is applied.** No `Source/` write, no `Content/` write, no
editor, no build, no commit. Everything below was measured by a command run in this lane; base
hashes were re-measured from the live tree at the end of the session, not inherited.

What this set does: registers the three carousel cues in `GClipTable`, plays them as a **point
source at the carousel** (`GDD.md:170` «точечный 3D»), names them on the three play-map beats, and
adds four headless tests. It does not import the WAVs and does not touch the level.

---

## 0. Deliverables in this directory

| File | What | Kind |
|---|---|---|
| `01_audio_director.patch` | `GNAudioDirector.cpp` (+3 `GClipTable` rows at new `:352-354`, `PumpVoiceLoop` at `:598`, `Deinitialize` sweep `:525`, `SyncMixWorld` reset `:3217`, `PlayCarouselCue`/`StopCarouselCue`/`IsCarouselCuePlaying`/`IsClipRegistered`/`IsClipLooped` at `:1640-1722`) and `GNAudioDirector.h` (public block `:732-794`, `CarouselFalloffCm` `:1072`, `CarouselVoice` `:1451`; budget comment 20 -> 21; five now-false "49"/"9.5 MB" count statements corrected to 52/10.8 MB) | unified diff |
| `02_play_map.patch` | `GNAudioPlayMap.cpp` (3 row edits, carousel positional branch in `FireBeat`, `IsCarouselClip` `:483`, `ResolveCarouselAnchor` `:504`, `GetBeatSfxClip` `:753`) and `.h` (seam `:273`) | unified diff |
| `03_tests.patch` | `Tests/GNAudioDirectorTests.cpp`: mirror 49 -> 52, looped count 6 -> 7, budget 20 -> 21, `~10.8 MB` bound, all "all 49" messages parameterised | unified diff |
| `GNAudioCarouselTests.cpp` | **New file** — 4 tests. Not a patch because the file does not exist yet. Copy it to `Source/GrandpaNight/Tests/GNAudioCarouselTests.cpp`. | plain file, CRLF like its sibling |
| `README.md` | this file | — |

Patch integrity (sha256, measured after the last regeneration):

```
d6b5299974116ddaa3798ac3d812ae04665b1e23e76950f5323b6bf2a0c72a90  01_audio_director.patch
15607052973a8de770c37e98a1dea2c62fd3a2c4c5965a5ced7f51838e3c33b7  02_play_map.patch
fd20945caa3c769e6f8e9cf56ae5d5178162fd50f3e849deaca457e518d4d69f  03_tests.patch
15bbb2dde86d41feb96174a0e3ed8382cdcfa5db0f78b22e4ef2962df6502814  GNAudioCarouselTests.cpp
```

---

## 1. Base files — sha256 measured from the live tree THIS session

| Path | Bytes | Lines | sha256 |
|---|---|---|---|
| `Source/GrandpaNight/GNAudioDirector.cpp` | 155 703 | 3 599 | `d8e7c80c65aac06a72286b259c6be50414e17da1e6981d89dfb2ed784538a80b` |
| `Source/GrandpaNight/GNAudioDirector.h` | 72 861 | 1 499 | `ce993bdfc0b15c44727500424783fe2d2761e28835caf978efdcaa7f7bcd2a99` |
| `Source/GrandpaNight/GNAudioPlayMap.cpp` | 36 752 | 759 | `b8fa639fbbf108a8377ea4bf07e9dfb617856b5c2e0c3f3d19a2912c6e0c65a5` |
| `Source/GrandpaNight/GNAudioPlayMap.h` | 13 069 | 287 | `6abe74676819ee2be08e1e5311321f4eef64c55811ab4fc72c4efb90744bef9a` |
| `Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp` | 187 990 | 3 903 | `b683521d1e8e57794afdb8a0cbd2bb91dc5c1784ac246f9a0b0b876b4647fc83` |

These two pairs match `_staging/roadmap/w20_d2_prep.md:14-15` (the queued D2 lane's own base
measurement), so both lanes started from the same bytes.

⛔ **`GNAudioPlayMap.cpp` in the live tree is NOT clean, and the dirt is not ours.** It carries a
pre-existing, uncommitted 2-line change by another lane at `:273` (the `DeathSilence` GDD quote;
`git diff` = `index db5c139..923cbef`, +2/-1). That change was already present when this lane
copied its base, so it is INSIDE the base file and NOT in `02_play_map.patch`. Our hunks are at
`:8` and `:98-750`, far from it; the patch applies on top either way, because `git apply` matches
context, not the index.

Live-state proof at hand-off:

```
$ git diff --stat -- Source/GrandpaNight/GNAudioDirector.cpp \
      Source/GrandpaNight/GNAudioDirector.h Source/GrandpaNight/GNAudioPlayMap.h \
      Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp
(empty)

$ git diff --stat -- Source/GrandpaNight/GNAudioPlayMap.cpp
 Source/GrandpaNight/GNAudioPlayMap.cpp | 3 ++-
 1 file changed, 2 insertions(+), 1 deletion(-)          <- the OTHER lane's comment change

$ git status --porcelain -- Source/GrandpaNight/Tests/GNAudioCarouselTests.cpp
(empty — the new test file does not exist in the live tree)
```

---

## 2. Apply order — exact commands

Run from `E:\GNight`. **Staging the WAVs is step 1 of the apply, not an afterthought**: the
inventory test in `03_tests.patch` asserts `Audio/Generated` holds exactly 52 WAVs matching the
52-id mirror, so applying the patches without staging them makes that test red for the right
reason.

### 2.1 Check, then stage the three WAVs, then apply

```powershell
Set-Location E:\GNight

# 1. Validate WITHOUT applying (all three must exit 0)
git apply --check --verbose _staging\roadmap\w20_carousel\01_audio_director.patch
git apply --check --verbose _staging\roadmap\w20_carousel\02_play_map.patch
git apply --check --verbose _staging\roadmap\w20_carousel\03_tests.patch

# 2. Stage the three delivery WAVs flat into Audio\Generated\ (see §3 for hashes)
Copy-Item Audio\Candidates\Carousel\Carousel_SpinUp.wav  Audio\Generated\Carousel_SpinUp.wav
Copy-Item Audio\Candidates\Carousel\Carousel_Running.wav Audio\Generated\Carousel_Running.wav
Copy-Item Audio\Candidates\Carousel\Carousel_Stop.wav    Audio\Generated\Carousel_Stop.wav

# 3. Apply (disjoint files; order 01 -> 02 -> 03 is nominal)
git apply --verbose _staging\roadmap\w20_carousel\01_audio_director.patch
git apply --verbose _staging\roadmap\w20_carousel\02_play_map.patch
git apply --verbose _staging\roadmap\w20_carousel\03_tests.patch

# 4. Add the new test file (plain copy, not a patch)
Copy-Item _staging\roadmap\w20_carousel\GNAudioCarouselTests.cpp `
          Source\GrandpaNight\Tests\GNAudioCarouselTests.cpp
```

`git apply --check` was run against the live tree this session **without applying**, and every
patch reported only `Checking patch <file>...` with exit 0 (the `--verbose` form prints exactly
which files matched; a context miss prints `error: patch failed`).

### 2.2 Import (editor side, after 01 is applied — the importer parses the patched table)

`_staging/build/ingest_audio.py` reads `GClipTable` out of `Source/GrandpaNight/GNAudioDirector.cpp`
with its own regex (`read_clip_table`, `:544-573`; `_ROW` at `:540-541` tolerates the aligned
spacing used by the three new rows). Order matters: **if it runs before 01, it plans 61 ids and
never the carousel.**

1. Preflight while the script is still in its default `MODE = "DRY"` (`:265`):
   `python _staging/build/ingest_audio.py --dry-run` — expect **64 rows** (49 Generated + 3
   carousel + 12 Music), three of them under `Audio/Generated/Carousel_*.wav`.
2. Set `MODE = "REAL"` at `_staging/build/ingest_audio.py:265` (the default DRY is deliberate;
   `--execute` alone is refused at `:1701-1705`), then run
   `python _staging/build/ingest_audio.py --execute`.
3. ⚠ **There is no id filter.** argparse has only `--dry-run --execute --lossy-codec
   --lossy-quality --no-measure --self-test` (`:1664-1681`), so a REAL run **re-imports all 64
   rows**, not just the three. The 61 existing ids are re-imported from the same delivery tree
   they came from (`_staging/audio/w6_import_result.json`: all 61 under `Mastered_dcfix`), which
   is idempotent in content but does rewrite the assets. If the wave wants a three-id-only import,
   that is an importer change and is deliberately NOT in this patch set.
4. The importer writes both roots (`/Game/Audio/SFX/<id>` and `/Game/Audio_Lossy/SFX/<id>`) and
   takes `bLooping` from the C++ table, so `Carousel_Running` imports looped and the other two do
   not. Its loop-seam gate applies to the looped one: the candidate's seam is 0.01486 against its
   own adjacent p99.9 of 0.0489, i.e. passes.

### 2.3 Then build + suite

Canonical lanes only (`.buildfix/build-msvc.ps1`, `_staging\run_suite.ps1 -Tag …`). The four new
tests are `GrandpaNight.Audio.Carousel.*` and are selected by the existing
`GrandpaNight+NightWithGrandpa` filter. Expected arithmetic, not a receipt: the last `-nullrhi`
counts were **302/301/1**; this set adds exactly **4** tests, so a merged run should read 306
found if nothing else lands in between. Count from the run's own `Test Completed` lines.

---

## 3. The flat-copy decision (why not an id -> candidate map in `pick_source`)

**Chosen: flat staging under `Audio/Generated/`.** Evidence, not preference:

1. **The suite forces it.** `GrandpaNight.Audio.ClipInventory` lists `Audio/Generated` and asserts
   it is **set-equal** to the mirrored id list (49 before, 52 after) and that its count equals the
   registry count. With an id-map in `pick_source`, the three files would live in
   `Audio/Candidates/Carousel/`, `Audio/Generated` would still hold 49 WAVs while the registry
   holds 52, and that test would go red — correctly, because the project defines
   `Audio/Generated` as the mirror of the registry.
2. **It needs no script edit.** `pick_source` for the Generated lane looks only at
   `Audio/Generated/<id>.wav` (`:580-604`, `LANE_DIRS["Generated"] = (AUDIO_GENERATED, None)` at
   `:275-278`), and every one of the 49 existing generated clips lives exactly there. Staging
   keeps one convention instead of adding a second one for three files.
3. The alternative (extend `pick_source` with an id map, w19 receipt §10.2 option (a)) would put
   the approved candidates on the engine's import record — the only real advantage — at the cost
   of an importer special case that must be maintained forever and a red inventory test.

Exact copies, with the sha256 each destination MUST have after the copy
(`Get-FileHash -Algorithm SHA256` or `sha256sum`):

| Copy from `Audio\Candidates\Carousel\` | To `Audio\Generated\` | Bytes | sha256 |
|---|---|---|---|
| `Carousel_SpinUp.wav` | `Carousel_SpinUp.wav` | 288 044 | `8705e0a87a14f6a554c472497bc6e215e4dd2254d1992070b5d8915cfc480b02` |
| `Carousel_Running.wav` | `Carousel_Running.wav` | 768 044 | `4d26537d6e09f5068b9440166268a570ad5f36758e6ce1aa14c6fb97d241af62` |
| `Carousel_Stop.wav` | `Carousel_Stop.wav` | 288 044 | `7a16bcb8636433ff373e6f1cf594dcadfb7acf43748a5f3af79be44c3b5976b3` |

All three are 48 kHz / mono / 16-bit, under the `-5.0 dBTP` ceiling (worst of the three:
Stop `-8.66 dBTP`), 0 clipped samples, DC <= 0.131 % of peak (limit 0.5 %). `Carousel_Running.wav`
is the **rebuilt** candidate of record (`_staging/roadmap/w19_carousel_cues_receipt.md` §7-§8),
not the delivery mix.

⚠ **OPEN TASTE ITEM (owner).** `Audio\Candidates\Carousel\Carousel_Running.delivery-mix.wav`
(sha `532deaf2…`) is the untouched delivery mix, kept for A/B. It is byte-identical to the file in
`Mastered_dcfix`. The rebuilt candidate was chosen because the delivered mix's own creaks measure
buried (event-vs-control -0.9 dB) while the rebuild measures +13.8 dB. Switching is one Copy-Item
of the `.delivery-mix.wav` over `Audio\Generated\Carousel_Running.wav` **before** the import, and
nothing else in this set changes. If the owner prefers the original, the README's hash column must
be updated to `532deaf2…` in the same commit.

---

## 4. The 3D decision — dedicated voice, not a generalised `PlayEndoOneShot`

**Chosen: a new `PlayCarouselCue` + a dedicated `CarouselVoice`, implemented on the existing
spatial machinery.** No 5.9 API blocker exists — positional playback already works and was
measured in the sibling tests.

Evidence:

- `StartClipOnVoice(..., bDry2D=false, FadeSeconds, WorldLocation, FalloffCm, Role)` is the wet
  path: `Component.bAllowSpatialization = !bDry2D` (`GNAudioDirector.cpp:2367`),
  `Component.SetWorldLocation(WorldLocation)` (`:2476`),
  `ApplySpatialAttenuation(Component, FalloffCm)` (`:2484`), which writes a **sphere** of
  `AttenuationShapeExtents.X = FalloffCm` with the logarithmic distance model
  (`:2539-2620`). `PlayEndoOneShot` reaches it today and the existing test
  `GrandpaNight.Audio.ReverbSendRampIsDistanceShaped` reads the struct back off the component.
- `PlayOneShot` is dry 2D and its ring **steals its oldest slot** when full
  (`GOneShotPoolSize = 12`): an 8 s night loop placed there would be cut by the player's own
  footsteps. That is the defect a naive `PlayOneShot` wiring would ship.
- Looping in this project is a **procedural PCM re-queue** (`PumpVoiceLoop`), and Tick pumps only
  voices explicitly passed to it (`PumpBedLoops`, the music pair). A registry `bLooped=true` flag
  alone loops nothing. So the loop needs a voice that Tick pumps — which is the `CarouselVoice`.
- **Why not generalise `PlayEndoOneShot`:** it would gain a target-voice parameter and a loop
  parameter purely for this caller, while `CarouselVoice` still has to exist for the Tick pump.
  One new entry point reuses every existing mechanism; editing the Endo path would change a
  function the antagonist depends on for no reduction in code.

Semantics are documented at the declaration (`GNAudioDirector.h:732-794`): generated-lane ids
only (music and voice ids refused before the voice is touched), **concurrency 1**
(replace-on-play; the three cues are successive states of one physical source), looping read from
the registry row, attenuation `CarouselFalloffCm = 6000.0f` (`:1072`), a separate tuning property
from `EndoFalloffCm` because the carousel is scenery and the Endo is a threat. Budget moves
20 -> 21 concurrent sources, still under the 32-voice cap.

⚠ **The park anchor is a LEVEL hookup and is not in this patch set.** `ResolveCarouselAnchor`
(`GNAudioPlayMap.cpp:504`) asks the world for an actor tagged **`GNAudioCarousel`** and uses its
actor location; with more than one tagged actor it sorts by name and logs a warning. If no actor
carries the tag, `FireBeat` **refuses by name** (`carousel-anchor-missing(tag GNAudioCarousel)`)
rather than falling back to 2D, so the failure is audible in the log instead of silently wrong.
**UNVERIFIED:** whether the park's carousel prop currently carries that tag. `rg GNAudioCarousel`
over `Source/` and `Config/` returns nothing outside this patch, and a `.umap` tag cannot be read
headlessly; this needs the editor/level lane. The game mode's own proximity predicate measures
from `FVector::ZeroVector` (`GrandpaNightGameMode.cpp:3545-3560`), which is where the plaza props
sit, so the tag is the only missing datum.

---

## 5. Tests — what turns red if the feature is deleted

`GNAudioCarouselTests.cpp` (4 tests, `WITH_DEV_AUTOMATION_TESTS`-guarded, CRLF like its sibling):

| Test | Asserts | Named sabotage recipes (recorded, NOT executed — this lane runs no build) |
|---|---|---|
| `GrandpaNight.Audio.Carousel.RosterRegistersTheThreeCues` | all three ids registered; `IsClipLooped` true only for `Carousel_Running`; unknown id is false | S1 `Carousel_Running` row `true`->`false` (loop line red). S2 delete the `Carousel_Stop` row (registration line red). |
| `GrandpaNight.Audio.Carousel.OneShotLookupAcceptsThem` | `PlayOneShot` accepts all three; still refuses an unknown id and a voice id | S1 change a row's lane to `Music` (`PlayOneShot accepts …` red). S2 delete a row (same line red, unknown-id refusal). |
| `GrandpaNight.Audio.Carousel.PlayMapResolvesTheThreeBeats` | `GetBeatSfxClip` = Running/SpinUp/Stop on `CarouselTurnsByItself`/`CutsceneIntro`/`CutsceneFinale`; every returned id is registered; two non-carousel beats stay `NAME_None`; voice ids untouched | S1 row `SfxClip` back to `NAME_None`. S2 swap SpinUp/Stop between the cutscene rows. S3 point a row at a non-existent id (registration cross-check red). |
| `GrandpaNight.Audio.Carousel.PositionalCuePlacesTheSource` | one new component; `GetComponentLocation()` == requested point; `bAllowSpatialization`; `bSpatialize`; sphere radius and `FalloffDistance` == `CarouselFalloffCm`; second cue re-uses the voice; `StopCarouselCue` clears the state | S1 `/*bDry2D*/ true` (spatialisation + attenuation red). S2 pass `0.0f` instead of `CarouselFalloffCm` (radius red). S3 pass `FVector::ZeroVector` (location red). S4 implement as `PlayOneShot` (location + spatialisation red together — a 2D shortcut cannot pass). |

Why `IsCarouselCuePlaying() == true` is deliberately **not** asserted after a play: it reads
`UAudioComponent::IsPlaying()`, and an unattended run with no audio device can report false while
the director did everything right. The negative read after `StopCarouselCue` IS asserted because
it is device-independent (the clip id is cleared).

`03_tests.patch` updates every assertion in the existing suite that the three new rows falsify:
`GExpectedClipIds` 49 -> 52 and its mirror comment, `GExpectedClipCount` 49 -> 52, the live looped
count 6 -> 7 (registry + mirror, both sides of the set comparison), the library-size bound
9.5 -> ~10.8 MB, the source budget 20 -> 21 (`kVoicesPerCarousel`), and every "all 49" / "exactly
49" message parameterised on the constant so the next added row does not need a message edit.

---

## 6. File ownership

This set touches **exactly** these paths, and nothing else:

```
Source/GrandpaNight/GNAudioDirector.cpp
Source/GrandpaNight/GNAudioDirector.h
Source/GrandpaNight/GNAudioPlayMap.cpp
Source/GrandpaNight/GNAudioPlayMap.h
Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp
Source/GrandpaNight/Tests/GNAudioCarouselTests.cpp   (new file)
Audio/Generated/Carousel_{SpinUp,Running,Stop}.wav  (staged copies, §3)
Content/Audio/SFX/Carousel_*  and  Content/Audio_Lossy/SFX/Carousel_*  (created by the importer, §2.2 — NOT by this lane)
```

Conflicts checked against `_staging/roadmap/`:

- **`w20_d2_fix_brief.md` / `w20_d2_prep.md` — the queued D2 pooled-component fix — claim
  `GNAudioDirector.*` and a new test file.** It is QUEUED and must not start until this set is
  applied. Its base hashes match ours (§1), so it can rebase onto the patched files; but **every
  line pointer in `w20_d2_prep.md` (`:2213`, `:478-512`, `:3091-3096`, `GNAudioDirector.h:542`,
  `:1413`, and the test-file `:899-973`/`:919`/`:944`/`:1021-1033`) shifts under this patch** and
  its brief's own rule ("re-measure the pointers at edit time") must be honoured. This set also
  adds `CarouselVoice` to the very pool D2 sweeps in `Deinitialize` (`:525`), so D2's teardown
  inventory is now 21 sources, not 20.
- No other wave brief in `_staging/roadmap/` claims these five files (searched for
  `GNAudioDirector|GNAudioPlayMap`).
- The w17 materials lane owns `Content/Art/**` and the w17 UI lane owns `GNMenu*`; no overlap.

---

## 7. What this set is NOT / UNVERIFIED

- **Not applied, not compiled, not run.** No test in this set has executed; the merged build lane
  owns that. Syntax was checked structurally only (brace/paren balance, 4 test macros, one
  `#if`/`#endif` pair) — that is not a compile.
- **The level tag is missing** (§4) — until the park prop is tagged `GNAudioCarousel`, the play-map
  branch refuses by name. Wiring confirmed absent, not assumed: 0 hits for `GNAudioCarousel` under
  `Source/` and `Config/`.
- **`ingest_audio.py` cannot be restricted to three ids** (§2.2).
- **`Carousel_HorseCreak` and `Carousel_OrganStrain` stay candidates** — not registered, not
  staged, not imported. An id with no row cannot be played by accident.
- The known instrument defect in `_staging/audio/content_verification.json` /
  `dcfix_report.json` (a `tp_dbtp` column below the file's own sample peak) is reported in the w19
  receipt and was accepted as reported; it was not chased here and does not affect the delivery
  numbers used above, which come from `_staging/audio/carousel/measurements.json`.
- Test-file pointers outside the blocks `03_tests.patch` reworks are left as they stand; the test
  file's own `CITATION STATUS` block declares them UNVERIFIED against the current source. The
  pointers inside the reworked blocks were re-measured this session against the patched files.
