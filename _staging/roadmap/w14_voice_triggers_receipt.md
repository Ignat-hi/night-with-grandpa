# w14 — voice trigger coverage: Phase 0 + Phase 1 receipt

Lane: w14-voice-triggers. Date: 2026-12-07. Project HEAD at lane start: `b0cb55e`
(worktree shared with other lanes; this lane touched only the five files below).

Scope executed: **Phase 0** (the `GetBeatVoiceId` seam + level-cue table/predicate accessors)
and **Phase 1** (four level cues, three latches, cutscene veto, latch rules) exactly as
`design_voice_triggers.md` §3.1/§3.2/§5 define them. No UBT build, no editor, no suite run,
no git command — this is an EDIT-ONLY lane, so **compile status is UNVERIFIED by design**
(see §7). Every dispatch goes through `UGNAudioPlayMap::FireBeat`; no second audio system,
no direct `UGVoiceSubsystem::PlayVoiceLine` call from gameplay.

---

## 1. Files changed

| File | Change | Lines |
|---|---|---|
| `Source/GrandpaNight/GNAudioPlayMap.h` | new `FGNLevelCueRow` plain struct + four static accessors | +72 (struct/comment `:141-165`, declarations `:217-263`) |
| `Source/GrandpaNight/GNAudioPlayMap.cpp` | level-cue table + `NumLevelCues`/`GetLevelCue`/`ShouldFireLevelCue`/`GetBeatVoiceId` | +76 (table `:321-364`, impls `:628-659`) |
| `Source/GrandpaNight/GrandpaNightGameMode.h` | include, voice-trigger section, named beat constants, latch members, `NightLevelName` | +109 (`:13-17`, `:442-503`, `:995-1026`, `:1321-1330`) |
| `Source/GrandpaNight/GrandpaNightGameMode.cpp` | BeginPlay level read, Tick driver calls, flashlight latch, five new functions, `PlayChaseMusicBeat` mapping extraction | +216 (`:707-714`, `:1792-1798`, `:2895-2913`, `:3445-3627`) + ~20 rewritten in `:3659-3678` |
| `Source/GrandpaNight/Tests/GNVoiceTriggerTests.cpp` | **new file**, nine automation tests | 779 |

Total ≈ 1,252 added lines. No other file was touched; `GNLoadingScreen.*`,
`Tests/GNLoadingScreenTests.cpp`, `Tests/GNMenuWidgetRenderTests.cpp`,
`Tests/GNHudWidgetTests.cpp`, `GNAudioDirector.*`, `Tests/GNAudioDirectorTests.cpp` were not
opened for edit. `GNCharacter.*` was NOT edited — the design's own reasoning (§3.2 "why not
add `NotifySprintStarted`") held: the sprint cue is polled in the game mode.

## 2. Phase 0 — the seam

| Item | Where |
|---|---|
| `FGNLevelCueRow` (plain struct: `Level` FName, `AtSeconds` float, `Beat` EGNBeatCue) | `GNAudioPlayMap.h:155-165` |
| `static int32 NumLevelCues()` | decl `GNAudioPlayMap.h:236`, impl `GNAudioPlayMap.cpp:628-631` |
| `static bool GetLevelCue(int32, FGNLevelCueRow&)` — false on out-of-range, out param untouched | decl `:240`, impl `:633-641` |
| `static bool ShouldFireLevelCue(float Elapsed, float At, bool bCutscenePlaying)` — floor first, then `return !bCutscenePlaying;` (copied from `UGNHudWidget::ShouldRevealObjective`) | decl `:253`, impl `:643-653` |
| `static EGNVoiceLineId GetBeatVoiceId(EGNBeatCue)` — the missing row reader (§4.0 prerequisite; read-only) | decl `:263`, impl `:655-659` |

The four accessors are plain statics, not UFUNCTIONs: UHT cannot carry a plain struct through
a Blueprint signature and Blueprint has no consumer for this table (comment at
`GNAudioPlayMap.h:230-232`).

## 3. Phase 1 — four level cues

Table: `GNAudioPlayMap.cpp:356-362` (comment `:321-355`), count `:364`. Rows are keyed on the
**clean** map name (`L_ParkNight`, never `UEDPIE_0_L_ParkNight`); the game mode resolves it
once in `BeginPlay` via `UGameplayStatics::GetCurrentLevelName(this, true)`
(`GrandpaNightGameMode.cpp:712`) — the same call the cutscene endpoint uses.

| Level | At (s) | Beat | Voice | Row |
|---|---|---|---|---|
| `L_ParkNight` | 10.0 | `ParkOpening` | Ignat01 | `GNAudioPlayMap.cpp:358` |
| `L_FactoryNight` | 10.0 | `IgnatSmellsLeather` | Ignat10 | `:359` |
| `L_FactoryNight` | 13.0 | `GrandpaInWorkshop` | Grandpa07 | `:360` |
| `L_TowerNight` | 10.0 | `HourZeroMark` | Ignat03 | `:361` |

Driver: `AGrandpaNightGameMode::Tick` → `CheckLevelVoiceCues(NightLevelName)`
(`GrandpaNightGameMode.cpp:1797`; implementation `:3503-3567`), a sibling of
`CheckChaseTriggers()` (`:1790`) and above the dawn test, reading `NightElapsedSeconds` after
this frame's advance (`:1747`). Latch: `TArray<bool> LevelCuesFired`
(`GrandpaNightGameMode.h:1002`), sized lazily against `NumLevelCues()` and re-synced on a size
mismatch like `ChaseBeatsFired`. Semantics, all deliberate and commented in place:

- rows for OTHER levels are never marked fired (a night belongs to one map);
- the latch is written BEFORE the dispatch and holds even if `FireBeat` returns false — a
  missing mixer is not a reason to retry a one-shot every frame for the rest of the night;
- one `IsCutscenePlaying()` read per pass, and only while something is pending for this level.

Veto: `IsCutscenePlaying()` (`GrandpaNightGameMode.cpp:3166-3189`) — the reason is measured,
not stylistic: a new voice line replaces the active one, so a park cue firing at t=10 over a
CS_01 that ran long would cut a delivered line mid-word. The tower row exists BECAUSE the
tower has no cutscene (`CutsceneForLevel` returns `NAME_None`; pinned by test 8 with a park
negative control) — if a tower cutscene is ever authored, delete that row in the same change
(noted at `GNAudioPlayMap.cpp:343-345` and in the test comment).

## 4. Phase 1 — three latches

| Line | Condition | Where implemented | Latch |
|---|---|---|---|
| Ignat04 | first `bOn` of the night in `NotifyFlashlightToggled` | dispatch `GrandpaNightGameMode.cpp:2909-2913` (hook point already existed at `GNCharacter.cpp:1641`/`:1671`; no character edit) | `bFlashlightIntroFired` (`GrandpaNightGameMode.h:1009`) |
| Ignat07 | sprint rising edge, polled: `!bAlreadyFired && !bWasSprinting && bIsSprinting` | `ShouldFireSprintCue` `GrandpaNightGameMode.cpp:3466-3473`; poll + call `:3576-3582` | `bRainCueFired` (`:1012`), edge memory `bWasSprinting` (`:1018`) |
| Ignat06 | park only, `FVector::DistSquared2D(PlayerLoc, ZeroVector) <= Square(Radius)` | `ShouldFireCarouselCue` `:3475-3491`; poll `:3588-3593` | `bCarouselCueFired` (`:1015`) |

Named beat constants so the tests read what the runtime dispatches:
`FlashlightCueBeat` / `RainCueBeat` / `CarouselCueBeat` (`GrandpaNightGameMode.h:496-498`),
plus `ChaseMusicCue(EGNChaseBeat)` (`:492`, impl `GrandpaNightGameMode.cpp:3493-3501`) which
`PlayChaseMusicBeat` now uses (`:3666`). Carousel radius = `CloseProximityDistance`
(`GrandpaNightGameMode.h:857`, default 1200.0f, EditAnywhere) — one owner for the number, not
a second hardcoded 1200. Z is ignored deliberately: a crouch would otherwise change the
trigger radius.

Observation seam: `GetVoiceTriggerFireCount(EGNBeatCue)` (`GrandpaNightGameMode.h:502-503`,
impl `:3623-3627`), a monotonic per-beat dispatch counter incremented in `FireVoiceTrigger`
(`:3596-3621`) BEFORE `FireBeat`. The counter records TRIGGERING, not playback — playback
evidence is FireBeat's own `[GNLog] BEAT` line and, ultimately, a human's ears. Every dispatch
also logs `[GNLog] voice trigger beat=%s elapsed_s=%.3f played=%d count=%d` (`:3618-3620`).

## 5. Tests — nine, all in `Tests/GNVoiceTriggerTests.cpp`

Suite prefix `NightWithGrandpa.` (matches the project's command
`Automation RunTests GrandpaNight+NightWithGrandpa`; the file's own root is `NightWithGrandpa`
so no second filter root is introduced).

| # | Test name | Asserts | Sabotage recipe (exact product line) |
|---|---|---|---|
| 1 | `NightWithGrandpa.Voice.PlayMap.EveryLevelCueNamesARealLine` (`:214`) | the four rows read back with the design's (level, second, beat, voice) values; every row's voice is real; out-of-range reads refuse and do not write the out param | `GNAudioPlayMap.cpp:358` — change `EGNBeatCue::ParkOpening` to `EGNBeatCue::HoldBreath` (Voice=None) |
| 2 | `NightWithGrandpa.Voice.PlayMap.LevelCueRowsAreUniqueAndSorted` (`:289`) | one row per (Level, Beat); ascending `AtSeconds` within a level | append a duplicate `{ FName(TEXT("L_FactoryNight")), 10.0f, EGNBeatCue::IgnatSmellsLeather }` after `GNAudioPlayMap.cpp:359` |
| 3 | `NightWithGrandpa.Voice.PlayMap.ShouldFireLevelCue` (`:343`) | 5 cases: below floor false; at the floor true; at floor with cutscene false; cutscene overrunning +6 s false; past floor with cutscene over true | `GNAudioPlayMap.cpp:652` — replace `return !bCutscenePlaying;` with `return true;` |
| 4 | `NightWithGrandpa.Voice.LevelCue.DriverFiresEachRowOnce` (`:381`) | drives the REAL `Tick` through `FGNGameModeTestAccessor`: park 9.95 no fire → 10.0 fires once → 10.5 still once; factory 10.01 row 1 only, 12.99→13.01 row 2 only; tower 10.01 fires | `GrandpaNightGameMode.cpp:1797` — delete `CheckLevelVoiceCues(NightLevelName);` from `Tick` (the test never calls the function directly) |
| 5 | `NightWithGrandpa.Voice.Flashlight.FirstUseFiresOnce` (`:467`) | OFF does not fire; first ON fires once; further ON/OFF/ON toggles keep count 1; the latch beat carries Ignat04 | `GrandpaNightGameMode.cpp:2909` — remove `&& !bFlashlightIntroFired` from the guard |
| 6 | `NightWithGrandpa.Voice.Sprint.RisingEdgeOnlyOnce` (`:525`) | 5 predicate cases (no edge on false→false, edge on false→true, no edge on true→true, no edge when already fired, falling edge is not a trigger); the latch beat carries Ignat07 | `GrandpaNightGameMode.cpp:3472` — drop the `!bWasSprinting` term (e.g. `return !bAlreadyFired && bIsSprinting;`) |
| 7 | `NightWithGrandpa.Voice.Carousel.ProximityPredicate` (`:560`) | 1199 true, exactly 1200 true (boundary inside), 1201 false, Z ignored, wrong level false, empty level false, non-positive radius false; the latch beat carries Ignat06 | (either turns it red) `GrandpaNightGameMode.cpp:3490` change `<=` to `<`; or `:3479` delete the `L_ParkNight` level check |
| 8 | `NightWithGrandpa.Voice.LevelCue.TowerHourZeroFallback` (`:599`) | `CutsceneForLevel(L_TowerNight).IsNone()` with park negative control; exactly one tower row and it is HourZeroMark; the park has NO HourZeroMark row; the row carries Ignat03 | add `{ FName(TEXT("L_ParkNight")), 10.0f, EGNBeatCue::HourZeroMark }` to `GLevelCueTable` |
| 9 | `NightWithGrandpa.Voice.PlayMap.CutsceneOwnedLinesAreNotDoubleOwned` (`:673`) | every wired beat (read from the shipped constants/table) is real and carries a real line; intersection with the 9 cutscene keys is exactly {Grandpa01 (chase rows), Ignat03 (tower clock row)}; the seven CS_02/CS_03-delivered lines are unreachable from this layer | `GrandpaNightGameMode.h:498` — change `CarouselCueBeat = EGNBeatCue::CarouselTurnsByItself` to `EGNBeatCue::GrandpaChecksCarousel` (voice Grandpa04, a CS_02 key) |

Fixture notes: the world fixture is `FScopedVoiceTestWorld`, a copy of `GNChaseTests.cpp`'s
`FScopedChaseWorld` sequence (`CreateWorld → CreateNewWorldContext → SetCurrentWorld →
InitializeActorsForPlay → SetBegunPlay`), because `SetBegunPlay` is what lets the spawned game
mode's `BeginPlay` run. Tests 1/2/3/6/7/8/9 build no world and are pure table/predicate
assertions. Flags: `EditorContext | CommandletContext | ProductFilter` (the pair
`GNChaseTests.cpp` uses). Where a world cannot be created the world tests skip LOUDLY
(`AddWarning("CONTRACT NOT EXERCISED (this is not a pass): …")`) rather than passing silently.

## 6. Decisions and deviations (each deliberate; read before judging a test)

1. **Doc §4.1 row 7's expected set cannot be asserted literally.** The doc expects the
   gameplay∩cutscene-key intersection to equal `{grandpa_01, grandpa_02, grandpa_08}`. But
   `grandpa_02`/`grandpa_08` are not beat rows at all — they are dispatched by
   `GNThreat::PlayStateVoiceCue`, so `GetBeatVoiceId` cannot see them and no row-level test
   can. Test 9 therefore asserts the row-level invariant `{Grandpa01, Ignat03}` (Ignat03
   sanctioned by the tower fallback), explicitly forbids the seven other cutscene keys, and
   carries an `AddInfo` note recording that the threat-lane half of the doc's set is outside
   this file's reach. The doc's own intent — no Phase-1 row cut off CS_02/CS_03's delivered
   lines — is fully enforced.
2. **Sprint latch: headless scope stated, not hidden.** Forcing `IsChaseSprintActive()` would
   need a seam in `Tests/GNTestAccessors.h`, which this lane does not own, so test 6 asserts
   the exact predicate the Tick path calls (the real poll is one line above it at
   `:3576-3582`). The end-to-end hookup is the PIE recipe in §8. The design anticipated this
   split (§4.2 row 2).
3. **No cutscene veto on the flashlight latch** — §3.2 defines none, and the code comment at
   `GrandpaNightGameMode.cpp:2903-2908` records the risk instead of silently adding one: a
   torch toggle inside the ~9 s CS_01 window would replace the cutscene's active line. Input
   is locked only for the intro's first second, so the window is real but narrow. Flagged for
   the owner rather than decided here.
4. **Carousel radius reuses `CloseProximityDistance` (1200 cm, EditAnywhere)** rather than a
   second literal. The value matches the doc's `1200²` at the shipped default; because the
   property is EditAnywhere, an owner edit changes the trigger radius — recorded so nobody
   later reads that as drift.
5. **`NightLevelName` is a new PUBLIC member** (`GrandpaNightGameMode.h:1321-1330`, set once in
   `BeginPlay`, `:712`), public for the same reason `CurrentGameHour` is: a headless test world
   has no meaningful map name, so the test sets the fact the driver reads. Nothing in gameplay
   writes it outside `BeginPlay`.
6. **`PlayChaseMusicBeat` was refactored to use `ChaseMusicCue()`** (`:3666`) so test 9 reads
   the shipped mapping instead of a transcription. Behaviour is unchanged: an unmapped beat
   still logs `chase music skipped … reason=no-cue-for-this-beat` and returns.
7. **`GetBeatVoiceId` is not a UFUNCTION.** §4.0 asks for a row reader; nothing in Blueprint
   consumes it, and a UFUNCTION would add reflection surface for a test seam.

**Design §6 open item answered — "whether the night clock runs while the main menu is open".**
It does not. The menu applies its pause through `UGNMenuSystem::TryApplyPendingState`
(`GNMenuSystem.cpp:1840`) at `:1874` (`if (!PC->SetPause(bPauseRequested))`), and the
packaged run carries the effect: `_staging/w73_packaged_run.log:1758` and `:1886` read
`[GNLog] menu state=MainMenu paused=1 origin=MainMenu`. A paused world does not tick the game
mode, so `NightElapsedSeconds` cannot advance behind the menu and no level cue can fire there.
Static + preserved-log evidence, re-read this session; not a fresh PIE run.

## 7. UNVERIFIED (do not quote as facts)

1. **Compile status of all five files is UNVERIFIED.** This lane is EDIT-ONLY: no UBT build,
   no editor, no suite run was permitted. The files were reviewed statically against the
   installed headers (signatures checked: `FGNGameModeTestAccessor::Tick` at
   `Tests/GNTestAccessors.h:136-139`, `NotifyFlashlightToggled(bool, FVector, FVector)` at
   `GrandpaNightGameMode.h:648`, `CutsceneForLevel(const FString&)` at `GNCutsceneEndpoint.h:267`,
   `IsChaseSprintActive()` at `Character/GNCharacter.h:673`), but only the build lane's run
   can confirm UHT acceptance of the plain struct, the `static constexpr EGNBeatCue` members,
   and the `UFUNCTION(BlueprintPure)` with an `EGNBeatCue` parameter.
2. **Runtime behaviour of any cue is UNVERIFIED.** No PIE night ran this lane. The log lines
   to look for are specified in §8.
3. **Coverage arithmetic is inherited, not re-measured.** Phase 1 adds six newly reachable
   lines (Ignat01, Ignat10, Grandpa07, Ignat04, Ignat07, Ignat06) plus one additional owner
   for an already-reachable line (Ignat03 on the tower), which matches the doc's "11 → 17 of
   22" only if the doc's 11-line baseline holds. This lane did not re-count the baseline.
4. **The flashlight-latch cutscene overlap** (§6 item 3) is a recorded risk, not a measured
   defect: no run exists in which a torch toggle happened during CS_01.
5. **CS_01's duration on the park** is quoted from the design doc (≈9 s) and
   `ObjectiveRevealDelaySeconds = 8.0f`; no fresh measurement was taken. It only matters for
   whether the park cue at 10.0 s ever defers — with the shipped values it should fire at
   ~10.0 s because the veto has already expired.

## 8. What the build lane must run (this lane cannot)

1. **Compile** (kill → build → relaunch per AGENTS.md §2.3, via
   `_staging\rebuild_and_launch.ps1`, not a hand-rolled UBT call). Expect zero new
   diagnostics; any diagnostic in the five files is this lane's.
2. **Suite** (never hand-roll the invocation; AGENTS.md §3 trap 5b):
   `_staging\run_suite.ps1 -Tag <name>` which carries the quoting for
   `Automation RunTests GrandpaNight+NightWithGrandpa; Quit`. The nine new names are listed
   in §5. Execute each sabotage recipe in §5 against a scratch build and confirm the named
   test goes red, then revert.
3. **PIE — park night** (one night, `L_ParkNight`): expect once each
   `[GNLog] voice trigger beat=ParkOpening elapsed_s=~10.0 … count=1` and
   `BEAT name=ParkOpening … voice=…Ignat01 played=1`; press the torch once → one
   `beat=FlashlightFirstUse … count=1`; enter `CHASE_1` and hold sprint → one
   `beat=IgnatRainHidesSteps … count=1` (the §6-item-2 hookup); walk to the park origin →
   one `beat=CarouselTurnsByItself … count=1`.
4. **PIE — factory night** (one night, `L_FactoryNight`): expect
   `beat=IgnatSmellsLeather … count=1` at ~10 s and `beat=GrandpaInWorkshop … count=1` at
   ~13 s, and NOT the park cues.
5. **PIE — tower night** if a tower session is run: `beat=HourZeroMark … count=1` at ~10 s.
