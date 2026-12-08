# w20 D2 — apply-ready patches (staged, not applied)

Lane: w20-d2-patch, 2026-12-09. Read-only against the live tree: **no `Source/` edit was made**
(end-state proof in §6). The two patches were generated in a scratch git repo seeded with
byte-identical copies of the base files, so the hunks are produced by `git diff`, not hand-typed.

Fix design and its engine evidence: `_staging/roadmap/w20_d2_prep.md` (accepted).

## 1. Deliverables

| File | Bytes | sha256 |
|---|---|---|
| `01_worldcleanup.patch` (fix, `GNAudioDirector.cpp` + `.h`) | 5 983 | `a1d5904645da3a6666e2302b631e34d8993fa2482131bf0c91cfbafa63046bbb` |
| `02_tests.patch` (new `Tests/GNAudioWorldCleanupTests.cpp`) | 12 618 | `9fb4fc742c4148bb8f10e8a1738c447dc9689ba0b9c7b38dcf0d715cfb36b9ec` |
| `GNAudioWorldCleanupTests.cpp` (plain copy of the same file, for review) | 12 046 | `b9d4d2fd244ca4f2bebc51f5a82aa25592087837022aff3a24cd05be8f171f39` |

## 2. Base state (measured this session)

HEAD `58cd0f6`. Both target files `git status --porcelain` = empty at generation time.

| File | Bytes | mtime | sha256 |
|---|---|---|---|
| `Source/GrandpaNight/GNAudioDirector.cpp` | 155 703 | 2026-12-08 01:49 | `d8e7c80c65aac06a72286b259c6be50414e17da1e6981d89dfb2ed784538a80b` |
| `Source/GrandpaNight/GNAudioDirector.h` | 72 861 | 2026-12-07 20:58 | `ce993bdfc0b15c44727500424783fe2d2761e28835caf978efdcaa7f7bcd2a99` |

## 3. Apply order

Per the w20 lead: `01_worldcleanup.patch` applies **after** the carousel lane's
`_staging/roadmap/w20_carousel/01_audio_director.patch`, because both touch
`GNAudioDirector.cpp`. `02_tests.patch` adds a new file and is independent of both — it applies in
any order.

```
cd E:/GNight
git apply _staging/roadmap/w20_carousel/01_audio_director.patch   # carousel lane, if present
git apply --check _staging/roadmap/w20_d2/01_worldcleanup.patch   # must print nothing
git apply         _staging/roadmap/w20_d2/01_worldcleanup.patch
git apply         _staging/roadmap/w20_d2/02_tests.patch
```

### Composition with the carousel patch — UNVERIFIED, because that patch is not on disk

`_staging/roadmap/w20_carousel/` **does not exist** as of 2026-12-09 01:20 (checked three times:
directory absent, no `*.patch` anywhere under `_staging/roadmap`). The composition check the brief
asks for therefore **could not be run** and must be run when the carousel patch lands; a bare
`git apply --check` of my patch against today's tree is not evidence about the composed tree.

The regions my patch touches — if the carousel patch edits inside these, the overlap is real and
the order decides:

| File | Region (base line numbers) | Hunk |
|---|---|---|
| `.cpp` | 462-478 — inside `Initialize`, after `bInitialized = true;` (anchor :463) | subscription |
| `.cpp` | 508-529 — tail of `Deinitialize` (`bEarMode…` :507 to `Super::Deinitialize();` :511) | unsubscribe |
| `.cpp` | 512-585 — new `HandleWorldCleanup` inserted between `Deinitialize` and the `// Tick` banner | handler body |
| `.h` | 1345-1367 — after the `SyncMixWorld()` declaration (:1346) | handler declaration |
| `.h` | 1412-1440 — after the `MixWorld` member (:1413) | `WorldCleanupHandle` member |

`git apply` tolerates line offsets, so a carousel patch that only shifts these lines composes
fine; only edits to the same lines (or within the 3-line context around an anchor) conflict. The
carousel lane's own receipt (`_staging/roadmap/w19_carousel_cues_receipt.md`) describes cue
*candidates* and a taste decision, which suggests registry/play-path work far from these five
regions — but that is inference, not a measurement, and the check above is the measurement.

## 4. What `01_worldcleanup.patch` changes

+99 lines, 0 changes to existing lines (pure insertions, 5 hunks):

1. `.cpp` `Initialize`: subscribe `FWorldDelegates::OnWorldCleanup.AddUObject(this,
   &UGNAudioDirector::HandleWorldCleanup)`, guarded by `!WorldCleanupHandle.IsValid()`; never in
   the constructor (the CDO must register nothing — the class's own note at `.h:525-531`).
2. `.h`: `void HandleWorldCleanup(UWorld* World, bool bSessionEnded, bool bCleanupResources);`
   after `SyncMixWorld()`.
3. `.h`: `FDelegateHandle WorldCleanupHandle;` after `MixWorld` (weak-world neighbour, same
   lifetime theme).
4. `.cpp`: the handler. Destroys every pooled voice whose component belongs to the cleaned world
   — beds (`BedChannels` Incoming/Outgoing), one-shots (`OneShots`), music
   (`MusicChannel` Incoming/Outgoing) — the same sweep set `Deinitialize` uses (`:490-506`),
   reusing `DestroyVoice` (`:2088-2105`). World-filtered so a PIE world cleanup cannot silence a
   voice that lives elsewhere.
5. `.cpp` `Deinitialize`: `FWorldDelegates::OnWorldCleanup.Remove(WorldCleanupHandle)` (guarded),
   keeping the existing sweep as the final net.

Why it is correct where it runs: the broadcast is the first statement of
`UWorld::CleanupWorldInternal` (`E:\fortnite\UE_5.9\...\Engine\Private\World.cpp:6326`), while
the scene is whole; `DestroyComponent` unregisters synchronously
(`ActorComponent.cpp:2180-2183`); the validator runs at the end of the same cleanup
(`World.cpp:6496`) on `IsRegistered() && IsRenderStateCreated()` (`:6256`). Full derivation:
`w20_d2_prep.md` §2.

## 5. `02_tests.patch` — the named test

`GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup`, new file, 310 lines. Shape:

1. `FGNTestWorld` (duplicated from `GNAudioDirectorTests.cpp:899-973`, which is file-local) →
   `InitializeStandalone` → live `UGNAudioDirector` with no editor and no PIE.
2. Three `PlayOneShot` calls on distinct generated-lane ids (`Metal_Creak_01`, `Door_Swing`,
   `Bucket_Drop`) build the pool. Premise 1: at least one `UAudioComponent` outered to the
   fixture world exists. Premise 2: each is `IsRegistered() && IsRenderStateCreated()` — without
   this, "zero survivors" would be vacuous.
3. `FWorldDelegates::OnWorldCleanup.Broadcast(World, false, true)` — the production subscription
   is exercised, not the handler directly.
4. **Decisive assertion:** zero saved components satisfy the engine's predicate afterwards.
5. **Still serves:** `PlayOneShot` returns true and the registered-component count grows (a
   delta, so a bed started by an unrelated tick cannot decide it).

**Sabotage recipe.** Comment out the `AddUObject` subscription line from §4.1, rebuild, run this
test alone. Expected red, its own message: `after a world-cleanup broadcast, N pooled
UAudioComponent(s) outered to the cleaned world are still registered with render state created —
the engine's own predicate (World.cpp:6256) must be false for all of them before
ValidateComponentsRegistration runs (World.cpp:6496)`. Restore → green.

**Validator-compiled-out note.** `ValidateComponentsRegistration`'s body is `#if !WITH_EDITOR`
(`World.cpp:6248`) and the suite runs an editor binary, so the engine's own Error/ensure can never
fire in-suite. The test asserts the predicate itself on purpose; do not replace it with a log
scrape.

**Census trap.** Components are counted by `GetOuter()`, never `GetWorld()`
(`UnregisterComponent` nulls `WorldPrivate`, `ActorComponent.cpp:2155`), and held as
`TWeakObjectPtr` (`DestroyComponent` calls `MarkAsGarbage`, `:2207`).

## 6. Validation performed (and what was not)

- `git apply --check --verbose _staging/roadmap/w20_d2/01_worldcleanup.patch` → checks
  `GNAudioDirector.cpp` and `.h`, **OK** (no output beyond the two Checking lines).
- `git apply --check --verbose _staging/roadmap/w20_d2/02_tests.patch` → checks the new file,
  **OK**.
- End-state proof: `git diff --stat Source/GrandpaNight/GNAudioDirector.cpp
  Source/GrandpaNight/GNAudioDirector.h` → **empty**. The live tree was never edited.
- **No build was run by this lane** (staging only, and the build lane holds the tree). Compile
  correctness of the patch is `UNVERIFIED` until the build lane compiles; the test file mirrors
  the sibling tests' proven patterns (`TestEqual(const FString&, int32, int32)` and
  `TestTrue(const FString&, bool)` overloads verified in
  `Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h:2168`/`:2744`).

## 7. Residual acceptance (not covered by the headless test)

1. **Packaged night on `L_ParkNight`:** a world teardown (ReturnToMenu travel, exactly
   `_staging/w92_runB.log:2306→2312`) must log **0** `Found components to be incorrectly
   unregistered` lines. Pre-fix count in that log: 10 components (`:2314`). This is the only
   end-to-end proof.
2. **Multi-world cleanup:** a cleanup while voices live in a different world is `UNVERIFIED`
   (no code path creates a component in a non-current world; the handler's world filter is safe
   either way).
3. **Live audio device:** `Stop()` + `DestroyComponent()` inside the cleanup broadcast under a
   real device is `UNVERIFIED` headlessly; the packaged run in (1) covers it.

## 8. Ownership

- `Source/GrandpaNight/GNAudioDirector.{cpp,h}` and `Source/GrandpaNight/Tests/
  GNAudioWorldCleanupTests.cpp` — this fix lane only (patches here; nothing applied).
- This directory is staging. Nothing here is compiled or shipped; `GNAudioWorldCleanupTests.cpp`
  is a review copy of the file `02_tests.patch` creates.
