# Test roster — Night with Grandpa

**Generated:** 2026-12-07 16:09:31 (+05) · audit lane, read-only except this file · **HEAD** `b0cb55e` (working tree).

**Question this file answers:** every test in the suite of record, which `Tests/*.cpp` declares it, and which product files each test file guards. The counts in this project have drifted repeatedly because the roster was inherited rather than enumerated — this roster is enumerated from the current source and the current log.

> ⚠ **The tree moved during this audit.** The first scan (≈15:55) saw **30 files / 277 declarations**. At the final snapshot (16:09:31) there are **32 files / 294 declarations**: two untracked test files appeared while this lane was running — `GNDefendTests.cpp` (mtime 15:57:38) and `GNHideThreatTests.cpp` (16:05:32), 17 tests total. They postdate the 11:55 suite log, so they are **not in the 270-test receipt**. §3 is the log-anchored roster; §2b classifies the additions; §4–§5 use the final snapshot.

---

## 0. Sources and method

| Input | Path | What was read |
|---|---|---|
| Suite log (of record) | `_staging/testrun_w99e1_nullrhi.log.copy` | Command line at `:610`; `Found 270` at `:2850`; 270 `Test Started`; 270 `Test Completed` (269 `Result={Success}`, 1 `Result={Fail}` at `:4942`) |
| Test sources, final snapshot | `Source/GrandpaNight/Tests/*.cpp` (32 files) | Every non-comment `IMPLEMENT_SIMPLE_AUTOMATION_TEST` declaration and its path literal, with line numbers; file mtimes recorded |
| Product sources | `Source/GrandpaNight/**/*.cpp` (28 files, tests excluded) | Coverage attribution by quoted include |

**Instrument.** The declaration scan strips `//` and `/* */` before matching, because several files discuss the macro in prose (e.g. `GNAudioDirectorTests.cpp:13`, `:27`, `:42`). A raw grep over today's first-scan tree reported **296** occurrences; after comment stripping the real declaration count was **277**. All declarations in the tree are `IMPLEMENT_SIMPLE_AUTOMATION_TEST` — `BEGIN_DEFINE_SPEC`, `DEFINE_SPEC`, `IMPLEMENT_COMPLEX_AUTOMATION_TEST` and `IMPLEMENT_CUSTOM_SIMPLE_AUTOMATION_TEST` return **0 matches**, so there are no spec-style or parameterised tests to account for.

**Coverage attribution.** A test file guards a product `.cpp` when the file directly `#include`s that product's header. This is a *file-level* claim, not proof that a given test exercises a given function. Transitive includes are called out where they change the answer. `GNModuleBoundaryTests.cpp` includes no product header — its subject is `GrandpaNight.Build.cs` (handled in §4 and §6).

---

## 1. Count cross-check (measured, not inherited)

| Quantity | Value | Receipt |
|---|---|---|
| Tests declared — final snapshot 16:09:31 | **294** | 32 files, parsed as above |
| Tests declared — first scan ≈15:55 | 277 | 30 files; the delta is the two in-flight files (§2b) |
| Tests listed by the engine under `-nullrhi` | **270** | `testrun_w99e1_nullrhi.log.copy:2850` `Found 270 automation tests based on 'GrandpaNight+NightWithGrandpa'` |
| Test Started lines | **270** | counted from the same log |
| Test Completed lines | **270** | 269 Success + 1 Fail; **MISSING 0** (found == started == completed) |
| Declared but not listed — final snapshot | **24** | 7 `NonNullRHI` render tests (population) + 17 tests created after the log run (§2a/§2b) |
| Listed but not declared | **0** | every one of the 270 log paths resolves to a current declaration |

Per automation prefix (final snapshot):

| Prefix | Declared | Listed in `-nullrhi` log | Delta | Why |
|---|---|---|---|---|
| `GrandpaNight.*` | 85 | 68 | 17 | the 17 in-flight `GrandpaNight.Defend.*` tests (§2b) |
| `NightWithGrandpa.*` | 209 | 202 | 7 | the 7 `NonNullRHI` render tests (§2a) |
| **Total** | **294** | **270** | **24** | 7 population + 17 post-receipt |

The single red test is `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` (`testrun_w99e1_nullrhi.log.copy:4942`), declared at `GNChaseTests.cpp:1975`. It is the by-design chase-geometry test named in `AGENTS.md` §4.

---

## 2. Declared but not listed — two different classes

The log's own command line is `... -NoLiveCoding -nullrhi -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"` (`:610`), so this is the `-nullrhi` population.

### 2a. Population difference — 7 `NonNullRHI` render tests

All seven carry `EAutomationTestFlags::NonNullRHI`, which the engine uses to omit a test from the list when `-nullrhi` is on the command line. None of the seven names appears anywhere in the log (0 matches each). This is a **population difference, not a skipped test**.

| Test path | Declaring file:line | `NonNullRHI` flag at |
|---|---|---|
| `NightWithGrandpa.Calibration.Widget.RendersThePatch` | `GNMenuWidgetRenderTests.cpp:992` | `GNMenuWidgetRenderTests.cpp:995` |
| `NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast` | `GNLoadingScreenTests.cpp:2098` | `GNLoadingScreenTests.cpp:2107` |
| `NightWithGrandpa.Menu.Widget.MainHoverRendersTheAnimatedState` | `GNMenuWidgetRenderTests.cpp:830` | `GNMenuWidgetRenderTests.cpp:833` |
| `NightWithGrandpa.Menu.Widget.NightResultPageRenders` | `GNMenuWidgetRenderTests.cpp:1559` | `GNMenuWidgetRenderTests.cpp:1562` |
| `NightWithGrandpa.Menu.Widget.PausePageRenders` | `GNMenuWidgetRenderTests.cpp:1389` | `GNMenuWidgetRenderTests.cpp:1392` |
| `NightWithGrandpa.Menu.Widget.RendersPixels` | `GNMenuWidgetRenderTests.cpp:458` | `GNMenuWidgetRenderTests.cpp:464` |
| `NightWithGrandpa.Menu.Widget.SettingsRenders` | `GNMenuWidgetRenderTests.cpp:1060` | `GNMenuWidgetRenderTests.cpp:1063` |

### 2b. Post-receipt additions — 17 tests created after the 11:55 log

Two untracked test files appeared during this audit. They are neither a population difference nor a silent skip: they did not exist when the engine produced the `Found 270` list, so no run could have listed them. **They are uncovered by the suite of record and must appear in the next run.**

| Test path | Declaring file:line | File status |
|---|---|---|
| `GrandpaNight.Defend.Breath.ForcedExhaleIsExactlyTheStalkThreshold` | `GNDefendTests.cpp:692` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Breath.LoudnessIsDerivedFromTheThreatRange` | `GNDefendTests.cpp:745` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Breath.PoolIsTheStaminaPool` | `GNDefendTests.cpp:614` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Breath.QuietBreathingDoesNotPromoteAWanderer` | `GNDefendTests.cpp:822` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Breath.ReleaseIsSilentAndRecoveryStarts` | `GNDefendTests.cpp:883` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Hide.AnchorsMovement` | `GNDefendTests.cpp:363` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Hide.ChaseForcesExit` | `GNDefendTests.cpp:411` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Hide.DeathClearsTheState` | `GNDefendTests.cpp:516` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Hide.EnterForcesTheTorchOffAndRefusesItBackOn` | `GNDefendTests.cpp:312` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Hide.LeftVolumeEndsHide` | `GNDefendTests.cpp:565` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Hide.RefusedWithNoVolume` | `GNDefendTests.cpp:262` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Hide.SpaceHoldsBreathInsteadOfJumping` | `GNDefendTests.cpp:462` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Hud.OneBarTwoSkins` | `GNDefendTests.cpp:1103` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Puddle.LadderOnDryRainAndPuddle` | `GNDefendTests.cpp:943` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Rain.MaskingKeepsWalkAudible` | `GNDefendTests.cpp:1046` | untracked (mtime 15:57:38) |
| `GrandpaNight.Defend.Threat.HiddenPlayerIsNotKilledByProximity` | `GNHideThreatTests.cpp:211` | untracked (mtime 16:05:32) |
| `GrandpaNight.Defend.Threat.HiddenPlayerIsStillHeardAtTheExhaleLoudness` | `GNHideThreatTests.cpp:300` | untracked (mtime 16:05:32) |

Both files are untracked in git (`git status --short Source/GrandpaNight/Tests/`): `?? GNDefendTests.cpp`, `?? GNHideThreatTests.cpp`. They target the hide/breath/puddle/rain systems and, per §5, they also move two product files out of the zero-coverage list.

---

## 3. The roster — 270 tests, name → declaring file:line

Sorted by automation path. `Result` is the verdict in `testrun_w99e1_nullrhi.log.copy`. This table is the log-anchored population and does not include §2b.

| # | Result | Test path | Declared at |
|---|---|---|---|
| 1 | Success | `GrandpaNight.Audio.ClipInventory` | `GNAudioDirectorTests.cpp:1934` |
| 2 | Success | `GrandpaNight.Audio.EnumMirror` | `GNAudioDirectorTests.cpp:1260` |
| 3 | Success | `GrandpaNight.Audio.FootstepRateLimit` | `GNAudioDirectorTests.cpp:1432` |
| 4 | Success | `GrandpaNight.Audio.MixerArc` | `GNAudioDirectorTests.cpp:2227` |
| 5 | Success | `GrandpaNight.Audio.MixerStateDump` | `GNAudioDirectorTests.cpp:2403` |
| 6 | Success | `GrandpaNight.Audio.ReverbGateIsOpenOnlyWhereTheEngineCanHonourIt` | `GNAudioDirectorTests.cpp:3556` |
| 7 | Success | `GrandpaNight.Audio.ReverbSendRampIsDistanceShaped` | `GNAudioDirectorTests.cpp:3143` |
| 8 | Success | `GrandpaNight.Audio.SpatialToggle` | `GNAudioDirectorTests.cpp:2842` |
| 9 | Success | `GrandpaNight.Audio.SurfaceVariants` | `GNAudioDirectorTests.cpp:1574` |
| 10 | Success | `GrandpaNight.Audio.VoiceIsolation` | `GNAudioDirectorTests.cpp:1812` |
| 11 | Success | `GrandpaNight.Audio.Volume.MusicGainIsAmplitudeNotPower` | `GNAudioVolumeTests.cpp:47` |
| 12 | Success | `GrandpaNight.Audio.Volume.MusicTrimClampsToTheAdvertisedRange` | `GNAudioVolumeTests.cpp:88` |
| 13 | Success | `GrandpaNight.Audio.Volume.VolumeRowsAreNotHDROnly` | `GNAudioVolumeTests.cpp:125` |
| 14 | Success | `GrandpaNight.Audio.Volume.VolumeRowsAreOnTheSettingsPage` | `GNAudioVolumeTests.cpp:154` |
| 15 | Success | `GrandpaNight.AudioFootstep.ShippingPath.FiresOnPlayerMovement` | `GNAudioFootstepTests.cpp:341` |
| 16 | Success | `GrandpaNight.AudioFootstep.ShippingPath.RePrimesTheCadenceOnAPawnSwap` | `GNAudioFootstepTests.cpp:624` |
| 17 | Success | `GrandpaNight.AudioFootstep.ShippingPath.RefusesAnUnknownPawnRatherThanInventingACadence` | `GNAudioFootstepTests.cpp:524` |
| 18 | Success | `GrandpaNight.AudioFootstep.Surface.EPhysicalSurfaceMapsOntoAGeneratedPool` | `GNAudioFootstepTests.cpp:753` |
| 19 | Success | `GrandpaNight.Cloth.AssetHasSimulationData` | `GNClothAssetTests.cpp:485` |
| 20 | Success | `GrandpaNight.Cloth.AssetIsAClothAssetNotAMaterial` | `GNClothAssetTests.cpp:401` |
| 21 | Success | `GrandpaNight.Cloth.CensusFailsLoudlyOnAMaterial` | `GNClothAssetTests.cpp:955` |
| 22 | Success | `GrandpaNight.Cloth.PinMaskRoundTrips` | `GNClothAssetTests.cpp:589` |
| 23 | Success | `GrandpaNight.Cloth.RenderMaterialIsTheProjectsCloth` | `GNClothAssetTests.cpp:3932` |
| 24 | Success | `GrandpaNight.Cloth.RenderMeshIsPopulatedAndSkinned` | `GNClothAssetTests.cpp:1916` |
| 25 | Success | `GrandpaNight.Cloth.SimConstraintsAreAuthored` | `GNClothAssetTests.cpp:4059` |
| 26 | Success | `GrandpaNight.Cloth.SimMeshIsSkinnedToRealBones` | `GNClothAssetTests.cpp:1404` |
| 27 | Success | `GrandpaNight.Cloth.SimSheetProvenance` | `GNClothAssetTests.cpp:1027` |
| 28 | Success | `GrandpaNight.Cloth.SimStaysFiniteAndSeated` | `GNClothAssetTests.cpp:2613` |
| 29 | Success | `GrandpaNight.Cloth.SuspensionFlagRoundTrips` | `GNClothAssetTests.cpp:782` |
| 30 | Success | `GrandpaNight.Hud.NightClock.FormatsEveryHourWithoutLocalisation` | `GNHudWidgetTests.cpp:64` |
| 31 | Success | `GrandpaNight.Hud.NightClock.TurnsAmberOnlyPastHourFive` | `GNHudWidgetTests.cpp:137` |
| 32 | Success | `GrandpaNight.Hud.Objective.FadesInHoldsThenDisappears` | `GNHudWidgetTests.cpp:194` |
| 33 | Success | `GrandpaNight.Hud.Objective.IsBilingualAndCarriesNoNumerals` | `GNHudWidgetTests.cpp:339` |
| 34 | Success | `GrandpaNight.Hud.Objective.WaitsForTheCutsceneNotJustTheDelay` | `GNHudWidgetTests.cpp:291` |
| 35 | Success | `GrandpaNight.Hud.Widget.IsNotAbstractSoCreateWidgetCanBuildIt` | `GNHudWidgetTests.cpp:407` |
| 36 | Success | `GrandpaNight.Menu.ButtonAnim.ARefusedRowRefusesVisiblyAndOnce` | `GNMenuButtonAnimTests.cpp:823` |
| 37 | Success | `GrandpaNight.Menu.ButtonAnim.ContrastIsMeasuredOnTheCompositedRow` | `GNMenuButtonAnimTests.cpp:1414` |
| 38 | Success | `GrandpaNight.Menu.ButtonAnim.DestructiveIsDistinguishableAtRest` | `GNMenuButtonAnimTests.cpp:617` |
| 39 | Success | `GrandpaNight.Menu.ButtonAnim.EveryReachableStateMeetsWCAAG` | `GNMenuButtonAnimTests.cpp:455` |
| 40 | Success | `GrandpaNight.Menu.ButtonAnim.MenuStyleIsADerivationNotASecondPalette` | `GNMenuButtonAnimTests.cpp:1503` |
| 41 | Success | `GrandpaNight.Menu.ButtonAnim.ReducedMotionRemovesTravelAndKeepsMeaning` | `GNMenuButtonAnimTests.cpp:929` |
| 42 | Success | `GrandpaNight.Menu.ButtonAnim.SpringsAreExactInDeltaTime` | `GNMenuButtonAnimTests.cpp:140` |
| 43 | Success | `GrandpaNight.Menu.ButtonAnim.SpringsCarryMomentumAcrossAReversal` | `GNMenuButtonAnimTests.cpp:295` |
| 44 | Success | `GrandpaNight.Menu.ButtonAnim.SpringsDoNotOvershoot` | `GNMenuButtonAnimTests.cpp:405` |
| 45 | Success | `GrandpaNight.Menu.ButtonAnim.TheAccentBarIsReportedHonestly` | `GNMenuButtonAnimTests.cpp:679` |
| 46 | Success | `GrandpaNight.Menu.ButtonAnim.TheBreathIsBoundedAndAperiodic` | `GNMenuButtonAnimTests.cpp:1125` |
| 47 | Success | `GrandpaNight.Menu.ButtonAnim.TheBreathYieldsToInteraction` | `GNMenuButtonAnimTests.cpp:1009` |
| 48 | Success | `GrandpaNight.Menu.ButtonAnim.TheEntranceNeverHidesText` | `GNMenuButtonAnimTests.cpp:1337` |
| 49 | Success | `GrandpaNight.Menu.ButtonAnim.TheEntranceStaggersInOrderAndIsExact` | `GNMenuButtonAnimTests.cpp:1250` |
| 50 | Success | `GrandpaNight.Menu.ButtonAnim.TheHoverWashIsNotTheAccentColour` | `GNMenuButtonAnimTests.cpp:542` |
| 51 | Success | `GrandpaNight.Menu.ButtonAnim.TheStateMachineIsResolvedInOnePlace` | `GNMenuButtonAnimTests.cpp:744` |
| 52 | Success | `GrandpaNight.Menu.Settings.AAModeAliasesResolveToTheirDeliveredRow` | `GNMenuWidgetTests.cpp:4466` |
| 53 | Success | `GrandpaNight.Menu.Settings.AARowNamesAStoredDLSSAlias` | `GNMenuWidgetTests.cpp:4547` |
| 54 | Success | `GrandpaNight.Module.GateDetectsUnrealEd` | `GNModuleBoundaryTests.cpp:593` |
| 55 | Success | `GrandpaNight.Module.NoEditorOnlyDependency` | `GNModuleBoundaryTests.cpp:463` |
| 56 | Success | `GrandpaNight.PhysicalMaterial.AuthoredOrdinalsMatchTheCommittedTable` | `GNPhysicalMaterialTests.cpp:176` |
| 57 | Success | `GrandpaNight.PhysicalMaterial.CensusDistinguishesTwoMeshes` | `GNPhysicalMaterialTests.cpp:517` |
| 58 | Success | `GrandpaNight.PhysicalMaterial.MaterialInstanceNeedsTheOverrideFlag` | `GNPhysicalMaterialTests.cpp:595` |
| 59 | Success | `GrandpaNight.PhysicalMaterial.MoreThanOneSurfaceIsResolvable` | `GNPhysicalMaterialTests.cpp:433` |
| 60 | Success | `GrandpaNight.PhysicalMaterial.SharedMaterialIsRefused` | `GNPhysicalMaterialTests.cpp:265` |
| 61 | Success | `GrandpaNight.Voice.AllFilesArePcm16Mono48k` | `GNSubtitleTests.cpp:654` |
| 62 | Success | `GrandpaNight.Voice.AllFortyFourIdsResolve` | `GNSubtitleTests.cpp:517` |
| 63 | Success | `GrandpaNight.Voice.BadIdAndMissingFileAreRefused` | `GNSubtitleTests.cpp:923` |
| 64 | Success | `GrandpaNight.Voice.ManifestIsWellFormed` | `GNSubtitleTests.cpp:465` |
| 65 | Success | `GrandpaNight.Voice.MidPlaybackLanguageSwitchKeepsLineId` | `GNSubtitleTests.cpp:982` |
| 66 | Success | `GrandpaNight.Voice.RuEnMappingIsBijectiveAndTotal` | `GNSubtitleTests.cpp:569` |
| 67 | Success | `GrandpaNight.Voice.SetLanguageFlipsResolutionAndIsIdempotent` | `GNSubtitleTests.cpp:834` |
| 68 | Success | `GrandpaNight.Voice.SubtitleWindowWithinAudio` | `GNSubtitleTests.cpp:707` |
| 69 | Success | `NightWithGrandpa.Audio.Reachability.AllThirteenZonesSurviveInTheExport` | `GameplayHomeTests.cpp:1874` |
| 70 | Success | `NightWithGrandpa.Calibration.Widget.ApplyAndCancelCloseTheScreen` | `GNNitCalibrationWidgetTests.cpp:697` |
| 71 | Success | `NightWithGrandpa.Calibration.Widget.ButtonsGreyUntilActive` | `GNNitCalibrationWidgetTests.cpp:141` |
| 72 | Success | `NightWithGrandpa.Calibration.Widget.FinishedSessionDoesNotRestart` | `GNNitCalibrationWidgetTests.cpp:634` |
| 73 | Success | `NightWithGrandpa.Calibration.Widget.HDRGateDistinguishesItsTwoReasons` | `GNNitCalibrationWidgetTests.cpp:333` |
| 74 | Success | `NightWithGrandpa.Calibration.Widget.LaysOutItsTree` | `GNNitCalibrationWidgetTests.cpp:83` |
| 75 | Success | `NightWithGrandpa.Calibration.Widget.ManualEntryCommitsOnEnter` | `GNNitCalibrationWidgetTests.cpp:575` |
| 76 | Success | `NightWithGrandpa.Calibration.Widget.MeasureFailsCleanlyOutsideAWindow` | `GNNitCalibrationWidgetTests.cpp:407` |
| 77 | Success | `NightWithGrandpa.Calibration.Widget.PagesDoNotInheritMeasurements` | `GNNitCalibrationWidgetTests.cpp:488` |
| 78 | Success | `NightWithGrandpa.Calibration.Widget.StepLabelsComeFromTheEnum` | `GNNitCalibrationWidgetTests.cpp:248` |
| 79 | Success | `NightWithGrandpa.Calibration.Widget.TreeIsBuiltIdempotently` | `GNNitCalibrationWidgetTests.cpp:110` |
| 80 | Success | `NightWithGrandpa.Cutscene.ActuallyPlays` | `GNCutsceneEndpointTests.cpp:1525` |
| 81 | Success | `NightWithGrandpa.Cutscene.AssetsAreRealSequences` | `GNCutsceneEndpointTests.cpp:177` |
| 82 | Success | `NightWithGrandpa.Cutscene.CameraCutsAreBound` | `GNCutsceneEndpointTests.cpp:207` |
| 83 | Success | `NightWithGrandpa.Cutscene.DoubleFireGuardIsExact` | `GNCutsceneEndpointTests.cpp:701` |
| 84 | Success | `NightWithGrandpa.Cutscene.EventKeysExist` | `GNCutsceneEndpointTests.cpp:430` |
| 85 | Success | `NightWithGrandpa.Cutscene.LevelMapIsExplicit` | `GNCutsceneEndpointTests.cpp:984` |
| 86 | Success | `NightWithGrandpa.Cutscene.MirrorWindowAdmitsTheFrameZeroKey` | `GNCutsceneEndpointTests.cpp:798` |
| 87 | Success | `NightWithGrandpa.Cutscene.MissingSequenceIsLoud` | `GNCutsceneEndpointTests.cpp:639` |
| 88 | Success | `NightWithGrandpa.Cutscene.PayloadUsesTheContract` | `GNCutsceneEndpointTests.cpp:500` |
| 89 | Success | `NightWithGrandpa.Cutscene.ScriptTableMatchesTheAssets` | `GNCutsceneEndpointTests.cpp:1397` |
| 90 | Success | `NightWithGrandpa.Cutscene.VoiceLinesResolve` | `GNCutsceneEndpointTests.cpp:1022` |
| 91 | Success | `NightWithGrandpa.GNChase.Beats.CHASE_1AndCHASE_2AreDistinctBeats` | `GNChaseTests.cpp:1194` |
| 92 | Success | `NightWithGrandpa.GNChase.Beats.ChaseLureReachesItsOwnGates` | `GNChaseTests.cpp:2637` |
| 93 | Success | `NightWithGrandpa.GNChase.Beats.ContactMustBeEstablishedBeforeItCanBeLost` | `GNChaseTests.cpp:2817` |
| 94 | Success | `NightWithGrandpa.GNChase.Beats.DrainPlanArithmeticIsSelfConsistent` | `GNChaseTests.cpp:1436` |
| 95 | Success | `NightWithGrandpa.GNChase.Beats.NoThreatIsNotContact` | `GNChaseTests.cpp:2918` |
| 96 | Success | `NightWithGrandpa.GNChase.Beats.ThreatStateMappingIsDeclaredNotForced` | `GNChaseTests.cpp:2460` |
| 97 | **Fail** | `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` | `GNChaseTests.cpp:1975` |
| 98 | Success | `NightWithGrandpa.GNChase.Noise.ChaseTriggerFiresAtTheRightNoiseLevel` | `GNChaseTests.cpp:1115` |
| 99 | Success | `NightWithGrandpa.GNChase.Noise.FootstepCadenceFollowsTheTwoSpeeds` | `GNChaseTests.cpp:900` |
| 100 | Success | `NightWithGrandpa.GNChase.Noise.FootstepRateLimitDrivesTheRealTick` | `GNChaseTests.cpp:984` |
| 101 | Success | `NightWithGrandpa.GNChase.Noise.NoiseLadderSeparatesGaitThresholds` | `GNChaseTests.cpp:730` |
| 102 | Success | `NightWithGrandpa.GNChase.Stamina.DrainsAndRecoversMonotonically` | `GNChaseTests.cpp:1631` |
| 103 | Success | `NightWithGrandpa.GNChase.Stamina.ExhaustionBlocksSprintUntilReserveReturns` | `GNChaseTests.cpp:1779` |
| 104 | Success | `NightWithGrandpa.GNChase.Stamina.FallDeathEndsCHASE_2` | `GNChaseTests.cpp:2198` |
| 105 | Success | `NightWithGrandpa.GNDawnGate.WinRequiresALivePlayerInsideTheWorld` | `GNDawnGateTests.cpp:408` |
| 106 | Success | `NightWithGrandpa.GNFearTools.Abilities.ListenCostsStaminaNotBattery` | `GNFearToolsTests.cpp:1435` |
| 107 | Success | `NightWithGrandpa.GNFearTools.Abilities.ListenSurvivesAnEmptyBattery` | `GNFearToolsTests.cpp:1127` |
| 108 | Success | `NightWithGrandpa.GNFearTools.Abilities.PeekRefusalsAndCost` | `GNFearToolsTests.cpp:1333` |
| 109 | Success | `NightWithGrandpa.GNFearTools.Battery.BandsMatchTheUISpecThresholds` | `GNFearToolsTests.cpp:851` |
| 110 | Success | `NightWithGrandpa.GNFearTools.Battery.ClampsAtCapacityOnRecovery` | `GNFearToolsTests.cpp:717` |
| 111 | Success | `NightWithGrandpa.GNFearTools.Battery.ClampsAtZeroAndNeverGoesNegative` | `GNFearToolsTests.cpp:650` |
| 112 | Success | `NightWithGrandpa.GNFearTools.Battery.DrainRateAndNightPacing` | `GNFearToolsTests.cpp:427` |
| 113 | Success | `NightWithGrandpa.GNFearTools.Battery.ExhaustionLatchesUntilRearm` | `GNFearToolsTests.cpp:1211` |
| 114 | Success | `NightWithGrandpa.GNFearTools.Battery.FlickerStaysInRangeAndActuallyFlickers` | `GNFearToolsTests.cpp:1017` |
| 115 | Success | `NightWithGrandpa.GNFearTools.Battery.MonotonicWhileDraining` | `GNFearToolsTests.cpp:769` |
| 116 | Success | `NightWithGrandpa.GNFearTools.Battery.RecoveryAndBreakEvenDutyCycle` | `GNFearToolsTests.cpp:494` |
| 117 | Success | `NightWithGrandpa.GNFearTools.Battery.ShippedTunablesMatchTheTranscription` | `GNFearToolsTests.cpp:376` |
| 118 | Success | `NightWithGrandpa.GNFearTools.Input.EveryVerbHasAKey` | `GNFearToolsTests.cpp:1703` |
| 119 | Success | `NightWithGrandpa.GNFearTools.Input.MovementFollowsTheCamera` | `GNFearToolsTests.cpp:1944` |
| 120 | Success | `NightWithGrandpa.GNFearTools.Noise.DyingLightSitsBetweenStalkAndCharge` | `GNFearToolsTests.cpp:1555` |
| 121 | Success | `NightWithGrandpa.GNNit.Clamping.CalibrationHostileInput` | `GNNitMathTests.cpp:1244` |
| 122 | Success | `NightWithGrandpa.GNNit.Clamping.ExposureBias` | `GNNitMathTests.cpp:1003` |
| 123 | Success | `NightWithGrandpa.GNNit.Clamping.PaperWhite` | `GNNitMathTests.cpp:1030` |
| 124 | Success | `NightWithGrandpa.GNNit.Clamping.Peak` | `GNNitMathTests.cpp:1172` |
| 125 | Success | `NightWithGrandpa.GNNit.Measurement.AverageLinearLuminanceClipping` | `GNNitMathTests.cpp:940` |
| 126 | Success | `NightWithGrandpa.GNNit.Measurement.AverageLinearLuminanceStride` | `GNNitMathTests.cpp:834` |
| 127 | Success | `NightWithGrandpa.GNNit.Measurement.ResolveDisplayPeakNits` | `GNNitMathTests.cpp:1383` |
| 128 | Success | `NightWithGrandpa.GNNit.Robustness.ClampPeakNaNPaperWhite` | `GNNitMathTests.cpp:1772` |
| 129 | Success | `NightWithGrandpa.GNNit.Robustness.InfContract` | `GNNitMathTests.cpp:1679` |
| 130 | Success | `NightWithGrandpa.GNNit.Robustness.NaNContract` | `GNNitMathTests.cpp:1449` |
| 131 | Success | `NightWithGrandpa.GNNit.Robustness.NaNNotSilentlyMaximised` | `GNNitMathTests.cpp:1604` |
| 132 | Success | `NightWithGrandpa.GNNit.TransferFunctions.Constants` | `GNNitMathTests.cpp:150` |
| 133 | Success | `NightWithGrandpa.GNNit.TransferFunctions.EV100Reference` | `GNNitMathTests.cpp:636` |
| 134 | Success | `NightWithGrandpa.GNNit.TransferFunctions.EVRoundTrip` | `GNNitMathTests.cpp:704` |
| 135 | Success | `NightWithGrandpa.GNNit.TransferFunctions.ExposureBiasCodeLanding` | `GNNitMathTests.cpp:549` |
| 136 | Success | `NightWithGrandpa.GNNit.TransferFunctions.PQDomainHandling` | `GNNitMathTests.cpp:378` |
| 137 | Success | `NightWithGrandpa.GNNit.TransferFunctions.PQPublishedAnchors` | `GNNitMathTests.cpp:204` |
| 138 | Success | `NightWithGrandpa.GNNit.TransferFunctions.PQRoundTrip` | `GNNitMathTests.cpp:312` |
| 139 | Success | `NightWithGrandpa.GNNit.TransferFunctions.SRGBPublishedValues` | `GNNitMathTests.cpp:415` |
| 140 | Success | `NightWithGrandpa.GNNit.TransferFunctions.SRGBRoundTrip` | `GNNitMathTests.cpp:499` |
| 141 | Success | `NightWithGrandpa.GNNit.TransferFunctions.SignalToNits` | `GNNitMathTests.cpp:761` |
| 142 | Success | `NightWithGrandpa.GNTerminal.DawnTimerIsTimeBasedAndWinsExactlyOnce` | `GNTerminalStateTests.cpp:2096` |
| 143 | Success | `NightWithGrandpa.GNTerminal.IdempotentUnderReentry` | `GNTerminalStateTests.cpp:1834` |
| 144 | Success | `NightWithGrandpa.GNTerminal.JumpscareHasADurationAndHandsOffToDeath` | `GNTerminalStateTests.cpp:2335` |
| 145 | Success | `NightWithGrandpa.GNTerminal.ReachabilityAndLogFormat` | `GNTerminalStateTests.cpp:1465` |
| 146 | Success | `NightWithGrandpa.GNTerminal.WinAndLoseAreMutuallyExclusive` | `GNTerminalStateTests.cpp:1948` |
| 147 | Success | `NightWithGrandpa.GNThreat.Anim.DelaysAreReadFromTheLiveInstance` | `GNThreatAnimHysteresisTests.cpp:770` |
| 148 | Success | `NightWithGrandpa.GNThreat.Anim.IdleAccumulatorDrivesTheOffDelay` | `GNThreatAnimHysteresisTests.cpp:685` |
| 149 | Success | `NightWithGrandpa.GNThreat.Anim.PatrolAndStandstillAreDistinctAssets` | `GNThreatAnimHysteresisTests.cpp:921` |
| 150 | Success | `NightWithGrandpa.GNThreat.Anim.PlayAnimRewindsToZero` | `GNThreatAnimHysteresisTests.cpp:1000` |
| 151 | Success | `NightWithGrandpa.GNThreat.Anim.WanderHysteresisDoesNotFlipPerFrame` | `GNThreatAnimHysteresisTests.cpp:525` |
| 152 | Success | `NightWithGrandpa.GNThreat.Collision.CapsuleSizes` | `GNNThreatCollisionTests.cpp:668` |
| 153 | Success | `NightWithGrandpa.GNThreat.Collision.GrandpaMeshesCarryPhysics` | `GNNThreatCollisionTests.cpp:1308` |
| 154 | Success | `NightWithGrandpa.GNThreat.Collision.MeshBlocksPawnOnly` | `GNNThreatCollisionTests.cpp:755` |
| 155 | Success | `NightWithGrandpa.GNThreat.Collision.MeshKeepsCollisionBodies` | `GNNThreatCollisionTests.cpp:969` |
| 156 | Success | `NightWithGrandpa.GNThreat.Collision.PhysicsActorIsTheRightBase` | `GNNThreatCollisionTests.cpp:581` |
| 157 | Success | `NightWithGrandpa.GNThreat.Collision.ProfileSurvivesBeginPlayReapply` | `GNNThreatCollisionTests.cpp:820` |
| 158 | Success | `NightWithGrandpa.GNThreat.Mesh.AnimationsDoNotScaleBones` | `GNNThreatCollisionTests.cpp:1621` |
| 159 | Success | `NightWithGrandpa.GNThreat.Mesh.RenderedHeightMatchesTheCapsule` | `GNNThreatCollisionTests.cpp:1509` |
| 160 | Success | `NightWithGrandpa.GNThreat.Perception.LoudnessLadderEscalates` | `GNThreatPerceptionTests.cpp:237` |
| 161 | Success | `NightWithGrandpa.GNThreat.Perception.NavProbeRefusesAFloorChange` | `GNThreatPerceptionTests.cpp:506` |
| 162 | Success | `NightWithGrandpa.GNThreat.Perception.NavProbeVerticalBoundIsSane` | `GNThreatPerceptionTests.cpp:635` |
| 163 | Success | `NightWithGrandpa.GNThreat.Perception.WalkStalksAndSprintCharges` | `GNThreatPerceptionTests.cpp:294` |
| 164 | Success | `NightWithGrandpa.GNVerbDriver.BatteryBandStaysFullAcrossANight` | `GNVerbDriverTests.cpp:981` |
| 165 | Success | `NightWithGrandpa.GNVerbDriver.BeatPastNightEndIsRejected` | `GNVerbDriverTests.cpp:478` |
| 166 | Success | `NightWithGrandpa.GNVerbDriver.CrouchIsAssertedPositively` | `GNVerbDriverTests.cpp:605` |
| 167 | Success | `NightWithGrandpa.GNVerbDriver.DefaultScriptRespectsItsConstraints` | `GNVerbDriverTests.cpp:847` |
| 168 | Success | `NightWithGrandpa.GNVerbDriver.EmptyScriptProducesNothing` | `GNVerbDriverTests.cpp:412` |
| 169 | Success | `NightWithGrandpa.GNVerbDriver.HoldReappliesMovementEveryTick` | `GNVerbDriverTests.cpp:749` |
| 170 | Success | `NightWithGrandpa.GNVerbDriver.JumpProducesNoiseAboveChargeThreshold` | `GNVerbDriverTests.cpp:307` |
| 171 | Success | `NightWithGrandpa.GNVerbDriver.TerminalLineIsAPollableContract` | `GNVerbDriverTests.cpp:1083` |
| 172 | Success | `NightWithGrandpa.GNVerbDriverFallGuard.IgnoresAJumpAndASmallDrop` | `GNVerbDriverFallGuardTests.cpp:664` |
| 173 | Success | `NightWithGrandpa.GNVerbDriverFallGuard.MarginBoundaryIsPinnedOnBothSides` | `GNVerbDriverFallGuardTests.cpp:1024` |
| 174 | Success | `NightWithGrandpa.GNVerbDriverFallGuard.RestoresALeftWorldPawn` | `GNVerbDriverFallGuardTests.cpp:450` |
| 175 | Success | `NightWithGrandpa.GNVerbDriverFallGuard.TerminalLineCarriesContainment` | `GNVerbDriverFallGuardTests.cpp:800` |
| 176 | Success | `NightWithGrandpa.GNVerbDriverFallGuard.TripSurvivesAReArm` | `GNVerbDriverFallGuardTests.cpp:912` |
| 177 | Success | `NightWithGrandpa.GameplayFactory.Acoustics.HallAttenuationAssetIsAuthoredWithNoConsumer` | `GameplayFactoryTests.cpp:539` |
| 178 | Success | `NightWithGrandpa.GameplayFactory.Acoustics.HearingHasNoCeilingSoGdd120mIsNotDelivered` | `GameplayFactoryTests.cpp:315` |
| 179 | Success | `NightWithGrandpa.GameplayFactory.Acoustics.TwoReverbZonesAreAuthoredAndDistinct` | `GameplayFactoryTests.cpp:462` |
| 180 | Success | `NightWithGrandpa.GameplayFactory.Chase.NoBeatRowIsAuthoredForFactoryAndAGThirdNeedsANewEnumerator` | `GameplayFactoryTests.cpp:1032` |
| 181 | Success | `NightWithGrandpa.GameplayFactory.Dilemma.AStalkedGrandpaInsideTheBeamIsAlwaysLethal` | `GameplayFactoryTests.cpp:625` |
| 182 | Success | `NightWithGrandpa.GameplayFactory.Night.TheAuthoredLevelIsBiggerThanItsAcousticClaim` | `GameplayFactoryTests.cpp:933` |
| 183 | Success | `NightWithGrandpa.GameplayFactory.Noise.NoHearingRangeMakesSprintSilentButKeepsWalkingALoudStalk` | `GameplayFactoryTests.cpp:751` |
| 184 | Success | `NightWithGrandpa.GameplayFactory.Threat.StalkOutrunsWalkingSoAHallChaseMustBeRun` | `GameplayFactoryTests.cpp:859` |
| 185 | Success | `NightWithGrandpa.GameplayPark.Acoustics.CrouchIsLocalNotSilent` | `GameplayParkTests.cpp:474` |
| 186 | Success | `NightWithGrandpa.GameplayPark.Acoustics.SprintOutrangesTheWholePark` | `GameplayParkTests.cpp:413` |
| 187 | Success | `NightWithGrandpa.GameplayPark.Acoustics.WalkIsHeardAcrossMostOfTheShortAxis` | `GameplayParkTests.cpp:345` |
| 188 | Success | `NightWithGrandpa.GameplayPark.Containment.ALegitimateDescentIsNotAFall` | `GameplayParkTests.cpp:1886` |
| 189 | Success | `NightWithGrandpa.GameplayPark.Containment.ARescuePointWithoutAFloorIsNeverUsed` | `GameplayParkTests.cpp:1954` |
| 190 | Success | `NightWithGrandpa.GameplayPark.Containment.RestoresAPawnThatLeftTheWorld` | `GameplayParkTests.cpp:1693` |
| 191 | Success | `NightWithGrandpa.GameplayPark.Containment.TheDatumNeverFollowsThePawnDown` | `GameplayParkTests.cpp:1820` |
| 192 | Success | `NightWithGrandpa.GameplayPark.Containment.TheDesignSpawnIsInsideThePark` | `GameplayParkTests.cpp:2051` |
| 193 | Success | `NightWithGrandpa.GameplayPark.Containment.TheInstrumentActuallyFindsAFloor` | `GameplayParkTests.cpp:1623` |
| 194 | Success | `NightWithGrandpa.GameplayPark.Dilemma.GameplayConeIsWiderThanTheVisibleCone` | `GameplayParkTests.cpp:887` |
| 195 | Success | `NightWithGrandpa.GameplayPark.Dilemma.ShellIsLethalInsideAndScareOutside` | `GameplayParkTests.cpp:796` |
| 196 | Success | `NightWithGrandpa.GameplayPark.Night.TheObjectiveIsATenthOfTheNightSoTheClockCannotBeIt` | `GameplayParkTests.cpp:953` |
| 197 | Success | `NightWithGrandpa.GameplayPark.Noise.FootstepCadenceIsHumanAtEveryGait` | `GameplayParkTests.cpp:1288` |
| 198 | Success | `NightWithGrandpa.GameplayPark.Noise.SprintIsReachableOnlyInsideAChaseBeat` | `GameplayParkTests.cpp:1058` |
| 199 | Success | `NightWithGrandpa.GameplayPark.Scene.SceneIdOrdinalsAreStable` | `GameplayParkTests.cpp:1180` |
| 200 | Success | `NightWithGrandpa.GameplayPark.Threat.ChargeOutrunsAFullStaminaSprint` | `GameplayParkTests.cpp:676` |
| 201 | Success | `NightWithGrandpa.GameplayPark.Threat.PatrolDiscMissesThePlazaAndTheObjective` | `GameplayParkTests.cpp:549` |
| 202 | Success | `NightWithGrandpa.GameplayPark.Threat.PatrolPatchMustContainHisOwnStalkGoal` | `GameplayParkTests.cpp:732` |
| 203 | Success | `NightWithGrandpa.Home.Assets.StairwellSpineIsAuthored` | `GameplayHomeTests.cpp:1503` |
| 204 | Success | `NightWithGrandpa.Home.Audio.Phase4BeatRowsArePinnedByName` | `GameplayHomeTests.cpp:1391` |
| 205 | Success | `NightWithGrandpa.Home.Audio.ReverbCoversTheAuthoredPlayerStartInPlan` | `GameplayHomeTests.cpp:2177` |
| 206 | Success | `NightWithGrandpa.Home.Chase.NoBeatRowIsAuthoredForHome` | `GameplayHomeTests.cpp:760` |
| 207 | Success | `NightWithGrandpa.Home.Clock.BatteryOutlivesTheNightSoItIsNotASecondClock` | `GameplayHomeTests.cpp:1671` |
| 208 | Success | `NightWithGrandpa.Home.Clock.PacingBudgetAfterChaseTwo` | `GameplayHomeTests.cpp:970` |
| 209 | Success | `NightWithGrandpa.Home.Envelope.AgentFitsAKhrushchyovkaStairwell` | `GameplayHomeTests.cpp:1268` |
| 210 | Success | `NightWithGrandpa.Home.Envelope.ParkDefaultsExceedFlatFootprint` | `GameplayHomeTests.cpp:1167` |
| 211 | Success | `NightWithGrandpa.Home.Fall.FallDeathResolvesOpenBeatAsCaptured` | `GameplayHomeTests.cpp:1067` |
| 212 | Success | `NightWithGrandpa.Home.Scene.FourLevelsFourSceneNames` | `GameplayHomeTests.cpp:604` |
| 213 | Success | `NightWithGrandpa.Loading.Widget.HoldsAtCompletion` | `GNLoadingScreenTests.cpp:1335` |
| 214 | Success | `NightWithGrandpa.Loading.Widget.IsBilingual` | `GNLoadingScreenTests.cpp:769` |
| 215 | Success | `NightWithGrandpa.Loading.Widget.IsSafeWhenNothingCallsIt` | `GNLoadingScreenTests.cpp:1520` |
| 216 | Success | `NightWithGrandpa.Loading.Widget.LabelsComeFromTheEnums` | `GNLoadingScreenTests.cpp:947` |
| 217 | Success | `NightWithGrandpa.Loading.Widget.LayoutSurvivesEveryViewport` | `GNLoadingScreenTests.cpp:1676` |
| 218 | Success | `NightWithGrandpa.Loading.Widget.LaysOutTheCanvas` | `GNLoadingScreenTests.cpp:533` |
| 219 | Success | `NightWithGrandpa.Loading.Widget.MakesNoNumberWithoutASource` | `GNLoadingScreenTests.cpp:985` |
| 220 | Success | `NightWithGrandpa.Loading.Widget.PercentIsTheOnlyNumber` | `GNLoadingScreenTests.cpp:1214` |
| 221 | Success | `NightWithGrandpa.Loading.Widget.PhasesAdvance` | `GNLoadingScreenTests.cpp:686` |
| 222 | Success | `NightWithGrandpa.Loading.Widget.ProgressIsMonotonicPerLoad` | `GNLoadingScreenTests.cpp:1139` |
| 223 | Success | `NightWithGrandpa.Loading.Widget.ReducedMotionStopsTheAtmosphere` | `GNLoadingScreenTests.cpp:1888` |
| 224 | Success | `NightWithGrandpa.Loading.Widget.SelfHealsWithoutInitialize` | `GNLoadingScreenTests.cpp:623` |
| 225 | Success | `NightWithGrandpa.Menu.Gate.ControllerTicksWhilePaused` | `GNMainMenuGateTests.cpp:269` |
| 226 | Success | `NightWithGrandpa.Menu.Gate.PlayDoesNotReloadTheRunningNight` | `GNMainMenuGateTests.cpp:196` |
| 227 | Success | `NightWithGrandpa.Menu.Gate.ShouldPresentMainMenu` | `GNMainMenuGateTests.cpp:101` |
| 228 | Success | `NightWithGrandpa.Menu.Widget.ControlsLegendIsBilingualAndHasNoNumerals` | `GNMenuWidgetTests.cpp:4826` |
| 229 | Success | `NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings` | `GNMenuWidgetTests.cpp:4646` |
| 230 | Success | `NightWithGrandpa.Menu.Widget.EnglishLabelsAgreeWithTheEnumMetadata` | `GNMenuWidgetTests.cpp:2782` |
| 231 | Success | `NightWithGrandpa.Menu.Widget.EntranceArrivesAndIsReversible` | `GNMenuWidgetTests.cpp:2577` |
| 232 | Success | `NightWithGrandpa.Menu.Widget.EveryStringHasARussianTranslation` | `GNMenuWidgetTests.cpp:2899` |
| 233 | Success | `NightWithGrandpa.Menu.Widget.LaysOutTheCanvas` | `GNMenuWidgetTests.cpp:291` |
| 234 | Success | `NightWithGrandpa.Menu.Widget.MainAndPausePagesHaveTheirRows` | `GNMenuWidgetTests.cpp:394` |
| 235 | Success | `NightWithGrandpa.Menu.Widget.NightResultOwnsTheInputMode` | `GNMenuWidgetTests.cpp:2333` |
| 236 | Success | `NightWithGrandpa.Menu.Widget.NightResultPageStatesTheOutcome` | `GNMenuWidgetTests.cpp:2126` |
| 237 | Success | `NightWithGrandpa.Menu.Widget.OptionColumnNamesEveryEnumRow` | `GNMenuWidgetTests.cpp:3627` |
| 238 | Success | `NightWithGrandpa.Menu.Widget.PagesAreTitledWithTheGame` | `GNMenuWidgetTests.cpp:1573` |
| 239 | Success | `NightWithGrandpa.Menu.Widget.PagesGroupTheDestructiveRow` | `GNMenuWidgetTests.cpp:2017` |
| 240 | Success | `NightWithGrandpa.Menu.Widget.PausePageStatesTheObjective` | `GNMenuWidgetTests.cpp:5058` |
| 241 | Success | `NightWithGrandpa.Menu.Widget.RowAppearanceFollowsItsState` | `GNMenuWidgetTests.cpp:1353` |
| 242 | Success | `NightWithGrandpa.Menu.Widget.RowCarriesItsOwnAction` | `GNMenuWidgetTests.cpp:472` |
| 243 | Success | `NightWithGrandpa.Menu.Widget.RowPaletteMeetsWCAAG` | `GNMenuWidgetTests.cpp:1222` |
| 244 | Success | `NightWithGrandpa.Menu.Widget.RowValueColumnCannotOverdrawItsLabel` | `GNMenuWidgetTests.cpp:3944` |
| 245 | Success | `NightWithGrandpa.Menu.Widget.SelectionStartsOnAPrimaryRow` | `GNMenuWidgetTests.cpp:2418` |
| 246 | Success | `NightWithGrandpa.Menu.Widget.SettingsBackRowNavigatesInsteadOfCycling` | `GNMenuWidgetTests.cpp:799` |
| 247 | Success | `NightWithGrandpa.Menu.Widget.SettingsLastRowIsBackAndSaysSo` | `GNMenuWidgetTests.cpp:734` |
| 248 | Success | `NightWithGrandpa.Menu.Widget.SettingsPageCarriesTheControlsLegend` | `GNMenuWidgetTests.cpp:4904` |
| 249 | Success | `NightWithGrandpa.Menu.Widget.SettingsPageEnumeratesEveryRow` | `GNMenuWidgetTests.cpp:949` |
| 250 | Success | `NightWithGrandpa.Menu.Widget.SettingsRowHasAValueColumn` | `GNMenuWidgetTests.cpp:629` |
| 251 | Success | `NightWithGrandpa.Menu.Widget.SettingsRowsCarryValues` | `GNMenuWidgetTests.cpp:550` |
| 252 | Success | `NightWithGrandpa.Menu.Widget.SpacingIsOnAFourPixelModule` | `GNMenuWidgetTests.cpp:1832` |
| 253 | Success | `NightWithGrandpa.Menu.Widget.TextComesFromTheEnums` | `GNMenuWidgetTests.cpp:1460` |
| 254 | Success | `NightWithGrandpa.Menu.Widget.TypeScaleHasHierarchy` | `GNMenuWidgetTests.cpp:1730` |
| 255 | Success | `NightWithGrandpa.Settings.CVars.GraphicsRowsWriteTheirCVars` | `GNReflexRowTests.cpp:731` |
| 256 | Success | `NightWithGrandpa.Settings.CVars.MenuRowsEmitCVarReceipts` | `GNReflexRowTests.cpp:996` |
| 257 | Success | `NightWithGrandpa.Settings.Log.MenuRefusalReachesTheCapture` | `GNReflexRowTests.cpp:922` |
| 258 | Success | `NightWithGrandpa.Settings.Log.PositiveControlReachesTheCapture` | `GNReflexRowTests.cpp:619` |
| 259 | Success | `NightWithGrandpa.Settings.Ownership.PreFixProfileLoadsConfigOwned` | `GNReflexRowTests.cpp:1347` |
| 260 | Success | `NightWithGrandpa.Settings.Reflex.RowIsDescribed` | `GNReflexRowTests.cpp:550` |
| 261 | Success | `NightWithGrandpa.Settings.Reflex.RowIsListed` | `GNReflexRowTests.cpp:464` |
| 262 | Success | `NightWithGrandpa.Tower.Audio.ShaftAttenuationIsOrphanedWhileReverbIsPlaced` | `GameplayTowerTests.cpp:762` |
| 263 | Success | `NightWithGrandpa.Tower.Nav.CoverageNeedsTheLevel` | `GameplayTowerTests.cpp:1148` |
| 264 | Success | `NightWithGrandpa.Tower.Traversal.ContractIsDeclaredNotAssumed` | `GameplayTowerTests.cpp:367` |
| 265 | Success | `NightWithGrandpa.Tower.Traversal.FallDeathIsAsymmetricAndPinned` | `GameplayTowerTests.cpp:703` |
| 266 | Success | `NightWithGrandpa.Tower.Traversal.FlashlightVerticalBoundDoesNotExemptTheDeckAbove` | `GameplayTowerTests.cpp:579` |
| 267 | Success | `NightWithGrandpa.Tower.Traversal.NavAgentStepHeightCannotBridgeADeck` | `GameplayTowerTests.cpp:495` |
| 268 | Success | `NightWithGrandpa.Tower.Traversal.NoJumpVelocityCanFixTheFirstGap` | `GameplayTowerTests.cpp:1196` |
| 269 | Success | `NightWithGrandpa.Tower.Traversal.StalkAcceptanceRadiusIsParkWideOnAParkSizedDeck` | `GameplayTowerTests.cpp:650` |
| 270 | Success | `NightWithGrandpa.Tower.Traversal.ThreatHasNoVerticalMotionAtAll` | `GameplayTowerTests.cpp:429` |

---

## 4. Test file → product files (final snapshot)

Direct quoted includes only. `Tests/GNTestAccessors.h` is a test helper and is not counted as a product. `GNGameTypes.h` is header-only (no `.cpp`) and is not counted either. `Listed` is the count in the 11:55 `-nullrhi` log; the two newest files are 0 by construction.

| Test file | Declared | Listed | Direct product headers (→ cpp) | Notes |
|---|---|---|---|---|
| `GNAudioDirectorTests.cpp` | 10 | 10 | `GNAudioDirector.h`, `GNUIStatics.h` | also the only file that includes `GNUIStatics.h` |
| `GNAudioFootstepTests.cpp` | 4 | 4 | `GNCharacter.h`, `GNAudioDirector.h` |  |
| `GNAudioVolumeTests.cpp` | 4 | 4 | `GNGameUserSettings.h`, `GNMenuSystem.h` |  |
| `GNChaseTests.cpp` | 14 | 14 | `GNCharacter.h`, `GrandpaNightGameMode.h`, `GNThreat.h` |  |
| `GNClothAssetTests.cpp` | 11 | 11 | `GNClothCollectionAuthor.h` |  |
| `GNCutsceneEndpointTests.cpp` | 11 | 11 | `GNCutsceneEndpoint.h`, `GNAudioDirector.h`, `GNVoiceSubsystem.h` |  |
| `GNDawnGateTests.cpp` | 1 | 1 | `GNCharacter.h`, `GrandpaNightGameMode.h` |  |
| `GNDefendTests.cpp` | 15 | 0 | `GNCharacter.h`, `GNThreat.h`, `GNHudWidget.h`, `GrandpaNightGameMode.h`, `GNHideVolume.h`, `GNPuddleVolume.h` | new during this audit; covers the two hide/puddle volumes |
| `GNFearToolsTests.cpp` | 15 | 15 | `GNCharacter.h`, `GNThreat.h` |  |
| `GNHideThreatTests.cpp` | 2 | 0 | `GNCharacter.h`, `GNThreat.h`, `GrandpaNightGameMode.h`, `GNHideVolume.h` | new during this audit; hidden-player threat behaviour |
| `GNHudWidgetTests.cpp` | 6 | 6 | `GNHudWidget.h` |  |
| `GNLoadingScreenTests.cpp` | 13 | 12 | `GNLoadingScreen.h`, `GNMenuWidget.h` |  |
| `GNMainMenuGateTests.cpp` | 3 | 3 | `GrandpaNightGameMode.h`, `GNMenuPlayerController.h`, `GNMenuSystem.h` |  |
| `GNMenuButtonAnimTests.cpp` | 16 | 16 | `GNMenuButtonAnim.h`, `GNMenuStyle.h`, `GNMenuWidget.h` |  |
| `GNMenuWidgetRenderTests.cpp` | 6 | 0 | `GNMenuButtonAnim.h`, `GNMenuWidget.h`, `GNNitCalibration.h` |  |
| `GNMenuWidgetTests.cpp` | 29 | 29 | `GNCharacter.h`, `GNGameUserSettings.h`, `GNHudWidget.h`, `GNMenuButtonAnim.h`, `GNMenuSystem.h`, `GNMenuWidget.h` |  |
| `GNModuleBoundaryTests.cpp` | 2 | 2 | none — reads `Source/GrandpaNight/GrandpaNight.Build.cs` (`:60`) | build gate, not a product-cpp test |
| `GNNThreatCollisionTests.cpp` | 8 | 8 | `GNThreat.h`, `GNCharacter.h` |  |
| `GNNitCalibrationWidgetTests.cpp` | 10 | 10 | `GNNitCalibration.h` |  |
| `GNNitMathTests.cpp` | 21 | 21 | `GNNitCalibration.h` |  |
| `GNPhysicalMaterialTests.cpp` | 5 | 5 | `GNPhysicalMaterialAuthor.h`, `GNAudioDirector.h` |  |
| `GNReflexRowTests.cpp` | 7 | 7 | `GNGameUserSettings.h`, `GNMenuSystem.h` |  |
| `GNSubtitleTests.cpp` | 8 | 8 | `GNAudioDirector.h`, `GNVoiceSubsystem.h` | reaches `GNSubtitleWidget.h` transitively (`GNVoiceSubsystem.h` includes it); no test constructs the widget |
| `GNTerminalStateTests.cpp` | 5 | 5 | `GrandpaNightGameMode.h`, `GNCharacter.h`, `GNCharacter.h` |  |
| `GNThreatAnimHysteresisTests.cpp` | 5 | 5 | `GNThreat.h` |  |
| `GNThreatPerceptionTests.cpp` | 4 | 4 | `GNThreat.h`, `GNCharacter.h` |  |
| `GNVerbDriverFallGuardTests.cpp` | 5 | 5 | `GNVerbDriver.h`, `GNCharacter.h` |  |
| `GNVerbDriverTests.cpp` | 8 | 8 | `GNVerbDriver.h`, `GNCharacter.h`, `GNThreat.h`, `GrandpaNightGameMode.h` |  |
| `GameplayFactoryTests.cpp` | 8 | 8 | `GNCharacter.h`, `GNThreat.h`, `GrandpaNightGameMode.h` |  |
| `GameplayHomeTests.cpp` | 11 | 11 | `GNCharacter.h`, `GrandpaNightGameMode.h`, `GNThreat.h`, `GNAudioPlayMap.h` | the only file that includes `GNAudioPlayMap.h` |
| `GameplayParkTests.cpp` | 18 | 18 | `GNCharacter.h`, `GNThreat.h`, `GrandpaNightGameMode.h` |  |
| `GameplayTowerTests.cpp` | 9 | 9 | `GNCharacter.h`, `GNThreat.h` |  |

### Area table

`Source files` is the union of product files directly included by that area's test files. Counts are declared / listed. Areas are assigned by automation path.

| Area | Test file(s) | Product source files | Tests | Test names |
|---|---|---|---|---|
| Audio: director / volume rows | `GNAudioDirectorTests.cpp`, `GNAudioVolumeTests.cpp` | `Source/GrandpaNight/GNAudioDirector.cpp`, `Source/GrandpaNight/GNGameUserSettings.cpp`, `Source/GrandpaNight/GNMenuSystem.cpp`, `Source/GrandpaNight/GNUIStatics.cpp` | 14 / 14 | EnumMirror, FootstepRateLimit, SurfaceVariants, VoiceIsolation, ClipInventory, MixerArc, MixerStateDump, SpatialToggle, ReverbSendRampIsDistanceShaped, ReverbGateIsOpenOnlyWhereTheEngineCanHonourIt, MusicGainIsAmplitudeNotPower, MusicTrimClampsToTheAdvertisedRange, VolumeRowsAreNotHDROnly, VolumeRowsAreOnTheSettingsPage |
| Audio: footsteps | `GNAudioFootstepTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNAudioDirector.cpp` | 4 / 4 | FiresOnPlayerMovement, RefusesAnUnknownPawnRatherThanInventingACadence, RePrimesTheCadenceOnAPawnSwap, EPhysicalSurfaceMapsOntoAGeneratedPool |
| Audio: reachability | `GameplayHomeTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNAudioPlayMap.cpp`, `Source/GrandpaNight/GNThreat.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 1 / 1 | AllThirteenZonesSurviveInTheExport |
| Build / module boundary | `GNModuleBoundaryTests.cpp` | `Source/GrandpaNight/GrandpaNight.Build.cs` | 2 / 2 | NoEditorOnlyDependency, GateDetectsUnrealEd |
| Chase | `GNChaseTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNThreat.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 14 / 14 | NoiseLadderSeparatesGaitThresholds, FootstepCadenceFollowsTheTwoSpeeds, FootstepRateLimitDrivesTheRealTick, ChaseTriggerFiresAtTheRightNoiseLevel, CHASE_1AndCHASE_2AreDistinctBeats, DrainPlanArithmeticIsSelfConsistent, DrainsAndRecoversMonotonically, ExhaustionBlocksSprintUntilReserveReturns, EscapeAndLoseGatesResolveAgainstRealLevels **FAIL**, FallDeathEndsCHASE_2, ThreatStateMappingIsDeclaredNotForced, ChaseLureReachesItsOwnGates, ContactMustBeEstablishedBeforeItCanBeLost, NoThreatIsNotContact |
| Cloth | `GNClothAssetTests.cpp` | `Source/GrandpaNight/GNClothCollectionAuthor.cpp` | 11 / 11 | AssetIsAClothAssetNotAMaterial, AssetHasSimulationData, PinMaskRoundTrips, SuspensionFlagRoundTrips, CensusFailsLoudlyOnAMaterial, SimSheetProvenance, SimMeshIsSkinnedToRealBones, RenderMeshIsPopulatedAndSkinned, SimStaysFiniteAndSeated, RenderMaterialIsTheProjectsCloth, SimConstraintsAreAuthored |
| Cutscenes | `GNCutsceneEndpointTests.cpp` | `Source/GrandpaNight/GNAudioDirector.cpp`, `Source/GrandpaNight/GNCutsceneEndpoint.cpp`, `Source/GrandpaNight/GNVoiceSubsystem.cpp` | 11 / 11 | AssetsAreRealSequences, CameraCutsAreBound, EventKeysExist, PayloadUsesTheContract, MissingSequenceIsLoud, DoubleFireGuardIsExact, MirrorWindowAdmitsTheFrameZeroKey, LevelMapIsExplicit, VoiceLinesResolve, ScriptTableMatchesTheAssets, ActuallyPlays |
| Dawn gate | `GNDawnGateTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 1 / 1 | WinRequiresALivePlayerInsideTheWorld |
| Defend: hide / breath / puddle / rain | `GNDefendTests.cpp`, `GNHideThreatTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNHudWidget.cpp`, `Source/GrandpaNight/GNThreat.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp`, `Source/GrandpaNight/Hide/GNHideVolume.cpp`, `Source/GrandpaNight/Hide/GNPuddleVolume.cpp` | 17 / 0 | RefusedWithNoVolume, EnterForcesTheTorchOffAndRefusesItBackOn, AnchorsMovement, ChaseForcesExit, SpaceHoldsBreathInsteadOfJumping, DeathClearsTheState, LeftVolumeEndsHide, PoolIsTheStaminaPool, ForcedExhaleIsExactlyTheStalkThreshold, LoudnessIsDerivedFromTheThreatRange, QuietBreathingDoesNotPromoteAWanderer, ReleaseIsSilentAndRecoveryStarts, LadderOnDryRainAndPuddle, MaskingKeepsWalkAudible, OneBarTwoSkins, HiddenPlayerIsNotKilledByProximity, HiddenPlayerIsStillHeardAtTheExhaleLoudness |
| Fear tools | `GNFearToolsTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNThreat.cpp` | 15 / 15 | ShippedTunablesMatchTheTranscription, DrainRateAndNightPacing, RecoveryAndBreakEvenDutyCycle, ClampsAtZeroAndNeverGoesNegative, ClampsAtCapacityOnRecovery, MonotonicWhileDraining, BandsMatchTheUISpecThresholds, FlickerStaysInRangeAndActuallyFlickers, ListenSurvivesAnEmptyBattery, ExhaustionLatchesUntilRearm, PeekRefusalsAndCost, ListenCostsStaminaNotBattery, DyingLightSitsBetweenStalkAndCharge, EveryVerbHasAKey, MovementFollowsTheCamera |
| HUD | `GNHudWidgetTests.cpp` | `Source/GrandpaNight/GNHudWidget.cpp` | 6 / 6 | FormatsEveryHourWithoutLocalisation, TurnsAmberOnlyPastHourFive, FadesInHoldsThenDisappears, WaitsForTheCutsceneNotJustTheDelay, IsBilingualAndCarriesNoNumerals, IsNotAbstractSoCreateWidgetCanBuildIt |
| Level: Factory | `GameplayFactoryTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNThreat.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 8 / 8 | HearingHasNoCeilingSoGdd120mIsNotDelivered, TwoReverbZonesAreAuthoredAndDistinct, HallAttenuationAssetIsAuthoredWithNoConsumer, AStalkedGrandpaInsideTheBeamIsAlwaysLethal, NoHearingRangeMakesSprintSilentButKeepsWalkingALoudStalk, StalkOutrunsWalkingSoAHallChaseMustBeRun, TheAuthoredLevelIsBiggerThanItsAcousticClaim, NoBeatRowIsAuthoredForFactoryAndAGThirdNeedsANewEnumerator |
| Level: Home | `GameplayHomeTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNAudioPlayMap.cpp`, `Source/GrandpaNight/GNThreat.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 10 / 10 | FourLevelsFourSceneNames, NoBeatRowIsAuthoredForHome, PacingBudgetAfterChaseTwo, FallDeathResolvesOpenBeatAsCaptured, ParkDefaultsExceedFlatFootprint, AgentFitsAKhrushchyovkaStairwell, Phase4BeatRowsArePinnedByName, StairwellSpineIsAuthored, BatteryOutlivesTheNightSoItIsNotASecondClock, ReverbCoversTheAuthoredPlayerStartInPlan |
| Level: Park | `GameplayParkTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNThreat.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 18 / 18 | WalkIsHeardAcrossMostOfTheShortAxis, SprintOutrangesTheWholePark, CrouchIsLocalNotSilent, PatrolDiscMissesThePlazaAndTheObjective, ChargeOutrunsAFullStaminaSprint, PatrolPatchMustContainHisOwnStalkGoal, ShellIsLethalInsideAndScareOutside, GameplayConeIsWiderThanTheVisibleCone, TheObjectiveIsATenthOfTheNightSoTheClockCannotBeIt, SprintIsReachableOnlyInsideAChaseBeat, SceneIdOrdinalsAreStable, FootstepCadenceIsHumanAtEveryGait, TheInstrumentActuallyFindsAFloor, RestoresAPawnThatLeftTheWorld, TheDatumNeverFollowsThePawnDown, ALegitimateDescentIsNotAFall, ARescuePointWithoutAFloorIsNeverUsed, TheDesignSpawnIsInsideThePark |
| Level: Tower | `GameplayTowerTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNThreat.cpp` | 9 / 9 | ContractIsDeclaredNotAssumed, ThreatHasNoVerticalMotionAtAll, NavAgentStepHeightCannotBridgeADeck, FlashlightVerticalBoundDoesNotExemptTheDeckAbove, StalkAcceptanceRadiusIsParkWideOnAParkSizedDeck, FallDeathIsAsymmetricAndPinned, ShaftAttenuationIsOrphanedWhileReverbIsPlaced, CoverageNeedsTheLevel, NoJumpVelocityCanFixTheFirstGap |
| Loading screen | `GNLoadingScreenTests.cpp` | `Source/GrandpaNight/GNLoadingScreen.cpp`, `Source/GrandpaNight/GNMenuWidget.cpp` | 13 / 12 | LaysOutTheCanvas, SelfHealsWithoutInitialize, PhasesAdvance, IsBilingual, LabelsComeFromTheEnums, MakesNoNumberWithoutASource, ProgressIsMonotonicPerLoad, PercentIsTheOnlyNumber, HoldsAtCompletion, IsSafeWhenNothingCallsIt, LayoutSurvivesEveryViewport, ReducedMotionStopsTheAtmosphere, RendersWithMeasuredContrast |
| Menu: button animation / settings rows | `GNMenuButtonAnimTests.cpp`, `GNMenuWidgetTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNGameUserSettings.cpp`, `Source/GrandpaNight/GNHudWidget.cpp`, `Source/GrandpaNight/GNMenuButtonAnim.cpp`, `Source/GrandpaNight/GNMenuStyle.cpp`, `Source/GrandpaNight/GNMenuSystem.cpp`, `Source/GrandpaNight/GNMenuWidget.cpp` | 18 / 18 | SpringsAreExactInDeltaTime, SpringsCarryMomentumAcrossAReversal, SpringsDoNotOvershoot, EveryReachableStateMeetsWCAAG, TheHoverWashIsNotTheAccentColour, DestructiveIsDistinguishableAtRest, TheAccentBarIsReportedHonestly, TheStateMachineIsResolvedInOnePlace, ARefusedRowRefusesVisiblyAndOnce, ReducedMotionRemovesTravelAndKeepsMeaning, TheBreathYieldsToInteraction, TheBreathIsBoundedAndAperiodic, TheEntranceStaggersInOrderAndIsExact, TheEntranceNeverHidesText, ContrastIsMeasuredOnTheCompositedRow, MenuStyleIsADerivationNotASecondPalette, AAModeAliasesResolveToTheirDeliveredRow, AARowNamesAStoredDLSSAlias |
| Menu: widget / gate / render | `GNMainMenuGateTests.cpp`, `GNMenuWidgetRenderTests.cpp`, `GNMenuWidgetTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNGameUserSettings.cpp`, `Source/GrandpaNight/GNHudWidget.cpp`, `Source/GrandpaNight/GNMenuButtonAnim.cpp`, `Source/GrandpaNight/GNMenuPlayerController.cpp`, `Source/GrandpaNight/GNMenuSystem.cpp`, `Source/GrandpaNight/GNMenuWidget.cpp`, `Source/GrandpaNight/GNNitCalibration.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 35 / 30 | ShouldPresentMainMenu, PlayDoesNotReloadTheRunningNight, ControllerTicksWhilePaused, RendersPixels, MainHoverRendersTheAnimatedState, SettingsRenders, PausePageRenders, NightResultPageRenders, LaysOutTheCanvas, MainAndPausePagesHaveTheirRows, RowCarriesItsOwnAction, SettingsRowsCarryValues, SettingsRowHasAValueColumn, SettingsLastRowIsBackAndSaysSo, SettingsBackRowNavigatesInsteadOfCycling, SettingsPageEnumeratesEveryRow, RowPaletteMeetsWCAAG, RowAppearanceFollowsItsState, TextComesFromTheEnums, PagesAreTitledWithTheGame, TypeScaleHasHierarchy, SpacingIsOnAFourPixelModule, PagesGroupTheDestructiveRow, NightResultPageStatesTheOutcome, NightResultOwnsTheInputMode, SelectionStartsOnAPrimaryRow, EntranceArrivesAndIsReversible, EnglishLabelsAgreeWithTheEnumMetadata, EveryStringHasARussianTranslation, OptionColumnNamesEveryEnumRow, RowValueColumnCannotOverdrawItsLabel, ControlsLegendMatchesTheRealBindings, ControlsLegendIsBilingualAndHasNoNumerals, SettingsPageCarriesTheControlsLegend, PausePageStatesTheObjective |
| NIT: calibration widget | `GNMenuWidgetRenderTests.cpp`, `GNNitCalibrationWidgetTests.cpp` | `Source/GrandpaNight/GNMenuButtonAnim.cpp`, `Source/GrandpaNight/GNMenuWidget.cpp`, `Source/GrandpaNight/GNNitCalibration.cpp` | 11 / 10 | RendersThePatch, LaysOutItsTree, TreeIsBuiltIdempotently, ButtonsGreyUntilActive, StepLabelsComeFromTheEnum, HDRGateDistinguishesItsTwoReasons, MeasureFailsCleanlyOutsideAWindow, PagesDoNotInheritMeasurements, ManualEntryCommitsOnEnter, FinishedSessionDoesNotRestart, ApplyAndCancelCloseTheScreen |
| NIT: math | `GNNitMathTests.cpp` | `Source/GrandpaNight/GNNitCalibration.cpp` | 21 / 21 | Constants, PQPublishedAnchors, PQRoundTrip, PQDomainHandling, SRGBPublishedValues, SRGBRoundTrip, ExposureBiasCodeLanding, EV100Reference, EVRoundTrip, SignalToNits, AverageLinearLuminanceStride, AverageLinearLuminanceClipping, ExposureBias, PaperWhite, Peak, CalibrationHostileInput, ResolveDisplayPeakNits, NaNContract, NaNNotSilentlyMaximised, InfContract, ClampPeakNaNPaperWhite |
| Physical materials | `GNPhysicalMaterialTests.cpp` | `Source/GrandpaNight/GNAudioDirector.cpp`, `Source/GrandpaNight/GNPhysicalMaterialAuthor.cpp` | 5 / 5 | AuthoredOrdinalsMatchTheCommittedTable, SharedMaterialIsRefused, MoreThanOneSurfaceIsResolvable, CensusDistinguishesTwoMeshes, MaterialInstanceNeedsTheOverrideFlag |
| Settings: CVars / Reflex | `GNReflexRowTests.cpp` | `Source/GrandpaNight/GNGameUserSettings.cpp`, `Source/GrandpaNight/GNMenuSystem.cpp` | 7 / 7 | RowIsListed, RowIsDescribed, PositiveControlReachesTheCapture, GraphicsRowsWriteTheirCVars, MenuRefusalReachesTheCapture, MenuRowsEmitCVarReceipts, PreFixProfileLoadsConfigOwned |
| Terminal state | `GNTerminalStateTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 5 / 5 | ReachabilityAndLogFormat, IdempotentUnderReentry, WinAndLoseAreMutuallyExclusive, DawnTimerIsTimeBasedAndWinsExactlyOnce, JumpscareHasADurationAndHandsOffToDeath |
| Threat | `GNNThreatCollisionTests.cpp`, `GNThreatAnimHysteresisTests.cpp`, `GNThreatPerceptionTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNThreat.cpp` | 17 / 17 | PhysicsActorIsTheRightBase, CapsuleSizes, MeshBlocksPawnOnly, ProfileSurvivesBeginPlayReapply, MeshKeepsCollisionBodies, GrandpaMeshesCarryPhysics, RenderedHeightMatchesTheCapsule, AnimationsDoNotScaleBones, WanderHysteresisDoesNotFlipPerFrame, IdleAccumulatorDrivesTheOffDelay, DelaysAreReadFromTheLiveInstance, PatrolAndStandstillAreDistinctAssets, PlayAnimRewindsToZero, LoudnessLadderEscalates, WalkStalksAndSprintCharges, NavProbeRefusesAFloorChange, NavProbeVerticalBoundIsSane |
| Verb driver | `GNVerbDriverTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNThreat.cpp`, `Source/GrandpaNight/GNVerbDriver.cpp`, `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 8 / 8 | JumpProducesNoiseAboveChargeThreshold, EmptyScriptProducesNothing, BeatPastNightEndIsRejected, CrouchIsAssertedPositively, HoldReappliesMovementEveryTick, DefaultScriptRespectsItsConstraints, BatteryBandStaysFullAcrossANight, TerminalLineIsAPollableContract |
| Verb driver: fall guard | `GNVerbDriverFallGuardTests.cpp` | `Source/GrandpaNight/Character/GNCharacter.cpp`, `Source/GrandpaNight/GNVerbDriver.cpp` | 5 / 5 | RestoresALeftWorldPawn, IgnoresAJumpAndASmallDrop, TerminalLineCarriesContainment, TripSurvivesAReArm, MarginBoundaryIsPinnedOnBothSides |
| Voice / subtitles | `GNSubtitleTests.cpp` | `Source/GrandpaNight/GNAudioDirector.cpp`, `Source/GrandpaNight/GNSubtitleWidget.cpp` (transitive only), `Source/GrandpaNight/GNVoiceSubsystem.cpp` | 8 / 8 | ManifestIsWellFormed, AllFortyFourIdsResolve, RuEnMappingIsBijectiveAndTotal, AllFilesArePcm16Mono48k, SubtitleWindowWithinAudio, SetLanguageFlipsResolutionAndIsIdempotent, BadIdAndMissingFileAreRefused, MidPlaybackLanguageSwitchKeepsLineId |

---

## 5. Product areas with ZERO tests (final snapshot)

Inventory: **28** product `.cpp` files under `Source/GrandpaNight/` (tests excluded). Of those, **22** are directly included by at least one test file, **1** is reached only transitively (`GNSubtitleWidget.cpp`), and **5** are covered by no test file — four live systems plus module boilerplate. The four are ranked by risk to the player-facing product.

| Rank | Product file | Lines | Role, and where it is live on the player path | Zero-test evidence |
|---|---|---|---|---|
| 1 | `Source/GrandpaNight/GNSpatialDownmix.cpp` | 953 | Channel-count-aware submix fold. Attached to the master submix at `GNAudioDirector.cpp:434`, state logged at `:442-443`; also referenced by `GNAudioPlayMap.cpp:384`, `GNVoiceSubsystem.cpp`, `GNCutsceneReceiver.cpp`. Every sound in the game passes through its gain matrix. | No test includes `GNSpatialDownmix.h`; string `SpatialDownmix` has **0 matches** across all `Tests/*.cpp`. The class is `UGNSpatialDownmixLibrary` at `GNSpatialDownmix.h:489`. |
| 2 | `Source/GrandpaNight/GNAudio24.cpp` | 452 | 24-bit WAV ingest. Included by `GNAudioDirector.cpp:19`; its `UGNFloatProceduralWave` (`GNAudio24.h:88`) is constructed for 24-bit/float cues at `GNAudioDirector.cpp:2083` and `:2111`, and the check at `:2107` decides the format. | No test includes `GNAudio24.h`; string `Audio24` has **0 matches** in `Tests/*.cpp`. |
| 3 | `Source/GrandpaNight/GNCutsceneReceiver.cpp` | 950 | The receiving half of the three Sequencer cutscenes: validates payloads and dispatches voice lines, stings, flags and input. Constructed as a default subobject at `GNCutsceneEndpoint.cpp:135`; `HandleCutsceneEvent` is called at `:988` (script-table route) and `:1149` (asset walk). | No test includes `GNCutsceneReceiver.h`; every test-side mention is a **comment** (`GNCutsceneEndpointTests.cpp:13`, `:100`, `:133`, `:585`, `:1239`). The endpoint tests never call `MirrorEventsInWindow` (only comments at `:743`, `:790`, `:838`), so `HandleCutsceneEvent` never executes headless. Class at `GNCutsceneReceiver.h:117`. |
| 4 | `Source/GrandpaNight/GNShotDirector.cpp` | 692 | Camera shot list. Class `AGNShotDirectorActor` at `GNShotDirector.h:172`; `PlayCutscene` is defined at `GNShotDirector.cpp:142` and called **nowhere** outside its own header/cpp (other mentions are comments at `GrandpaNightGameMode.cpp:3080`, `:3117` and `.h:945`). The GameMode iterates the actor only on the stop path (`GrandpaNightGameMode.cpp:3103`). **Not placed in any shipped level.** | No test includes `GNShotDirector.h`; the only test mention is a comment at `GNCutsceneEndpointTests.cpp:278`. |
| — | `Source/GrandpaNight/GrandpaNight.cpp` | 5 | Module boilerplate: `IMPLEMENT_PRIMARY_GAME_MODULE` at `:5`. Not a player-facing system; excluded from the ranking. | No test includes `GrandpaNight.h` (0 matches). |

### Moved out of the zero list during this audit — authored but not yet run

`Source/GrandpaNight/Hide/GNHideVolume.cpp` (62 lines) and `Source/GrandpaNight/Hide/GNPuddleVolume.cpp` (58 lines) were zero-covered at the first scan. Both are now directly included by **`GNDefendTests.cpp:62`** and **`:63`**, which spawns the volumes at `:202`–`:212` and exercises the hide/puddle state machine from `:262` onward; `GNHideThreatTests.cpp:45` adds hidden-player threat coverage. Both files are **untracked and postdate the 11:55 log**, so this coverage is authored but **unverified by any suite receipt** — do not count it as green until the next run.

Their placement status is unchanged: neither class name appears in any shipped `.umap` (scan below), and no C++ code spawns them, so the mechanic is dormant in the shipped levels even though the classes now have tests.

### Map-scan control

Each shipped `.umap` was scanned for ASCII and UTF-16LE class-name strings. Positive controls (`PlayerStart`, `BP_Threat`) and a cross-map negative control (`SM_Park_Lamp`, present only in the park) prove the instrument sees the name table:

| Map | PlayerStart | BP_Threat | SM_Park_Lamp | HideVolume | PuddleVolume | ShotDirector | CutsceneEndpoint |
|---|---|---|---|---|---|---|---|
| `L_FactoryNight.umap` | 6 | 7 | 0 | **0** | **0** | **0** | **0** |
| `L_HomeDawn.umap` | 5 | 7 | 0 | **0** | **0** | **0** | **0** |
| `L_ParkNight.umap` | 7 | 6 | 2 | **0** | **0** | **0** | **0** |
| `L_TowerNight.umap` | 8 | 7 | 0 | **0** | **0** | **0** | **0** |

`GNCutsceneEndpoint` and `GNCharacter` are also 0 in every map, but that is expected: the GameMode spawns both in code. For the shot director and the two volumes there is **no spawner anywhere in C++** either — grep finds the classes only in their own files and in `GNCharacter`'s registration functions — so the zero is a real "not on the shipped player path", not merely "not placed". Caveat: a Blueprint subclass with an unrelated name could spawn them without appearing under these strings; nothing in C++ does.

### Also thin, but not zero

- `Source/GrandpaNight/GNSubtitleWidget.cpp` — zero direct includes. Reached only because `GNVoiceSubsystem.h` includes `GNSubtitleWidget.h`; no test constructs a `UGNSubtitleWidget` or reads its layout. Treat its coverage as **unproven**, not as covered by the voice tests.
- `Source/GrandpaNight/GNUIStatics.cpp` — one referencing file (`GNAudioDirectorTests.cpp`), and only as a helper include.
- `Source/GrandpaNight/GNAudioPlayMap.cpp` — one referencing file (`GameplayHomeTests.cpp`).

---

## 6. Cross-check of the claimed counts, and two receipt corrections

**What holds for the suite of record.** 270 found == 270 started == 270 completed, **MISSING 0**. The one red is the by-design `EscapeAndLoseGatesResolveAgainstRealLevels` (`testrun_w99e1_nullrhi.log.copy:4942`). Every one of the 270 log paths resolves to a current declaration; **no stale-log test exists**, and **no test in the log was silently skipped**.

**The 24 declared-but-unlisted tests split cleanly.** Seven are the `NonNullRHI` render population (§2a) — a documented gating difference. Seventeen are **post-receipt additions** (§2b) created at 15:57 and 16:05, after the 11:55 run; they could not have been listed and are not skips. They are coverage the suite of record does not yet include.

**Correction 1 — the RHI population's "last measurement" is stale in `AGENTS.md` §4.** That row says the last RHI measurement is **263 / 262 / 1** on `_staging/testrun_w91e_rhi.log` (2026-11-05). Two newer RHI runs exist:

| RHI receipt | Date | Found | Success | Fail |
|---|---|---|---|---|
| `_staging/testrun_w250_rhi_rhi.log` | 2026-11-14 15:21 | 269 | 267 | 2 |
| `_staging/testrun_w251_rhi_rhi.log` | 2026-11-14 15:28 | 269 | 268 | 1 |

Both command lines lack `-nullrhi`, and both pre-date the 5.9 migration (`ce1fa9e`), so **neither is a HEAD receipt**. At HEAD the RHI population has **not been run**. Arithmetic from the log-time source gives 270 + 7 = **277** if all render tests pass; a run of the current tree would also include the 17 in-flight tests (294 declared). Neither number is a receipt — do not quote them as one.

**Correction 2 — never pair counts from different builds.** 270 is this `-nullrhi` run. 263 is `w91e` (2026-11-05). 269 is `w250`/`w251` (2026-11-14). 277 is log-time arithmetic; 294 is the current declaration count, not a run. Each is a different build or no build at all.

**Mapping note.** `GNModuleBoundaryTests.cpp` (2 tests) includes no product header because its subject is `Source/GrandpaNight/GrandpaNight.Build.cs`, read at `:60`. It is a **build gate**, not a product-code test, and is counted under "Build / module boundary" in §4.

---

## 7. Bottom line

- **270 tests listed and completed** under `-nullrhi` (269 Success / 1 Fail), **0 missing**, **0 stale**. **294 tests are declared** at the 16:09:31 snapshot across 32 files: the 270 log tests + 7 `NonNullRHI` render tests + 17 post-receipt additions.
- **Four player-facing product files have zero test coverage** beyond `GrandpaNight.cpp`'s 5-line module boilerplate: `GNSpatialDownmix.cpp` (953 lines) and `GNAudio24.cpp` (452 lines) on the live audio path, `GNCutsceneReceiver.cpp` (950 lines, unreachable headless), and `GNShotDirector.cpp` (692 lines, no `PlayCutscene` caller, not placed).
- **The two hide/puddle volumes moved out of the zero list during this audit** — untracked `GNDefendTests.cpp`/`GNHideThreatTests.cpp` cover them — but that coverage has not been run, and neither volume is placed in any shipped map.

**Receipt path:** `E:\GNight\_staging\roadmap\test_roster.md`.
