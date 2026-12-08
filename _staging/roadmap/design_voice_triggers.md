# Voice trigger coverage — design and implementation plan (roadmap P1-10)

Read-only design lane. Date 2026-12-07. Tree: HEAD `b0cb55e` + the working tree that the
E1/W99 receipts describe. No project file was edited; this document is the only write.
Every claim below was re-derived from source or from a run log in this session. Anything I
could not check is marked `UNVERIFIED` and is not used as a premise.

Roadmap item: `docs\ROADMAP.md:240` — "Voice trigger coverage: 4 of 22 voice lines have hard
triggers … Wire the remaining 18 into beat/cutscene paths".

---

## 0. What the shipped state actually is — the "4 of 22" count is wrong in both directions

The README figure (`README.md:1594-1600`) says four lines are wired, cites
`GNThreat.cpp:371,376,382,387`, and says the other 18 "по-прежнему не имеют триггера".
Both halves are wrong:

1. **The pointers are stale.** The four state-cue lines are at
   `Source\GrandpaNight\GNThreat.cpp:1562` (`Grandpa02`), `:1567` (`Grandpa03`),
   `:1573` (`Grandpa08`), `:1578` (`Grandpa06`), inside `AGNThreat::PlayStateVoiceCue()`
   (`GNThreat.cpp:1547-1593`). The old `:371-387` lines no longer hold those calls.
2. **The count 4 is only true for one wiring class.** It counts GNThreat state cues and
   nothing else. Re-derived from source, there are **three** wiring classes:

| Class | Lines | Where |
|---|---|---|
| Threat state cues (C++) | 4 — `Grandpa02` Stalk, `Grandpa03` Charge, `Grandpa08` Attack, `Grandpa06` Retreat (`GNThreat.cpp:1562/1567/1573/1578`) | `PlayStateVoiceCue`, called from `SetState` at `:1615` |
| Beat table with a gameplay caller (C++) | 1 more — `Grandpa01` via `ChaseOneStart` / `ChaseTwoStart` → `FireBeat` → `PlayVoiceLine` (`GrandpaNightGameMode.cpp:3440`; rows `GNAudioPlayMap.cpp:247-248`, `:261-262`) | `PlayChaseMusicBeat` |
| Cutscene payloads (data) | 9 distinct keys across 3 assets: `grandpa_01`, `ignat_02`, `ignat_03`, `grandpa_02` (CS_01_Gate); `ignat_05`, `ignat_08`, `grandpa_04` (CS_02_Factory); `grandma_03`, `grandpa_08` (CS_03_Dawn) | Sequencer event tracks, mirrored by `UGNCutsceneReceiver` |

   Of the 9 cutscene keys, 3 overlap the C++ set (`grandpa_01`, `grandpa_02`, `grandpa_08`),
   so they add **6 new distinct lines**. The suite logs the key set as
   `authored keys=9 (key,language) rows asserted=18 resolved exactly once=18 distinct ids
   behind them: ru=9 en=9` (`_staging\testrun_w99e1_nullrhi.log.copy:4547`), and each asset
   carries `event_keys=7` with the deliverable keys above (`:4484-4486`). The JSON mirrors in
   `CutsceneScripts\` are dated 2026-10-26 while the assets are 2026-12-06 19:58 — I did not
   trust the mirrors; a byte scan of the three `.uasset` files returns exactly the same
   per-asset keys (CS_01: 4, CS_02: 3, CS_03: 2), which is the receipt for the table above.

**Re-derived coverage: 11 of 22 reachable, 11 unwired.**

- Reachable (11): `Ignat02`, `Ignat03`, `Ignat05`, `Ignat08`, `Grandpa01`, `Grandpa02`,
  `Grandpa03`, `Grandpa04`, `Grandpa06`, `Grandpa08`, `Grandma03`.
- Unwired (11): `Ignat01`, `Ignat04`, `Ignat06`, `Ignat07`, `Ignat09`, `Ignat10`,
  `Grandpa05`, `Grandpa07`, `Grandma01`, `Grandma02`, `Grandma04`.

Two reachability qualifiers, stated rather than hidden:

- **Only CS_01 is PIE-proven.** `_staging\...` receipt `79c43d0` logs
  `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=6` with all six events
  `accepted=1` (`Research\evidence\pi_parknight_cutscene_2026-10-01.md`). **CS_02 and CS_03
  playback is `UNVERIFIED`** — the keys exist in the assets and the endpoint binds them, but
  no PIE run has landed on `L_FactoryNight` or `L_HomeDawn` with the endpoint logging
  `mirrored_events > 0`. Their 6 lines are "wired in data, unproven at runtime".
- **`Grandpa06` (Retreat) is wired in code but its state reachability is `UNVERIFIED`.** The
  ladder `Wander→Stalk→Charge→Attack` is observed (`ff6c9c1`, and Attack in `_staging\w93_lure_run.log`);
  no run in the receipts I read shows `state -> Retreat`.

**The structural finding, and the reason this plan is short:** the beat table already
contains a row for almost every unwired line. `GNAudioPlayMap.cpp` authors 41 `EGNBeatCue`
rows with a `Voice` column (`FGNBeatRow { Beat, Name, GddRef, MusicClip, …, EGNVoiceLineId
Voice }`), and the voice arm of `FireBeat` plays it (`GNAudioPlayMap.cpp:542-546`):

```cpp
if (Row->Voice != EGNVoiceLineId::None)
{
    bAnyPlayed |= PlayVoiceLine(Row->Voice);
    VoiceResult = UEnum::GetValueAsString(Row->Voice);
}
```

The gap is **not authored content and not the dispatch path** — it is the caller layer.
`FireBeat` has exactly six gameplay call sites in the whole game mode
(`GrandpaNightGameMode.cpp:3395-3396` hour rows, `:3440` chase start rows, `:3450`
`ChaseSurvived`, `:3462` `DeathSilence`, `:3482` `DawnWin`). Twenty-odd rows with a voice id
— `ParkOpening`, `CarouselTurnsByItself`, `IgnatHearsBoots`, `IgnatRainHidesSteps`,
`IgnatHeIsListening`, `HourZeroMark`, `FlashlightFirstUse`, `GrandpaBootsSoaked`,
`GrandpaRain`, `GrandpaInWorkshop`, every `Grandma*` row, `IgnatAnswersPhone`,
`IgnatSmellsLeather`, `IgnatDontMakeNoise`, `GrandpaClimbing`, `CutsceneMidpoint` — have
**zero** callers. This plan wires callers to existing rows; it does not invent a second
audio system.

---

## 1. The dispatch API (quoted, three layers)

```cpp
// Source\GrandpaNight\GNVoiceSubsystem.h:147
UFUNCTION(BlueprintCallable, Category = "Voice")
bool PlayVoiceLine(EGNVoiceLineId LineId);
```

```cpp
// Source\GrandpaNight\GNAudioPlayMap.h:168 and :199
static bool FireBeat(EGNBeatCue Beat);
static bool PlayVoiceLine(EGNVoiceLineId LineId);
```

Chain: `FireBeat(Beat)` → row lookup → `UGNAudioPlayMap::PlayVoiceLine(Row->Voice)` →
`Voice->PlayVoiceLine(LineId)` (`GNAudioPlayMap.cpp:614`) → manifest lookup → WAV streamed as
`USoundWaveProcedural` + subtitle. `PlayVoiceLine` returns true with **no pawn** and still
times/subtitles the line (`GNVoiceSubsystem.cpp:541-611`) — the cutscene path depends on this.

**Rule for every trigger in this document: go through `FireBeat`, never call
`UGNVoiceSubsystem::PlayVoiceLine` directly from gameplay.** `FireBeat` is the only path that
also fires the row's music/stinger/SFX and writes the one log line
(`[GNLog] BEAT name=%s gdd=%s music=%s stinger=%s sfx=%s voice=%s played=%d`,
`GNAudioPlayMap.cpp:552-555`). A bare `PlayVoiceLine` would be invisible in a receipt.

A new line **replaces** the active one (`GNSubtitleTests.cpp:1012-1088` asserts replacement),
which is why the cutscene veto in §3.1 is load-bearing: firing a level cue on top of a
cutscene payload would cut a delivered line mid-word.

---

## 2. Per-line table (all 22)

Columns: id · speaker and RU text (from `Audio\Voice\subtitles.json`) · current trigger ·
proposed trigger · testability. "Owner" means the line's placement depends on a story or
mechanics decision that is not mine to take.

| # | id | speaker / text | current trigger | proposed trigger | test |
|---|---|---|---|---|---|
| 1 | Ignat01 | Ignat «Дедушка?.. Это ты?» | **UNWIRED** (row `ParkOpening`, `GNAudioPlayMap.cpp:98-99`, no caller) | **Level cue**: `L_ParkNight`, `AtSeconds=10.0`, → `FireBeat(ParkOpening)`; cutscene-vetoed, so it lands just after CS_01's `grandpa_02` at t=7.0 and reads as the answer to it | Headless: selector 4-case + table row test |
| 2 | Ignat02 | Ignat «Только не шуми... он идёт на звук.» | **Wired** — CS_01_Gate payload t=3.2 (`CutsceneScripts\CS_01_Gate.json:58/:62`; key in asset) | keep | PIE-proven (`79c43d0`) |
| 3 | Ignat03 | Ignat «До шести утра... всего шесть часов.» | **Wired** — CS_01 t=5.0 (`CS_01_Gate.json:69/:73`) **and** row `HourZeroMark` (`GNAudioPlayMap.cpp:136-137`) that never fires by design | add **fallback level cue for `L_TowerNight`** → `FireBeat(HourZeroMark)` at 10.0 s. Tower has no cutscene (`GNCutsceneEndpoint.cpp:151-172` returns `NAME_None`), so today the clock row has no owner there at all (`GrandpaNightGameMode.h:1044-1065`) | Headless: table row + no-cutscene condition |
| 4 | Ignat04 | Ignat «Фонарик... только не светить в упор.» | **UNWIRED** (row `FlashlightFirstUse`, `:146-147`, no caller; second row `IgnatFlashlightWarning`, `:148-149`, also dead) | **Verb trigger**: first `bOn` in `NotifyFlashlightToggled` (`GrandpaNightGameMode.cpp:2871`) → `FireBeat(FlashlightFirstUse)`; latch. `IgnatFlashlightWarning` stays dead until a "beam on him" condition is designed (owner) | Headless: game-mode accessor, two toggles, one beat |
| 5 | Ignat05 | Ignat «Я слышу его сапоги. Они шлёпают по воде.» | **Wired** — CS_02_Factory payload t=0.667 (asset key; mirror `CS_02_Factory.json`) | keep. Do **not** wire the dead row `IgnatHearsBoots` (`:119-120`) to a gameplay cue: **Grandpa's footsteps are silent in game** — `UGNAudioDirector::PlayEndoOneShot` (`GNAudioDirector.cpp:1568`) has no gameplay caller, only the console command at `:3359` and tests. A line about hearing boots the game never plays is a lie until the threat-footstep lane lands | CS_02 PIE-unverified; beat-row test only if the footstep gap is closed first |
| 6 | Ignat06 | Ignat «Карусель крутится... сама по себе.» | **UNWIRED** (row `CarouselTurnsByItself`, `:108-109`, no caller) | **Proximity trigger**: `L_ParkNight`, player within **1200 cm** (2D) of the carousel centre `(0,0,0)` (`SM_Carousel` 770×770×540 cm at the park origin, `Research\art_park_v2_2026-09-30.md:207`) → `FireBeat(CarouselTurnsByItself)`, once. Radius = `CloseProximityDistance` (`GrandpaNightGameMode.h:789`), owner-tunable | Headless: pure distance predicate |
| 7 | Ignat07 | Ignat «Дождь маскирует мои шаги.» | **UNWIRED** (row `IgnatRainHidesSteps`, `:122-123`, no caller) | **Verb trigger**: rising edge of `Player->IsChaseSprintActive()` in game-mode `Tick` (poll — `HandleSprintStart`, `GNCharacter.cpp:1849-1852`, has no game-mode notify today; polling avoids editing the character class) → `FireBeat(IgnatRainHidesSteps)`, once per night. Sprint is gated to chase beats (`GNCharacter.h:754`), so it lands mid-chase, which is when "the rain hides my steps" is true | Headless if the accessor can force sprint; else PIE (see §5) |
| 8 | Ignat08 | Ignat «Он остановился. Он слушает.» | **Wired** — CS_02_Factory t=5.667 | keep; row `IgnatHeIsListening` (`:127-128`) is the natural gameplay reprise **if** the owner ever wants a second home — not proposed, one owner per line | CS_02 PIE-unverified |
| 9 | Ignat09 | Ignat «Бабушка, возьми трубку... возьми же трубку...» | **UNWIRED** (row `IgnatAnswersPhone`, `:192-193`, no caller) | **OWNER DECISION** — there is no phone mechanic and no phone prop interaction in C++; the line needs either (a) a phone beat at dawn on `L_HomeDawn`, (b) a CS_FINALE key (SEQUENCER_BUILD_SPEC.md:646-671 puts `ignat_09` at FINALE.6), or (c) the row stays dead | — (blocked) |
| 10 | Ignat10 | Ignat «Запах кожи. Он работал здесь. Полвека.» | **UNWIRED** (two dead rows: `IgnatSmellsLeather`, `:205-206`; `CutsceneMidpoint`, `:306-307`) | **Level cue**: `L_FactoryNight`, `AtSeconds=10.0`, → `FireBeat(IgnatSmellsLeather)`. ⚠ **Double-row conflict**: `CutsceneMidpoint` carries the same line; it must stay dead (or be removed) while the factory cue owns Ignat10, or a future midpoint cutscene double-owns it | Headless: table row + selector |
| 11 | Grandpa01 | Grandpa «Тс-с-с...» | **Wired** — `ChaseOneStart`/`ChaseTwoStart` rows (`:247-248`, `:261-262`) via `PlayChaseMusicBeat` (`GrandpaNightGameMode.cpp:3440`); **also** CS_01 t=0.4 | keep (deliberate double home: hush at chase start, hush in intro) | Play-map row test; CS_01 PIE-proven |
| 12 | Grandpa02 | Grandpa «Игнаточка...» | **Wired** — Stalk cue `GNThreat.cpp:1562`; **also** CS_01 t=7.0 | keep; the GDD "one line vs 8-line pack" ruling (§4) may revisit the pack, not the trigger | Covered by existing state-cue test |
| 13 | Grandpa03 | Grandpa «Иди сюда, милый. Не бойся.» | **Wired** — Charge cue `GNThreat.cpp:1567` (CUTSCENE_SPECS.md:369-377 calls it "reserved"; the shipped code uses it as the Charge cue) | keep unless the tone ruling changes the pack | Existing state-cue test |
| 14 | Grandpa04 | Grandpa «Я всегда проверяю карусели. Всегда.» | **Wired** — CS_02_Factory t=7.167 (row `GrandpaChecksCarousel`, `:114-115`, is dead) | keep CS_02 as the single owner. ⚠ Do **not** also fire the carousel row from the Ignat06 proximity cue — that would double-own the line (the Ignat03 mistake, `GrandpaNightGameMode.h:1044-1065`) | CS_02 PIE-unverified |
| 15 | Grandpa05 | Grandpa «Дождь... мой дождь.» | **UNWIRED** (row `GrandpaRain`, `:169-170`, no caller) | **OWNER DECISION / waits for CS_FINALE** (SEQUENCER_BUILD_SPEC.md puts `grandpa_05` at FINALE.4). Cheap alternative if the owner wants it now: fire `GrandpaRain` after `ChaseSurvived` on `L_ParkNight` (he retreats into the rain). Both options are story choices | — (blocked) |
| 16 | Grandpa06 | Grandpa «Сапоги промокли. Давно промокли.» | **Wired** — Retreat cue `GNThreat.cpp:1578`; row `GrandpaBootsSoaked` (`:167-168`) also exists, dead | keep; Retreat reachability `UNVERIFIED` (no receipt shows `state -> Retreat`) | Existing state-cue test; runtime reachability needs PIE |
| 17 | Grandpa07 | Grandpa «В цеху темно. Как тогда.» | **UNWIRED** (two dead rows: `GrandpaInWorkshop`, `:175-176`; `GrandpaClimbing`, `:224-225`) | **Level cue**: `L_FactoryNight`, `AtSeconds=13.0`, → `FireBeat(GrandpaInWorkshop)` — 3 s after Ignat10, so the factory opens with a two-line exchange. `GrandpaClimbing` stays dead (no tower mechanic) | Headless: table row + selector |
| 18 | Grandpa08 | Grandpa «Шесть утра? Не дождёшься.» | **Wired** — Attack cue `GNThreat.cpp:1573`; **also** CS_03_Dawn t=6.833 | keep | Existing state-cue test; CS_03 PIE-unverified |
| 19 | Grandma01 | Grandma «Игнаточка, солнышко. Я на смене, вернусь утром.» | **UNWIRED** (row `GrandmaCallPickup`, `:184-185`, no caller) | **OWNER DECISION** — phone cluster with Ignat09 (SEQUENCER spec: INTRO.4) | — (blocked) |
| 20 | Grandma02 | Grandma «Не сиди у окна, пожалуйста.» | **UNWIRED** (row `GrandmaNotByWindow`, `:186-187`) | **OWNER DECISION** — phone cluster (SEQUENCER spec: INTRO.4) | — (blocked) |
| 21 | Grandma03 | Grandma «Фонарик деда в шкафу. Если что.» | **Wired** — CS_03_Dawn t=0.8 | keep | CS_03 PIE-unverified |
| 22 | Grandma04 | Grandma «Целую. Спи, родной.» | **UNWIRED** (row `GrandmaGoodnight`, `:190-191`) | **OWNER DECISION** — phone cluster (SEQUENCER spec: INTRO.5) | — (blocked) |

**Count after Phase 1 (§5): 17 of 22 reachable.** Remaining 5 are all owner-blocked:
`Ignat09`, `Grandma01`, `Grandma02`, `Grandma04` (one phone decision) and `Grandpa05`
(one finale decision).

---

## 3. The two new mechanisms

Both are deliberately small, reuse `FireBeat`, and copy a pattern already proven in this
codebase rather than inventing one.

### 3.1 Level cues — a data table plus a pure predicate plus a latch

The predicate copies `UGNHudWidget::ShouldRevealObjective`
(`GNHudWidget.cpp:379-395`), which already solves exactly this problem (a time delay that
must yield to a cutscene) and is covered by a four-case headless test
(`Tests\GNHudWidgetTests.cpp:301-324`):

```cpp
bool UGNHudWidget::ShouldRevealObjective(float ElapsedSeconds, float DelaySeconds, bool bCutscenePlaying)
{
    if (ElapsedSeconds < DelaySeconds) { return false; }
    return !bCutscenePlaying;
}
```

Proposed, in `GNAudioPlayMap` (the beat table's owner):

```cpp
// GNAudioPlayMap.h
struct FGNLevelCueRow { FName Level; float AtSeconds; EGNBeatCue Beat; };

static int32 NumLevelCues();
static bool GetLevelCue(int32 Index, FGNLevelCueRow& Out);
static bool ShouldFireLevelCue(float ElapsedSeconds, float AtSeconds, bool bCutscenePlaying);
// read-only row accessor the tests currently lack (see §4):
static EGNVoiceLineId GetBeatVoiceId(EGNBeatCue Beat);
```

Phase-1 rows (all four reuse authored rows, all cutscene-vetoed):

| Level | AtSeconds | Beat | Line |
|---|---|---|---|
| `L_ParkNight` | 10.0 | `ParkOpening` | Ignat01 |
| `L_FactoryNight` | 10.0 | `IgnatSmellsLeather` | Ignat10 |
| `L_FactoryNight` | 13.0 | `GrandpaInWorkshop` | Grandpa07 |
| `L_TowerNight` | 10.0 | `HourZeroMark` | Ignat03 (no-cutscene fallback) |

Driver: `AGrandpaNightGameMode::Tick`, as a sibling of `CheckChaseTriggers()` (`:1781`) and
before the dawn test — same ordering contract the file already documents at `:1778-1786`.
State: a `TArray<bool> LevelCuesFired` sized on first use and latched exactly like
`ChaseBeatsFired` (`GrandpaNightGameMode.cpp:2471-2473`, latch writes at `:2515/:2529/:2555`).
Veto input: `IsCutscenePlaying()` (`GrandpaNightGameMode.cpp:3129-3152`).

Values that define the conditions, for the implementer:

- `AtSeconds` is measured against `NightElapsedSeconds` (`GrandpaNightGameMode.cpp:1738`),
  the same clock the hour rows use.
- The CS_01 veto matters because the cutscene auto-cues on menu close
  (`bAutoCueOnMenuClose=true`, `GNCutsceneEndpoint.cpp`) and runs ≈9 s
  (`GrandpaNightGameMode.h:677-680` measures ≈9.0 s against `ObjectiveRevealDelaySeconds =
  8.0f`, `:688`). With the veto, the park cue fires on the first tick after both the clock
  passes 10.0 s **and** the cutscene ends — it cannot cut `grandpa_02` at t=7.0.
- `L_TowerNight` row: Tower deliberately has no cutscene
  (`AGNCutsceneEndpoint::CutsceneForLevel`, `GNCutsceneEndpoint.cpp:151-172`), and the header
  already states the consequence — "on a level with no intro cutscene the clock row has no
  owner at all" (`GrandpaNightGameMode.h:1044-1065`). This row is that owner. If a Tower
  cutscene is ever authored, the row must be deleted in the same change.

### 3.2 Verb and proximity triggers (three small latches, no new table)

| Line | Function | Condition (values) | Latch |
|---|---|---|---|
| Ignat04 | `NotifyFlashlightToggled(bool bOn, FVector, FVector)` — `GrandpaNightGameMode.cpp:2871` | `bOn == true` on the **first** toggle of the night | `bool bFlashlightIntroFired` |
| Ignat07 | game-mode `Tick`, poll `Player->IsChaseSprintActive()` rising edge | first `false → true` of the night; sprint is only reachable while the chase gate is open (`GNCharacter.h:754`) | `bool bRainCueFired` |
| Ignat06 | game-mode `Tick`, `FVector::DistSquared2D(PlayerLoc, FVector(0,0,0)) <= 1200²` | `L_ParkNight` only; carousel footprint ±387 cm at the origin (`Research\art_park_v2_2026-09-30.md:207`) | `bool bCarouselCueFired` |

`NotifyFlashlightToggled` is already called from `SetFlashlight` (`GNCharacter.cpp:1641`)
and `ForceFlashlightOff` (`:1671`), so the hook point exists and needs no character edit.
The sprint and carousel cues read state in `Tick`, so no character or threat edit either.

**Why not add `NotifySprintStarted` to GNCharacter:** `GNCharacter.*` is the project's
hottest shared file (AGENTS.md §2.1 rule 4 records two concurrency failures). A rising-edge
poll in the game mode is one bool and zero risk to the character class.

---

## 4. Test plan

### 4.0 The seam that is missing today

`UGNAudioPlayMap` exposes **no row reader** — only `FireBeat`, `GetBeatName` and
`GetBeatGddRef` (`Source\GrandpaNight\Tests\GameplayHomeTests.cpp:1384-1389` says so in a
comment). Without a reader a test can see that `FireBeat` returned true and the log line, but
not **which voice id** the row carries — so a row silently repointed to `None` would keep
every test green. **`GetBeatVoiceId(EGNBeatCue)` is a prerequisite for the whole plan**, and
it is the first commit (§5 Phase 0). It is read-only; it changes no behaviour.

### 4.1 Headless-assertable (existing fixtures, no PIE)

Fixtures: `FScopedTestWorld` (`Tests\GNSubtitleTests.cpp:301+`, installs world subsystems),
`FGNGameModeTestAccessor` (`Tests\GNTestAccessors.h:132` — `Tick`, `SetPlayerCharacter`,
`UpdateChase`, `ClearThreat`), `FGNCharacterTestAccessor` (`:50`).

| Test | Asserts | Sabotage that must turn it red |
|---|---|---|
| `Voice.PlayMap.EveryLevelCueNamesARealLine` | for each row of the cue table, `GetBeatVoiceId(Beat) != None` **and** the expected id equals the id in §3.1 | point the park row at `HoldBreath` (Voice=`None`) → red |
| `Voice.PlayMap.LevelCueRowsAreUniqueAndSorted` | one row per (Level, Beat); ascending `AtSeconds` within a level | duplicate the factory 10.0 row → red |
| `Voice.PlayMap.ShouldFireLevelCue` (4 cases, mirroring `GNHudWidgetTests.cpp:301-324`) | before delay → false; at delay → true; cutscene playing → false; cutscene ended → true | delete the `bCutscenePlaying` clause in the product → the veto case red |
| `Voice.Flashlight.FirstUseFiresOnce` | `NotifyFlashlightToggled(true, …)` twice → the `FlashlightFirstUse` beat fired once. Observable without a log parser: the latch is exposed via a test accessor, or assert `FireBeat` count in a scoped hook | remove the latch → second toggle fires again, red |
| `Voice.Carousel.ProximityPredicate` | pure distance: 1199 cm → true, 1201 cm → false, wrong level → false | replace `<=` with `<` and test the boundary, or drop the level check → wrong-level case red |
| `Voice.LevelCue.TowerHourZeroFallback` | `L_TowerNight` has a `HourZeroMark` row and `CutsceneForLevel(L_TowerNight) == NAME_None`; `L_ParkNight` has **no** `HourZeroMark` row (the CS_01 payload owns Ignat03 there) | add the row to the park table → red |
| `Voice.PlayMap.CutsceneOwnedLinesAreNotDoubleOwned` | the set of lines reachable from gameplay rows ∩ the 9 cutscene keys = {`grandpa_01`, `grandpa_02`, `grandpa_08`} exactly — the three deliberate overlaps — and `ignat_03` is **not** in the gameplay union beyond the Tower fallback | add `IgnatSmellsLeather`-style duplicate for `grandpa_04` (the carousel temptation in §2 row 14) → red |

The last test is the direct guard against re-creating the Ignat03 bug that
`GrandpaNightGameMode.h:1044-1065` spends a paragraph forbidding ("DO NOT 'FIX' THAT BY
INITIALIZING LastAnnouncedHour TO -1").

### 4.2 Needs PIE

| What | Why | How |
|---|---|---|
| CS_02/CS_03 payload playback | keys exist in assets, `event_keys=7` per asset in the suite log, but no PIE receipt shows `mirrored_events > 0` on Factory or Home | one PIE night per level with the `79c43d0` instrument; acceptance is `cutscene endpoint FINISHED … mirrored_events=N` with N ≥ 3 for CS_02 and ≥ 2 for CS_03 |
| Sprint cue (Ignat07) if the accessor cannot force `IsChaseSprintActive()` | sprint depends on the chase gate and stamina; if `FGNCharacterTestAccessor` cannot set the gate, only a real chase beat produces a sprint | PIE: enter `CHASE_1`, hold sprint, assert `[GNLog] BEAT name=IgnatRainHidesSteps … voice=EGNVoiceLineId::Ignat07 played=1` once |
| Threat footsteps audibility (gate for any Ignat05 gameplay cue) | `PlayEndoOneShot` has no gameplay caller (§2 row 5) | PIE + ears; a human must hear the boots before the line can claim they are audible |
| A human listening | the project's own rule: `played=1` is the log's claim, "a human has still not listened" (`AGENTS.md` §4 audio row) | owner |

### 4.3 Not testable, do not pretend otherwise

- That a line is **good** in place. The render-gate analogue for audio is the owner's ears;
  no assertion substitutes for it.
- Subtitle timing drift on a new cue — the existing drift tests
  (`Voice.SubtitleWindowWithinAudio`, `GNSubtitleTests.cpp:747-801`) apply unchanged because
  every cue goes through the same `PlayVoiceLine` path.

---

## 5. Ordering

**Phase 0 — seam (one small commit, no behaviour change).**
`GetBeatVoiceId(EGNBeatCue)` in `GNAudioPlayMap` + the four headless table/predicate tests
that do not need the cue table yet (§4.1 rows 1, 3, 7 — the last two guarded by the current
table). Done criterion: suite green with the new tests, and one deliberate sabotage run
showing each new assertion can fail.

**Phase 1 — immediate, no owner input (all reuse authored rows):**
1. Level-cue mechanism (§3.1) + the four rows: `ParkOpening`, `IgnatSmellsLeather`,
   `GrandpaInWorkshop`, Tower `HourZeroMark`.
2. Flashlight latch → `FlashlightFirstUse`.
3. Sprint rising edge → `IgnatRainHidesSteps`.
4. Carousel proximity → `CarouselTurnsByItself`.

Coverage: **11 → 17 of 22.** Every line is a row that already exists; no new text, no new
audio, no cutscene edit. Verification: full suite `-nullrhi` (record of record is
`_staging\testrun_w99e1_nullrhi.log.copy:2850`, 270/269/1) plus one PIE night on
`L_ParkNight` showing the two park cues and the flashlight cue in the log, and one on
`L_FactoryNight` showing the two factory cues.

**Phase 2 — owner decisions, in the order they unblock the most lines:**
1. **The phone cluster** (unblocks 4 lines: `Ignat09`, `Grandma01`, `Grandma02`,
   `Grandma04`). One decision: is there a phone beat, a FINALE key set, or does the cluster
   stay archive-only? `Research\audio_coverage_gap_2026-09-28.md` §6 P0 #3 and
   `Research\CUTSCENE_SPECS.md:437` already frame it.
2. **`Grandpa05`** (unblocks 1 line): CS_FINALE key vs the `ChaseSurvived` reprise.
3. **The tone ruling** — GDD "Grandpa speaks one line" vs the shipped 8-line pack. This does
   not block any trigger, but it decides whether `Grandpa03`/`Grandpa08` keep their current
   state-cue homes (`Research\audio_coverage_gap_2026-09-28.md` §3b).
4. **CS_03 / CS_FINALE asset work** — the shipped cutscenes are ~9 s stubs carrying 9 keys;
   `SEQUENCER_BUILD_SPEC.md:646-671` plans 60/45/90 s sequences assigning 14 lines. That is
   an editor lane with its own receipt requirements, not part of this plan's C++ work.
5. **The threat-footstep lane** — `PlayEndoOneShot` needs a gameplay caller before any
   "I hear his boots" gameplay cue is honest. Separate audio lane.

Do not let Phase 2 block Phase 1: Phase 1 touches only `GNAudioPlayMap.*` and
`GrandpaNightGameMode.*` and adds no content dependency.

---

## 6. UNVERIFIED register (do not quote these as facts)

| Claim | Status |
|---|---|
| CS_02 / CS_03 runtime playback | `UNVERIFIED` — keys verified in assets + suite log; no PIE receipt |
| `Retreat` state reachability (owner of `Grandpa06`) | `UNVERIFIED` — wired at `GNThreat.cpp:1578`, no receipt shows `state -> Retreat` |
| Whether the night clock runs while the main menu is open | `UNVERIFIED` — the level-cue predicate is cutscene-vetoed regardless, but the implementer must confirm what `NightElapsedSeconds` does before menu close so the park cue cannot fire behind the menu |
| Whether `FGNCharacterTestAccessor` can force `IsChaseSprintActive()` | `UNVERIFIED` — decides headless vs PIE for the Ignat07 test |
| Audibility of Grandpa's footsteps in the shipped build | **Known negative for the SFX path** (`PlayEndoOneShot` has no gameplay caller) — a human PIE listen is still the acceptance test |

## 7. Evidence commands used (re-runnable)

```
Grep  Source/GrandpaNight/GNThreat.cpp            PlayStateVoiceCue / PlayVoiceLine
Grep  Source/GrandpaNight/GNAudioPlayMap.cpp      "-> Voice" rows + FireBeat voice arm
Grep  Source/GrandpaNight/GrandpaNightGameMode.cpp FireBeat call sites
Grep  Source/                                     PlayEndoOneShot   (callers: console + tests only)
Grep  Source/                                     Endo_Step          (registry only)
Grep -a -o -E '(grandpa|ignat|grandma)_[0-9]+' Content/.../CS_0*.uasset   (byte scan, 9 keys)
Read  _staging/testrun_w99e1_nullrhi.log.copy:4484-4486, :4547
```

Receipt for this document: this file. No project file was modified.
