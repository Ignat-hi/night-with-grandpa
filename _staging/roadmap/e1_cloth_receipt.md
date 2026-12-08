# E1 receipt — CA_GN_Cloak solver-constraint repair (w99, editor lane)

Date: 2026-12-07 ~11:19–11:56 local. HEAD b0cb55e. No build. No commit.
**Result: PASS — every acceptance gate satisfied; the suite's cloth red flipped to Success.**

## 1. Pre-state (inherited, quoted)

- `_staging/testrun_w99w5_nullrhi.log:3876` — `Test Completed. Result={Fail} Name={SimConstraintsAreAuthored} Path={GrandpaNight.Cloth.SimConstraintsAreAuthored}`
- `:3878` — `lod 0: verts=5198 kinematic=1482 dynamic=3716 tethers=3023 untethered=693 bad_anchor=3023 max_tether=108.8cm hem_max_distance=7.2cm`
- `:3879`/`:3880` — the two failing assertions (`Tests/GNClothAssetTests.cpp:4319` untethered, `:4326` bad_anchor).

## 2. Repair run — `_staging/w99_e1_clothfix.log` (wall 11:52:16–11:52:33)

```
[GNCloth] PASS before lods=1.000 sim_verts=5198.000 ... tethers=3023.000 self_tethers=0.000
[GNCloth] PASS lod0.constraints sim_verts=5198 kinematic=1482 dynamic=3716 tethers=3716
          untethered_dynamic=0 bad_anchor=0 max_tether_cm=124.668 maxdistance_low=0
          maxdistance_high=12 maxdistance_hem_cm=7.2 MaxDistance enabled=1 ...
[GNCloth] PASS readback lods=1.000 lods_verified=1.000  (after Build)
[GNCloth] PASS save saved=1.000 file_bytes_before=1401344 file_bytes_after=1406888
[w99e1] RAW run1 ... {passed: True, ... failures: ""}
[w99e1] RAW run2 ... {passed: True, ... failures: ""}   (run2's before-census now tethers=3716 — run1 persisted)
[w99e1] DONE
```

## 3. Gates

| Gate | Value | Pass |
|---|---|---|
| kinematic > 0 | 1482 | PASS |
| tethers > 0 | 3716 | PASS |
| untethered == 0 | 0 | PASS |
| badAnchor == 0 | 0 | PASS |
| maxTether <= 300 cm | 124.668 | PASS |
| 0 < hem <= 12 cm | 7.2 (range 0–12) | PASS |
| pass1 / pass2 true, failures empty | raw struct: `passed: True` / `failures: ""` twice | PASS (see §5.4) |
| `[w99e1] DONE` | present | PASS |
| editor gone | `Get-Process UnrealEditor,UnrealEditor-Cmd` → none | PASS |

## 4. Disk (sha256 of `Content/GN_Character/CA_GN_Cloak.uasset`)

| Tag | Size | sha256 |
|---|---|---|
| before | 1 401 344 | `7d95e7dff30e2e713382e8150f669f30ffee5dd1058cd248946960574c7881b8` |
| after1 | 1 406 888 | `635e5f19868337ea1f97399db5596dabe5c303e78161a8228e815505fc38d09f` |
| after2 | 1 406 888 | `d4dfdbc7b6294e87a092af3f57b7d44ddde09dd7d8fa5233bf86ee0442332a54` (independently re-hashed with `certutil`) |

`IDEMPOTENT_BYTES=False`: sizes equal, **bytes differ**. Not calling it idempotent. The second
run's before-census reads the REPAIRED state (tethers=3716) and its build/verify/save numbers are
identical, so logical idempotence held; byte-level idempotence did not reproduce here.

## 5. Deviations (all confined to lane-owned `_staging/w99_e1_*`; driver logic and hem=7.2 unchanged)

1. **Attempt 1 stopped on a modal "Target Upgrade Required"** (`Binaries/Win64/GrandpaNightEditor.target`
   is V7/Shared; 5.9 wants V8). Answering No calls `EngineExit()`; no Python ran. Engine source:
   the whole block is gated by `!FApp::IsUnattended()` at `LaunchEngineLoop.cpp:6743`, and
   `run_suite.ps1:517` already launches with `-unattended` for this reason. Added
   `-unattended -nopause -NoLiveCoding`.
2. **Attempt 2 (unattended, full RHI) was killed mid-`Asset->Build()`** by the 600 s deadline after
   ~9 min of shader compilation; the asset was untouched (mtime 06.12 19:56:47). Added `-nullrhi`
   (the suite's own population) and raised the runner deadline 600 → 900 s.
3. **Driver stdout was block-buffered**, so `[w99e1] DONE` never reached `-abslog` in attempts 1–2.
   Added `write_through=True` to the existing TextIOWrapper.
4. **Driver SUMMARY prints `pass1=False pass2=False` because it probes `b_passed`/`bPassed`; the
   real struct field is `passed`.** The raw structs (quoted in §2) are authoritative. Not re-run
   solely to fix a summary line: a third save would change bytes again and prove nothing new.

## 6. Suite (post-gate, `-nullrhi`) — `pwsh -File _staging\run_suite.ps1 -Tag w99e1`

`EXITCODE 1` = COMPLETE with red test(s), as expected. Verdict from the run's own lines
(`testrun_w99e1_nullrhi.log.copy`):

- found **270** · Success **269** · Fail **1** · MISSING **0** (found == verdict count)
- Only red: `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
  (the documented red-on-purpose test).
- Cloth: `testrun_w99e1_nullrhi.log.copy:3864` — `Result={Success} Name={SimConstraintsAreAuthored}`;
  `:3866` — `lod 0: verts=5198 kinematic=1482 dynamic=3716 tethers=3716 untethered=0 bad_anchor=0 max_tether=124.7cm hem_max_distance=7.2cm`.
- Baseline (commit b0cb55e / w5): 270 found / 268 Success / 2 Fail (the two reds were this test and
  the chase-geometry test). Now 269/1 — the delta is exactly the repaired cloth test; nothing else moved.

## 7. Files

Modified: `Content/GN_Character/CA_GN_Cloak.uasset` (1 406 888 B, mtime 11:52:33),
`_staging/w99_e1_clothfix.py`, `_staging/w99_e1_clothfix_go.ps1`, this receipt. No `Source/`,
no `Config/`, no other `Content/`. No commit.

Artifacts: `_staging/w99_e1_clothfix.log`, `_staging/roadmap/e1_cloth_run.log`,
`_staging/roadmap/e1_suite_console.log`, `_staging/testrun_w99e1_nullrhi.log(.copy)`.

Unrelated untracked items observed at the end (NOT created by this lane): `.clang-tidy`, `_staging/lint/`.
