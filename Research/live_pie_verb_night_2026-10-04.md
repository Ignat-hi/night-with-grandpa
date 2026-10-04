# Live PIE night with the verb driver: peek, listen, battery, and the escalation ladder

**Date:** 2026-10-04 · **Lane:** EDITOR LANE (sole owner of the editor this session)
**Receipt:** `_staging\pie_L_ParkNight_195118.log` (3 481 lines) · harness stdout
`_staging\night_verbs_195117.txt`
**Scope:** one real 360 s night on `L_ParkNight` with `gn.night.autoplay` and
`gn.night.verbdriver` both armed. No build, no test-file edit, no `.uasset`/`.umap`
edit, no `Config/` edit, no commit of anything I do not own.

**Every line quoted below was read out of that one receipt in this session.**
Counts are line hits computed with `[System.IO.File]::ReadAllLines` against a copy
of the live log — never `.Matches.Count`, never `Measure-Object -Line`.

---

## 0. Baseline, measured here, not inherited

Both populations from `_staging\run_suite.ps1`, each counted from its own
`Test Completed` lines by the script:

| Population | Found | Test Completed | Success | Fail | render tests | elapsed |
|---|---|---|---|---|---|---|
| `-nullrhi` | **206** | 206 | **203** | **3** | **0** (ABSENT, not skipped) | 22.9 s |
| RHI up | **212** | 212 | **209** | **3** | **6** | 37.4 s |

`engine saw` on both runs, echoed by the script:
`-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"` — intact, not
truncated.

**The same 3 tests fail in both populations** (so they are not render-dependent):

1. `GrandpaNight.Cloth.AssetHasSimulationData`
2. `GrandpaNight.Cloth.SimMeshIsSkinnedToRealBones`
3. `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`

⛔ **The supplied baseline said 206/203/3 and 212/209/3 and that is confirmed
exactly.** Note this is *not* green, and the suite is not claimed green here.

---

## 1. The night

| | |
|---|---|
| Level | `L_ParkNight`, confirmed three ways: `get_current_level` → `/Game/GrandpaNight/Maps/L_ParkNight`; the engine's own `PIE: Created PIE world by copying editor world from /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight to /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight`; and a `UEDPIE_0_L_ParkNight` line in the receipt |
| Harness wall clock | **364 s** (`t=364s lines=3464 finished=1`, `elapsed: 364s editor_died=False`) |
| In-game time | **`elapsed_s=360.008`**, `night_hours=6.000` |
| Outcome | `[GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.008 event=OnNightSurvived` |
| Pawn | `GNCharacter_0`, resolved by the driver from the first player controller |
| Threat | present and **navigating for the whole night** — 27 `threat move request … cause=ok` lines, all `on-mesh` |

The two chases both opened and both closed against real geometry:

```
[GNLog] chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.0s player=(-5121,4400,101) threat=(-3204,2436,115) contact=2744cm threatState=Wander expectedState=Charge … gate=1
[GNLog] chase end beat=CHASE_1_YardSprint outcome=LosesHim elapsed=9.17s of 20.0s … contact=12255cm threatState=Wander outOfContact=3.01s … gate=0
[GNLog] chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h elapsed=180.0s player=(-28282,4400,-437818) threat=(-3743,1472,115) contact=438630cm threatState=Wander expectedState=Stalk … gate=1
[GNLog] chase end beat=CHASE_2_TowerClimb outcome=LosesHim elapsed=2.00s of 26.0s … contact=446620cm threatState=Wander outOfContact=2.00s … gate=0
```

---

## 2. Trap 1 — PIE BOOTS PAUSED. Confirmed, and the product reads its own state back.

```
[GNLog] autoplay armed on the core ticker
[GNLog] autoplay world=L_ParkNight map=UEDPIE_0_L_ParkNight menu_open=1 paused=1 -> menu_open=0 paused=0 attempt=477
Display: [GNLog] autoplay OK: front end dismissed, world unpaused. The lines below are the engine playing the night.
```

`menu_open=1 paused=1` before, `menu_open=0 paused=0` after, **read back by the C++
itself** (`GNMenuSystem.cpp:2309-2313`), not inferred. `attempt=477` means the
world took 477 core-ticker frames to appear. The harness now **exits 3** if this
line never appears.

---

## 3. ⛔ A NEW TRAP, and it is worse than trap 5b: `-ExecCmds` splits on COMMA, not semicolon

This cost one wasted run and it is not in `AGENTS.md`.

Read from the engine source **on this machine**, and then measured:

* `Engine\Source\Runtime\Engine\Private\ParseExecCommands.cpp:28` —
  `else if (CurrentChar == ',' && !bInQuotes)`
* `:71-76` — `QueueDeferredCommands` → `GEngine->DeferredCommands.Add(Command)`
* `Engine\Source\Runtime\Engine\Private\UnrealEngine.cpp:2783` —
  `CSV_EVENT_GLOBAL(TEXT("Cmd: %s"), *DeferredCommands[DeferredCommandsIndex]);`
  **one `Cmd:` line per comma-separated entry**

A `;` is an ordinary character that gets appended to the command name.

**Measured, wrong form** — `-ExecCmds="gn.night.autoplay; gn.night.verbdriver"`:

```
[14.40.14:529][  0]Cmd: gn.night.autoplay; gn.night.verbdriver
```

**One** `Cmd:` line. Neither command armed. No `autoplay armed`, no
`verbdriver armed`, and **no unknown-command warning anywhere in a 3 200-line
log**. The harness then sat in its readiness poll and finally printed
`EDITOR DID NOT COME UP` — which reads as a dead editor, not a malformed command
line.

**Measured, right form** — `-ExecCmds=gn.night.autoplay,gn.night.verbdriver`
(no quotes needed; the value contains no space, so there is nothing for
PowerShell to split on):

```
ENGINE SAW : -log -abslog=E:\GNight\_staging\pie_L_ParkNight_195118.log -ExecCmds=gn.night.autoplay,gn.night.verbdriver -ModelContextProtocolStartServer …
Cmd: ENTRIES FOR OUR COMMANDS : 2
    Cmd: gn.night.autoplay
    Cmd: gn.night.verbdriver
armed: autoplay=1  verbdriver=1
```

`run_suite.ps1`'s `"Automation RunTests …; Quit"` works for a different reason:
the `;` is handled *inside* one exec chain, not between `-ExecCmds` entries. Two
`gn.night.*` console commands need a **comma**.

`run_level_pie.ps1` now prints `Cmd: ENTRIES FOR OUR COMMANDS` and the armed
counts, so this cannot recur silently.

---

## 4. Per-verb receipt — the exact line observed

`gn.night.verbdriver` armed, installed and ran the shipped default script:

```
[GNLog] verbdriver armed on the core ticker, waiting for a game world
[GNLog] verbdriver armed beats=9 rejected=0 night_s=360.0
[GNLog] verbdriver SPAWNED actor=GNVerbDriver_0 world=L_ParkNight map=UEDPIE_0_L_ParkNight beats=9 …
[GNLog] verbdriver resolved pawn=GNCharacter_0 from the first player controller
Display: [GNLog] verbdriver FINISHED beats_applied=9 beats_rejected=0 movement_hold_ticks=1928 t_script=124.01 night_s=360.0
```

**9 of 9 beats applied, 0 rejected, 1 928 movement hold ticks.** Every verb in the
brief has a verdict:

| Verb | Verdict | The exact line, or why not |
|---|---|---|
| **Jump** | fires; **NOTHING LOGS of its own, and it moved nothing** | `verbdriver beat=0 verb=jump … state_readback=0 noise_loudness=0.9000 … product_logs_noise=0`. `product_logs_noise=0` is the product telling us the landing goes through `MakeNoiseForAI`, which has no `UE_LOG`. `state_readback=0` is the driver reading "the movement component does not say MOVE_Falling" on the onset frame — **it is not evidence the jump failed**, and it is equally not evidence it succeeded. **There is no line anywhere in the night that proves or disproves the jump.** See §7: the ladder that would have proved it never ran. |
| **HoldFlashlight** | ✅ **WORKS** | `[GNLog] flashlight on battery=480.00/480.00 (100%) band=full drain=1.00/s recover=2.00/s` |
| **ReleaseFlashlight** | ✅ **WORKS** | `[GNLog] flashlight off battery=374.99/480.00 (78%) band=full drain=1.00/s recover=2.00/s` |
| **Crouch** | ⛔ **DOES NOT WORK — real product defect** | `verbdriver beat=2 verb=crouch … state_readback=0`, and the engine says why: `LogCharacter: GNCharacter_0 is trying to crouch, but crouching is disabled on this character! (check CharacterMovement NavAgentSettings)`. **`chase noise gait=crouch loudness=0.2475` occurs 0 times in the night.** |
| **Walk** | ✅ **WORKS** | `[GNLog] chase noise gait=walk loudness=0.5500 sprintMult=3.00` — **2 occurrences**, and `verbdriver beat=3 … held_ticks=532`, `beat=4 … held_ticks=208`, `beat=7 … held_ticks=1188` |
| **Sprint** | ✅ **WORKS** | `[GNLog] chase noise gait=sprint loudness=1.6500 sprintMult=3.00` — 1 occurrence, inside CHASE_1. `[GNLog] chase sprint engaged stamina=6.00 pool=6.00 speed=400`, `[GNLog] chase sprint ended stamina=0.00 reason=exhausted`, `[GNLog] chase stamina exhausted stamina=0.00 resumeAt=2.10` |
| **Peek** | ✅ **WORKS** | `[GNLog] peek start battery=464.99/480.00 drain=1.00/s max=2.5s lean=40cm` … `[GNLog] peek end held=2.00s battery=462.99`. **`peek refused` occurs 0 times** — the beat sat inside the lit window exactly as `GNVerbDriver.h`'s ORDERING paragraph requires. |
| **Listen** | ✅ **WORKS** | `[GNLog] listen start stamina=6.00/6.00 drain=0.35/s poolBuys=17.1s fov=74` … `[GNLog] listen end stamina=4.60/6.00 battery=393.00 (listening is free of the torch)` |

**`Crouch` and `Jump` are the two that log nothing by design.** Crouch's positive
assertion is the `gait=crouch` noise line and it is **absent** — so crouch is
reported as **not firing**, not as "no errors". Jump has no positive assertion
available at all in this night, and is reported as **NOTHING LOGS**.

### 4b. Trap 3 — the 4-decimal format, respected
The log format is `loudness=%.4f` (`GNCharacter.cpp:1639`). The greps that matter
use `0.5500` / `1.6500` / `0.2475`, and `0.2475` correctly returns **0**.

### 4c. Trap 5 — `SetListening` forces the torch off. Respected, and it worked.
The default script releases the torch at t=115 and listens at t=120. Measured:

* torch off at `t_script=115.01` → `battery=374.99/480.00`
* listen on at `t_script=120.00` → `battery=385.00/480.00`
* listen off at `t_script=124.01` → `battery=393.00/480.00`

The charge went **up** across the whole listen window, at `recover=2.00/s`
(+8.00 over 4 s), which is the recovery path and not the drain path. So
`SetListening` had no torch to switch off — the 5 s gap did its job — and
`listening is free of the torch` is now **measured**, not asserted.

---

## 5. Battery — trap 4's prediction confirmed

| When | Charge | Band |
|---|---|---|
| start of night (t=10, torch on) | `480.00/480.00 (100%)` | `full` |
| torch off (t=115) | `374.99/480.00 (78%)` | `full` |
| listen end (t=124) | `393.00/480.00` | recovering |
| end of night (t=360) | — | — |

* Burned over the lit window: `480.00 − 374.99` = **105.01 units in 105.01 s**,
  i.e. exactly `drain=1.00/s`. **The drain model is proven by measurement.**
* **`battery band` lines: 0.** `battery exhausted` lines: **0**.
* **The band is `full` at both ends of the lit window, exactly as
  `GNVerbDriver.h`'s correction (a) predicts** — `BatteryLowFraction 0.20 × 480 =
  96` is the charge *remaining* at the band edge, so the band opens at
  `480 − 96` = **384 s** of burn, and a night is 360 s. The old plan's "Low band
  at ~t=106" was arithmetic over the wrong quantity and **could not have
  happened**.
* The dying-torch emitter (`0.35`, the only zero-movement route to Stalk) is
  therefore **unreachable in a standard night** — `bFlickering` needs the Low band.
  Asserting it would be asserting a phantom.

---

## 6. ⛔ THE ESCALATION LADDER DID NOT RUN. One transition in the whole night.

```
LADDER : 1
    [GNLog] threat state -> Wander
```

Counted from the receipt:

| Line | Count |
|---|---|
| `threat state -> Wander` | **1** |
| `threat state -> Stalk` | **0** |
| `threat state -> Charge` | **0** |

And the noise that should have caused them **was** emitted, in the real pipeline,
twice over the Stalk threshold and once over the Charge threshold:

* `chase noise gait=walk loudness=0.5500` ×2 — `0.55 ≥ StalkHearingThreshold 0.30`
* `chase noise gait=sprint loudness=1.6500 sprintMult=3.00` ×1 — `1.65 ≥ ChargeHearingThreshold 0.75`
* the jump's landing at `0.9` — `noise_loudness=0.9000` on `beat=0`, no log line by design

Both chases logged `threatState=Wander`. **He never left Wander for 360 seconds
with the player making 1.65-loudness noise 12 metres away.**

### 6b. ROOT CAUSE — found, and it is not the harness

`GNThreat.cpp:1699-1748` (`OnPerceptionUpdated`) is correct: it reads
`Stimulus.Strength` verbatim, gates Stalk at `:1728` and Charge at `:1726-1727`,
and promotes at `:1736`/`:1740`. It is bound in `BeginPlay` at `:1331-1334`. So
the handler is not the problem — **it is never called.**

The stimulus is discarded inside the engine, before the handler:

* `Engine\…\AIModule\Private\Perception\AISense_Hearing.cpp:42` —
  `AffiliationFlags = SenseConfig.DetectionByAffiliation.GetAsFlags();`
* `:157` —
  `if (FAISenseAffiliationFilter::ShouldSenseTeam(Listener.TeamIdentifier, Event.TeamIdentifier, PropDigest.AffiliationFlags) == false)`
  — **and the loop `continue`s past the stimulus.**
* `Engine\…\AIModule\Classes\Perception\AIPerceptionTypes.h:218,220,223` —
  `uint32 bDetectEnemies : 1 = false;` / `bDetectNeutrals : 1 = false;` /
  `bDetectFriendlies : 1 = false;`

⛔ **A default-constructed `FAISenseAffiliationFilter` has flags `0`.**
`ShouldSenseTeam` (`AIPerceptionTypes.h:230-234`) is
`AffiliationFlags == AllFlags || ((1 << GetAttitude(A,B)) & AffiliationFlags)`
— with `AffiliationFlags == 0` that is **always false**, whatever the teams are.
`UAISense_Hearing` therefore drops every noise event.

**And the project never sets it.** A scan of every `.cpp`/`.h`/`.inl` under
`Source\` for `DetectionByAffiliation`, `bDetectNeutrals`, `bDetectEnemies`,
`SetGenericTeamId`, `IGenericTeamAgentInterface` returns **0 hits**.
`GNThreat.cpp:862` creates `HearingConfig` and `:867` / `:1325` assign **only**
`HearingRange`. The affiliation filter is left at all-false.

**So `StalkHearingThreshold` and `ChargeHearingThreshold` are dead code in a live
night.** They are live only in `GNThreatPerceptionTests`, which drives the private
handler directly — the bypass `GNTestAccessors.h:132` admits to. That is why
"the ladder is proven in a unit test" and "the ladder never runs" were both true
at once, and it is the single highest-value thing this night found.

⚠️ **What is `UNVERIFIED`:** whether `BP_Threat.uasset` sets "Detect All" on the
component's sense config in the Blueprint. The observation and the default agree
(flags must be 0 for the observed silence), but reading the Blueprint's property
needs the editor, and I did not do it. The fix is one line either way —
`HearingConfig->DetectionByAffiliation = FAISenseAffiliationFilter(true, true, true);`
next to `:1325`, in `GNThreat.cpp`, which **is not mine to edit.**

---

## 7. Animation — thrash fixed, but only ONE anim played

```
ANIM : 1
    [GNLog] threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1
    [GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
```

* **Exactly 1 `threat anim play` line in a 360 s night.** The 68.97
  Idle↔Walk switches/s defect (`2018c69`) is confirmed fixed **live** — the old
  receipt carried 24 831 lines. Not thousands, not hundreds: one.
* `mode=1` and `live='GN_Grandpa_Anim_GN_Endo_GN_Idle'` — the resolve is correct.
* ⛔ **`AnimWalk`, `AnimCharge` and `AnimGrab` were never played, and there is no
  evidence any of them resolves**, because he never left Wander (§6). **The
  walk/charge/grab cycles remain UNOBSERVED.** Reporting one Idle as a win for
  item 6 would be reporting the absence of the thing that was asked for.

---

## 8. Cutscenes

`L_ParkNight` is bound to `CS_01_Gate` and only that one, so `CS_02`/`CS_03` were
**not exercised in this run** — they belong to `L_FactoryNight` and `L_HomeDawn`
(`GNCutsceneEndpointTests.cpp:472-477` asserts the mapping). Marked
`UNVERIFIED-this-session` for those two; their logs predate the frame-0 fix.

**`CS_01_Gate` is fully proven:**

| | |
|---|---|
| plan | `[GNLog] cutscene endpoint PLAN cutscene='None' path='/Game/GrandpaNight/Cutscenes/CS_01_Gate' event_keys=7 engine_bound=0 driver=cxx-mirror mirror=1` |
| result | `[GNLog] cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=7 engine_bound=0` |

**`event_keys=7` == `mirrored_events=7`**, `event_index` 0…6, and **all seven
`accepted=1`**:

```
cutscene mirrored cutscene='CS_01_Gate' event_index=0 t=0.000s action='SetGameplayFlag' line_id='' flag='GN_InputLocked' accepted=1
cutscene mirrored cutscene='CS_01_Gate' event_index=1 t=0.400s action='PlayVoiceLine' line_id='grandpa_01' flag='' accepted=1
cutscene mirrored cutscene='CS_01_Gate' event_index=2 t=1.000s action='SetGameplayFlag' line_id='' flag='GN_InputFree' accepted=1
cutscene mirrored cutscene='CS_01_Gate' event_index=3 t=1.600s action='PlaySting' line_id='' flag='' accepted=1
cutscene mirrored cutscene='CS_01_Gate' event_index=4 t=3.200s action='PlayVoiceLine' line_id='ignat_02' flag='' accepted=1
cutscene mirrored cutscene='CS_01_Gate' event_index=5 t=5.000s action='PlayVoiceLine' line_id='ignat_03' flag='' accepted=1
cutscene mirrored cutscene='CS_01_Gate' event_index=6 t=7.000s action='PlayVoiceLine' line_id='grandpa_02' flag='' accepted=1
```

`event_index=0 flag='GN_InputLocked' accepted=1` ✅ — the frame-0 requirement holds.

Four voice lines played with measured subtitle drift **+0.19 / +0.15 / +0.00 /
+0.00 ms**, and the music sting fired:

```
[GNLog] voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00 subtitle_s=0.8700 audible=1 chars=9
[GNLog] voice play id=ignat_02 … drift_ms=+0.19 …
[GNLog] voice play id=ignat_03 … drift_ms=+0.15 …
[GNLog] voice play id=grandpa_02 … drift_ms=+0.00 …
[GNLog] cutscene sting at seq='CS_01_Gate' frame=48 cue_id='CS_INTRO_Arrival' lane=music
```

### 8b. ⛔ THE CAMERA CUTS — the eyes gate could not be run, and the reason is structural

**No image was captured. `CAMCUT : NONE`.** Not because the run was unlucky —
because the only capture instrument the editor bridge offers **cannot photograph a
PIE game camera**, and that is provable from source:

1. `EditorToolset.cpp:1076-1079` — `CaptureViewport(TOptional<FTransform>
   CaptureTransform, TOptional<FViewportAnnotationConfig> Annotations, bool bShowUI)`.
   `TOptional` in C++, **but the plugin's schema layer still demands a value.**
   Measured verbatim, 3/3 calls, no exceptions:

   ```
   Function "CaptureViewport", input param "captureTransform" needs a default value.
   ```

   So there is no way to ask for "whichever camera is already there".

2. `EditorToolset.cpp:1089` — `FEditorViewportClient* ViewportClient =
   GCurrentLevelEditingViewportClient;`

   It renders the **level editing** viewport. The Sequencer's cut moves the
   **game** viewport's view target. Even with a `captureTransform` supplied, the
   tool would draw a camera I chose and the PNG would say nothing about the cut.
   That is a confident wrong answer wearing a receipt's clothes.

**Timing was fine, and that is worth recording so nobody re-derives it:** the
cutscene ran `14.52.0x → 14.52.1x`, the endpoint cued on the first tick after the
front end closed, and the capture burst was inside that window. It failed on the
instrument, not on the timing.

`_staging\build\cutscene_camcut_pie.py` is written and **not yet run**: it uses the
two things that *can* see it — `PlayerController.get_view_target()` (the field the
brief actually asked for: is a `CineCameraActor` taken?) and
`AutomationLibrary.take_high_res_screenshot`, which routes through
`FScreenshotRequest` and therefore targets the game viewport. Every API it needs is
probed with `hasattr()` first and the probe result is written into its receipt, so
a missing API would be a measured absence rather than a silent no-op.

### 8c. Three bridge facts measured while trying, two of which retract a project claim

The effort to reach the game viewport produced results worth keeping, because two
of them are retractions.

**1. There is a sandboxed Python bridge, and it cannot help.**
`tools/list` returns exactly three top-level tools: `list_toolsets`,
`describe_toolset`, `call_tool`. Behind the last of those sits
`editor_toolset.toolsets.programmatic.ProgrammaticToolset`, described as
*"Batches calls to other registered tools through a small sandboxed Python script …
The script's purpose is tool orchestration, not general Python execution."*
Measured, its module allowlist is:

```
frozenset({'copy', 'math', 'time', 're', 'datetime', 'json'})
```

⛔ **`unreal` is not importable.** So `get_view_target()` and
`take_high_res_screenshot` are unreachable through it, exactly as its own
description says. ✅ **This independently re-confirms the launch-only route** —
every command still has to be on `-ExecCmds` at boot.

**2. ⛔ RETRACTS a project claim.** `Research/live_pie_night_plan_2026-10-04.md` §4
and `soak_pie.ps1:138-142` record, from 2026-10-02: *"The MCP Toolsets plugin has NO
console-exec capability (grepped `Engine\Plugins\Experimental\Toolsets` for
`def *console` / `execute_console` / `console_command` / `execute_python`: zero
hits), so autoplay cannot be re-issued over the bridge."*
**Re-grepped this session across every `.h`/`.cpp` in the plugin: still zero hits,
so the claim's substance holds.** What has changed is the *tool inventory*, not a
console capability: `ProgrammaticToolset` is new since 2026-10-02. The plan's
conclusion is unaffected; the toolset list in it is out of date.

**3. Two invocation traps in the bridge, both of which produced a false reading
from me.** `_staging\mcp.ps1:Get-ToolNames` — and the pre-flight block this very
session originally carried — call

```powershell
Mcp-Call -Toolset 'ToolsetRegistry.AgentSkillToolset' -Tool 'describe_toolset'
```

`describe_toolset` is **top-level**, not inside a toolset, and `mcp.ps1` can only
build `params.name = 'call_tool'`. The call returns the literal string
`Unknown tool describe_toolset`. My pre-flight printed **"CaptureViewport not found
in describe_toolset output"** — a false negative about a tool that exists and
works, produced by a broken probe, in a receipt about instrumentation. Two further
rules came out of it:

* Toolset names are **plugin-prefixed and must be fully qualified**:
  `EditorToolset.EditorAppToolset`, `ConfigSettingsToolset.ConfigSettingsToolset`,
  `AutomationTestToolset.AutomationTestToolset`. A short name is "Unknown toolset".
* **`AIModuleToolset` is not served at all.** The only AIModule entry is
  `aimodule_toolset.toolsets.behavior_tree.BehaviorTreeTools`. There is **no
  perception inspector on this bridge**, and no general actor enumerator either
  (`TActorIterator` appears only twice in the whole plugin, both in the editor
  viewport annotation path). **That is why §6's root cause is inference and not
  measurement** — I could not read `BP_Threat`'s effective affiliation filter, and
  I am not going to call it measured when it is not.

`_staging\mcp_top.ps1` is the corrected caller and is new this session.


---

## 9. A third real defect: the default script walks the pawn off the level

The script has no terminal stop, and `Walk` re-applies `AddMovementInput` every
tick. Player positions from the chase log:

| t | player |
|---|---|
| 60 s | `(-5121, 4400, 101)` |
| 69 s | `(-7953, 4400, -10829)` |
| 180 s | `(-28282, 4400, -437818)` — **438 km from the threat** |
| 182 s | `(-28282, 4400, -445819)` |

The park floor is at z≈20 cm. The pawn is at **z = −445 819 cm**, 4.4 km below and
28 km outside it. `CHASE_2_TowerClimb` consequently opened at `contact=438630cm`
and resolved in `2.00s` with `escape=0cm/1960cm` — it was never a chase.

Two things are true at once and both belong in the record: **the walk verb works
perfectly** (532 / 208 / 1 188 hold ticks, three real footstep emissions), **and
the script that drives it has no boundary.** A harness that cannot be stopped from
leaving the level is a harness that will eventually measure nothing.

---

## 10. Verdict against the brief

| Item | Verdict |
|---|---|
| Baseline measured | ✅ 206/203/3 and 212/209/3, both re-measured, 3 named failures |
| Full 360 s night, both commands armed | ✅ 364 s wall, `elapsed_s=360.008`, `Win` |
| Peek | ✅ **closed** — `peek start` / `peek end held=2.00s`, 0 refusals |
| Listen | ✅ **closed** — `listen start` / `listen end`, and charge *rose* across it |
| Flashlight battery | ✅ **closed** — 105.01 units in 105.01 s at `drain=1.00/s`; band `full → full` as predicted; 0 band lines, 0 exhaustion lines |
| Escalation ladder live | ⛔ **NOT observed — 1 transition, Wander only.** Root cause located: `FAISenseAffiliationFilter` defaults to all-false and the module never sets it, so `UAISense_Hearing` discards every noise before `OnPerceptionUpdated` runs |
| Walk/charge/grab anim cycles | ⛔ **NOT observed** — 1 `anim play` (Idle). Thrash fix confirmed live; the other three anims blocked by the ladder |
| Cutscene `CS_01_Gate` | ✅ `event_keys=7 == mirrored_events=7`, all `accepted=1`, `event_index=0 flag='GN_InputLocked' accepted=1`, 4 voice lines + 1 sting |
| Cutscene `CS_02` / `CS_03` | ⚠️ **not exercised** — wrong level; `UNVERIFIED-this-session` |
| Camera cuts seen playing | ⛔ **no image captured.** `CaptureViewport` renders `GCurrentLevelEditingViewportClient` (editor viewport) and its schema forces a `captureTransform`. Provenance above; the substitute script is written and unrun |

**Of the five traps: #1 bit and was caught (the read-back is in the receipt). #3
was respected (4-decimal format). #4's prediction was confirmed, not asserted. #5
was respected and measured. #2 never triggered, because nothing in this run used
`EditorLevelLibrary`.**

**And a sixth, found here, is the one that actually cost a run: `-ExecCmds` splits
on comma.**

---

## 11. Files

* `_staging\run_level_pie.ps1` — **owned and edited.** Both commands (comma
  separated), three exit gates (2 = no PIE world, 3 = never unpaused), the capture
  burst with a bounded failure that prints the tool's own words, editor-death
  detection, and the `Cmd:`/armed receipt.
* `_staging\_night_launch.cmd` — **new.** WMI-parented launcher; a child of the
  calling shell dies with its process tree, and that killed an editor 50 s into
  the first attempt. Takes the stdout path as `%1` because two runs sharing one
  stdout file silently no-op'd the second.
* `_staging\mcp_top.ps1` — **new.** Correct caller for the bridge's top-level
  registry tools. §8c explains what the broken caller cost.
* `_staging\build\cutscene_camcut_pie.py` — **new, NOT RUN.** See §8b/§8c.
* `_staging\testrun_base1010v_nullrhi.log` / `_staging\testrun_base1010v_rhi.log` — baselines.

**Evidence committed, `.copy` form.** `_staging\*.log` is gitignored, so the raw
receipts are committed as `.copy` — the same convention `run_suite.ps1:88` already
uses for the reason it uses: the engine holds `-abslog` open until it is dead, so
the read has to be of a copy, and a receipt nobody can `git show` is a receipt
that did not happen.

| Artifact | Bytes |
|---|---|
| `_staging\pie_L_ParkNight_195118.log.copy` — the night | 522 903 |
| `_staging\night_verbs_195117.txt.copy` — harness stdout | 12 378 |
| `_staging\testrun_base1010v_nullrhi.log.copy` | 858 283 |
| `_staging\testrun_base1010v_rhi.log.copy` | 959 114 |

**No image is committed, because no image was captured.** `Research\evidence\cutscene_camcut_pie`
was created and then removed rather than left empty — an empty evidence directory
reads like a render that happened and did not.

**Not modified:** `GNMenuSystem.*`, `GNVerbDriver.*`, any test file, any
`.uasset`/`.umap`, `Config/`, `GDD.md`, `AUDIO_SOURCES.md`, `BUILD_REPORT.md`,
`docs/topic/known-false-claims.md`.
