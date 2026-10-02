# GDD currency audit — 2026-10-01

**Scope.** Does `GDD.md` (uncommitted, 233 lines) still describe the game that exists?
Read-only pass: `GDD.md` in full, plus `Source\GrandpaNight\` in full for
`GrandpaNightGameMode.cpp/.h`, `GNCharacter.cpp/.h`, `GNThreat.cpp/.h`, `GNGameTypes.h`,
`GNVoiceSubsystem.cpp/.h`, `GNCutsceneEndpoint.cpp/.h`, `GNCutsceneReceiver.cpp/.h`,
`GNGameUserSettings.cpp/.h`, `GNMenuSystem.h`, `GNMenuWidget.cpp`, `GNShotDirector.cpp`,
`GNAudioDirector.cpp/.h`, `GNAudioPlayMap.h`, `Config\DefaultInput.ini`, and the on-disk
asset rows the GDD quotes by name and size.

**No editor, no build, no writes outside this file.** Every `TRUE` below cites a
`file:line` from this session's own read. Every count that could have been zero carries
a positive control.

**Verdict: 16 stale claims**, 1 of which is load-bearing enough to be actively dangerous
(§2.5's night length, which every downstream timing note inherits). The GDD's own
2026-10-01 correction block is *itself* now stale on point 3.

---

## 1. Claim-by-claim table

Legend: ✅ agrees · ❌ contradicted by code · ⚠ partially true / misleading as written ·
🔵 design-only, no code counterpart (not counted as stale)

### §2 Gameplay loop

| GDD claim | Code agrees? | Evidence |
|---|---|---|
| `:87` loop runs "до 6:00" — the night ends at 6:00 game hours | ✅ | `GrandpaNightGameMode.cpp:961` `if (CurrentGameHour >= 6.0f)` → `ResolveWin(FName(TEXT("dawn_timer")))` at `:971` |
| `:93`, `:97` **Phase 1 is won by reaching the entrance door, at any time** | ❌ | No entrance/door win exists. The only legal win source is the dawn timer (`GrandpaNightGameMode.h:449-455`: `ResolveWin` is **not** `BlueprintCallable`, "a win must not be declarable from a Blueprint"). No `bClockAwardsWin`, no `AwardNightSurvived()`. Confirmed by the PIE result set: park and factory **Win**, tower and home **Lose** — none of the four ends on a door |
| `:93` **"фаза 2 — реальные 8 минут до 6:00"** | ❌ | **6 minutes, not 8.** `RealSecondsPerGameHour = 60.0f` (`GrandpaNightGameMode.h:328`, and its own comment says "6-minute nights, FNAF pace") × 6 h = 360 s. Measured: park Win `360.162 s`, factory Win `360.113 s` |
| `:89` listen mode is held **Ctrl** | ✅ | `GNCharacter.cpp:200` `IMC->MapKey(ListenAction, EKeys::LeftControl)`; binds `:636`/`:637` |
| `:89` listen "экран затемняется по краям" (screen darkens at the edges) | ⚠ | The only implemented listen effect is a FOV blend 90 → 74 (`GNCharacter.h:772` `ListenFOV = 74.0f`, `:986` `BaseCameraFOV = 90.0f`; `ListenBlend` at `:974`). No vignette widget or post-process overlay exists. The vignette is named only in comments (`GNCharacter.cpp:567` "a 0.18 s vignette", `GNCharacter.h:909` "the vignette widget must animate only its own elements") — **a comment is not an implementation** |
| `:89` WASD + crouch **C** | ✅ | `GNCharacter.cpp:189-195` (W/S/A/D + arrows → `GNIA_Move`), `:201` `IMC->MapKey(CrouchAction, EKeys::C)` |
| `:90` every step creates a noise event | ✅ | `GNCharacter.cpp:1620` `UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this)`. Only two such call sites in the module (`:1620`, `:1625`) |
| `:90` **walk is heard at 40 m** | ✅ | `GNThreat.h:98` `float HearingRange = 4000.0f` (= 40 m) |
| `:90` **sprint is heard at 120 m** | ❌ | **There is no 120 m and no distance scaling at all.** One `HearingRange` for every noise. Sprint is louder, not farther: `GNCharacter.h:1054` `FootstepNoiseLoudness = 0.55` × `:723` `SprintNoiseLoudnessMultiplier = 3.0` = **1.65 loudness**, and `GNThreat.h:67` `ChargeHearingThreshold = 0.75f` is compared against loudness at `GNThreat.cpp:1294` — never against distance. `GNThreat.h:88-89` states the same: "GDD.md:40 states 40 m walk and 120 m sprint" is recorded as the doc's claim, not the code's |
| `:90` "ливень маскирует шаги (**порог слышимости падает**)" — rain lowers the hearing threshold | ❌ | Both thresholds are read-only constants with initializers, `GNThreat.h:51` `StalkHearingThreshold = 0.3f` and `:67` `ChargeHearingThreshold = 0.75f`, read only at `GNThreat.cpp:1294`, `:1295`, `:1688`. **No writer anywhere in non-test code.** The puddle is an audio transform only — gain and pitch over the WetConcrete set (`GNAudioDirector.cpp:1026-1035`, `PlayPuddleSplash` at `:1091`) — and reaches no perception term |
| `:91` flashlight is **F** | ✅ | `GNCharacter.cpp:199` `IMC->MapKey(FlashlightAction, EKeys::F)` |
| `:91` beam **< 9 m** in the face = instant lunge | ✅ | `GNThreat.h:106` `FlashlightLethalRange = 900.0f`; `GNThreat.cpp:1617-1625` → `SetState(EGNThreatState::Attack)`. Reinforced vertically by `:123` `FlashlightVerticalLethalRange = 900.0f` at `:1618` |
| `:91` the torch flickers as it drains | ✅ | `GNCharacter.h:655` `BatteryFlickerHz = 7.0f`, `:659` `BatteryFlickerHzCritical = 12.0f`, `:638` `BatteryLowFraction = 0.20f`, `:643` `BatteryCriticalFraction = 0.05f` |
| `:91` **"батарейки собираются по уровню"** — batteries are collected per level | ⚠ | The API ships and is `BlueprintCallable` — `GNCharacter.h:239-240` `AddFlashlightCharge(float Seconds)`, `GNCharacter.cpp:1312` — but **the only callers are 5 in `GNFearToolsTests.cpp`** (`:1183`, `:1187`, `:1194`, `:1199`, `:1272`). No pickup actor is placed in any of the four levels. What actually ships instead, and what the GDD never mentions: the battery **recovers on its own**, `GNCharacter.h:632` `FlashlightBatteryRecovery = 240.0f` |
| `:92` **cover on E** (bust / wardrobe / under a table) | ❌ | **No cover system and no E binding.** The complete action set is 8: `GNCharacter.cpp:181-187` (Move, Look, Flashlight, Listen, Crouch, Sprint, Jump) + `:214` (Menu), mapped at `:189-215` to WASD/arrows, mouse, F, Ctrl, C, Shift, Space, Escape. Nothing else. A whole-project grep for `Cover` outside tests returns only the English word "covers" in a comment |
| `:92` **hold breath on Space**, with an air gauge | ❌ | **Space is jump** — `GNCharacter.cpp:208` `IMC->MapKey(JumpAction, EKeys::SpaceBar)`, and `:205-207` names the reason ("GDD.md:167 «прыгает по настилам»"). There is no breath-hold and no air gauge: `Stamina` (`GNCharacter.h:1036`) is a **sprint** pool drained by sprinting (`:361`) *and* by listening (`:403`, `ListenStaminaDrainRate = 0.35f` at `:766`). Nothing is called breath, air or hold-breath anywhere outside `EGNBeatCue::HoldBreath`, which is an unused audio-cue name (`GNAudioPlayMap.h:83`) |
| `:95` death is a jumpscare, then black | ✅ | `EGNTerminalState::Jumpscare` (`GrandpaNightGameMode.h:71`), `JumpscareDuration = 0.8f` (`:389`), `DeathFadeToBlackSeconds = 1.2f` (`:396`), stinger `JumpscareStingerClip` set in the constructor (`GrandpaNightGameMode.cpp:73`) and played at `:2023` |
| `:97` "Победа игры: 6:00 в сушильном цехе" — the win is at 6:00 in the drying shop | ⚠ | The win is **clock-only and location-free**, so the clause is unimplemented. The code calls the contradiction out itself: `GrandpaNightGameMode.cpp:2123-2127` — "GDD.md:35 and :53 put the win in the drying shop while GDD.md:163 puts the finale at the entrance… If the entrance wins the argument, this is the row to change — not the code around it." The GDD still contains **both** halves |

### §3 Character

| GDD claim | Code agrees? | Evidence |
|---|---|---|
| `:110`, `:111` "тс-с-с" is the single line, before the lunge | ✅ | `grandpa_01` is the procedural hush (`GNVoiceSubsystem.h:6-8`); fired as the chase-start voice — `GrandpaNightGameMode.cpp:2087-2090` ("the antagonist's ONLY line and places it immediately before the lunge… a chase is the design's lunge") |
| `:113-114` Grandma speaks by telephone only | ✅ | 4 `grandma_0N` lines exist in the manifest; `GNThreat.cpp:957-959` explicitly excludes manifest ordinals 19-22 ("which are inner monologue and would break the illusion if spoken from across the park") |
| `:111` height 190 cm → 189 cm | 🔵 | Asset/rig fact, no C++ counterpart. Not checkable from source |
| `:106` Ignat is 11 | 🔵 | Narrative. Not checkable from source |

### §4 Render stack

| GDD claim | Code agrees? | Evidence |
|---|---|---|
| `:126-130` five quality tiers: Low / Medium / High / Ultra / Reference | ✅ | `EGN_QualityTier` has exactly those five, `GNGameUserSettings.h:186-196` |
| `:149` `GNGameUserSettings` defaults to `AAMode=DLSSQuality` | ✅ | `GNGameUserSettings.cpp:732` `constexpr EGN_AAMode GNRepresentativeDLSSRow = EGN_AAMode::DLSSQuality;` |
| `:126-130`, `:139-146` per-technology CVars and log lines | 🔵 | Log/render claims; outside the C++ audit. Left `UNVERIFIED` here rather than re-derived |

### §5 Audio

| GDD claim | Code agrees? | Evidence |
|---|---|---|
| `:170` **49 synthesised SFX** | ✅ | `GNAudioDirector.cpp:252-291` `GClipTable` — 6 beds + 18 footsteps + 11 props + 4 stingers + 8 Endo + 2 thunder = **49**; positive control: `Audio\Generated\*.wav` = 49 files, `Content\Audio\SFX\*.uasset` = 49 |
| `:170` **12 music beds** | ✅ | Positive control: `Audio\Music\*.wav` = 12 (`MUS_Ambient_Park`, `MUS_Ambient_Factory`, `MUS_Chase_1`, `MUS_Chase_2`, `MUS_Menu_Title`, `CS_INTRO_Arrival`, `CS_MIDPOINT_Discovery`, `CS_FINALE_Escape_Dawn`, `STG_Jumpscare`, `STG_Death`, `STG_Lose`, `STG_Win_Dawn`), and `Content\Audio\Music\*.uasset` = 12 |
| `:170`, `:172`, `:173`, header `:9`, `:47` — **44 voice lines** | ❌ | **The real number is 22 lines.** `EGNVoiceLineId` (`GNVoiceSubsystem.h:57-63`) declares `None = 0` + `Ignat01..Ignat10` (10) + `Grandpa01..Grandpa08` (8) + `Grandma01..Grandma04` (4) = **22 playable ids**. `GNVoiceSubsystem.h:204` says it outright: "All 22 lines from subtitles.json." `Audio\Voice\subtitles.json` parses to a **22-element array**. 44 is the **WAV-file** count — 22 lines × RU/EN — and `Audio\Voice\*.wav` does measure 44. See §4 below |
| `:176` **"Отсутствуют полностью: ветер"** — wind is absent entirely | ❌ | Two wind beds ship, are registered as looping, and play: `GNAudioDirector.cpp:258-259` `Wind_Bed_Low`, `Wind_Bed_Gusty` (both `bLooped = true`). Both files exist on disk |
| `:176` "слой шёпота" (whisper layer) absent | ⚠ | `Stinger_Whisper` exists and is registered (`GNAudioDirector.cpp:281`) and is a `PlaySting`-reachable row. What is genuinely absent is a *continuous* whisper bed. The claim as written ("слой" = layer) reads as the latter, which is true; the list's own framing makes it ambiguous |
| `:176` "✅ stingers есть (4 из 49 SFX)" | ✅ | `GNAudioDirector.cpp:279-283` — `Stinger_Approach`, `Stinger_Whisper`, `Stinger_Jumpscare`, `Stinger_Death`. Exactly 4 |
| `:8`, `:41-46`, `:155` 7.1.4 impossible / binaural HRTF | ✅ (consistent) | Not re-derived — the GDD and `AGENTS.md` §2.5 agree on the verdict; nothing in the GDD contradicts it |

### §7 Roadmap

| GDD claim | Code agrees? | Evidence |
|---|---|---|
| `:186` park `.umap` is 666 675 B | ✅ | `Content\GrandpaNight\Maps\L_ParkNight.umap` = **666675** bytes, 01.10.2026 08:15 |
| `:187` factory `.umap` is 445 803 B | ✅ | `L_FactoryNight.umap` = **445803** bytes, 01.10.2026 05:32 |
| `:186` **"⛔ деревьев в парке нет ни одного"** — not one tree in the park | ❌ | **Refuted with a positive control.** `_staging\park_census.json`: `actor_count = 314`, `vegetation_count = 153`, and the enumerated `vegetation` array contains 67 tree actors — `SM_ParkTree_Decid`, `SM_ParkTree_Broad`, `SM_ParkTree_Broad2`, `SM_ParkFir`, `SM_ParkSpruce_Trunk`/`_Canopy`, `SM_ParkPine_Trunk`/`_Canopy`, `PH_dead_tree_trunk` — plus shrubs, ferns, grass, weeds. The same census also reports `anything_named_birch` empty, so the *birch* sub-claim is right and the *trees* sub-claim is wrong |
| `:186` park shipped with no `PlayerStart`; fixed with `PlayerStart_1` (−2500, 4400, 124) | ✅ | The defect and the fix are real (PIE now logs `player=(-2500,4400,100)`; the 100 is the capsule-centre read of the 124 floor placement). No code counterpart — level-side |
| `:188` "61 клип импортирован и играет" | ✅ | 49 + 12 = 61, both legs independently counted above |
| `:188` **"матрица шагов 18 из 75"** — step matrix is 18 of 75 | ❌ | The matrix is **18/18 and fully wired**. `GNAudioDirector.cpp:262` states it: "18 footsteps: 3 surfaces × 6 variants"; the 18 rows are registered at `:263-271`; `BuildFootstepTable()` (`:841`, `FootstepVariants.SetNum(3)` at `:846`) resolves every surface, and `SurfaceToPrefix` (`:340-346`) maps all three. **No "75" exists anywhere in the code** — the file is 61 clips total. As written the phrase reads as a 24 % completion gap; the shipped state is 100 % of the authored set |
| `:189` **"страница настроек — одна строка без кнопки «Назад»"** | ❌ | Fixed. `GNMenuWidget.cpp:1517-1518` constructs a `UScrollBox`, `:1532` `Scroll->SetScrollBarVisibility(ESlateVisibility::Visible)`, `:1791` `AddRow(EGNMenuAction::Back, EGNMenuRowBand::Secondary)`, and `GNMenuSystem.cpp:470` `BackFromSettings()`. The page is 13 `EGNSettingKind` rows (`GNMenuSystem.h:194-222`), not one |
| `:189` pause menu on **Esc** | ✅ | `GNCharacter.cpp:215` `IMC->MapKey(MenuAction, EKeys::Escape)`, bind `:645` → `HandleMenuToggle`; `AGNMenuPlayerController` set as `PlayerControllerClass` at `GrandpaNightGameMode.cpp:68` so it ticks while paused |
| `:189` night clock / breath bar / flashlight battery HUD **not built** | ✅ | **No `AHUD` and no gameplay `UUserWidget` anywhere in the module** — the only `UUserWidget` subclasses are `UGNLoadingScreen`, `UGNMenuRowWidget`, `UGNMenuWidget`, `UGNNitCalibrationWidget`, `UGNSubtitleWidget`. `OnStaminaChanged` / `OnBatteryChanged` / `OnPeekingChanged` / `OnListeningChanged` are declared and invoked but have **no bound consumer** |
| `:190` "PIE отработал полную шестичасовую ночь дважды" | ✅ (understated) | Four now: park Win 360.162 s, factory Win 360.113 s, tower Lose `Caught` 147.125 s, home Lose `Caught` 9.843 s |
| `:189` main menu, pause menu, HDR calibration screen built and rendered | ✅ | `GNMenuSystem.cpp`, `GNMenuWidget.cpp`, `GNNitCalibrationWidget.inl` all present; renders committed at `Research\evidence\gn_menu_main.png` etc. |

### §11 Cutscenes

| GDD claim | Code agrees? | Evidence |
|---|---|---|
| `:212-214` three assets, 17 699 / 17 842 / 17 815 B | ✅ | `Content\GrandpaNight\Cutscenes\CS_01_Gate.uasset` = 17699, `CS_02_Factory.uasset` = 17842, `CS_03_Dawn.uasset` = 17815 — exact |
| `:219-221` `CS_INTRO_Arrival` / `CS_MIDPOINT_Discovery` / `CS_FINALE_Escape_Dawn` are **music**, not Sequencers | ✅ | Positive control: all three are `.wav` in `Audio\Music\` and appear in `GNAudioPlayMap.cpp:296` as a music cue with `EGNVoiceLineId::None` |
| `:215-217` **"есть противоречие: `bindings=1` vs `binding_count 0`. Оба чтения записаны, ни одно не отозвано; нужно одно открытие в редакторе"** | ❌ | **Stale.** Resolved: the loaded track list is `tracks=1 cut_tracks=0 event_tracks=1`, and the `MovieSceneCameraCutTrack` / `CameraCutSection` strings are a package **NAME-TABLE** artefact (a package keeps every name ever referenced), not a live track. Recorded in `AGENTS.md` §4 and `known-false-claims.md` §44. The GDD is still asking for the measurement that has since been made |
| `:210` cutscenes are Sequencer-driven | ✅ | `GNCutsceneEndpoint.cpp:148-165` `CutsceneForLevel` — park→`CS_01_Gate`, factory→`CS_02_Factory`, home→`CS_03_Dawn`, and `L_TowerNight` deliberately returns `NAME_None` (`:165`). Mirrored payloads dispatched by `GNCutsceneReceiver.cpp:320` (`ActionPlayVoiceLine` / `PlaySting` / `SetGameplayFlag`) |
| Header block `:36-40` — "§11 «катсцены» и §12 «погоня» — инертны, измерено… три сиквенса лежат на диске, но воспроизводить их некому" | ❌ | **The correction block is itself now stale.** `SpawnCutsceneEndpoint()` is called from `BeginPlay` at `GrandpaNightGameMode.cpp:258`, after `PresentMainMenu()`; the endpoint defers its cue to the first tick the front end is closed (`GNCutsceneEndpoint.cpp:316-319`). PIE on `L_ParkNight` logs `cutscene endpoint FINISHED mirrored_events=6`. "Смена камеры — не катсцена. Для §12 не существует **ничего**" — the camera-cut half is still true |
| `:225-227` durations ~60 s / ~45 s / ~90 s | 🔵 | Author's shot-list brief. No code counterpart |
| `:226` "Дед МЕДЛЕННО поворачивает голову В КАМЕРУ (лицо antag крупно)" | ⚠ | The **content** is missing, not the system — see the camera-cut row in §3 below |

### §12 Chases

| GDD claim | Code agrees? | Evidence |
|---|---|---|
| `:231` **CHASE_1 is 20 s** | ✅ | `GrandpaNightGameMode.cpp:136` `Yard.DurationSeconds = 20.0f` |
| `:231` CHASE_1 = Phase 1→2, yard to the factory gates, Grandpa in Charge, stamina sprint, heartbeat music | ✅ | `:135` `TriggerGameHour = 1.0f`; `:137` `ExpectedThreatState = EGNThreatState::Charge`; `PlayChaseMusicBeat` → `EGNBeatCue::ChaseOneStart` (`:2072-2074`); `EGNBeatCue::ChaseOneStart` is documented "heartbeat music" (`GNAudioPlayMap.h:115`) |
| `:231` "Shift только в chase" — sprint is possible only during a chase | ✅ | Enforced, not merely intended. `bChaseGateOpen` (`GNCharacter.h:999`) has exactly one writer pair — `SetChaseGateOpen` (`GrandpaNightGameMode.cpp:1503`, `:1553`), declared non-`UFUNCTION` at `GNCharacter.h:432-449` so a Blueprint cannot open one |
| `:232` **CHASE_2 is the vertical tower climb** | ✅ | `GrandpaNightGameMode.cpp:145-147` — `Tower` row, `TriggerGameHour = 3.0f`, `DurationSeconds = 26.0f`, `:148` `ExpectedThreatState = Stalk` |
| `:232` **"падение = смерть"** — falling is death | ✅ | `GNCharacter.h:1067` `FallDeathHeight = 150.0f`; `Landed` → `TriggerDeath` above it. Live in CHASE_2 (`GrandpaNightGameMode.cpp:129-131`) |
| `:232` "Игнат прыгает по настилам" — Ignat jumps across the decking | ✅ | The jump action exists for exactly this: `GNCharacter.cpp:205-208` maps `SpaceBar` and names `GDD.md:167 «прыгает по настилам»` |
| `:233` "Провал погони если Дед потерял (дистанция + время)" | ✅ | `:142-143` `Yard.LoseDistanceCm = 4500.0f`, `LoseGraceSeconds = 3.0f`; `:226-227` `Tower.LoseDistanceCm = 3000.0f`, `LoseGraceSeconds = 2.0f` |
| `:233` **"Стамина связана с дыханием (breath-hold система)"** | ❌ | **There is no breath-hold system.** `GNCharacter.h:712` `SprintStaminaPool = 6.0f` / `:718` `SprintStaminaRecovery = 12.0f`; it is drained by sprint (`:361`) and by listening (`:403`), and recovered when neither (`:407-411`). Nothing links it to breathing, and no breath mechanic exists to link it to. The one design element that would make the sentence true — `:92`'s hold-breath — does not exist either |

### Header correction block, `:24-58`

| Claim | Code agrees? | Evidence |
|---|---|---|
| `:24-29` win is on the clock, not the door | ✅ | Correct, and independently re-derived above |
| `:30-35` both escalations are loudness-gated | ✅ | `GNThreat.cpp:1293-1308`; `:1294` Charge, `:1295` Stalk; only two `ReportNoiseEvent` sites in the module (`GNCharacter.cpp:1620`, `:1625`) |
| `:36-40` cutscenes inert | ❌ | **Stale** — see §11 above |
| `:41-46` 7.1.4 impossible, `AudioMaxChannels` is a voice limit | ✅ | Consistent with `AGENTS.md` §4 |
| `:47-49` voice is Apache-2.0, 43 VoxCPM2 + 1 procedural, 44 files | ⚠ | The model and the licence are outside this audit. The "44" is the **file** count; the line count is 22 |
| `:50-53` the generator still hardcodes CPML at 6 line numbers | 🔵 | File not read in this pass; out of scope. Left `UNVERIFIED` |
| `:54-58` crouch 0.2475 / walk 0.55 / sprint 1.65; sprint reachable 20 s of 360 | ✅ | `GNCharacter.h:1054` 0.55 × `:1058` `CrouchedNoiseMultiplier = 0.45` = **0.2475**; × `:723` `SprintNoiseLoudnessMultiplier = 3.0` = **1.65**. The "20 с из 360" figure is now **46 s** — `CHASE_1` 20 s (`GrandpaNightGameMode.cpp:136`) + `CHASE_2` 26 s (`:147`) |

---

## 2. In the GDD but not in code

1. **Cover system, `E` key** (`:92`) — no action, no binding, no implementation.
2. **Hold-breath, `Space`, air gauge** (`:92`) — Space is jump; no breath state exists.
3. **Stamina tied to breathing** (`:233`) — stamina is a sprint/listen pool.
4. **120 m sprint hearing** (`:90`) — one 40 m range, loudness-gated only.
5. **Rain lowering the hearing threshold** (`:90`) — both thresholds are constants with no writer.
6. **Battery pickups placed in levels** (`:91`) — the API exists, no pickup is authored anywhere.
7. **Phase 1's "win by reaching the entrance"** (`:93`, `:97`) — no entrance win condition.
8. **"8 minutes to 6:00"** (`:93`) — the night is 6 minutes.
9. **Win located "in the drying shop"** (`:97`) — the win has no location, and `§10:208` puts the finale at the entrance.
10. **Edge-darkening vignette in listen mode** (`:89`) — only a FOV blend exists.
11. **Wind absent from the audio plan** (`:176`) — two wind beds ship and loop.
12. **"Step matrix 18 of 75"** (`:188`) — all 18 wired; no 75 exists.
13. **"No trees in the park"** (`:186`) — 67 tree actors.
14. **"Settings page is one row with no Back"** (`:189`) — fixed: scroll box, Back row, 13 setting kinds.
15. **The unresolved cutscene `bindings=1` / `binding_count 0` contradiction** (`:215-217`) — resolved.
16. **"Cutscenes are inert; nothing plays them"** (header `:36-40`) — the endpoint spawns from `BeginPlay` and plays.

---

## 3. In code but not in the GDD

1. **The peek / lean verb.** `SetPeeking(bool)` is `BlueprintCallable` (`GNCharacter.h:511-512`) and fully implemented: 2.5 s cap (`PeekMaxDuration`, `:791`), 40 cm lateral camera offset (`PeekLeanDistance`, `:808`), 0.15 s out / 0.25 s back (`:814`, `:817`), battery cost (`GNCharacter.cpp:1365`), self-terminating on movement (`:757-759`), and on light-off (`:811-815`). Its sharpest property: the offset is **camera-only**, so Grandpa's beam test — which reads `GetActorLocation()` / `GetActorForwardVector()` — cannot see it (`GNCharacter.h:797-806`). **The GDD never mentions peeking at all.** It has no key bound; it is Blueprint-callable only.
2. **Battery auto-recovery.** `FlashlightBatteryRecovery = 240.0f` (`GNCharacter.h:632`) with a 20 % re-arm latch (`:649`, `GNCharacter.cpp:1389`) and three audible bands (`:1462`). This is the *actual* battery economy and the GDD describes a different one (pickups).
3. **Jump as a movement verb**, `SpaceBar` (`GNCharacter.cpp:208`). The GDD only mentions jumping in passing inside §12.
4. **Escape as a pause-menu key**, `EKeys::Escape` → `GNIA_Menu` (`:215`) plus `AGNMenuPlayerController` (set at `GrandpaNightGameMode.cpp:68`) so the game is pausable at all.
5. **A 13-row settings system**, `EGNSettingKind` (`GNMenuSystem.h:194-222`): Display Mode, Resolution, Resolution Scale, VSync, Frame Rate Limit, Quality Tier, Hardware RT, GI, Reflections, Shadows, Anti-Aliasing/Upscaling, DLSS Ray Reconstruction, DLSS Frame Generation, HDR Output. The GDD's §4 lists the *tiers*; the *menu* is undocumented.
6. **A 4-step HDR nit calibration wizard** (`GNNitCalibrationWidget.inl`, `:378-390` enum `Idle / PaperWhite / MeasuredPeak / Trim / Done`) — mentioned once in a roadmap line, never described.
7. **A loading screen** (`GNLoadingScreen.h/.cpp`, ~99 KB) — absent from the GDD.
8. **Sustained subtitles** (`GNSubtitleWidget`, bilingual RU/EN switched mid-line) — the GDD says "TTS озвучка RU/EN + субтитры" only inside a cutscene brief.
9. **Two adversarial terminal states beyond the GDD's "death"**: `EGNTerminalState` is `Jumpscare / Death / Win / Lose` (`GrandpaNightGameMode.h:70-77`), with `Death` and `Lose` deliberately distinct and `Win`/`Lose` mutually exclusive. The GDD's `:95` describes one presentation.
10. **A chase-gate single-writer contract** (`GrandpaNightGameMode.h:230-235`, `GNCharacter.h:432-449`) — an architectural rule the GDD neither states nor needs.
11. **`EGNProximity`** Far/Near/Close (`GNGameTypes.h:37-42`) with `CloseProximityDistance = 1200.0f` (`GrandpaNightGameMode.h:534`) — a mixing-tier system the GDD does not describe.
12. **The beat-cue table itself**, `EGNBeatCue` (`GNAudioPlayMap.h:64-123`), which encodes ~30 of the GDD's beats as named rows including three the GDD never mentions as beats: `CarouselTurnsByItself`, `IgnatRainHidesSteps`, `TowerAmbience`/`GrandpaClimbing`.
13. **A spatial downmix subsystem** (`GNSpatialDownmix.h/.cpp`) — a 7.1 downmix path the GDD's §5 discusses only as a target.
14. **`L_TowerNight` deliberately has no cutscene** (`GNCutsceneEndpoint.cpp:165`) — an authored decision, absent from §11.

---

## 4. The real voice-line count, and where it comes from

**22 lines. 44 is the number of WAV files.**

Three independent instruments agree on 22, and each is positive rather than inferred:

1. **The enum.** `EGNVoiceLineId` (`GNVoiceSubsystem.h:57-63`) declares `None = 0`, `Ignat01`–`Ignat10`, `Grandpa01`–`Grandpa08`, `Grandma01`–`Grandma04` → **22 playable ids**. The header's own prose agrees at `:204`: "All 22 lines from subtitles.json."
2. **The manifest.** `Audio\Voice\subtitles.json` parses to a **22-element JSON array**; first row `ignat_01_ru.wav` / `ignat_01_en.wav`, last row `grandma_04_ru.wav` / `grandma_04_en.wav`.
3. **The runtime counter.** `GNNumVoiceLineIds()` (`GNVoiceSubsystem.cpp:208-229`) walks the reflected enum and counts ids that `VoiceIdToKey` resolves — derived, not hardcoded, precisely so a hardcoded 22 could not rot. Its comment at `:211-212` names the bug it replaced: "The console trigger used to hardcode '1..22', so adding a 23rd line … would have left it unreachable with no error anywhere."

**Where the 44 comes from, and why it keeps coming back.** Each line ships two files, RU and EN:

```
22 lines x 2 languages = 44 WAVs
```

`Audio\Voice\*.wav` (excluding `silero_backup\` and `_archive\`) measures **44 files**. So the number is not a fabrication — it is a **file count read as a line count**, and it is stated in the GDD as a line count in five places (`:9`, `:47`, `:170`, `:172`, `:173`), and in the code header at `GNVoiceSubsystem.h:2` where it is *correct* ("Streams the 44 shipped voice WAVs"). That header line is the tell: same number, right meaning. The GDD copied the number and lost the noun.

The 44-file figure **is** legitimate for two other claims, which should keep it and stop calling it lines:
- **"43 VoxCPM2 + 1 procedural"** (`:47`) — a provenance breakdown of 44 **files**, correct as written.
- **"Реестр из 51 исходника"** (`:172`) — a source-file registry, a different population again.

**Consequence for Objective #11.** Any statement of the form "the game has 44 voice lines" is wrong by 2×. The correct phrasing is *22 lines, 44 WAVs, RU/EN*.

---

## 5. Method notes and traps hit

- **Counted occurrences, not lines.** The audio registry was first measured at 42 rows by line-matching; re-counted by regex occurrence over the whole file it is **62** unique ids. Line-counting under-reports packed table rows (`GNAudioDirector.cpp:263-271` puts two ids per line).
- **Positive control on every count that could be zero.** Voice: 22 enum ids + 22 manifest rows + 44 WAVs. Audio: 49 `Audio\Generated` + 49 `Content\Audio\SFX` uassets; 12 `Audio\Music` + 12 uassets. Trees: 153 vegetation actors enumerated by name. Levels: 4 `.umap` with byte sizes. So "wind is absent" and "no cover" are **refutations**, not failed greps — the same sweeps that returned 0 for those returned 153, 49, 12 and 22 for the controls.
- **No byte scan of any `.uasset`.** Cutscene and level sizes came from the filesystem; the camera-cut question was resolved from `AGENTS.md`/`known-false-claims.md`, and is marked as such rather than re-derived.
- **Comments treated as non-evidence.** The vignette (`GNCharacter.cpp:567`) and the "51-file batch" (`GrandpaNightGameMode.h:398`) both exist only as prose; neither is reported as a shipped feature.
- **`Config\DefaultInput.ini` has zero `GNIA_*` mappings** — the keys are authored in C++ at `GNCharacter.cpp:189-215` as a runtime `UInputMappingContext` (`GNRuntimeIMC`, `:172`) added via `AddMappingContext` at `:243`. Reading the ini for the controls table returns nothing, which would have been reported as "no controls bound" — a false negative of exactly the kind this project keeps hitting.
- **Only files I read are cited.** The audio generator script, the render/cvar log claims in §4, the `antag.png` face claim, and the 189 cm rig height are marked 🔵 or `UNVERIFIED` rather than guessed.
