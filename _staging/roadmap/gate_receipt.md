# Final gate — sabotage-arm execution receipt

**Lane:** final gate (sole build/test slot). **Date:** 2026-12-07 night → 2026-12-08.
**Tree:** `E:\GNight`, HEAD `b0cb55e`, dirty shared worktree. **No commit, no push, no git
restore, no editor** — every restore was from this lane's own byte backups with a sha256 check.
**Purpose:** prove each named test is load-bearing by reintroducing ONE product defect per build
and observing it go red, then restoring byte-exactly.

**Companion files:**
`_staging/roadmap/gate_ledger.md` — the survive-a-death per-arm record, appended after each arm.
`_staging/roadmap/final_gate_arms.md` §0.3 — the matrix with per-arm citations.
Suite copies: `_staging/testrun_gate_<arm>_nullrhi.log.copy`.
Backups: `_staging/roadmap/gate_backups/<arm>/{<file>,pre.sha256}`.

---

## 1. Baseline (before any arm)

`_staging/roadmap/gate_baseline_verdict.txt`, from `run_suite.ps1 -Tag gate_baseline`:

- `found 302`, `verdict 302 (Success 301 + Fail 1)`, `no verdict 0`, **`MISSING 0`**,
  `roster 302 paths`.
- The only red is the by-design
  `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`.
- This matches the predicted 302 = 287 prior + 15 new, with the 15 new names present.
- All **29 distinct tests** named across the 40 arms were verified present with `Result={Success}`
  in this roster before any arm ran (`ok=29 bad=0`). No arm was BLOCKED.

---

## 2. Results

| | Count |
|---|---|
| Matrix arms executed inline | **40** (W9-04..17 = 14, W13-01..13 = 13, W14-01..09 = 9, W15-A..D = 4) |
| Follow-up arms executed (W9-04b, W9-11b) | **2** (both red — they close the only two gaps) |
| Bonus arm executed (W14-07 second variant) | **1** (W14-07b) |
| Total inline runs | **43** |
| Red as designed | **41** |
| Original recipes that could NOT fail their named test | **2** (W9-04, W9-11) — both **closed by the corrected follow-ups**, so **0** named tests remain unproven |
| BLOCKED (named test absent) | **0** |
| w12 render arms | **4 executed-by-receipt**, deliberately not re-run (`w12_render_fix_receipt.md` §3) |

Every sabotaged build used `-SkipLint` (emergency bypass, as briefed for sabotage builds only);
every restore was verified by sha256 and the file was touched so UBT recompiled dependents.
The final gate build (below) is full-lint, no bypass.

---

## 3. Per-arm matrix

Format: `arm · product edit · suite found/Success/Fail · named test verdict · observed failure`.
`[f(l)]` = `Tests/<file>(<line>)` from the engine's own `Error:` line. Full text in the ledger.

### 3.1 W9 — DEFEND (14 matrix arms: 12 red, 2 GREEN; + 2 corrected follow-ups, both red)

| Arm | Edit (one defect) | Suite | Named test | Observed |
|---|---|---|---|---|
| W9-04 | delete `if (HideVolumesInRange.Num() == 0) { … return; }` in `SetHiding` | 302/301/1 | `…Hide.RefusedWithNoVolume` | **GREEN — recipe could not fail** (closed by W9-04b) |
| **W9-04b** | **follow-up:** delete the first refusal AND replace the `Best == nullptr` refusal with a null-safe state-only hide entry | 302/300/2 | `…Hide.RefusedWithNoVolume` | `Expected 'SetHiding(true) with an empty registry leaves the pawn visible' to be false. [GNDefendTests.cpp(290)]` |
| W9-05 | delete entry torch-off `if (bFlashlightOn) SetFlashlight(false);` | 302/300/2 | `…Hide.EnterForcesTheTorchOffAndRefusesItBackOn` | `Expected 'entering cover switched the torch off' to be false. [GNDefendTests.cpp(341)]`, `'and it cannot be switched back on from inside the hide' [(344)]` |
| W9-06 | delete `if (bHiding) { ConsumeInputVector(); return; }` in `HandleMove` | 302/300/2 | `…Hide.AnchorsMovement` | `Expected 'inside cover the same request adds nothing and the pending vector is cleared, so the body is anchored' to be true. [(399)]` |
| W9-07 | delete `if (bHiding) { SetHoldingBreath(true); return; }` in `HandleJumpStart` | 302/299/3 | `…Hide.SpaceHoldsBreathInsteadOfJumping` | `Expected 'inside cover Space starts a breath hold instead' to be true. [(489)]`, `'and no jump was requested' [(494)]`; **cross-red** `Hide.DeathClearsTheState` `[(544)]` |
| W9-08 | delete death `if (bHiding \|\| bHoldingBreath) { ExitHide(TEXT("death")); }` | 302/300/2 | `…Hide.DeathClearsTheState` | `Expected 'death leaves cover' to be false. [(548)]`, `'death releases the breath hold' [(549)]`, `'the latched quiet-breath loudness is cleared' to be 0.000000, but it was 0.075000 [(551)]` |
| W9-09 | delete left-volume `ExitHide(TEXT("left-volume"))` block | 302/300/2 | `…Hide.LeftVolumeEndsHide` | `Expected 'leaving the volume ends the hide' to be false. [(599)]` |
| W9-10 | `BreathStaminaDrainRate 1.2f → 1.0f` | 302/299/3 | `…Breath.PoolIsTheStaminaPool` | `Expected 'the shared pool buys exactly 6.0/1.2 = 5.0 s of hold' to be 5.000000, but it was 6.000000. [(647)]` (+ `:685 :687 :692 :696`); **cross-red** `ForcedExhaleIsExactlyTheStalkThreshold` `:749 :751` |
| W9-11 | replace `ComputeHideBreathLoudness(HideBreathAudibleCm, …HearingRange)` with literal `0.075f` | 302/301/1 | `…Breath.LoudnessIsDerivedFromTheThreatRange` | **GREEN — recipe could not fail** (closed by W9-11b) |
| **W9-11b** | **follow-up:** `AGrandpaNightGameMode::GetHideBreathLoudness` → `return 0.075f;` (the derivation the test actually reads) | 302/300/2 | `…Breath.LoudnessIsDerivedFromTheThreatRange` | `Expected 'at a 1000 cm range the same 3 m carries 300/1000 = 0.30 - a literal 0.075 cannot pass this' to be 0.300000, but it was 0.075000 and outside tolerance 0.000001. [GNDefendTests.cpp(819)]` |
| W9-12 | `HideBreathAudibleCm 300.0f → 2000.0f` | 302/298/4 | `…Breath.QuietBreathingDoesNotPromoteAWanderer` | `Expected 'the quiet breath is below the gate - otherwise hiding would be self-defeating' to be true. [(882)]`; **cross-reds** `LoudnessIsDerived…` `[(784)]`, `HiddenPlayerIsStillHeardAtTheExhaleLoudness` `GNHideThreatTests.cpp(341)` |
| W9-13 | add `EmitBreathNoise(ResolveForcedExhaleLoudness());` to the voluntary release | 302/300/2 | `…Breath.ReleaseIsSilentAndRecoveryStarts` | `Expected 'the voluntary release itself is silent' to be 0, but it was 1. [(943)]` |
| W9-14 | `PuddleNoiseMultiplier 1.75f → 1.0f` | 302/300/2 | `…Puddle.LadderOnDryRainAndPuddle` | `Expected 'a puddle betrays a crouch: 0.1856 >= the 0.30 stalk gate - the GDD's sentence made mechanical' to be true. [(1036)]` |
| W9-15 | `RainMaskingFactor 0.75f → 0.5f` | 302/299/3 | `…Rain.MaskingKeepsWalkAudible` | `Expected 'a masked walk (0.2750) is still at or above the stalk gate (0.30) - rain covers a step, it does not delete it' to be true. [(1095)]`; **cross-red** `LadderOnDryRainAndPuddle` `[(1008)] [(1036)]` |
| W9-16 | `ShouldShowStaminaBar` → `return true;` | 302/297/5 (contaminated, see §4.2) | `…Hud.OneBarTwoSkins` | `Expected 'the bar does not exist in the base loop - GDD.md:166 keeps sprint out of it' to be false. [(1135)]`; **cross-red** `Hud.StaminaBar.VisibleOnlyDuringAChaseOrAHide` `GNHudWidgetTests.cpp(433)` |
| W9-17 | early-return in `OnPerceptionUpdated` when the perceived actor `IsHiding()` | 302/300/2 | `…Threat.HiddenPlayerIsStillHeardAtTheExhaleLoudness` | `Error: the forced exhale at exactly the stalk gate promotes him while the player is STILL hidden: The two values are not equal. [GNHideThreatTests.cpp(345)]` |

### 3.2 W13 — HUD stamina bar (13 arms, all red)

| Arm | Edit | Suite | Observed (named test) |
|---|---|---|---|
| W13-01 | `ShouldShowStaminaBar`: `\|\|` → `&&` | 302/299/3 | `Expected 'a chase shows the bar' to be true. [GNHudWidgetTests.cpp(438)]`; cross-red `OneBarTwoSkins (1136)(1138)` |
| W13-02 | same → `return false;` | 302/299/3 | `[GNHudWidgetTests.cpp(438)]`; cross-red `(1136)(1138)` |
| W13-03 | same → `return true;` | 302/299/3 | `Expected 'the base loop shows no bar - sprint must not be advertised' to be false. [(433)]`; cross-red `OneBarTwoSkins (1135)` |
| W13-04 | `StaminaBarColour` low edge `<` → `<=` | 302/300/2 | `Expected 'exactly 0.2 is the middle band, not the low one' to be true. [(496)]` |
| W13-05 | high edge `<=` → `<` | 302/300/2 | `Expected 'exactly 0.5 is still the middle band' to be true. [(501)]` |
| W13-06 | swap Mid/High returns | 302/300/2 | `Expected 'the high band is #C8C2B4, the clock's dirty bone' to be true. [(647)]` — **Palette red, `ColourBands…` stayed Success (matrix §9.1 confirmed)** |
| W13-07 | `StaminaLowEdge 0.2f → 0.3f` | 302/299/3 | `[(496)]`; cross-red `PulsesAtTwoHertzOnlyWhenLowAndHeld` `'holding at exactly 0.2 is outside the pulse window (<0.2)' to be 1.000000, but it was 0.450000. [(565)]` |
| W13-08 | drop `!bHoldingBreath \|\| ` from the opacity gate | 302/299/3 | `Expected 'a low bar that is not held is fully opaque at the trough phase' to be 1.000000, but it was 0.450000. [(552)]`; cross-red `OneBarTwoSkins` `(1150)` |
| W13-09 | drop `Normalized >= StaminaLowEdge` from the gate | 302/300/2 | `Expected 'holding a mid bar does not pulse it' to be 1.000000, but it was 0.450000. [(560)]` |
| W13-10 | pulse rate `2.0f → 1.0f` | 302/299/3 | `Expected 'the trough at 0.375 s is 0.45 (got 0.9195)' to be true. [(574)]`; cross-red `OneBarTwoSkins (1158)` |
| W13-11 | `Lerp(0.45f, …)` → `Lerp(0.35f, …)` | 302/299/3 | `Expected 'the trough at 0.375 s is 0.45 (got 0.3500)' to be true. [(574)]`; cross-red `OneBarTwoSkins (1156)` |
| W13-12 | one channel byte `0xC8→0xC9` in the high colour | 302/300/2 | `Expected 'the high band is #C8C2B4, the clock's dirty bone' to be true. [(647)]` |
| W13-13 | swap High/Mid colour declarations | 302/300/2 | `[(647)]` |

### 3.3 W14 — voice triggers (9 arms + W14-07b, all red)

| Arm | Edit | Suite | Observed (named test) |
|---|---|---|---|
| W14-01 | `GLevelCueTable[0]` ParkOpening → HoldBreath (Voice=None) | 302/298/4 | `Expected 'row 0 names a real voice line, not None' to be false. [GNVoiceTriggerTests.cpp(264)]`, `'row 0 beat ordinal' to be 2, but it was 11. [(260)]`, `'row 0 carries the line the design assigns' to be 1, but it was 0. [(266)]`; cross-reds `DriverFiresEachRowOnce (413)(420)`, `CutsceneOwnedLinesAreNotDoubleOwned (707)` |
| W14-02 | duplicate the `L_FactoryNight / IgnatSmellsLeather` row | 302/298/4 | `Error: rows 1 and 2 are the same (level=L_FactoryNight, beat=24): one row per (Level, Beat) [(316)]`; cross-reds `DriverFiresEachRowOnce (431)`, `EveryLevelCueNamesARealLine (241)` |
| W14-03 | `ShouldFireLevelCue` → `return true;` | 302/300/2 | `Expected 'at the second, a cutscene running: veto - the line would replace the cutscene's own' to be false. [(360)]`, `'a cutscene overrunning the second by 6 s still vetoes' [(363)]` |
| W14-04 | delete `CheckLevelVoiceCues(NightLevelName);` from `Tick` | 302/300/2 | `Expected '10.00 s: ParkOpening fired exactly once' to be 1, but it was 0. [(413)]`, `[(420)]`, `[(431)]`, `[(438)]`, `[(444)]` |
| W14-05 | `if (bOn && !bFlashlightIntroFired)` → `if (bOn)` | 302/300/2 | `Expected 'and the latch holds across further toggles: still once' to be 1, but it was 3. [(510)]` |
| W14-06 | drop `!bWasSprinting` from `ShouldFireSprintCue` | 302/300/2 | `Expected 'already sprinting last frame: no second edge' to be false. [(544)]` |
| W14-07 | `ShouldFireCarouselCue` `<=` → `<` | 302/300/2 | `Expected 'exactly 1200 cm: inside (the boundary is <=)' to be true. [(574)]` |
| W14-07b | delete the `L_ParkNight` level check (bonus variant) | 302/300/2 | `Expected 'wrong level: the carousel line is park-only' to be false. [(582)]`, `'an empty level name (headless world) never fires' to be false. [(584)]` |
| W14-08 | add `{ L_ParkNight, 10.0f, HourZeroMark }` row | 302/299/3 | `Expected 'the park has NO HourZeroMark row - CS_01's payload owns Ignat03 there' to be false. [(648)]`; cross-red `EveryLevelCueNamesARealLine (241)` |
| W14-09 | `CarouselCueBeat` → `EGNBeatCue::GrandpaChecksCarousel` | 302/299/3 | `a Phase-1 wire fires cutscene-owned line 14, which has another owner and would be cut mid-word [(741)]`, `[(767)]`; cross-red `ProximityPredicate 'the carousel latch fires the row that carries Ignat06' to be 6, but it was 14. [(572)]` |

### 3.4 W15 — audio D1 (4 arms, all red)

| Arm | Edit | Suite | Observed |
|---|---|---|---|
| W15-A | delete `!bIsRetiringSlot &&` from `ShouldRelevelLiveVoice` | 302/299/3 | `Expected 'the SAME voice in the Outgoing slot is NOT re-levelled: it is already fading out, and AdjustVolume would clear bIsFadingOut and cancel the retirement (AudioComponent.cpp:1026-1027)' to be false. [GNAudioDirectorTests.cpp(3772)]`; cross-red `MusicTrimSkipsTheRetiringBed (3875)(3895)` |
| W15-B | predicate call → old guard `Component == nullptr \|\| ClipId.IsNone()` | 302/300/2 | `'the trim re-levels exactly the voice the player is fading toward' to be 1, but it was 2. [(3895)]`, `'the trim does NOT retarget the retiring bed, whose own fade must still reach zero' to be 1, but it was 0. [(3895)]`; trim line `releveled=2 retiring_skipped=0`, ear line still `voices=3 retiring_skipped=1` |
| W15-C | `Reaim(MusicChannel.Outgoing, /*bIsRetiringSlot*/ true)` → `false` | 302/300/2 | `'the ear-mode pass does NOT re-level the retiring music bed - a gain write there would cancel its fade-out and leave two beds playing' to be 1, but it was 0. [(3875)]`; EAR `voices=4 retiring_skipped=0`, trim healthy `releveled=1 retiring_skipped=1` |
| W15-D | remove `++RetiringSkipped;` in the trim loop | 302/300/2 | `'the trim does NOT retarget the retiring bed, whose own fade must still reach zero' to be 1, but it was 0. [(3895)]`; trim `releveled=1 retiring_skipped=0`, ear `voices=3 retiring_skipped=1` |

### 3.5 w12 — render fix (4 arms, EXECUTED-BY-RECEIPT; not re-run)

`_staging/roadmap/w12_render_fix_receipt.md` §3. Each arm applied alone, rebuilt, RHI suite:
**307 Success / 2 Fail** every time.

| # | Reverted | Exact assertion (from that receipt) |
|---|---|---|
| 1 | pool colour → old RGB | `Expected 'the light pool is bright enough to be seen as a wash - 1.63:1 … need 2.40:1 …' to be true. [GNLoadingScreenTests.cpp(2423)]` |
| 2 | rain windows → old 75..140 band | `Expected 'all three rain depths are drawn above the light pool - far 0 px, mid 0, near 0 (need 100 each) …' to be true. [GNLoadingScreenTests.cpp(2569)]` |
| 3 | root handed back → none | `Expected 'the accent probe resolved a border whose cached SWidget is present in the painted tree …' to be true. [GNMenuWidgetRenderTests.cpp(831)]` |
| 4 | new pool rule → old one-cluster rule | `Expected '… (OLD RULE): 7 sub-floor cluster(s), largest 33420 px (pool floor 50000 px), peak 2.68:1 …' to be true. [GNLoadingScreenTests.cpp(2417)]` |

---

## 4. Findings

### 4.1 Two original recipes could not fail — and the corrected follow-ups that closed them

Both tests **are** load-bearing; what failed was the matrix's *edit*, not the test. Each gap was
closed by a corrected arm run the same night, so **0 named tests remain unproven**.

- **W9-04 → closed by W9-04b.** Deleting only the `HideVolumesInRange.Num() == 0` guard in
  `SetHiding` changes nothing: the path below reaches the same refusal through the redundant
  `Best == nullptr` guard (`testrun_gate_W9-04_nullrhi.log.copy`, 302/301/1, `Result={Success}`).
  **W9-04b deleted both refusal paths** — the null-unsafe fall-through would crash on
  `Best->CameraDropCm`, so the second block was replaced with a null-safe state-only entry
  (`bHiding = true`, latch reset, `OnHidingChanged(true)`). Result: **302/300/2**, named test red at
  `GNDefendTests.cpp(290)`:
  `Expected 'SetHiding(true) with an empty registry leaves the pawn visible' to be false.`
- **W9-11 → closed by W9-11b.** Replacing the *character's* `ComputeHideBreathLoudness(...)` call
  with literal `0.075f` does not move the value the test reads: the range assertion goes through
  `AGrandpaNightGameMode::GetHideBreathLoudness`, not the character's inline computation
  (`testrun_gate_W9-11_nullrhi.log.copy`, 302/301/1, `Result={Success}`). **W9-11b edited that
  function itself** to `return 0.075f;`. Result: **302/300/2**, named test red at
  `GNDefendTests.cpp(819)`:
  `Expected 'at a 1000 cm range the same 3 m carries 300/1000 = 0.30 - a literal 0.075 cannot pass this' to be 0.300000, but it was 0.075000 and outside tolerance 0.000001.`

Both follow-ups were restored byte-exactly and sha-verified (W9-04b `87f2e4e0…`, W9-11b
`9188c510…`); ledger rows `W9-04b` and `W9-11b` carry the full record.

### 4.2 Contamination — the UBT mtime trap, and its repair

`Copy-Item` restores a backup's OLD `LastWriteTime`, so UBT skipped recompiling dependents of the
restored `GrandpaNightGameMode.h` and **W9-15's `RainMaskingFactor=0.5` stayed live in the linked
binary during W9-16's run** (302/297/5: named red plus two rain reds that were not caused by
W9-16's edit). Repair: every restored file is now touched (`LastWriteTime = now`) and a resync
build was run — `_staging/gate_repair_build.log` (27 actions) — after which the suite returned to
exactly **302/301/1** (`_staging/testrun_gate_repair_nullrhi.log.copy`). W9-16's named red is
still attributable (its own edit, its own assertion); every arm after it shows its own TU
compiled (header arms show the dependents), so no later run carries stale sabotage.

### 4.3 Matrix findings confirmed / resolved

- **§9.1 confirmed empirically:** W13-06 (swap Mid/High returns) reddens the Palette test
  (`:647`) while `ColourBandsFlipExactlyAtTheirEdges` stays `Result={Success}` — the edge test
  derives its expected colours from the function under test, so the swap cannot fail it.
- **W14-07 both variants measured:** `<=`→`<` reddens the exactly-1200 case (`:574`); deleting
  the level check reddens the wrong-level and empty-name cases (`:582`, `:584`). Run as W14-07
  and W14-07b.
- **W15-B/C/D attribute by their printed counters**, exactly as the matrix predicted: the trim
  line's `releveled=`/`retiring_skipped=` pair distinguishes the three otherwise-identical
  failures.
- **W14-01's `HoldBreath → Voice=None` premise verified before running** (play map row at
  `GNAudioPlayMap.cpp:157-158`).

### 4.4 Instrument defects found while gating (not product defects)

1. **`lint.ps1` exit-code capture is broken under Windows PowerShell 5.1.** `Invoke-External`
   returns an empty `$proc.ExitCode`, so:
   - `lint.ps1 -RefreshDb` printed `compile database generation failed (exit )` while UBT itself
     printed `ClangDatabase written … Result: Succeeded`
     (`_staging/gate_lint_refresh.log`);
   - the wrapper's lint then fail-closed `TOOLCHAIN-ERROR` with `.clang-tidy failed verification`
     although its own output line said `No config errors detected`
     (`_staging/gate_final_build_attempt2.log`).
   Under **pwsh 7.6.10** the same gate returns `PASS — 0 findings across 61 translation units`,
   exit 0 (`_staging/gate_lint_pwsh.log`, `_staging/lint/lint_report.txt`). The final gate build
   was run under pwsh. Suggested follow-up (outside this lane's ownership): make
   `Invoke-External` refresh/wait the process before reading `ExitCode`, or require pwsh.
2. The failed 5.1 logs are preserved as `_staging/gate_final_build_attempt1.log` and
   `_staging/gate_final_build_attempt2.log` — the final `gate_final_build.log` is the passing
   pwsh run.

---

## 5. Final gate — this tree

### 5.1 Build — full lint, no bypass

`_staging/gate_final_build.log` (run under pwsh 7.6.10, **re-run after the two follow-up arms
were restored**; the identical pre-follow-up run is kept as `gate_final_build_pre_followups.log`):

- `LINT: 61 project translation units, all present in the compile database.` (`:4`)
- `LINT: PASS - 0 findings across 61 translation units.` (`:7`)
- `Result: Succeeded` (`:210`); no `-SkipLint` warning in the log.
- 123 build actions (`[1/123]` at `:31`), including every project TU, the tests, and the plugin
  modules — the two restored files (`GNCharacter.cpp`, `GrandpaNightGameMode.cpp`) recompiled.

Lint receipt: `_staging/lint/lint_report.txt` — `Verdict: PASS`, `Findings: 0`, `OutOfScope: 0`,
`FilesLinted: 61`, `BrokenDb: False`, `ExitCode: 0`.

### 5.2 Suite — RHI population

`run_suite.ps1 -Tag gate_final -Rhi`, **run again after the follow-up rebuild** →
`_staging/testrun_gate_final_rhi.log.copy` (refreshed, 8 685 lines),
runner output `_staging/gate_final_suite_runner_post_followups.log`:

```
found       : 309
verdict     : 309   (Success 308 + Fail 1)
no verdict  : 0
MISSING     : 0
roster      : 309 paths enumerated under the banner
STATE       : COMPLETE-FAILED
FAILED TESTS:
  … Result={Fail} Name={EscapeAndLoseGatesResolveAgainstRealLevels}
  Path={NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels}
EXITCODE 1
```

**309 / 308 / 1 / MISSING 0** — exactly the predicted population (302 `-nullrhi` + the 7
render-roster tests), and the only red is the by-design chase-geometry test. The pre-follow-up
run produced the same arithmetic (`_staging/gate_final_suite_runner.log`), so the two follow-up
cycles left the population unchanged.

---

## 6. Residual and UNVERIFIED

- **w12's four arms are executed-by-receipt only.** This lane did not re-run them; their evidence
  is `w12_render_fix_receipt.md` §3 and its `testrun_sab{1..4}_rhi.log.copy` files, not a command
  run in this lane.
- **W9-16's run carries the contamination described in §4.2.** The named red is attributable, but
  the run's 302/297/5 arithmetic is not clean; the clean re-proof of the named test is its
  W13-03 duplicate (same product line, different test, red in a clean run).
- **The two original recipes that could not fail** (W9-04, W9-11) remain recorded as recipes, and
  their tests are proven load-bearing by the corrected follow-ups (W9-04b, W9-11b) — so no named
  test is left unproven, and no recipe was massaged to make it red.
- The **lint-gate PowerShell dependence** (§4.4) is reported, not fixed — the file is outside this
  lane's ownership.
- Every **red** arm produced its own `Expected '…' … [file(line)]` line, quoted above, so no red
  arm's failure text rests on prediction. The two original GREEN recipes (W9-04, W9-11) produced
  no failure text; the corrected follow-ups each produced one, quoted in §4.1.

---

## 7. Ending state

Working tree restored: every touched file matches its pre-arm sha256 (verified per arm; the
ledger records each hash — including the two follow-ups, W9-04b `87f2e4e0…` and W9-11b
`9188c510…`). No commit, no push, no git checkout/restore/stash was run.
Final binary: the full-lint build above (re-run after the follow-ups); final suite: the RHI run
above, 309/308/1, MISSING 0, the only red by design.
**Gap status: 0 named tests unproven.** 41 red inline runs out of 43; the two non-red runs are
the original W9-04/W9-11 recipes, superseded by their follow-ups.
