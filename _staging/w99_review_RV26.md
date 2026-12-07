# w99 / RV26 — fresh-eyes review: cutscene, subtitle and dawn-gate automation tests

**Lane:** read-only. No source file was edited, deleted, renamed or created. This report is the only file written.
**Date:** 2026-12-06.
**Engine authority:** `E:\fortnite\UE_5.9` (UE 5.9 Preview 2), read this session — not inherited from the 5.8 notes in `AGENTS.md`.
**Run evidence:** `_staging\testrun_w98b_nullrhi.log` (2026-11-08; the 262 found / 261 Success / 1 intentional Fail run recorded in `AGENTS.md` §4).

**Reviewed in full, every line, this session**
- `Source\GrandpaNight\Tests\GNCutsceneEndpointTests.cpp` (1568 lines, 10 tests)
- `Source\GrandpaNight\Tests\GNSubtitleTests.cpp` (1076 lines)
- `Source\GrandpaNight\Tests\GNDawnGateTests.cpp` (559 lines)

**Production subjects cross-read only to test the tests**
`GNCutsceneEndpoint.{h,cpp}`, `GNCutsceneReceiver.{h,cpp}`, `GNVoiceSubsystem.{h,cpp}`, `GrandpaNightGameMode.cpp` (BeginPlay, Tick, dawn gate, terminal log), `GNTestAccessors.h`, `GNTerminalStateTests.cpp` and `GameplayHomeTests.cpp` (sibling fixtures), `CutsceneScripts\*.json`, `Audio\Voice\subtitles.json`.

## Verdict

| # | Severity | Finding |
|---|---|---|
| 01 | Medium | `VoiceLinesResolve`'s hardcoded key oracle is stale: CS_03_Dawn names `grandma_03`, which the test never checks |
| 02 | Medium | The dawn-gate fixture never dispatches `GameMode::BeginPlay`; three comments claim it does |
| 03 | Medium | `ActuallyPlays` pins its own fixture limitation as a success criterion, so fixing the fixture turns the test red |
| 04 | Medium | Production mirror clamp compares seconds against frame numbers; the test relies on that clamp and cites the wrong lines |
| 05 | Low | `MissingSequenceIsLoud` promises a refusal-reason round trip it never asserts, and the product leaves the reason set |
| 06 | Low | `DoubleFireGuardIsExact`'s failure message advises a fix that silently drops unbound keys under partial engine binding |
| 07 | Low | Fixture teardown skips `UWorld::EndPlay` (both files) and `UGameInstance::Shutdown` (`ActuallyPlays` only) |
| 08 | Low | `SubtitleWindowWithinAudio`'s measured claim (0.5 ms, LONG on 22 of 44) is contradicted by its own run output (0.000/0.000) |
| 09 | Low | `SetLanguageFlipsResolutionAndIsIdempotent` cannot exercise the early-out it claims to test |
| 10 | Low | `CameraCutsAreBound` still says "EXPECTED TO BE RED" while the same run is green with cuts on all three assets |
| 11 | Low | The dawn fixture's `Skip()` returns `true`, so an unexecuted contract reports `Result={Success}` with only a warning |
| 12 | Low | Stale `file:line` citations that land on unrelated code (five verified corrections) |

---

### RV26-01 — MEDIUM — `VoiceLinesResolve`'s hardcoded key oracle is stale: CS_03_Dawn names `grandma_03`, which the test never checks

**Lines re-read this session:** `GNCutsceneEndpointTests.cpp:1011-1019` (the stated contract and the 2026-10-01 measurement), `:1087-1091` (`AuthoredKeys`), `:1153-1180` (the loop that consumes only those eight strings).

**What it does.** The test loads `Audio/Voice/subtitles.json` and, for eight keys hardcoded in the source, asserts that exactly one `EGNVoiceLineId` resolves to that key in Russian and in English. It never opens the three `.uasset` files or the baked `CutsceneScripts/*.json` tables, so the "keys the assets actually name" list is a hand-maintained copy of asset data.

**The oracle has already drifted.** `CutsceneScripts\CS_03_Dawn.json` — committed `45d86e3` on 2026-10-26, generated from `CS_03_Dawn.uasset` (mtime 2026-10-17 15:14:36, 19 283 B) — declares `event_keys: 7` and, at index 1, `Action: PlayVoiceLine`, `LineId: grandma_03`, `frame: 19200`, `time_seconds: 0.8` (`CS_03_Dawn.json:7`, `:20-30`). `grandma_03` is in the manifest (`Audio\Voice\subtitles.json:183-184`) and in the enum (`GNVoiceSubsystem.h:62` `Grandma03`), so the shipped state works — but the test's list of eight (`grandpa_01/02`, `ignat_02/03/05/08`, `grandpa_04`, `grandpa_08`) does not contain it. The asset string is also present in `CS_03_Dawn.uasset` (byte scan, 1 hit), though the script table is the trustworthy proof because the project has already been burned by name-table hits (`AGENTS.md` §4 Cutscenes row, `8bd1597`).

**Concrete failure.** Re-author any cutscene to name a `PlayVoiceLine` key that is not one of the eight — e.g. a new `grandma_05`, or a typo — and the runtime refuses it at `GNCutsceneReceiver.cpp:503` (`reason=not-a-voice-line-id`) while this test stays green, because the key is not in `AuthoredKeys` and the loop never looks at it. This is exactly the failure the test's own comment says it catches (`:1011-1014`). The broader `AllFortyFourIdsResolve` test (`GNSubtitleTests.cpp:517-563`) cannot catch it: it proves the manifest's 22 ids resolve, not that the sequences ask for keys that exist.

**Fix.** Derive the key set from the assets at test time. The test is `EditorContext`, so it can read each sequence's `PayloadVariables`; alternatively read the three baked `CutsceneScripts/*.json` tables (the cooked route). Assert every `PlayVoiceLine` `LineId` across all three assets resolves to exactly one id, in both languages. Delete the hardcoded list — it is the same "second hand-written copy" defect the project fixed for the controls legend (`AGENTS.md` §4 Settings menu row, `6ce7e02`).

**Confidence:** High. The current asset content and the test's list were both re-read this session and are unambiguously different.

---

### RV26-02 — MEDIUM — The dawn-gate fixture never dispatches `GameMode::BeginPlay`; three comments claim it does

**Lines re-read this session:** `GNDawnGateTests.cpp:150-155` (comment: "`World->SetBegunPlay(true)` AFTER the game mode is spawned, because `AActor::PostActorConstruction` gates BeginPlay on `World->HasBegunPlay()`"), `:215-222` (comment: "The fixture therefore calls `SetBegunPlay` in its constructor"), `:357-367` (`GameMode = World->SpawnActor<...>` at `:359`, then `World->SetBegunPlay(true)` at `:367`).

**Engine authority (UE 5.9, read this session).**
- `Actor.cpp:4546`: `bool bRunBeginPlay = !bDeferBeginPlayAndUpdateOverlaps && (BeginPlayCallDepth > 0 || World->HasBegunPlay());` — a spawn while `HasBegunPlay()` is false does not dispatch `BeginPlay` (`:4563` is the dispatch).
- `World.cpp:4947-4959`: `SetBegunPlay` only assigns `bBegunPlay` and broadcasts `OnBeginPlay`. It does not iterate actors.
- `WorldSettings.cpp:336-350`: `AWorldSettings::NotifyBeginPlay` is what iterates actors and calls `DispatchBeginPlay` (`:347`), then `World->SetBegunPlay(true)` (`:350`). `NotifyBeginPlay` is reached from `AGameModeBase::StartPlay` (`GameModeBase.cpp:204`), which `UWorld::BeginPlay` calls at `World.cpp:6173-6176`.

So spawning the game mode before `SetBegunPlay` produces the one order that never dispatches its `BeginPlay`. The sibling fixture does the opposite and says why: `GNTerminalStateTests.cpp:728` calls `SetBegunPlay(true)`, `:824` spawns the game mode, and `:874-880` records that BeginPlay runs at `SpawnActor` because the world had already begun play. The dawn comment cites `GNTerminalStateTests.cpp:705-714`, which is not that code (see finding 12).

**Log corroboration.** `GrandpaNightGameMode::BeginPlay` unconditionally calls `SpawnThreat()` (`GrandpaNightGameMode.cpp:666`) and `SpawnCutsceneEndpoint()` (`:695`). The dawn test runs in the band `testrun_w98b_nullrhi.log:4700-4814`, and that band contains **zero** `cutscene endpoint BEGIN` / `SPAWNED` lines, while the endpoint prints that pair for other worlds at `:4480-4481`, `:4525-4526`, `:4679-4680`, and dozens of later lines. The fixture's worlds (`World_15`, `World_16`, `World_17`) never saw a game-mode BeginPlay.

**Concrete failure.** The dawn gate is currently tested on a pre-BeginPlay game mode. Today's three assertions still hold because the fixture latches `PlayerCharacter` through `FGNGameModeTestAccessor` (`GNDawnGateTests.cpp:244`) and calls `Tick` directly (`:249-255`), so the gate inputs it reads are present. But the fixture's documented contract is false, and anything `BeginPlay` initialises (the real player latch at `GrandpaNightGameMode.cpp:665`, the threat, the endpoint, the menu, the audio director) is absent. A future change that moves a dawn-gate input into `BeginPlay` would be silently untested while this fixture reports Success — the exact "reading pre-BeginPlay state silently" trap the comment at `:150-155` says it is avoiding.

**Fix.** Move `World->SetBegunPlay(true)` before `SpawnActor<AGrandpaNightGameMode>` (the `GNTerminalStateTests` order). The fixture already anticipates BeginPlay logging by calling `ClearTerminalAuditLog()` at `:379`, after `Build()` returns, so the audit counts stay clean. If the current order is deliberate, state that the fixture is pre-BeginPlay and delete both comments claiming otherwise.

**Confidence:** High on the mechanism (engine source plus the missing log lines). Medium on impact: the current gate assertions do not depend on BeginPlay.

---

### RV26-03 — MEDIUM — `ActuallyPlays` pins its own fixture limitation as a success criterion, so fixing the fixture turns the test red

**Lines re-read this session:** `GNCutsceneEndpointTests.cpp:1506-1512` ("Measured: event_keys=7, mirrored_events=0, still playing after 240 ticks — a player sitting at frame zero"), `:1538-1541` ("neither the mirror nor the end-of-sequence could be observed here"), `:1559-1563` (final assertion `(Sequence != nullptr) && bStarted && Endpoint->IsPlaying()`).

**The measurement is stale and the assertion is backwards.** The same run logs `CS_01_Gate: event_keys=7 mirrored_events=1 playing_after=1` (`testrun_w98b_nullrhi.log:4123`), and `:4122` shows the mirrored t=0 payload was actually handled — `cutscene input lock refused reason=no-player-controller` — so the frame-zero mirror **is** observed headlessly. `mirrored_events=0` and "neither the mirror … could be observed" are no longer true.

The final `Endpoint->IsPlaying()` conjunct asserts that the sequence player **did not advance** in 240 ticks. That says nothing about the chain `world -> load -> Play`, which `Sequence != nullptr`, `bStarted`, and `Endpoint->ActiveCutsceneName == Cutscene` already cover. Its only effect is to require the fixture to stay broken: if a future change makes the synthesized world drive the sequence player (the improvement the comment at `:1506-1512` says is impossible), the cutscene finishes, the loop at `:1482-1489` breaks, `IsPlaying()` is false, and the test fails — punishing the fix and demanding the defect.

**Concrete failure.** Any change that advances `ULevelSequencePlayer` in this fixture — an engine tick-routing change, a different GameInstance setup, a future world type — turns a correct product into a red test with the message "the sequence resolved and started …", which does not describe what broke.

**Fix.** Drop `Endpoint->IsPlaying()` from the final `TestTrue`. Keep the start-of-test `IsPlaying()` assertion at `:1468-1470` (that one checks "started, not already finished"). Report `MirroredEventCount` as `AddInfo` (as now), or assert `Mirrored >= 1` for the t=0 key only if that fixture guarantee is documented. Update the two stale comments to the measured `mirrored_events=1`.

**Confidence:** High. The assertion and the log line are both from this session.

---

### RV26-04 — MEDIUM — Production mirror clamp compares seconds against frame numbers; the test relies on that clamp and cites the wrong lines

**Test lines re-read this session:** `GNCutsceneEndpointTests.cpp:813-818` — a row asserting a negative key fires, with the explanation "the clamp is what makes it harmless: MirrorEventsInWindow clamps every key into the playback range BEFORE the predicate (`GNCutsceneEndpoint.cpp:702-704`), and a range cannot start below zero."

**Production lines re-read this session:** `GNCutsceneEndpoint.cpp:945-946` (`Range = Asset->GetMovieScene()->GetPlaybackRange()` — `TRange<FFrameNumber>` at tick resolution; `TickRate = GetTickResolution()`), `:988` (`KeySeconds = Times[Index].Value / FramesPerSecond`, correctly seconds), `:996-998`:

```cpp
const double ClampedKey = FMath::Clamp(KeySeconds,
    static_cast<double>(Range.GetLowerBound().GetValue().Value),
    static_cast<double>(Range.GetUpperBound().GetValue().Value));
```

`KeySeconds` is **seconds**; both clamp bounds are **raw frame numbers**. For the shipped assets the tick resolution is 24000 (the baked table's `frame: 19200` equals `time_seconds: 0.8`), so a 0-based playback range gives an upper bound in the hundreds of thousands: the clamp is a no-op for every in-range key, and a negative key is clamped to 0.0 only because frame 0 happens to equal second 0.

**Concrete failure.** A sequence whose playback range starts at a non-zero frame — legal, and common when a sequence carries a start offset — clamps a t=0 key up to that frame number. `Clamp(0.0, 24, 120024) = 24`, and 24 is then compared as **24 seconds** against the first window (`(-1e9, ~0.016]`), so the key is dropped. That reintroduces `event_index=0 / SetGameplayFlag GN_InputLocked`, the exact defect `MirrorWindowAdmitsTheFrameZeroKey` declares fixed. The test cannot see it because it asserts `KeyFallsInMirrorWindow`, not the clamp that feeds it.

**Fix.** Divide both bounds by `FramesPerSecond` before the clamp. Correct the citation: the clamp is at `GNCutsceneEndpoint.cpp:996-998`; `:702-704` is the sequence-player/receiver handoff.

**Confidence:** High on the unit mismatch. Medium on current impact: the three shipped playback ranges' start frames are UNVERIFIED this session (no editor), and a 0-based range makes the bug latent. The asset data proves tick resolution 24000, which makes the upper half of the clamp a guaranteed no-op.

---

### RV26-05 — LOW — `MissingSequenceIsLoud` promises a refusal-reason round trip it never asserts, and the product leaves the reason set

**Lines re-read this session:** `GNCutsceneEndpointTests.cpp:675-679` — the comment "the reason must be CLEARED by a refused call, not accumulate. A stale reason from a previous failure is how a later success is misread as a failure", immediately followed by `TestTrue("StopCutscene on nothing playing returns false", !Endpoint->StopCutscene());`.

**Production lines re-read this session:** `GNCutsceneEndpoint.cpp:611` (`LastRefusalReason.Reset()` at the top of `PlayCutsceneByName`), `:821-836` (`StopCutscene` — returns false on `!bPlaying` and never touches `LastRefusalReason`).

**Concrete failure.** After the two refusals at `:663-673`, `LastRefusalReason` is `"no-world"`. `StopCutscene()` returns false and leaves it `"no-world"`. The test asserts only the bool, so a stale reason survives the stop and every assertion is green. The comment's sentence is also self-contradictory: a refused call **sets** the reason; it cannot clear it. The missing assertion is the one that would have exposed the product behaviour.

**Fix.** Decide the contract — either `StopCutscene` clears `LastRefusalReason`, or the comment says the reason is cleared by the next `PlayCutsceneByName` entry (`:611`) — then assert it. Otherwise delete the comment; a promise with no assertion is the same trap the file documents at `:1124-1128`.

**Confidence:** High.

---

### RV26-06 — LOW — `DoubleFireGuardIsExact`'s failure message advises a fix that silently drops unbound keys under partial engine binding

**Lines re-read this session:** `GNCutsceneEndpointTests.cpp:724-739` — the comment and the `AddInfo` both say that if `TotalBound` is no longer 0, "`bMirrorEventPayloads` must go false per actor".

**Production lines re-read this session:** `GNCutsceneEndpoint.cpp:971-980` (the per-key guard skips only keys whose `Ptrs.Function != nullptr`, precisely so mixed mode is safe), `:843` (the plan log names the mixed driver), `:723-736` (mirror off **with zero bound** is refused as `no-payload-route`). The engine's `MovieSceneEventTriggerSection.cpp:43-46` returns silently when `Ptrs.Function` is null — the code quotes this at `:971-973`.

**Concrete failure.** An author binds one event endpoint in Sequencer. `TotalBound` becomes 1, this test goes red, and the operator follows its instruction and sets `bMirrorEventPayloads=false`. The mirror then stops, the engine fires the one bound key, and every **unbound** key — including `event_index=0 GN_InputLocked`, the key this whole class exists to protect — is dropped with no error. The correct response to a partial binding is to keep the mirror on: the per-key guard skips the bound keys and mirrors the rest (`driver=mixed`). Mirror-off is correct only when **every** key is bound.

**Fix.** Reword both messages: "if `TotalBound` equals `TotalKeys`, set `bMirrorEventPayloads=false`; if it is smaller, keep it true — the per-key guard handles the mix." Ideally assert the relationship rather than only `TotalBound == 0`.

**Confidence:** High.

---

### RV26-07 — LOW — Fixture teardown skips `UWorld::EndPlay` (both files) and `UGameInstance::Shutdown` (`ActuallyPlays` only)

**Lines re-read this session:** `GNCutsceneEndpointTests.cpp:1387-1425` (`FWorldCleanup`: manual `RouteEndPlay` per actor, `DestroyWorld`, `DestroyWorldContext`, `RemoveFromRoot` on world and GameInstance — **no `GameInstance->Shutdown()`**, no `World->EndPlay`); `GNDawnGateTests.cpp:262-274` (same manual loop, but `GameInstance->Shutdown()` first, with the comment that skipping it "would leave those alive until the next GC — a cross-test leak a pool invites").

**Engine authority (read this session).** `World.cpp:6191-6218` — `UWorld::EndPlay` is what routes EndPlay to actors, calls `OnWorldEndPlay` on every `UWorldSubsystem` (`:6210-6213`), and calls `SetBegunPlay(false)` (`:6215`). `World.cpp:6236-6238` — `CleanupWorld` warns "missing call to EndPlay" whenever `HasBegunPlay()` is still true. The run carries that warning for `World_2` (the `ActuallyPlays` world) at `:4117`, and for the dawn worlds `World_15/16/17` at `:4735`, `:4775`, `:4811`.

**Concrete failure.** Every `UWorldSubsystem` in these worlds misses `OnWorldEndPlay`, and `ActuallyPlays` also destroys the world before shutting down the game instance whose `Init()` created the `UGameInstanceSubsystem` collection (`GNMenuSystem`, `UGNAudioDirector`). That is the cross-test leak the dawn fixture's own comment describes, and the engine logs the missing world EndPlay on every teardown. This is a project-wide fixture pattern, not unique to these files, but both lane fixtures exhibit it.

**Fix.** Replace the hand-rolled actor loop with `World->EndPlay(EEndPlayReason::LevelTransition)` before `DestroyWorld` — it already routes actor EndPlay, calls `OnWorldEndPlay`, and clears `bBegunPlay`, which also silences the engine warning. In `ActuallyPlays`, call `GameInstance->Shutdown()` before the world teardown, as `GNDawnGateTests.cpp:271` does.

**Confidence:** High on the mechanism and the asymmetry. Medium on observable impact (GC-timing dependent).

---

### RV26-08 — LOW — `SubtitleWindowWithinAudio`'s measured claim is contradicted by its own run output

**Lines re-read this session:** `GNSubtitleTests.cpp:736-748` — "Measured against the 44 real files the worst deviation is 0.5 ms and the manifest sits LONG — subtitle over audio — on exactly 22 of the 44"; assertion at `:800-801`.

**Run output:** `testrun_w98b_nullrhi.log:4045` — `voice test window-delta worst_over= +0.000000 s worst_under= 0.000000 s tolerance=0.001000 s`. The Beta 1 conform (`AGENTS.md` §6 item 7, `_staging\w49_voice_conform.py`) rewrote every delivered file to `round(dur × 48000)` frames, so the 0.5 ms / 22-of-44 state no longer exists.

**Concrete failure.** None in the product — the 1 ms bound is still correct (2× the manifest's 0.5 ms quantization). The comment, however, presents a measurement that the same test now falsifies. A maintainer reading it could reintroduce a "±0.5 ms rounding" tolerance rationale, or treat a future 0.5 ms drift as normal when the current baseline is 0.000.

**Fix.** Replace the measured sentence with the current output, or remove the numbers and keep only the tolerance derivation.

**Confidence:** High.

---

### RV26-09 — LOW — `SetLanguageFlipsResolutionAndIsIdempotent` cannot exercise the early-out it claims to test

**Lines re-read this session:** `GNSubtitleTests.cpp:869-877` — "IDEMPOTENT. The second call must be a no-op. It matters because SetLanguage restarts a live line, so a redundant call is an audible stutter — the early-out is what stops it", followed by two assertions on `GetLanguage()` and `ResolveVoiceFile()`.

**Production lines re-read this session:** `GNVoiceSubsystem.cpp:271-307` — the early-out is `:273-280` (`if (Language == NewLang) return;`), and the restart branch is `:301-306`, gated on `ActiveLineId != EGNVoiceLineId::None`. A worldless subsystem built by `MakeWorldlessSubsystem()` never starts a line, so `ActiveLineId` is `None` and the restart branch never runs.

**Concrete failure.** Delete lines 273-280 entirely. `SetLanguage(English)` on an already-English subsystem then assigns the same value, re-persists it, logs, and (with no active line) does nothing else. `GetLanguage()` and `ResolveVoiceFile()` are unchanged, so every assertion at `:872-877` passes. The audible-stutter contract the test's name and comment describe is untested; the assertions are trivially true of any implementation that stores the language.

**Fix.** Either drive a live line (needs a world/tick and a real voice start) and assert it restarts exactly once, or narrow the test name and comment to what it can see: "resolution follows the language; a repeated call leaves the value unchanged."

**Confidence:** High.

---

### RV26-10 — LOW — `CameraCutsAreBound` still says "EXPECTED TO BE RED" while the same run is green with cuts on all three assets

**Lines re-read this session:** `GNCutsceneEndpointTests.cpp:373-374` — "This assertion is therefore EXPECTED TO BE RED until author_cutscenes.py re-authors the three assets with a camera cut track. That red is the receipt, not a regression."

**Run output:** `testrun_w98b_nullrhi.log:4142-4144` — each of `CS_01_Gate`, `CS_02_Factory`, `CS_03_Dawn` reports `tracks=1 cut_tracks=1 … event_tracks=1 counted_cuts=1`; `:4145` — `camera cuts across the three assets: sections=3 bound=3`. The test is Success.

**Concrete failure.** A future genuine red in this test — a broken binding, a removed cut track — can be dismissed by the next reader as "the expected red the comment describes". The file itself documents this failure mode at `:347-372` ("a test written to catch a missing feature was green over the missing feature"); the stale expectation is the same disease in the other direction.

**Fix.** Delete the sentence or replace it with the measured state ("green since the 2026-10 re-authoring; `sections=3 bound=3` in `testrun_w98b_nullrhi.log:4145`").

**Confidence:** High.

---

### RV26-11 — LOW — The dawn fixture's `Skip()` returns `true`, so an unexecuted contract reports `Result={Success}` with only a warning

**Lines re-read this session:** `GNDawnGateTests.cpp:169-195` — the comment says "An assertion that cannot run must be reported as NOT RUN, not as a pass", and the body does `Test.AddWarning(FString::Printf(TEXT("CONTRACT NOT EXERCISED (this is not a pass): …"))); return true;`.

**Mechanism, measured.** `run_suite.ps1:167-168` counts `Test Completed` lines with `Result={Success}`; warnings are not part of that token. The run proves it: `CoverageNeedsTheLevel` reports `Result={Success}` at `testrun_w98b_nullrhi.log:6858` while emitting `CONTRACT NOT EXERCISED (this is not a pass)` at `:6860`.

**Concrete failure.** If `CreateWorld` or `SpawnActor<AGrandpaNightGameMode>` fails in a population (no `GEngine`, transient package unavailable, a future engine change), each dawn block returns `Skip()` and the suite reports three more Success verdicts. A tally-only gate reads green; only a human grepping `CONTRACT NOT EXERCISED` sees it. This is the project's established `SkipWithReason` convention and simple automation tests have no skip verdict, so the code change is not obvious — but the comment's "NOT RUN, not a pass" is not what the mechanism delivers, and the fixture should not claim otherwise.

**Fix.** Keep the warning (it is the best available signal), but state the limitation in the comment and make the tally warn-aware: fail the run script if any `CONTRACT NOT EXERCISED` line is present, or count those tests separately in the report.

**Confidence:** High on the mechanism; Low severity by design.

---

### RV26-12 — LOW — Stale `file:line` citations that land on unrelated code

**Lines re-read this session, with the code they actually point at:**

| Citation in a lane file | Actual code it names | Correct pointer |
|---|---|---|
| `GNCutsceneEndpointTests.cpp:1012` cites `GNCutsceneReceiver.cpp:423-434` for `not-a-voice-line-id` | `:423-434` is the `SetGameplayFlag` `Value` parser (`unparseable-Value`) | `:495-505`, refusal log at `:503` |
| `GNDawnGateTests.cpp:150-155` cites `GNTerminalStateTests.cpp:705-714` for the BeginPlay order | `SetBegunPlay` is at `:728`; the explanatory comment is `:726-727`; the spawn is `:824` | `GNTerminalStateTests.cpp:726-728`, `:824` |
| `GNDawnGateTests.cpp:217` cites `GrandpaNightGameMode.cpp:242` for the `PlayerCharacter` latch | `:242` is a chase-height comment | latch `:665`, inside `BeginPlay` at `:661` |
| `GNCutsceneEndpointTests.cpp:753-754` and `:878-882` cite `GNCutsceneEndpoint.cpp:391` / `:395` for `To` and `From := To` | `Tick` is at `:510-586` | `Now` at `:571`, `MirroredUpToSeconds = Now` at `:575` |
| `GNCutsceneEndpointTests.cpp:1382` cites `Actor.cpp:4509` for the BeginPlay gate | UE 5.9 `Actor.cpp:4546` is the gate (`:4563` dispatches) | `Actor.cpp:4546-4563` |

The clamp citation at `:817` is covered in finding 04.

**Concrete failure.** A reader who follows a wrong pointer finds unrelated code. The project's own fourth truth pass (`AGENTS.md`, 2026-10-05 banner) records that this is the defect class that matters most — "a wrong pointer is worse than a wrong number, because it *looks* like evidence". Each of these was re-read this session; the corrected lines are above.

**Fix.** Re-point the five citations. Where the pointer is load-bearing to the test's reasoning (the receiver refusal and the clamp), re-read the line before committing the fix.

**Confidence:** High.

---

## Checked and found sound (not findings)

- **The half-open mirror predicate and the 240-tick walk are arithmetically correct.** `KeyFallsInMirrorWindow(From, To, Key) = Key > From && Key <= To` is the same function the product calls (`GNCutsceneEndpoint.cpp:851-863`). The walk at `GNCutsceneEndpointTests.cpp:871-923` dispatches each of the seven keys exactly once, and the old-seed control at `:925-` is correctly asserted to dispatch six — so the test is a real regression test for the seed fix, not a tautology.
- **The camera-cut counters are per-asset, not cumulative.** The concern that `EventTrackCount`/`CutTrackCount` accumulate across the loop does not hold: the gauge declarations sit inside the loop body, and the run prints `event_tracks=1` for each of the three assets (`testrun_w98b_nullrhi.log:4142-4144`). I checked the braces and the log before dismissing this.
- **The subtitle tolerance arithmetic is correct.** `ManifestQuantumSeconds = 0.001` with a 3-decimal manifest field means a maximum ±0.5 ms representation error; a 1 ms bound is 2× that. The measured duration is `Pcm.Num() / (2.0 * Rate)`, which assumes 16-bit mono; `AllFilesArePcm16Mono48k` (`GNSubtitleTests.cpp:654-`) independently enforces that format, so the assumption is guarded in-suite.
- **The dawn blocks' three verdicts are not vacuous.** Block A (pawn below the kill plane) and Block B (no pawn) both assert `state=Lose` with the specific `dawn_gate_<reason>` trigger, and Block C asserts `state=Win` with `trigger=dawn_timer`; the run shows the three distinct log lines (`testrun_w98b_nullrhi.log:4700-4814`). The `CountTerminalAuditContaining(" state=Win")` token's leading space correctly avoids matching `current_state=`.
- **`RuEnMappingIsBijectiveAndTotal`'s empty-resolution hole is closed elsewhere.** `KeyOf("")` could add `""` to both key sets and keep their sizes equal, but `AllFortyFourIdsResolve` (`GNSubtitleTests.cpp:517-563`) asserts every id resolves in both languages to a file that exists, so a missing row cannot pass the suite.
- **`LoadPcmFromDisk`'s mono assumption is enforced before the window test uses it**, and the file-format test reads all 44 files, not a sample.

## Coverage statement

Every line of the three lane files was read this session, plus the production code each test claims to police and the engine lifecycle code the fixtures depend on. Findings are limited to defects I could name with a concrete failure scenario and a re-read citation; arithmetic and predicate suspicions that did not survive verification are recorded above rather than reported as issues.

**Found 12 issue(s).**

**Report:** `E:\GNight\_staging\w99_review_RV26.md`
