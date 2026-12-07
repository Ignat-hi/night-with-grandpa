# RV02 — fresh-eyes review of `GNGameUserSettings.cpp` / `.h`

Read-only lane. Date 2026-12-06. Project: `E:\GNight` (UE 5.9 Preview 2). Engine authority:
`E:\fortnite\UE_5.9\Engine\Source`. Plugin authority: `Plugins\DLSS` (v8.8.0-SL2.14.1).

Files read in full this session: `Source\GrandpaNight\GNGameUserSettings.cpp` (3661 lines) and
`Source\GrandpaNight\GNGameUserSettings.h` (1966 lines). Every `file:line` below was re-read
from disk in this session; nothing is inherited from a brief or a prior report.

No build, no editor, no PIE and no packaged run were performed (lane contract). Runtime
consequences below are derived from the engine and project source; they are marked CERTAIN
where the code chain is unambiguous, not where a log was seen.

## Summary

| ID | Severity | Finding | Confidence |
|---|---|---|---|
| RV02-01 | HIGH | Fresh profile / settings-version bump turns DLSS **off** at first boot (`SetToDefaults` latches ownership inside `ValidateSettings`) | CERTAIN |
| RV02-02 | HIGH | A persisted AA or RR choice is **not applied** at launch; the menu reports it as if it were | CERTAIN |
| RV02-03 | MEDIUM | `ApplyQualityTier` verifies the `sg.*` level **before** anything applies it: false mismatch warning + false refusal on every tier change | CERTAIN |
| RV02-04 | MEDIUM | Low tier's documented "GI off" is overwritten by the nested `ApplyGraphicsSettings` at equal priority | CERTAIN |
| RV02-05 | MEDIUM | Toggling Ray Reconstruction on a non-DLSS AA row silently disables DLSS, records nothing, row still says On | CERTAIN |
| RV02-06 | MEDIUM | Header's DLSS decision block still says `r.NGX.DLSS.Preset=0`; the writer pins 12 and forbids 0 | CERTAIN |
| RV02-07 | LOW | `MusicLoudnessDb` is `UPROPERTY(Config)` but missing from `SetToDefaults` | CERTAIN |
| RV02-08 | LOW | HDR calibration commit lands on `Trim`, not `Done`; `Done` is unreachable via Advance/Commit | CERTAIN |
| RV02-09 | LOW | `NoteAudioTierMiss`'s refusal never reaches `UnappliedCVarNames` from the playback path | CERTAIN |
| RV02-10 | LOW | False factual claims / stale pointers in comments ("XTTS", wrong ini line numbers, "UE 5.8") | CERTAIN |

---

## RV02-01 — HIGH — A fresh profile (or a settings-version bump) turns DLSS OFF at first boot

**Evidence chain (all read this session):**

1. `UGameEngine::Init` runs `GetGameUserSettings()->LoadSettings();` then
   `GetGameUserSettings()->ApplyNonResolutionSettings();` — `GameEngine.cpp:1252-1253`.
2. The project override calls `Super::ApplyNonResolutionSettings();` first —
   `GNGameUserSettings.cpp:2419`.
3. The base implementation begins with `ValidateSettings();` — `GameUserSettings.cpp:516`.
4. With no user ini (fresh install), `Version` is 0: it is declared `uint32 Version;` with no
   initializer (`GameUserSettings.h:527-528`), and the engine's shipped
   `Engine\Config\BaseGameUserSettings.ini` contains no `Version` key (checked this session).
   `IsVersionValid()` is therefore false (`GameUserSettings.cpp:337-340`), and
   `ValidateSettings` calls the **virtual** `SetToDefaults()` — `GameUserSettings.cpp:452-461`.
5. The project override sets `AAMode = EGN_AAMode::TSR` and `bGNDLSSSurfaceOwned = true` —
   `GNGameUserSettings.cpp:2477`, `:2529`. Its own comment at `:2527-2528` claims
   *"A player who never touches the menu is unaffected: nothing latches, so the project
   default still stands."* That is the premise this path falsifies.
6. Control returns to the outer override, which then calls `ApplyGraphicsSettings()` —
   `GNGameUserSettings.cpp:2420`. Because the latch is now true:
   - `AAWritePriority = ECVF_SetByCode` — `:1255-1257`;
   - `r.AntiAliasingMethod=4` is written — `:1318-1321`;
   - `TryApplyDLSSUpscaler(TSR, 0x0E)` takes the non-DLSS path and writes
     `r.NGX.DLSS.Enable=0` — `:1145`;
   - the RR block computes `bDLSSRROn = bRayReconstruction && bDLSSModeSelected && …` =
     false and writes `r.NGX.DLSS.DenoiserMode=0` — `:1496-1501`.
7. The shipped ini default (`Config/DefaultEngine.ini:485` Enable=1, `:502` DenoiserMode=1)
   sits at `ECVF_SetBySystemSettingsIni` (0x05) and loses to 0x0E — `ConsoleManager.cpp:280`
   (`NewPri >= OldPri`, so the higher priority wins).

**Failure scenario.** A brand-new player — or any profile whose
`UE_GAMEUSERSETTINGS_VERSION` was bumped — launches the game and gets TSR with DLSS Super
Resolution and Ray Reconstruction **off**, although the project ships them on. The menu then
shows TSR, which is honest at that instant, so there is no visible error and no refusal line.
The dev box does not reproduce it because `Saved\Config\WindowsEditor\GameUserSettings.ini:16`
and `:57` already carry `Version=5`.

**Test that would confirm it.** In a packaged build (or the editor), rename/delete the user
`GameUserSettings.ini`, launch, and read `r.NGX.DLSS.Enable` and `r.NGX.DLSS.DenoiserMode`
after boot. Current code should yield 0 / 0. Not executed this session (read-only lane).

**Confidence:** CERTAIN for the code chain; the only unexecuted step is the fresh-profile run.

---

## RV02-02 — HIGH — A persisted AA or RR choice is not applied at launch; the menu reports it as if it were

**Evidence:**

- `AAMode` and `bRayReconstruction` are `UPROPERTY(Config)` —
  `GNGameUserSettings.h:1350-1354`.
- The ownership latch is deliberately transient — `GNGameUserSettings.h:1909-1914`
  ("every launch starts with the project default in force again").
- With the latch false, `ApplyGraphicsSettings` skips the AA method write —
  `GNGameUserSettings.cpp:1318-1321` — and skips the entire RR block — `:1492-1502`.
- The only setters that latch are reached from the menu row handler —
  `GNGameUserSettings.cpp:1732-1741`, called at `GNMenuSystem.cpp:2418` and `:2425`.
- The shipped ini pins the runtime state: `Config/DefaultEngine.ini:391`
  (`r.AntiAliasingMethod=4`), `:485` (`r.NGX.DLSS.Enable=1`), `:500` (RR preset 6),
  `:502` (`r.NGX.DLSS.DenoiserMode=1`).
- The menu builds the AA row from `Settings->GetAAMode()` — `GNMenuSystem.cpp:2033-2034` —
  and the RR row from `Settings->IsRayReconstructionEnabled()` — `:2062`.

**Failure scenario.** The player selects TAA (or Off) and turns Ray Reconstruction Off, quits,
and relaunches. The boot apply runs with `bGNDLSSSurfaceOwned == false`, so no AA method and no
denoiser write happen; the ini's TSR + DLSS-SR + RR run. The settings page then displays TAA /
Off and RR Off, because it reads the persisted fields, not the live cvars. The player's choice
is silently lost at every launch until they re-select the row (which latches the flag again for
that session only). A fresh install has the opposite symptom — see RV02-01 — so the two
failure modes meet at the same latch.

**Confidence:** CERTAIN.

---

## RV02-03 — MEDIUM — `ApplyQualityTier` verifies the `sg.*` level before anything applies it

**Evidence:**

- `SetOverallScalabilityLevel(OverallLevel)` — `GNGameUserSettings.cpp:1598` — only mutates the
  struct: `ScalabilityQuality.SetFromSingleQualityLevel(Value);` —
  `GameUserSettings.cpp:972-975`.
- The only call that pushes the struct is
  `Scalability::SetQualityLevels(ScalabilityQuality)` inside
  `UGameUserSettings::ApplyNonResolutionSettings`, and only when
  `GEngine->IsInitialized()` — `GameUserSettings.cpp:546-552`.
- The read-back is `GetAppliedScalabilityLevel()` — `GNGameUserSettings.cpp:1604-1612` — which
  reads the live `sg.ViewDistanceQuality` from the registry — `:948-975`.
- `ApplyQualityTier` never calls `Super::ApplyNonResolutionSettings`; it calls
  `ApplyGraphicsSettings()` (`:1699`), which writes cvars but never pushes
  `ScalabilityQuality`. The push happens later, when the menu's `ApplyAndSaveSettings()`
  reaches `Settings->ApplySettings(false)` — `GNMenuSystem.cpp:2384`, `:2500`, `:2745`.

**Failure scenario.** Changing Reference (level 2) to Ultra (level 3) in the menu:
`GetAppliedScalabilityLevel()` still reads the live level 2, so the function logs
*"tier 3 requested scalability level 3 but level 2 is in force. Either the level was clamped or
a DefaultScalability.ini key was dropped for lacking ECVF_Scalability."* and calls
`GNNoteUnapplied("sg.*")`. The immediately following `ApplySettings` resets the staging array
and pushes the level, so the delivered settings are correct — the warning is a false positive
on every legitimate tier change, and the `sg.*` refusal is real only for the instant between
the two calls. The check is structurally incapable of detecting a genuine `sg.*` drop, because
the drop (if any) can only happen in the push that comes afterwards.

A standalone call is legal — `ApplyQualityTier()` is `UFUNCTION(BlueprintCallable)` at
`GNGameUserSettings.h:552-553` — and applies no `sg.*` level at all: it sets the struct,
reports the mismatch, and returns.

**Confidence:** CERTAIN.

---

## RV02-04 — MEDIUM — The Low tier's documented "GI off" is overwritten by the nested `ApplyGraphicsSettings`

**Evidence:**

- Low branch writes `r.DynamicGlobalIlluminationMethod=0` and
  `r.Lumen.HardwareRayTracing=0` at `ECVF_SetByGameSetting` —
  `GNGameUserSettings.cpp:1628-1632`. `SetGNCVarInt` defaults to `bVerify = true`
  (`:635`), so the write is read back and logs success.
- The branch then calls `ApplyGraphicsSettings()` — `:1699` — whose GI switch writes
  `r.DynamicGlobalIlluminationMethod=1` for **every** `EGN_GIMode` — `:1344-1372`.
- `EGN_GIMode` has no `Off` member — `GNGameUserSettings.h:43-51`.
- Equal-priority writes are allowed and the later one wins —
  `ConsoleManager.cpp:275-312` (`bRet = NewPri >= OldPri`).

**Failure scenario.** Selecting Low writes GI off, verifies it, and then the nested call
immediately turns Lumen back on at the same 0x03 priority. The no-RT floor still runs Lumen
(software at best), not "GI off" as the enum doc states (`GNGameUserSettings.h:184-186`) and as
the branch comment claims (`GNGameUserSettings.cpp:1629-1630`). The same equal-priority
overwrite applies to the branch's `r.Lumen.HardwareRayTracing=0` and AA write (`:1639-1640`).

**Confidence:** CERTAIN.

---

## RV02-05 — MEDIUM — Toggling Ray Reconstruction on a non-DLSS AA row silently disables DLSS

**Evidence:**

- The RR row is selectable when `IsRayReconstructionAvailable()` and the RT hardware probe
  pass — `GNMenuSystem.cpp:2059-2078`. The gate does not look at the AA row.
- `SetRayReconstruction` sets the field and latches DLSS ownership —
  `GNGameUserSettings.cpp:1736-1742`.
- On the next apply, the AA row (e.g. TSR) takes the non-DLSS path and writes
  `r.NGX.DLSS.Enable=0` at 0x0E — `:1145`.
- The RR block computes `bDLSSRROn = bRayReconstruction && bDLSSModeSelected &&
  IsRayReconstructionAvailable()` — `:1496` — which is false, and writes
  `r.NGX.DLSS.DenoiserMode=0` with `bVerify = false` — `:1501` — so no refusal is recorded.
- The row keeps displaying `IsRayReconstructionEnabled()` — `GNMenuSystem.cpp:2062` — which
  returns the persisted `bRayReconstruction`.

**Failure scenario.** On the dev box (RTX 3070, DLSS plugin present), a player leaves AA at
TSR and turns Ray Reconstruction On. Apply writes DLSS Enable=0 at 0x0E (the ini's 0x05
loses), writes DenoiserMode=0, and records nothing. The row now says On, DLSS SR is off, and
the player has no message. The same click also destroys the shipped DLSS default for the
session, because `SetRayReconstruction` is what latched ownership.

**Confidence:** CERTAIN.

---

## RV02-06 — MEDIUM — Header's DLSS decision block still specifies `r.NGX.DLSS.Preset=0`

**Evidence:**

- `GNGameUserSettings.h:94-116` — "DECISION 2026-09-26 — THE SIX DLSS ROWS ARE ONE ROW …
  every one of them now writes the same thing: `r.NGX.DLSS.Enable=1` with
  `r.NGX.DLSS.Preset=0` (Default)" and the whole "Why preset 0 and not a forced K/L/M"
  argument.
- The writer does the opposite: `constexpr int32 GN_DLSSPresetSR_L = 12;` —
  `GNGameUserSettings.cpp:1065` — a "DO NOT DELETE THIS WRITE … restoring 0 here … is a
  silent regression back to 38-for-38 Default(0)" block — `:1053-1064` — and the write at
  `:1169-1171`.

**Failure scenario.** A future author reads the header (the first document a reader sees) and
"restores" preset 0, reintroducing the measured Default(0) regression the cpp block exists to
prevent. Runtime is correct today; the defect is that the two halves of the same file
prescribe opposite values.

**Confidence:** CERTAIN.

---

## RV02-07 — LOW — `MusicLoudnessDb` is missing from `SetToDefaults`

**Evidence:**

- `MusicLoudnessDb` is `UPROPERTY(Config, …)` — `GNGameUserSettings.h:1504-1505`.
- `SetToDefaults` re-asserts every other config property it owns: GI/reflections/shadows/AA/RR
  (`GNGameUserSettings.cpp:2474-2478`), Nanite (`:2487`), FrameGen (`:2493`), Reflex
  (`:2501`), tier (`:2502`), the HDR fields (`:2503-2514`), `MasterLoudnessDb` (`:2533`),
  `AudioQuality` (`:2546`) — and never `MusicLoudnessDb`.
- The function's own doctrine says *"every Config property this class owns is re-asserted
  here, so a property added without a matching line silently survives 'Restore Defaults'"* —
  `GNGameUserSettings.cpp:2480-2482` (repeated at `:2495-2496`, `:2504-2511`).
- Reachable via the engine: `ValidateSettings` calls the virtual `SetToDefaults` on a version
  wipe (`GameUserSettings.cpp:461`) and `UnrealEngine.cpp:17354` calls it on the reset path.
  No project menu caller exists today.

**Failure scenario.** A restore/reset resets the master loudness and the audio tier but leaves
the music trim where the player had it — the exact bug class the FrameGen comment
(`GNGameUserSettings.cpp:2488-2493`) records as previously shipped. Impact is currently low
because the project has no Restore Defaults UI; a Blueprint call or an engine reset reaches it.

**Confidence:** CERTAIN (omission).

---

## RV02-08 — LOW — HDR calibration commit lands on `Trim`, not `Done`

**Evidence:**

- `AdvanceHDROutputCalibrationStep` saturates at `GetLastHDROutputCalibrationStep()` —
  `GNGameUserSettings.cpp:3043-3046`.
- `CommitHDROutputCalibration` assigns `HDROutputCalibrationStep =
  GetLastHDROutputCalibrationStep();` — `:3059`.
- `GetLastHDROutputCalibrationStep` returns `Trim` and its own comment says *"Done is the
  terminal state a commit lands in"* — `:3088-3093`.
- The enum doc says `Done` = *"Every step recorded. Commit persists; there is nothing further
  to decide."* — `GNGameUserSettings.h:431-432`.

**Failure scenario.** A widget or test that waits for `Done` after pressing Apply never sees
it: the observable post-commit step is `Trim`. Either the assignment or the two comments is
wrong; they cannot both be right.

**Confidence:** CERTAIN.

---

## RV02-09 — LOW — `NoteAudioTierMiss`'s refusal never reaches `UnappliedCVarNames` from playback

**Evidence:**

- The header promises *"Every call also goes into UnappliedCVarNames(), so the menu's existing
  'requested but not applied' line reports the audio tier"* —
  `GNGameUserSettings.h:1812-1822`.
- `NoteAudioTierMiss` only calls `GNNoteUnapplied` and logs — `GNGameUserSettings.cpp:3469-3482`.
- `GNNoteUnapplied` writes the file-static staging array — `:574-578`; the array is reset at
  depth 0 by `GNBeginApplyVerification` — `:581-587`; the member `UnappliedCVarNames` is
  assigned only by the outermost `GNEndApplyVerification` — `:601-611`.
- `ResolveAudioTierWave` is `UFUNCTION(BlueprintCallable)` — `GNGameUserSettings.h:1809-1810` —
  and runs per cue during playback (`GNGameUserSettings.cpp:3484-3565`;
  `ApplyAudioQualityToComponent` `:3621-3628`), outside any apply pass.

**Failure scenario.** A runtime tier miss records into the static staging array; the next
apply's depth-0 reset wipes it before any end-of-pass can publish it, so the menu never shows
it. Latent today: no C++ caller of `ResolveAudioTierWave`/`ApplyAudioQualityToComponent` exists
in the project; Blueprint callers would hit it.

**Confidence:** CERTAIN.

---

## RV02-10 — LOW — False factual claims and stale pointers in comments

**Evidence:**

- "44 XTTS voice lines" at `GNGameUserSettings.h:1513` and `GNGameUserSettings.cpp:3495`.
  The project record is VoxCPM2, not XTTS — `AGENTS.md` §4/§6, `docs/topic/known-false-claims.md`
  §33.
- `GNGameUserSettings.cpp:1226-1228` cites `DefaultEngine.ini:324`, `:360`, `:370` for the
  `r.AntiAliasingMethod`/`r.NGX.DLSS.Enable`/`r.NGX.DLSS.Preset` pins. The pins measured this
  session are at `Config/DefaultEngine.ini:391`, `:485`, `:495`.
- `GNGameUserSettings.cpp:1484` cites `DefaultEngine.ini:418` for the `r.NGX.DLSS.DenoiserMode`
  pin; the real line is `:502`.
- `GNGameUserSettings.cpp:1263` says "UE 5.8"; the project targets UE 5.9 Preview 2.

**Failure scenario.** None at runtime. A future author re-verifying a claim against the quoted
line either confirms a falsehood or burns a round — the "pointer that reads as evidence"
failure mode the project's own truth passes document. The XTTS claim is the same class of
false provenance the project has already retracted in `known-false-claims.md`.

**Confidence:** CERTAIN.

---

## Verified correct / not findings

These were checked and cleared; they are listed so the next reader does not redo them:

- **DLSS preset values.** SR preset L = 12 is correct (`GNGameUserSettings.cpp:1065`,
  `:1171`; `Plugins/DLSS/Source/DLSS/Public/DLSSSettings.h`, `EDLSSPreset::L = 12`).
  RR preset F = 6 is correct (`Config/DefaultEngine.ini:500`,
  `EDLSSRRPreset::F = 6`), and the class deliberately does not write the RR preset —
  documented at `Config/DefaultEngine.ini:479-484` and `GNGameUserSettings.cpp:1075-1084`.
- **Precedence ladder.** 0x03 (`ECVF_SetByGameSetting`) < 0x05
  (`ECVF_SetBySystemSettingsIni`) < 0x0E (`ECVF_SetByCode`), with equal priority allowed and
  the later write winning — `ConsoleManager.cpp:275-312`. The comments' central argument is
  correct, and `bGNDLSSSurfaceOwned` implements the escalation it describes.
- **`SetGNCVarInt` / `SetGNCVarFloat`.** Read-only refusal, readback verification, and
  staging via `GNNoteUnapplied` are implemented correctly — `GNGameUserSettings.cpp:635-734`.
- **The outer verification pass.** `ApplyNonResolutionSettings` brackets all sub-applies
  (`GNGameUserSettings.cpp:2417-2461`), and the depth counter/reset/publish logic
  (`:581-611`) matches the comments; sub-pass refusals are no longer clobbered.
- **Audio loudness at boot.** `UEngine::Init` calls `InitializeAudioDeviceManager()` —
  `UnrealEngine.cpp:2594`, implementation `:4250-4257` — and `UGameEngine::Init` calls
  `UEngine::Init` (`GameEngine.cpp:1235`) before the settings block (`:1253`), so
  `ApplyMasterLoudness` does find a main audio device at boot. The "no audio device" branch is
  for commandlets/servers, not the game.
- **`r.MegaLights.EnableForProject` is writable** — `MegaLights.cpp:28-33`,
  `ECVF_RenderThreadSafe` only — so the tier writes at `GNGameUserSettings.cpp:1635/:1647/:1654/:1664/:1673`
  are legal.
- **Scalability push is enabled by default.** `bEnableScalabilitySettings = true` —
  `GameUserSettings.h:625` — so the `Super::ApplyNonResolutionSettings` push is live once
  `GEngine->IsInitialized()` is true.
- **Audio channel counts are not handled by this file.** It handles loudness (master/music)
  and the audio asset tier; there is no channel-count logic here to review.

## Coverage and limits

**Examined:** both lane files in full; engine `GameUserSettings.cpp` (`SetToDefaults`,
`ValidateSettings`, `IsVersionValid`, `ApplyNonResolutionSettings`, `LoadSettings`,
`SetOverallScalabilityLevel`), `GameEngine.cpp` (init ordering, `bIsInitialized`),
`UnrealEngine.cpp` (audio device init, reset path), `Scalability.cpp`
(`SetFromSingleQualityLevel`, `LoadState`), `ConsoleManager.cpp` (`CanChange`),
`MegaLights.cpp` (cvar flags); plugin `DLSSSettings.h` and `DLSSUpscaler.cpp` (cvar names and
preset enums); `Config/DefaultEngine.ini` `[SystemSettings]`; and the menu call sites in
`GNMenuSystem.cpp` (row build, row commit, `ApplyAndSaveSettings`).

**Not covered:** no build, editor, PIE or packaged run (read-only lane); no LSP run (read-only
lane); Blueprint assets that may call the BlueprintCallable setters were not inspected; the
FSR path is dormant on this build (no FSR plugin), so `TryApplyFSRUpscaler` was read but not
exercised; engine `SetToDefaults` callers beyond `GameUserSettings.cpp:461` and
`UnrealEngine.cpp:17354` were not exhaustively audited; device-profile priority (0x07) was not
re-measured — the findings depend only on the 0x03/0x05/0x0E chain. RV02-01 and RV02-02 are
proposed with concrete fresh-profile / relaunch tests but were not executed.
