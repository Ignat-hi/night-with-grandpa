# RV04 — code review of `GrandpaNightGameMode.cpp` / `.h`

- Lane: RV04, read-only. No source file was edited, renamed or deleted. This report is the only file created.
- Date: 2026-12-06.
- Files read end-to-end this session: `Source/GrandpaNight/GrandpaNightGameMode.cpp` (3417 lines), `Source/GrandpaNight/GrandpaNightGameMode.h` (1205 lines). Supporting files re-read where a finding depends on them: `Character/GNCharacter.cpp`, `GNAudioPlayMap.{h,cpp}`, `GNCutsceneEndpoint.cpp`, `GNMenuSystem.cpp`, plus engine source under `E:\fortnite\UE_5.9\Engine\Source`.
- Severity: **High** = user-visible defect on the normal path; **Medium** = outcome/evidence defect reachable through data a level is allowed to author, or a latent logic inversion; **Low** = log accuracy or documentation that asserts something false. "(latent)" = the shipped rows/levels do not currently trigger it.
- Every `file:line` below was re-read in this session. Engine source and packaged logs are cited as the outside check, per the lane brief.

## Summary

| ID | Severity | Confidence | Finding |
|---|---|---|---|
| RV04-01 | High | High | The death fade runs backwards: `StartCameraFade(1.0 -> 0.0)` starts fully black and clears to the world, and does not hold. Contradicts ui_spec §3.5 and the menu's own "world darkening" comment. |
| RV04-02 | Medium | High | Hour 0 / `HourZeroMark` is unreachable (`LastAnnouncedHour = 0` + strict `>`), and the 6:00 boundary is logged as `hour=5`. Two `hour=5` lines on every winning night; the designed 0:00 line never fires through the clock. |
| RV04-03 | Medium (latent) | High | `GetProximityTier` tests Close first while its comment says Near is tested first and claims a mis-set guard that does not exist. With `Close > Near`, the Near tier is swallowed. |
| RV04-04 | Medium (latent) | High | A chase trigger is marked fired *before* `StartChaseBeat`, which can refuse. A refused beat is lost for the rest of the night; the warning reads like a deferral. |
| RV04-05 | Medium (latent) | High (code) / Medium (reachability) | `FinishNight` does not close an active chase and does not stop a live `AGNCutsceneEndpoint`. The result page runs unpaused, so a beat overlapping the result resolves *after* the night line, with its music and event. |
| RV04-06 | Low (latent) | High (scope) / Medium (occurrence) | `CanPawnFitAt` queries only `ECC_WorldStatic`. A movable/physics blocker at a marker passes `pawn_fits=1` and then fails the real spawn — the exact no-pawn failure the function exists to prevent. |
| RV04-07 | Low | High | The nav-projection success/give-up lines report `attempts * delay`, which overstates elapsed time by one retry interval (the first attempt is immediate). |
| RV04-08 | Low | High | `expectedState=%s` is a Charge/Stalk ternary; a rule authored as Wander/Attack/Retreat is logged as Stalk. |
| RV04-09 | Low | High | The PlayerStart mechanism comment says "the engine did not prefer PlayerStart_1", contradicted by the log line quoted three lines above it and by the engine's own selection code. It also says there is no engine source on this machine. |
| RV04-10 | Low | High | "Adding a third beat is a data edit, not a code edit" is false: the same function refuses a third row and tells the reader to add a header enumerator; music and name mappings also require code. |
| RV04-11 | Low | High | "The capsule half-height is subtracted twice and cancels exactly" ignores crouch, which changes the half-height between `ChaseOrigin` capture and the check. No reachability impact at the 1960 cm gate. |

---

## RV04-01 — The death fade is inverted and does not hold

**Severity:** High. **Confidence:** High.

**Locations re-read this session**
- `Source/GrandpaNight/GrandpaNightGameMode.cpp:3145-3150` — `PlayDeathFadeToBlack` calls
  `PCM->StartCameraFade(1.0f, 0.0f, DeathFadeToBlackSeconds, FLinearColor::Black, false, false);`
  at `:3147-3148`. The comment at `:3145` claims "1.0 -> 0.0 ... from wherever the scare's red fade left the alpha".
- Call site: `CommitDeath` at `:1880-1883` (function at `:1849`), immediately before `ResolveLose` at `:1900`.
- Engine semantics: `Engine/Source/Runtime/Engine/Classes/Camera/PlayerCameraManager.h:855-865` — "FromAlpha ... 0 is fully transparent and 1 is fully opaque solid color"; "bHoldWhenFinished - True for fade to hold at the ToAlpha until explicitly stopped".
- Engine implementation: `Engine/Private/PlayerCameraManager.cpp:1390` (`FadeAlpha = FVector2D(FromAlpha, ToAlpha)` — a new fade overwrites the old alpha; it does not continue from the scare's red fade), `:983` (`FadeAmount` lerps X -> Y), `:986-990` (with `bHoldFadeWhenFinished == false`, the fade calls `StopCameraFade()` on completion), `:1410` (`StopCameraFade` sets `FadeAmount = FadeAlpha.Y`).
- Application: `Engine/Private/LocalPlayer.cpp:811-814` — the fade overlay is drawn only while `bEnableFading`; after the fade stops, no overlay is drawn at all.

**Failure scenario**
On every capture: the jumpscare's red fade completes, then `CommitDeath` starts a fade with FromAlpha 1 and ToAlpha 0. The first updated frame is already near-fully black (`FadeAmount` ~= 1), and over 1.2 s it interpolates to 0, revealing the world. When the 1.2 s ends, `StopCameraFade()` disables the overlay entirely, so the final state is a fully visible frame, not black. The intended "fade to black and hold" is therefore a one-frame black snap followed by a fade-in of the scene. The result page is already up (`FinishNight` -> `OpenNightResult` in the same frame), and its own comment says the fade runs behind the panel so the world should be **darkening** behind it (`GNMenuSystem.cpp:984-1002`, "the outcome arrives with the world darkening behind it"). The code does the opposite.

**Spec evidence**
- `Research/ui_spec_2026-09-27.md:834-837`: "fade to black over **1.2 s** ... The 1.2 s is not decoration — the jump scare ... needs a transition out, and cutting to black instantly throws it away and feels like a crash."
- `Research/ui_spec_2026-09-27.md:1398-1399` (verification checklist): "black fades in over 1.2 s; nothing else on screen".
- `GDD.md:95`: death is "тишина и «дождь продолжается» на чёрном" — on black.
- Engine lines above are the API authority for what the call actually does.

**Fix direction (not applied)**
`StartCameraFade(0.0f, 1.0f, DeathFadeToBlackSeconds, FLinearColor::Black, /*bShouldFadeAudio=*/false, /*bHoldWhenFinished=*/true)`, and replace the "from wherever the red fade left the alpha" comment, which is false because `StartCameraFade` overwrites `FadeAlpha`. Note the result page's `paused=0` design intentionally lets this fade keep running, so the direction is directly observable.

---

## RV04-02 — Hour 0 is dead and hour 6 is logged as hour 5

**Severity:** Medium. **Confidence:** High.

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:2186-2199` — `CheckHourBoundary`: `const int32 Hour = FMath::FloorToInt(CurrentGameHour); if (Hour > LastAnnouncedHour) { ... PlayNightClockBeat(Hour); }`.
- `GrandpaNightGameMode.h:1166` — `int32 LastAnnouncedHour = 0;` (no other initializer; grep of the module finds no other assignment).
- `GrandpaNightGameMode.cpp:3204-3224` — `PlayNightClockBeat`: `SafeHour = Clamp(Hour, 0, 5)`; `SafeHour == 0 ? HourZeroMark : HourMark`; the log prints `SafeHour`.
- `GrandpaNightGameMode.h:1023-1034` — "Hour 0 gets HourZeroMark (ignat_03, 'just six hours till dawn' — the one line in the pack that is about the clock)."
- `GNAudioPlayMap.cpp:129-138` — "ignat_03 ... so hour 0 gets it"; `GNAudioPlayMap.h:78` — `HourZeroMark, /**< 0:00, "just six hours till dawn". GDD.md:49. */`.
- Sole call site: grep of `Source/GrandpaNight` finds `PlayNightClockBeat` only at `.cpp:2197` and the definition; `HourZeroMark` only in `PlayNightClockBeat`, the enum, and the play-map table.

**Failure scenario (both halves, measured in a shipped packaged run)**
`_staging/w92_runE.log` is a full 360 s winning night. Its complete set of clock lines is:
- `:2038` hour=1, `:2111` hour=2, `:2177` hour=3, `:2252` hour=4, `:2315` hour=5 (`night_hours=5.000`);
- `:2380` **hour=5 again** (`night_hours=6.000`), immediately before `:2381` `night survived ... elapsed_s=359.939`.

There is no hour=0 line anywhere in the log. Two consequences:
1. The designed 0:00 mark never fires. `HourZeroMark`/`ignat_03` is currently delivered only by the intro cutscene: `_staging/w93_lure_run.log:1923-1925` shows `voice play id=ignat_03` from `cutscene mirrored ... seq='CS_01_Gate' ... t=5.000s`. On a level with no intro cutscene the line is therefore never heard; on the park it is heard only via the cutscene.
2. At 6.0 the boundary fires with `Hour = 6`, is clamped to 5 at `:3211`, and prints a second `hour=5` line for `night_hours=6.000`. A reader counting boundaries sees hour 5 twice and hour 6 not at all.

Do **not** fix this by simply initializing `LastAnnouncedHour = -1`: that makes hour 0 fire at the first unpaused tick, and the cutscene then plays the same `ignat_03` line about five seconds later. The clock row and the cutscene's event track are two owners of one line; the fix is an ownership decision (give the line to the clock and remove it from the cutscene, or keep the cutscene as the owner and retire the `HourZeroMark` row and the header claim). The clamping/logging half is separable: log the actual `Hour` (6) while choosing the cue by `SafeHour`, or log `SafeHour` with a separate `boundary_hour=` field.

**Spec evidence**
- The header and play-map lines above are the project's own design statement that hour 0 has a line.
- `GDD.md:87` / `:93` make the on-screen clock the night's progress bar; `GDD.md:49` is the play map's cited source.
- The log lines are the measurement that the design is not reachable.

---

## RV04-03 — `GetProximityTier`: code tests Close first, comment claims Near first

**Severity:** Medium (latent; both distances are `EditAnywhere`). **Confidence:** High.

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:2813-2822`:
  - comment `:2813-2814`: "Near is tested first because a sane level has Close < Near; testing Close first would let a mis-set pair (Close > Near) swallow the Near tier whole."
  - code `:2815-2818`: `if (Distance <= CloseProximityDistance) return Close;`
  - code `:2819-2822`: `if (Distance <= NearProximityDistance) return Near;`
- Defaults: `GrandpaNightGameMode.h:738` `CloseProximityDistance = 1200.0f`, `:741` `NearProximityDistance = 3600.0f`.
- Grep of `Source/GrandpaNight/Tests` finds no test for `GetProximityTier` or either distance.

**Failure scenario**
A level raises `CloseProximityDistance` above `NearProximityDistance` (both are `UPROPERTY(EditAnywhere)`). For any distance `<= Near`, the Close test at `:2815` is also true, so the function returns `Close` and the `Near` tier becomes unreachable. `RefreshProximityTier` (`:2826-2834`) then never fires `OnProximityTierChanged(Near)`, and the proximity audio/Blueprint path skips a tier. The comment describes the guard that would have prevented this ("Near is tested first") but the code does the opposite, so the next reader is told the case is handled when it is not. With the shipped pair the behavior is correct, hence latent.

**Fix direction (not applied)**
Either test Near first and return Close only inside it (`if (Distance <= NearProximityDistance) return Distance <= CloseProximityDistance ? Close : Near;`), which is what the comment says, or correct the comment and add the explicit `Close >= Near` sanitization the comment promises.

---

## RV04-04 — A refused chase trigger is consumed permanently

**Severity:** Medium (latent; `ChaseBeatRules` is data). **Confidence:** High.

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:2429-2433` — `if (CurrentGameHour >= Rule.TriggerGameHour) { ChaseBeatsFired[Index] = true; StartChaseBeat(static_cast<EGNChaseBeat>(BeatValue)); }`.
- `:2454-2460` — `if (IsChaseActive()) { UE_LOG(... "chase start REFUSED beat=%s reason=already-active activeBeat=%s"); return; }`.
- `:2440-2448` — the `Rule == nullptr` refusal also returns without opening the beat.
- `:2388-2391` — `if (ChaseBeatsFired[Index]) continue;` — there is no retry path anywhere else.
- `:2450-2453` — the comment states the intended contract as "refuses rather than replacing", i.e. protection of the running beat, not permanent cancellation of the refused one.

**Failure scenario**
`ChaseBeatRules` is `EditAnywhere` and `CheckChaseTriggers` explicitly supports trimming, reordering and extending it (`:2368-2375`). If a level puts CHASE_2's trigger inside CHASE_1's 20 s window (e.g. trigger 1.05 h while CHASE_1 opened at 1.0 h), or a single long hitch crosses both trigger hours in one Tick, the loop sets CHASE_2's fired bit and then `StartChaseBeat` refuses with `reason=already-active`. Because the bit is already set, CHASE_2 never opens later in the night, even after CHASE_1 ends. The warning reads like "not now"; the truth is "never". The same shape applies to the `no-rule-row` refusal.

**Spec evidence**
- `GDD.md:231-233` specifies both chases as night events.
- The header's `FGNChaseBeatRule` and the comment at `:2368-2375` make the table a level-authored contract; a data edit must not silently delete a beat.
- The refusal comment at `:2450-2453` documents only temporary protection.

**Fix direction (not applied)**
Make `StartChaseBeat` return success/failure and set `ChaseBeatsFired[Index] = true` only on success; leave the bit clear on a refusal so the next Tick retries. Alternatively, queue the refused beat rather than dropping it.

---

## RV04-05 — `FinishNight` leaves an active chase (and a live cutscene) running behind the result page

**Severity:** Medium (latent). **Confidence:** High on the code path, Medium on how often authored data reaches it.

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:2836-2884` — `FinishNight` sets `bNightOver`, calls `Threat->SetThreatEnabled(false)`, opens the result page, fires the Blueprint event. It does **not** call `EndChaseBeat`, does not close the sprint gate, does not stop chase music, and does not call `ClearLiveCutscene`.
- `:1613-1618` — `UpdateChase(DeltaSeconds)` is called *above* the `if (bNightOver || bNotifiedDeath) return;` early-out, so it keeps running after the night has a result.
- `:1695-1700` — `CheckChaseTriggers()` is deliberately above the dawn test "so a beat whose trigger sits near 6:00 gets its chance before the night resolves".
- `:2572-2580` — `EndChaseBeat` is the only closer; `:2588` is the only gate-closing writer besides `StartChaseBeat:2492`.
- `:2902-2914` — `ClearLiveCutscene` iterates only `AGNShotDirectorActor`. `SpawnCutsceneEndpoint` spawns `AGNCutsceneEndpoint` at `:3043-3046`; `AGNCutsceneEndpoint::StopCutscene` (`GNCutsceneEndpoint.cpp:821-834`) is called only on re-entry (`:662-665`), not on night end.
- The result page does not pause the world: `GNMenuSystem.cpp:1001-1002` requests `Pause` for every screen except `NightResult`; `_staging/w92_runE.log:2387` confirms `menu state=NightResult paused=0`.

**Failure scenario**
A level authors a beat whose trigger/duration spans 6:00 (the rules are `EditAnywhere`; the Tick ordering at `:1695-1700` deliberately allows it). On the dawn frame the win resolves while `ActiveChaseBeat != None`. `FinishNight` opens the NightResult page `paused=0` and leaves the chase open, so `UpdateChase` keeps ticking behind the page and, seconds later, resolves the beat: a `chase end ... outcome=...` line lands *after* the `night survived` line, `OnChaseBeatResolved` fires after the night's result, and `PlayChaseResolveBeat` plays chase audio over the result. If the beat was opened by a trigger at 6.0 it can even award `Escape`/`Timeout` after the night has already been won. The player's sprint gate also stays open for that interval. The reverse failure exists too: if the result screen were ever made to pause, the chase would never resolve at all, leaving the gate and music stuck.

The same block leaves a live Sequencer cutscene running: `FinishNight` does not stop `AGNCutsceneEndpoint`, so on a level where a cutscene is still playing when the night ends, its mirrored voice/flag events and receiver input lock continue behind the result page until the sequence finishes or the world tears down.

**Spec evidence**
- `FinishNight`'s own comment at `:2845-2849` describes it as "the ONE place both outcomes converge" and the first frame on which the night's result is a recorded fact; a chase outcome written after that fact contradicts the ordering.
- `GDD.md:231-233` defines the chases as bounded beats with a failure condition; they are not meant to outlive the night.
- The unpause exception is explicitly designed to let the death fade/dawn beat run (`GNMenuSystem.cpp:984-1002`), which is why the chase keeps updating.

**Fix direction (not applied)**
At the top of `FinishNight`, close any active beat with a neutral outcome (or a dedicated `NightEnded` outcome), stop the chase audio, and stop any live `AGNCutsceneEndpoint` before opening the result page. If a new outcome enum value is undesirable, `EndChaseBeat(EGNChaseOutcome::Timeout)` is at least explicit; but the result line should say the beat was ended by the night, not timed out.

---

## RV04-06 — `CanPawnFitAt` is narrower than the spawn test it stands in for

**Severity:** Low (latent; high impact if a level adds a non-static blocker). **Confidence:** High on the query scope; Medium that a shipped level contains such an actor (none does today).

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:433-478` — `CanPawnFitAt` builds `FCollisionObjectQueryParams` and calls `ObjectParams.AddObjectTypesToQuery(ECC_WorldStatic)` at `:469-470`, then `World->OverlapMultiByObjectType(...)` at `:473-475`.
- `:464-467` — the comment claims "The same question the engine asks in `SpawnDefaultPawnAtTransform`: does the pawn's capsule overlap anything at this transform? Channel ECC_Pawn against static geometry".
- `:594-598` — `bFits = CanPawnFitAt(*Start)` is the only spawnability verdict; blocked markers are skipped at `:619-622`, and if none fit the engine's pick is returned at `:636-646`.

**Engine evidence (the actual criterion)**
- `Engine/Private/Pawn.cpp:93` — `APawn::APawn()` sets `SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;` That is why the measured PlayerStart_0 spawn failed rather than always spawning.
- `Engine/Private/GameModeBase.cpp:1225-1237` — `SpawnDefaultPawnAtTransform` uses a default `FActorSpawnParameters` and `SpawnActor<APawn>`; a null result logs `Couldn't spawn Pawn`.
- `Engine/Private/GameModeBase.cpp:1116-1123` — the engine's own `ChoosePlayerStart_Implementation` tests `World->EncroachingBlockingGeometry(PawnToFit, ...)`.
- `Engine/Classes/Engine/World.h:3942-3943` — `EncroachingBlockingGeometry(const AActor* TestActor, FVector TestLocation, FRotator TestRotation, FVector* ProposedAdjustment)`; `Engine/Private/LevelActor.cpp:1290-1291` — it queries with `PrimComp->GetCollisionObjectType()` (the pawn's own object channel), blocking-only, with the shape shrunk by the encroach epsilon.

**Failure scenario**
A level places a movable prop, a Blueprint actor with collision, or a physics body over a PlayerStart. Such a component is not `ECC_WorldStatic`, so `OverlapMultiByObjectType` does not report it; `pawn_fits=1` is logged and the override selects that marker. The real spawn then runs the pawn's `AdjustIfPossibleButDontSpawnIfColliding` path against all blocking geometry and fails (or, worse, adjusts to a nearby spot). If it fails, `GetWorld()->SpawnActor` returns null, `SpawnDefaultPawnAtTransform` logs `Couldn't spawn Pawn`, and no retry occurs — the same no-pawn night that PlayerStart_0's tree produced, now with a reassuring `pawn_fits=1` in the evidence.

**Spec evidence**
- The comment's own claim ("the same question the engine asks") is the standard the code should meet; it does not.
- `AGENTS.md` §2.5 already records the corrected engine fact (`UWorld::EncroachingBlockingGeometry`, pawn's own channel), so the engine's own function is the intended comparison.
- The park's tree is `WorldStatic`, which is why the shipped fix worked; that is a property of the level, not of the query.

**Fix direction (not applied)**
Replace the hand-rolled object-type query with `World->EncroachingBlockingGeometry(PawnToFit, Start.GetActorLocation(), Start.GetActorRotation())` (negated), using the same pawn CDO the rest of the function already reads. That is the engine's criterion for both the start selection and the spawn.

---

## RV04-07 — Nav-projection elapsed time is overstated by one retry interval

**Severity:** Low (log-only). **Confidence:** High.

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:1523-1527` — `"landed on rung %d after %d attempts over %.1fs"`, elapsed `NavProjectionAttempts * ThreatNavProjectionRetryDelaySeconds`.
- `:1550-1556` — give-up line, same `attempts * delay`.
- `:1432-1437` — the initial call counts as attempt 1 and comes from `BeginPlay`, not the timer.
- `:1448-1452` — the retry timer is a looping timer at `ThreatNavProjectionRetryDelaySeconds`.
- `:1563-1567` — each retry increments `NavProjectionAttempts` before re-entering.

**Failure scenario**
Attempt 1 is immediate. Attempt 2 happens one delay later, attempt N after (N-1) delays. Landing on attempt 2 after one 1.0 s delay logs "over 2.0 s"; giving up at 10 attempts after 9 delays logs "over 10.0 s". A reader comparing the figure to the measured 12.89 s Recast tile build, or to a timeout budget, is given a number that is always one interval too large. This matters because the project treats the log as the evidence of record.

**Spec evidence**
- The comment at `:1425-1433` states the schedule precisely ("The initial call counts as attempt 1; each timer tick increments before re-entering"), which is exactly the arithmetic that contradicts the reported figure.

**Fix direction (not applied)**
Report `FMath::Max(0, NavProjectionAttempts - 1) * ThreatNavProjectionRetryDelaySeconds`, or print the two facts (`attempts=%d interval_s=%.1f`) rather than a product that was never measured.

---

## RV04-08 — `expectedState=%s` cannot represent Wander/Attack/Retreat

**Severity:** Low (log-only). **Confidence:** High.

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:2510` — `Rule->ExpectedThreatState == EGNThreatState::Charge ? TEXT("Charge") : TEXT("Stalk")`.
- `GrandpaNightGameMode.h:130-133` — `ExpectedThreatState` is a full `EGNThreatState` (`EditAnywhere`), documented as "declared, logged and asserted".
- The live-state counterpart has a complete switch: `:2299-2315` `GNChaseThreatStateName` handles Wander/Stalk/Charge/Attack/Retreat.

**Failure scenario**
A level authors `ExpectedThreatState = EGNThreatState::Attack` (or Wander/Retreat) on a beat row. The start line prints `expectedState=Stalk`, which is neither the live state nor the authored expectation. A grep for `expectedState=Stalk` then cannot distinguish the tower's real design from a mis-authored row, and the field the header says is "asserted" is being coerced.

**Spec evidence**
- The header field's own comment (`:130-133`) says the value is logged as declared.
- The sibling function at `:2299-2315` establishes the project's rule of one complete name table per enum.

**Fix direction (not applied)**
Reuse a state-name function for `EGNThreatState` (the file already has the live-threat wrapper; extract the switch or add a small overload) instead of the two-value ternary.

---

## RV04-09 — The PlayerStart "mechanism" comment contradicts its own quoted log and the engine source

**Severity:** Low (documentation; it is a focus-area explanation that would mislead the next lane). **Confidence:** High.

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:279-283` — "There is no engine source on this machine, so the mechanism behind `AGameModeBase::ChoosePlayerStart` ... is UNVERIFIED". False: the engine source is at `E:\fortnite\UE_5.9\Engine\Source` and was read for this review.
- `:315-340` — the quoted first-run evidence includes `:327` `playerstart SELECTED ... engine_would_have_picked=PlayerStart_1`, then `:329-330` the spawn collision at `PlayerStart_0`'s coordinates.
- `:334-336` — "SO THE ENGINE DID NOT PREFER PlayerStart_1, and it did not reject PlayerStart_0 for reachability, collision ordering or a score. IT COULD NOT SPAWN A PAWN THERE."

**Engine evidence**
- `Engine/Private/GameModeBase.cpp:1116-1123`: the engine calls `World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation)` and sorts starts into `UnOccupiedStartPoints` / `OccupiedStartPoints`.
- `:1126-1135`: it prefers an unoccupied start, and only falls back to an occupied one if none is unoccupied.

So the engine *did* prefer PlayerStart_1, for the recorded reason: PlayerStart_0 was encroached by the tree and landed in `OccupiedStartPoints`. The spawn collision at PlayerStart_0 happened because the project's override returned it by distance, not because the engine's pick was arbitrary. The comment tells a future reader the opposite of both its own quoted log line and the engine's behavior.

**Spec evidence**
- `AGENTS.md` §2.5 already states the corrected fact (`GameModeBase.cpp:1116-1123` demotes a start to `OccupiedStartPoints`; it is a preference flag, not a spawn block).
- The log line at `.cpp:327` is the measurement; the sentence at `:334` is the misreading.

**Fix direction (not applied)**
Rewrite the block: the engine chose PlayerStart_1 because it was the unoccupied start; the override's contribution is determinism (nearest fitting marker), the `CanPawnFitAt` guard, and the full candidate log. The "no engine source" sentence is now simply false and should be removed.

---

## RV04-10 — "A third beat is a data edit, not a code edit" is false

**Severity:** Low (documentation/design contradiction). **Confidence:** High.

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:2382-2385` — "adding a third beat is a data edit, not a code edit, and retiring one is a negative trigger hour."
- `:2408-2418` — the same function computes `BeatValue = Index + 1` and refuses anything outside `[YardSprint, TowerClimb]` with `"Add the enumerator to the header."` A third row is therefore refused until a header enumerator is added.
- `:3231-3245` — `PlayChaseMusicBeat` maps only `YardSprint -> ChaseOneStart` and `TowerClimb -> ChaseTwoStart`; a new beat gets `no-cue-for-this-beat`.
- `:2258-2264` — `GNChaseBeatName` also enumerates only the two beats.

**Failure scenario**
A designer adds a third row to `ChaseBeatRules` on the strength of the comment. At runtime the trigger is refused at `:2409-2417`, the night never opens the beat, and the log's own advice is to make a source change in the header — which is exactly what the comment said would not be needed. Even after the enumerator exists, the music cue and the stable log name require further code edits. The comment overstates the table's data-drivenness in the one function that enforces the opposite.

**Spec evidence**
- The two other call sites above are the counter-evidence in the same file.
- The guard's own warning text is the admission.

**Fix direction (not applied)**
Correct the comment to say a third beat requires an enumerator, a name row and a music-cue row, with only the trigger/duration/gates being data.

---

## RV04-11 — "The half-height cancels exactly" is not exact while crouching

**Severity:** Low (comment precision; no reachability impact). **Confidence:** High.

**Locations re-read this session**
- `GrandpaNightGameMode.cpp:176-185` — "both operands are `AActor::GetActorLocation()` ... so BOTH are capsule CENTRES, not feet. The capsule half-height is therefore subtracted twice and cancels exactly: the gate is FLOOR TO FLOOR ... nothing about a half-height can make it unreachable."
- `:2665-2672` — the gate: `(PlayerLoc.Z - ChaseOrigin.Z) >= Rule.EscapeHeightCm`; `ChaseOrigin` is captured at `:2477` as the player's location when the beat starts.
- `Character/GNCharacter.cpp:47` — `InitCapsuleSize(34.0f, 82.0f)`; `:1552-1562` — crouch is the engine's `Crouch()`/`UnCrouch()`, which changes the capsule half-height and therefore the actor-location-to-floor offset.

**Failure scenario**
The player is crouched when the beat opens, so `ChaseOrigin.Z` is a crouched capsule centre; the player then stands. For the rest of the beat the two centres no longer share the same half-height, so the difference is off by the standing/crouched half-height delta (tens of centimetres). With the CHASE_2 gate at 1960 cm (`:146-148`, `:173-211`) this cannot make the gate unreachable or accidentally satisfiable, so it is a documentation defect, not a gameplay one. The final sentence ("nothing about a half-height can make it unreachable") happens to remain true only because the gate is enormous compared with the delta.

**Spec evidence**
- The code at `:2477` and `:2667` is the mechanism; `GNCharacter.cpp:1552-1562` is the state change the comment omits.
- No test covers the crouch-transition case (grep of `Source/GrandpaNight/Tests` for the chase gate finds the existing chase tests, none of which varies stance).

**Fix direction (not applied)**
State the assumption ("exact while the capsule height is constant; a crouch/stand transition shifts the datum by the half-height delta, immaterial against 1960 cm").

---

## Verified clean (coverage)

The following were read and checked against their contract or engine source and produced no finding:

1. **`ChoosePlayerStart_Implementation` signature and override.** `GrandpaNightGameMode.cpp:534` overrides `Super::ChoosePlayerStart_Implementation`; the base declaration is a `BlueprintNativeEvent` (`GameModeBase.h:397-427`), so the UHT-generated `_Implementation` is the correct override. The `SuperPick` capture at `:539`, the <=1-candidate path `:560-570`, the no-static-geometry path `:572-580`, and the no-fit fallback `:636-646` all behave as their comments say.
2. **Candidate logging contract.** `:600-605` prints label, name, location, distance, `pawn_fits` and the centroid; the selected line at `:648-656` prints the engine's pick without pretending it is the project's.
3. **Chase contact latch.** `:2693-2720`: contact is latched only inside the lose distance; the out-of-contact clock runs only once latched; a null threat neither latches contact nor accumulates out-of-contact; the latch is reset at beat start (`:2465-2468`) and the clock at beat end (`:2614`). Matches the `w93` receipts and the header contract.
4. **Lure loudness derivation.** `:2532-2562`: `Loudness = ChaseLureReachCm / HearingRangeCm`, reported through the character's real hearing seam; no hardcoded fallback; the log prints the authored reach rather than a round-tripped product. The engine's test is linear (`AISense_Hearing.cpp:141-153`), and the packaged `w93` run heard a loudness-2.0 lure at 6883 cm, confirming no hidden clamp.
5. **`UpdateChase` ordering.** `:2641-2729`: capture before escape before lose before timeout; the capture poll uses `IsDead()` and resolves even after the night's early-out, which is the documented reason a chase can close after a death.
6. **Gate ownership.** `SetChaseGateOpen` is written only from `StartChaseBeat:2492` and `EndChaseBeat:2588` in this file; `EndChaseBeat` is idempotent (`:2574-2577`).
7. **Win/lose mutual exclusion.** `ResolveWin:2085-2098` and `ResolveLose:2168-2172` both test `bNightOver`; `ResolveWin` additionally refuses during `Jumpscare`/`Death`; `BeginJumpscare:1773-1787` refuses after a result and during another terminal state; `CommitDeath:1854-1867` refuses double entry and a win-first race. `NotifyPlayerDied:2756-2761` latches before calling the beat.
8. **Dawn gate.** `EvaluateDawnGate:2038-2078`: null pawn, dead pawn, null world/settings, and below-plane are all distinct verdicts; `KillPlaneZ = Max(WorldSettings->KillZ, -10000)` honours a stricter authored plane and defends the engine's effectively-infinite default; the composed floor is 100 m below every authored floor. `ResolveWin` routes a failed gate through `ResolveLose` so there is one result path.
9. **`GetNightOutcome`.** `:2206-2229` derives Survived/Caught from the latched terminal state and returns None during the scare, which is honest for a night without a result.
10. **Menu presentation.** `PresentMainMenu:760-897`: gate first (`ShouldPresentMainMenu:719-758`), destination/`NightAlreadyStarted`/calibration class set on the subsystem, `OpenMainMenu` before `CreateWidget`, `ShowPage` before `PresentScreen`, `AddToPlayerScreen(100)` before `PresentScreen`. `PresentScreen` adds only when `!IsInViewport()` (`GNMenuSystem.cpp:1360-1363`), so the pre-add is not a double-add; `w92_runE.log:1755` and `:2486` show `main menu presented ... rows=3 widgets=24`.
11. **HUD clock opacity.** `EnsureHudWidget:2964-3014` sets `HudClockOpacity` once on the created widget and logs it; the widget owns the re-apply each tick (`GNHudWidget.cpp:140`, `:179-183`, `:248-255`). No second writer in this file. The 0.5 value is documented as a Phase 1 choice (`GrandpaNightGameMode.h:609-617`) and matches the measured `w92` colour behaviour.
12. **Cutscene endpoint lifecycle (within its own contract).** Spawn-once/reuse (`:3021-3030`), spawn refusal logging (`:3032-3053`), auto-cue deferral while `Menu->IsMenuOpen()` (`GNCutsceneEndpoint.cpp:526-548`), mirror window `(From, To]` (`:851-862`, Tick `:571-576`), completion by poll (`:579-585`), playback stop on `EndPlay` (`:594-601`). The one gap is RV04-05: the endpoint is not stopped when the *night* ends.
13. **`ChaseBeatsFired` resync.** `:2377-2380` uses `SetNumZeroed`; engine `TArray::SetNumZeroed` (`Core/Public/Containers/Array.h:2529-2534`) calls `AddZeroed` for growth, so existing rows keep their fired bits and only the new tail is zeroed, exactly as the comment claims.
14. **Terminal log/ledger contract.** `LogTerminal:3291-3359` and `LogTerminalRefused:3377-3416` share no result-bearing field (`state=` vs `current_state=`, no `trigger=`/`outcome=`/`event=` on refusals, no "night survived"/"night failed" prose on refusals), and the ledger copy is the identical string. `CountTerminalAuditContaining` is case-sensitive on purpose.
15. **Clock-rate guard.** `Tick:1626-1635` warns once and stops the clock on a non-positive rate, with the divide guarded; `NightElapsedSeconds` is accumulated only after the guard.
16. **`IsWorldUnavailable`.** `:2886-2900` folds null world and tearing-down into one answer and is used to skip presentation while keeping bookkeeping.

## Limits of this review

- Read-only lane: nothing was built, no editor or PIE was launched, and no source was changed. Runtime claims rest on the existing packaged logs cited above (`_staging/w92_runE.log`, `_staging/w93_lure_run.log`) and on engine source; they were not re-measured.
- RV04-05's data-dependent reachability and RV04-06's blocker occurrence are reasoned from the code and the level-authoring surface, not observed in a shipped level. They are marked latent accordingly.
- `GNMenuSystem.cpp`, `GNCutsceneEndpoint.cpp`, `GNAudioPlayMap.*` and `GNCharacter.cpp` were consulted only to establish or refute claims in the two lane files; findings are stated against `GrandpaNightGameMode.{h,cpp}`.

Found 11 issue(s).

Report: `E:\GNight\_staging\w99_review_RV04.md`
