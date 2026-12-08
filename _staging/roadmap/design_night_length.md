# Night length — the P1-2 decision, prepared both ways

> **Read-only design lane, 2026-12-07, HEAD `b0cb55e` (working tree carries the E1 cloth repair).**
> Every `file:line` below was read in this session; the quoted line is the evidence, not the
> pointer. All line numbers are as measured today — this repo is live and other lanes are editing,
> so re-verify a pointer before acting on it. The only write made by this lane is this file.
>
> **This is not a decision.** §6 is a recommendation for the owner. The decision is one word:
> **“eight”** (Variant A) or **“six”** (Variant B).

---

## 0. What the brief asked, and four corrections to its premises

The task: re-derive the shipped night length, cost Variant A (retune to 80 s/game-hour, the GDD’s
8 minutes) and Variant B (amend the GDD to 6 minutes), compare, recommend.

Four premises needed correcting before the measurement:

1. **`UI_SPEC.md` is at `Research/UI_SPEC.md`**, not at the repo root. Its line 126 does say what
   the brief says.
2. **The GDD line is `GDD.md:93`.** The `GDD.md:43` / `GDD.md:44` citations that appear in the code
   and in many research docs are **stale pointers** — `:43-46` at HEAD are the ⛔ status banner’s
   audio items. `GDD.md:93` is the only line in the GDD containing “8 минут”.
3. **The conflict is not only “GDD says 8, code says 6”.** The code’s own comment describes 60 as an
   untuned genre placeholder (§1), and two independent research documents already adjudicated the
   question and both ruled for the GDD (`Research/GAMEPLAY_LOOP.md:151`,
   `Research/BEAT_SHEET.md:137`). What is genuinely undecided is the owner’s intent, not the
   analysis.
4. **The GDD attaches 8 minutes to Phase 2 (factory) specifically, and the only editable clock is
   the global C++ class default — there is no per-level clock anywhere.** `Config/DefaultEngine.ini:4`
   sets `GlobalDefaultGameMode=/Script/GrandpaNight.GrandpaNightGameMode`, and the only Blueprint
   asset in the whole project is `Content/GN_Character/BP_Threat.uasset` (glob `**/BP_*.uasset`
   returns exactly one file). So Variant A as briefed is not merely “the factory gets 8 minutes”;
   it makes **every** level 8 minutes, including the park, which the GDD says is won “любое время”
   and whose own per-level plan says “do not harmonise” (`Research/GAMEPLAY_LOOP.md:172`).

The number of **game hours does not change in either variant**: 6, midnight to 6:00. Only
seconds-per-game-hour changes (A) or the design doc changes (B).

---

## 1. Re-derived constants (measured this session, not inherited)

| # | Claim | Value at HEAD | Evidence — quoted |
|---|---|---|---|
| 1 | Seconds per game hour | **60.0** | `Source/GrandpaNight/GrandpaNightGameMode.h:416` `float RealSecondsPerGameHour = 60.0f;` |
| 2 | The rate is called a placeholder | — | `GrandpaNightGameMode.h:414` `// One real minute = one game hour by default (6-minute nights, FNAF pace).` |
| 3 | Night length in game hours | **6** (0 = midnight) | `GrandpaNightGameMode.h:418` `/** Current game hour, 0..6 where 0 = midnight. */` |
| 4 | Dawn test | `CurrentGameHour >= 6.0f` | `GrandpaNightGameMode.cpp:1766` `if (CurrentGameHour >= 6.0f)` → `:1790` `ResolveWin(FName(TEXT("dawn_timer")));` |
| 5 | Clock integration | `DeltaSeconds / RealSecondsPerGameHour` | `GrandpaNightGameMode.cpp:1709` `CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour;` |
| 6 | Wall-time accumulator | `NightElapsedSeconds += DeltaSeconds` | `GrandpaNightGameMode.cpp:1716`; stated contract `GrandpaNightGameMode.h:449-455` (`elapsed_s` checkable against `RealSecondsPerGameHour * 6`) |
| 7 | The code states the 6-minute result itself | 360 s | `GrandpaNightGameMode.cpp:1702-1703` `// … the six-hour night lasts \`6 * RealSecondsPerGameHour\` seconds of WALL time … At the shipped default of 60.0 that is 360 s — six real minutes` |
| 8 | Progress normalization | `/ 6.0f` (hours) | `GrandpaNightGameMode.cpp:2262` `return FMath::Clamp(CurrentGameHour / 6.0f, 0.0f, 1.0f);` |
| 9 | Hour boundary event | floor of the game hour | `GrandpaNightGameMode.cpp:2245-2257` `CheckHourBoundary()` → `OnGameHourPassed(Hour)` → `PlayNightClockBeat(Hour)` |
| 10 | HUD clock | polled from the GameMode, hour-fraction based — **no seconds constant** | `GNHudWidget.cpp:196` `const FString Now = FormatNightClock(GM->GetCurrentGameHour());`; format at `:286`; amber at `:307` (`NightClockColour(GM->GetNightProgress())`) |
| 11 | Clock opacity mechanism | GameMode property, not a per-level widget parameter | `GrandpaNightGameMode.h:668` `float HudClockOpacity = 0.5f;`; applied `GrandpaNightGameMode.cpp:3185` `Widget->SetClockOpacity(HudClockOpacity);` |
| 12 | Chase beat 1 trigger / duration | hour 1.0 / 20 s | `GrandpaNightGameMode.cpp:155-156` `Yard.TriggerGameHour = 1.0f; Yard.DurationSeconds = 20.0f;` |
| 13 | Chase beat 2 trigger / duration | hour 3.0 / 26 s | `GrandpaNightGameMode.cpp:166-167` `Tower.TriggerGameHour = 3.0f; Tower.DurationSeconds = 26.0f;` |
| 14 | Battery capacity | **480.0 units = 480 s of burn** | `Source/GrandpaNight/Character/GNCharacter.h:1018` `float FlashlightBatteryCapacity = 480.0f;`; drain 1.0/s `:1026` |
| 15 | Low / critical / rearm thresholds | 20 % / 5 % / 20 % | `GNCharacter.h:1048` `float BatteryLowFraction = 0.20f;` (critical/rearm adjacent) |
| 16 | Battery sizing argument in the source | explicitly against the GDD’s 8 minutes | `GNCharacter.h:1000-1002` `GDD.md:93 separately promises «фаза 2 — реальные 8 минут до 6:00», i.e. 480 s … The battery is therefore sized against 480 and has to be survivable at 360.` |
| 17 | Verb-driver night default | **360.0 s** | `Source/GrandpaNight/GNVerbDriver.h:1028` `float NightDurationSeconds = 360.0f;` |
| 18 | Verb-driver bootstrap (product path) | hard-codes **360.0** twice | `GNVerbDriver.cpp:1631` `Existing->SetNightDurationSeconds(360.0f);` and `:1659` `Driver->SetNightDurationSeconds(360.0f);` |
| 19 | Verb-driver default script’s only sprint | t = 62 s — chosen against 60 s/hour | `GNVerbDriver.cpp:303-304` `Add(EGNVerbDriverVerb::Sprint, 62.0f, 16.0f, TEXT("chase1-sprint"));` / `Add(…Walk, 62.0f, 16.0f, …)`; reason at `:298-302` “INSIDE CHASE_1 … hour 1.0 = t 60” |
| 20 | GDD’s stated length | 8 real minutes, Phase 2 | `GDD.md:93` `5. **Дожить:** фаза 1 — дойти до подъезда (любое время); фаза 2 — реальные 8 минут до 6:00 (шкала ночи, часы на экране).` |
| 21 | UI_SPEC’s assumed rate | 80.0 for Phase 2 | `Research/UI_SPEC.md:126` `Phase 2 (\`L_FactoryNight\`, \`RealSecondsPerGameHour = 80.0\`) renders at full opacity.` |
| 22 | ROADMAP’s P1-2 row | parked owner decision | `docs/ROADMAP.md:232` `**Night length contradiction**: shipped = 6 min (60 s/game-hour, \`GrandpaNightGameMode.h:416\`); GDD says 8 real minutes (\`GDD.md:93\`); UI_SPEC assumes 80 s/hour (\`UI_SPEC.md:126\`)`; pending at `:378` |
| 23 | Suite receipt of record | 270 / 269 / 1, `-nullrhi` | `_staging/testrun_w99e1_nullrhi.log.copy:2850` (`Found 270 …`); one red, by design |

**Derived:** night = `6 × 60 = 360 s` (6:00 real); chase 1 opens at t = 60 s, closes ≤ 80 s;
chase 2 opens at t = 180 s, closes ≤ 206 s; post-chase-2 window = 154 s; sprint window 46/360 =
12.8 %. These are the numbers the current suite pins.

---

## 2. Everything the number feeds

| Consumer | What it reads | Changes under A? | Changes under B? |
|---|---|---|---|
| Night clock | `CurrentGameHour` (hours) | wall pace only | no |
| Dawn / win | `>= 6.0f` (hours) | wall time 360→480 s | no |
| HUD clock | `GetCurrentGameHour()`, `GetNightProgress()` | displayed minute 1.0→1.33 s; amber starts 300→400 s | no |
| Hour cues / `OnGameHourPassed` | hour index | every 60→80 s | no |
| Chase schedule | `TriggerGameHour × rate` | opens 60→80 s and 180→240 s | no |
| Chase durations | seconds (20 / 26) | unchanged — shrink as a fraction | no |
| Battery | seconds vs capacity 480 | headroom 120 s→0 | no |
| Verb driver | its own `NightDurationSeconds` | must be 360→480, and its sprint beat must move | no |
| Stamina | seconds, per beat | unchanged | no |
| Audio beds / hour cues | hour + loop seconds | cadence only | no |
| PIE/soak harnesses | wall windows sized to 360 | all must grow (list in §5) | no |

---

## 3. Variant A — retune to 80 s/game-hour (480 s, 8 real minutes)

### A1. Compile-affecting product edits (five, plus one optional consistency)

| # | File:line | Current | New | Why |
|---|---|---|---|---|
| 1 | `GrandpaNightGameMode.h:416` | `float RealSecondsPerGameHour = 60.0f;` | `80.0f` | the decision itself |
| 2 | `GNVerbDriver.cpp:1631` | `Existing->SetNightDurationSeconds(360.0f);` | `480.0f` (better: derive `GetDefault<AGrandpaNightGameMode>()->RealSecondsPerGameHour * 6.0f`) | the PIE driver must not finish 120 s before dawn |
| 3 | `GNVerbDriver.cpp:1659` | `Driver->SetNightDurationSeconds(360.0f);` | as above | same |
| 4 | `GNVerbDriver.h:1028` | `float NightDurationSeconds = 360.0f;` | `480.0f` | same default for any other spawn path |
| 5 | `GNVerbDriver.cpp:303-304` | sprint + walk at `62.0f, 16.0f` | `82.0f, 16.0f` (82..98 s, inside CHASE_1 80..100) | the only chase-window sprint in the default script otherwise falls **outside** the chase and `UpdateSprint` refuses it |
| opt. | `GameplayHomeTests.cpp:1110` | `World.GameMode->RealSecondsPerGameHour = 60.0f;` | `80.0f` | keeps the fall-death fixture representative; not a red |

Nothing else in product code multiplies by 60 or 360. `GetNightProgress()` divides by 6.0 **hours**
(`GrandpaNightGameMode.cpp:2262`) and the HUD formats from hours, so both are rate-agnostic.

### A2. Comment blocks that would otherwise be false (not compile-gating, but this repo treats a lying comment as a defect)

| File:line | What it says now | What it must say |
|---|---|---|
| `GrandpaNightGameMode.h:414` | “One real minute = one game hour by default (6-minute nights, FNAF pace)” | one real minute twenty = one game hour; 8-minute nights |
| `GrandpaNightGameMode.cpp:1702-1708` | “At the shipped default of 60.0 that is 360 s … GDD.md:44 … is a separate, larger number this project has not adopted” | 480 s; GDD adopted; pointer is `GDD.md:93`, not `:44` |
| `GNCharacter.h:992-1002` | shipped night = 360 s; designer night may be up to 480 | shipped = 480 s; the GDD figure is now the shipped one |
| `GNCharacter.h:1004-1016` | “480 = … 1.33x the shipped 360 s”; “at the worst legal night length reaches it at exactly zero” | 480 = exactly the shipped night; zero margin is now the shipped case |
| `GNCharacter.h:1031-1032` | “over a 360 s night, 180 s in the beam and 180 s in the dark is precisely neutral” | 480 s — note this 50 % claim is already contradicted by the suite’s own 2/3 break-even arithmetic (`GNFearToolsTests.cpp:572-578`); fix both while there |
| `GNCharacter.cpp:2635` | “48 s of enforced dark out of a 360 s night — 13 %” | 480 s — 10 % |
| `GNVerbDriver.h:155-158` | “A night is 6 x RealSecondsPerGameHour = 6 x 60 = 360 s … ends at 120 units = 25 % — still band full, never flickering” | 480 s; band reaches Critical; flicker **is** reachable in the last 96 s |
| `GNVerbDriver.h:575-577` | “Default 360, which is 6 x RealSecondsPerGameHour at the shipped 60” | 480 at 80 |
| `GNVerbDriver.h:596-599` | torch “does NOT reach the low band: 384 s … night is 360 s” | still true of the 105 s beat; the **night** now reaches it |
| `GNVerbDriver.cpp:280-281`, `:686-689` | same 384-vs-360 claim | same correction |
| `GNVerbDriverTests.cpp:51-62` | header correction (a): low band unreachable in a standard night | now reachable at t = 384 s; the correction becomes history |
| `GNChaseTests.cpp:1474` | “3.0h + 26 s at 60 s/hour is 3.43h” | 3.325 h at 80 |
| `GameplayHomeTests.cpp:959-964` | 60 s/h → 60/180/206/360/154 s | 80 s/h → 80/240/266/480/214 s |
| `GameplayHomeTests.cpp:1651-1654` | “480 s of continuous burn against a 360 s night … still has 120 s of torch at 6:00” | zero left at 6:00 |

### A3. Tests that go **red**, with the new expected value

Five tests, thirteen gating assertions. The first four are direct; the fifth is the guard that
catches the un-retimed verb script.

**1. `NightWithGrandpa.Home.Clock.PacingBudgetAfterChaseTwo`** — `Source/GrandpaNight/Tests/GameplayHomeTests.cpp:971`

| Line | Assertion now | Goes red because | New value |
|---|---|---|---|
| `:991` | `TestEqual(TEXT("one real minute is one game hour"), SecondsPerHour, 60.0f);` | rate is 80 | `80.0f` |
| `:994` | `TestEqual(TEXT("a full night is 360 s of wall clock"), NightSeconds, 360.0f);` | 480 | `480.0f` |
| `:1004` | `TestEqual(TEXT("CHASE_2 opens at 180 s"), ChaseTwoOpensAtSeconds, 180.0f);` | 3.0 × 80 = 240 | `240.0f` |
| `:1005` | `TestEqual(TEXT("CHASE_2 closes at 206 s at the latest"), ChaseTwoClosesAtSeconds, 206.0f);` | 240 + 26 | `266.0f` |
| `:1007` | `TestEqual(TEXT("Phase 4 therefore has 154 s …"), HomeWindowSeconds, 154.0f);` | 480 − 266 | `214.0f` |
| `:1009` | `TestEqual(TEXT("in game hours the Home window is 2.567 …"), HomeWindowSeconds / SecondsPerHour, 2.5666666f, 0.001f);` | 214 / 80 | `2.675f` |

**2. `NightWithGrandpa.Home.Clock.BatteryOutlivesTheNightSoItIsNotASecondClock`** — `GameplayHomeTests.cpp:1672`

| Line | Assertion now | Goes red because | New value |
|---|---|---|---|
| `:1695` | `TestEqual(TEXT("a full night is 360 s"), NightSeconds, 360.0f);` | 480 | `480.0f` |
| `:1705` | `TestTrue(TEXT("the battery outlasts the whole night …"), BurnSeconds > NightSeconds);` | 480 > 480 is false | `>=` — **and the test’s name/claim must change**: the battery now exactly covers the night, so it *can* serve as a dawn clock, which is the exact thing this test exists to forbid |

**3. `NightWithGrandpa.GNFearTools.Battery.DrainRateAndNightPacing`** — `GNFearToolsTests.cpp:428`

| Line | Assertion now | Goes red because | New value |
|---|---|---|---|
| `:189` | `constexpr float ShippedNightSeconds = 360.0f;` | transcription must follow the shipped night | `480.0f` |
| `:461` | `ShippedCapacity > ShippedNightSeconds` (“the capacity EXCEEDS the shipped night … light-on-all-night still reaches dawn”) | 480 > 480 is false | `>=`, or raise `FlashlightBatteryCapacity` above 480 |
| `:194` | `constexpr float LongestAuthoredNightSeconds = 480.0f;` (“the upper bound a designer-authored night may reach”) | it is now the shipped night, not an upper bound | re-word; the two-tier shipped-vs-worst distinction collapses |

**4. `NightWithGrandpa.GNVerbDriver.BatteryBandStaysFullAcrossANight`** — `GNVerbDriverTests.cpp:982`

| Line | Assertion now | Goes red because | New value |
|---|---|---|---|
| `:1002` | `const float NightSeconds = 6.0f * GetDefault<AGrandpaNightGameMode>()->RealSecondsPerGameHour;` | derives 480 | no edit — it is the messenger |
| `:1033` | `TestFalse(TEXT("the battery is NOT exhausted after a whole night …"), Pawn->IsBatteryExhausted());` | 480 units at 1.0/s = 0 at dawn; `UpdateFlashlightBattery` latches at `<= 0` (`GNCharacter.cpp:2628-2643`) | assertion flips (`TestTrue`) and the claim becomes “the torch dies at dawn” |
| `:1049` | `Pawn->GetBatteryBand() == EGNBatteryBand::Full` | 0/480 is Critical, not Full | `EGNBatteryBand::Critical` (or Low if the drain stops at <96) |
| — | the test name `BatteryBandStaysFullAcrossANight` | false | rename, e.g. `BatteryBandCrossesItsThresholdsInTheLastMinutes` |

**5. `NightWithGrandpa.GNVerbDriver.DefaultScriptRespectsItsConstraints`** — `GNVerbDriverTests.cpp:848`

| Line | Assertion now | Goes red because | Fix |
|---|---|---|---|
| `:930-937` | sprint hold (62..78 s) entirely inside CHASE_1 (`TriggerGameHour × rate`) | CHASE_1 moves to 80..100 s | edit the **product** script (A1 #5), not the test — the test reads the CDO on purpose and stays green after the re-time |

**Tests that are NOT red, and why** (so the owner is not misled by a grep):

| Test | Evidence |
|---|---|
| `NightWithGrandpa.GNChase.Beats.DrainPlanArithmeticIsSelfConsistent` | derived from the live rate: fit `Yard->TriggerGameHour + Yard->DurationSeconds / SecondsPerGameHour < 6.0f` (`GNChaseTests.cpp:1480-1483`), overlap `:1492-1494`, minimum rate 10 `:1501-1504` — all pass at 80 |
| `GameplayPark` walk/sprint fractions | all derived (`GameplayParkTests.cpp:977`, `:993`, `:1111`); the sprint fraction is reported, not asserted (`:1138-1152`) |
| `GNTerminalStateTests` dawn family | sets its own fixture `GNTestSecondsPerGameHour = 10.0f` (`GNTerminalStateTests.cpp:1434`), rate-independent |
| `GNDawnGateTests` | same: `static constexpr float SecondsPerGameHour = 10.0f;` (`GNDawnGateTests.cpp:109`) |
| `GNVerbDriverFallGuardTests` and the other verb fixtures | they call `SetNightDurationSeconds(360.0f)` themselves (`:487`, `:714`, `:821`, `:935`, `:1068`); green, but the fixtures then no longer match the product’s night — cosmetic debt |
| HUD clock tests | hour fractions `4.0f/6.0f`, `4.99f/6.0f`, `5.0f/6.0f` (`GNHudWidgetTests.cpp:144-146`) — the 6 is hours |

### A4. Docs to amend under Variant A

| Doc:line | What it says | Edit |
|---|---|---|
| `GDD.md:93` | “реальные 8 минут” | **no edit — it becomes true** |
| `docs/topic/audio-and-music.md:485-491` | “10–12 s beds repeat **30–50× per 6-minute night**”; “8 real minutes … ⇒ 6 real minutes … any bed or music length budgeted to 8 minutes is 25% long” | 40–67× per 8-minute night; the “25 % long” sentence flips to “8-minute budgets are now correct”; also fix the two stale pointers it carries (`GDD.md:49` and `GrandpaNightGameMode.h:320` — actual `:93` and `:416`) |
| `Research/UI_SPEC.md:126` | `Phase 2 (L_FactoryNight, RealSecondsPerGameHour = 80.0)` | the rate is now 80 on **every** level (no per-level override exists); the 50 % park opacity rationale is unchanged, but the contrast with a 60 s Phase 1 is not |
| `Research/UI_SPEC.md:113` | quotes the GDD’s 8 minutes | stays valid |
| `Research/GAMEPLAY_LOOP.md:151-172` | “GDD wins”; then a per-level table with “**The Park keeps 60.0 on purpose. Do not harmonise it to 80.0.**” (`:172`) | the verdict is satisfied; the per-level mechanism is **not** what a global retune does. Mark `:172` superseded-by-owner or keep it as the future per-level refinement |
| `Research/BEAT_SHEET.md:111-138` | the 8-vs-6 reconciliation | record the ruling (dated note), do not rewrite the analysis |
| `README.md`, `AGENTS.md` | **no design claim to amend.** The 360 s mentions are dated receipts (`README.md:134,145,209,217,287,340-341`; `AGENTS.md:694,720,724`) | none required; they remain valid 60-era history. Any **new** receipt must read 480 |
| `docs/ROADMAP.md:232`, `:378` | P1-2 open | close with the ruling; W9 C3 already schedules “night-length retune once P1-2 is ruled” (`ROADMAP.md:272`) |

### A5. Second-order effects (measured arithmetic, not speculation)

| Area | At 60 s/h (now) | At 80 s/h (A) | Consequence |
|---|---|---|---|
| Night | 360 s | 480 s | +2:00 |
| CHASE_1 | 60–80 s | 80–100 s | starts 20 s later; 4.2 % of the night instead of 5.6 % |
| CHASE_2 | 180–206 s | 240–266 s | starts 60 s later; gap between beats 120→140 s |
| Home post-CHASE_2 window | 154 s | 214 s | the finale gets +60 s |
| Sprint window | 46 s = 12.8 % | 46 s = 9.6 % | the park’s “locked top rung” finding gets slightly worse |
| Amber clock (hour 5) | 300 s | 400 s | unchanged rule, later in wall time |
| HUD displayed minute | 1.00 s | 1.33 s | the clock is easier to read — the GDD’s own rationale |
| Battery full burn | 480 s vs 360 s night → 120 s left at dawn | 480 s vs 480 s → **0 left at dawn** | the torch can now be used as a dawn clock; the low band (<96) opens at t = 384 s and Critical (<24) at t = 456 s |
| Dying-torch warning | unreachable in a standard night (`GNVerbDriverTests.cpp:51-62`) | reachable in the last 96 s | a genuine gain: the Home design calls this its only warning system (`GameplayHomeTests.cpp:1660-1665`) |
| Enforced dark after exhaustion | 48 s = 13 % (comment `GNCharacter.cpp:2635`) | 48 s = 10 % | same 48 s, smaller fraction |
| Stamina / listen | 6 s pool, 17.1 s listen | unchanged | no edit |
| Audio | hour cues every 60 s; beds loop 30–50× | every 80 s; 40–67× | no asset edit |
| Verb driver script | sprint at 62 s inside CHASE_1 | must move to 82 s | A1 #5 |

### A6. Acceptance receipts and every script/soak that assumes 360

A 480 s night means **every** captured night becomes ~484 s wall (plus warm-up), and every polling
window must grow. Scripts that hard-code or size themselves to 360:

| Script | Constant | What breaks |
|---|---|---|
| `_staging/build/pie_moving_player_night.py` | `SECONDS_PER_GAME_HOUR = 60.0`, `NIGHT_SECONDS = 360.0` (`:532-534`); `"night_s": 360.0` (`:401`, `:473`); ends the run at `night_s` (`:2344-2345`) | stops the run 120 s before dawn and logs `clock reached 360s` |
| `_staging/w45_beta_driver.ps1` | `[int]$NightSeconds = 360` (`:18`) | same |
| `_staging/soak_pie.ps1` | `[int]$NightSeconds = 380` (`:51`); loop `while elapsed < NightSeconds` (`:223`) | StopPIE at 380 s, night unresolved; the 4-night soak receipt (364 s/night, AGENTS §4) is no longer reproducible |
| `_staging/run_level_pie.ps1` | `[int]$NightSeconds = 380` (`:55`) | same |
| `_staging/w6_home_night_quiet.ps1` | `380` (`:55`) | same |
| `_staging/w17_night.ps1` | `400` (`:21`) | same |
| `_staging/w20_night.ps1`, `w21_night.ps1` | `460` (`:28`) | still 20 s short of 480 |
| `_staging/w45_beta_probe.ps1` / `w45_beta_smoke.ps1` / `w45_run_clean.ps1` | `380` / `400` / `400` (`:21`, `:13`, `:16`) | same |
| `run_camcut_pie.ps1`, `w5_camcut_pie.ps1`, `w7_camcut_pie.ps1`, `w16/w20/w21/w22/w24` sweeps | `420` (e.g. `run_camcut_pie.ps1:62`) | same |
| `_staging/w57_result_probe.ps1` | `480` (`:29`) | exactly the new night, zero slack — raise to ~520 |
| `_staging/build/verify_loop.py` | derives `seconds_per_hour * 6.0` (`:1525-1533`) | **no edit** — rate-agnostic |
| `_staging/run_suite.ps1` | n/a | no edit |

Suggested new defaults: **`NightSeconds = 520`** (480 + 40 s of headroom) everywhere a window is a
budget; keep 480 only where the value is the arithmetic night, not a timeout.

New receipt needed: one 480 s PIE night on `L_ParkNight` ending `night survived … elapsed_s≈480`,
plus a full `-nullrhi` suite via `_staging/run_suite.ps1`, counted per population. Do **not** pair
the new count with the old 270/269/1.

---

## 4. Variant B — amend the GDD to 6 minutes (code unchanged)

### B1. The edits

| # | File:line | Current | New |
|---|---|---|---|
| 1 | `GDD.md:93` | `фаза 2 — реальные 8 минут до 6:00` | `фаза 2 — реальные 6 минут до 6:00` (or «шесть минут») |
| 2 | `Research/UI_SPEC.md:126` | `Phase 2 (\`L_FactoryNight\`, \`RealSecondsPerGameHour = 80.0\`) renders at full opacity` | `… = 60.0 …` — or drop the parenthetical and say the rate is the GameMode default |
| 3 | `Research/UI_SPEC.md:113` | quotes «реальные 8 минут» | re-quote the amended line (or cite `GDD.md:93` without quoting the duration) |
| 4 | `docs/topic/audio-and-music.md:488-491` (optional) | “A real contradiction, unresolved … needs an LO ruling” | append the ruling: 6 minutes, beds 30–50×, 8-minute budgets are 25 % long |
| 5 | `docs/ROADMAP.md:232`, `:378` | P1-2 open | close with “owner ruled: 6 minutes; GDD amended” |

**Which UI_SPEC assumption is wrong:** §3.2 line 126 assumes Phase 2 runs at 80 s/game-hour. It
does not, and cannot without a per-level GameMode Blueprint, because the only value is the C++
CDO at 60 and **no GameMode Blueprint exists** (only `BP_Threat` exists in `Content/`). A second,
smaller mismatch on the same line: it says the 50 % opacity is “a per-level parameter on the
widget, set by the level Blueprint”, but the shipped mechanism is the GameMode property
`HudClockOpacity = 0.5f` (`GrandpaNightGameMode.h:668`) applied at
`GrandpaNightGameMode.cpp:3185`; the widget has `SetClockOpacity` (`GNHudWidget.h:182`) but no
per-level asset sets it.

### B2. Downstream docs that treat 8 as intent (dated note, do not rewrite)

`Research/GAMEPLAY_LOOP.md:151-172` (“one answer, no hedging: GDD wins”), `Research/BEAT_SHEET.md:111-138`,
`Research/LORE.md:969-971` (P-11), `Research/LEVELS_TOWER_HOMEDAWN_SPEC.md:642-646`,
`Research/AI_TUNING.md:150,227,647`. Under B each gets an appended “owner ruled 2026-12-07: 6
minutes” line; this project preserves adjudications rather than deleting them.

### B3. Code comments that cite the GDD’s 8 as the sizing authority

Under B these become wrong in a new way — the GDD no longer promises 8, so the battery’s stated
justification loses its source: `GNCharacter.h:1000-1002` and `:1006` (“exactly GDD.md:93’s
8-minute night”), `GNFearToolsTests.cpp:191-194` (“GDD.md:44 «фаза 2 — реальные 8 минут»”),
`GNVerbDriver.h:155-158`, `GNVerbDriver.cpp:280-281` and `:686-689`, and
`GrandpaNightGameMode.cpp:1704-1706`. Recommended wording: keep the 480-sizing rationale but
describe 480 as “a hypothetical 8-minute night (the GDD’s figure until the 2026-12-07 ruling)”,
so the capacity argument survives without attributing a live promise to the GDD.

**Code risk under B: zero.** The suite stays at 270 / 269 / 1 and every quoted receipt remains
reproducible.

---

## 5. Comparison

| | Variant A — “eight” | Variant B — “six” |
|---|---|---|
| Player experience | 8 real minutes; clock minute 1.33 s, readable; CHASE_2 at 4:00; +60 s finale; dying-torch warning finally fires in the last 1:36; battery exactly covers the night (no headroom, can act as a clock) | ships exactly what has been played and measured; 6 minutes, FNAF pace; battery keeps 2:00 of headroom |
| Fidelity | keeps the GDD’s only written duration | overwrites the owner’s design line to match a self-described placeholder |
| Scoping | global: Phase 1 also becomes 8 min, which the GDD does not ask for and `GAMEPLAY_LOOP.md:172` explicitly forbids | none — no level changes |
| Code changes | 5 product lines (2 of them a re-time) + ~8 comment blocks | 0 |
| Test changes | 13 gating assertions in 5 tests; 1 test renamed; 1 verb script re-timed | 0 |
| Doc changes | 4 docs (+ optional dated notes) | 2 primary docs (+ dated notes) |
| Receipts | every 360 s night/soak receipt becomes historical; all harness windows grow; one new 480 s PIE night + one full suite re-run | all receipts stand; suite unchanged |
| Reversible? | one constant back | one line in the GDD back |

The part of Variant A the brief understates: it is not “one constant”. It is one constant **plus**
the verb driver’s two literals and its only chase-window beat, **plus** thirteen assertions, one of
which is a genuine design flip (the battery stops outliving the night and becomes exactly a dawn
clock). All of it is enumerated above and none of it is structural.

---

## 6. Recommendation — for the owner, not a decision

**Recommend Variant A — “eight”.** The evidence is that the only written design intent in the
project says 8 real minutes, with a stated reason (a clock the player can read), that the code’s
own comment calls 60 a genre placeholder rather than a decision (“6-minute nights, FNAF pace”,
`GrandpaNightGameMode.h:414`), that two independent research documents already adjudicated this
exact conflict and both ruled for the GDD (`GAMEPLAY_LOOP.md:151`, `BEAT_SHEET.md:137`), and that
the battery was explicitly sized against 480 s as the worst legal night (`GNCharacter.h:1000-1002`)
— the design already anticipates the longer night. The measured cost is bounded and fully
enumerated in §3: five product lines, thirteen assertions, one verb-script re-time, and every PIE
window raised; nothing is blocked, nothing is structural, and the change is one constant to
reverse. It also converts the dying-torch warning from a documented unreachable to a live cue in
the final 96 s, which the Home design counts as its only warning system. The price the owner
should accept knowingly: the night becomes 480 s on **every** level (the park included, which the
GDD does not ask for and `GAMEPLAY_LOOP.md:172` argues against), and the battery’s 120 s of
headroom becomes zero, so the torch can be read as a dawn clock — the exact thing
`GameplayHomeTests.cpp:1672` exists to forbid. If the owner wants the GDD’s phase scoping honoured
exactly, the correct follow-up is a per-level GameMode Blueprint for the park at 60, which is a
separate, scoped change (no such Blueprint exists today). **If the owner’s actual taste is 6
minutes and the GDD’s 8 was a stray line, then Variant B is correct and cheaper — but that is a
taste call only the owner can make, and this lane found no evidence in the repo that the line was
stray.**

Trigger words: **“eight”** → Variant A; **“six”** → Variant B.

---

## 7. Receipt

This file: `E:\GNight\_staging\roadmap\design_night_length.md`.

Method: every constant, test assertion and doc line above was read from disk in this session; no
value was inherited from a brief or a prior note. The two numbers the brief itself supplied —
`GrandpaNightGameMode.h:416` and `GDD.md:93` — were re-derived and are correct; the brief’s
`UI_SPEC.md:126` is correct in content but the file lives at `Research/UI_SPEC.md`. The suite
receipt quoted for the current state is `_staging/testrun_w99e1_nullrhi.log.copy:2850` (270 found /
269 Success / 1 by-design Fail, `-nullrhi`); a Variant-A implementation must produce its own new
receipt and must not be paired with that count.
