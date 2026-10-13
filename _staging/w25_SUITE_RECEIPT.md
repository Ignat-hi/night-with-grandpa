# W25 suite re-run — green in both populations at HEAD `db85ee1`

Why: last canonical runs were w14 (10-07); the CS_03 rim spotlight landed in
`L_HomeDawn` after that, and render tests read real levels. Re-ran both
populations via `_staging\run_suite.ps1 -Tag w25` (+ `-Rhi`).

- NullRHI: found=233, completed=233, **232 Success + 1 Fail**, missing=0.
- RHI: found=239, completed=239, **238 Success + 1 Fail**, missing=0,
  render tests present=7 (all passing — the rim light broke nothing).
- Sole failure in both: `NightWithGrandpa.GNChase.Geometry.
  EscapeAndLoseGatesResolveAgainstRealLevels` — red-on-purpose (intentional).
- Suite grew +10/+10 since the 223/229 baseline (new tests, all passing).
- `completed == found` in both runs; verdicts counted from the runs' own
  `Test Completed` lines by the script, not hand-rolled.

Logs: `_staging\testrun_w25_nullrhi.log(.copy)`,
`_staging\testrun_w25_rhi.log(.copy)` (on disk, untracked per convention —
no predecessor testrun log is tracked; counts above come from the runs).
