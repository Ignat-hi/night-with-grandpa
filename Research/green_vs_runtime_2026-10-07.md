# Green at test time vs true at runtime — five fences

> Lane W15-2, 2026-10-07. READ-ONLY analysis; no edits, no build, no editor, no PIE were run by
> this lane. **Every `file:line` below was re-read from disk in this session** — project source
> under `E:\GNight\Source`, engine source under `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`
> (which IS present on this machine; the standing "engine source absent" note in AGENTS.md is
> stale). Log claims were counted with `[System.IO.File]::ReadAllLines` + `Select-String`,
> never `Measure-Object -Line` / `.Matches.Count`.
>
> Suite state the fences sit against, measured this session from the log, not inherited:
> `_staging\testrun_w14_nullrhi.log` (2026-10-07 04:01) = **232 Success / 1 Fail**, the one
> Fail being the standing intentional red
> `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`. There is
> **no** `testrun_w14_rhi.log` on disk. The brief's 228/228 + 234/234 pair is from an earlier
> run; the W14 lane's own receipt (`_staging\w14_RECEIPT.md`) explicitly declines to restate
> it. Nothing below depends on the difference.
>
> **Two of the five briefed premises were already stale when measured.** Fence 3's
> "`cut_tracks=0` on every asset" and fence 5's "the ladder is test-only" are both refuted by
> receipts post-dating the claims. They are fenced below at their *current* certainty.

---

## Fence 1 — HDR nits calibration: routed at runtime, opened only in tests, HDR branch structurally dead on this machine

**The claim as inherited:** `GNNitCalibration` has a route, fixed insets, and scrolls; the
calibration screen is reachable and the HDR branch exists.

**What is verified this session:**

- The route IS runtime-wired. `GrandpaNightGameMode.cpp:717`
  `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());` — the only caller
  of the setter, with the reason in its own comment at `:706-716`. The settings page adds the
  row at `GNMenuWidget.cpp:2258` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary);`
  and dispatch reaches `OpenNitsCalibration()` via `GNMenuSystem.cpp:860-863`.
- PIE logs carry the class-set line: `_staging\w9_pie2.txt:3264`
  `[GNLog] menu calibration class set valid=1` (and 20+ sibling logs).
- **But `menu calibration opened` (the `OpenNitsCalibration` success line at
  `GNMenuSystem.cpp:1121`, which also prints `hdr-branch=%d`) appears in ZERO logs** across
  `_staging\` and `Saved\Logs\` (this session, recursive `Select-String`). The screen has only
  ever been opened by automation: the six tests in `GNNitCalibrationWidgetTests.cpp`
  (`LaysOutItsTree`, `TreeIsBuiltIdempotently`, `ButtonsGreyUntilActive`,
  `StepLabelsComeFromTheEnum`, `HDRGateDistinguishesItsTwoReasons`,
  `MeasureFailsCleanlyOutsideAWindow`).
- The HDR branch cannot run here, and this is **policy plus hardware, measured twice**:
  - Policy: `r.AllowHDR` is `ECVF_ReadOnly` default 0 — re-read this session at
    `RenderCore.cpp:321-327` (`TAutoConsoleVariable<int32> CVarAllowHDR( TEXT("r.AllowHDR"), 0, … ECVF_ReadOnly)`).
    A recursive grep of `E:\GNight\Config` for `AllowHDR` returns **zero hits**, so
    `IsHDRAllowed()` (`RenderCore.cpp:438-462`) is false; the widget's policy gate is
    `GNNitCalibration.cpp:631-646` (`return !IsHDRAllowed();`). The only override is the
    command line: `-hdr` / `-nohdr` at `RenderCore.cpp:442-459`.
  - Hardware: the display gate is `GRHISupportsHDROutput`, assigned from
    `DXGI_COLOR_SPACE_RGB_FULL_G2084_NONE_P2020` — re-read this session at
    `WindowsD3D12Device.cpp:594` and `:636`. The claim "two 1920x1080 panels, BOTH report HDR
    unsupported" is a **source comment** (`GNNitCalibration.h:22`). ⛔ **No log on disk
    records a live display verdict** — the only `GRHISupportsHDROutput` hits in any log are
    the test *name* `HDRGateDistinguishesItsTwoReasons` being listed. The hardware half is
    code-path-verified but log-unverified.

**Test-only vs runtime:** the route, insets, scroll and SDR wizard are **test-covered and
runtime-reachable but never runtime-opened**. The HDR branch is **never covered anywhere at
runtime on this machine** — policy gate returns first, and even `-hdr` cannot manufacture a
G2084-capable panel.

**Next decisive probe (engine lane):** PIE → Settings → activate the NitsCalibration row →
capture `menu calibration opened hdr-branch=0`, then complete a full 4-step SDR pass and
confirm persistence. That converts "reachable" from code-reading to receipt. Separately, log
`GRHISupportsHDROutput` once at boot so the two-panels claim stops living in a comment. The
HDR branch proper needs an HDR-capable display attached — an owner/hardware decision, not a
code task.

---

## Fence 2 — `GNGameUserSettings` (`6e8b2c5`): the aggregation fix compiles and is suite-green; no night has ever applied a setting

**The claim as inherited:** the five independent verification passes were bracketed into one
outer pass, so one keypress = one Apply = one honest verdict.

**What is verified this session:**

- The fix is in the source: `GNGameUserSettings.cpp:2330` `ApplyNonResolutionSettings()` with
  the single outer bracket at `:2393` (`GNBeginApplyVerification();`) / `:2437`
  (`GNEndApplyVerification(*this);`), and the full defect derivation in the comment block
  `:2332-2392`.
- ⛔ The commit's own message states the change was **"SYNTAX-REVIEWED ONLY — no UBT and no
  editor ran"** at commit time (`git show 6e8b2c5`). It has since been compiled and run green
  by later suites (through `testrun_w14_nullrhi.log`, 10-07), so "uncompiled" is no longer
  true — but the *birth* of the fix was unverified, and that is worth knowing.
- Test coverage of the apply path exists only at one level down: `GNReflexRowTests.cpp`
  calls `Settings->ApplyGraphicsSettings()` directly (`:698`,`:709`,`:718`,`:726`,`:734`,
  `:741`,`:768`,`:791`). **No test drives `ApplyNonResolutionSettings()` itself** — the
  engine hook a real Apply goes through — and no test asserts the aggregated
  `DidLastApplyTakeEffect()` verdict across the five sub-passes (grep over
  `Source\GrandpaNight\Tests` for `ApplyNonResolutionSettings|bLastApplyVerified|
  UnappliedCVarNames|GNBeginApplyVerification`: zero assertion hits).
- Runtime receipt: **none.** The menu's apply line is `[GNLog] menu setting row=%s value=%d
  applied=1` (`GNMenuSystem.cpp:2267`), guarded by `DidLastApplyTakeEffect()` at `:2261`.
  This session's recursive grep: `menu setting row` appears **only in automation logs**
  (`testrun_w10_nullrhi.log` etc., e.g. `row=GlobalIllumination value=0 applied=1`) and in
  **zero PIE/soak/night logs**. The refusal sibling `apply-did-not-take-effect`
  (`GNMenuSystem.cpp:2263`) is likewise absent from every PIE log.

**Test-only vs runtime:** "one Apply reports one accumulated verdict" is proven at the
sub-apply level by direct calls in tests. That a **player's keypress during a night** applies
and persists settings through this path has never been observed — no PIE night contains an
apply, a refusal, or a settings-driven cvar change.

**Next decisive probe (engine lane):** PIE → pause → Settings → toggle one row (e.g.
GlobalIllumination) → expect `menu setting row=GlobalIllumination value=N applied=1` in the
PIE log plus a `LogRowCVarEffect` line with `changed=1`; quit, relaunch PIE, read the cvar
back to prove persistence, and screenshot before/after for the visual. Bonus: force one
refusal (a row whose cvar is `ECVF_ReadOnly` on this config) and capture
`apply-did-not-take-effect` at runtime — the fix's whole point is that this line now tells
the truth.

---

## Fence 3 — chase/cutscene camera content: ⛔ the briefed premise is STALE — camera cuts are authored AND runtime-proven; the dead path is the shot list

**The claim as inherited (from the brief):** "every asset loads with `cut_tracks=0`; the GT
shot-list path is implemented but uncalled."

**Measured this session — the first half is refuted twice over:**

- **Suite, latest run:** `_staging\testrun_w14_nullrhi.log` (10-07 04:01),
  `CameraCutsAreBound` = **Success**, printing for all three assets:
  `scene=ok tracks=1 cut_tracks=1 (root-list only=0) event_tracks=1 counted_cuts=1`.
  The historical `cut_tracks=0` was **two stacked defects, both now closed**: (a) a
  measurement defect — the counter walked `Scene->GetTracks()`, which by engine design never
  holds the camera cut track (it lives in `UMovieScene::CameraCutTrack`), corrected in the
  test at `GNCutsceneEndpointTests.cpp:329-333` to read `Scene->GetCameraCutTrack()`; and
  (b) missing content — since re-authored by `_staging\build\author_cutscenes.py`, with a
  framing gate (`_staging\w14_RECEIPT.md`: CS_02 framewise in-frame 301/301, worst off-axis
  5.08°, margin +12.62°).
- **Runtime, all three levels, PIE:** the ViewTarget leaves the pawn for a
  `CineCameraActor` during each cutscene and returns after:
  - `CS_01_Gate` / `L_ParkNight`: `_staging\w5_camcut_L_ParkNight_054040.log.copy`
    (10-05 00:41) — `VERDICT {"CAMERA_CUT_TOOK_VIEW_TARGET": true, "samples": 62,
    "cine_frames": 26, "pawn_frames": 36}` and
    `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=7 engine_bound=0`.
  - `CS_02_Factory` / `L_FactoryNight`: `_staging\camcut_L_FactoryNight_031925.log`
    (10-04 22:20) — same verdict `true` (29 cine / 39 pawn) and
    `FINISHED cutscene='CS_02_Factory' mirrored_events=7`.
  - `CS_03_Dawn` / `L_HomeDawn`: `_staging\w7_camcut_L_HomeDawn_081227.log.copy`
    (10-06 03:13) — `vt=CineCameraActor` ×32 vs `vt=GNCharacter` ×23 samples and
    `FINISHED cutscene='CS_03_Dawn' mirrored_events=7`.
  So `mirrored_events=6` (a dropped t=0 key, the input lock) is also superseded: all three
  now mirror **7 of 7**.
- ⚠ Minor honesty note: the factory/park verdict JSONs carry `"errors": 1` (and the factory
  log repeats the verdict line with a rising error count — probe write retries, not product
  errors). The verdict itself is consistent across all samples.

**What remains TRUE from the brief:** the **`AGNShotDirectorActor` shot-list path is
implemented and uncalled.** `PlayCutscene(FName)` is declared at `GNShotDirector.h:161` and
defined at `GNShotDirector.cpp:139`; a this-session grep for `->PlayCutscene(` /
`.PlayCutscene(` across `Source\` returns exactly those two lines and no caller. The
Sequencer path does not use it, so the whole `FGNShot` camera list (transform + FOV) is dead
code by disuse — and the chase beats (CHASE_1/CHASE_2) have **no** camera content at all;
they run first-person on the pawn by design, with `expectedState=` being a logged field, not
a command.

**Test-only vs runtime:** the Sequencer camera cuts are now a **runtime state** (proven on
all three maps in PIE), not a content hope. The shot list is the inverse: implemented,
test-adjacent, never executed anywhere.

**Next decisive probe (engine lane):** an owner decision on the shot-list path — wire
`PlayCutscene` to a beat (it is the only implemented route to *chase* camera content) or
delete it as dead code. If wired: PIE, call it, assert the ViewTarget resolves to its
spawnable shot actor and the framing matches `GDD.md:225-227`'s prose. Until then, do not
cite the shot list as existing functionality.

---

## Fence 4 — eye flicker: the pass band was proven at `EyeEmissive 0.80`; the shipped 4.0 saturates, and every earlier run photographed a stopped clock

**The claim as inherited:** criterion 1 (`(max−min)/mean`, band 0.15–0.45) is IN BAND with
the clock running.

**What is verified this session:**

- The clock defect is real and structural: `MaterialExpressionTime.h:18-20` —
  `bIgnorePause:1` has **no initializer** (so it is false), and its own comment reads "This
  time continues advancing regardless of whether the game is paused." PIE boots paused behind
  the front end, so `GetTimeSeconds()` sat at exactly 0.0 across all 30 samples of every
  pre-10-04 run (`eyes_flicker_time_verdict_2026-10-04.md:161-163`). Criterion 1 measured
  **0.02–0.05 (FAIL) with the clock stopped** and **0.261–0.31 (PASS) with it running**,
  three runs each side, same level, same instrument (`:79-90`).
- ⛔ **But the PASS was measured at `EyeEmissive = 0.80`, not the shipped value.** The
  shipped `GN_Face.uasset` is byte-exact at `EyeEmissive = 4.0` — re-hashed this session:
  21 187 B, SHA256 `9108D87D026D00AD…`, matching the verdict file's recorded revert
  (`9108D87D…`). At 4.0 the eye reads `coreMax = 251` with `clipped_px = 1` on **30/30**
  samples (`:96-98`).
- **The eye-emissive-vs-saturation relationship, stated explicitly:** the breath is a
  *multiplier* window (`FlickerMin/Max` ≈ 0.55–1.45) on `EyeEmissive`, so the emissive
  radiance swings over `[EyeEmissive × 0.55, EyeEmissive × 1.45]`. At `EyeEmissive = 4.0`
  that is **2.20–5.80**, and both extremes land in the filmic tonemapper's shoulder and
  quantize to the **same** white (251/255) — the swing survives as ≤1 clipped pixel and no
  breath can be visible in the render *even with the clock running*. At `0.80` the window is
  **0.44–1.16**, `box_max` drops to 198.3, `clipped_px = 0` on all 30 samples, and the swing
  survives as the measured 26–31% luminance span. **Saturation destroys the signal before
  any criterion can see it; the in-band green certifies a value the game does not ship.**
- The proposed shipped value (`EyeEmissive = 0.575`, from the Filmic-curve solve in
  `emissive_headroom_plan_2026-10-04.md`) is recorded as **an owner decision, not applied** —
  `GN_Face` is reverted and untouched.

**Test-only vs runtime:** "the flicker chain breathes" is true at runtime **only at a
non-shipped emissive**. At the shipped 4.0 the criterion cannot meaningfully fail (the mean
is pinned), and the player sees a constant blown-white eye. The paused-clock hazard is also
not fenced by any test — nothing asserts `GetTimeSeconds() > 0` in a capture fixture.

**Next decisive probe (engine lane, after owner ruling):** apply the ruled `EyeEmissive`
(0.575 or 0.80) through the known-good two-line script, cold-verify via
`get_material_default_scalar_parameter_value`, then re-run the flicker measurement at the
**shipped** value with the clock running and require **both** criterion 1 in band **and**
`clipped_px = 0` on 30/30. Add an automation guard that fails any capture fixture where
`GetTimeSeconds() == 0`, so no future lane photographs a paused game.

---

## Fence 5 — `GNThreat` escalation ladder and anims: ⛔ no longer test-only since `993471b` — but every runtime promotion on record was script-driven

**The claim as inherited:** `WalkStalksAndSprintCharges` drives the handler; an unattended
PIE night emits nothing because the only `ReportNoiseEvent` sites are player actions and
every promotion is loudness-gated.

**The loudness-gate inputs, re-read this session:**

- Emission (all three sites are **player actions on `AGNCharacter`**, nothing else in the
  module emits):
  - footstep — `GNCharacter.cpp:2018` `UAISense_Hearing::ReportNoiseEvent(GetWorld(),
    GetActorLocation(), Loudness, this);` with `Loudness` = walk `0.55`
    (`GNCharacter.h:1196` `FootstepNoiseLoudness`), crouch `0.55 × 0.45 = 0.2475`
    (`GNCharacter.cpp:1952-1953`), sprint `0.55 × 3.0 = 1.65` (`:1989-1991`,
    `GNCharacter.h:862` `SprintNoiseLoudnessMultiplier`);
  - jump landing — `GNCharacter.cpp:813` `MakeNoiseForAI(LandingNoiseLoudness, …)` = `0.9`
    (`GNCharacter.h:1221`), funnelled through the second raw site at `GNCharacter.cpp:2023`;
  - dying flashlight — `GNCharacter.cpp:1930` `MakeNoiseForAI(DyingFlashlightNoiseLoudness,
    …)` = `0.35` (`GNCharacter.h:820`).
  The threat emits nothing itself — `GNVerbDriver.cpp:1532`: "ReportNoiseEvent of its own:
  every noise is emitted by AGNCharacter itself".
- Delivery (engine): `AISense_Hearing.cpp:164-165` hands `FAIStimulus(*this, ClampedLoudness,
  …)` to the listener, so `Stimulus.Strength` IS the emitted loudness; the sense first
  distance-gates at `AISense_Hearing.cpp:147` (`DistToSoundSquared > HearingRangeSq ×
  Square(ClampedLoudness)` → `continue`) and affiliation-gates at `:157`.
- Promotion: `GNThreat.cpp:1786-1788` — `bLoudEnoughToCharge = bChargeOnLoudNoise &&
  LastNoiseLoudness >= ChargeHearingThreshold`, `bLoudEnoughToStalk = LastNoiseLoudness >=
  StalkHearingThreshold`; thresholds `GNThreat.h:51` (`0.3f`), `:67` (`0.75f`), `:76`
  (`bChargeOnLoudNoise = true`).

**Why an unattended night never exercises them:** no verb → no `ReportNoiseEvent` →
`OnPerceptionUpdated` (`GNThreat.cpp:1759`) never fires → the gates are never evaluated. That
half of the brief is **still exactly true**.

**But the other half — "the ladder is test-only" — is refuted, in two steps:**

1. **The root cause of the historical silence was found and fixed.** A default-constructed
   `FAISenseAffiliationFilter` has all three detect flags false — re-read this session at
   `AIPerceptionTypes.h` (`uint32 bDetectEnemies : 1 = false;` / `bDetectNeutrals : 1 =
   false;` / `bDetectFriendlies : 1 = false;`), `ShouldSenseTeam` returns false for
   `AffiliationFlags == 0`, and the digested hearing properties read the flags from the sense
   *config* (`AISense_Hearing.cpp:42`). So the engine dropped every noise event before the
   handler. Commit **`993471b`** ("The ladder was dead because a struct member nobody set
   defaults to false") now sets all three flags at `GNThreat.cpp:911-913` **and** `:1382-1384`.
2. **Runtime receipts post-fix (all PIE, all script-driven):**
   `_staging\pie_L_ParkNight_204938.log.copy` (10-04 15:50) logs a verb-driver jump landing
   (`verbdriver beat=0 verb=jump … noise_loudness=0.9000`) immediately followed by
   `[GNLog] threat state -> Charge` and
   `threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Charge' looping=1 … mode=1` — a live
   promotion **through the real hearing pipeline**, with the Charge anim resolving. Stalk
   appears in `_staging\pie_L_TowerNight_205717.log.copy:3362`, more Charges in
   `_staging\pie_L_HomeDawn_212753.log:3363` (10-05) and `_staging\pie_w9reverb_045626.log`
   (10-05). Since 10-04, logs record all four anims live: Idle ×3476, Walk ×1431,
   Charge ×179, Grab ×11 `threat anim play` lines (this session's count over post-10-04
   `_staging` logs).
   The test itself (`GNThreatPerceptionTests.cpp:294-295`) still drives the private handler
   with a synthesised stimulus — its own comment says so at `:318-320` — so the *test* proves
   the gate arithmetic; the *PIE receipts* prove the pipeline.

**Test-only vs runtime:** gate arithmetic = test-proven. Pipeline + promotions + all four
anims = **runtime-proven, but 100% of that proof is the verb driver pressing scripted
inputs**. An *unattended* night is still silent by construction, and **no human has ever
played a night** — so "the ladder works against organic player behaviour" is the one claim
that remains unevidenced.

**Next decisive probe (engine lane):** two runs, logged side by side — (a) one full
*unattended* night with an explicit expectation line (zero `threat state ->` transitions is
the CORRECT outcome there, not a defect); (b) one human-played night with walk/sprint/crouch
jumps near the threat, expecting `threat state -> Stalk` on a walk and `-> Charge` on a
sprint or landing, each followed by the matching `threat anim play` line. (b) is the only
remaining gap between "the ladder runs" and "the ladder runs for a player".

---

## One-paragraph summary for the next reader

Green means different things per claim. Fence 1: runtime-reachable, never runtime-opened,
HDR branch hardware-blocked. Fence 2: suite-green, never applied in a night. Fence 3: the
briefed hole is **closed** (authored + PIE-proven on all three maps, 7/7 mirrored); the real
dead path is the shot list. Fence 4: green at a non-shipped emissive; the shipped 4.0
saturates the breath away, owner decision pending. Fence 5: the affiliation fix made the
ladder live; every receipt is scripted, none organic. **Quote this file's log lines, not the
claims it replaces.**
