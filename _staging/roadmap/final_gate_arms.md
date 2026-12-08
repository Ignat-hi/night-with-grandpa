# Final gate — consolidated sabotage-arm matrix

**Lane:** test-sabotage-audit follow-up (collation only). **Date:** 2026-12-07.
**Read-only everywhere except this file.** No `Source/`, `Config/`, `Content/` edit, no build,
no suite, no editor, no git command.

**What this file is.** One arm = **one product edit → one named test that must go red**, with the
product line, the expected failure, the restore step, and whether it has ever been run. It is the
target list for the final gate lane, which runs after w12 / w14 / w15 report.

**What it is not.** A claim that any arm has been run. Only **three** arms in the whole tree have
an executed sabotage receipt (all w9). Everything else is a recipe. Where the expected failure
text has not been observed, the cell says `UNVERIFIED` — it is not predicted prose.

> ✅ **UPDATE 2026-12-07/08 — SUPERSEDED: all 40 executable arms have now been run** by the final
> gate lane (plus W14-07b bonus, the 4 w12 arms by receipt, and **two corrected follow-ups
> W9-04b/W9-11b**). **41 red of 43 inline runs, 0 BLOCKED, 0 named tests unproven** — the two
> original GREEN recipes (W9-04, W9-11) are kept as recorded, and both gaps were closed by their
> follow-ups. Results: **§0.3**; per-arm evidence: `_staging/roadmap/gate_ledger.md`. The
> "UNVERIFIED" cells below are kept as the pre-run record.

---

## 0. Snapshot and the one precondition that gates everything

### 0.1 The suite of record is NOT for the current tree

`_staging/testrun_w9_final2_nullrhi.log.copy`:

- `:2844` `Found 287 automation tests based on 'GrandpaNight+NightWithGrandpa'`
- own re-count: **287 completed = 286 Success + 1 Fail**, `MISSING 0`; the only red is the
  by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
  (`:5287`).

**It contains none of the tests this matrix's newer arms depend on.** Verified by grep on that
copy, 2026-12-07:

| Test family | Source | Occurrences in the 287 receipt |
|---|---|---|
| `GrandpaNight.Hud.StaminaBar.*` (4, w13) | `Tests/GNHudWidgetTests.cpp:427/473/544/637` | **0** |
| `NightWithGrandpa.Voice.*` (9, w14) | `Tests/GNVoiceTriggerTests.cpp:214…673` | **0** |
| `GrandpaNight.Audio.RelevelSkipsRetiringVoice` / `…MusicTrimSkipsTheRetiringBed` (2, w15) | `Tests/GNAudioDirectorTests.cpp:3741/3779` | **0** |

w14 and w15 are EDIT-ONLY lanes: **no build has compiled their files** (their own receipts say so
in §7 and §5 respectively). So the final gate lane must:

1. build the merged tree (`_staging\rebuild_and_launch.ps1` order — kill → build → relaunch;
   never hand-roll UBT while `UnrealEditor.exe` lives);
2. run `_staging\run_suite.ps1 -Tag <name>` (`-nullrhi`) and capture the baseline;
3. confirm every test named in this file appears in `Found N` before running its arm. **A test
   absent from the baseline is a blocked arm, and the absence is the finding** — do not substitute
   a similar test.

### 0.2 Pins used below

| File | Pin |
|---|---|
| `GNHudWidget.cpp` | w13 §0 sha256 `eedb09e64d65a6cd0b5faba9651bd67bb6a402a0fac7073e1376ada616a83c27`, 481 lines; **all w13 lines re-read this session and still correct** |
| `GNHudWidgetTests.cpp` | w13 after-hash `d3affc63c13bd6757f765d5ba0e2f334f7df95f6a8ddf09794b9094cd57b7b4a`, 724 lines |
| `GNCharacter.cpp` | w9 final2 tree; all W9 lines below re-read this session (2,943 lines in worktree) |
| `GNThreat.cpp` | w9 final2 tree; D3 gate at `:2314-2318`, re-read this session |
| `GNAudioPlayMap.cpp` / `GrandpaNightGameMode.cpp|.h` | w14 receipt bytes; anchors `:358-362`, `:652`, `:1797`, `:2909`, `:3472`, `:3479`, `:3490`, `h:496-498` re-read this session |
| `GNAudioDirector.cpp` | w15 receipt sha256[0:16] `d8e7c80c65aac06a`, 3,599 lines; `:1833-1841`, `:1876`, `:2026`, `:1883` re-read this session |
| `GNAudioDirectorTests.cpp` | current file; exact assertion lines quoted below (the w15 receipt's test-line pointers are stale — §9.4) |

⚠ The tree is shared with live lanes. **Re-locate by symbol before every build; do not inherit a
line from this file if `git diff` shows the file moved.**

### 0.3 EXECUTED THIS WAVE — 2026-12-07/08, final gate lane

**Every number below comes from a command run in this lane.** Baseline before any arm:
**302 found / 301 Success / 1 Fail / MISSING 0** `-nullrhi`, the single red the by-design
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`. Every named test
was confirmed present and Success in that baseline before its arm ran. Full per-arm evidence
(edit, build, suite arithmetic, exact assertion lines, restore sha256) is in
**`_staging/roadmap/gate_ledger.md`**; suite copies are `_staging/testrun_gate_<arm>_nullrhi.log.copy`.

**Summary: 40 matrix arms executed (plus 1 bonus W14-07b and 2 corrected follow-ups W9-04b/W9-11b)
— 41 red of 43 inline runs, 0 BLOCKED, 0 named tests unproven**; 4 w12 arms executed-by-receipt,
not re-run. The two original GREEN recipes are kept as recorded; both gaps were closed by their
follow-ups.

| Arm | Named test | Observed | Ledger |
|---|---|---|---|
| W9-04 | `Defend.Hide.RefusedWithNoVolume` | **GREEN — recipe could not fail**: the deleted guard is redundant; the path below reaches the same refusal. **Closed by W9-04b** | `gate_ledger.md` W9-04 |
| **W9-04b** | same | **RED** — `Expected 'SetHiding(true) with an empty registry leaves the pawn visible' to be false.` `GNDefendTests.cpp(290)`; 302/300/2 | W9-04b |
| W9-05 | `…Hide.EnterForcesTheTorchOffAndRefusesItBackOn` | RED — `GNDefendTests.cpp(341)` `(344)` | W9-05 |
| W9-06 | `…Hide.AnchorsMovement` | RED — `(399)` | W9-06 |
| W9-07 | `…Hide.SpaceHoldsBreathInsteadOfJumping` | RED — `(489)` `(494)`; cross-red `Hide.DeathClearsTheState` `(544)` | W9-07 |
| W9-08 | `…Hide.DeathClearsTheState` | RED — `(548)` `(549)` `(551)` | W9-08 |
| W9-09 | `…Hide.LeftVolumeEndsHide` | RED — `(599)` | W9-09 |
| W9-10 | `…Breath.PoolIsTheStaminaPool` | RED — `(647)` `(685)` `(687)` `(692)` `(696)`; cross-red `ForcedExhale…` | W9-10 |
| W9-11 | `…Breath.LoudnessIsDerivedFromTheThreatRange` | **GREEN — recipe could not fail**: the test's range assertion goes through `AGrandpaNightGameMode::GetHideBreathLoudness`, not the character's literal. **Closed by W9-11b** | W9-11 |
| **W9-11b** | same | **RED** — `Expected 'at a 1000 cm range the same 3 m carries 300/1000 = 0.30 - a literal 0.075 cannot pass this' to be 0.300000, but it was 0.075000 and outside tolerance 0.000001.` `GNDefendTests.cpp(819)`; 302/300/2 | W9-11b |
| W9-12 | `…Breath.QuietBreathingDoesNotPromoteAWanderer` | RED — `(882)`; cross-reds `LoudnessIsDerived…` `(784)`, `HiddenPlayerIsStillHeard…` `GNHideThreatTests.cpp(341)` | W9-12 |
| W9-13 | `…Breath.ReleaseIsSilentAndRecoveryStarts` | RED — `(943)` | W9-13 |
| W9-14 | `…Puddle.LadderOnDryRainAndPuddle` | RED — `(1036)` | W9-14 |
| W9-15 | `…Rain.MaskingKeepsWalkAudible` | RED — `(1095)`; cross-red `LadderOnDryRainAndPuddle` `(1008)` `(1036)` | W9-15 |
| W9-16 | `…Hud.OneBarTwoSkins` | RED — `GNDefendTests.cpp(1135)`; cross-red `Hud.StaminaBar.VisibleOnlyDuring…` `GNHudWidgetTests.cpp(433)`. Run contaminated by the W9-15 mtime trap; named red attributable | W9-16 |
| W9-17 | `…Threat.HiddenPlayerIsStillHeardAtTheExhaleLoudness` | RED — `GNHideThreatTests.cpp(345)` | W9-17 |
| W13-01 | `Hud.StaminaBar.VisibleOnlyDuringAChaseOrAHide` | RED — `(438)`; cross-red `Defend.Hud.OneBarTwoSkins` `(1136)` `(1138)` | W13-01 |
| W13-02 | same | RED — `(438)`; cross-red `(1136)` `(1138)` | W13-02 |
| W13-03 | same | RED — `(433)`; cross-red `(1135)` | W13-03 |
| W13-04 | `…ColourBandsFlipExactlyAtTheirEdges` | RED — `(496)` | W13-04 |
| W13-05 | same | RED — `(501)` | W13-05 |
| W13-06 | `…PaletteIsTheClockPairPlusOneDirtyRed` | RED — `(647)`; **`ColourBands…` stayed Success — confirms §9.1** | W13-06 |
| W13-07 | `…ColourBandsFlipExactlyAtTheirEdges` | RED — `(496)`; cross-red `Pulses…` `(565)` | W13-07 |
| W13-08 | `…PulsesAtTwoHertzOnlyWhenLowAndHeld` | RED — `(552)`; cross-red `OneBarTwoSkins` `(1150)` | W13-08 |
| W13-09 | same | RED — `(560)` | W13-09 |
| W13-10 | same | RED — `(574)`; cross-red `OneBarTwoSkins` `(1158)` | W13-10 |
| W13-11 | same | RED — `(574)`; cross-red `OneBarTwoSkins` `(1156)` | W13-11 |
| W13-12 | `…PaletteIsTheClockPairPlusOneDirtyRed` | RED — `(647)` | W13-12 |
| W13-13 | same | RED — `(647)` | W13-13 |
| W14-01 | `Voice.PlayMap.EveryLevelCueNamesARealLine` | RED — `(260)` `(264)` `(266)`; cross-reds `DriverFiresEachRowOnce` `(413)` `(420)`, `CutsceneOwned…` `(707)` | W14-01 |
| W14-02 | `…PlayMap.LevelCueRowsAreUniqueAndSorted` | RED — `(316)`; cross-reds `DriverFires…` `(431)`, `EveryLevelCue…` `(241)` | W14-02 |
| W14-03 | `…PlayMap.ShouldFireLevelCue` | RED — `(360)` `(363)` | W14-03 |
| W14-04 | `…LevelCue.DriverFiresEachRowOnce` | RED — `(413)` `(420)` `(431)` `(438)` `(444)` | W14-04 |
| W14-05 | `…Voice.Flashlight.FirstUseFiresOnce` | RED — `(510)` | W14-05 |
| W14-06 | `…Voice.Sprint.RisingEdgeOnlyOnce` | RED — `(544)` | W14-06 |
| W14-07 | `…Voice.Carousel.ProximityPredicate` | RED (`<=` variant) — `(574)` | W14-07 |
| W14-07b | same | RED (level-check variant, bonus) — `(582)` `(584)` | W14-07b |
| W14-08 | `…Voice.LevelCue.TowerHourZeroFallback` | RED — `(648)`; cross-red `EveryLevelCue…` `(241)` | W14-08 |
| W14-09 | `…PlayMap.CutsceneOwnedLinesAreNotDoubleOwned` | RED — `(741)` `(767)`; cross-red `ProximityPredicate` `(572)` | W14-09 |
| W15-A | `Audio.RelevelSkipsRetiringVoice` | RED — `GNAudioDirectorTests.cpp(3772)`; cross-red `MusicTrimSkips…` `(3875)` `(3895)` | W15-A |
| W15-B | `Audio.MusicTrimSkipsTheRetiringBed` | RED — `(3895)` ×2; lines `releveled=2 retiring_skipped=0` | W15-B |
| W15-C | same | RED — `(3875)`; EAR `retiring_skipped=0` | W15-C |
| W15-D | same | RED — `(3895)`; trim `retiring_skipped=0` | W15-D |
| w12-1 | `Loading.Widget.RendersWithMeasuredContrast` | **by receipt** — 307/2, `GNLoadingScreenTests.cpp(2423)` | `w12_render_fix_receipt.md` §3 |
| w12-2 | same | **by receipt** — 307/2, `GNLoadingScreenTests.cpp(2569)` | §3 |
| w12-3 | `Menu.Widget.RendersPixels` | **by receipt** — 307/2, `GNMenuWidgetRenderTests.cpp(831)` | §3 |
| w12-4 | `Loading.Widget.RendersWithMeasuredContrast` | **by receipt** — 307/2, `GNLoadingScreenTests.cpp(2417)` | §3 |

**NOT LOAD-BEARING (0 tests):** the two original recipes W9-04 and W9-11 could not fail their
named test (mechanisms above), and both gaps are closed by **W9-04b** and **W9-11b** — the tests
themselves are proven load-bearing. **BLOCKED (0):** every named test appeared in the baseline
roster. **Total inline runs: 43 (41 red).**

**mtime trap, recorded because it contaminated one run:** `Copy-Item` restores the backup's old
`LastWriteTime`, so UBT skipped dependents of a restored header and W9-15's `RainMaskingFactor=0.5`
stayed live in the linked binary during W9-16's run. Fixed by touching every restored file
(`(Get-Item $dst).LastWriteTime=(Get-Date)`) and resyncing (`_staging/gate_repair_build.log`, 27
actions; suite back to 302/301/1). Every arm after W9-16 shows its own TU compiled, and header
arms show dependents recompiled.

**Final gate, this tree (2026-12-08):** full-lint build `_staging/gate_final_build.log`
(**re-run after the two follow-ups were restored**; `LINT: PASS - 0 findings across 61 translation
units` `:7`, `Result: Succeeded` `:210`, no `-SkipLint`; identical pre-follow-up run kept as
`gate_final_build_pre_followups.log`). Final RHI suite `_staging/testrun_gate_final_rhi.log.copy`
— **309 found / 308 Success / 1 Fail / MISSING 0**, only red the by-design chase test
(`_staging/gate_final_suite_runner_post_followups.log`). ⚠ The lint gate itself has an instrument defect:
under **Windows PowerShell 5.1** its `Invoke-External` reads an empty `$proc.ExitCode`, so
`-RefreshDb` reports UBT success as "generation failed (exit )" and `--verify-config` fail-closes
despite printing `No config errors detected`; under **pwsh 7.6.10** both pass. The final build was
therefore run under pwsh (`_staging/gate_final_build_attempt1.log` / `attempt2.log` keep the 5.1
fail-closed receipts).

---

## 1. Arm count per lane

| Lane | Source receipt / spec | Arms named | EXECUTED | TO-RUN | Status |
|---|---|---:|---:|---:|---|
| w9 — DEFEND verbs | `_staging/roadmap/w9_defend_receipt.md` | **17** | **17** (3 before + 14 this wave) **+ 2 follow-ups** | **0** | 19 runs; 2 original recipes could not fail, both closed by W9-04b/W9-11b — 0 tests unproven |
| w13 — HUD stamina bar | `_staging/roadmap/w13_hud_bar_tests_receipt.md` §3 | **13** | **13** (this wave) | **0** | all 13 red |
| w14 — voice triggers | `_staging/roadmap/w14_voice_triggers_receipt.md` §5 | **9** (10 variants) | **9 + W14-07b bonus** (this wave) | **0** | all red; both W14-07 variants measured |
| w15 — audio D1 | `_staging/roadmap/w15_audio_chain_d1_receipt.md` §4 | **4** | **4** (this wave) | **0** | all 4 red |
| w12 — render fix | `w12_render_fix_receipt.md` §3 | 4 | **4** | 0 | **EXECUTED-BY-RECEIPT** — not re-run this wave |
| physicsasset / metasound / aaa gates | design docs | 7+9+1 planned | 0 | 0 | **NOT EXECUTABLE** — the tests do not exist (§8) |
| **Total** | | **47 + 10 planned** | **47 + 2 follow-ups** | **0** | |

**This wave's bottom line:** 40 matrix arms + 1 bonus + 2 corrected follow-ups executed inline —
**41 red of 43 runs, 0 BLOCKED, 0 named tests unproven** (the two original GREEN recipes W9-04 and
W9-11 are superseded by W9-04b/W9-11b, both red) — plus the 4 w12 arms executed-by-receipt
(not re-run). Per-arm evidence: §0.3 and `_staging/roadmap/gate_ledger.md`.

---

## 2. How to read an arm row

Format per arm: `ID · product file:line · exact edit · test that must fail · expected failure
text · restore · last proven by`.

- **Exact edit** is textual: replace A with B, or delete the named block. One edit per arm.
- **Expected failure text** quotes the test's own assertion string where it exists in source;
  where the arm has never run, the cell says `UNVERIFIED — never executed`. UE prints it as
  `Error: Expected '<text>' to be <expected>…` followed by `[<file>(<line>)]`.
- **Restore** is always: revert the single edit, re-grep the sabotage marker for 0, rebuild.
  w9 proved a batch restore byte-exact (`grep SABOTAGE-W9` → 0 hits) and re-ran the full suite.
- **Last proven by**: `EXECUTED` only when a log line is cited.

---

## 3. Lane W9 — DEFEND (17 arms)

### 3.1 EXECUTED-DONE (3)

Receipt: `_staging/roadmap/w9_defend_receipt.md` §5. Batch build `_staging/w9_build_sab.log:9`
`LINT: PASS`, `:207` `Result: Succeeded`. Batch suite `_staging/testrun_w9_sab_nullrhi.log.copy`
— **287 / 283 / 4**: the three sabotaged tests plus the by-design chase red, everything else
green. Restore was exact and re-proven by the final build+suite (287/286/1).

| ID | Product edit | Test | Expected failure (verbatim from the log) | Last proven by |
|---|---|---|---|---|
| **W9-01** | `GNThreat.cpp:2318` — delete `&& !Player->IsHiding()` from `bCanKillByProximity` (`:2314-2318`) | `GrandpaNight.Defend.Threat.HiddenPlayerIsNotKilledByProximity` (`GNHideThreatTests.cpp:211`) | `Error: hidden at point-blank range, he does not enter Attack - D3 is that he cannot perceive what he cannot hear: The two values are not equal. [GNHideThreatTests.cpp(266)]` and `Expected 'and the player is still alive' to be false. [(272)]` | **EXECUTED** — `_staging/testrun_w9_sab_nullrhi.log.copy:4344-4345` |
| **W9-02** | `GNCharacter.cpp:1874-1877` — delete `if (bOpen) { ForceExitHide(TEXT("chase")); }` (D4) | `GrandpaNight.Defend.Hide.ChaseForcesExit` (`GNDefendTests.cpp:407` comment) | `Expected 'the chase gate opening forces the hide open (D4)' to be false. [GNDefendTests.cpp(440)]` and `Expected 'and cover cannot be re-entered while the gate is open' to be false. [(446)]` | **EXECUTED** — `…sab…:4173-4174` |
| **W9-03** | `GNCharacter.cpp:2277` — `return GetDefault<AGNThreat>()->StalkHearingThreshold;` → `return 0.5f;` in `ResolveForcedExhaleLoudness` (`:2261`) | `GrandpaNight.Defend.Breath.ForcedExhaleIsExactlyTheStalkThreshold` (`GNDefendTests.cpp:704` comment) | `Expected 'the exhale emitted exactly StalkHearingThreshold' to be 0.300000, but it was 0.500000 and outside tolerance 0.000001. [GNDefendTests.cpp(751)]` | **EXECUTED** — `…sab…:4053` |

### 3.2 EXECUTED (14 matrix arms + 2 corrected follow-ups)

All 14 tests are in the 287 baseline (17 `Defend` verdicts at
`testrun_w9_final2_nullrhi.log.copy:4015-4332`, all `Result={Success}`). ✅ **All 14 executed this
wave** — 12 red, 2 GREEN (W9-04, W9-11) whose recipes could not fail; measured failure text is in
§0.3 / `gate_ledger.md` W9-04..17. ✅ **W9-04b/W9-11b, the corrected follow-ups, are also red** —
so every named test in this lane is proven load-bearing against a faithful edit. The recipe below
is the test's own `// SABOTAGE:` comment and the design's §6.1/§6.2 table
(`design_defend.md:553-576`); the "UNVERIFIED" text is the pre-run record.

| ID | Product file:line (re-read this session) | Exact edit | Test that must fail |
|---|---|---|---|
| W9-04 | `GNCharacter.cpp:2069-2073` | delete the `if (HideVolumesInRange.Num() == 0) { … return; }` guard in `SetHiding` — ⚠ **this recipe alone cannot fail: the `Best == nullptr` guard below repeats the refusal. W9-04b deleted both (the second replaced with a null-safe state-only entry) and went red at `(290)`** | `GrandpaNight.Defend.Hide.RefusedWithNoVolume` |
| W9-05 | `GNCharacter.cpp:2131-2134` and/or `:1563-1568` | delete the entry torch-off `if (bFlashlightOn) SetFlashlight(false);` **or** the `if (bOn && bHiding)` refusal | `…Hide.EnterForcesTheTorchOffAndRefusesItBackOn` |
| W9-06 | `GNCharacter.cpp:1474-1481` | delete the `if (bHiding) { ConsumeInputVector(); return; }` block in `HandleMove` | `…Hide.AnchorsMovement` |
| W9-07 | `GNCharacter.cpp:1020-1024` | delete the `if (bHiding) { SetHoldingBreath(true); return; }` block in `HandleJumpStart` (restores unconditional `Jump()` at `:1026`) | `…Hide.SpaceHoldsBreathInsteadOfJumping` |
| W9-08 | `GNCharacter.cpp:2914-2917` | delete `if (bHiding \|\| bHoldingBreath) { ExitHide(TEXT("death")); }` | `…Hide.DeathClearsTheState` |
| W9-09 | `GNCharacter.cpp:1986-1989` | delete `if (bHiding && CurrentHideVolume.Get() == Volume) { ExitHide(TEXT("left-volume")); }` | `…Hide.LeftVolumeEndsHide` |
| W9-10 | `GNCharacter.h:1254` | `BreathStaminaDrainRate = 1.2f` → `1.0f` | `…Breath.PoolIsTheStaminaPool` |
| W9-11 | `GNCharacter.cpp:2258` | replace `ComputeHideBreathLoudness(HideBreathAudibleCm, GetDefault<AGNThreat>()->HearingRange)` with the literal `0.075f` — ⚠ **this recipe alone cannot fail: the test reads `AGrandpaNightGameMode::GetHideBreathLoudness`. W9-11b edited that function to `return 0.075f;` and went red at `(819)`** | `…Breath.LoudnessIsDerivedFromTheThreatRange` |
| W9-12 | `GNCharacter.h:1278` | `HideBreathAudibleCm = 300.0f` → `2000.0f` (quiet becomes 0.5, above the 0.3 gate) | `…Breath.QuietBreathingDoesNotPromoteAWanderer` |
| W9-13 | `GNCharacter.cpp:2191-2202` | in the voluntary-release arm, add `EmitBreathNoise(ResolveForcedExhaleLoudness());` before the return | `…Breath.ReleaseIsSilentAndRecoveryStarts` |
| W9-14 | `GNCharacter.h:1295` | `PuddleNoiseMultiplier = 1.75f` → `1.0f` (crouch+rain+puddle falls under 0.30) | `…Puddle.LadderOnDryRainAndPuddle` |
| W9-15 | `GrandpaNightGameMode.h:234` | `RainMaskingFactor = 0.75f` → `0.5f` (walk becomes 0.275, below the 0.30 gate) | `…Rain.MaskingKeepsWalkAudible` |
| W9-16 | `GNHudWidget.cpp:447-453` | `return bChaseActive \|\| bHiding;` → `return true;` | `…Hud.OneBarTwoSkins` |
| W9-17 | `GNThreat.cpp:1864` | at `AGNThreat::OnPerceptionUpdated` entry, early-return when the perceived actor `IsHiding()` — the recipe's shape: gate the handler on `!Player->IsHiding()` | `…Threat.HiddenPlayerIsStillHeardAtTheExhaleLoudness` |

⚠ **W9-16 duplicates W13-03's product line but targets a different test** (`OneBarTwoSkins` is
the coarse Defend copy; the four w13 tests are the exact-edge copies). Run only one of the two per
build, or expect both tests red and attribute by name.

---

## 4. Lane W13 — HUD stamina bar (13 arms, ALL EXECUTED 2026-12-07/08 — all 13 red)

Receipt `_staging/roadmap/w13_hud_bar_tests_receipt.md` §3. Product lines re-read this session and
unchanged. ✅ **EXECUTED THIS WAVE:** the baseline showed all four `GrandpaNight.Hud.StaminaBar.*`
tests, and every arm below went red as designed — evidence in §0.3 and `gate_ledger.md` W13-01..13.
The original "never compiled/run" note was true when this file was written and is kept as history.

Tests: `VisibleOnlyDuringAChaseOrAHide` (`GNHudWidgetTests.cpp:427`),
`ColourBandsFlipExactlyAtTheirEdges` (`:473`), `PulsesAtTwoHertzOnlyWhenLowAndHeld` (`:544`),
`PaletteIsTheClockPairPlusOneDirtyRed` (`:637`).

| ID | Product edit (`GNHudWidget.cpp`) | Test | Expected failure text (source assertion; run unproven) |
|---|---|---|---|
| W13-01 | `:452` `return bChaseActive \|\| bHiding;` → `&&` | Visibility | `Expected 'a chase shows the bar' to be true.` (`:438`) and `Expected 'a hide shows the same one bar' to be true.` (`:443`) |
| W13-02 | `:452` → `return false;` | Visibility | all three positive cases: `:438`, `:443`, `:449` |
| W13-03 | `:452` → `return true;` | Visibility | `Expected 'the base loop shows no bar - sprint must not be advertised' to be false.` (`:433`) |
| W13-04 | `:457` `<` → `<=` | Colour edges | `Expected 'exactly 0.2 is the middle band, not the low one' to be true.` (`:496`) |
| W13-05 | `:461` `<=` → `<` | Colour edges | `Expected 'exactly 0.5 is still the middle band' to be true.` (`:501`) |
| W13-06 | swap the returns at `:463` (`Mid`) and `:465` (`High`) | **Palette — NOT Colour edges; see §9.1** | `Expected 'the high band is #C8C2B4, the clock's dirty bone' to be true.` (`:647`) and the amber assertion (`:658`) |
| W13-07 | move `:63` `StaminaLowEdge = 0.2f` (e.g. → `0.3f`) or `:64` `StaminaHighEdge = 0.5f` (e.g. → `0.6f`) | Colour edges | move low: `'the three bands are three distinct colours'` (`:483`); move high: `'0.501 is the high band'` (`:506`) |
| W13-08 | `:474` drop `!bHoldingBreath \|\| ` | Pulse | `Expected 'a low bar that is not held is fully opaque at the trough phase' to be 1.0…` (`:552`) |
| W13-09 | `:474` drop `Normalized >= GNHudPrivate::StaminaLowEdge` | Pulse | `'holding a mid bar does not pulse it'` (`:560`) and `'holding at exactly 0.2 is outside the pulse window (<0.2)'` (`:565`) |
| W13-10 | `:479` rate `2.0f` → `1.0f` | Pulse | trough `'the trough at 0.375 s is 0.45 (got …)'` (`:574`), peak (`:579`), period (`:591`) |
| W13-11 | `:480` change either `Lerp` bound `0.45f` / `1.0f` | Pulse | trough (`:574`), peak (`:579`), band sweep (`:607`) |
| W13-12 | change one channel byte in `:55`/`:57`/`:59` (`0xC8,0xC2,0xB4` / `0xD8,0xC8,0x9A` / `0xC8,0x44,0x2F`) | Palette | the matching hex assertion: `:647`, `:658`, or `:669` |
| W13-13 | swap `StaminaColourHigh` / `StaminaColourMid` declarations (`:54-57`) | Palette | the `NightClockColour` cross-checks `:652` and `:663` |

Restore: each is one textual revert; W13-07's constant move is a value revert.

---

## 5. Lane W14 — voice triggers (9 arms, ALL EXECUTED 2026-12-07/08 — all 9 red, plus W14-07b)

Receipt `_staging/roadmap/w14_voice_triggers_receipt.md` §5. ✅ **EXECUTED THIS WAVE:** all nine
tests compiled and ran in the 302-test baseline; every arm went red, and the expected failure
text that was `UNVERIFIED` here is now the measured text in §0.3 / `gate_ledger.md` W14-01..09.
W14-07's two offered variants were both run (`<=` as W14-07, level-check as W14-07b, both red).
The original "never compiled/run" note is kept as history.

| ID | Product edit | Test that must fail | Expected failure (receipt's words) |
|---|---|---|---|
| W14-01 | `GNAudioPlayMap.cpp:358` — `EGNBeatCue::ParkOpening` → `EGNBeatCue::HoldBreath` (Voice = None) | `NightWithGrandpa.Voice.PlayMap.EveryLevelCueNamesARealLine` | the row's voice-is-a-real-line assertion |
| W14-02 | append a duplicate row after `GNAudioPlayMap.cpp:359`: `{ FName(TEXT("L_FactoryNight")), 10.0f, EGNBeatCue::IgnatSmellsLeather }` | `…PlayMap.LevelCueRowsAreUniqueAndSorted` | uniqueness assertion for (Level, Beat) |
| W14-03 | `GNAudioPlayMap.cpp:652` — `return !bCutscenePlaying;` → `return true;` | `…PlayMap.ShouldFireLevelCue` | the two cutscene cases (floor with cutscene, overrun with cutscene) |
| W14-04 | `GrandpaNightGameMode.cpp:1797` — delete `CheckLevelVoiceCues(NightLevelName);` from `Tick` | `…LevelCue.DriverFiresEachRowOnce` | no fire through the real Tick (the test never calls the function directly) |
| W14-05 | `GrandpaNightGameMode.cpp:2909` — remove `&& !bFlashlightIntroFired` | `…Voice.Flashlight.FirstUseFiresOnce` | count becomes > 1 after further toggles |
| W14-06 | `GrandpaNightGameMode.cpp:3472` — drop `!bWasSprinting` | `…Voice.Sprint.RisingEdgeOnlyOnce` | the `true → true` no-edge case returns true |
| W14-07 | `GrandpaNightGameMode.cpp:3490` `<=` → `<` **or** `:3479` delete the `L_ParkNight` level check | `…Voice.Carousel.ProximityPredicate` | `<=`: exactly-1200 case fails; level check: wrong-level case fails |
| W14-08 | add `{ FName(TEXT("L_ParkNight")), 10.0f, EGNBeatCue::HourZeroMark }` to `GLevelCueTable` (`GNAudioPlayMap.cpp:356-362`) | `…Voice.LevelCue.TowerHourZeroFallback` | "the park has NO HourZeroMark row" |
| W14-09 | `GrandpaNightGameMode.h:498` — `CarouselCueBeat = EGNBeatCue::CarouselTurnsByItself` → `EGNBeatCue::GrandpaChecksCarousel` (voice Grandpa04, a CS_02 key) | `…Voice.PlayMap.CutsceneOwnedLinesAreNotDoubleOwned` | intersection with the 9 cutscene keys is no longer exactly `{Grandpa01, Ignat03}` |

Note: W14-01's recipe depends on `HoldBreath` mapping to `Voice=None`; the play map is the
authority (`GetBeatVoiceId`). If it maps to a real line, choose another None beat — verify before
running.

---

## 6. Lane W15 — audio D1 (4 arms, ALL EXECUTED 2026-12-07/08 — all 4 red)

Receipt `_staging/roadmap/w15_audio_chain_d1_receipt.md` §4. ✅ **EXECUTED THIS WAVE:** both tests
were in the baseline; all four arms went red with the exact assertions in §0.3 /
`gate_ledger.md` W15-A..D, including the `releveled=` / `retiring_skipped=` pairs the note below
uses to attribute. Product lines re-read this session and exact. Tests:
`GrandpaNight.Audio.RelevelSkipsRetiringVoice` (`GNAudioDirectorTests.cpp:3741`) and
`…MusicTrimSkipsTheRetiringBed` (`:3779`). The original "never executed" note is kept as history.

| ID | Product edit (`GNAudioDirector.cpp`) | Test | Expected failure text (current source lines; receipt's test pointers are stale) |
|---|---|---|---|
| W15-A | `:1838` — delete the first clause `!bIsRetiringSlot &&` from `ShouldRelevelLiveVoice` | RelevelSkipsRetiringVoice | `Expected 'the SAME voice in the Outgoing slot is NOT re-levelled: it is already fading out, and AdjustVolume would clear bIsFadingOut and cancel the retirement (AudioComponent.cpp:1026-1027)' to be false.` (`:3767-3769`) — **not** the empty-slot assertion the receipt points at |
| W15-B | `:1876` — replace the predicate call with the old guard `Voice->Component == nullptr \|\| Voice->ClipId.IsNone()` | MusicTrimSkipsTheRetiringBed | trim line becomes `releveled=2 retiring_skipped=0`; fails `Expected 'the trim re-levels exactly the voice the player is fading toward' to be 1` (`:3894`) and `… 'the trim does NOT retarget the retiring bed…' to be 1` (`:3895-3896`) |
| W15-C | `:2026` — `Reaim(MusicChannel.Outgoing, /*bIsRetiringSlot*/ true)` → `false` | MusicTrimSkipsTheRetiringBed | EAR line `retiring_skipped=0`; fails `'the ear-mode pass does NOT re-level the retiring music bed…'` (`:3867-3868`) |
| W15-D | `:1883` — remove `++RetiringSkipped;` inside the trim loop | MusicTrimSkipsTheRetiringBed | trim line `retiring_skipped=0`; fails the same assertion (`:3895-3896`) |

Restore: one-line reverts. W15-B/C/D all redden the same test by counter; run one at a time or
attribute by the printed `releveled=` / `retiring_skipped=` pair in the `AddInfo` line.

---

## 7. Lane W12 — render fix: **EXECUTED-BY-RECEIPT (4 arms, not re-run this wave)**

✅ **The w12 receipt landed:** `_staging/roadmap/w12_render_fix_receipt.md` §3 records four
sabotage arms, each applied alone to the green tree, rebuilt and run through the RHI suite —
every one gave **307 Success / 2 Fail** with the exact assertion quoted there
(arms 1-4: `GNLoadingScreenTests.cpp(2423)`, `(2569)`, `GNMenuWidgetRenderTests.cpp(831)`,
`GNLoadingScreenTests.cpp(2417)`). Those four are marked executed-by-receipt in §0.3 and were
**deliberately not re-run** by this lane. The provisional material below is kept as history: it
targeted proposed code and remains non-executable.

Two read-only sources describe what w12 was expected to change; they are not receipts, and their
recipes target **proposed** code:

- `_staging/roadmap/render_fail_diagnosis.md` (the diagnosis of the two RHI reds):
  - `NightWithGrandpa.Menu.Widget.RendersPixels` — **verdict: INSTRUMENT, the product is
    correct.** The bar is drawn at x=72..74, R-B +13; the geometry probe reads an unpainted widget
    (`0.0x0.0`). §2.7 says "Do not change the product for this failure". Any arm here must edit
    the **test**, so it is not a product-sabotage arm.
  - `NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast` — **stale test + measured
    product shortfall.** The pool is a seven-step alpha falloff (six sub-floor clusters, not one)
    and the rain assertion has never measured rain under this camera (§1.4-§1.7).
- `_staging/roadmap/loading_screen_fix_spec.md` — 11 provisional recipes, its own §1.9 says
  **"⛔ This has never been measured"**:
  - §1.8 (3): `GNLoadingScreen.cpp:934` ring loop `Ring < 0`; `:161` pool alpha `0.045f` → `1.0f`;
    `:116` divider → `(0.01,0.01,0.01,1)`.
  - §2.1 (2): `:1060` streak brush → Backdrop; `:1084` anchors → `(0,0,0,0)`.
  - §2.2 (2): pool assertion rewrites — product-side `:161` alpha and `:934` ring loop above.
  - §3.6 (4): restore `CanDismissNow`'s `Complete && dwell` return; delete `&& bLoadAttempted`;
    delete `bLoadAttempted = false;` in `AdvancePhase`; `return false;` at `CanDismissNow`'s top.

If w12 lands the spec, these become executable arms against the new loading tests. If w12 lands a
different fix, **discard this section and take the arms from the w12 receipt.** Marking them
PENDING is deliberate: a recipe against code that is not on disk can never be a gate.

---

## 8. Recipes found but NOT executable (design-only)

| Source | Planned arms | Why not executable |
|---|---|---|
| `_staging/roadmap/design_physicsasset.md` §5 (T1-T7, V2-V3) | 7 tests + sabotage classes (old in-place write, world-unit radii, drop a body, add a foot shape, zero center, forced frame, ini line deletion) | **The tests do not exist:** grep for `EndoskeletonBodySetMatchesTheDesign`, `EndoskeletonBodiesHaveWorldScaleAndPlacement`, `EndoskeletonProfileIsDeclared`, `GN_Endoskeleton` over `Source/` → **0 matches**. The asset work is also not done. |
| `_staging/roadmap/design_metasound.md` §4.1 | 5 headless-able tests (`AssetsResolve`, `FootstepParameterMapping`, `FootstepFallsBackWhenAssetMissing`, `OneShotPoolReuse`, `BedPumpSkipsNullWave`) + 4 editor-only | **The tests do not exist:** grep for the four names over `Source/` → **0 matches**. §5.1 says the graphs cannot ship without editor authoring. |
| `_staging/roadmap/design_aaa_gates.md:249` | "revert the mask node and the test must go red" (C4) | No C4 test exists; the AAA gates are 0 of 4 executed. Design-only. |

These belong to their own lanes' future receipts, not to the final gate. Listing them here so the
gate lane does not mistake a design table for a coverage map.

---

## 9. Findings — recipes that cannot turn their named test red

This section is the point of the collation, not a footnote.

### 9.1 w13 recipe 2c is misattributed — it reddens the PALETTE test, not the edge test

`w13_hud_bar_tests_receipt.md:109` says: *"swap the `:463` / `:465` returns | 2.2 → the
distinct-bands assertion"*.

Test 2.2 derives its expected colours **from the same function under test**
(`GNHudWidgetTests.cpp:479-481`):

```cpp
const FLinearColor Low  = UGNHudWidget::StaminaBarColour(0.1f);
const FLinearColor Mid  = UGNHudWidget::StaminaBarColour(0.35f);
const FLinearColor High = UGNHudWidget::StaminaBarColour(0.9f);
```

Swapping the middle/high returns makes `Mid` (0.35) read the bone colour and `High` (0.9) read
the amber colour, and every later assertion compares inputs to those **re-derived** locals. At
0.2 the function returns what the local `Mid` now is; at 0.501 it returns what the local `High`
now is; the three-sample distinctness still holds. **Test 2.2 stays fully green.**

Test 2.4 (`PaletteIsTheClockPairPlusOneDirtyRed`) pins **absolute** hexes and the
`NightClockColour` pairing, so the same swap reddens it at `:647` and `:658`.

**Action:** run W13-06 against the Palette test; do not count it as coverage of the edge test.
This is the same class as the project's "assertion whose two operands move together" defect.

### 9.2 w13's own G1 caveat — the audit's suggested sabotage cannot redden the new tests

`w13_hud_bar_tests_receipt.md:118-124`: deleting the `Collapsed` branch (`GNHudWidget.cpp:428-432`)
does **not** turn any of the four tests red. The branch owns the base-loop absence at the **widget**
level, and the pure helper still answers correctly. Catching it needs a live widget (PIE), which
the hermetic suite deliberately does not have. **Do not use it as a gate**; it stays a render-gate
item.

### 9.3 design_defend's `Hide.SprintIsRefused` cannot exist under D4

`design_defend.md:560` plans a test with sabotage "remove `&& !bHiding` from `ApplySprintGait`".
The shipped w9 tree replaced it with `Hide.ChaseForcesExit` because **no frame can hold
`bHiding` with an open chase gate**: `SetChaseGateOpen(true)` calls `ForceExitHide` at
`GNCharacter.cpp:1876` before the gate write at `:1879` (`w9_defend_receipt.md` §6). A sabotage
that assumes the state is reachable tests a state the product forbids. The replacement is W9-02.

### 9.4 w15's expected-red test line pointers are stale by 9-10 lines

The product lines (`:1838`, `:1876`, `:2026`, `:1883`) are exact. The receipt's test pointers are
not: recipe A says `Tests:3758`, but that is the **empty-slot** Outgoing assertion, which the
edit cannot fail (an empty voice still has `Component == nullptr`). The real red is the SAME-voice
Outgoing assertion at `:3767-3769`. B's `:3885`/`:3887` are actually `:3894`/`:3895-3896`; C's
`:3859` is `:3867-3868`. The recipes work; the pointers drifted.

### 9.5 The earlier test-sabotage audit's anti-arms (do not use as gates)

From `_staging/roadmap/test_sabotage_audit.md` (2026-12-07, pre-DEFEND roster), each of these
product edits **stays green** on the test it looks like it should redden:

| Product edit | Test that stays green | Why |
|---|---|---|
| `GNCharacter.h:1624` `FallDeathHeight 150.0f` → `300.0f` | `NightWithGrandpa.Tower.Traversal.FallDeathIsAsymmetricAndPinned` (`GameplayTowerTests.cpp:720-722`) | test compares its own copy `N.FallDeathHeightCm` (`:221`) to `150.0f`; both sides are test-local; no accessor exists |
| `GNCharacter.h:1098` `DyingFlashlightNoiseInterval 1.5f` → `0.2f` | `NightWithGrandpa.Home.Clock.BatteryOutlivesTheNightSoItIsNotASecondClock` (`GameplayHomeTests.cpp:1716-1717`) | self-copy `GNDyingNoiseIntervalFromSource`; no other test reads the interval |
| `GNCharacter.h:1091` `DyingFlashlightNoiseLoudness 0.35f` → `0.8f` | the Home test (`:1710-1715`) | self-copy; reddens `GNFearToolsTests.cpp:1603-1610` instead, which reads the real accessor |
| `GNCharacter.h:1026` `FlashlightBatteryDrainRate 1.0f` → `2.0f` | the Home battery arithmetic (`:1689`, `:1696`) | 480 s is computed from the copy; reddens `GNFearToolsTests.cpp:394-395` instead |
| `GNHudWidget` test-constant edit only | `NightWithGrandpa.Tower.Nav.CoverageNeedsTheLevel` (`GameplayTowerTests.cpp:1152-1189`) | **no product edit can redden it**: only assertion is `N.DeckPitchCm > 45.0f`, `N.DeckPitchCm = 420.0f` (test-local), then `SkipWithReason` + `return true`. It is green-over-nothing. |
| an 11th action bound to already-claimed `Q`, omitted from the legend | `NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings` (`GNMenuWidgetTests.cpp:4709-4713`, `4815-4821`) | key sets and row counts unchanged; hand-list is one-directional |
| `UGNGameUserSettings::IsDLSSAvailable()` → `false` | the two AA-row tests (`GNMenuWidgetTests.cpp:4531-4542`, `4584-4609`) | assertions live inside `if (IsDLSSAvailable())`; else is `AddInfo` only |
| any fixture failure | ~50 tests behind `SkipWithReason` (`GNChaseTests.cpp:301-306` + 9 helpers) | `AddWarning(...); return true;` = `Result={Success}` while checking nothing |

The first four are the "guards nothing" class the final gate must not certify; the Tower coverage
test cannot be a gate at all. Full evidence and hashes: `test_sabotage_audit.md` §3.

### 9.6 As-executed corrections — W9-04 and W9-11, and the follow-ups that closed them

Both arms as written stayed **GREEN**, and both are the §9 class: the edit never reached the code
the test reads.

- **W9-04** deleted only the `HideVolumesInRange.Num() == 0` guard; `SetHiding` then fell into the
  redundant `Best == nullptr` guard, which issues the same refusal. **W9-04b** deleted both — the
  second replaced with a null-safe state-only entry, because the code below dereferences `Best`
  (`Best->CameraDropCm`, `Best->HideId.ToString()`) and a bare fall-through would crash rather than
  test. Result: **302/300/2**, `GNDefendTests.cpp(290)` red.
- **W9-11** edited the *character's* inline `ComputeHideBreathLoudness(...)` call, but the test's
  range assertion reads `AGrandpaNightGameMode::GetHideBreathLoudness`. **W9-11b** edited that
  function to `return 0.075f;`. Result: **302/300/2**, `GNDefendTests.cpp(819)` red:
  `Expected 'at a 1000 cm range the same 3 m carries 300/1000 = 0.30 - a literal 0.075 cannot pass this' to be 0.300000, but it was 0.075000 and outside tolerance 0.000001.`

Neither follow-up was massaged to reach red: each removed the redundancy or moved the edit to the
consumed function, one defect each. Ledger rows `W9-04b` / `W9-11b`; sha-verified restores
`87f2e4e0…` / `9188c510…`.

---

## 10. Execution protocol for the final gate lane

1. **Baseline first.** Build the merged tree and run the `-nullrhi` suite with
   `_staging\run_suite.ps1`. Record `Found N` and every `Test Completed` line. Confirm each arm's
   test is present. A missing test blocks its lane's arms and is itself a finding.
2. **One lane per build where possible.** w9 proved three arms in one build (`w9_build_sab.log`,
   `testrun_w9_sab_nullrhi.log.copy` 287/283/4). Batch only edits that redden **distinct** tests;
   a batch that reddens two tests at once is still attributable by name, but a compile error
   blocks the whole batch.
3. **Never build with the editor open.** Live Coding mutex: UBT fails in under a second with
   `Unable to build while Live Coding is active` and zero compile errors. Order is kill → build →
   relaunch (`AGENTS.md` §2.3; use `_staging\rebuild_and_launch.ps1`).
4. **Record both lines per arm:** the product edit (`git diff` hunk) and
   `Error: Expected '<text>' … [<file>(<line>)]` from the run copy. A `Result={Fail}` alone is
   not enough — it can be the by-design chase red.
5. **Restore exact.** Revert the single edit; `git diff` must show the file back to its
   pre-arm bytes; grep the sabotage marker (or the changed literal) to 0; rebuild; re-run to
   recover the baseline. w9's `SABOTAGE-W9 → 0 hits` is the model.
6. **Do not quote a count across populations.** `-nullrhi` never lists the render tests; the RHI
   roster is 7 larger. w12's render arms only exist in the RHI population.
7. **A green arm is a failed gate, not a pass.** If an arm leaves its test green, the test cannot
   fail on that defect; record it in the same table and escalate — do not weaken the edit until
   something reddens.

---

## 11. UNVERIFIED register

- All W9 TO-RUN arms (14): assertion text not observed; predicted from each test's `// SABOTAGE:`
  comment.
- All W13 arms (13): tests never compiled/run; test-line numbers are current source, not a receipt.
- All W14 arms (9): edit-only lane; compile status of all five files is `UNVERIFIED` (receipt §7).
- All W15 arms (4): edit-only lane; both tests have never executed (receipt §5).
- w12 arms: no receipt exists; recipes target proposed code; the spec's own §1.9 says never
  measured.
- PhysicsAsset / MetaSound / AAA-gate recipes: tests do not exist (grep 0 matches).
- Whether the merged tree even compiles is unknown at this writing: the last build receipt is
  `_staging/w9_build_hud2.log:208` for the DEFEND tree; w14/w15 are unbuilt.

## 12. Sources read for this file

- `_staging/roadmap/w9_defend_receipt.md` — §4 roster, §5 three executed reverts.
- `_staging/roadmap/w13_hud_bar_tests_receipt.md` — §0 hashes, §3 recipes, §4 stale-audit note.
- `_staging/roadmap/w14_voice_triggers_receipt.md` — §5 nine recipes, §6 deviations, §7 unverified.
- `_staging/roadmap/w15_audio_chain_d1_receipt.md` — §2 fix, §4 four recipes, §5 unverified.
- `_staging/roadmap/render_fail_diagnosis.md` — the two RHI red verdicts.
- `_staging/roadmap/loading_screen_fix_spec.md` — §1.8/§2.1/§2.2/§3.6 provisional recipes.
- `_staging/roadmap/design_defend.md` §6.1-§6.4; `design_physicsasset.md` §4-§5;
  `design_metasound.md` §4; `design_aaa_gates.md:249`.
- `_staging/roadmap/test_sabotage_audit.md` — anti-arms and hashes.
- Source read this session (lines re-pinned): `GNCharacter.cpp` :1009-1027, :1469-1503,
  :1552-1568, :1865-1879, :1974-1990, :2069-2073, :2118-2141, :2184-2228, :2255-2278,
  :2330-2359, :2906-2917; `GNCharacter.h` :1091/:1098/:1254/:1260/:1278/:1295;
  `GNThreat.cpp` :2310-2324, :1864; `GNHudWidget.cpp` :40-65, :440-481;
  `GNHudWidgetTests.cpp` :410-684; `GNAudioDirector.cpp` :1830-1899, :2018-2032;
  `GNAudioDirectorTests.cpp` :3731-3901; `GNAudioPlayMap.cpp` :350-365, :640-659;
  `GrandpaNightGameMode.cpp` :1788-1798, :2906-2913, :3464-3491; `GrandpaNightGameMode.h` :488-500.
- Suite/log: `_staging/testrun_w9_final2_nullrhi.log.copy:2844`, `:4015-4332`, `:5287`;
  `_staging/testrun_w9_sab_nullrhi.log.copy:4053`, `:4173-4174`, `:4344-4345`;
  `_staging/w9_build_sab.log:9`, `:207`; `_staging/w9_build_hud2.log:208`.

**This file is the only write of this lane.** Path:
`E:\GNight\_staging\roadmap\final_gate_arms.md`.
