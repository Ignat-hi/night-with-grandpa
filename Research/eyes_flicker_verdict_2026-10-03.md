# The eyes-flicker gate at az 000 — criterion 1 passes, criterion 4 fails, and the pass certifies the wrong pixels

**Lane:** engine lane (UnrealEditor / UBT / MCP :8000 only).
**Date:** 2026-10-03. **Subject:** objective #7's "pixel-verified" claim for the emissive eyes.
**Verdict:** the azimuth blocker is **closed** and criterion 1 **passes as written**. Objective #7's
"pixel-verified" is **still FALSE** — but no longer because of the aim. It is false because the
patch that passes is 98 % dark hood, and the emissive eye core inside it does not move at all.

---

## 1. `POSE_OVERRIDE`, and why az 000 alone was not the fix

`_staging/build/eyes_flicker_gate_e4.py:160`

```
POSE_OVERRIDE = {"dz": 16.0, "az": 0.0}
```

`az` was **270.0**, `eye_patch_rect (739, 426)` is **removed**, `dz` 16.0 unchanged.

**The constant is not the whole fix, and this is the finding.** `eyes_flicker_gate_e4.py` runs in the
**editor world**, and `AGNThreat::BeginPlay` — where `GNFaceYawCompensationDeg` is applied — **does
not run there**. So the face azimuth is arithmetic on two measured numbers:

```
face azimuth (actor frame) = rig face azimuth (+90.000) + mesh rel_yaw

EDITOR WORLD   rel_yaw stays at its AUTHORED 180   ->  90 + 180 = 270   <- the FACE HUNT's answer
PIE            BeginPlay sets rel_yaw = -90.000    ->  90 + (-90) = 0    <- his nose
```

| | measured | source |
|---|---|---|
| rig face azimuth | **+90.000°**, two routes, agreement **0.000°** | `face_yaw_verdict_2026-10-03.md` §1, §3 |
| PIE `rel_yaw` | **−90.000** | `face_yaw_pie_capture_result.json`; log `[GNLog] threat face yaw applied=1 rel_yaw=-90.000` |
| PIE run, this lane | **−90.0**, derived face az **0.0**, delta vs override **0.0°** | `eyes_flicker_gate_e4_pie_result.json` |

**So the FACE HUNT's az-270 result was never wrong — it was right for the world it ran in.** What was
wrong was the world. Setting `az = 0.0` in the editor-world gate would have swung its camera 90° the
wrong way and framed the back of his head: a *worse* false negative than the one being fixed.

Hence the numbers come from a new file, `_staging/build/eyes_flicker_gate_e4_pie.py`, which starts
PIE, **derives** the face azimuth from the runtime-measured `rel_yaw`, and fails if the derived
azimuth and the override disagree by more than 1°. It cannot silently aim at the back of a head in
either world.

`eye_patch_rect` is deleted rather than moved, because the rect it held was measured on a frame
captured **at az 270 — his right profile**. Measured on the same subject and the same aimed head box:

| azimuth | box max luminance |
|---|---|
| **az 000 (frontal, post-fix)** | **255.00** |
| az 090 (left profile) | — |
| **az 270 (right profile, where the gate was aimed)** | **136.45** |

136.45 is not a clipped eye. Keeping the constant would have aimed a 60×60 patch at a cheekbone.

---

## 2. What I saw at az 000, before measuring anything

`gate_head_x6.png` — 200×200 aimed head box at 6×, PIE, post-fix, camera on his nose.

A **frontal hooded face**. Two glowing eyes at the same height, each a horizontally-elongated
cluster of **two white lobes** inside a dimmer grey halo. The **right eye is brighter and larger
than the left** — which the detector independently confirms (14 px vs 9 px of core). Faint
dark-maroon mottling across the mask field. A pale curved rod (the hood rim / endoskeleton edge)
arcing down the left side. Scattered blue-white specks — noise or fireflies, not features.

`gate_head_x6_gain3.png` — the same crop divided by 3. **The eyes no longer clip**, and each resolves
into a dim outer crescent plus two bright lobes. So they are genuinely emissive, not one saturated
blob. The mask itself is nearly black at gain/3, which says the face is barely lit by the level.

`gate_series_pair_patch_n01_x8.png` vs `gate_series_pair_patch_n24_x8.png` — the 60×60 E3 patch at 8×,
series minimum against series maximum. **The eyes look unchanged.** What changed is the dark maroon
mask mottling, which is far more visible at n24.

Independently corroborated by the previous lane's committed `pie_az000.png` at 8×, whose luminance map
gives two clusters both centred at y = 470 — cores at x = 745 (peak 232.00) and x = 779/786 (peak
255.00).

---

## 3. The rect, and why a blob-wise locator was wrong

| | measured |
|---|---|
| right eye (lobes clustered) | **(781.2, 469.4)** |
| left eye (lobes clustered) | **(747.3, 469.1)** |
| separation | **33.90 px = 3.85 cm** at 0.1135 cm/px |
| previous lane, by eye | ~37 px ≈ 4.2 cm |
| pair patch (E3's literal "60×60 both eyes") | **(734, 439, 60, 60)** |
| on-eye patch (tightest patch inside the right eye's core) | **(776, 466, 10, 6)** |

**Each eye is two lobes**, and the lobe gap (7 px) is smaller than the eye gap (28 px). Taking "the
brightest blob" as an eye and "the nearest other blob" as the second gives the right eye as 778.9 and
the left as 750.5 → **28.4 px = 3.2 cm**, wrong by 15 %. The unit of "eye" has to be a **cluster**
(`png_fastpath.cluster_blobs`, single-linkage at 9 px, between the two measured gaps).

A level-set at a fraction of the box maximum is also not a fair locator, and this is recorded rather
than hidden: at **0.75 × box_max only the brighter eye survives**, because it sets the bar the dimmer
one misses; at **0.60 × box_max both appear**.

---

## 4. Criterion 1 — **PASS**, and criterion 4 — **FAIL**, both at a real 1.319 s interval

**24 samples** of the same patch (the brief asked ≥ 12; 24 because the authored breath is 4.55 s and
a 1.3 s interval only fits 3.4 samples per cycle).

| | E3 nominal | **measured** |
|---|---|---|
| sample interval | 0.5 s | **1.319 s** mean (1.005–1.334), span 30.34 s |
| `CaptureViewport` alone | "costs ~1 s" | **0.656 s** mean |
| rect decode | — | **0.2369 s** (pair), **0.2202 s** (on-eye) |
| previous lane's mean | — | 2.365 s → **1.79× better** |

Settle on the **aimed head patch**: `1.870, 1.880, 1.841, 1.865` — **converged** (3 consecutive
captures within 0.15). Temporal AA **verified** neutralised first and restored after:

| cvar | before | during | restored |
|---|---|---|---|
| `r.AntiAliasingMethod` | 4 | **1** (FXAA) | 4 |
| `r.NGX.DLSS.Enable` | 1 | **0** | 1 |
| `r.TemporalAA.Upsampling` | 1 | **0** | 1 |
| `r.TSR.History.ScreenPercentage` | 200 | **100** | 200 |

### The numbers, band unchanged

**Patch: pair (734, 439, 60, 60) — E3's literal specification.**

```
lum60 /255 : 4.983, 4.980, 5.112, 6.681, 6.093, 6.170, 6.348, 6.385,
             6.511, 6.342, 6.526, 7.305, 6.767, 6.748, 6.998, 7.109,
             7.466, 7.064, 7.323, 7.475, 6.904, 6.862, 7.151, 7.135
min 0.019528   max 0.029314   mean 0.025888   eye peak 255.0 ×24   clipped px 1 ×24
```

| criterion | measured | threshold | verdict |
|---|---|---|---|
| **1  breathing (max−min)/mean** | **0.37801** | 0.15–0.45 | **PASS** |
| **4  range clamp max/min** | **1.50114** | ≤ 1.50 | **FAIL** |

Estimated period **5.276 s → 0.1895 Hz** against E2's authored **0.22 Hz** — consistent at 3.45
samples/cycle, which is marginal, so this is *consistent with* 0.22 Hz and not a confirmation of it.

**Patch: on-eye (776, 466, 10, 6), nested inside the pair patch.**

```
lum60 /255 : 96.113 … 96.201      spread 0.288 = 0.30 % of its own mean
```

| criterion | measured | threshold | verdict |
|---|---|---|---|
| 1  breathing | **0.00300** | 0.15–0.45 | **FAIL** — "the dead-LED reading E4 criterion 1 names" |
| 4  range clamp | 1.00300 | ≤ 1.50 | PASS |

### Criterion 4's FAIL is real as measured and **not robust**

It misses by **0.00114 — 0.076 %** over the ceiling. The minimum is sample 2, which precedes a
**+1.570 step** between samples 3 and 4. Dropping the four pre-step samples:

| | max/min | verdict |
|---|---|---|
| all 24 samples, as measured | **1.50114** | **FAIL** |
| samples 5–24 | 1.22683 | PASS |

The pre-step prefix alone accounts for 0.274 of the 0.501 ratio. **The threshold was not changed and
no number was substituted** — this is a sensitivity note, and the honest statement is that criterion 4
is **not resolved** by a measurement whose minimum is set by an unconverged prefix.

---

## 5. The result that matters: the pass certifies the wrong pixels

**The on-eye rect is fully inside the pair rect** — verified arithmetically, not assumed:

```
pair   x 734..793  y 439..498
on-eye x 776..785  y 466..471     -> FULLY INSIDE: True
```

Same 24 frames, same camera, same exposure, one patch inside the other:

| | spread as % of its own mean | c1 |
|---|---|---|
| pair patch (3540 px of surround + 60 px of core) | **37.8 %** | 0.37801 → PASS |
| eye core alone (60 px) | **0.30 %** | 0.00300 → FAIL |

And measured directly on the two committed series crops, block-averaged back to source resolution,
between the series minimum (n01) and maximum (n24):

| region | n01 mean | n24 mean | change |
|---|---|---|---|
| **eye core** (10×6) | 95.6056 | 96.0606 | **+0.476 %** |
| **surround** (the other 3540 px) | 3.4468 | 5.6282 | **+63.29 %** |

**So criterion 1's PASS is earned by the dark mask field around the eyes, not by the emissive.** The
eye core is flat to within half a percent across the entire series, which is precisely the
"dead-LED" reading E4 criterion 1 names — and it is what the on-eye patch reports.

E4's band is satisfiable only by a **spatially flat** patch, because with `mean ≤ max`:

```
criterion 1, (max−min)/mean ≤ 0.45   requires   min ≥ 0.55 · max
criterion 4, max/min ≤ 1.5            requires   min ≥ 0.667 · max
```

Both therefore require **every** pixel to be bright. A 60×60 patch holding two eyes also holds the
dark hood between them, so it can never satisfy either — and the way it *does* satisfy criterion 1 is
by picking up the surround's brightness, which is lit by the level, not by the emissive.

---

## 6. Objective #7's "pixel-verified": **still FALSE**

Not because of the aim — the aim is fixed and proven. Because:

1. Criterion 1 passes on a patch that is 98 % non-emissive, and the emissive itself reads
   **c1 = 0.00300**, the dead-LED reading.
2. Criterion 4 **fails as measured** (1.50114 vs 1.5), and not robustly.
3. The sampling interval is **1.319 s**, 2.6× E3's nominal 0.5 s, giving **3.45 samples per cycle** at
   the authored 0.22 Hz. That is marginal for the term the criterion is about.

**What is now established, and is real progress:** the eyes exist, are emissive, are frontal at az 000
in PIE, are found automatically at a measured 33.90 px / 3.85 cm separation, and *something* at the
eye patch demonstrably oscillates at **0.1895 Hz** with amplitude inside E4's authored band. What is
**not** established is that the emissive eye core is what oscillates — and the evidence says it is not.

**The next measurement that would settle it**, in one line: run the same series with the patch on the
eye core and the surround **masked out**, i.e. report the *bright-pixel* statistic (mean over pixels
≥ 0.55·max) rather than the mean over the rectangle. That statistic is not in E4 and I have not
invented it here, because inventing a metric that passes is the move this project's log keeps
retracting.

---

## 7. Instrument work, and the defects carried forward

**New: `_staging/build/png_fastpath.py`** — decode one rect without decoding the frame. Two exact
reductions, both from the measured facts: a **column bound** (nothing at any x needs a byte to its
right) and a **row bound** (rows at or below the rect are never touched; row *y* cannot skip its
predecessors). zlib still inflates the whole stream — it is not seekable — and that is stated, not
hidden.

Proven three ways before it was trusted:

| check | result |
|---|---|
| byte-exact vs `capture_eyes_gate_towerhome.png_pixels`, 5 rects incl. both frame corners | **agree** |
| **reproduces the published receipt** for `pie_az000.png` at rect (713, 437, **105, 61**), from `face_yaw_verdict` §8 | min 0.0 / mean **3.2698** vs 3.27 / max 255.0 / p50 **0.114** vs 0.11 / p99 **85.0** vs 85.00 |
| magnified crops vs an independent full-decode nearest-neighbour, 4 crops incl. the gain path | **byte-identical** |

**Measured speedup 3.5–4.0×** (full decode 0.7475 s → 0.19–0.24 s). **The y-lever is confirmed, not
assumed:** 16 rows → 0.012 s, 439 → 0.185 s, 498 → 0.220 s, 862 → 0.743 s. That is why the decode
scales with the rect's **y**, exactly as the brief said.

**⛔ The 0.5 s floor was NOT beaten.** `CaptureViewport` alone costs **0.656 s**. 1.319 s mean against
the previous lane's 2.365 s is a real 1.79× improvement and it is bought almost entirely from
decoding 4× less; the capture itself is irreducible from Python.

### Traps this lane hit, all instrument traps

1. **`"%.1f, %.1f" % [778.9, 469.6]` raises `TypeError: must be real number, not list`.** `%` unpacks
   **only a tuple**; a list is consumed as a *single* operand. It works with a tuple. Every coordinate
   out of a detector is a JSON list, so `"%s" % point` is wrong wherever `point` is a pair. This
   killed a PIE run at 20 s.
2. **A square default in a rect API is a trap.** `rect_luma(blob, x0, y0, size)` silently measured a
   105×**105** square when handed the published 105×**61** rect, reaching down into the dental arcade
   and turning a mean of 3.27 into 2.03 with no error anywhere. Width and height are now separate
   arguments and the self-test passes both.
3. **`_unfilter_prefix` called per row inside a crop loop is O(rows²)** — 183 M byte-ops instead of
   1.8 M. Four crops ran **25 minutes** and produced no receipt at all. This is the same y-lever
   defeated from the other side.
4. **`[dict(b) for b in blobs]`, not `[list(b) ...]`** — `list()` on a dict yields its **keys**.
5. **A mid-run checkpoint written to the polled result path stops the editor.** The launcher decides
   a run is over by "the polled file exists and is young", so the checkpoint fired at t ≈ 20 s and
   the launcher killed the editor mid-series: `elapsed_s 10`, `series_a` empty, four crops on disk and
   no numbers. The checkpoint now has its own filename and the launcher additionally requires
   `"done": true`.
6. **A settle probe that does not contain the subject cannot settle the subject.** The first
   successful run watched a **64×64 corner** and called it converged at a spread of 0.015 while the
   pair patch was still climbing 4.98 → 7.29 over the next 19.7 s. It now watches the aimed 200×200
   head patch. Even that is not sufficient — head-box p50 is **1.114/255**, essentially black, so its
   mean cannot track an exposure ramp that the mid-dark surround sees at full strength. That is the
   residual reason criterion 4's minimum is set by an unconverged prefix.
7. **Reading the cvars is not the same as neutralising them.** The first successful run printed
   `r.NGX.DLSS.Enable = 1`, `r.AntiAliasingMethod = 4` and carried on. A temporal reconstruction with a
   converging history buffer produces exactly the drift that was there. The e4 gate calls
   `H.apply_neutral` for this reason; this gate originally only read.
8. **An exposure cvar write can fail silently.** `r.EyeAdaptation.ExposureCompensation` was set to −3.0
   and read back as the **empty string**, so the "lower exposure" series ran at the *same* exposure
   and produced c1 0.086 (FAIL) where the first pass produced 0.357 (PASS) on the identical patch.
   Two runs disagreeing 4× on the same measurement is not a second data point; it is evidence the
   measurement was not settled. The two-series design is gone and exposure is left at the shipping
   value — measured clipped pixels per frame is **1**, so the eye is **not** saturated and there is
   nothing for a lower exposure to recover.
9. **`UnboundLocalError: 'ref'`** — the head box is expressed in pixels, so it cannot be computed
   until a frame exists; a first version read the frame's dimensions before capturing it.

**New: `_staging/build/offline_dryrun_gate.py`** — executes the gate's pure helpers outside the editor
against a frame the real run already captured, by stubbing `unreal` and the harness. It found three of
the nine traps above in three seconds each. A crash there costs 3 seconds instead of 4 minutes.

---

## 8. UNVERIFIED / out of scope

- **E3's light was never applied.** `EditorLevelLibrary` is not exposed under that name on this build
  in the PIE game world (`AttributeError`), so this run is **park-lit** — identical to the shipping
  condition. That matches the previous lane's measurement of the same call failing, and it is why a
  dark view here does not mean "no face". The rim light E3 specifies is **UNVERIFIED**.
- **No claim is made about `EyeEmissive`.** It is cold-verified at the authored 8.0 and was not
  touched.
- **Nothing was measured at the Shipping target**; all of this is Win64 Development Editor.
- **The 0.1895 Hz estimate is marginal**, at 3.45 samples per cycle. It is consistent with the
  authored 0.22 Hz and does not confirm it.
- **The brief's "79.4 % Paeth + 13.9 % Average" filter mix does not match this project's frames.**
  Measured on `pie_az000.png`: 582 Paeth (67.5 %), 143 Sub (16.6 %), 132 Up (15.3 %), 5 Average
  (0.6 %), 4 channels, stride 6104. Cited as measured, not inherited.
- **The brief's earlier "96 %" pixel-churn figure remains REFUTED** and nothing here revives it; this
  lane did not measure churn.
- **The other three levels, navmesh, cloth, RT and the menu soft-lock** are untouched and were not
  re-measured.

---

## 9. Committed

| file | what |
|---|---|
| `_staging/build/eyes_flicker_gate_e4.py` | `POSE_OVERRIDE` az 270 → **0.0** at **:160**; `eye_patch_rect` removed; world coupling documented |
| `_staging/build/eyes_flicker_gate_e4_pie.py` | the gate, in PIE, azimuth derived from runtime `rel_yaw` |
| `_staging/build/png_fastpath.py` | rect-only PNG decoder, blob clustering, magnified crops, self-test |
| `_staging/build/offline_dryrun_gate.py` | offline exercise of the gate's pure helpers |
| `_staging/build/launch_eyes_flicker_e4_pie.ps1` | launcher: MCP server flag, `PackageRestoreData` pre-arm, no build, waits for `"done": true` |
| `_staging/build/eyes_flicker_gate_e4_pie_result.json` | the numeric receipt |
| `Research/evidence/eyes_flicker_e4_pie/pie_az000_face.png` | the PIE az-000 reference frame |
| `…/gate_head_x6.png`, `…/gate_head_x6_gain3.png` | the aimed head box at 6×, and ÷3 to check the top end |
| `…/gate_eyerow_x10.png`, `…/gate_eyerow_x10_gain3.png` | the eye row at 10×, and ÷3 |
| `…/gate_series_pair_patch_n01_x8.png`, `_n13_`, `_n24_` | the E3 60×60 patch, series samples 1 / 13 / 24 at 8× |
| `…/gate_series_on_eye_patch_n01_x8.png`, `_n13_`, `_n24_` | the on-eye patch, same samples at 8× |

Every crop was looked at with the native `read` tool before its numbers were used. A render nobody
committed is a render that did not happen (AGENTS.md §4.1).
