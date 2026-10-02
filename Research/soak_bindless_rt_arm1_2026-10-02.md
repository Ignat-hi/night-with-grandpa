# The bindless/RT soak instrument, and what arm 1 actually proved

`Research/gpu_crash_decode_2026-10-01.md` diagnosed the only two retained GPU crashes as a
null bindless write under the RayTracing configuration, and prescribed three arms to separate
"bindless" from "RT" — because every artefact on record has bindless enabled only with
`Configuration=RayTracing`, so the two have never been disentangled.

`_staging\soak_bindless_rt.ps1` is that instrument. This file records its first honest result
and, more usefully, the four ways it lied to me before it didn't.

## Arm 1 — shipped baseline, RT on + bindless on, driver 617.14, 12 minutes

| | |
|---|---|
| **SM6** | **YES** — `RHI D3D12 with Feature Level SM6 is supported and will be used` |
| **Agility SDK** | **YES** — `DirectX Agility SDK runtime found` |
| **Bindless enabled** | **YES** — `Bindless is enabled (Configuration=RayTracing)` |
| **RT evidence** | present |
| **`RHIInterruptThread`** | **0** |
| **real GPU crash markers** | **0** |
| **verdict** | ⛔ **IDLE — proves nothing** |

Receipt: `_staging\soak_arm1_130229.log`, 3243 lines.

## The finding is the IDLE verdict, not the clean boot

Line growth per minute:

```
3203  (boot)  then  0, 0, 1, 0, 0, 3, 1, 31, 1, 0, 3
```

The editor came up, wrote 3203 lines, and then sat there adding **~3 lines a minute** for the
remaining eleven minutes. An idle editor does not exercise the GPU, so a clean result from an
idle run is not evidence of GPU stability.

**This independently confirms the audit's suspicion about the "17-hour soak."** That claim has
no log on disk, and the 2h15m figure in `ground_swap.log` is the same shape this arm is:
2566 lines in minute 13, then 28 lines across all of hour 14. **A long-running editor is not a
soak.** The instrument reports `IDLE — this arm proves nothing, do not cite it` precisely so
that a boot cannot be filed as a stability result.

**Consequence for the instrument: the soak must drive PIE.** Booting the editor and waiting is
not a soak; it has to run an actual night, which is what `_staging\run_level_pie.ps1` does
through MCP. Until an arm drives a level, its stability verdict is void.

## The four ways the instrument lied, and why each is a documented project failure mode

Every one of these produced a *plausible* number rather than an error, which is why each is
worth writing down.

**1. Reading a log the editor still holds.** `[System.IO.File]::ReadAllLines` on the live
`-abslog` throws *"being used by another process"* for the whole run, and a bare `catch`
returned `@()` — so all twelve samples read **0 lines** while the log was in fact 461 KB /
3203 lines. **A count of 0 that came from an exception is not a result.** Fixed by copying
with a bounded retry and reading the copy, the same fix as `run_suite.ps1`.

**2. PowerShell's `,` binds looser than `+`.** Written inline in an array literal,
`'-abslog="' + $log + '"'` became **three** elements — `-abslog="`, `<path>`, `"` — and the
stray quote mangled the command line. Fixed by building every composite argument with
interpolation (`'-abslog="{0}"' -f $log`), which cannot split.

**3. `$Arms` and `$arms` are the same variable.** PowerShell variable names are
case-insensitive, so the line `$arms = if ($Arm -eq 'all') {...}` **overwrote the config
hashtable**. `$Arms['1']` then indexed a one-element array and returned `null`, so the arm ran
with no cvars and every verdict field read zero while looking like a real run. Cost: one
wasted 12-minute arm. The config is now `$ArmConfig` and the list `$ArmList`.

**4. A crash regex that matched Aftermath starting up.** The first pattern included a bare
`Aftermath`, so these two lines counted as crash markers on a perfectly healthy boot:

```
LogNvidiaAftermath: Aftermath initialized
LogNvidiaAftermath: Aftermath enabled. Active feature flags:
```

A clean run read as a crash. That is this project's recurring disease in miniature — **a
substring match that means the opposite of the finding.** The corrected pattern requires
Aftermath to be *reporting* a crash, and was checked in both directions:

| pattern | markers on the healthy boot |
|---|---|
| old (`Aftermath` bare) | **2** (both false positives) |
| new (needs crash/dump/report) | **0** |

Positive control, so specificity was not bought with blindness: the new pattern's
`DMA_PageFault` alternative **does** match the decoded real crash
(`_staging\aftermath\dump_4FB_0000.json`). Specific and sensitive.

## What is still needed

Arm 1 in its current form is a **boot** check, and it passed the boot check: SM6, Agility,
bindless-under-RayTracing, no interrupt, no crash markers, on the current driver. What it has
not done is render a night.

To turn the instrument into the artefact outcome #2 asks for:

1. make the arms drive a PIE night (`run_level_pie.ps1`) rather than idle, so the idle guard
   can be satisfied by real work;
2. run arm 1 to a soak length — the longest defensible session on record is still 27 minutes;
3. then arms 2 (`-d3d12.Bindless=0`) and 3 (`r.RayTracing=0`), which is what actually
   separates the two variables.

Until then: **the retained crashes are diagnosed, and the current driver boots clean, but no
claim about GPU stability under load is established.**