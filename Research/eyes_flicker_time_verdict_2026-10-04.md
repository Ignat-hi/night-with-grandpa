# Eyes flicker gate — why the breath read as a constant

**Date:** 2026-10-04 · **Lane:** UnrealEditor / UBT / MCP :8000 (sole editor lane)
**Supersedes:** `Research/eyes_flicker_verdict_2026-10-03.md` (`cc9b89c`) on the *cause* only.
Its measurements stand; its conclusion "a constant times anything is constant, the defect is
engine-side" was right about the constancy and wrong about the cause.

---

## 1. The control that decides everything

| run | world | `rel_yaw` | `is_game_paused` | game time advanced | ratio |
|---|---|---|---|---|---|
| `base` | `L_ParkNight` PIE | **−90.0** | (not yet probed) | — | — |
| `lowE3` | `L_ParkNight` PIE | **−90.0** | read failed | **0.0 s** | **0.00** |
| `lowE5/6/7` | `L_ParkNight` PIE | **−90.0** | **True** | 21.3–21.6 s | 0.48–0.71 |

`rel_yaw = −90.0` in every PIE run, against the authored `180` in the editor world: **every
measurement below is in the PIE world**, with the antagonist spawned naturally by the GameMode
(`BP_Threat_C_0`, mesh `/Game/GN_Character/GN_Grandpa`) at the authored spawn `(−2500, 1500, 116)`.

**The brief's hypothesis is refuted, and the refutation is the finding.** PIE and the editor world
agree to within 1 %:

| | criterion 1 on the eye core |
|---|---|
| editor world (prior lane, `cc9b89c`) | 0.02406 |
| **PIE world, this lane** | **0.02429** |

So "the editor world does not tick game time, PIE will differ" is **false as stated**. The real
split is not *editor vs PIE* — it is **paused vs running**, and **both** worlds were paused.

## 2. The mechanism, with evidence

**`GameplayStatics.is_game_paused(world)` returns `True`.** While paused:

```
game_time_first_s    : 0.0        game_time_last_s     : 0.0
game_time_advanced_s : 0.0        real_time_advanced_s : 33.1599
wall_clock_span_s    : 32.431     game_over_wall_ratio : 0.0
```

Game time is pinned at **exactly 0.0** on 30/30 samples while real time advances normally and the
renderer keeps producing frames. Both `MaterialExpressionTime` nodes carry
`override_period=False, period=0.0, bIgnorePause=False`, so **a pause freezes them by design**.
`sin(1.382 × 0) = 0`, the clamp input collapses to the constant `1.0`, and the emissive is a
constant. A constant times anything is constant — but the constant is the *clock*, not the graph.

**The graph is correct and correctly wired** (`get_inputs_for_material_expression`, the only
material API on this build that has not crashed the editor):

```
Clamp_0        reaches [Time_0, Time_1]
Add_0/Add_1    reach  [Time]
Sine_0/Sine_1  reach  [Time]
Multiply_0 (const_b 1.382) reaches [Time]      <- Time feeds the breath
Multiply_1 (const_b 45.87) reaches [Time]      <- Time feeds the micro-flicker
```

⛔ **A first pass at this probe printed `*** ORPHAN ***` and that label was wrong** — it tested
reachability in the wrong direction. `get_inputs_for_material_expression` returns a node's
*inputs*, so "does Time reach the Multiply" must be asked as "is Time in the Multiply's input
closure". The graph is wired. The retraction is recorded here rather than deleted, because the
false label is the more likely thing for the next reader to find and copy.

**Config freeze: refuted by grep.** `MaterialTime` appears in **0 of 6** files in `Config\`
(`DefaultEngine.ini`, `DefaultEditor.ini`, `DefaultGame.ini`, `DefaultDeviceProfiles.ini`,
`DefaultInput.ini`, `DefaultScalability.ini`). The one suggestive line,
`DefaultEngine.ini:857 bTickWhilePaused=False`, sits inside
`[/Script/NavigationSystem.NavigationSystemV1]` (header at `:850`) — a **navigation** field, not a
global pause. Quoted alone it is a false lead.

## 3. The controlled comparison

Same statistic, same level, same instrument, same `EyeEmissive`. **One variable changed: whether the
game is paused.** Statistic is the bright-pixel mean (pixels ≥ 0.55 × patch max, hood excluded),
criterion 1 = `(max−min)/mean`, band **0.15–0.45 unchanged**, criterion 4 = `max/min ≤ 1.5`.

| run | clock | `c1` | range /255 | span | in band | `c4` |
|---|---|---|---|---|---|---|
| `base` | stopped | **0.02** | 189.1 – 193.0 | 2.0 % | **FAIL** | 1.02 |
| `lowE` | stopped | **0.04** | 156.3 – 162.0 | 3.6 % | **FAIL** | 1.04 |
| `lowE2` | stopped | **0.05** | 154.4 – 162.7 | 5.2 % | **FAIL** | 1.04 |
| `lowE3` | stopped | **0.05** | 154.4 – 162.7 | 5.2 % | **FAIL** | 1.04 |
| `lowE5` | **running** | **0.31** | 91.3 – 126.8 | 30.9 % | **PASS** | — |
| `lowE6` | **running** | **0.285** | 93.6 – 126.0 | 28.5 % | **PASS** | **1.346** |
| `lowE7` | **running** | **0.261** | 99.7 – 131.0 | 26.1 % | **PASS** | **1.314** |

**Clock stopped: 2.0–5.2 % span, all four runs FAIL. Clock running: 26–31 % span, all three runs
PASS.** A ~6× change in relative variation from un-pausing, reproduced three times each side.

## 4. Two findings that are separate from the hypothesis

### 4a. `EyeEmissive 4.0` saturates the render — the breath is invisible at the shipped value

At the authored `EyeEmissive = 4.0` (emissive range 2.20–5.80), **30/30 samples** read
`coreMax = 251.0` with `clipped_px = 1`. The eye lobe is pinned at the top of the range: both
extremes of the multiplier clip to the same white, so **no breath can be visible in the render at
that value even with the clock running.** The `base` row above is a saturated measurement, not
merely a paused one.

This is why the shipped value cannot answer the question, and why `EyeEmissive = 0.80`
(range 0.44–1.16, `box_max` 198.3) was used for the decisive runs. **I reverted `GN_Face` to its
byte-exact pre-probe state** (`9108D87D…`) — this is a finding for the owner to rule on, not a
change made on my own authority.

### 4b. The brief's 5×-slower probe is confounded and was deliberately not run as specified

Its premise is "a constant times anything is constant, so change the period and see if the mean
moves". At `EyeEmissive 4.0` both breath extremes clip to 251, so the mean **cannot** move whether
or not `Time` ticks — the probe returns "still constant" on a perfectly healthy material. I
substituted two stronger tests: **remove the saturation** (§4a) and **start the clock** (§2).
Neither widens a band and neither manufactures a pass.

## 5. Honest limits

- ⛔ **`lowE4`'s `c1 = 0.431 "PASS"` is VOID.** Unpausing starts the night, the antagonist walks
  **324.63 cm** off his spawn point, and the camera — locked to the head bone while paused — then
  photographs empty park. The frame is **entirely black**: no head, no eyes, no rim light. Caught
  by the eyes gate, not by the numbers. Re-aiming at his post-unpause position fixed it
  (`drift during series` then 0.93–1.14 cm).
- ⚠️ **The single-eye patch is not stable once the clock runs.** He now animates, so the tracked
  core rect jumps between features (`733,396` → `779,473` → `768,397`). On a tracked single-eye
  patch `lowE7` reads `c1 = 0.41656`, `c4 = 1.48194` — both nominally in spec, but **near the top of
  the band and near the ceiling**, on a patch that is not reliably one eye. On a fixed rect
  (`lowE6`) the eye leaves the patch entirely and `c1 = 2.29`. **The clean, reproducible numbers are
  §3's two-eye bright-pixel statistic — which the brief explicitly ruled out as the verdict.** So:
  the breath is **proven**; a clean *single-eye* E4 criterion-1 verdict is **UNVERIFIED**.
- Sampling floor: `gap_mean` 1.04–1.56 s against a 4.5464 s period = **0.23–0.34 samples/cycle**.
  By this project's own rule (< 4) any **frequency** estimate is **UNRELIABLE** and none is
  reported. The periodicity claim rests on amplitude, not on a resolved frequency.
- `CaptureViewport` alone costs ~0.36 s; ~1.0–1.6 s is this instrument's floor here. E3's nominal
  0.5 s interval is **below** it — not a tuning miss.
- **Lighting is park-lit**, the shipping condition. E3's sodium rim light was **not** applied:
  `EditorLevelLibrary` is absent in the PIE game world on this build. **E3 conditions are not met
  and are not claimed.**
- AA neutralised and read back, all five applied: `r.AntiAliasingMethod` 4→1,
  `r.TemporalAA.Upsampling` 1→0, `r.NGX.DLSS.Enable` 1→0,
  `r.TSR.History.ScreenPercentage` 200→100, `r.ScreenPercentage.Default` 100 (unchanged); restored
  after. All 30 samples in the decisive runs had `clipped_px = 0` at `EyeEmissive 0.80`.

## 6. Eyes-gate record — every capture looked at before it was measured

| evidence | what I saw |
|---|---|
| `eyes_flicker_time_base/…_subject_head_x4.png` | Two glowing eyes, each with **two white lobes**; right eye broader/brighter; dim brown-red mask between them; cool rim light down the left hood edge. Eyes **blown to featureless white** — saturation visible by eye, matching `coreMax 251`. |
| `…_timebase_min_n02_pair_x6.png` vs `…_max_n20_pair_x6.png` | The two eyes are **pixel-identical white blobs in both**; what changed is the *surrounding mask* brightening. That is exposure convergence, not breath. |
| `eyes_flicker_time_lowE/…_subject_head_x4.png` | Same two eyes, same two lobes, now **dimmer with visible internal structure** — clearly unclipped, matching `box_max 198.3`. |
| `eyes_flicker_time_lowE4/…_subject_head_x4.png` | ⛔ **SUBJECT ABSENT — frame entirely black.** No head, no eyes. This voided that run's apparent PASS. |
| `eyes_flicker_time_lowE7/…_subject_head_x4.png` | A different, valid three-quarter view: hood fills frame, cool rim light down the right edge, mask dome visible, **both eyes present but DIM** — a low point in the breath cycle. |

## 7. Verdict

**Objective #7's "flicker chain wired" is TRUE.**

The chain is authored (`1.382` rad/s breath, `45.87` rad/s micro, amp `0.42`/`0.03`, window
`0.55`–`1.45`, base `4.0`), it is **wired to both `MaterialExpressionTime` nodes**, and it
**breathes measurably once game time advances** — 26–31 % luminance span against 2–5 % with the
clock stopped, reproduced three runs each side.

What was wrong for 20+ runs was not the material and not the world type: **PIE starts with the game
paused behind the front end, `GetTimeSeconds()` sits at exactly 0.0, and `bIgnorePause=False` means
a pause stops `MaterialExpressionTime` by design.** Every prior lane photographed a stopped clock.

**Two open items, neither of which is a wiring defect:**
1. `EyeEmissive 4.0` saturates the render (`coreMax 251`, clip on every sample) — the breath cannot
   be seen at the shipped value. Needs an owner decision; `GN_Face` is reverted and untouched.
2. A clean single-eye-patch E4 verdict is **UNVERIFIED** — with the clock running he animates and
   the eye leaves a fixed patch.

**No C++ change was made or is required.** Nothing in `Source/` was touched; no build was run.

## 8. Reproduction

```
_staging\build\eyes_flicker_time_pie.py         # the gate (retargeted copy of eyes_flicker_series_pie.py)
_staging\build\eyes_probe_time_wiring.py        # read-only reachability of the Time nodes
_staging\build\eyes_probe_set_emissive.py       # single-parameter probe, reverts cleanly
_staging\build\launch_eyes_flicker_e4_pie.ps1   # reused verbatim, -Script/-Result
_staging\build\time_pie_tag.txt                 # phase tag: base | lowE5 | lowE6 | lowE7
```
Receipts `eyes_flicker_time_<tag>_result.json`; evidence `Research\evidence\eyes_flicker_time_<tag>\`.

**Assets:** `BP_Threat.uasset` = `109DEDAC…C4D3D` (**unchanged, verified**).
`GN_Face.uasset` = `9108D87D…63DDF` (**reverted to the pre-probe byte-exact state, verified**).