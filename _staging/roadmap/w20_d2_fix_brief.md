# w20 D2 fix brief — pooled audio components survive `UWorld::CleanupWorld`

**Status:** QUEUED. Do not start until the w17 merged-build lane (w-build17) has closed its
sabotage batches AND the orchestrator has committed the checkpoint. A `Source/` edit planted
mid-sabotage-sequence would be compiled into every remaining batch build; a single compile error
there stalls the whole sequence.

**Source of truth:** `_staging/roadmap/ensure_triage_2026-12-08.md` §3 D2 (:125-169). Everything
below is quoted from that report; re-measure the pointers at edit time.

## The defect

20 crash-reporter bundles (all `L_ParkNight`, 2026-10-31 .. 2026-11-15, shipped `GrandpaNight`
Development exe) carry:

```
Ensure condition failed: Errors.Len() == 0
[File:…Engine/Private/World.cpp] [Line: 6275]  (5.8; 5.9 tree: :6277)
Found components to be incorrectly unregistered: Component AudioComponent
…L_ParkNight:AudioComponent_2147481835 (Outer: World …L_ParkNight) still registered and
renderstate created after world cleanup.
```

Bracket lines: `_staging/w92_runB.log:2312` `UWorld::CleanupWorld for L_ParkNight` →
`:2314` the ensure → `:2331-2333` handled. The runs continue afterwards (log noise + stale
component/renderstate across teardown; **low severity**, class (c) product).

## The cause in current source (quoted, re-measure)

- `UGNAudioDirector` is a `UGameInstanceSubsystem` (`Source/GrandpaNight/GNAudioDirector.h:542`),
  so it outlives any world.
- Pooled components are created with the **World as outer**:
  `GNAudioDirector.cpp:2213` `Voice.Component = NewObject<UAudioComponent>(World);` with
  `bAutoDestroy = false` (`:2216`).
- The ring is torn down only in `Deinitialize()` (`:478-512`), which runs at GameInstance
  shutdown, not at world cleanup.
- `DestroyVoice` (`:2088-2105`) does `Stop()` + `DestroyComponent()`, but nothing subscribes to
  `FWorldDelegates::OnWorldCleanup` — that symbol appears **0 times** in the file.

## Fix, two candidate shapes (pick one, justify it in the receipt)

1. **Outer the components to the subsystem** (`this`) instead of the World, keeping the ring
   across worlds. Check every consumer of `Voice.Component->GetWorld()` still behaves (a
   subsystem-outed UAudioComponent still resolves its world from the active one — verify, do not
   assume).
2. **Subscribe to `FWorldDelegates::OnWorldCleanup`** and call `DestroyVoice` for every pooled
   voice when the cleaned world == the voice's outer world; keep `Deinitialize()`'s sweep as the
   final net. This is the triage report's own named fix site.

Bias: option 2 is the smaller behavioural change (the pool is rebuilt lazily after travel);
option 1 changes the lifetime model. Choose by evidence, not preference.

## Proof obligations (this lane's whole point)

1. A headless test that reproduces the contract without a live world teardown being needed — e.g.
   assert that after a simulated cleanup broadcast for the owner world, every pooled component is
   either destroyed or re-outed, and the director still serves a voice afterwards. Name it
   `GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup`. It must be **sabotage-proven**: revert the
   fix's one decisive line, show the named test red with its own message, restore, show green.
2. A full build + suite: the final counts from the run's own `Test Completed` lines; both
   populations only if the wave's runner convention requires it.
3. If a real packaged night can be driven on `L_ParkNight` afterwards, the acceptance line is a
   WORLD TEARDOWN with **0** `Found components to be incorrectly unregistered` lines. If that run
   is not available in this wave, say so and leave it as the residual.

## Hard rules

- `Source/GrandpaNight/GNAudioDirector.*` and the new test file only. Never touch files owned by
  other lanes. The header may be extended, never broken (AGENTS §2.6).
- Build via the canonical `.buildfix/build-msvc.ps1` (lint + UBT); szabotage builds via the
  lint-free script; kill → build → relaunch ordering irrelevant here (no editor in this lane).
- Bound every command; the build is detached `Start-Process` with a polled log.
- No commit. The orchestrator commits after verifying the receipt.
