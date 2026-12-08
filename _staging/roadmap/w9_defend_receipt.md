# W9 / C1 — DEFEND verbs: implementation receipt

Date: 2026-12-07. Authority: `_staging/roadmap/design_defend.md` (D1–D4 settled, not reopened).
Editor was not launched; no Config/Content/git writes. Build slot used once per gate, serially.

## 1. Gates

| Gate | Result | Receipt |
|---|---|---|
| Build (lint-gated, no `-SkipLint`) | `Result: Succeeded` | `_staging/w9_build_hud2.log:208` |
| Lint | `LINT: PASS - 0 findings across 60 translation units.` | `_staging/w9_build_hud2.log:9` |
| Suite `-nullrhi` (of record) | **287 found / 286 Success / 1 Fail, MISSING 0** | `_staging/testrun_w9_final2_nullrhi.log.copy:2844` (banner), `:5287` (the only red) |

The build and suite of record are both from the final tree, **after** the HUD pass below, and
the build ran under the V8 build settings with **no `[Upgrade]` line** (0 hits across the log —
the flip had already landed in both `Target.cs`; nothing in this lane touched them).

The only red is the by-design
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
(`testrun_w9_final2_nullrhi.log.copy:5287`). Baseline before this lane was 270/269/1
(`_staging/testrun_w99e1_nullrhi.log.copy:2850`); **+17 = the 17 Defend tests, all Success**
(verdict lines at `:4015`–`:4332` of the final2 copy — 17 `Result={Success}`, scanned
individually).

Earlier builds in this lane, same gates: `_staging/w9_build_1.log:9`/`:211` (first green),
`_staging/w9_build_sab.log:9`/`:207` (the sabotage batch, also lint-clean),
`_staging/w9_build_final.log:9`/`:207` (the pre-HUD final, superseded by the HUD pass).

## 2. Files

New (untracked):

| File | Lines |
|---|---|
| `Source/GrandpaNight/Hide/GNHideVolume.h` | 59 |
| `Source/GrandpaNight/Hide/GNHideVolume.cpp` | 62 |
| `Source/GrandpaNight/Hide/GNPuddleVolume.h` | 58 |
| `Source/GrandpaNight/Hide/GNPuddleVolume.cpp` | 58 |
| `Source/GrandpaNight/Tests/GNDefendTests.cpp` | 1164 |
| `Source/GrandpaNight/Tests/GNHideThreatTests.cpp` | 360 |

Edited (diffstat, this lane's hunks only):

```
Source/GrandpaNight/Character/GNCharacter.cpp   | 607 +++++-
Source/GrandpaNight/Character/GNCharacter.h     | 317 ++++-
Source/GrandpaNight/GNAudioDirector.cpp         |  30 +-
Source/GrandpaNight/GNHudWidget.cpp             | 114 +++
Source/GrandpaNight/GNHudWidget.h               |  70 +-
Source/GrandpaNight/GNThreat.cpp                |  17 +-
Source/GrandpaNight/GNUIStatics.cpp             |  15 +
Source/GrandpaNight/GNUIStatics.h               |  20 +
Source/GrandpaNight/GNVerbDriver.cpp            | 100 +-
Source/GrandpaNight/GNVerbDriver.h              |  69 +-
Source/GrandpaNight/GrandpaNightGameMode.cpp    |  29 +-
Source/GrandpaNight/GrandpaNightGameMode.h      |  30 ++
Source/GrandpaNight/Tests/GNFearToolsTests.cpp  |  23 +-
Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp |  39 +-
README.md                                       | 167 ++++--- (this lane edited §3 only; the file already carried other lanes' edits, so the diffstat is not this lane's)
```

`GNThreat.h` was **not** edited — the D3 gate lives entirely in `GNThreat.cpp:2314-2320`.

## 3. Per-file changes

- **`Hide/GNHideVolume.*`** — `AGNHideVolume`: `UBoxComponent` root, extent (90,90,110),
  QueryOnly, `ECC_WorldDynamic`, all responses Ignore except `ECC_Pawn` = Overlap,
  `SetGenerateOverlapEvents(true)`; BeginPlay binds Begin/EndOverlap; the handlers call
  `RegisterHideVolume`/`UnregisterHideVolume` on the pawn. `HideId` for the log line,
  `CameraDropCm=55`.
- **`Hide/GNPuddleVolume.*`** — `AGNPuddleVolume`: extent (220,220,30), `PuddleId`,
  `PuddleStrength` (ClampMin 0, ClampMax 1, default 1.0).
- **`Character/GNCharacter.h/.cpp`** — `HideAction` (`GNIA_Hide`, `E`, `Started`);
  `IsHiding/HasHideVolumeInRange/GetHideElapsedSeconds/IsHoldingBreath/GetHideBreathLoudness/
  GetBreathNoiseCount/GetLastBreathNoiseLoudness/GetHideBreathAudibleCm/IsInPuddle/
  GetPuddleStrength/GetRainMaskingFactor/SetRainMaskingFactor/GetPuddleNoiseMultiplier/
  GetBreathStaminaDrainRate`, `static ComposeFootstepLoudness`, `static
  ComputeHideBreathLoudness`; `RegisterHideVolume/UnregisterHideVolume`, `SetHiding`,
  `ForceExitHide`, `SetHoldingBreath`; public `HandleJumpStart/HandleJumpEnd`; BP hooks
  `OnHidingChanged/OnBreathHoldChanged`. Tunables: drain 1.2, `MinBreathToHoldSeconds` 0.6,
  cadence 1.0 s, lock 2.0 s, `HideBreathAudibleCm` 300, crouch 0.25, puddle 1.75, rain 1.0
  (character default; the night's 0.75 lives on the GameMode). Refusals in `SetHiding`
  (dead / chase gate / no volume / lost volume), silent voluntary `ExitHide`, forced exhale
  at `Stamina<=0` emitting exactly `ResolveForcedExhaleLoudness()`, quiet-breath cadence,
  `HandleJumpStart` defers to breath while hidden, D4 `SetChaseGateOpen(true)` →
  `ForceExitHide(TEXT("chase"))` **before** the gate write, death clears hide+breath.
- **`GNThreat.cpp`** — D3 only: `bCanKillByProximity` gains `&& !Player->IsHiding()`
  (`:2314-2320`) with the comment naming D3 and why a hidden player is still *heard*.
- **`GNHudWidget.h/.cpp`** — one bottom-centre `UProgressBar` 320×8, visible when
  chase OR hide; bands >0.5 bone-white `C8C2B4`, 0.2..0.5 amber `D8C89A`, <0.2 red `C8442F`;
  2 Hz pulse only while holding and <0.2 (`StaminaBarOpacity` 0.45→1.0); static helpers
  `ShouldShowStaminaBar` / band colour / pulse.
- **`GNHudWidget.h/.cpp` — HUD audit pass (second round, same lane).** The team-lead audit
  steers, applied and re-certified:
  - **Phantom citation fixed.** The class comment cited `UI_SPEC.md §4.4`; there is no §4.4
    rule for the bar — the real authority is **`UI_SPEC.md §3.3:131-133`** ("one pool … no
    second bar, no second widget"). The comment now cites it, and the §3.3 rule is what the
    `OneBarTwoSkins` test encodes.
  - **Clock citations re-pointed** to the real lines: `GrandpaNightGameMode.h:668`
    (`HudClockOpacity = 0.5f`) and `GrandpaNightGameMode.cpp:3185` (the apply site). The
    previous `:637-638` / `:3140` pair did not hold those values.
  - **The two deviations from UI_SPEC §3.3 are now documented in the class comment, not
    silent.** (a) `UI_SPEC.md:138` says "No ProgressBar"; the DEFEND design
    (`design_defend.md §3.4:390-393`) specifies one, because `Percent` + ONE flat
    `SetFillColorAndOpacity` tint are the values a headless suite can assert. The palette
    rule survives (one tint per band, never a gradient of our own); the default style's 8 px
    corner rounding is named as a residual RENDER-GATE item, not a claim. (b)
    `UI_SPEC.md:149` wants the 2 Hz pulse as a `UWidgetAnimation`; this class builds its tree
    in C++ and the project has no Widget Blueprint to author one in, so the pulse is the pure
    function `StaminaBarOpacity`, costing one `sin()` per tick only while the bar is visible,
    breath is held and the value is under 0.2 — the only window in which it can run. The
    spec's 1.06 scale is not implemented; opacity 0.45..1.0 is the pulse.
  - **The bar no longer uses a fixed bottom offset — it is anchored above the subtitle band,
    because the measurement says both 64 and the spec's 120 px sit inside that band.** The
    shipped subtitle is fraction-anchored (`GNSubtitleWidget.h:146`, 0.86 × screen height,
    90 px tall), so at 1080p its band spans **61..151 px from the bottom edge** and a fixed
    pixel offset cannot clear it at every resolution. `SubtitleBandTopFraction = 0.86f` +
    `StaminaBarGapAboveSubtitles = 6.0f` place the bar 6 px above the band's top edge in the
    same fraction space (`BuildWidgetTree`), so the clearance holds by construction. The two
    properties carry the "mirrors `GNSubtitleWidget.h:146`, must move with it" note because
    the subtitle property is protected and cannot be read from here.
  - **`Hud.OneBarTwoSkins` stayed load-bearing** through the re-anchor (no assertion was
    weakened; the visibility predicate it gates on is unchanged).
- **`GNUIStatics.h/.cpp`** — `IsHiding(Pawn)`, `GetPuddleStrength(Pawn)` for UI/dispatch.
- **`GrandpaNightGameMode.h/.cpp`** — public `RainMaskingFactor=0.75f`; pushed to the player
  in BeginPlay; `GetHideBreathLoudness()` deriving `AudibleCm/HearingRange` from the live
  character and live `Threat->HearingRange` with CDO fallbacks.
- **`GNAudioDirector.cpp`** — feeds `bInPuddle`/`PuddleStrength` from the character instead
  of the "left at defaults ON PURPOSE" block.
- **`GNVerbDriver.h/.cpp`** — verbs `Hide`, `Unhide`, `HoldBreath`, `ReleaseBreath`;
  `ChannelCount` 6→8 (Hide=6, Breath=7); latched/opposite/read-back/expected-loudness
  entries (`Hide` MAY log the quiet breath, `HoldBreath` = 0.0f silence); `BeginBeat` and
  off-side application call the real setters. Read-back reads the pawn's own state, so a
  refused call records 0.
- **`Tests/GNFearToolsTests.cpp`** — census gains `HideAction/GNIA_Hide/E`; declared
  actions 9→10; the peek comment now says E is Hide's key.
- **`Tests/GNMenuWidgetTests.cpp`** — legend roster gains `HideAction`; 9→10 verbs,
  legend block 288→312 px (11 lines × 24 px + heading), "empty eleventh line".

## 4. Test roster (17 new; sabotage note per test, verbatim from each `// SABOTAGE:`)

`GNDefendTests.cpp` (namespace `GNDefendTestPrivate`, headless `UWorld` fixture,
`EditorContext|CommandletContext|ProductFilter`, runnable under `-nullrhi`):

| # | Test | Sabotage that must turn it red |
|---|---|---|
| 1 | `GrandpaNight.Defend.Hide.RefusedWithNoVolume` | delete the empty-registry guard in `SetHiding` |
| 2 | `…Hide.EnterForcesTheTorchOffAndRefusesItBackOn` | delete either half (`SetFlashlight(false)` on entry, `reason=hiding` refusal) |
| 3 | `…Hide.AnchorsMovement` | remove the `bHiding` early-return in `HandleMove` |
| 4 | `…Hide.ChaseForcesExit` | delete `if (bOpen) ForceExitHide(TEXT("chase"))` |
| 5 | `…Hide.SpaceHoldsBreathInsteadOfJumping` | restore unconditional `Jump()` in `HandleJumpStart` |
| 6 | `…Hide.DeathClearsTheState` | remove the `bHiding \|\| bHoldingBreath` exit in death |
| 7 | `…Hide.LeftVolumeEndsHide` | delete the "current volume unregistered" exit |
| 8 | `…Breath.PoolIsTheStaminaPool` | `BreathStaminaDrainRate` 1.2→1.0 (pool/drain and exhale band go red) |
| 9 | `…Breath.ForcedExhaleIsExactlyTheStalkThreshold` | hardcode any literal in `ResolveForcedExhaleLoudness` |
| 10 | `…Breath.LoudnessIsDerivedFromTheThreatRange` | replace the derived `ComputeHideBreathLoudness` with a literal |
| 11 | `…Breath.QuietBreathingDoesNotPromoteAWanderer` | raise quiet breath above the stalk gate; or gate tracking on the threshold |
| 12 | `…Breath.ReleaseIsSilentAndRecoveryStarts` | route the voluntary release through the exhale path |
| 13 | `…Puddle.LadderOnDryRainAndPuddle` | change any multiplier so a row crosses its gate |
| 14 | `…Rain.MaskingKeepsWalkAudible` | GameMode `RainMaskingFactor` 0.75→0.5 |
| 15 | `…Hud.OneBarTwoSkins` | `ShouldShowStaminaBar` true unconditionally |

`GNHideThreatTests.cpp` (2):

| # | Test | Sabotage |
|---|---|---|
| 16 | `…Threat.HiddenPlayerIsNotKilledByProximity` | remove `&& !Player->IsHiding()` from `bCanKillByProximity` |
| 17 | `…Threat.HiddenPlayerIsStillHeardAtTheExhaleLoudness` | gate `OnPerceptionUpdated` on `!Player->IsHiding()` |

All 17 verdict lines: `_staging/testrun_w9_final2_nullrhi.log.copy:4015`–`:4332`
(17 `Result={Success}`, scanned individually; the same copy's only Fail is the by-design chase
test at `:5287`).

## 5. Sabotage receipts (three product gates reverted, one build, one suite)

Batch build: `_staging/w9_build_sab.log:9` `LINT: PASS …`, `:207` `Result: Succeeded`.
Batch suite: `_staging/testrun_w9_sab_nullrhi.log.copy` — **287 / 283 / 4**; the three
sabotaged tests are red, everything else (including `PoolIsTheStaminaPool`) green.

1. **D3 — `&& !Player->IsHiding()` removed** (`GNThreat.cpp:2318`):
   `testrun_w9_sab_nullrhi.log.copy:4344`
   `Error: hidden at point-blank range, he does not enter Attack - D3 is that he cannot
   perceive what he cannot hear: The two values are not equal. [GNHideThreatTests.cpp(266)]`
   and `:4345` `Expected 'and the player is still alive' to be false. [(272)]`.
2. **D4 — `ForceExitHide(TEXT("chase"))` commented out** (`GNCharacter.cpp:1876`):
   `:4173` `Expected 'the chase gate opening forces the hide open (D4)' to be false.
   [GNDefendTests.cpp(440)]` and `:4174` `… 'and cover cannot be re-entered while the gate
   is open' to be false. [(446)]`.
3. **Forced exhale literal** — `ResolveForcedExhaleLoudness` returns `0.5f` instead of
   `GetDefault<AGNThreat>()->StalkHearingThreshold` (`GNCharacter.cpp:2277`):
   `:4053` `Expected 'the exhale emitted exactly StalkHearingThreshold' to be 0.300000,
   but it was 0.500000 and outside tolerance 0.000001. [GNDefendTests.cpp(751)]`.

Restore was exact (grep for `SABOTAGE-W9` → 0 hits) and re-proven by the final build+suite
above.

**One transient lint failure, diagnosed as a shared-resource race and not a code defect.**
The first HUD build (`_staging/w9_build_hud.log`) failed closed at
`run-clang-tidy linted 0 of 60 expected files`. At that moment another lane's lint run held
`_staging/lint` (the compile DB, `runner.out.log` and the receipt were rewritten at
17:25:58 while 8 clang-tidy processes were live), so live clang-tidy processes were
interfering with the shared directory. After it drained, the identical tree rebuilt clean:
`_staging/w9_build_hud2.log:9` `LINT: PASS - 0 findings across 60 translation units.`,
`:208` `Result: Succeeded`. Nothing in the source changed between the two runs.

## 6. Deviations, stated rather than hidden

- **`Hide.SprintIsRefused` (design §6.1) is arithmetically unreachable under D4.** No frame
  can hold `bHiding` with an open chase gate, because `SetChaseGateOpen(true)` force-exits
  the hide before the gate write. Replaced by `Hide.ChaseForcesExit`, which asserts both
  halves (forced exit, and re-entry refused while the gate is open). The defensive
  `bChaseGateOpen` refusal in `SetHiding` (`GNCharacter.cpp:2063-2068`) stays but is not
  claimed tested. Documented in the test-file header.
- **Test 8's exhale is a 4.9–5.1 s band, not tick 50.** The first suite run proved why:
  `_staging/testrun_w9_nullrhi.log.copy:4064` the exhale fired (`stamina=0.00`) but on
  tick 51, so the tick-50 assertion at `:4070` was measuring binary float residue, not the
  design. The band keeps the 5.0 s claim and the 4.9 s "still holding" half.
- **`HandleJumpStart`/`HandleJumpEnd` were made public** so the Space-defers-to-breath test
  drives the real handler the input binding calls, instead of a copy of its logic.
- **README §3 edits go beyond the E row**: the counts sentence (Девять→Десять actions,
  четырнадцать `BindAction`, семнадцать `MapKey`) and the struck-through, dated
  "E не забиндинен" paragraph (now a retraction with the real bind cited). Both were needed
  or the page would contradict the shipped input.

## 7. UNVERIFIED (named, with what would settle each)

- **Overlap events** (volume Begin/EndOverlap → enter/exit hide): the headless fixture does
  not tick `UWorld`, so the state machine is tested through
  `RegisterHideVolume`/`SetHiding`; the overlap path needs **PIE**.
- **Volume placement in the four levels** — editor-lane work; no volume exists in any map yet.
- **Blueprint hook firing** (`OnHidingChanged`, `OnBreathHoldChanged` are
  `BlueprintImplementableEvent`; the state is asserted, the event cannot be observed in C++).
- **Live-threat resolution of breath loudness** (`GM->GetHideBreathLoudness()` and
  `GM->Threat->StalkHearingThreshold` branches): need an AuthorityGameMode; the fixture
  falls back to CDOs. Test 9 records that the CDO read and a literal `0.30` are
  indistinguishable today.
- **The rain-factor push in GameMode BeginPlay** (`UGameplayStatics::GetPlayerCharacter`
  at `:690`, push at `:696-699`): in tests the player is assigned after spawn, so the push
  path needs PIE.
- **The fix LOCATION half** of `Threat.HiddenPlayerStillRefreshesHisFixFromBreath`:
  `LastKnownNoiseLocation`/`bHasNoiseLocation` are private with no getter; the test asserts
  the escalation ladder on a hidden player instead (marked in-file).
- **HUD bar drawing** (bands, pulse, placement): asserts the pure helpers only; the pixels
  are a render-gate item (`Research/evidence/`).
- **Audio feed** (`bInPuddle`/`PuddleStrength` into `UGNAudioDirector`): compiled and
  lint-clean, no audio run this lane.
