# w24 — GAP-19 certification status receipt (after the 11-attempt driver campaign)

**Written:** 2026-12-16 (lane L3). **Artifact under receipt:** attempt 11 of the GAP-19 PIE
driver campaign, `_staging/roadmap/w24/gap19/gap19_pie_result.json`, finished
**2026-12-10 23:29:54** (`$.finished`), log copy
`_staging/roadmap/w24/gap19/gap19_pie_20261210-233009.log.copy` (5 542 lines, sha256
`6c39624d…`). **Status: GAP-19 is NOT closed.** Top-level verdict is `INSTRUMENT FAILED`
(`$.verdict`): 5 PASS / 1 FAIL / 5 VOID across 11 arms.

Caveat from the lane brief: lane L2 is concurrently editing
`_staging/roadmap/w24/gap19/gap19_pie_driver.py`; this receipt cites that path only and does
not rely on or quote its contents. All values below are read from the attempt-11 JSON and
log copy as they stand on disk.

---

## 1. What GAP-19 is, the ruling, and what "certification" means

- **GAP-19 — Hearing occlusion/attenuation: design ruling owed** (`docs/ROADMAP.md:714`).
  The engine's `UAISense_Hearing` implements **no occlusion, no line trace, no distance curve
  and no falloff**; audible ⇔ `Distance <= HearingRange × Loudness`
  (`docs/ROADMAP.md:714`, quoting `Research/hearing_attenuation_probe_2026-10-06.md:7`,
  `:46-48`). `AGNThreat` uses the stock `UAISenseConfig_Hearing` with no project subclass.
- **Ruling (2026-12-10): R-A — keep the binary gate by design**
  (`docs/ROADMAP.md:714`; design `_staging/roadmap/w22/gap19_hearing_occlusion_design.md`
  §4 lines 293-313). Under R-A no occlusion trace code is added; the model is
  `distance(eye, noise) <= HearingRange * loudness` with no wall term and no falloff. R-B
  (handler-side `LineTraceTestByChannel`, drop semantics) is the recorded fallback.
- **What "certification" means under R-A:** the design's own closing sentence is *"what
  remains is certification, not code"* — **run the experiment matrix M0–M7 through the real
  `UAISense_Hearing::ReportNoiseEvent` path and record the measured model**
  (`docs/ROADMAP.md:714`; `_staging/roadmap/w22/gap19_hearing_occlusion_design.md:312-313`,
  §5 lines 391-511; `_staging/roadmap/w23/w23_gap19_matrix.md:3-12`). Every arm uses the real
  emission path, never `FGNThreatTestAccessor::ReportNoise`
  (`gap19_hearing_occlusion_design.md:393-397`). The matrix's aggregation rule is:
  `INSTRUMENT FAILED` if M0 or M1 is not PASS, or capability probes fail
  (`_staging/roadmap/w23/w23_gap19_matrix.md:515-519`); `PASS` only if every executed arm is
  PASS (`:520`); `PARTIAL` if only VOIDs remain (`:521-522`); `FAIL` if any arm FAILs (`:523-524`).
- **Pre-w24 register state:** `docs/ROADMAP.md:646-650` (carried UNVERIFIED list) recorded
  that the GAP-19 certification matrix was authored and executable but **NOT executed**, and
  that "nothing in GAP-19 is certified yet". That line is the state before this campaign; this
  receipt records the state after attempt 11.

---

## 2. Attempt-11 run metadata (JSON fields)

| field | value | JSON path |
|---|---|---|
| driver / version | `gap19_pie_driver` / `1` | `$.driver`, `$.version` |
| started / finished | `2026-12-10 23:17:45` / `2026-12-10 23:29:54` | `$.started`, `$.finished` |
| boot map | `L_ParkNight` | `$.boot_map` |
| log path / source | `E:\GNight\_staging\roadmap\w24\gap19\gap19_pie.log` / `env W10A_ABSLOG` | `$.log_path`, `$.log_source` |
| **verdict** | **`INSTRUMENT FAILED`** | `$.verdict` |
| **counts** | **PASS 5 · FAIL 1 · VOID 5 · PARTIAL 0** | `$.counts` |
| **heard_mode** | **`sense`** | `$.heard_mode` (also every session's `.heard_mode`) |
| **probe_api** | `state: "ok"`, `detail: "unreal.AISense_Hearing.report_noise_event"` | `$.probe_api` |
| **sense_api** | `state: "ok"`, `detail: "0 perceived at census"` | `$.sense_api` |
| **fatal** | **`null`** | `$.fatal` |
| sessions | 6 PIE sessions: `A`, `A2`, `B1`, `C1`, `D`, `E` | `$.sessions[*].tag` |
| session A error | `RuntimeError: M1 is not PASS -- instrument failed, stopping this session` | `$.sessions[0].error`, `.traceback` |

Every session asserted map `L_ParkNight` (`$.sessions[*].map.ok == true`, world
`/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight`), pawn `GNCharacter_0` at
`[0.0, -1000.0, 101.3]` with `dist_xy_from_start: 0.0` (`$.sessions[*].pawn`), and wrote
`chase_emits_lure` `true -> false` (`$.sessions[*].writes.session[0]`) so the beat lure does
not contaminate hearing arms. `render_pins` show `r.NGX.DLSS.Enable` 1 -> 0 at editor-pre-PIE
and 0 -> 0 in every PIE session (`$.render_pins`). `$.arms` is an object keyed by arm id
(`M0, M7C, M6A, M1, M5, M2, M3, M4, M6B, M7A, M7B`); `$.arm_verdicts` mirrors the verdicts.

Attempt-11 log markers confirming the run: driver start `:3541`, BOOT `:3542`, MAP PASS
`:3693`, session renderers `pie-A` `:3692`, `pie-A2` `:4211`, `pie-B1` `:4427`, `pie-C1`
`:4737`, `pie-D` `:5045`, `pie-E` `:5253`, final summary `:5529` (`GAP19 VERDICT: INSTRUMENT
FAILED arms=11 passed=5 failed=1 void=5 heard_mode=sense mismatches=0`), per-arm list
`:5530-5540`, DONE `ok=0` `:5541`.

---

## 3. Attempt-11 arm table (all 11 arms, verdicts from JSON)

| Arm | Session (JSON) | Verdict | Reason (JSON) | Key measured values (JSON path + log line) |
|---|---|---|---|---|
| **M0** | A | **PASS** | `""` | `fields: 28`, `missing: []`, gaits `crouch 0.18562500178813934 / walk 0.4125000238418579 / sprint 1.2375000715255737`, `gait_errors` all null, `ordered: true`, `composition: true`, `preset_ok: true`, preset hearing `4000.0` = live `threat.hearing_range "4000.0"` (`$.arms.M0.runs[0].summary`; log `:3836` `fields=28 missing=0 crouch=0.1856 walk=0.4125 sprint=1.2375 ordered=1 composition=1 preset_hearing=4000.0 live_hearing=4000.0 -> PASS`, `:3837`). |
| **M2** | B1 | **PASS** | `""` | `reach 1650.0000953674316`, `loudness 0.4125000238418579`, `kind walk`, `samples 8`, `scored 7`, `near 1`, `expected_heard 4`, `actual_heard 4`, `mismatches 0`, `bracket_lo 1`, `bracket_hi 1`, `heard_mode sense` (`$.arms.M2.runs[0].summary`). Samples: `meas_d 1550/1575/1600/1625` heard=1 → `state_after stalk`, `how sense:GNCharacter_0`; `1675` near=1 heard=0; `1700/1725/1750` heard=0 `state_after wander how=timeout` (`$.arms.M2.runs[0].samples[*]`; log `:4518`, `:4545`, `:4570`, `:4593`, `:4605`, `:4606`, `:4609`, `:4611`, SUMMARY `:4617`, VERDICT `:4618`). |
| **M3** | C1 | **PASS** | `""` | `reach 4950.000286102295`, `loudness 1.2375000715255737`, `kind sprint`, `samples 8`, `scored 7`, `near 1`, `expected_heard 3`, `actual_heard 3`, `mismatches 0`, `bracket_lo 1`, `bracket_hi 1`, `heard_mode sense` (`$.arms.M3.runs[0].summary`). Samples: `meas_d 4850/4875/4900/4925` heard=1 → `state_after charge`, `how sense:GNCharacter_0` (`4925` near=1); `4975/5000/5025/5050` heard=0 `state_after wander how=timeout` (`$.arms.M3.runs[0].samples[*]`; log `:4829`, `:4855`, `:4878`, `:4901`, `:4913`, `:4915`, `:4917`, `:4919`, SUMMARY `:4925`, VERDICT `:4926`). |
| **M6B** | E | **PASS** | `""` | `sprint 1.2375000715255737`, `crouch 0.18562500178813934`, `charge_threshold 0.75`, `s1 "charge"`, `s2 "charge"`, `timeout_state "wander"`, `timeout_dt 11.040210485458374` (`$.arms.M6B.runs[0].summary`; log `:5381` `sprint=1.2375 charge_thr=0.7500 s1=charge s2=charge timeout_wander=wander in=11.0s -> PASS`, `:5382`; state transitions in log `threat state -> Charge` `:5336`, `threat state -> Wander` `:5376`). |
| **M7B** | E | **PASS** | `""` | sample: `loudness 1.2375`, `state_after_step "stalk"`, `state_final "charge"`, `silence_s 3.0179998874664307`, `silence_src "log"`, `beam_dot 0.9999425775651758`, `beamed 1`; summary `sprint 1.2375000715255737`, `charge_threshold 0.75`, `silence 3.0179998874664307`, `silence_src "log"`, `window 3.0`, `commit_delay 2.0`, `beam_dot 0.9999425775651758` (`$.arms.M7B.runs[0].samples[0]`, `.summary`). Log: beam `:5457` `aim_dot=0.9999 dist_cm=1439.1 dot_thr=0.9250 lethal_range=900.0`; `threat state -> Retreat` `:5466`; `chase noise gait=sprint loudness=1.2375 sprintMult=3.00` `:5485`; `threat state -> Stalk` `:5486`; `threat state -> Charge` `:5497`; verdict `:5508` `step=sprint loudness=1.2375 src=line charge_thr=0.7500 retreat=1 stalk=1 charge=charge silence_s=3.02 silence_src=log bar=3.00 -> PASS`, `:5509`. |
| **M5** | A2 | **FAIL** | `"walk_not_stalk"` | sample: `start_dist 1000.0`, `state_before "wander"`, `live` gaits as above, `line null`, `line_loudness null`, `read_at "timeout"`, `meas_d 1145.2186401891292`, `state_after null`, `heard 0`, `eye_h 64.0`; summary `reach 1650.0000953674316`, `loudness_ok false`, `dist_ok true`, `line_present false`, `hear 0`, `no_charge true` (`$.arms.M5.runs[0].samples[0]`, `.summary`). Log `:4305` `M5 WARN no safe corner (farthest=3251cm < 4500cm)`; `:4306` sample line (`meas_d=1145.2 reach=1650.0 line_loudness=None live_loudness=0.4125 state_before=wander state_after=None heard=0 read_at=timeout -> FAIL`); `:4307` `M5 VERDICT FAIL reason=walk_not_stalk`. |
| **M1** | A | **VOID** | `"placement: None"` | no samples, summary `{}` (`$.arms.M1.runs[0]`). Log `:4003`, `:4046`, `:4090` placement retries at `start_d=700`, `850`, `1000` each failed `(placement: None)`; `:4091` `M1 VERDICT VOID reason=placement: None`; `:4092` session A error stopping the session. |
| **M4** | D | **VOID** | `"trace_error: line_trace_single None; kismet: AttributeError: module 'unreal' has no attribute 'KismetSystemLibrary'"` | no samples, summary `{}` (`$.arms.M4.runs[0]`). Log `:5133` `M4 VERDICT VOID reason=trace_error: line_trace_single None; kismet: AttributeError: module 'unreal' has no attribute 'KismetSystemLibrary'`. |
| **M6A** | A | **VOID** | `"w1_placement: None"` | no samples, summary `{}` (`$.arms.M6A.runs[0]`). Log sub-part (a) `:3900` `M6A a req_d=445.5 meas_d=445.5 loudness=0.1856 stalk_thr=0.3000 state_before=wander state_after=wander heard -> PASS`; then `:3949` `M6A VERDICT VOID reason=w1_placement: None`. |
| **M7A** | E | **VOID** | `"no_post_expiry_request (retention unobservable without I-5)"` | sample: `w1 [3713.3596913801316, -1802.635291840143, 101.27999601364135]`, `early true`, `late false`, `state "stalk"`, `request null`; summary `early true`, `late false`, `state_late "stalk"`, `request_dev null`, `sense_half true`, `sense_api {state "ok", detail "0 perceived at census"}` (`$.arms.M7A.runs[0].samples[0]`, `.summary`). Log `:5409` prints `sense_early=1 sense_late=0 state_late=stalk request_after_expiry=0 w1_dev=None -> FAIL`; `:5410` `M7A VERDICT VOID reason=no_post_expiry_request (retention unobservable without I-5)`; state lines `threat state -> Stalk` `:5383`, `threat state -> Wander` `:5404`. |
| **M7C** | A | **VOID** | `"w1_placement: None"` | no samples, summary `{}` (`$.arms.M7C.runs[0]`). Log `:3899` `M7C VERDICT VOID reason=w1_placement: None`. |

**Arm-total check:** 5 PASS (`M0, M2, M3, M6B, M7B`) + 1 FAIL (`M5`) + 5 VOID (`M1, M4, M6A,
M7A, M7C`) = 11, matching `$.counts` and log `:5529` and `:5530-5540`.

---

## 4. What the attempt-11 log shows for the key PASSes and the FAIL/VOIDs

**Common session header (session A, log `:3798-3805`):** pawn `GNCharacter_0 loc=[0.0, -1000.0,
101.3] dist_xy_from_start=0.0`; threat `class=BP_Threat_C state=wander eye=(0.0,2600.0,180.0)
base_eye_height=64.0`; `CENSUS hearing=4000.0 stalk_thr=0.3000 charge_thr=0.7500
attack=220.0 silence=3.0 commit=2.0 giveup=14.0 timeout=12.0`; write
`chase_emits_lure wanted=False before=True after=False ok=1`; `PROBE sense api=ok detail=0
perceived at census`; `MODE heard=sense decided in this session`. Later sessions show the same
`PROBE sense api=ok detail=0 perceived at census` (`:4286`, `:4502`, `:4812`, `:5121`, `:5329`).

**M0 summary fields (log `:3806-3837`).** 28 `M0 field=… value=… -> OK` lines (`:3806-3833`)
covering `hearing_range=4000.0`, `base_eye_height=64.0`, `attack_distance=220.0`,
`stalk_hearing_threshold=0.3000`, `charge_hearing_threshold=0.7500`,
`charge_on_loud_noise=1.0000`, `hearing_max_age=4.0000`, `stalk_commit_delay=2.0000`,
`noise_silence_window=3.0000`, `stalk_give_up_time=14.0000`, `charge_timeout=12.0000`,
`retreat_duration=8.0000`, flashlight scalars, speeds `wander=170 / stalk=260 / charge=520`,
`wander_radius=1800.0`, pawn multipliers incl. `rain_masking_factor=0.7500`,
`footstep_noise_loudness=0.5500`, `crouched_noise_multiplier=0.4500`,
`sprint_noise_loudness_multiplier=3.0000`, `landing_noise_loudness=0.9000`,
`footstep_interval_distance=120.0`, `flashlight_range=2400.0`. Gaits `:3834`
`crouch=0.1856 walk=0.4125 sprint=1.2375 errors={}`; preset line `:3835`
`threat difficulty preset=Normal phase=0 speed=520.0 hearing=4000.0 attack=220.0 scare=1.20
wander_radius=1800.0`; `:3836` summary `fields=28 missing=0 … ordered=1 composition=1
preset_hearing=4000.0 live_hearing=4000.0 -> PASS`; `:3837` `M0 VERDICT PASS`.

**M2 (walk boundary, log `:4518-4618`).** Asserted reach `1650.0`; the eight samples
`:4518/:4545/:4570/:4593` at `meas_d 1550.0/1575.0/1600.0/1625.0` were `heard=1` with
`how=sense:GNCharacter_0` and `state_after=stalk`; `:4605` at `1675.0` (`predicted=0 heard=0
near=1 how=timeout`); `:4606/:4609/:4611` at `1700.0/1725.0/1750.0` `heard=0 how=timeout
state_after=wander`. Restore `:4612-4615` and `restore_bad=0` `:4616`; SUMMARY `:4617`
`samples=8 scored=7 near=1 expected_heard=4 actual_heard=4 mismatches=0 bracket_lo=1
bracket_hi=1 -> PASS`; VERDICT `:4618`.

**M3 (sprint boundary, log `:4829-4926`).** Asserted reach `4950.0`; `:4829/:4855/:4878/:4901`
at `meas_d 4850.0/4875.0/4900.0/4925.0` were `heard=1 how=sense:GNCharacter_0
state_after=charge` (`4925.0` marked `near=1`); `:4913/:4915/:4917/:4919` at
`4975.0/5000.0/5025.0/5050.0` `heard=0 how=timeout state_after=wander`. Restore `:4920-4923`,
`restore_bad=0` `:4924`; SUMMARY `:4925` `samples=8 scored=7 near=1 expected_heard=3
actual_heard=3 mismatches=0 bracket_lo=1 bracket_hi=1 -> PASS`; VERDICT `:4926`.

**M6B (log `:5253-5382`).** Session E header `:5324-5329`; `threat state -> Charge` `:5336`;
`threat state -> Wander` `:5376`; `:5381` `M6B sprint=1.2375 charge_thr=0.7500 s1=charge
s2=charge timeout_wander=wander in=11.0s -> PASS`; `:5382` VERDICT PASS.

**M7B (log `:5409-5509`).** Same session E after M7A: `:5456` chase gate opens after 43.5 s
and re-places; `:5457` beam `aim_dot=0.9999 dist_cm=1439.1 dot_thr=0.9250 lethal_range=900.0`;
`threat state -> Retreat` `:5466`; `:5474` `M7B retreat after 1.20s; waiting out the
half-duration gate`; `:5485` `chase noise gait=sprint loudness=1.2375 sprintMult=3.00`;
`:5486` `threat state -> Stalk`; `:5497` `threat state -> Charge`; `:5508` `M7B step=sprint
loudness=1.2375 src=line charge_thr=0.7500 retreat=1 stalk=1 charge=charge silence_s=3.02
silence_src=log bar=3.00 -> PASS`; `:5509` VERDICT PASS; restore `chase_emits_lure` `:5510`.

**Single FAIL — M5 (log `:4281-4307`).** Session A2 header `:4281-4286`; `:4305` `M5 WARN no
safe corner (farthest=3251cm < 4500cm)`; `:4306` the single sample: `start_d=1000
meas_d=1145.2 reach=1650.0 line_loudness=None live_loudness=0.4125 state_before=wander
state_after=None heard=0 read_at=timeout -> FAIL`; `:4307` `M5 VERDICT FAIL
reason=walk_not_stalk`. No `chase noise gait=walk` line and no state promotion appear in the
sample (JSON `line: null`, `line_loudness: null`, `read_at: "timeout"`, `state_after: null`).

**VOIDs (log lines).**
- **M7C** — `:3899` `M7C VERDICT VOID reason=w1_placement: None` (no sample lines).
- **M6A** — `:3900` sub-part (a) measured `req_d=445.5 meas_d=445.5 loudness=0.1856
  stalk_thr=0.3000 state_before=wander state_after=wander heard -> PASS`; `:3949` `M6A VERDICT
  VOID reason=w1_placement: None` (sub-part (b) lacks W1 placement; JSON has `samples: []`,
  `summary: {}`).
- **M1** — `:4003/:4046/:4090` three placement retries (`start_d=700`, `850`, `1000`) all
  `failed (placement: None)`; `:4091` `M1 VERDICT VOID reason=placement: None`; `:4092`
  `SESSION A ERROR RuntimeError: M1 is not PASS -- instrument failed, stopping this session`.
- **M4** — `:5133` `M4 VERDICT VOID reason=trace_error: line_trace_single None; kismet:
  AttributeError: module 'unreal' has no attribute 'KismetSystemLibrary'` (no emissions).
- **M7A** — `:5409` `sense_early=1 sense_late=0 state_late=stalk request_after_expiry=0
  w1_dev=None -> FAIL`; `:5410` `M7A VERDICT VOID reason=no_post_expiry_request (retention
  unobservable without I-5)`. Log shows `threat state -> Stalk` `:5383` and `threat state ->
  Wander` `:5404` 14 s later.

**Session-A navmesh wait (log `:3694-3722`).** Session A waited 360 s for the navmesh build
(`:3694` waiting 0s … `:3722` `NAVREADY navmesh NOT ready after 360s (last_err=None) -- arms
that need a projected floor will VOID`). M7C, M6A and M1 are the session-A arms whose JSON
reasons are `w1_placement: None` / `placement: None`. Later sessions carry no `NAVREADY` lines
in the log. (This is a log-visible correlation; the driver's internal handling is not quoted
from its source because it is being edited concurrently.)

---

## 5. Comparison with attempt 10 and trajectory across attempts

**Attempt 10** (`_staging/roadmap/w24/gap19/gap19_pie_result_attempt10.json`, finished
`2026-12-10 23:02:59`, log copy `gap19_pie_20261210-230310.log.copy`):
`$.counts` = **PASS 5 · FAIL 1 · VOID 5 · PARTIAL 0**; verdict `INSTRUMENT FAILED`;
`heard_mode "sense"`; `probe_api`/`sense_api` ok; `fatal null`. Arm verdicts: `M0 PASS, M7C
VOID, M6A VOID, M1 VOID, M5 PASS, M2 PASS, M3 PASS, M4 VOID, M6B PASS, M7A VOID, M7B FAIL`.
Attempt 10's single FAIL was **M7B**, reason `no_silence_commit`, with measured
`silence_s 2.9371700286865234` against `window 3.0` (`$.arms.M7B.runs[0].summary`/`.reason`;
`loudness 1.2375`, `state_after_step "stalk"`, `state_final "charge"`, `beam_dot
0.9999448826094615`). Attempt 10's M5 PASSED with `line "[2026.12.10-17.59.58:905]…chase
noise gait=walk loudness=0.4125 sprintMult=3.00"`, `meas_d 1001.5695893621903`, `heard 1`,
`state_after "stalk"`, summary `loudness_ok true dist_ok true line_present true hear 1
no_charge true` (`$.arms.M5.runs[0]`).

**Attempt 11 vs 10.** Same aggregate counts (5/1/5), but the two active arms swapped:
attempt 10 had **M5 PASS / M7B FAIL**; attempt 11 has **M5 FAIL / M7B PASS** (M7B silence
3.018 s ≥ 3.0 bar; M5 `read_at "timeout"`, `line_loudness null`). All five VOID arms are the
same set in both attempts (`M1, M4, M6A, M7A, M7C`), with M7A's reason `no_post_expiry_request
(retention unobservable without I-5)` and M4's `trace_error…` unchanged.

**Trajectory from the attempt result JSONs present** (attempt result JSONs exist for 1, 2, 6,
7, 9, 10, 11; no `attempt8` JSON is on disk):

| attempt | JSON file | finished | heard_mode | counts P/F/V | arm set / notes |
|---|---|---|---|---|---|
| 1 | `gap19_pie_result_attempt1.json` | 21:05:58 | `null` | 0/0/0 | `INSTRUMENT FAILED`, no arms; `sense_api.state "unprobed"` |
| 2 | `gap19_pie_result_attempt2.json` | 21:11:41 | `null` | 0/0/0 | `INSTRUMENT FAILED`, no arms; `sense_api.state "unprobed"` |
| 6 | `gap19_pie_result_attempt6.json` | 21:40:53 | `sense` | 3/1/1 | 5 arms: M5 FAIL; M2, M3, M6B PASS; M4 VOID |
| 7 | `gap19_pie_result_attempt7.json` | 22:10:27 | `sense` | 4/1/4 | 9 arms: M0 PASS, M5 FAIL; M1, M4, M7A, M7B VOID (no M6A/M7C) |
| 9 | `gap19_pie_result_attempt9.json` | 22:49:12 | `sense` | 6/0/5 | 11 arms: M5 PASS, M7B PASS; M0, M2, M3, M6B PASS; M1, M4, M6A, M7A, M7C VOID |
| 10 | `gap19_pie_result_attempt10.json` | 23:02:59 | `sense` | 5/1/5 | 11 arms: M5 PASS, M7B FAIL (`no_silence_commit`); rest as above |
| 11 | `gap19_pie_result.json` | 23:29:54 | `sense` | 5/1/5 | 11 arms: M5 FAIL (`walk_not_stalk`), M7B PASS |

Attempt-4 and attempt-5 wrapper logs point to log copies `gap19_pie_20261210-212528.log.copy`
and `gap19_pie_20261210-213437.log.copy` (identical hashes to `gap19_pie_attempt4_crash.log.copy`
and `gap19_pie_attempt5_oom.log.copy`); attempt-3 wrapper ends `Stack overflow` next to
`gap19_pie_attempt3_crash.log.copy`. The copy `gap19_pie_20261210-222207.log.copy` prints
`GAP19 VERDICT: INSTRUMENT FAILED arms=9 passed=5 failed=1 void=3 heard_mode=sense
mismatches=0` (`:5169`) with no attempt-8 JSON preserved. These are not attempt-11
certification evidence; they only show the campaign trajectory.

---

## 6. Certification status

### Certified by measurement in attempt 11 (with values quoted above)

- **M0 — live configuration census PASS:** 28 fields present, `missing=0`, live gaits
  `crouch 0.1856 < walk 0.4125 < sprint 1.2375`, ordered and composition-consistent, preset
  hearing `4000.0` = live `4000.0` (`$.arms.M0`; log `:3806-3837`). This closes the U4/U5
  questions the matrix names (`w23_gap19_matrix.md:184-186`, `:587-588`) for this run.
- **M2 — walk range boundary PASS:** 8 samples, 7 scored, 1 near, `expected_heard=4`,
  `actual_heard=4`, `mismatches=0`, bracket both sides, `heard_mode=sense`
  (`$.arms.M2.runs[0].summary`; log `:4518-4618`).
- **M3 — sprint range boundary PASS:** 8 samples, 7 scored, 1 near, `expected_heard=3`,
  `actual_heard=3`, `mismatches=0`, bracket both sides, `heard_mode=sense`
  (`$.arms.M3.runs[0].summary`; log `:4829-4926`).
- **M6B — crouch does not demote a Charge PASS:** `sprint 1.2375 >= charge_threshold 0.75`,
  `s1=charge`, `s2=charge`, `timeout_state=wander`, `timeout_dt=11.04 s`
  (`$.arms.M6B.runs[0].summary`; log `:5336`, `:5376`, `:5381-5382`).
- **M7B — silence commit PASS:** sprint step `loudness 1.2375`, retreat→stalk→charge observed,
  `silence_s 3.018 >= window 3.0` (with `commit_delay 2.0`), `beam_dot 0.99994`, `beamed 1`
  (`$.arms.M7B.runs[0]`; log `:5457-5509`).

### NOT certified (VOID or FAIL)

- **M1 — positive control VOID** (`reason: "placement: None"`, `samples: []`,
  `summary: {}`, `$.arms.M1.runs[0]`; log `:4003/:4046/:4090/:4091`). Under the matrix's
  own rule (`w23_gap19_matrix.md:157-158`, `:517-519`), M1 not PASS makes the run
  **INSTRUMENT FAILED** and every null below it void; the top-level verdict is therefore
  `INSTRUMENT FAILED` (`$.verdict`), not PASS.
- **M4 — occlusion through a proven blocker VOID** (`reason: "trace_error:
  line_trace_single None; kismet: AttributeError: module 'unreal' has no attribute
  'KismetSystemLibrary'"`, `$.arms.M4.runs[0]`; log `:5133`). No clear/blocked emissions ran;
  the R-A "wall changes nothing" claim is **not** measured by M4 in this attempt.
- **M6A — crouch tracked not ignored VOID** (`reason: "w1_placement: None"`,
  `samples: []`, `summary: {}`, `$.arms.M6A.runs[0]`; log `:3900` sub-part (a) PASS only, then
  `:3949` VOID). The tracking-refresh half (W1→W2 move request) is unmeasured.
- **M7A — expiry is not a reset VOID** (`reason: "no_post_expiry_request (retention
  unobservable without I-5)"`; JSON `early true`, `late false`, `state_late "stalk"`,
  `request_dev null`, `sense_half true`; log `:5409-5410`). The sense-expiry half was
  observed (`sense_early=1`, `sense_late=0`, state stays `stalk`), but the post-expiry
  retention request is absent and I-5 does not exist, so the arm is VOID, not PASS.
- **M7C — silence does not upgrade a walk VOID** (`reason: "w1_placement: None"`,
  `samples: []`, `summary: {}`, `$.arms.M7C.runs[0]`; log `:3899`). No measurement ran.
- **M5 — Stalk from a real walk step FAIL** (`reason: "walk_not_stalk"`,
  `$.arms.M5.runs[0]`; log `:4305-4307`). The single sample produced no walk noise line
  (`line_loudness null`, `line_present false`, `live_loudness 0.4125`, `meas_d 1145.2` inside
  `reach 1650.0`, `read_at "timeout"`, `state_before wander`, `state_after null`, `heard 0`);
  `no_charge true`. This is recorded as a FAIL in the JSON, and the log prints the sample's
  `no safe corner (farthest=3251cm < 4500cm)` warning at `:4305`.

### Overall

- **GAP-19 is NOT closed.** The measured model is not fully certified: M1 (positive control),
  M4 (occlusion), M6A, M7A, M7C are VOID and M5 is FAIL. The attempt's own top verdict is
  `INSTRUMENT FAILED` (`$.verdict`, log `:5529`). The design's definition of done requires
  M0–M7 executed with M1 green (`gap19_hearing_occlusion_design.md:647-654`) and M4/R-A
  measured; that condition is not met by attempt 11.
- Claim caveats from the matrix remain in force: handler literal `reason=` strings (I-3),
  `bHasNoiseLocation`/`LastNoiseLoudness` as numbers (I-5), the engine's own
  `ReceiverLocation`-to-`StimulusLocation` distance (I-2), and the packaged real-input
  population beyond M1/M5 stay `UNVERIFIED` (`w23_gap19_matrix.md:592-597`).
- Attempt-11 forensics and the driver patch are documented by the concurrent lane in
  `_staging/roadmap/w24/gap19/gap19_attempt11_forensics.md` (not read/written here; cited by
  path only as instructed).

---

## 7. Discrepancies and observations between attempt-11 JSON and log

1. **M7A: log sample line says `-> FAIL` but the verdict is `VOID`.** Log `:5409` ends `…
  w1_dev=None -> FAIL`, while `:5410` prints `M7A VERDICT VOID reason=no_post_expiry_request
  (retention unobservable without I-5)`; JSON `$.arms.M7A.runs[0].verdict` is `VOID` with the
  same reason and `summary.sense_half=true`. The `FAIL` token at `:5409` is not the arm
  verdict (the arm is VOID), and no FAIL is counted for M7A in `$.counts`.
2. **M5 FAIL reason vs sample evidence.** JSON/log verdict is `FAIL reason=walk_not_stalk`,
  but the sample never produced a walk noise line (`line_loudness=None`, `line_present=false`,
  `read_at=timeout`, `state_after=None`) and the log carries `M5 WARN no safe corner
  (farthest=3251cm < 4500cm)` `:4305`. The JSON and log agree with each other; the label
  `walk_not_stalk` is the driver's reason token, not a measured promotion attempt.
3. **Top verdict vs counts.** `$.counts` is 5 PASS / 1 FAIL / 5 VOID, yet `$.verdict` is
  `INSTRUMENT FAILED` because M1 (not M0) is VOID; log `:5529` matches (`arms=11 passed=5
  failed=1 void=5`). Not a contradiction — the matrix's aggregation rule
  (`w23_gap19_matrix.md:517-519`).
4. **M2/M3 sample counts.** Each has 8 samples but `scored=7`, `near=1`; M2 `actual_heard=4`
  with 4 `heard=1` samples, M3 `actual_heard=3` with 4 `heard=1` samples because the
  `meas_d 4925.0` (`near=1`) sample is excluded from the scored count. JSON summaries and log
  SUMMARY lines (`:4617`, `:4925`) agree; no mismatch.
5. **Attempt-11 `sessions[0].error` vs `$.fatal: null`.** Session A carries
   `RuntimeError: M1 is not PASS -- instrument failed, stopping this session`
   (`$.sessions[0].error`; log `:4092`) while top-level `fatal` is `null`. The session stopped
   and the driver continued with sessions A2/B1/C1/D/E; `fatal` is null because the process
   did not abort.
6. **Log-copy inventory.** The folder has 11 timestamped `gap19_pie_20261210-*.log.copy`
   files (`204157` … `233009`) if the run includes the pre-attempt copy `204157` (no GAP19
   verdict; engine exit) plus the 10 attempt copies, and 3 named copies
   (`attempt3_crash`, `attempt4_crash`, `attempt5_oom`); `attempt4_crash` and `attempt5_oom`
   are byte-identical to `212528` and `213437` (sha256 `350f39bb…`, `446f6aae…`). Attempt 8's
   copy `222207` exists and prints a verdict (`arms=9 passed=5 failed=1 void=3`), but no
   `gap19_pie_result_attempt8.json` is on disk. Attempt 11's JSON and its own log copy agree
   on every arm verdict; no verdict-level discrepancy was found.
7. **Timestamps.** Log-internal timestamps run ~5 h behind JSON/wall time (e.g. log
   `18.17.45` at JSON `23:17:45`), consistent with the project's log-clock note
   (`AGENTS.md` §2.4).

---

## 8. Sources read for this receipt

- `_staging/roadmap/w24/gap19/gap19_pie_result.json` (attempt 11, 25 461 B, finished
  2026-12-10 23:29:54).
- `_staging/roadmap/w24/gap19/gap19_pie_20261210-233009.log.copy` (5 542 lines).
- `_staging/roadmap/w24/gap19/gap19_pie_result_attempt{1,2,6,7,9,10}.json` and
  `gap19_pie_20261210-230310.log.copy` (attempt 10) plus the other log copies for the
  trajectory notes.
- `_staging/roadmap/w23/w23_gap19_matrix.md` (arms, pass bars, aggregation, definition of
  what stays UNVERIFIED).
- `_staging/roadmap/w22/gap19_hearing_occlusion_design.md` §4 (R-A ruling) and §5 (M0–M8,
  definition of done).
- `docs/ROADMAP.md:646-655` (carried list, pre-w24 state) and `:714` (GAP-19 entry and R-A
  ruling).
- `_staging/roadmap/w24/gap19/gap19_pie_driver.py` and
  `_staging/roadmap/w24/gap19/gap19_attempt11_forensics.md` — cited by path only (concurrent
  L2 lane; contents not relied on or quoted).
