# W26 — GAP-19 PIE certification receipt: attempt 16 PASS, 11 of 11 arms

Lane W26-GAP19, 2026-12-17, branch `main`, base HEAD `31ca2bd` (the w25 wave commit), changes
uncommitted at write time. This receipt records the **GAP-19 hearing-model certification run**
made through the real `UAISense_Hearing::ReportNoiseEvent` path in PIE on `L_ParkNight`, the
driver changes made in this wave, and the attempts 12–16 chronology. It closes the GAP-19
row's "what remains is certification" obligation; the design ruling itself stays **R-A — keep
the binary gate by design** (ROADMAP §6.5, ruled 2026-12-10).

> **Verdict of record (attempt 16):**
> `[2026.12.17-05.47.01:734][177]LogPython: GAP19 VERDICT: PASS arms=11 passed=11 failed=0 void=0 heard_mode=sense mismatches=0`
> `[2026.12.17-05.47.01:734][177]LogPython: [w23] GAP19 DONE ok=1 json=E:\GNight\_staging\roadmap\w24\gap19\gap19_pie_result.json`
> — wrapper `_staging/roadmap/w25/w25_gap19_wrapper5.log:81`, `:284`, `:296`, `:304`;
> `verdict=PASS`, `counts {PASS:11, FAIL:0, VOID:0, PARTIAL:0}`, `heard_mode=sense`,
> `started 2026-12-17 10:41:54`, `finished 2026-12-17 10:47:01`, `fatal null`,
> `boot_map L_ParkNight`, `probe_api unreal.AISense_Hearing.report_noise_event`,
> `sense_api "0 perceived at census"`.

## 1. Artifacts (measured this session)

| File | Bytes | Lines | sha256 (first 16) | Role |
|---|---:|---:|---|---|
| `_staging/roadmap/w24/gap19/gap19_pie_driver.py` | 129 251 | 2 849 | `9f5d1c3728225f01` | the driver, with the four W26 edits below; `py_compile` exit 0 |
| `_staging/roadmap/w24/gap19/gap19_pie_result.json` | 31 763 | 1 308 | `f8c60ca548226f46` | attempt-16 result JSON (the PASS of record) |
| `_staging/roadmap/w24/gap19/gap19_pie_result_attempt16.json` | 31 763 | 1 308 | `f8c60ca548226f46` | archived copy, byte-identical |
| `_staging/roadmap/w24/gap19/gap19_pie_20261217-104716.log.copy` | 799 731 | 5 598 | `ab58d9149023c125` | attempt-16 editor log copy |
| `_staging/roadmap/w25/w25_gap19_wrapper5.log` | 37 290 | 309 | `946403b5dc5dd12a` | attempt-16 wrapper log (verdict at `:81`/`:284`, `GAP19 DONE ok=1` at `:296`/`:304`) |
| `_staging/roadmap/w24/gap19/gap19_pie_result_attempt15.json` | 28 746 | 1 175 | `4a40c1d77f95c5ac` | attempt-15 result (10 PASS / 1 VOID M4) |
| `_staging/roadmap/w24/gap19/gap19_pie_20261217-102703.log.copy` | 765 510 | 5 424 | `32e52f53be142fb8` | attempt-15 log copy |
| `_staging/roadmap/w25/w25_gap19_wrapper4.log` | 34 075 | 289 | `68bd2b0a9d727eb6` | attempt-15 wrapper log |

Attempts 12–14 artifacts (same folder): `gap19_pie_result_attempt12.json` (28 005 B),
`_attempt13.json` (30 768 B), `_attempt14.json` (24 934 B), log copies
`gap19_pie_20261217-082602.log.copy`, `-090416.log.copy`, `-095133.log.copy`. The wrapper is
`_staging/roadmap/w24/gap19/run_gap19.ps1`; it deletes `gap19_pie_result.json` and
`gap19_pie.log` at start, reads the verdict line from the log copy, and kills the editor at
the end (`w25_gap19_wrapper5.log` reports `editor alive=0`; check by process name confirmed
none left). The two wrapper logs for attempts 15/16 were written to the `w25/` folder by the
invocation path used this session; they are cited here and committed where they sit.

The result JSON fields that carry the certification: top-level `verdict`, `counts`,
`heard_mode`, `arm_verdicts` (11 arms, all `PASS`), `sessions` (6 PIE sessions: A [M0, M6A,
M7C, M1], A2 [M5], B1 [M2], C1 [M3], D [M4], E [M7A, M7B, M6B] — every session carries its
map identity: editor `L_ParkNight`, playlevel
`UEDPIE_0_L_ParkNight`, world `/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight`),
`render_pins` (six DLSS cvars read/written 0 pre-PIE and at every session), `fatal: null`.

## 2. Driver edits made in w26

The four edits are in `gap19_pie_driver.py` (all carry a `W26` comment in the source):

1. **`m6a_place_w1` — wander-point ladder capped by the stalk estimate.** The old radius list
   could place `w1` at a distance where the stalk estimate exceeded the `StalkGiveUpTime`
   14 s bar. The ladder is now generated from `lmax = min(1400.0, r - 620.0)`, stepping down
   by 100 cm to ≥ 250 cm, plus extras `(r + 700, r + 900)` when inside [250, 1400]; the plan
   bar is `est <= 0.82 * giveup` (was `0.74`, cap 1250). Attempt 16 measured `plan_r =
   1281.35`, `L = 661.35`, `deg 0`, `d_dest 620`, `est_s = 5.62`.
2. **`arm_m6a` part (b) plan wait bounded to 20 s** (was 90 s) with VOID reason
   `no_plan_within_20s (stalk_speed=%s err=%s dest=%s state=%s)`. A wait that can only end in a
   VOID must not consume the session budget.
3. **`run()` session A order is `["M0", "M6A", "M7C", "M1"]`.** Reason recorded in the source
   comment: attempt 14 showed M7C leaving a Stalk move outstanding into Wander, and
   `latest_wander_req()` needs a Wander request; CHASE_1 at 80 s kills an idle player during
   a 90 s wait. Running M6A before M7C/M1 makes the session-A sequence deterministic.
4. **`arm_m4` occlusion probe: ring + actor-ray ladder.** Attempt 15's M4 was VOID on
   `no_blocker_found(blocked=0 clear=36)` — a single 36-bearing ring at radius 1 000 cm, and
   the threat happened to stand in open ground so all 36 bearings cleared. The probe now scans:
   36 uniform ring bearings at 1 000 cm **plus** rays toward every `StaticMeshActor` within
   2 100 cm XY of the eye (capped +90, deduped by rounded bearing degree) = **123 bearings**
   in attempt 16 (36 ring + 87 actor rays); radius ladder `[1000.0] + [r for r in
   (min(1400, 0.85*reach), 700.0, 500.0) if r < 995 or r > 1005]`; the full 1 000 cm ring is
   scanned first (collecting `clear1000`), later radii are scanned only while `blocked` is
   empty; fallback: if `blocked and not clear`, scan the `rmax` ring for a clear point. Log
   line measured: `M4 probe bearings=123 (36 ring + 87 actor rays) ring1000=123 blocked=35
   clear=88 radii_tried=1000`.

No other driver behaviour changed. `py_compile` exit 0 after the edits; the only pyright
diagnostics are the file's pre-existing untyped-`unreal` (`LIVE`/`C`) noise
(`reportOptionalMemberAccess` / `reportOptionalSubscript` / `reportArgumentType`), none on
the edited lines.

## 3. Attempts 12–16 chronology (each measured from its own JSON)

| Attempt | Start → finish | Wall | Verdict | PASS / FAIL / VOID | Non-PASS arms and their recorded reason |
|---|---|---|---:|---|---|
| 12 | 07:18:20 → 08:25:50 | 67 min | INSTRUMENT FAILED | 5 / 0 / 6 | M7C, M6A, M1 VOID `projection returned None (no nav polygon)`; M7A VOID `no_post_expiry_request`; M7B, M6B VOID `pre_state=attack` |
| 13 | 08:58:53 → 09:04:03 | 5 min | FAIL | 10 / 1 / 0 | M6A FAIL `tracking_contract` |
| 14 | 09:45:42 → 09:51:22 | 6 min | INSTRUMENT FAILED | 5 / 0 / 6 | M6A VOID `no_plan_within_90s (stalk_speed=260.0 err=None)`; M1 VOID `settle_before=attack`; M5 VOID `no_walk_step (moved 0.0 cm, line=none, heard=0)`; M4 VOID `no_blocker_found(blocked=0 clear=36)`; M7A VOID `no_post_expiry_request`; M7B VOID `no_sprint_step` |
| 15 | 10:22:20 → 10:26:53 | 4.5 min | PARTIAL | 10 / 0 / 1 | M4 VOID `no_blocker_found(blocked=0 clear=36)` — the other ten arms all PASS |
| **16** | **10:41:54 → 10:47:01** | **5 min** | **PASS** | **11 / 0 / 0** | — (all 11 PASS) |

The w26 driver edits were made between attempt 14 and attempt 15 (edits 1–3: M6A ladder, 20 s
plan wait, session-A order → attempt 15 measured 10 PASS / 1 VOID) and between attempt 15 and
attempt 16 (edit 4: the M4 probe → attempt 16 measured 11 PASS / 0 VOID).

## 4. Attempt 16 — per-arm measured data (from `gap19_pie_result.json`)

All 11 arms `PASS`; `heard_mode=sense` (the engine sense reported the noise; `sense_api` = "0
perceived at census" on the AISense census half).

| Arm | What it tests | Measured in attempt 16 |
|---|---|---|
| **M0** | Hearing config/data layer, gait loudness, preset | 28 config fields read, `missing: []`; gaits crouch `0.185625`, walk `0.412500`, sprint `1.237500`; preset Normal `speed 520.0 hearing 4000.0 attack 220.0 scare 1.2 wander_radius 1800.0` (`LogGNLog: threat difficulty preset=Normal phase=0 …` at `05:41:57.699`); `preset_ok true`, `in_puddle false`; write arm `chase_emits_lure` True→False→restore `ok=1` |
| **M6A** | Crouch below the stalk threshold keeps Wander; Stalk move request tracks a wander point | part a: crouch at `meas_d 445.5` (reach `742.5`) heard, `state_after wander`; part b: `plan_r 1281.35`, `L 661.35`, `deg 0`, `d_dest 620`, `est_s 5.62`; `w1 (-631.33, 3173.05, 101.28)`; req1 Stalk `RequestSuccessful` dest `(-631, 3173, 20)` dist `578` accept `440.0` dev `0.333 cm`; `w2 (-1326.86, 2496.68, 159.63)`; req2 Stalk `AlreadyAtGoal` dest `(-1327, 2497, 78)` dist `484` dev `0.353 cm`; `w2_dist 430.49 / 742.5`; `state_end stalk` → PASS |
| **M7C** | Give-up time after a Stalk noise | walk noise `loudness 0.4125`, `giveup_s 14.0096` (expected 14.0), `state_after wander` |
| **M1** | Walk noise within reach promotes Wander→Stalk | `start_d 700`, `meas_d 722.47`, `moved_cm 2.44`, line `chase noise gait=walk loudness=0.4125 sprintMult=3.00` at `05:42:44.401`, `heard 1`, `state_after stalk`; `reach 1650.0` |
| **M5** | Walk noise does NOT promote to Charge | `start_d 1000`, `meas_d 1114.59`, line `gait=walk loudness=0.4125`, `heard 1`, `state_after stalk`, `no_charge true` |
| **M2** | Walk reach boundary | reach `1650.0` (4000 × 0.4125); samples: offsets −100…−25 (1550→1625 cm) heard=1 → stalk; +25…+100 (1675→1750 cm) heard=0 → wander; 8 samples, 7 scored, 1 near, expected heard 4 / actual heard 4, `mismatches 0`; bracket **1625 heard / 1675 not** |
| **M3** | Sprint reach boundary | reach `4950.0` (4000 × 1.2375); offsets −100…−25 (4850→4925 cm) heard=1 → charge; +25…+100 (4975→5050 cm) heard=0 → wander; `mismatches 0`; bracket **4925 heard / 4975 not** |
| **M4** | Occlusion: binary gate (R-A) — a blocked noise is still heard | probe `bearings=123 (36 ring + 87 actor rays) ring1000=123 blocked=35 clear=88 radii_tried=1000`; blocker bearing `150.0°` radius `1000`, point `(-2289.93, 2320.74, 180.98)`, `hit true`, actor `hit_no_actor`, **blocked traces 5/5**; clear bearing `0.0°`, point `(-423.91, 1820.74, 180.98)`, `hit false`, **clear traces 0**; 5 pairs × (clear, blocked): all `heard=1 how=sense:GNCharacter_0 state_after=stalk`; `meas_d 998.09` (blocked) / `1000–1003.23` (clear); `reach 1650.0`; `restore_bad 0` → a geometric blocker does not attenuate or drop the noise |
| **M7A** | Noise-retention window: the sight half of "14 s after the noise" | `w1 (865.69, 2622.0, 249.15)`; `early true`, `late false`, `state stalk`; Stalk request dest `(866, 2622, 168)` dist `1382` accept `440.0` dev `0.305 cm`; `sense_half true`; `sense_api "0 perceived at census"` |
| **M7B** | Sprint→Stalk→Charge and the beam silence window | sprint `loudness 1.2375`; `state_after_step stalk`; `state_final charge`; silence `3.018 s` (source: log; window 3.0, commit_delay 2.0); `beam_dot 0.99995`; `beamed 1` |
| **M6B** | Charge after loud noise, timeout to Wander | `s1 charge`, `s2 charge`, `timeout_state wander`, `timeout_dt 11.03 s` |

## 5. What the certification establishes (and what it does not)

**Established, measured in PIE on `L_ParkNight` through the real sense path:**
- The gait loudness values and the binary reach model: `audible ⇔ distance ≤
  HearingRange × Loudness`; walk loudness 0.4125 × 4000 = reach 1650 cm (bracketed within
  ±25 cm: 1625 heard, 1675 not); sprint 1.2375 × 4000 = reach 4950 cm (4925 heard, 4975 not);
  crouch 0.185625 (0.3 × walk) keeps Wander at 445.5 cm (reach 742.5).
- The promotion thresholds: walk (0.4125) promotes to Stalk only (`no_charge`), sprint
  (1.2375 > 0.75 charge threshold) promotes to Charge; silence lets the state fall back to
  Wander, including the 14.0 s give-up (`giveup_s 14.0096`) and a timeout at 11.03 s after a
  loud-noise Charge.
- **No occlusion**: 35 of 123 bearings at 1 000 cm returned a blocking trace hit; a blocked
  noise was heard 5/5 times in `state_after stalk`, the same as the clear control — the
  binary gate (ruling R-A) is what the engine does.
- Stalk move requests track the wander point within the source's own ACK radius (dev 0.31–0.35
  cm on a 620 cm path over the 440 cm accept; two successive points `w1`/`w2` tracked).

**Not established / out of scope:**
- Other levels (`L_FactoryNight`, `L_TowerNight`, `L_HomeDawn`): M1–M7 ran on `L_ParkNight`
  only. `UNVERIFIED` elsewhere (the model is engine-side and level-independent, but no
  receipt exists).
- Packaged Shipping build: this is a PIE run in the nullrhi editor; the packaged Build
  remains covered only by the w92/w93 chase receipts (ROADMAP §4), not by this matrix.
- `L_ParkNight` navmesh bake timing / placement in failing sessions: attempts 12 and 14
  show the `projection returned None (no nav polygon)` and `settle_before=attack` failure
  modes that the driver still reports as VOID; those are environment gates, not hearing
  verdicts, and did not occur in attempt 16.

## 6. Gate implications

- GAP-19 row: attempt 16 is the certification receipt the row asked for ("run M1–M7 through
  the real `UAISense_Hearing::ReportNoiseEvent` path and record the measured model"). The
  P2 `AI` bullet / `known-false-claims.md` §43 can cite it for the 5.9 PIE matrix.
- No `Source/`, `Config/`, or `Content/` file changed in this wave; the build and suite
  counts of record stay the w25 numbers (**407/406/1** `-nullrhi`, **414/413/1** RHI,
  MISSING 0) until a compile runs.
- Next owed: the editor-lane content fixes surfaced by the w26 GAP-17 probe (see
  `w26_gap17_probe_receipt.md`), and the owner-gated items of ROADMAP §6.4.
