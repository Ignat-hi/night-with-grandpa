# Horror mechanics

> Moved out of `AGENTS.md` 2026-09-28. Evidence preserved; nothing deleted.
> **Truth pass 2026-12-09** (lane docs-topic-horror): every `file:line` below was re-derived in
> this session, and every receipt named was read in this session. **Citations are quoted at
> committed HEAD `820b5bf`**, because `GrandpaNightGameMode.*` and `GNThreat.*` were under
> concurrent working-tree edit while this pass ran — the values are identical, the worktree lines
> differ (`GrandpaNightGameMode.h` +1; `.cpp` body +149…+154 depending on the hunk, e.g.
> `StartChaseBeat` HEAD `:2648` vs worktree `:2802`; `GNThreat.h` +6). `docs/ROADMAP.md` is the
> status of record.
> Related: [`ai-and-npc.md`](ai-and-npc.md) · [`audio-and-music.md`](audio-and-music.md) ·
> [`levels-and-art.md`](levels-and-art.md)

## 1. The core loop — and how long a night is

**LISTEN → ASSESS → MOVE / FREEZE → DEFEND → REPEAT, until 06:00.**

Original first-person survival horror, sit-and-survive evolving to roam-and-survive. Inspired by
FNAF 4's night-survival loop **only** — the lore is entirely original and nothing from FNAF is
used. `GDD.md` is the design authority; the loop is `GDD.md:87`, phases `:76-79`, cutscenes
`:225-227`, chases `:229-233`.

**A night is 480 s of wall time, not 360.** `AGrandpaNightGameMode::RealSecondsPerGameHour` is
**80.0f** — `Source/GrandpaNight/GrandpaNightGameMode.h:516` (at HEAD, re-read this session) — so
six game hours are `6 × 80 = 480 s`, which is `GDD.md:93`'s «реальные 8 минут». The verb driver
derives its own length from the same value (`GNVerbDriver.h:1067`
`NightDurationSeconds = 480.0f`; `GNVerbDriver.cpp:1691-1694`), and the suite pins the rate and
the 480 s total (`GrandpaNight.Home.Clock.PacingBudgetAfterChaseTwo`, green in the merged
2026-12-09 run). Owner ruling #3 (**EIGHT**) and the implementation receipt:
`_staging/roadmap/w17_gameplay_receipt.md` §Job A.

> ⛔ **The 360 s figures in this file and in older receipts are history.** The last full PIE
> acceptance night ran **360.010 s** because it predates the retune
> (`_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:4607`
> `night survived … elapsed_s=360.010`). At the new length a **480.002 s** PIE night has since
> been observed during w18 E2, with `chase start … trigger=clock-1.00h elapsed=80.0s`
> (`_staging/roadmap/w18/w18_wave_receipt.md:67-69`, `:134`) — a **verb-driven** PIE night on the
> 480 s clock, not a real-input acceptance run. A real-input night at 480 s is still owed.

**Outcome contract.** A win is the dawn gate: `AGrandpaNightGameMode::ResolveWin`
(`GrandpaNightGameMode.cpp:2248`) is the single legal win entry, the dawn trigger string is
`dawn_timer` (`:2147`), and the Tick call is `:1899`. A loss is the jumpscare handoff, measured
in the packaged build: `night terminal state=Death trigger=jumpscare_handoff outcome=Caught
night_hours=1.508 elapsed_s=90.506` (`_staging/w93_lure_run.log:2117`). Both resolvers latch, so
neither can fire twice.

## 2. The four phases

| Phase | Where | Objective | Grandpa's tactic |
|---|---|---|---|
| 1 — "Чёрный пруд" | the park, night, rain | cross the park from the bus stop to grandma's block | walks his round; hiding in bushes, gazebo, toilet, carousel; light at distance repels him, light in the face (< 9 m) triggers an instant lunge = jumpscare |
| 2 — "Кожзавод №4" | the abandoned leather factory | reach 06:00 on the second floor of the drying shop | less movement, **more standing still and listening**, then lunges; hiding under tables, in cabinets, behind racks; the flashlight is nearly useless here because everything reflects in the puddles |
| 3 — "Утро" | dawn through the shop windows | survive to the end | he stops on the threshold, takes off his cap, and for a second is just an old man who used to check the carousel. He leaves into the rain. Ignat stays. Credits |
| 4 — "Дом" (finale) | the yard and the well | 06:00, hold the door | listens at the door, looks through the peephole — **and he can see the light** |

The narrative braid: Grandpa's work notes in the factory (1979–1991 job slips — *"checked the
carousels, all clear"*, *"flu, didn't go to the shop"*, *"fixed the grandson's carousel"*) — the
street repeats not anger but **habit**. The horror is not of an evil creature but of a place
that loved a man and did not notice he died. (GDD `:81`; the note layer itself landed in the w17
narrative lane.)

## 3. Player parameters — measured from source

| Parameter | Value | Where (re-read 2026-12-09) |
|---|---|---|
| Night clock | **480 s** (6 h × 80 s/h) | `GrandpaNightGameMode.h:516` `float RealSecondsPerGameHour = 80.0f;`; `GDD.md:93` |
| **Player capsule** | **r 34 / h 164** | `GNCharacter.cpp:55` `GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);` — the number the navmesh broke on; see [`ai-and-npc.md`](ai-and-npc.md) §2 |
| `FlashlightIntensity` | **26 000** | `GNCharacter.h:1025` `float FlashlightIntensity = 26000.0f;`, applied `GNCharacter.cpp:1708` `Flashlight->SetIntensity(bOn ? FlashlightIntensity : 0.0f);`. ⚠ **It used to be read NOWHERE**, so the torch never lit while the AI worked from it |
| `FlashlightRange` | **2 400** (= 24 m) | `GNCharacter.h:1029` `float FlashlightRange = 2400.0f;`, accessor `:357`. ⚠ The spot in the constructor sets `AttenuationRadius = 2800` (`GNCharacter.cpp:69`) — **two different numbers, do not conflate them** |
| `WalkSpeed` / `SprintSpeed` | **240** / **400** | `GNCharacter.h:1154`, `:1166` |
| `MaxWalkSpeedCrouched` | **110** | `GNCharacter.cpp:81` `GetCharacterMovement()->MaxWalkSpeedCrouched = 110.0f;` |
| `JumpZVelocity` | **480** | `GNCharacter.cpp:166`; with `AirControl = 0.30` (`:174`) the constructor's own arithmetic (`:137-158`) gives 235 cm per walking jump, 392 cm sprinting — lower bounds, `UNVERIFIED in PIE` per that block |
| `bCanWalkOffLedges` | **true** | `GNCharacter.cpp:178` — required so that "fall = death" (`FallDeathHeight = 150`, `GNCharacter.h:1690`, checked `GNCharacter.cpp:1199`) is reachable on foot |
| `CrouchedNoiseMultiplier` | **0.45** (2.22× quieter) | `GNCharacter.h:1681`, applied `GNCharacter.cpp:2434` |
| Footstep loudness ladder | walk **0.55**, sprint **1.65** (×3.0), crouch **0.2475** (×0.45) | `GNCharacter.h:1677` `FootstepNoiseLoudness = 0.55f;`, `:1184` `SprintNoiseLoudnessMultiplier = 3.0f;`, `:1681`; `ComputeGaitLoudness` `GNCharacter.cpp:2402` |
| Hearing | range **4 000 cm**, Stalk **0.30**, Charge **0.75** | `GNThreat.h:99` `float HearingRange = 4000.0f;`, `:50` `StalkHearingThreshold = 0.3f;`, `:66` `ChargeHearingThreshold = 0.75f;` (HEAD; the worktree `:105`/`:56`/`:72` are the same values six lines lower). The engine's test is linear — audible distance = `HearingRange × Loudness` (`GNThreat.h:82-96`, `AISense_Hearing.cpp:147`) |
| Sprint is not in the base loop | gate: `bChaseGateOpen` + `bSprintHeld` + not stamina-exhausted + not listening + not peeking + not hiding + not crouching | `GNCharacter.cpp:781-794` `const bool bWantsSprint = bChaseGateOpen && bSprintHeld && !bStaminaExhausted && !bListening && !bPeeking … && !bHiding && !IsCrouched();`; one writer of `MaxWalkSpeed` at `:800`, `bSprintActive = bWantsSprint && Stamina > 0.0f` at `:794` |
| Stamina (sprint) | pool **6 s**, recovery **12 s** | `GNCharacter.h:1173` `float SprintStaminaPool = 6.0f;`, `:1179` `float SprintStaminaRecovery = 12.0f;`. ⛔ The old `:189`/`:194` were **key-array lines, not stamina**. A chase beat overrides the profile: CHASE_1 6/12, CHASE_2 8/10 (`GrandpaNightGameMode.cpp:158-159`, `:169-170`) |
| Torch battery | capacity **480 s**, drain **1.0/s**, recovery **240 s** (2.0/s), low **0.20**, critical **0.05**, rearm **0.20**, flicker **7 / 12 Hz** | `GNCharacter.h:1069`, `:1077`, `:1093` (its comment: 480/240 makes the break-even duty cycle exactly 50 %), `:1099` `BatteryLowFraction = 0.20f;`, `:1104` `BatteryCriticalFraction = 0.05f;`, `:1110`, `:1116`, `:1120`. 480 units = exactly the 480 s night, zero headroom, owner-accepted (w17 gameplay receipt §Job A) |
| Hide / hold breath | drain **1.2 units/s**, minimum hold **0.6 s**, audible **300 cm**, forced exhale exactly **StalkHearingThreshold 0.30** | `GNCharacter.h:1305` `BreathStaminaDrainRate = 1.2f;`, `:1311` `MinBreathToHoldSeconds = 0.6f;`, `:1329` `HideBreathAudibleCm = 300.0f;`, `:1413` (forced exhale is exactly the stalk threshold). The breath loudness is **derived** — 300/4000 = 0.075 (`GNCharacter.h:299-300`) |
| Noise multipliers | crouch **0.45**, puddle **1.75**, rain masking **0.75** at night (**1.0** character default) | `GNCharacter.h:1681`, `:1346` `PuddleNoiseMultiplier = 1.75f;`, `:1355` (default), `GrandpaNightGameMode.h:234` `float RainMaskingFactor = 0.75f;`; composition `ComposeFootstepLoudness` `GNCharacter.h:345` |

**Noise radii: the GDD target and the shipped numbers are not the same, and that is worth
keeping apart.** `GDD.md:90` specifies 40 m for a walk and 120 m for a sprint. The shipped
hearing range is 4 000 cm with the gait ladder above, so the dry audible distances are
crouch **9.9 m**, walk **22 m**, sprint **66 m**; the night's rain masking (×0.75) shortens them
to **7.4 / 16.5 / 49.5 m**. This is arithmetic from the cited constants and the engine's linear
test, not a measurement. What *is* measured: the hearing sense is live with real input — one
sprint footstep (`chase noise gait=sprint loudness=1.6500`) put him into `Charge` on the same
tick in the w92 packaged run (ROADMAP §2 quoting `_staging/w92_runC.log:2055`/`:2059`).
Puddles are the rain's own mechanic: downpour masks footsteps (loudness ×0.75) but your own
puddle underfoot rings out (×1.75).

> ⛔ **GDD line citations drift, and this file has been burned by inheriting them.** The old note
> here said the noise radii lived at `GDD.md:46` and the hiding verb at `:48`. Re-read this
> session: the noise radii are **`GDD.md:90`**, hiding is **`:92`**, the 8-minute night is
> **`:93`**, the core loop **`:87`** — `GDD.md` gained a ~30-line header block since, and every
> earlier pointer is now wrong. Read the file before citing it.

## 4. Controls — 11 actions, 15 binds, 18 mappings

`AGNCharacter` creates its own mapping context and its actions **in the constructor**, not in
`BeginPlay` — `InitializeInputBootstrap()` is called at `GNCharacter.cpp:184`. The engine's call
order is `Constructor → PawnClientRestart → SetupPlayerInputComponent → BeginPlay`, so
**`BindAction` runs before `BeginPlay`**. The old code created actions in `BeginPlay`, so every
bind registered against `nullptr` and the pawn was immobile in PIE with a perfectly correct
Enhanced Input setup.

**Measured counts (this session, `Source/GrandpaNight/Character/GNCharacter.cpp`):**

- **11 actions**: ten gameplay `MakeAction` calls at `:236-247` (`GNIA_Move`, `GNIA_Look`,
  `GNIA_Flashlight`, `GNIA_Listen`, `GNIA_Peek`, `GNIA_Hide`, `GNIA_Interact`, `GNIA_Crouch`,
  `GNIA_Sprint`, `GNIA_Jump`) plus `MenuAction = MakeAction(TEXT("GNIA_Menu"), …)` at `:343`.
- **15 `BindAction` calls** at `:996-1023`.
- **18 key mappings**: eight move keys at `:288-295` (`MapMoveKey`), then `:308` (Mouse2D),
  `:309` (F), `:310` (Ctrl), `:318` (Q), `:323` (E), `:329` (R, from `GetInteractKey()`
  `:349-355`), `:330` (C), `:333` (Shift), `:337` (Space), `:344` (Esc).

| Key | Action | Action asset | `MapKey` | Handler | Event (`BindAction`) |
|---|---|---|---|---|---|
| **W A S D** + **arrows** | move (noise!) | `GNIA_Move` (Axis2D) | `:288-295` | `HandleMove` | `Triggered` (`:996`) |
| **Mouse** (2D) | look | `GNIA_Look` (Axis2D) | `:308` | `HandleLook` | `Triggered` (`:997`) |
| **F** | flashlight | `GNIA_Flashlight` (Boolean) | `:309` | `HandleFlashlight` | `Started` (`:998`) |
| **Ctrl** (hold) | listen: freeze, flashlight force-off | `GNIA_Listen` (Boolean) | `:310` | `HandleListenStart` / `End` | `Started` + `Completed` (`:999-1000`) |
| **C** | crouch (toggle) | `GNIA_Crouch` (Boolean) | `:330` | `HandleCrouch` → `Crouch()` / `UnCrouch()` | `Started` (`:1016`) |
| **Shift** (hold) | sprint — **chase only** | `GNIA_Sprint` (Boolean) | `:333` | `HandleSprintStart` / `End` → `SetSprintHeld` | `Started` + `Completed` (`:1017-1018`) |
| **Q** (hold) | peek | `GNIA_Peek` (Boolean) | `:318` | `HandlePeekStart` / `End` | `Started` + `Completed` (`:1006-1007`) |
| **E** | hide / leave cover (toggle) | `GNIA_Hide` (Boolean) | `:323` | `HandleHideToggle` → `SetHiding` | `Started` (`:1012`) |
| **R** | read a note (interact) | `GNIA_Interact` (Boolean) | `:329` | `HandleInteract` | `Started` (`:1015`) |
| **Space** | jump (release early = below apex); **inside a hide volume it holds breath instead** | `GNIA_Jump` (Boolean) | `:337` | `HandleJumpStart` / `End` → `Jump()` / `StopJumping()` | `Started` + `Completed` (`:1019-1020`) |
| **Esc** | pause / menu | `GNIA_Menu` (Boolean) | `:344` | `HandleMenuToggle` | `Started` (`:1023`) |

**The legend the player reads is generated from the same table that binds.** `ControlLegend()`
(`GNCharacter.cpp:357`) returns **11 rows**, one per action (`:406-427`), each carrying the
action name, the key cap, the RU/EN verb and the real `FKey` set.
`NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings` walks the mapping context the
constructor actually built and compares it to the legend **in both directions** (the comment at
`:360-365` says why: a second hand-written key list is how a help screen starts lying). The RU
label was caught by a frame once — `arrows`/`mouse` shipped in English on a Russian page — and
the row now carries `KeysRu` (`Research/w89_controls_legend_2026-11-04.md`). The settings page
prints this section; w18 E2's settings-bottom frame shows it with «Назад» on screen.

> ⚠ **`Space` is jump deliberately** — the comment at `:334-337` records that the set once had
> no jump key at all, survivable only because `JumpZVelocity` was 0. The DEFEND layer makes the
> same key hold breath while hidden (`GrandpaNight.Defend.Hide.SpaceHoldsBreathInsteadOfJumping`,
> green in the merged 2026-12-09 run).

> ⛔ **Count history, kept because it kept being quoted from memory.** The 2026-09-30 state was
> **8 actions / 11 binds** (`:181-187` + `:214`, binds `:633-645`). The 2026-12-07 worktree was
> **10 actions / 14 binds**. Measured now: **11 actions / 15 binds** — `GNIA_Interact` is the
> eleventh, added with the note layer. The code comment at `:1011` still reads "the fourteenth
> BindAction"; that comment predates Interact and is stale by one. **Count the calls; do not
> inherit the comment.**

⚠ **Zero `+ActionMappings` in `Config/DefaultInput.ini` does not matter.** Enhanced Input does
not require assets in `Content/`. That inference was the false cause behind "you can't walk in
PIE", and it is retracted in [`known-false-claims.md`](known-false-claims.md).

## 5. Difficulty

`Research/DIFFICULTY_MODEL.md` and `Research/CHASE_SPECS.md` are the design documents.

**The G-4 data layer landed in the w17 wave and is green.** `UGNDifficultyProfile`
(`GNDifficultyProfile.h`) defines four presets — Easy / Normal / Horror / Nightmare — as
`FGNDifficultyPreset` rows of **22 fields**, plus four `FGNDifficultyPhaseEscalation` rows (five
multipliers + a start state). **Normal reproduces the shipped value in every field**, and the
test `GrandpaNight.Difficulty.NormalIsTheShippedNight` is Success in the merged 2026-12-09 run
(`_staging/testrun_w18merged_nullrhi.log.copy:4540`). Receipt:
`_staging/roadmap/w17_diff_receipt.md` §1-§3 (all values re-measured there against the source
lines it lists).

Headline Normal values: stalk / charge hearing thresholds **0.30 / 0.75**; hearing range
**4 000 cm**; wander / stalk / charge speeds **170 / 260 / 520 cm/s**; attack distance
**220 cm**; stalk acceptance **440 cm**; wander radius **1 800 cm**; retreat distance
**2 400 cm**; flashlight lethal range **900 cm at every tier** (`GDD.md:91` «< 9 м»); beam dot
**0.925**; scare time **1.2 s**; wander-forget / stalk-give-up / commit-delay / silence-window /
charge-timeout **16 / 14 / 2 / 3 / 12 s**.

Phase rows (multipliers on speed / hearing / attack / scare time / wander radius, plus the
start state): Park **1.00 / 1.00 / 1.00 / 1.00 / 1.00, Wander** · Factory **1.10 / 0.85 / 1.00 /
0.60 / 0.55, Wander** · Tower **1.00 / 0.70 / 0.55 / 1.00 / 0.40, Wander** · Home **0.95 / 0.60 /
0.80 / 1.00 / 0.30, Retreat**.

⚠ **Status: data layer only.** The AI consumption, the difficulty-selection UI and the settings
persistence were the follow-up lane named in the receipt and are **not** part of the measured
data-layer receipt. (A consumption seam is visible in the current uncommitted working tree —
`AGNThreat::ApplyDifficultyProfile()` — but it is not in the 2026-12-09 suite receipt, so treat
it as `UNVERIFIED`.)

**Player-side stamina:** `Stamina (sprint)` = 6.0 s pool, 12.0 s recovery — sprinting only,
never walking, and never fatal. **A panicked sprint costs twice a clean one.** A chase beat may
swap the profile for its duration (CHASE_1 6/12, CHASE_2 8/10 — §3, §6.2), but the bar's meaning
does not change: it is one pool.

> ⚠ **One open conflict, flagged not silently dropped:** the Tower/Home spec
> (`LEVELS_TOWER_HOMEDAWN_SPEC.md:396`) asks for breath-hold recovery of **8.0 s**, but
> `GNCharacter.h:1179` `float SprintStaminaRecovery = 12.0f;` and `CHASE_SPECS.md:100` both say
> **12.0 s**. The 12.0 figure is preferred, for one reason: **there is one stamina bar, so there
> can be one recovery rate.** Two rates on one bar means the bar's meaning changes depending on
> which drain last emptied it, and the player cannot learn it. **Treat 8.0 s as superseded.**

> Every number in `CHASE_SPECS.md` is `[PROPOSED]` unless its comment says otherwise. `GDD.md`
> §12 names the sprint and its chase-only scope but gives no speeds, no pool size and no
> recovery rate. **The 40 m / 120 m noise pair is the one ladder the GDD pins down**
> (`GDD.md:90`), and the shipped values diverge from it (§3).

## 6. Cutscenes and chases

### 6.1 Three cutscenes exist — and their camera cuts are bound

Three Sequencer assets exist, re-measured on disk 2026-12-09:

| Asset | Size (2026-12-09) | Note |
|---|---:|---|
| `Content\GrandpaNight\Cutscenes\CS_01_Gate.uasset` | 18 050 B | bound camera cut, `cut_tracks=1 counted_cuts=1` |
| `Content\GrandpaNight\Cutscenes\CS_02_Factory.uasset` | 18 190 B | same |
| `Content\GrandpaNight\Cutscenes\CS_03_Dawn.uasset` | 18 166 B | same |

(All three mtime 2026-12-06 19:58. The 17 699 / 17 842 / 17 815 B figures were the 2026-09-30
reading — a `.uasset` size is a moving target; re-measure it.)

✅ **The old "`bindings=1` vs `binding_count 0`" contradiction is RESOLVED, not standing.** The
current suite proves the cuts are real and bound: `NightWithGrandpa.Cutscene.CameraCutsAreBound`
is **Success** in the merged 2026-12-09 run (`testrun_w18merged_nullrhi.log.copy:5224`), and the
test's own output reads, per asset, `scene=ok tracks=1 cut_tracks=1 (root-list only=0)
event_tracks=1 counted_cuts=1`, with `camera cuts across the three assets: sections=3 bound=3`
(`:5226-5229`). The assertions are non-vacuous (`Sections > 0`, `CutTrackCount >= 1`,
`TestEqual(Bound, Sections)`, `Tests/GNCutsceneEndpointTests.cpp`), and the cut lives in
`Scene->GetCameraCutTrack()`, not `GetTracks()`.

**Runtime playback is proven.** The endpoint has a caller (`SpawnCutsceneEndpoint()` runs from
`BeginPlay` after the main menu — call `GrandpaNightGameMode.cpp:739`, definition `:3313`, at
HEAD; `8bd1597`), and PIE logs a real sequence finishing with its
payload mirrored: `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=7
engine_bound=0` in the 5.9 w10a night 2
(`_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:3801`; the earlier 5.8 receipt at
`79c43d0` read `mirrored_events=6`). A headless fixture cannot drive a sequence player, so
`mirrored_events=0` there is the fixture, not the product.

> Note the names follow the three **phases** (`Gate` / `Factory` / `Dawn`), **not** `GDD.md` §11's
> beat names (`CS_INTRO` / `CS_MIDPOINT` / `CS_FINALE`). Do not expect a mapping between them.
> And see `audio-and-music.md` §3 — the three large `CS_*` assets in `Content\Audio\Music\` are
> the music beds, not these sequences. A `CS_*` glob returns nine files and distinguishes
> nothing.

`GDD.md` §11 describes three cutscenes (`:225-227`). The design and the asset state:

| Beat | GDD | Duration | Current state |
|---|---|---|---|
| `CS_INTRO` — camera flight over the park in the rain, the carousel turning by itself, landing behind Ignat, grandma's call (TTS RU/EN + subtitles), torch raised, fade | §11 | ~60 s | Sequence asset exists (as `CS_01_Gate`, name notwithstanding), cut bound, PIE playback with 6–7 mirrored events. **Shot content and framing quality are the open question**, not existence |
| `CS_MIDPOINT` — a dawn flash in the shop, Grandpa motionless at a machine, a pan along the wall of job slips, he SLOWLY turns his head to camera (the `antag` face close), blackout | §11 | ~45 s | Sequence asset exists (as `CS_02_Factory`), cut bound. ⛔ **The "blocked on a cap" note here was MIS-ATTRIBUTED** — `GDD.md:226` gives `CS_MIDPOINT` **no headwear beat**; the headwear question belonged to `CS_FINALE` only. Real blockers: the level (`L_TowerNight`) and the turn-to-camera AnimSequence |
| `CS_FINALE` — the rain eases, Grandpa at the block entrance **pushes the hood back**, walks into the park, the carousel stops, Ignat at the window, dawn, credits | §11 | ~90 s | Sequence asset exists (as `CS_03_Dawn`), cut bound. ✅ **Headwear RULED 2026-12-08: HOOD** — the existing hood pushed back by the one-clip head-tilt animation `GN_TurnHeadBack`, gated by one PIE render at the `CS_FINALE` station; **LIGHT is the recorded fallback** (`Research/CAP_HOOD_RULING.md`, `_staging/roadmap/owner_rulings_2026-12-08.md` #2). W18 E3 authored and played it (`w18_wave_receipt.md` §E3). The level remains the blocker |
| `CHASE_1` — see §6.2 | §12 | 20 s beat | Beat layer **built** (`CHASE_1_YardSprint`), AI not commanded (declared, not forced) |
| `CHASE_2` — see §6.2 | §12 | 26 s beat | Beat layer **built** (`CHASE_2_TowerClimb`), vertical gameplay surface **not** |

**CS_03 framing, stated precisely:** the earlier 22° wander-loss analysis (AFTER2) said a
static camera cannot hold him; the w17 staged-hold seam pins him at the authored station mark
`(624, 1197, 348.2)` with yaw `-50.8` (`GrandpaNightGameMode.cpp:1095-1101`; HEAD), and w18 E3P's 4K
frame judged against a neutral control puts him fully inside the frame. The **eyes count**
(≥17 clearly / ≥20 including slivers over the whole cut) has **not** been run — one frame is not
an 11 s cut. Receipts: `w17_gameplay_receipt.md` §Job B, `w18_wave_receipt.md` §E3P.

### 6.2 The chases — beats exist, the AI is not dragged, and a silent player is hunted

⛔ **"Both chases still do not exist / Nothing built" is RETRACTED as of the beat layer.** The
two beats exist as data rows and a scheduler, and the packaged build runs them:

| Beat | Trigger | Duration | Success gate | Lose gate | Stamina | Expected state (declared) |
|---|---|---|---|---|---|---|
| `CHASE_1_YardSprint` | game hour **1.0** = t **80 s** | **20 s** | radial **6 000 cm** from the beat origin | **4 500 cm / 3.0 s** | 6 s pool / 12 s recovery | `Charge` |
| `CHASE_2_TowerClimb` | game hour **3.0** = t **240 s** | **26 s** | vertical **1 960 cm** (horizontal radius 0) | **3 000 cm / 2.0 s** | 8 s pool / 10 s recovery | `Stalk` |

Source: `GrandpaNightGameMode.cpp:152-258` (`ChaseBeatRules`, populated in the constructor; HEAD).
`StartChaseBeat` (`:2648-2787`; HEAD) sets the stamina profile, refills it, opens the sprint gate
(`:2699-2705`), logs the start line, **emits a lure**, fires the event and plays the chase music
(`:2777-2782`). It writes **no AI state**: `ExpectedThreatState` is a log field only — the
contract is "declared, not forced" (`Tests/GNChaseTests.cpp:90-91`).

**The lure — the beat makes itself heard.** `bChaseEmitsLure = true`
(`GrandpaNightGameMode.h:308`), `ChaseLureReachCm = 8000.0f` (`:336`), `ChaseLureCount` (`:340`).
The loudness is **derived** from the threat's own range — `ChaseLureReachCm / HearingRange`
(`GrandpaNightGameMode.cpp:2758`) — and reported at the player's position through
`ReportChaseLureNoise` (`:2761`), the same hearing seam the footsteps use. Reach is the authored
quantity because the first version authored a loudness of 1.65 and reached 6 600 cm, opening
6 676 cm away — **76 cm short, silent in practice while looking correct in the table**.

**The latch — a beat cannot lose a gap it never had.** `bChaseContactEstablished`
(`GrandpaNightGameMode.h:985`) resets at the bell (`GrandpaNightGameMode.cpp:2681`) and latches
only once the gap has been inside the beat's own `LoseDistanceCm` (`:2919`, `:2931`). Until
then the out-of-contact clock does not run, so `LosesHim` — a *success* outcome — cannot be
awarded for a distance the player was already standing at when the bell rang. Scope: the latch
arms on the **lose radius** (45 m / 30 m), not on contact; an opening inside that radius is by
design live contact.

**Measured, w92 — the reason the lure exists.** A scheduled beat alone did not command him:
CHASE_1 ran its full 20 s with `contact=3172 → 3173 cm` and `threatState=Wander
expectedState=Charge` (`_staging/w92_runA.log:2039`, `:2068`), and the night was winnable by
doing nothing (`_staging/w92_runE.log:2381`, `night survived … elapsed_s=359.939`).

**Measured, w93 — two packaged runs of the same input, two outcomes** (Development archive, real
input: click «Играть», hold `S` for 8 s, then hands off):

- **Run A, opening 4 825 cm:** lure → `Charge` 103 ms later → 12 s charge → gap closes to
  **1 951 cm** → beat `Timeout` (not `LosesHim`, `outOfContact=0.00s`) → 11 s later `Attack` →
  `Caught` at **90.5 s** (`_staging/w93_lure_run.log:2045-2117`).
- **Run B, opening 6 883 cm:** heard, `Charge` in the same 103 ms, committed 6 862 cm, closed
  **3 118 cm of the 6 883** in the 12 s charge → beat `Timeout` at 3 765 cm; the player was
  still alive at clock `01:47` (`_staging/w93_lure_run2.log:2050-2125`).

So: **a silent player is now hunted in both runs and the free `LosesHim` is gone in both**, but
whether he arrives within one beat depends on the opening distance — a 12 s charge buys roughly
2.9–3.1 km. Reporting only run A would repeat the w92 error of quoting an outcome the product
does not reliably produce. Receipt: `Research/w93_chase_lure_2026-11-05.md`.

**What is still not built (the GDD's set-pieces as gameplay):**

- **CHASE_2's vertical climb.** The beat has a real height gate (1 960 cm, the authored ladder
  head) and the fall is live (`FallDeathHeight = 150`), but the tower's navmesh coverage at
  z = 1 050 measures **0/441** (w18 E7, ROADMAP) and no PIE night has run the climb. A vertical
  chase there has no surface to walk.
- **CHASE_1 as scripted staging.** It is a timed sprint across the yard with a radial gate and a
  music cue, not a hand-authored traversal.
- Chase music exists (`MUS_Chase_1` / `MUS_Chase_2`), and the beat starts its cue; the E8
  carousel cues are separate content.

### 6.3 The engine limitation was ours, not the engine's

⛔ **RETRACTED 2026-09-30.** This section asserted, in bold, that authoring an event key **with
a payload** "is an engine limitation, not a tooling one." **It is not an engine limitation.**
Sequencer *can* carry an event key with a payload —
`add_event_trigger_section()` → `get_channels_by_type(MovieSceneScriptingEventChannel)` →
`add_key()`. **The gap was our MCP bridge**, which passes payloads as strings-only from Python.
`known-false-claims.md` §25.

The workaround below is therefore **not required by the engine**; keep it only as a fallback.

**The supported path:** an `InterpNotify` UPROPERTY →
`UMovieScenePropertyNotificationSystem` (which calls a `UFUNCTION` with no arguments) plus a
small director actor timed against the TTS. `Research/sequencer_event_track_workaround.md:12-18`.
Specs: `Research/CUTSCENE_SPECS.md`, `Research/SEQUENCER_BUILD_SPEC.md`.

## 7. What the loop has and does not have — 2026-12-09

- ✅ **C++ core of the loop** (Character / Threat / GameMode), the **480 s** night clock,
  Grandpa's AI, hearing on AI Perception. `ResolveWin` is the single win entry (§1).
- ✅ **The DEFEND layer is built and green, but not PIE-tested.** Hide (`E`), `AGNHideVolume`,
  hold-breath (`Space` while hidden), `AGNPuddleVolume`, rain masking. **17 tests**, all
  Success in the merged 2026-12-09 run (`GrandpaNight.Defend.Breath.PoolIsTheStaminaPool`
  `testrun_w18merged_nullrhi.log.copy:4256`). ⚠ **PIE of the new verbs is still owed**
  (ROADMAP W10 row); the verbs have never been driven by a player in a level.
- ✅ **HUD built; frames captured, Read verdict partial.** Clock, objective line, one
  stamina/breath bar, battery gauge (5 cells, ceil fill, 7/12 Hz strobe), listen vignette
  (0.82 envelope), crouch indicator and `StaminaBarScale` — w17 HUD lane. The 8 new tests and
  the 4 earlier bar tests are Success in the merged run (`:4576`, `:4654`). w18 E2 attempt 3
  captured **HUD 4/4 each on its own beat line with a pawn-state read-back**
  (`flashlight_on=True`, `crouched=True`, `chase_active=True`, `listening=True`) and the
  settings-bottom frame passed a native `Read` gate (`w18_wave_receipt.md:124-149`). ⚠ No
  `Read` verdict is recorded for the four HUD frames themselves, and no chase has drawn the bar
  with a player in it.
- 🚧 **PhysicsAsset — rebuilt, with one runtime question.** `Content\GN_Character\
  GN_Grandpa_v43_PhysicsAsset.uasset` exists (32 699 B, mtime 2026-12-09 14:48) with **18 bodies
  / 17 constraints**, fresh-process `READBACK-PASS` (w18 E4, `w18_wave_receipt.md` §E4). The
  runtime applies the engine's `PhysicsActor` profile and **blocks `ECC_Pawn`** on the threat
  mesh (`GNThreat.cpp:1056`, `:1108` at HEAD; the worktree `:1057`/`:1109` are the same two
  writes one line lower) — the old "2 bodies on 24 bones, `QueryOnly`, ignores
  Pawn" state is history. ✅ **The named `GN_Endoskeleton` profile IS declared as of 2026-12-10**
  (`Config/DefaultEngine.ini:980-984`, `7203739`); `ApplyEndoskeletonCollision`
  (`GNThreat.cpp:1022-1114`) uses it and keeps the hand-narrowed `PhysicsActor` table only as the
  name-not-found fallback. The earlier "never added / does not need it" wording was true on
  2026-12-09 and is kept as history.
  ⚠ **Whether a limb body actually
  stops the player mid-charge is unmeasured in PIE** — no night has been run against the rebuilt
  asset. (ROADMAP P1-9's trailing "profile-name flip still open" is stale against the source
  read this session; the flip is at HEAD.)
- ✅ **Cutscenes:** three assets, bound camera cuts, a caller, PIE playback with 6–7 mirrored
  events (§6.1). **Framing quality remains the open question** — the CS_03 eyes count is owed.
- ✅ **Audio wired and playing** — 61 clips. ⛔ **The old "audio and voice test suites have never
  executed" is history:** the filter now carries the `+` separator
  (`GrandpaNight+NightWithGrandpa`), and the merged run lists voice tests Success
  (`GrandpaNight.Voice.SubtitleWindowWithinAudio`, `:5106`). **A human listen is still owed.**
- ✅ **All four levels exist.** Navmesh at the authored 44/196: park **441/441**, tower
  **441/441**, home **418/441**, each islands 1 on the ground grid (ROADMAP P0-2 row). ⛔ Tower
  **vertical** coverage at z = 1 050 is **0/441** (w18 E7), so §6.2's vertical chase has no
  surface. ⛔ The old "Tower and Home bake no navmesh" is **retracted** — both bake.
- 🚧 **Difficulty:** data layer only (§5); AI consumption, selection UI and persistence are the
  follow-up.
- **Still owed across the project:** a real-input 480 s night, a packaged night over `_ship\W18`,
  PIE of the DEFEND verbs, the CS_03 eyes count, a human audio listen.

**Specs to read:** `Research/GAMEPLAY_LOOP.md` (§6 is the deepest audit of the C++ defects in
the project), `Research/BEAT_SHEET.md` (the whole narrative timeline with every GDD claim quoted
by line), `Research/LORE.md` (the story bible, Russian), `Research/AI_TUNING.md`.
