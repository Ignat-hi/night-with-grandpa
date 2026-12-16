# GAP-19 attempt 11 — forensics and driver patch (w24 lane L2)

Date: 2026-12-10/11. Branch `main`, HEAD `b8efc36` (uncommitted w24 wave).
Inputs (read, never modified):
- attempt 11: `_staging/roadmap/w24/gap19/gap19_pie_result.json` (started 2026-12-10 23:17:45,
  finished 23:29:54, verdict `INSTRUMENT FAILED`, counts PASS 5 / FAIL 1 / VOID 5) and its log
  copy `_staging/roadmap/w24/gap19/gap19_pie_20261210-233009.log.copy` (777 082 B).
- attempt 10: `_staging/roadmap/w24/gap19/gap19_pie_result_attempt10.json` (started 22:56:54,
  finished 23:02:59, same counts) and `gap19_pie_20261210-230310.log.copy`.
- driver before patch: `_staging/roadmap/w24/gap19/gap19_pie_driver.py` (mtime Dec 10 23:16;
  attempt 11 was run WITH change 19's `wait_navmesh_ready` and change 20's log-timestamp
  silence measurement; attempt 10 was run WITHOUT them — attempt 10's log has zero `NAVREADY`
  lines and its M7B FAIL used the poll clock).
- matrix: `_staging/roadmap/w23/w23_gap19_matrix.md` (sections 8, 9, 11, 15).
- engine: `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\Kismet\KismetSystemLibrary.h`;
  product: `Source/GrandpaNight/GNThreat.cpp`, `Source/GrandpaNight/GNDifficultyProfile.cpp`.

All line numbers below were read this session. “json:” = the arm's run in the result JSON.

---

## 1. NAVREADY — 360 s timeout with `last_err=None`

**Symptom.** `NAVREADY waiting 0..349s for the navmesh build (last_err=None)` at
`gap19_pie_20261210-233009.log.copy:3694-3721`, then
`NAVREADY navmesh NOT ready after 360s (last_err=None) -- arms that need a projected floor will
VOID` at `:3722` (18:23:51).

**Mechanism (not a blocked game thread, not a wrong world).**
- `wait_navmesh_ready` (driver pre-patch :397-447) is a generator: every poll ends with
  `yield from C.wait(0.5)`, which yields once per engine tick
  (`_staging/roadmap/w10a/w10a_common.py:362-366`). The editor tick loop kept running — the
  log keeps receiving real lines throughout the wait.
- It polls `floor_point(probe, …)` with `probe={"world": world}` (`world` from
  `C.wait_game_world` = the PIE world) on 16 bearings 700/1000 cm around `eye_of(threat)`,
  calling `unreal.NavigationSystemV1.project_point_to_navigation(world, point, None, None,
  extent)` (pre-patch :330-343). That is the right world and object; there is no separate
  `NavigationSystemV1` instance to look up (projection is a static on `unreal.NavigationSystemV1`).
- `last_err=None` was a **printing artefact**: when `project_point_to_navigation` returns null,
  `nav_project` returned the Python *string* `"None"` (pre-patch :337-338), and the log prints it
  with `%s`, identical to a Python `None`. It never meant "no exception was recorded" or "the
  attribute was missing" — it meant **every projection returned null (no nav polygon in extent)**,
  every 0.5 s for 360 s.

**Cause vs symptom.**
- The Recast bake in attempt 11 was **637.46 s**:
  `RebuildAll building NavData … agent radius 44.0.` at 18:17:42.436
  (`gap19_pie_20261210-233009.log.copy:3267`) →
  `FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 637.46s` at
  18:28:19.930 (`:5153`). Attempt 10's bake was 272.77 s (`gap19_pie_20261210-230310.log.copy:3267`
  → `:5124`). The 360 s gate of attempt 11 was shorter than the very bake it was waiting for.
- The 360 s timeout is a **cause** of the five VOIDs, not a symptom of a broken check: the gate
  returned `False`, the driver issued `gn.night.autoplay` anyway, session A ran 18:24:31–18:26:35
  while the navmesh had no polygons anywhere the arms projected (`M7C` :3899, `M6A` :3949,
  `M1` :4003/:4046/:4090), and by session B (18:26:40) projections started succeeding while the
  full bake was still running (`:4239`, `:4306`; build-complete only at :5153).
- Why attempt 10 seemed fine without NAVREADY: attempt 10's tiles happened to become usable
  around session A2 — projection succeeded at 17:59:48 and the real walk step fired at
  17:59:58.905 (`gap19_pie_20261210-230310.log.copy:4267`), 86 s before its `build time: 272.77s`
  line at 18:01:24 (:5124). Attempt 11's session B was *not* so lucky: at 18:26:54.345 the pawn's
  200 cm floor probe still read `nav snap refused reason=no-polygon-in-slab desired_z=118.0`
  (:4303) — partial tile readiness is not readiness (see §3).

**Patch.**
- `gap19_pie_driver.py:403-404` adds `NAV_BUILD_DONE` / `NAV_BUILD_START` log markers.
- `wait_navmesh_ready` (:407, default timeout `720.0`): reads the engine log from a `LogTail`
  mark; pre-scans the last 1 MiB to see if a bake is pending / already complete; waits for the
  `ProcessTileTasksAndGetUpdatedTiles build time` line, then requires a successful projection;
  logs `NAVREADY navmesh build COMPLETE after …`; when no bake is announced at all it falls back
  to the old projection probe with a 5 s grace. Timeout log now prints `last_err`, `build_done`,
  `bake_pending`.
- `run_session` call site (:2236-2238): timeout `360.0 → 720.0` (covers the measured 637.46 s
  bake with margin).
- `nav_project` (:338-343): null return now says
  `projection returned None (no nav polygon)` instead of `"None"`.

**Must be re-measured next PIE.** `NAVREADY navmesh build COMPLETE after Ns` appears before
autoplay, N < 720; then session A projections succeed; M0/M1/M6A/M7C/M5 all start on a complete
mesh.

---

## 2. M1 / M6A / M7C VOID with `placement: None`

**Symptom.** `M7C VERDICT VOID reason=w1_placement: None` (:3899),
`M6A VERDICT VOID reason=w1_placement: None` (:3949),
`M1 placement retry: start_d=700/850/1000 failed (placement: None)` (:4003/:4046/:4090),
`M1 VERDICT VOID reason=placement: None` (:4091). Same in attempt 10 (:3870, :3919,
:3974/:4016/:4061-4062).

**Root cause.** The same navmesh unavailability as §1, **not a separate geometry bug**: all three
arms depend on `floor_point_scan`/`floor_point` → `nav_project` → null polygon.
- M1 (`arm_m1` :1113) retries 700/850/1000 cm via `real_walk_sample` → `floor_point_scan`
  (:445-…) for 30 s per distance; in attempt 11 the three 30 s retries are visible at 18:25:35,
  18:26:05, 18:26:35 (:4003/:4046/:4090) — all returned `(None, "None")`.
- M7C (`arm_m7c`) and M6A (`arm_m6a`) fail on their single `w1` placement for the same reason.
- By 18:26:40–18:26:54 the same projection started working (M5 `meas_d=1145.2`, :4306), and by
  M2/M3 (18:27:09 onwards) the threat was on-mesh — the arms were never re-run after readiness.
- Matrix failure rule (`w23_gap19_matrix.md` §15): `INSTRUMENT FAILED if M0 or M1 is not PASS`;
  M1's VOID is what turned attempt 11's overall verdict into `INSTRUMENT FAILED` (json:
  `verdict`), same as attempt 10.

**Patch.** §1's gate + `nav_project` message. No arm assertion changed. (M1 is a positive
control and still must PASS on the real step; matrix §5 numbers untouched.)

**Must be re-measured next PIE.** M1 PASS on the first placement; M7C and M6A measured (not
VOID). Note the driver's session-A order `["M0","M7C","M6A","M1"]` (change 17) is unchanged.

---

## 3. M5 FAIL `walk_not_stalk`

**Symptom (attempt 11).** `M5 sample=0 start_d=1000 meas_d=1145.2 reach=1650.0
line_loudness=None live_loudness=0.4125 state_before=wander state_after=None heard=0
read_at=timeout -> FAIL` (:4306); `M5 VERDICT FAIL reason=walk_not_stalk` (:4307). JSON summary:
`line_present: false, loudness_ok: false, hear: 0, dist_ok: true`.

**Comparison with attempt 10 (M5 PASS).** Attempt 10 session A2: placement projection succeeded
(`meas_d=1001.6`), the real walk produced `chase noise gait=walk loudness=0.4125 sprintMult=3.00`
at 17:59:58.905 (`gap19_pie_20261210-230310.log.copy:4267`), `threat state -> Stalk` followed
(:4268 area), and M5 PASSed at :4280-4281. Same driver code path for M5: changes 19/20 (between
the two attempts) touched only NAVREADY and M7B's timestamp measurement; `real_walk_sample` /
`arm_m5` were not changed.

**Root cause — environment, not the product hearing model.** In attempt 11 session A2 the
navmesh was only partially baked. A projection landed (`meas_d=1145.2`) but the pawn's own
movement gate — floor probe 200 cm ahead
(`character floor probe ARMED … movement input is now gated on a floor 200.0cm ahead`) — refused:
`[GNLog] nav snap refused reason=no-polygon-in-slab desired_z=118.0 travel_z=0.0 snap_cm=200.0
folded=0` at 18:26:54.345 (:4303), 0.9 s before the M5 verdict. With movement input gated the
pawn never walked, so no walk footstep (and no `chase noise` line) was produced; the 2.0 s
read window expired (`read_at=timeout`), `state_after=None`, `heard=0`. The arm then fell through
to the single generic FAIL reason at pre-patch :1094 `walk_not_stalk` (`arm_m5` used that string
for **every** non-PASS, even when the noise line was absent).

**Verdict on the expectation.** The matrix's M5 pass bar (walk line present, loudness == live
walk ±1e-4, `300 ≤ D3 ≤ reach−100`, state Stalk within 1.0 s, no Charge) is correct and was met
in attempt 10. The driver's *classification* was wrong: a walk step that never happened because
the environment blocked player movement is a failed precondition (VOID), not a product hearing
verdict — the same contract the driver already uses for M7B's `no_sprint_step` (:1797 area).

**Patch.**
- `real_walk_sample` (:993): records pawn location before the move input (`pl0`, :1021) and
  `row["moved_cm"] = dxy(pl0, pl1)` after the read/line-retry window (:1082-1093). If there is no
  noise line, no promotion, and `moved_cm < 20.0`, returns `ok=False` with reason
  `no_walk_step (pawn moved X cm, line=none, heard=0, read_at=… -- movement gated by
  navmesh/floor probe, not a hearing verdict)` (:1094-1101). `arm_m5`'s existing
  `if not got["ok"]: return finish(res, "VOID", got["why"])` turns this into VOID.
  If the pawn *did* move but no line appeared, the row is kept and the arm still FAILs — a
  genuine "player walked, no noise" product defect is not excused.
- `arm_m5` (:1158-1188): prints/summarises `moved_cm`; FAIL reasons are now
  `no_chase_noise_line` when `line_loudness is None` vs `walk_not_stalk` otherwise. Pass bar
  unchanged. `arm_m1` print gains `moved=` (:1147).

**Must be re-measured next PIE.** With §1's gate, M5's walk step should fire and PASS as in
attempt 10 (line loudness 0.4125, D3 in bracket, Stalk). If `moved_cm` is high but no line, that
is a real product finding.

---

## 4. M7A VOID `no_post_expiry_request (retention unobservable without I-5)`

**Symptom.** Attempt 11 (:5409-5410) and attempt 10 (:5377-5378), identical:
`sense_early=1 sense_late=0 state_late=stalk request_after_expiry=0 w1_dev=None -> FAIL` then
`VERDICT VOID reason=no_post_expiry_request`. JSON summary: `early:true, late:false,
state_late:"stalk", request_dev:null, sense_half:true`.

**What the driver waits for.** Matrix §11 (`w23_gap19_matrix.md:411-429`): emit live walk at
nav-projected W1 ≈ 1000 cm → Stalk; sense present at +0.5 s, absent at +4.6 s; state still
`stalk` at +4.6 s; **at least one `threat move request state=Stalk … dest≈W1` (|dev| ≤ 150 cm)
after the +4.2 s mark**. Driver: after `emit` and sense early/late reads (0.5 + 4.1 s),
`idx_exp = len(LIVE.lines)`, then loops 10 s pumping `find_move_request(idx_exp, "stalk", w1,
150.0)` (pre-patch :1594-1611). In both attempts the search found nothing, and in fact **the
threat issued zero Stalk move requests at all in that window**.

**Root cause — a stale path from M6B starves the Stalk branch; the request was never issued.**
- Product: the Stalk branch calls `AIC->MoveToLocation(Destination, StalkAcceptanceRadius)` only
  while `bMoveIdle` is true (`GNThreat.cpp:2328-2337`), where
  `bMoveIdle = (PFC->GetStatus() == EPathFollowingStatus::Idle)` (`GNThreat.cpp:2253-2255`).
  "Commit to one spot, walk it, only picks a new one once arrived and gone idle" (:2324-2327).
  Stalk gives up at `StateTimer > StalkGiveUpTime` → Wander (`GNThreat.cpp:2613-2618`);
  Normal preset: `StalkGiveUpTimeSeconds 14.0`, `StalkSpeedCmPerSec 260.0`
  (`GNDifficultyProfile.cpp:117, 99`; the session logged `giveup=14.0 timeout=12.0`).
- Attempt 11 session E ran `M6B, M7A, M7B` in one PIE. M6B's Charge committed to the far corner:
  `threat move request state=Charge … dest=(5800,-5800,20) dist=7858cm` at 18:28:42.495
  (`gap19_pie_20261210-233009.log.copy:5364`); Charge timed out to Wander at 18:28:47.155
  (:5376) **with that 7858 cm path still active**. M7A's walk emission promoted Wander→Stalk
  18 ms later at 18:28:47.173 (:5383). From then to the 14.000 s give-up at 18:29:01.173 (:5404)
  the PathFollowing component stayed non-Idle on the stale Charge path, so the Stalk branch
  never issued a request. The stale path ended only at 18:29:10.652 with a fresh Wander request
  (`dest=(-368,2309,20) dist=9928cm`, :5418) — 9.5 s after the give-up.
- Attempt 10 measured the exact same pattern: Wander 18:01:52.099 (:5344) → M7A Stalk
  18:01:52.118 (:5351) → Wander 18:02:06.119 (:5372, 14.001 s) → VOID (:5377-5378). (Attempt 10
  M6B charge request is at :5350 area; same 7858-ish geometry is not needed to prove it.)
- Contrast: Stalk requests DO appear when the path ends inside the window — attempt 10 M2 logged
  `threat move request state=Stalk … dest=(2103,3578,20)` at 18:00:18.408 (:4519) and
  `dest=(2114,3600,20)` at 18:00:22.968 (:4543), 0.44 s / 0.75 s after the M2 Stalk promotions
  (:4515-4517 area; promotion at 18:00:17.969 / 18:00:22.217).
- So this is a **test-isolation artefact** (shared session state), not a failing product
  assertion about sense expiry: the sense halves both passed (`early=1 late=0 state_late=stalk`),
  and the move request was unobservable because `bMoveIdle` never became true before give-up.

**Patch.**
- `latest_wander_leg_dist()` (:1701-1711) and `wait_short_wander_leg(limit_cm=2000.0,
  timeout=120.0)` (:1714-1750): pumps LIVE and waits until the latest move request is a Wander
  leg with straight-line `dist ≤ 2000 cm`. 2000 cm at Stalk speed 260 cm/s = 7.7 s, leaving
  room for turns inside the 14 s give-up; timeout bounded 120 s, on timeout returns None and the
  arm proceeds as before (no verdict change).
- `arm_m7a` (:1769-1774): after `settle_wander` + `wait_heard_clear`, calls
  `wait_short_wander_leg` before projecting W1 (W1 must be re-projected after the wait because
  the threat moved).
- `run()` (:2520-2531): session E order becomes `["M7A", "M7B", "M6B"]`. Group membership is
  unchanged (matrix §15: Group E = M6b, M7a, M7b, one fresh PIE), only the order inside the
  fresh PIE moves — the same kind of change as driver change 17 for group A. With M7A first,
  the threat is on the fresh session's short Wander legs around SpawnAnchor (attempt 11:
  `dist=1543cm` at 18:28:25.095 (:5279 area) and `dist=3203cm` at 18:28:33.891) instead of
  inheriting M6B's far-corner Charge path. M7B follows M7A (M7A ends in Wander at give-up;
  M7B settles and waits for the chase gate as before). M6B is last; it starts with
  `settle_wander(18.0)` which lets M7B's ending Charge time out (12 s) to Wander before M6B's
  sprint.
- The pass bar and the `idx_exp` search (after +4.6 s, i.e. strictly after the matrix's +4.2 s
  mark) are unchanged — no assertion weakened.

**Must be re-measured next PIE.** M7A with a short Wander leg: expect the Stalk promotion, sense
early/late, state still stalk at +4.6 s, and at least one `state=Stalk` move request dest≈W1
after the +4.6 s mark (e.g. when the Wander leg completes and bMoveIdle turns true, or when the
threat reaches within 440 cm of W1 and re-issues). If none appears even on a short leg, the
`no_post_expiry_request` VOID stands and is then a real product observation (needs a product-side
reason: `GNProjectMoveDestination` failure or unexpected non-Idle status).

---

## 5. M4 VOID `trace_error: line_trace_single None; kismet: AttributeError: module 'unreal' has no attribute 'KismetSystemLibrary'`

**Symptom.** Attempt 11 :5133 and attempt 10 :5104 (identical text); attempt 8 had
`trace_error: unexpected return shape None` (`gap19_pie_20261210-214105.log.copy:4871`).

**Root cause — two driver mistakes about the UE 5.9 Python API.**
1. `unreal.KismetSystemLibrary` does not exist. Engine source:
   `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\Kismet\KismetSystemLibrary.h:101-102`:
   `UCLASS(meta=(ScriptName="SystemLibrary"), MinimalAPI)` / `class UKismetSystemLibrary :
   public UBlueprintFunctionLibrary` — the Python binding is `unreal.SystemLibrary` (the class
   the driver already called successfully on the line above). `LineTraceSingle` is the UFUNCTION
   at `:1270` with signature `(WorldContextObject, Start, End, TraceChannel, bTraceComplex,
   ActorsToIgnore, DrawDebugTrace, OutHit&, bIgnoreSelf, …)` — the 8 positional args the driver
   passes are valid.
2. Return shape. `unreal.SystemLibrary.line_trace_single` in this build returns a **bare
   `FHitResult` on a hit and `None` on a miss** — measured in this repo:
   `_staging/build/art_pass_factory_v2.py:2157-2192` ("MEASURED: this returns a bare HitResult on
   a hit and None on a miss -- NOT a (bool, HitResult) tuple") and
   `_staging/build/levelL_fix.py:27,86-100` (`hit = None` miss handling, `blocking_hit`).
   The pre-patch driver rejected any non-tuple as an error, so the first clear bearing (a valid
   `None` miss) turned into `trace_error` and VOIDed the whole arm before any 36-bearing scan.
   Attempt 8's `unexpected return shape None` is the same bug one step earlier.
- Channel: the old alias `unreal.TraceTypeQuery.TRACE_TYPE_QUERY1` is deprecated in favour of
  `ECC_VISIBILITY` (attempt 8 log carried the engine deprecation line); both map to the same
  visibility channel the matrix names (§8: "on the visibility channel (TRACE_TYPE_QUERY1)").

**Patch (`trace()`, :1318-1404).**
- Uses only `unreal.SystemLibrary.line_trace_single`; the nonexistent `KismetSystemLibrary`
  fallback is removed.
- Channel `getattr(unreal.TraceTypeQuery, "ECC_VISIBILITY")` with `TRACE_TYPE_QUERY1` fallback.
- `None` → `(False, None, None)` = clear miss.
- Bare `FHitResult` → `hit = bool(hr.blocking_hit)` (fallback `get_editor_property("blocking_hit")`)
  and actor from `get_actor()` → `hr.hit_actor` → `get_editor_property("hit_actor")`.
- Legacy `(bool, FHitResult)` tuple/list kept accepted.
- `arm_m4` is untouched: 36 bearings at 1000 cm, ignores threat+pawn, 5/5 blocked and 0/5 clear
  proof, 5 alternating pairs, all-heard under R-A.

**Must be re-measured next PIE.** With the visibility channel at eye height in the park, the
36-bearing scan should find both blocked and clear bearings (`M4 probe bearings=36 blocked=…
clear=…`), the 5/5 proof pass, and the 10-sample pair set run to a PASS or a real R-A refutation.
Whether the editor PIE world's line trace returns bare `FHitResult` or tuple in 5.9 is the one
thing the repo evidence (5.8-measured scripts) does not itself prove — the new code accepts both
and treats `None` as a miss, so it is settled by the first run.

---

## Summary table — all 11 arms, attempt 11 vs attempt 10

Attempt 11 JSON: `_staging/roadmap/w24/gap19/gap19_pie_result.json`; log
`_staging/roadmap/w24/gap19/gap19_pie_20261210-233009.log.copy` (“a11”).
Attempt 10 JSON: `_staging/roadmap/w24/gap19/gap19_pie_result_attempt10.json`; log
`gap19_pie_20261210-230310.log.copy` (“a10”).

| Arm | Attempt 11 | Evidence (a11) | Attempt 10 | Evidence (a10) | Driver delta |
|---|---|---|---|---|---|
| M0 | PASS | :3837 | PASS | :3807 | none |
| M7C | VOID `w1_placement: None` | :3899 | VOID `w1_placement: None` | :3870 | §1/§2 (navmesh not ready) |
| M6A | VOID `w1_placement: None` | :3949 | VOID `w1_placement: None` | :3919 | §1/§2 |
| M1 | VOID `placement: None` (700/850/1000) | :4003, :4046, :4090, :4091 | VOID `placement: None` | :3974, :4016, :4061-4062 | §1/§2 |
| M5 | FAIL `walk_not_stalk` (line None, heard 0, meas_d 1145.2) | :4306-4307, :4303 nav snap refused | PASS (line 0.4125, meas_d 1001.6) | :4267, :4280-4281 | §3 (blocked walk → VOID; reason split) |
| M2 | PASS (samples=8, mismatches=0) | :4618 | PASS (samples=8, mismatches=0) | :4589 | none |
| M3 | PASS (samples=8, mismatches=0) | :4926 | PASS (samples=8, mismatches=0) | :4897 | none |
| M4 | VOID `trace_error: line_trace_single None; kismet: AttributeError…` | :5133 | VOID same | :5104 | §5 (SystemLibrary shape fix) |
| M6A→M6B | PASS (s1/s2 charge, timeout_wander wander in 11.04 s) | :5382 | PASS (11.04 s) | :5350 | none |
| M6B | PASS | :5382 | PASS | :5350 | §4 order only (runs last now) |
| M7A | VOID `no_post_expiry_request` (early 1, late 0, state_late stalk, request 0) | :5383 Stalk, :5404 Wander 14.0 s, :5409-5410 | VOID same (early 1, late 0, stalk, request 0) | :5351 Stalk, :5372 Wander 14.0 s, :5377-5378 | §4 (short Wander leg; session E order M7A first) |
| M7B | PASS (silence 3.018 s log clock, beam dot 0.99994) | :5509 | FAIL `no_silence_commit` (silence 2.937 s **poll** clock) | :5480 | change 20 was already in driver for a11; no new patch |
| Total | PASS 5 / FAIL 1 / VOID 5, `INSTRUMENT FAILED` | json `verdict`, `counts` | PASS 5 / FAIL 1 / VOID 5, `INSTRUMENT FAILED` | same | |

Note: M7B's attempt-10 FAIL vs attempt-11 PASS is the already-landed change 20 (engine log
timestamps: `RX_LOG_TS`/`log_ts`, driver :82-100, used at :1781 and :1817+) measuring 3.018 s
instead of the 2.937 s poll delta against the 3.0 s window; it is not part of this patch.

---

## Driver patch list (all in `_staging/roadmap/w24/gap19/gap19_pie_driver.py`)

| # | Function | Post-patch lines | Change | Justification |
|---|---|---|---|---|
| 1 | `nav_project` | 338-343 | null projection error string `"None"` → `"projection returned None (no nav polygon)"` | §1: `last_err=None` / `placement: None` were the literal string; remove ambiguity |
| 2 | `NAV_BUILD_DONE` / `NAV_BUILD_START`, `wait_navmesh_ready` | 403-404, 407-505 | default timeout 720 s; readiness = Recast `build time` line from the engine log + successful projection; fallback probe with 5 s grace only when no bake is announced; richer timeout log | §1: bake measured 637.46 s (a11 :5153), 360 s gate expired at :3722; partial tiles broke pawn floor probe :4303 |
| 3 | `run_session` call site | 2236-2238 | `wait_navmesh_ready(world, threats0[0], 360.0)` → `720.0` | §1 |
| 4 | `trace` | 1318-1404 | only `unreal.SystemLibrary.line_trace_single`; `ECC_VISIBILITY` with `TRACE_TYPE_QUERY1` fallback; `None` = miss; bare `FHitResult` via `blocking_hit` + actor lookup; tuple shape accepted | §5: Python class is `SystemLibrary` (KismetSystemLibrary.h:101-102, :1270); bare-HitResult/None measured in `art_pass_factory_v2.py:2157-2192`, `levelL_fix.py:27,86-100` |
| 5 | `real_walk_sample` | 1021-1022, 1082-1101 | record `pl0`, `row["moved_cm"]`; no line + no promotion + moved < 20 cm → `ok=False`, `why="no_walk_step (…)";` returns VOID in M1/M5 | §3: attempt 11 M5 pawn was blocked by `nav snap refused` (:4303) and the arm reported FAIL `walk_not_stalk` (:4307); walk that moved but emitted no noise is still a FAIL |
| 6 | `arm_m1` / `arm_m5` | 1147; 1179-1188 | print/summary `moved_cm`; M5 FAIL reason split `no_chase_noise_line` vs `walk_not_stalk`; pass bars unchanged | §3 |
| 7 | `latest_wander_leg_dist`, `wait_short_wander_leg` | 1701-1750 | new helpers: wait (≤120 s) until latest logged Wander request `dist ≤ 2000 cm` | §4: Stalk request only when `bMoveIdle` (GNThreat.cpp:2328, 2254-2255); give-up 14 s, Stalk speed 260 cm/s (GNDifficultyProfile.cpp:117, 99) |
| 8 | `arm_m7a` | 1769-1774 | call `wait_short_wander_leg` before projecting W1 | §4: a11 :5364→:5383→:5404 (7858 cm stale Charge path), a10 :5351→:5372; contrast a10 :4519/:4543 |
| 9 | `run()` session E | 2520-2531 | `["M6B","M7A","M7B"]` → `["M7A","M7B","M6B"]` (group membership unchanged, matrix §15) | §4: M7A must not inherit M6B's far-corner Charge path |

Verification run this session:
```
python -m py_compile _staging/roadmap/w24/gap19/gap19_pie_driver.py   -> exit 0
```
(no driver, editor, build or test was launched.)

---

## UNVERIFIED / to settle in the next PIE attempt

1. **Why attempt 11's Recast bake took 637.46 s vs attempt 10's 272.77 s** — machine load or
   another editor lane's work is unmeasured; only the two build-time lines are facts.
2. **`unreal.SystemLibrary.line_trace_single` return shape in the 5.9 PIE editor world** —
   repo measurements are from 5.8-era scripts (bare `FHitResult` / `None`); the patch accepts
   bare struct, `(bool, FHitResult)` and `None`, but whether 36 bearings find ≥1 blocked and ≥1
   clear bearing (and the 5/5 proof) is unmeasured.
3. **Whether the 720 s NAVREADY gate sees the `build time` line in every run** — measured in
   attempts 9/10/11 as a single line before/around the bake end; if the log is rotated or the
   bake completed before the driver starts, the gate falls back to the old projection probe
   after a 5 s grace (not exercised by any log on disk).
4. **Whether M1, M6A, M7C, M5 now PASS on a complete navmesh in one run** — they passed
   individually in earlier attempts (M5 in a10 :4281; M1 passed in attempt 9 per driver
   docstring), but no single attempt has had all four succeed together since change 19.
5. **Whether M7A yields a post-expiry Stalk move request after the reorder** — the product
   logic says it will once a short Wander leg completes before the 14 s give-up; the alternative
   (no request even then) would be a product finding requiring investigation of
   `GNProjectMoveDestination` / PFC status. Neither is measured yet.
6. **Whether M6B still PASSes when run after M7B** — M6B's pass numbers do not depend on the
   threat being idle (state-only checks and its own `settle_wander(18 s)`); the ordering's
   effect on M6B's timing is reasoned from code, not measured.
7. **Whether M7B still passes immediately after M7A** — M7B re-places the player 1500 cm from
   the live threat and waits up to 150 s for the chase gate; interaction with M7A's leftover
   Stalk/Wander state was not executed.
