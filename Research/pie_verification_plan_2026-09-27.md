# PIE VERIFICATION PLAN — Night with Grandpa (2026-09-27)

**Deliverable:** a repeatable harness that turns "we ran PIE once by hand" into a
machine-checkable artifact, plus the honest list of what it cannot check and the
ordered punch list of what has to change in C++ before the whole loop is provable.

**Files (the only three this lane created):**

| File | Role |
|---|---|
| `E:\GNight\_staging\build\verify_loop.py` | Unreal **Editor Python**. Drives PIE stage by stage, asserts, prints the RESULT block. 2 778 lines. |
| `E:\GNight\_staging\build\verify_loop.ps1` | Guarded editor lifecycle, log, exit code. 267 lines. |
| `E:\GNight\_staging\build\verify_loop_result.txt` | The artifact the script writes; the `.ps1` reads it to decide. |

No source file, no `Content/`, no `Config/`, no `.uasset`/`.umap` and no editor
session was touched to produce this document.

---

## 1. How it runs, and why this route

```
pwsh -File E:\GNight\_staging\build\verify_loop.ps1
```

which launches

```
"C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" ^
  "E:\GNight\NightWithGrandpa.uproject" ^
  -ModelContextProtocolStartServer -ModelContextProtocolPort=8000 ^
  -ExecutePythonScript="E:/GNight/_staging/build/verify_loop.py"
```

`-ExecutePythonScript` is the only route that works, and the reason is worth
stating because it is a trap:

* A commandlet is the obvious choice and **cannot** do this. PIE needs the
  engine to tick, and the Python plugin says so in its own comment —
  *"Commandlets in general do not tick the engine"*
  (`PythonScriptPlugin.cpp:1385`). `-run=PythonScript` would start a world that
  never advances.
* `FEditorPythonExecuter` explicitly refuses `-ExecutePythonScript` **inside** a
  commandlet (*"cannot be used by a commandlet"*, `EditorPythonExecuter.cpp:186-189`)
  and otherwise drives the script from an `FTickableEditorObject`
  (`EditorPythonExecuter.cpp:49-111`). So the editor keeps ticking and PIE
  really simulates.
* Consequence for the script's shape: **it never sleeps and never blocks.** It
  sets `EditorPythonScriptingLibrary::set_keep_python_script_alive(True)`,
  registers a Slate post-tick callback (`PySlate.cpp:200`), and returns
  immediately. Every "wait" in the harness is a `yield` back to that callback.
  A `time.sleep` would starve the game thread and every wait would hang.
* When the harness is finished it drops the flag, and the executer calls
  `RequestExit()` → `GEngine->HandleDeferCommand(TEXT("QUIT_EDITOR"))`
  (`EditorPythonExecuter.cpp:71-78` and `:119-127`). The editor quits by itself;
  the wrapper waits for that rather than killing anything.

### 1.1 The process guard is reused, not reinvented

`verify_loop.ps1` copies the guard from `E:\GNight\_staging\rebuild_and_launch.ps1`
**verbatim**: stop `UnrealEditor`, sleep 6, pre-arm
`Saved/Autosaves/PackageRestoreData.json` to `"RestoreEnabled": false` in UTF-16LE
with no BOM, launch the same binary with the same MCP flags, then poll
`http://127.0.0.1:8000/mcp` with the same `initialize` body until HTTP 200.

That guard exists because of a documented failure: with `"RestoreEnabled": true`
the editor restores every autosaved package on the game thread at boot, never
enters `FEngineLoop::Tick`, binds port 8000 and then never services HTTP, so
every MCP call times out. Post-mortem with six refuted hypotheses:
`Research/MCP_EDITOR_8000_DIAGNOSIS.md`. **If MCP never answers, check that file
first.**

Two deliberate differences, both stated in the script header:

* the build step is **opt-in** (`-Build`) — a green RESULT block measured
  against a stale DLL would be a lie, and this lane may not run a build;
* the RESULT block, not the process exit, is the authority on success.

### 1.2 Exit codes

| Code | Meaning |
|---|---|
| 0 | every stage PASS or SKIP, RESULT block present and delimited |
| 1 | at least one stage FAIL |
| 2 | the editor exited but wrote no usable RESULT block |
| 3 | **precondition V-0** — the Python Editor Script Plugin is not enabled |
| 4 | the editor never came up, or `:8000` never served HTTP |

---

## 2. ⛔ BLOCKER V-0 — the harness cannot run until this is fixed

**`PythonScriptPlugin` is `EnabledByDefault: false`**
(`Engine/Plugins/Experimental/PythonScriptPlugin/PythonScriptPlugin.uplugin:20`)
and it is **absent from the project's plugin list**
(`NightWithGrandpa.uproject:16-77`). Verified on disk, 27.09.

There is no command line that fixes this. `-EnablePython` and
`-ForceEnablePython` (`PythonScriptPlugin.cpp:110-153`) are read *by the plugin
module*, so the module has to be loaded first, which requires the plugin to be
enabled. **The fix is one `.uproject` entry and it is not applied here**, because
this lane is not permitted to edit it:

```jsonc
// E:\GNight\NightWithGrandpa.uproject  ->  "Plugins": [ ... ]
    {
        "Name": "PythonScriptPlugin",
        "Enabled": true
    },
```

`verify_loop.ps1` checks for that entry **before it kills the editor** and exits
**3** with this text if it is missing, rather than sitting for the full timeout
and then blaming the harness.

`EditorScriptingUtilities` is also `EnabledByDefault: false`, and the harness
deliberately does **not** need it: PIE control comes from
`ULevelEditorSubsystem` (core `UnrealEd/LevelEditor`), and the PIE world from
`UUnrealEditorSubsystem::GetGameWorld`. That is the difference between one
precondition and two.

---

## 3. The RESULT block format

One line per stage, space-separated `key=value` pairs, values whitespace-free
(every space, quote, `=` and `;` in a value is replaced with `_`):

```
=== BEGIN GN-VERIFY RESULT v1 ===
STAGE S05_FLASHLIGHT PASS off=0 on=26000 back_off=0 flag=true \
  matches_the_declared_26000=true beam_range_cm=2400 \
  detail=the_toggle_reaches_both_the_flag_and_the_spotlight
STAGE S06_BATTERY SKIP reason=no_battery_variable_drain_rate_or_pickup_exists_in_AGNCharacter \
  substitute=add_GetFlashlightBatteryNormalized_plus_drain_and_pickup_then_re-run_S06 \
  getter_returns=0 data_available=false drain_rate=NOT_MEASURABLE_no_variable \
  detail=not-automatable
META engine=5.8.3 map=/Game/GrandpaNight/Maps/L_ParkNight log=... \
  result_file=... side_effects=...GameUserSettings.ini,...GNVoice.ini
SUMMARY stages=52 pass=38 fail=6 skip=8 exit=1
=== END GN-VERIFY RESULT v1 ===
```

Rules the writer obeys:

* `PASS` / `FAIL` / `SKIP` only. A `SKIP` always carries `reason=` **and**
  `substitute=`.
* Every numeric field is **measured** from the running world. The configured
  value appears beside it as `configured_*` / `*_tunable` so drift is visible.
* The block is written to disk **and** echoed to the log with a `GNVERIFY`
  prefix, so it survives a log rotation.
* A stage that raises reports `stage_raised:<Type>:<msg>` rather than dying, and
  a session that cannot start reports every remaining stage as
  `session_aborted:<why>`. The block always has one line per stage.
* `SUMMARY … exit=N` is the machine-readable verdict; the `.ps1` also recomputes
  the tally itself rather than trusting that line.

### 3.1 Side effects, disclosed and undone

Two files are written by the code under test, not by the harness:
`ApplyGraphicsSettings()` ends with `SaveConfig()`
(`GNGameUserSettings.cpp:1035`) and `SetLanguage()` writes `Saved/GNVoice.ini`
(`GNVoiceSubsystem.cpp:177-180`). Both are snapshotted before the first PIE
session and byte-restored before the block is printed; `META side_effects=` lists
them. The screenshots go to `Saved/Screenshots/**` and `E:\GNight\_staging\shots`.

---

## 4. Full stage table

`A` = fully automatable. `P` = partially — the data half is asserted, the pixel
half needs eyes. `S` = skipped with a named manual substitute. Five PIE sessions;
the terminal states latch (`bNightOver`), so death and dawn cannot share a
session.

### Session 0 — before any PIE

| # | Stage | What it asserts | PASS evidence | Kind |
|---|---|---|---|---|
| 00 | `S00_PRECOND` | 15 `unreal.*` symbols exist (engine + `GrandpaNight` module) | `symbols=15 missing=0` | A |

### Session 1 — `player_verbs_and_threat_ai`

| # | Stage | Setup → action → assertion | PASS evidence | Kind |
|---|---|---|---|---|
| 01 | `S01_BOOT_WORLD` | PIE running → assert the world path is `L_ParkNight` and the auth GameMode is `AGrandpaNightGameMode` | `gamemode=GrandpaNightGameMode` | A |
| 02 | `S02_BOOT_PAWN` | assert the player pawn is `AGNCharacter`, possessed, with a camera and a torch | `possessed=true camera=true flashlight=true` | A |
| 03 | `S03_BOOT_THREAT` | assert ≥1 `AGNThreat`, enabled, reporting a state; report the 6 tunables | `state=Wander anim=GN_Grandpa_Anim_GN_Endo_GN_Idle` | A |
| 04 | `S04_INPUT_IMC` | read the **live** IMC via `UGNUIStatics::FormatControlsList` → exactly 7 rows, all 7 action names present, `E` **not** bound | `rows=7 e_bound=false` | A |
| 05 | `S05_FLASHLIGHT` | `SetFlashlight(True)` → the flag **and** `USpotLightComponent::intensity` must both change; then off | `on=26000 back_off=0 matches_the_declared_26000=true` | A |
| 06 | `S06_BATTERY` | no battery exists → assert the two getters agree with that, then `SKIP` | `getter_returns=0 data_available=false` | S |
| 07 | `S07_LISTEN` | torch on → `SetListening(True)` must force it off; releasing must clear the flag | `light_forced_off=true released=true` | A |
| 08 | `S08_CROUCH_JUMP` | capsule half-height must shrink on crouch and grow back; `Jump()` must raise the pawn | `crouched_half_height=68 standing_half_height=82 jump_dz=…` | A |
| 09 | `S09_STAMINA_GATE_CLOSED` | gate closed + `Shift` held 45 ticks → stamina unchanged, `MaxWalkSpeed` still walk, `IsChaseSprintActive()` false | `stamina_start=1 stamina_end=1 sprint_active=false` | A |
| 10 | `S10_STAMINA_DRAIN` | gate open + held → drains; measure the rate against `SprintStaminaPool` (6.0 s) | `measured_drain_per_s≈0.1667 expected_drain_per_s=0.1667` | A |
| 11 | `S11_STAMINA_RECOVER` | release → refills at `1/SprintStaminaRecovery` (1/12 per s); speed returns to walk | `measured_recovery_per_s≈0.0833` | A |
| 12 | `S12_CHASE_CYCLE_2` | second open/close cycle → sprints, and closing **drops the held key** and stops the drain | `sprint_after_close=false` | A |
| 13 | `S13_THREAT_NAV` | 150 ticks of Wander → the threat must actually move; report path length and mean speed | `moved_cm=… mean_speed_cm_s≈170` | A |
| 14 | `S14_NOISE_LADDER` | hold the player at 800 cm and feed movement input: **crouch (0.2475) must not promote, walk (0.55) must Stalk**, each with its own cue | `crouch_promoted=false walk_promoted_to_stalk=true walk_cue=true` | A |
| 15 | `S15_THREAT_CHARGE` | sprint (1.65) with the gate open → must cross `ChargeHearingThreshold` and reach Charge | `state=Charge sprint_loudness=1.65` | A |
| 16 | `S16_THREAT_APPROACH` | 6 s of walking toward him → distance must close ≥25 cm, and **every** transition must speak | `closed_cm=… transitions=N cues_logged=N` | A |
| 17 | `S17_STATE_TRANSITION_LOG` | the boot Wander line must exist **and** every transition observed while polling must be logged | `boot_line_present=true observed_in_window=N logged_in_window=N` | A |
| 18 | `S18_FLASHLIGHT_FAR_RETREAT` | hold the beam at 1.6× lethal range → he must **Retreat** after `FlashlightScareTime` and the player must **survive** | `retreat_after≈1.2 player_survived=true` | A |

### Session 2 — `jumpscare_and_death`

| # | Stage | Assertion | PASS evidence | Kind |
|---|---|---|---|---|
| 19 | `S19_BEAM_LETHAL_DEATH` | beam at 0.4× lethal range, re-aimed every tick → `Attack` **then** death; report the anim | `time_to_death=… attack_state_seen=true threat_anim=…Grab` | A |
| 20 | `S20_DEATH_TERMINAL` | `IsDead`, `IsNightOver`, threat disabled, torch dark, `IsThreatPresent` false | `night_over=true torch_intensity_after_death=0` | A |
| 21 | `S21_TERMINAL_LOG_GAP` | win **and** lose must each log a terminal state. Neither does. | *(fails by design — see §6)* | A |

### Session 3/4 — the dawn clock and the win

| # | Stage | Assertion | PASS evidence | Kind |
|---|---|---|---|---|
| 22 | `S22_DAWN_RATE_SLOW` | set `RealSecondsPerGameHour = 1.0` → measure wall time to `IsNightOver`, and check progress is **linear** in wall time | `expected_total=6 measured_total≈6 measured_slope_per_s≈0.1667 linear=true` | A |
| 23 | `S23_DAWN_RATE_FAST` | same at `0.4` → a *second, independent* measurement | `expected_total=2.4 measured_total≈2.4` | A |
| 24 | `S24_WIN_TERMINAL` | win = `IsNightOver` **and not** `IsDead` **and** dawn ≥ 0.999 **and** threat disabled | `dawn_progress=1 discriminator=is_night_over_AND_not_is_dead` | A |

### Session 5 — `voice_cutscenes_settings_render`

| # | Stage | Assertion | PASS evidence | Kind |
|---|---|---|---|---|
| 25 | `S25_VOICE_MANIFEST` | `subtitles.json` parses, **22** entries, the 22 documented keys in order, all 44 WAVs on disk, `LoadVoiceManifest()` true, and the load logged | `entries=22 wavs_ru=22 wavs_en=22 load_logged=true` | A |
| 26 | `S26_VOICE_PLAY` | play 4 spread ids; each `GetActiveSubtitle()` must equal **that row's** `text_ru`, and each must be logged | `lines_played=4 subtitle_checks=4 problems=none` | A |
| 27 | `S27_VOICE_LANGUAGE` | RU → EN on `grandpa_04`: both texts must match their manifest rows, differ from each other, and `GetLanguage()` must flip | `ru_matches=true en_matches=true switched=true` | A |
| 28 | `S28_SUBTITLE_WIDGET` | find the live `UGNSubtitleWidget`; while a line plays it must be visible with text; collapsing it must **not** change the data getters (that would mean `NativeTick` stopped) | `visible=true collapse_does_not_stop_the_tick=true` | A |
| 29 | `S29_SUBTITLE_SHOT` | `HighResShot` in PIE → a PNG must exist, searched under `Saved/Screenshots/**` **and** `_staging/shots` | `file=verify_subtitles_ru.png bytes=…` | A |
| 30 | `S30_SUBTITLE_PIXELS` | whether the glyphs are legible is not a python fact | `SKIP` + open the PNG named in S29 | S |
| 31 | `S31_CUTSCENE_ACTORS` | spawn `AGNShotDirectorActor`, push three named `FGNShotList`s, and assert an **unknown** key is refused | `shot_lists=3 unknown_key_refused=true` | A |
| 32 | `S32_CUTSCENE_CS_INTRO` | `PlayCutscene("CS_INTRO")` → START logged, 3 SHOT lines, 2 TTS requests, natural end, STOP logged | `shots_logged=3 tts_logged=2 stop_logged=true` | A |
| 33 | `S33_CUTSCENE_CS_MIDPOINT` | same, 3 shots / 3 TTS | as above | A |
| 34 | `S34_CUTSCENE_CS_FINALE` | same, 3 shots / 3 TTS | as above | A |
| 35 | `S35_CUTSCENE_FINISHED_EVENT` | `OnCutsceneFinished` is a `BlueprintImplementableEvent` with no Blueprint behind it, so the event is unobservable | `SKIP` + grep `[GNShot] STOP` as the proxy | S |
| 36 | `S36_SETTINGS_ROWS` | for each of 12 real rows (V2×3, V3×3, V4×3, V5×3): set → `ApplyGraphicsSettings()` → read **every** cvar back from the live registry. A row passes only if each write landed **or** was named in `GetUnappliedCVarNames()` | `rows_ok=12 rows_total=12` | A |
| 37 | `S37_SETTINGS_DLSS_PRIORITY` | the priority-bug check: request `r.NGX.DLSS.Preset=0`, then select TSR and read `Enable` back | see §5 | A |
| 38 | `S38_SETTINGS_TIER` | all five tiers must deliver their `sg.*` level and pool size (Low 0/2048, Medium 1/3072, High 3/4096, Ultra 3/8192, Reference 2/4096) | `tiers_checked=5 problems=none` | A |
| 39 | `S39_SETTINGS_AUDIO_ROWS` | A1: −6 dB must give gain 0.5 and 99 dB must clamp to 12. A2: `au.AllowAudioSpatialization` must go 1→0→1 and the getter must agree | `loudness_gain=0.5 clamp_max_db=12` | A |
| 40 | `S40_SETTINGS_DISPLAY_ROWS` | V10/V11: `r.VSync` and `t.MaxFPS` must take and release | `vsync_on=1 tmaxps_120=120` | A |
| 41 | `S41_SETTINGS_IMPOSSIBLE_ROWS` | the 12 NOT-YET-IMPLEMENTED / DO-NOT-BUILD rows asserted as **absence**: battery still unavailable, `ST_GNUI` still unregistered, path tracing still unavailable, FG mode list non-empty and containing Off, no DLSS row offered without the plugin | `battery_data_available=false string_table_available=false` | A |
| 42 | `S42_SETTINGS_RESOLUTION_ROWS` | V8/V9 resize the window — not assertable headlessly | `SKIP` + set by hand, screenshot | S |
| 43 | `S43_RT_TOGGLES` | the three writable RT switches must flip both ways through the real rows, and `r.RayTracing` must **ignore** a console write (it is `ECVF_ReadOnly`) | `lumen_hwrt_off=0 lumen_hwrt_on=1 rt_master_ignored_console_write=true` | A |
| 44 | `S44_DLSS_STATE` | the live cvar triple **and** the engine's own boot capability line must agree | `boot_log_line=true enable=1 denoiser_mode=1` | A |
| 45 | `S45_REFLEX` | live `t.Streamline.Reflex.Enable`/`Mode` (the log cannot establish a cvar — REFUTED-1), plus the boot hook lines as corroboration | `enable=1 mode=1 low_latency_available_logged=true` | A |
| 46 | `S46_FRAME_GEN` | the FG row must report itself honestly: mode list non-empty with Off, and `Off` when unsupported | `available=false modes=OFF applied=Off` | A |
| 47 | `S47_AUDIO_DIRECTOR` | drive `gn.audio.state 4` → `[GNLog] state -> Retreat`, back to Wander, `gn.audio.dump` → `[GNLog] MIXER`, `gn.audio.endo Endo_Jaw_Open` → the clip loads | `clips_on_disk=49 mixer_dump_logged=true` | A |
| 48 | `S48_FRAME_BUDGET` | GPU/CPU frame ms for the RT and DLSS on/off comparison is not a python fact | `SKIP` + `stat unit` / `stat gpu` in the PIE console, two renders | S |
| 49 | `S49_AUDIO_MIRROR_GAP` | nothing in the module calls `UGNAudioDirector::MirrorThreatState`; `GNThreat.cpp:6` includes the header and calls nothing in it | `SKIP` + wire it, then re-run | S |
| 50 | `S50_MAINMENU_PAUSE` | no menu widget asset exists; asserted as absence, so the spec's screen inventory stays honest | `SKIP` + build `BP_WBP_MainMenu` / `BP_WBP_PauseMenu` | S |
| 51 | `S51_SUBTITLES_TOGGLE_ROW` | X1: the widget must be found, a line visible, `Collapsed` must not stop the data, `Visible` must restore it | `visible_before=true data_after_collapse=true visible_after=true` | P |

**52 stages total.** 42 automatable, 1 partial, 9 skipped with a named
substitute. Of the 42, exactly one (S21) is expected to be red on the
current code; see section 6.

---

## 5. The `r.NGX.DLSS.Preset` priority check (S37), in detail

This is the one the brief singles out, so here is exactly what it does and why
it cannot pass silently.

`Config/DefaultEngine.ini` pins two DLSS cvars inside `[SystemSettings]`
(section starts `:323`), which arrives at `ECVF_SetBySystemSettingsIni` (0x05)
and outranks the 0x03 the settings class writes at:

| cvar | line | value | what the class wants | result on this build |
|---|---|---|---|---|
| `r.NGX.DLSS.Enable` | `:360` | `1` | `1` on a DLSS row | lands only because the values agree |
| `r.NGX.DLSS.Preset` | `:370` | `12` | `0` (EDLSSPreset::Default) | ⛔ **the write is lost** |
| `r.AntiAliasingMethod` | `:324` | `4` | `0` or `4` | loses, but 4 == 4, so it is a silent no-op |

`S37` therefore asserts two separate things and fails if either breaks:

1. **the write was lost AND the class said so** — `SetGNCVarInt` reads every
   value back and records a mismatch (`GNGameUserSettings.cpp:438-451`), so
   `r.NGX.DLSS.Preset` must appear in `GetUnappliedCVarNames()`. A silent loss
   is a `FAIL`: `the_dlss_write_was_lost_and_not_reported`.
2. **selecting TSR cannot turn DLSS off** — after `SetAAMode(TSR)`,
   `r.NGX.DLSS.Enable` is read back and reported as
   `enable_after_selecting_tsr=1`. **This is a `PASS` that carries a defect
   reading**, and that is deliberate: the class never writes `Enable=0` for a
   TSR row, so nothing reports it. Until B-1 is fixed, that number is `1` and
   the note field says so.

The pre-existing verification is what makes this a real check rather than a
restatement. It was added on 2026-09-26 precisely because *"before 2026-09-26
only four of the ~20 writes checked the result, which meant the class could
report `DidLastApplyTakeEffect() == true` while several of its own settings
were inert"* (`GNGameUserSettings.cpp:352-358`). `S36` additionally asserts the
class is never self-contradictory: `DidLastApplyTakeEffect() == true` **and** a
non-empty `GetUnappliedCVarNames()` is a `FAIL`.

---

## 6. Stages expected to FAIL on the first run, and why

> ⚠ **This section was rewritten 25 minutes after the harness was finished,
> because a parallel lane changed `GNThreat.*` underneath it.** Read this first;
> it is the reason two of the numbers in §4 moved.
>
> At the time the harness was written, `AGNThreat::SetState` emitted **no**
> `UE_LOG` at all, so `S17_STATE_TRANSITION_LOG` was *deliberately* written to
> FAIL and to name the missing line. A parallel lane then added it:
>
> ```
> GNThreat.cpp:239
>   UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat state -> %s"), *UEnum::GetValueAsString(NewState));
> ```
>
> (`GNThreat.h` 09:22:32, `GNThreat.cpp` 09:27:40, both after this lane's read.)
> **S17 now asserts the real line** and is expected to PASS; it is no longer in
> `verify_loop.ps1`'s `$expectedFails`. Both of its FAIL branches were kept as
> regression guards, so removing that `UE_LOG` turns it red again. All
> `GNThreat` line citations in the harness were re-verified against the current
> file (`SetState` is now `:223-321`, not `:222-303`; `GetCurrentAnimSequence`
> is `GNThreat.h:242`, not `:227`).

### 6.1 One stage is designed to fail — it documents a missing feature

| Stage | Why it fails | Fix |
|---|---|---|
| `S21_TERMINAL_LOG_GAP` | `FinishNight` (`GrandpaNightGameMode.cpp:183-200`) calls `OnNightSurvived()` / `OnNightFailed()`, which are `BlueprintImplementableEvent` (`GrandpaNightGameMode.h:58-62`) with **no Blueprint behind them** — verified: `Content/` has 72 `.uasset`, none of them a widget or level Blueprint. Re-checked after the parallel lane: `GrandpaNightGameMode.cpp` is untouched (mtime 26.09 13:26) and still contains **no** `UE_LOG`. A finished night is silent. | **G-2** below |

It is named in `verify_loop.ps1`'s `$expectedFails` list: it does not make the
run exit 0 by being tolerated, it makes the run exit 0 by being *known and
named*. If it ever starts passing, the script says so on stdout
(`still_failing_as_expected=0`) and the note in this document is stale.

### 6.2 The ones I expect to break, in the order I expect to hit them

1. **`S13_THREAT_NAV` — no navmesh under the placed `BP_Threat`.** This is the
   single most likely silent failure in the whole loop and the harness's
   highest-risk assertion. `SpawnThreat` snaps onto the navmesh precisely
   because *"Grandpa's only movement primitive is MoveToLocation, which fails
   from an off-navmesh point"* (`GrandpaNightGameMode.cpp:79-85`), and a threat
   that cannot move cannot Stalk, cannot Charge and cannot kill. `L_ParkNight.umap`
   is now **148 247 B**, up from the 103 678 B quoted in `AGENTS.md` §3.1 — the
   art pass rebuilt it, so the level's actor list is unverified. Whether it
   still contains a `BP_Threat` instance **and** a `NavMeshBoundsVolume` is
   `UNVERIFIED`; what would settle it is `list_actors` over MCP on the open map,
   or `Get-Item E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap` plus a PIE
   run of S13 itself. The Recast agent is tuned to 44 cm radius / 192 cm height
   for the *water tower* (`DefaultEngine.ini:567-571`), which is a floor, not a
   floor-plus-margin, so a park built below 192 cm of clearance would silently
   produce no navmesh.
2. **`S03_BOOT_THREAT` — no placed threat.** `BP_Threat.uasset` exists on disk,
   but the adoption path in `SpawnThreat` (`GrandpaNightGameMode.cpp:41-55`) only
   fires if a `BP_Threat` **instance** is in the level *and* `ThreatClass` is
   null. Same root cause as (1); it simply fails earlier and more legibly.
3. **`S31`–`S34` — the shot-list structs may not round-trip from Python.**
   `FGNShotList`/`FGNShot` are built in the harness and pushed with
   `set_editor_property`, which has to construct eleven UStruct properties per
   beat including a `TSubclassOf<AActor>`. The class itself is fine; the risk is
   the reflection round-trip. A failure here reports
   `stage_raised:<Type>:<msg>` naming the offending property, which is exactly
   the information needed to fix it.
4. **`S40_SETTINGS_DISPLAY_ROWS` — the `t.MaxFPS` string form.** The check parses
   the cvar as a string (`GetConsoleVariableStringValue`) and tolerates both
   `120` and `120.000000`, but a cvar that does not exist reads as the empty
   string and would fail. Low severity, trivially diagnosed from the output.
5. **`S29_SUBTITLE_SHOT` — `HighResShot` in Simulate mode.** The file lands in
   `FPaths::ScreenShotDir()`; the stage searches both plausible roots, but if
   the console command is refused in that PIE mode the stage fails with the
   searched paths printed. A `SKIP` is *not* claimed here, because "a file
   exists" is assertable and a screenshot that silently does not happen is
   exactly the kind of evidence this harness exists to prevent.
6. **`S44_DLSS_STATE` / `S45_REFLEX` — the boot-log needles.** Both read the
   *live registry* first and use the log as corroboration, and both use a
   whole-file search for the boot-time lines (`LogCursor.ever`). A mismatch in
   the engine's wording would only affect the corroboration fields, not the
   verdict — except in `S44`, where the missing capability line *is* the
   failure, because the brief asks for DLSS **support** to be proven and the
   engine's own line is the only primary source for it.

### 6.3 What I do **not** expect to fail

`S05`, `S07`, `S09`–`S12`, `S25`–`S28`, `S36`, `S38`, `S39`, `S43`: all of these
exercise code that is already fixed and whose fix is in the source I read
(`SetFlashlight` writing the intensity at `GNCharacter.cpp:391-394`; the
stamina gate at `:242-247`; the linear loudness gain at
`GNGameUserSettings.cpp:1661-1670`; the manifest count of 22 and the 44 WAVs on
disk, both verified by hand this pass).

---

## 7. C++ gaps — the deliverable of this document

Nothing here was changed. Each item is the smallest edit that turns a `SKIP` or
an expected `FAIL` into a real assertion.

| Id | Gap | Where | Minimal change |
|---|---|---|---|
| ~~**G-1**~~ | **CLOSED 2026-09-27 09:27 by a parallel lane, not by this lane.** | `GNThreat.cpp:239` inside `SetState` (`:223-321`) | **DONE**: `UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat state -> %s"), *UEnum::GetValueAsString(NewState));`, emitted immediately after `StateTimer`/`FlashlightExposureTimer` are reset and before `PlayStateVoiceCue()`. `S17` asserts it |
| **G-2** | neither terminal state is logged | `GrandpaNightGameMode.cpp:183-200` (`FinishNight`) | `UE_LOG` with `bSurvived`; also add a `bool bNightSurvived` member and a `BlueprintPure IsNightSurvived()`, because `IsNightOver()` is set for **both** outcomes (`:185`) and cannot tell a win from a loss |
| **G-3** | `OnCutsceneFinished` is unobservable | `GNShotDirector.h:189` | add a native `DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FGNShotFinished, FName, CutsceneName)` broadcast beside the Blueprint event at `.cpp:227` |
| **G-4** | the audio mix never follows the AI | `GNThreat.cpp:6` includes `GNAudioDirector.h` and calls nothing in it | in `SetState`, after `PlayStateVoiceCue`, resolve the GameInstance subsystem and call `MirrorThreatState(NewState)` — the wrapper already exists at `GNAudioDirector.h:252-255` and the five values are pinned equal by `static_assert` at `:99-104` |
| **G-5** | no battery, so the flashlight is infinite | `GNCharacter.h` — one `Batter` hit in the whole module and it is prose at `GNSubtitleWidget.h:147` | `float FlashlightCharge` + `FlashlightDrainPerSecond` + `GetFlashlightBatteryNormalized()`, then flip `UGNUIStatics::IsBatteryDataAvailable()` to read that member instead of returning `false` (`GNUIStatics.cpp:141-147`) |
| **G-6** | the subtitle widget has no programmatic handle, so row X1 has nothing to toggle | `GNVoiceSubsystem.h:167` — `SubtitleWidget` is a private `UPROPERTY` | add `UFUNCTION(BlueprintPure) UGNSubtitleWidget* GetSubtitleWidget() const;`. It is a one-line getter and it is what `GetAllWidgetsOfClass` has to guess at today |
| **G-7** | `bPauseAllowed` is unset on the GameMode, so no menu can freeze the world | `GrandpaNightGameMode` (`ui_spec` B-5) | `bPauseAllowed = true;` in the constructor, next to `DefaultPawnClass` (`:16`) |
| **G-8** | no peek, no `E`, no hide volume | `GNCharacter.h:51-62` documents the `Space` collision | out of scope for a verification harness — filed as `ui_spec` N-4 |

`G-2` and `G-4` are the remaining high-value pair: one line each, they unlock
two currently-unprovable requirements, and `G-4` additionally fixes a live audio
bug (the mix is stuck on whatever the last `gn.audio.state` console command set,
because nothing in the module calls `MirrorThreatState` — re-verified after the
parallel lane: `GNThreat.cpp:6` still includes `GNAudioDirector.h` and still
calls nothing in it). `G-1` is already closed, see the table row.

---

## 8. The order to fix things in

1. **V-0** — enable `PythonScriptPlugin`. Nothing else can be measured until this
   lands. One `.uproject` line. **Do this first or the rest is theory.**
2. **Run it as-is** and keep the RESULT block. Two `FAIL`s are expected by design
   (S21; S17 was on that list until 09:27 — see the note at the top of §6) and the
   block is the baseline every later run is diffed against.
3. **`S13` / `S03`** — the navmesh and the placed threat. Until Grandpa moves,
   S14–S16 and S19 are all vacuous, because they all presuppose a threat that can
   path. Fix the level, not the harness.
4. **`G-2`** — one `UE_LOG` in `FinishNight`, plus a `bNightSurvived` member.
   It is the last permanent red line, and the member is what lets a menu tell a
   win from a loss at all. (`G-1` is done; nothing to do here.)
5. **`G-4`** — the audio mirror. One call in `SetState`.
6. **`S31`–`S34`** — fix whatever the struct round-trip reports. Cutscenes are the
   largest single block of unmet required evidence (3 cutscenes + TTS), and they
   are code-complete; only the authoring is missing.
7. **`B-1`** — delete `DefaultEngine.ini:360` and `:370`. Two lines, and after
   them `S37`'s `preset_effective` becomes `0` and `enable_after_selecting_tsr`
   becomes honest.
8. **`G-6` + `G-7`**, then the UMG lane: with the widget handle and
   `bPauseAllowed`, S51 and the pause/menu rows stop being `SKIP`.
9. **`G-5`** last. It is a gameplay feature, not a verification gap, and nothing
   else in the list is blocked by it.
10. **Manual-only items** stay manual: S30 (pixels), S42 (window resize), S48
    (frame times), and the RU/EN screenshot pair. Give them a slot in the manual
    PIE pass rather than trying to automate them — the project's own rule is that
    a viewport screenshot is not a HUD verification
    (`ui_spec_2026-09-27.md` §6).

---

## 9. What the harness deliberately does NOT claim

* **It does not fake a keypress.** The F/Ctrl/C/Shift/Space → handler path is
  asserted **structurally** (S04 reads the live IMC) and **behaviourally** (the
  setters), but a synthetic key never enters a PIE viewport from editor Python —
  `SlateInspector` sends to the editor window, not the game one. The remaining
  gap is one line of manual work: press the seven keys in PIE and watch S04's
  list match what you pressed.
* **It does not measure a frame budget.** S48 is a `SKIP` with `stat unit` and
  `stat gpu` named, and the RT-on/off and DLSS-on/off comparison is a *rendered
  pair of screenshots plus those two numbers*, not a number this script invents.
* **It does not read pixels.** S29 proves a file exists; S30 is the honest `SKIP`
  for whether the subtitle is legible, with the file name printed so the human
  knows exactly what to open.
* **It does not treat the log as a cvar oracle.** Every cvar verdict comes from
  `UKismetSystemLibrary::GetConsoleVariableIntValue` on the live registry. The
  log is used only for lines that exist **only** in the log
  (`[GNVoice] Playing`, `[GNShot] START/SHOT/STOP`, `[GNLog]`, the DLSS capability
  line, the Reflex hook lines) — never to decide a cvar's value, per
  `Research/FOR_RESEARCHER.md` REFUTED-1.

---

## 10. Verification of the deliverables themselves

| Check | Result |
|---|---|
| `python -m pyflakes verify_loop.py` | clean, exit 0 |
| `ast.parse` | OK, 2 778 lines |
| every `unreal.*` symbol used | 39, each traced to a declaration (script header) |
| stage ids unique | 49 literal + 3 generated (`S32`/`S33`/`S34`) = 52, no collisions |
| session table references resolve | yes, verified by AST walk |
| `Parser::ParseFile` on `verify_loop.ps1` | OK, 1 183 tokens |
| the `.ps1` tally + exit-code logic | dry-run against a synthetic RESULT block: `stages=4 pass=2 fail=1 skip=1`, `unexpected=none`, `would exit 1` |
| the harness run itself | **NOT RUN.** V-0 is unmet, and this lane may not touch the editor, `Content/`, `Config/` or the build. |

Everything in §4 that reads as a fact about the project was read out of the
files this pass: `Source/GrandpaNight/*` in full, `Config/DefaultEngine.ini`,
`Config/DefaultGame.ini`, `Audio/Voice/subtitles.json` (22 entries, 44 WAVs on
disk), `Audio/Generated/` (49 WAVs), `Content/` (72 `.uasset`, 2 `.umap`, no
widget Blueprint, no LevelSequence), `Research/ui_spec_2026-09-27.md`,
`Research/sequencer_event_track_workaround.md`,
`_staging/rebuild_and_launch.ps1`, and the installed engine headers and
`PythonScriptPlugin`/`EditorPythonExecuter` sources for every engine-side
signature quoted in the script header.
