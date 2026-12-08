# W10a — first UE 5.9 runtime verification pack (one editor lane)

Status when written: 2026-12-07 ~13:20 local, HEAD `b0cb55e` + uncommitted E1 cloth asset.
Owner of this brief: the orchestrator. This file is the launch brief for the editor lane.

## Preconditions (do not start if any fails)
1. The lint gate is GREEN on HEAD and one gated Editor build has printed `Result: Succeeded`
   (`.buildfix/build-msvc.ps1`, no `-SkipLint`). Cite the log line in the receipt.
2. No other lane is editing `Source/`, `Config/` or `Content/` — the editor holds the Live
   Coding mutex; a mid-session source edit is a build that fails in 0.95 s with zero errors.
3. `Get-Process UnrealEditor -ErrorAction SilentlyContinue` is empty before launch (kill → wait
   → verify, never launch over a zombie).
4. Every command bounded; long boot polled with a deadline; log via `-abslog`.

## Launch
`E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe "E:\GNight\NightWithGrandpa.uproject" -unattended -abslog=<path>`
- Full-RHI boot is ~9 min on this machine (E1 receipt measured it; `-nullrhi` boots in ~35 s but
  cannot render, so the render checks below need RHI).
- Start the Python work through `-ExecutePythonScript=` only AFTER the editor is up (MCP `unreal`
  on 127.0.0.1:8000 may connect once the editor is running; if it does not connect, use
  `-ExecutePythonScript` with `write_through=True` prints, as E1 proved).
- The UE 5.9 Target Upgrade modal is gated by `-unattended` — do not omit it.

## Checks, in order (each needs a log line or a committed frame)

### A. Four levels load, map asserted THREE ways
For each of `L_ParkNight`, `L_FactoryNight`, `L_TowerNight`, `L_HomeDawn`:
`get_current_level()`, the engine's `LogPlayLevel: … UEDPIE_0_<Name>` line, and a literal
`World->GetMapName()` print. `EditorStartupMap` is the park — every script boots there unless it
loads explicitly (trap 7). Load ONCE per run; do not swap worlds back and forth in a callback
(`World Memory Leaks` killed an earlier run).

### B. Navmesh, live on 5.9
- Park: project a 21×21 grid (441 samples) with an EXPLICIT `query_extent` (a zero extent matches
  nothing — trap 6); report on-mesh count, adjacency, island count. 5.8 baseline 441/441, 840/840,
  ISLANDS=1. Authored agent is 44/196 (`DefaultEngine.ini:936`); `showdebug navigation` as the
  acceptance step if a pawn can be possessed.
- Home: 418/441 on-mesh at z=0.0 (5.8 baseline). Tower: bake line + coverage/islands (both
  UNVERIFIED today; the recorded bake band disagrees with the floor).
- A bake line alone is not coverage; a `line_trace_single` result is not usable (broken in 5.8,
  returns null at 0/5 in a known-good park) — re-probe on 5.9 before trusting it either way.

### C. One full 360 s PIE night on L_ParkNight, real pawn
Acceptance: `player=` at the authored start (not `(0,0,0)`; `PlayerStart_0` at
`(2100,-2100,200)` is the operative pick), `night survived … event=OnNightSurvived` at
`elapsed_s≈360`, both chase beats resolve with `contact` logged, `cutscene endpoint FINISHED
cutscene='CS_01_Gate' mirrored_events>0`, no `FindPlayerStart: PATHS NOT DEFINED` and no
`Couldn't spawn Pawn`. Record every `threat state ->` transition; Stalk on real input is still
unproven and this is the run that can prove it (walk steps emit 0.55, sprint 1.65).

### D. Audio/voice in PIE
`music bed clip=… started=1`, at least one `voice play id=… audio_s=…`, subtitle drift < 1 ms
(the manifest test bounds it). `played=1` is a log field, not a human listen — mark the human
listen as still owed (W12).

### E. Renders — native `Read` gate, three questions each
Capture: main menu, settings scrolled to the bottom (Back visible), one HUD frame during the
night (clock legible), the loading screen. Save under `Research/evidence/` (committed) or
`_staging/shots/` (scratch). For each PNG answer: (1) does it render, (2) can the player leave it,
(3) can the player read it. A render nobody committed did not happen.
- Auto-exposure: `CaptureViewport` renders one frame before the eye adapts; a dark scene reads as
  pure black. Do not report brightness from a single frame (CAPTURE_EXPOSURE_ARTIFACT).

### F. RHI suite population (separate launch, after the editor closes)
`_staging\run_suite.ps1 -Tag <name>` with RHI up; count from the copy (the engine holds `-abslog`
open after death — a swallowed throw becomes 0-from-null). Expect 270+render tests found; the
`-nullrhi` population is 270/269/1 and the two counts are NEVER paired.

### G. Cook + pak + shipped-exe smoke (build slot, after F)
One cook, one pak, launch the packaged exe, play a night to `OnNightSurvived` or a known outcome,
screenshot the menu. The last Shipping binary predates `a4edfc3` — a fresh Shipping of HEAD is
owed separately.

## Receipt
`_staging/roadmap/w10a_5_9_runtime_receipt.md` — a table: check, command, evidence (full
`filename.log:LINE` + exact text, both from this session), verdict. Anything not measured is
`UNVERIFIED`, not "probably fine". Do not quote a count from one population with a delta from the
other. No commits without owner say-so.

## Hard rules
- ONE editor lane; it owns the editor OR the build, never both in the same wave.
- Kill → build → relaunch. Never build with the editor open.
- No source edits during this session (Live Coding mutex; a mid-session edit also makes every
  measurement describe a tree that no longer exists).
- Bounded commands only: launch detached with `-abslog`, poll the log with a deadline.
