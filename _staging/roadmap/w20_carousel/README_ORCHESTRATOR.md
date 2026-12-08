# w20 carousel — apply-ready patch set (orchestrator completion, 2026-12-09 02:25)

**Status: READY TO APPLY.** Four patches, each verified with `git apply --check` against the
live tree at the time of writing. Lane: w-carousel-audio (01:00–02:13) + orchestrator
completion of the mechanical tail (02:20–02:25, after the lane stalled on its own delivery).

## 1. The patches

| # | File | Lines | sha256 (2026-12-09 02:25) | Covers |
|---|---|---|---|---|
| 01 | `01_audio_director.patch` | 373 | `d6b5299974116ddaa3798ac3d812ae04665b1e23e76950f5323b6bf2a0c72a90` | `GNAudioDirector.cpp` + `.h`: 3 registry rows (Carousel_SpinUp/Running/Stop, Running the only looped), `PlayCarouselCue` (dedicated positional voice, replace-on-play, two refusals), `IsClipRegistered`/`IsClipLooped` accessors, `CarouselVoice` member + `PumpVoiceLoop` re-queue |
| 02 | `02_play_map.patch` | 210 | `15607052973a8de770c37e98a1dea2c62fd3a2c4c5965a5ced7f51838e3c33b7` | `GNAudioPlayMap.cpp` + `.h`: carousel cue rows on the named beats, `GetBeatSfxClip` accessor |
| 03 | `03_tests.patch` | 252 | `fd20945caa3c769e6f8e9cf56ae5d5178162fd50f3e849deaca457e518d4d69f` | `GNAudioDirectorTests.cpp`: expected clip count 49 → 52 mirror + cross-checks |
| 04 | `04_tests_add.patch` | 516 | `c6664f56f6c782b17deda711aa9d248be384df0f052648f93241aafee30b6592` | **NEW FILE** `Source/GrandpaNight/Tests/GNAudioCarouselTests.cpp` (4 tests; sabotage recipes in comments; self-contained private copies of the two test helpers) |

`base runs` are byte-identical to the live tree (cmp SAME on all five files it copies), and all
four patches pass `git apply --check` in `E:\GNight` as of 02:20.

## 2. The orchestrator delta (why 04 exists and one include was added)

The lane generated 01–03 and staged `new/Source/GrandpaNight/Tests/GNAudioCarouselTests.cpp`,
then stalled. Two defects were found by orchestrator review and are fixed in `final/` + 04:

1. **Compile blocker:** the staged test used `TObjectIterator<UAudioComponent>` (:148) without
   `#include "UObject/UObjectIterator.h"`. The established `GNAudioDirectorTests.cpp` includes
   it explicitly (:134), and clangd on the staged file reported `No template named
   'TObjectIterator'`. Fixed in `final/GNAudioCarouselTests.cpp` (include added after
   `Sound/SoundAttenuation.h`).
2. **Missing delivery:** no patch added the new test file to the tree (03 only edits
   `GNAudioDirectorTests.cpp`). 04 is that add-file patch, generated with `git diff --no-index`
   and hand-corrected to a `new file mode 100644` header (`git apply --check` passes).

`final/GNAudioCarouselTests.cpp` sha256 = `b1584df6890423c27160b90497f60e14c28acd06321fac3c8e57374f9ca2051c`
(it is byte-identical to what 04 creates).

## 3. Apply order (STRICT — D2 shares GNAudioDirector.cpp/.h)

```
cd E:/GNight
# 0) stage the three delivered cues flat, where the importer's PickSource looks:
cp Audio/Candidates/Carousel/Carousel_SpinUp.wav   Audio/Generated/
cp Audio/Candidates/Carousel/Carousel_Running.wav  Audio/Generated/
cp Audio/Candidates/Carousel/Carousel_Stop.wav     Audio/Generated/
# 1) carousel (this set)
git apply _staging/roadmap/w20_carousel/01_audio_director.patch
git apply _staging/roadmap/w20_carousel/02_play_map.patch
git apply _staging/roadmap/w20_carousel/03_tests.patch
git apply _staging/roadmap/w20_carousel/04_tests_add.patch
# 2) D2 world-cleanup (AFTER 01, same file)
git apply --check _staging/roadmap/w20_d2/01_worldcleanup.patch   # must print nothing
git apply         _staging/roadmap/w20_d2/01_worldcleanup.patch
git apply         _staging/roadmap/w20_d2/02_tests.patch
```

**The check order matters:** `w20_d2/01_worldcleanup.patch` was generated against the pre-carousel
`GNAudioDirector.cpp`; whether its hunks still apply after 01 is decided by `git apply --check`
at step 2 — if it prints anything, stop and report; do not force.

## 4. Acceptance for the merged build lane

- Build green (canonical lint-gated), suite counted from its own `Test Completed` lines.
- The four carousel tests must appear and pass; their per-test sabotage recipes are in the file's
  comments (lane did not execute them — the merged build lane must prove at least the roster
  recipe: remove one `{ TEXT("Carousel_...") }` row → its named test red).
- `GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup` (D2) must appear and pass.
- Editor wave E8 (canonical ingest, tiers=both) accepts `present=3/3` afterwards.
