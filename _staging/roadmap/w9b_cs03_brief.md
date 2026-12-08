# W9b — CS_03 staged-hold seam launch brief

Status when written: 2026-12-07 ~14:15 local. HEAD `b0cb55e` + uncommitted E1 cloth asset,
21 lint include fixes, and the W9 DEFEND implementation (in flight when this brief was written).
Owner of this brief: the orchestrator.

## Preconditions (do not start until all true)
1. The DEFEND lane (`w9-defend`) has finished: its gated build printed `Result: Succeeded`
   and its suite receipt exists. Cite both in the receipt. **This lane MUST NOT run concurrently
   with it** — both touch `GNThreat.{h,cpp}` / `GrandpaNightGameMode.{h,cpp}`.
2. No other lane is editing `Source/`, `Config/`, `Content/`; no `UnrealEditor.exe` is running
   (Live Coding mutex → UBT fails in <1 s with zero compile errors; AGENTS §2.3).
3. You own ONLY: `Source/GrandpaNight/GNThreat.{h,cpp}`,
   `Source/GrandpaNight/GrandpaNightGameMode.{h,cpp}`,
   `Source/GrandpaNight/GNCutsceneEndpoint.cpp` (and its `.h` only if a declaration is needed),
   `Source/GrandpaNight/Tests/GNThreatPerceptionTests.cpp` (or a new
   `GNNThreatStagingTests.cpp`) and `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp`.
   Do not touch anything else.

## The spec
Implement design option A exactly as written in `_staging/roadmap/design_cs03.md` §3.2
(read it in full first, plus §3.1's four contract points and §3.3 risks). Summary:

- `AGNThreat::BeginStagedHold(const FVector& MarkLocation, float FaceYawDeg)` /
  `EndStagedHold()` / `IsStagedHold()` — public, beside `SetThreatEnabled`.
- **Pause, don't hide**: keep `bEnabled = true`; cloth/anim/mesh keep ticking. Deactivate
  perception, pause the move, `StopMovementImmediately()`, `PlayAnim(AnimWander, true)`
  (NOT `SetState(Wander)` — it early-outs when already Wander), teleport to the mark
  (`TeleportPhysics`), face `FaceYawDeg`.
- Tick guard at the top of `AGNThreat::Tick`: if staged → `Super::Tick`, re-pin
  location/rotation each tick (defeats gravity/step residuals), return. No movement/transition
  code runs.
- Clean release (`EndStagedHold`): clear flag, `Perception->Activate()`, `ResumeMove()`,
  `StateTimer = 0`, clear `bHasNoiseLocation` / `LastNoiseTime` (a pre-cut noise must not
  promote him on release), reset the wander hysteresis accumulators.
- `AGrandpaNightGameMode`: `StageThreatForCutscene(FName)` / `ReleaseStagedThreat()`; the one-row
  mark table `CS03StageMark(624.0f, 1197.0f, 348.2f)`, yaw `-50.8f`; log lines that carry
  `mark=`, `yaw=`, `applied=`, and a `reason=` on release.
- `AGNCutsceneEndpoint`: call the game-mode seam at four lifecycle points — after `Play()` is
  confirmed `IsPlaying()` and before `bPlaying = true`; in `StopCutscene()`; in the
  natural-finish branch of `Tick`; in `EndPlay`. Release must be idempotent.
- CS_03 is the only staged cutscene: the staging must be scoped to `CS_03_Dawn` (a cutscene-name
  check in the game mode), with a test proving another cutscene is not staged.

## Pointers are stale — re-derive them
Every `file:line` in design_cs03 is PRE-DEFEND (and mostly pre-5.9). Re-derive from the current
files before editing: `SetThreatEnabled`, `Tick`, `UpdateMovement` / `TransitionCheck`,
`PlayAnim`, `AnimWander`, `Perception` activation, `AIC->GetPathFollowingComponent()`,
`bHasNoiseLocation` / `LastNoiseTime`, the wander hysteresis accumulators, the endpoint's
`PlayCutsceneByName` / `StopCutscene()` / natural-finish / `EndPlay`, and the game mode's threat
projection (`Projected.Z + GetSimpleCollisionHalfHeight()`, `TeleportPhysics`). A pointer that
lands on a comment reads as confirmation — quote the line you rely on in the receipt.

## Tests (each must be proven fail-on-sabotage)
- `StagedHoldPinsTheMark` — after `BeginStagedHold`, tick several times; location/rotation never
  drift from the mark/yaw, and the state does not change.
- `StagedHoldSuspendsAndRestoresPerception` — perception is off while staged, back after release.
- `StagingIsScopedToCS03` — the game-mode seam stages only for `CS_03_Dawn`.
- `ReleasingRestoresWander` — after release, wander picks a fresh destination; a pre-cut noise
  recorded before staging does not promote him.
Sabotage procedure: revert the one mechanism each test guards (e.g. remove the tick guard,
skip `Perception->Activate()`, drop the cutscene-name check), show the exact red test line, then
restore and show green. A test that cannot fail on the old code is not a test.

## Build and suite (you own the build slot)
1. `.buildfix\build-msvc.ps1` — WITHOUT `-SkipLint`. The lint gate is a real preflight now; if it
   reports findings on your new code, fix them (no `-SkipLint`, no NOLINT).
2. `_staging\run_suite.ps1 -Tag w9cs03` — count from the log copy, never from a live handle; the
   tag is a label you choose; the filter quoting is carried by the script (trap 5b).
3. Expected: the existing 270-found population plus your new tests; the only red is the
   by-design chase-geometry test. If anything else goes red, fix the product — do not silence.

## Receipt
`_staging/roadmap/w9b_cs03_receipt.md`: the design points implemented (with current `file:line`
and the quoted line), the four tests and their sabotage evidence, build log lines
(`Result: Succeeded`), suite counts per population, and anything left `UNVERIFIED`. No commits,
no pushes, no `Content/` change, no editor, no cook.
