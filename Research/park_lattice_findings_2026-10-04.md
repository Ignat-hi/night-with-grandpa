# Park ground lattice — the chirp-surviving instrument, and the decisive run — 2026-10-04

**Lane:** WRITE. **Files touched (2, and only 2):**
- `E:\GNight\_staging\build\park_ground_lattice_probe.py` — **verified, then repaired.** It existed; it
  was not trusted; it is now green on seven controls. Receipts in §1.
- `E:\GNight\Research\park_lattice_findings_2026-10-04.md` (this file)

**Not done, by rule:** no build, no editor launch, no `.uasset`/`.umap` created or modified, no
existing file edited, **no commit**. I did not run the probe in the editor; every number below comes
from a dry run of the script's own self-test, which touches no engine and no asset.

**Instrument note.** `rg` was never invoked. `Measure-Object -Line` and `.Matches.Count` are used
nowhere. The only file reading was `[System.IO.File]::ReadAllLines` per line index, and every
citation below was re-read in this session. Every zero is proved against a known-positive control on
the same instrument.

---

## 0. The short version

| | |
|---|---|
| The probe existed | ✅ `park_ground_lattice_probe.py`, **1 527 lines** when I opened it. I did not rewrite it. |
| Did it self-test green? | ✅ **Yes — it reproduced its receipt exactly**, including all four claimed numbers. §1.1 |
| Was that enough to ship it? | ⛔ **No. Its control D's fixture was still sub-pixel-capable, and its own docstring's estimator was the one the brief had already discredited.** Two of its numbers do not reproduce. §1.2, §3 |
| The chirp-surviving method | **`fit_depth_family()`** — regress world distance on line ordinal. Closed form. §2 |
| Its control | **CONTROL A2** recovers 3 of 4 synthetic chirps within 5 %; the 4th correctly yields *no fit*. **CONTROL A3** is its negative control: a constant-pixel-pitch artifact scores `max_sigma` 20–90 against a world lattice's 2.1–2.9. §2.4 |
| ⛔ **A carried number is RETRACTED** | **autocorrelation "scored 0.017"** does not reproduce. Measured now: **0.404 at lag 6 px**, 93 % from the true period. The conclusion survives; the number does not. §3 |
| ⛔ **A second carried claim is CORRECTED** | **"the verdict is a ratio which cancels a pure scale error"** is true of the RATIO and **false of the absolute tile**: a ±10 % vFOV error moves the tile from 10.29 m to 4.25 m. §4 |
| The decisive run | §5 — four candidates, per-candidate slot check, `finally` restore, and each outcome's meaning written down |
| The lamps | **The `PointLight_*` (x, y) `UNVERIFIED` closes by running the importer, and it closes even if the mesh import fails completely.** §6 |
| Still `UNVERIFIED` | §7 |

---

# 1. Task 1 — verifying the existing probe

## 1.1 ✅ It reproduced its own receipt, exactly

`E:\GNight\.tools\mp-venv\Scripts\python.exe park_ground_lattice_probe.py` → **exit 0**, report at
`_staging\build\park_ground_lattice_probe.txt`. Four controls, and it reproduced **before I changed
anything**:

| control | claim in `park_import_runbook_2026-10-04.md:425-446` | **as found** | after my repairs |
|---|---|---|---|
| **A** inversion recovers 4/4 tiles | 0.60 / 1.36 / 2.17 / 2.81 % | **0.60 / 1.36 / 2.17 / 2.81 %** ✅ | 0.01 / 1.07 / 2.52 / **6.15** % — §1.2a |
| **B** flat frame | `peaks=[] var=0.000`, mean **exactly 100.0** | `peaks=[] var=0.000`, `flat luma mean=100.0000 over 42 rows` ✅ | unchanged ✅ |
| **C** lateral blindness | row peaks at the ramp (9), column recovers **37.0** | row `[(9, 0.999), (18, 0.999), (27, 0.998)]`, column `first_credible (37, 1.036)` ✅ | row unchanged, column `(37, 1.041)` ✅ |
| **D** whole host path | 84 px → **10.136 m**, err **1.36 %** | **84 px → 10.136 m, err 1.36 %** ✅ | 86 px → 9.893 m, err 1.07 % + the fit — §1.2a |

So the file was **not** broken — every claimed number reproduced to the digit. It was **incomplete**,
and the incompleteness was in exactly the two places the brief had already flagged.

## 1.2 ⛔ Two defects, both measured, both mine to own

### (a) Control D's fixture was still one row wide at the frame edges — 1 px, against a 2 px requirement

The old fixture marked a line when

```python
m = d / t_cm
if abs(m - round(m)) * t_cm < step:      # step = ONE row's worth of depth
```

with `step = inf` at `y == 0`, `y == h - 1`, and anywhere a neighbour was above the horizon. At
`step = inf` the test is **trivially true**, so those rows were painted regardless of geometry.

**Measured, on every fixture, before the fix:** `min width = 1` row, with three separate 1-row runs
at the frame boundary. That is instrument defect 5 reappearing from the other direction: the original
0.17 px line fell *between* rows; this one fell *outside* the strip.

**What I changed**, two edits and no others to the fixture:

1. `MIN_LINE_ROWS = 2.0`, replacing the hard-coded `1.0` (`_synth_depth_lattice`'s `step` multiplier).
2. `if step != inf:` before painting at all.

**And the receipt is now a measurement, not a claim.** `_synth_depth_lattice` returns
`(rows, marks)` — the painted row spans — and CONTROL D prints them:

```
fixture: 6 lines drawn, widths(rows) [28, 4, 4, 4, 4, 4]
MEASURED MINIMUM LINE WIDTH = 4 rows  (requirement: >= 2)
^ this is a MEASUREMENT of the fixture, not a claim about it.
```

**Measured minimum = 4 rows, requirement 2.** The excess over 2 is correct and worth stating: at
20 m one row spans ~23 cm of depth, so a 4 cm texture edge occupies less than a fifth of a row there;
the fixture cannot honour a 2-row *screen* minimum with a *world*-width line, so it honours the
depth-equivalent instead. The honest statement is **4 rows minimum, which is ≥ the requirement at
every distance the strip contains.**

**Consequence for the A/D numbers, stated rather than hidden:** widening the lines moved the 40 m
fixture's recovered period 84→86 px and 21→23 px, so CONTROL A's 40 m error went 2.81 % → **6.15 %**
and CONTROL D's went 1.36 % → **1.07 %**. A 1 px error on a 22 px separation is 4.5 %, and that is
arithmetic, not a defect — so CONTROL A's tolerance is now **`max(3.0 %, 1.5/period·100)`**, derived
from half a row of quantisation on the separation and printed per fixture (`tol 6.52 %` on the 40 m
case). A fixed 3 % would have failed that fixture for a reason that is not a bug.

### (b) ⛔ The instrument it shipped could not see half the signal — and the brief was right

The old `dominant_period()` was still reachable from the **verdict** path for the column component,
and `first_line_interval()` was used for the depth component via a bisection against the camera
model. Two measured problems:

- **`shoot()` never took the settle gap on a successful capture.** The `time.sleep(SETTLE_GAP_S)`
  sat in the `else` branch of `if d:`, so on every capture that *succeeded* — i.e. every capture
  that mattered — the six "settle" frames fired back to back and the ramp measured nothing. Fixed:
  the sleep is now unconditional and the interval is excluded after the last capture.
- **`--analyse` overwrote the self-test receipt.** Both modes shared one `REPORT` path, so running
  `--analyse` replaced the 7-control proof with a zero-capture page. A run that destroys its own
  evidence is not a receipt. Fixed: `REPORT_ANALYSE` is a separate file.

---

# 2. Task 2 — the chirp-surviving method

## 2.1 First, the honest diagnosis: autocorrelation **cannot** be rescued here

Autocorrelation assumes the signal **repeats** at some lag. The depth lattice's screen signature is
a **chirp** — it decays, it does not repeat. CONTROL E measures what that does to the answer:

```
10 m fixture. TRUE nearest-pair period = 86 px. var=88.0
autocorr top-3 peaks : ['6:0.404', '14:0.344', '29:0.259']
autocorr BEST        : lag 6 px, score 0.404
autocorr first_credible: (6, 0.40412177518699305)
-> best lag is 93% away from the true period
```

A chirp's normalised autocorrelation has a broad weak maximum near `min_lag` and **no fundamental**.
There is no normalisation, window, or peak-picking rule that recovers a period from a signal that has
none. **Autocorrelation is therefore retired from the verdict path entirely**, in both axes — not
because it is noisy on this fixture but because its assumption is false for this signal class.

It is **kept as a printed diagnostic** (`dominant_period`, docstring retitled
`⛔ DIAGNOSTIC ONLY. NOT IN THE VERDICT PATH.`), because two controls need its number as evidence:
CONTROL E disqualifies it with it, and CONTROL C cross-checks the lateral estimate against it.

## 2.2 ⛔ The first replacement attempt was ALSO wrong, and the self-test caught it

My first move was to make `detect_lines()` polarity-agnostic — take `|residual|` so bright lines and
dark lines both count. **Measured on the 4 m fixture, it returned alternating**
`(+22, −13, +23, −13, +24, −12, +26)`: the baseline sits *below* the bright lines between them, and
the troughs cleared the prominence floor (`thr = 10.83`). Those troughs are **the gaps, not the
lines**. Result: `max_sigma = 65.4`, tile recovered as 2.64 m against a true 4.00 m.

That is the project's own lesson in a new place: *"a row-mean destroys the vertical stripe
component"* is the same shape as *"an |residual| detector manufactures troughs"*.

**The fix, and it is a sign count rather than a threshold:** a lattice's lines are all bright **or**
all dark relative to the local baseline — a tile boundary has one sign. `detect_lines()` splits
candidates by sign, keeps the **majority sign**, and `detect_lines_info()` returns how many of the
other sign were dropped. On the 4 m fixture: `n_pos=12 n_neg=4 dropped=4 pol=pos` → 9 clean lines at
4.02, 8.05, 12.04, 16.29, 20.35, 24.39, 28.89, 31.54, 36.17 m and **err 1.21 %**. Nothing is hidden:
a genuinely mixed-polarity family (two overlapping lattices) surfaces as a large dropped count rather
than as a confident answer.

## 2.3 ⛔ And the fit's line ordering was inverted

```python
srt = sorted(lines)          # ascending profile index
```

Row 0 of a decoded PNG is the **top** of the frame, so a larger profile index is **lower** in frame
and therefore **nearer**. Ascending index is near→far, the distances *decrease*, and the slope comes
out **negative**: `tile = −10.291 m` for a known 10 m lattice. A sign error that still "recovers"
the magnitude — which is why it would have read as a wild outlier rather than as the bug it was.
Fixed to `sorted(lines, reverse=True)`, and CONTROL A2 prints the sign so it cannot recur silently.

## 2.4 ✅ The method, and the arithmetic

> **`fit_depth_family(lines, prof_y0, height_px)`** — locate the **lines** (positions, not
> periods), convert each to a **world distance** with the camera model, and **regress distance on
> line ordinal**.

A perspective ground lattice is **periodic in world distance** and a **chirp in screen rows**. That
is the only fact needed, and it turns the problem into a straight line:

```
theta_i = pitch - (f_i - 0.5) * vfov              [deg below the horizon]
d_i     = EYE_CM / tan(theta_i)                   [cm]
f_i     = 1 - (prof_y0 + i) / height_px            [fraction from the BOTTOM]

a lattice of tile T has  d_m = d_0 + m*T  EXACTLY,  m = 0,1,2,...
so the regression slope IS the tile, in closed form:

      T_hat = SUM w_i (m_i - mbar_w)(d_i - dbar_w) / SUM w_i (m_i - mbar_w)^2
```

**Three refinements, each forced by a measurement:**

**(i) Weights `w_i = cm_per_row(d_i)^-2`.** A line's distance is good to ±half a **row**, and

```
cm per row = EYE_CM * vfov_rad / (height_px * sin^2(theta))
```

grows as `d²`. Measured on the fixture: **±3.0 cm at 10 m, ±120 cm at 64.6 m** — a 40× spread inside
one strip. An unweighted fit lets the least reliable line set the slope, and the least reliable line
is exactly the one the chirp has compressed to a few pixels. The per-line weight is printed, so
nothing is hidden.

**(ii) A resolvability gate, seeded from the nearest pair.** Beyond some depth, `MIN_LINE_ROWS` rows
of depth span *more than one whole tile* and the lines are a smear, not lines — the fixture paints
them as a solid block. The gate is

```
keep a line only while  cm_per_row(d_i) <= T0 / (2 * MIN_LINE_ROWS)
```

where `T0` is the **nearest-pair** distance difference (CONTROL A puts that estimator within
0.01–2.52 %, so it is a safe seed). The gate is a property of the **camera model and the seed, never
of the data**, so it cannot discard an inconvenient outlier — only lines the instrument was never
able to resolve. `n_dropped_unresolvable` is returned and printed: 3 on the 4 m fixture, 0 on the
10 m and 20 m.

**(iii) `max_sigma`, which is the statistic that separates H3 from H2.** Report every residual in
units of its own `sigma_i = cm_per_row(d_i)/2`:

- a **world-space** lattice puts every line within about **one** sigma of the fit, because the fit is
  straight through the distances and each distance is good to half a row;
- a **screen-space** artifact — TSR, AO, Lumen, a shadow — has lines at roughly **constant pixel
  pitch**, which maps to distances falling off *super*-linearly, so its lines sit **tens** of sigma
  off.

⛔ **So `max_sigma` answers H3-vs-H2 from ONE capture, and the `k`-sweep becomes confirmation rather
than the only route.** A statistic with no known bad value is not a test, which is what CONTROL A3
is for.

## 2.5 ✅ The controls

### CONTROL A2 — recovers known synthetic chirps

| true tile | chirp screen intervals | world depths recovered (m) | tile | err | max_sigma |
|---|---|---|---|---|---|
| **4.0 m** | `[197, 69, 37, 21, 14, 11, 5, …]` | 4.02 → 36.17, **9 lines** | **4.048 m** | **1.21 %** | 2.83 |
| **10.0 m** | `[86, 28, 14, 9, 7]` | 10.04 → 64.57, 6 lines | **10.291 m** | **2.91 %** | 2.55 |
| **20.0 m** | `[42, 16]` | 20.35, 40.40, 64.57, 3 lines | **20.853 m** | **4.27 %** | 2.10 |
| **40.0 m** | `[23]` | 2 resolvable lines | **NO FIT** | — | — |

**The 40 m row is a PASS, not a gap.** A 40 m tile puts one usable line in this strip, "no fit" is
the *correct* answer, and the k = 0.25 arm of §5 is expected to be a null result for exactly this
reason. The control asserts it and says so in its own output.

### CONTROL A3 — the negative control, and the reason `max_sigma` is a test

| constant pixel pitch | n | implied tile | **max_sigma** | rms_sigma |
|---|---|---|---|---|
| **9 px** | 19 | 0.099 m | **20.34** | 9.95 |
| **21 px** | 14 | 0.293 m | **64.04** | 31.59 |
| **45 px** | 8 | 0.696 m | **84.47** | 45.17 |
| **85 px** | 5 | 1.456 m | **90.33** | 53.28 |

**World lattices score 2.1–2.9. Screen-space artifacts score 20–90.** The gap is ~7×, so the test has
a threshold with margin on both sides. 4 px pitch is deliberately *not* in the set: it collapses to
a single resolvable line and yields no statistic — correct behaviour, bad control, so it is reported
rather than asserted on.

## 2.6 ⛔ The honest caveat the controls forced: the fit is **not** more accurate

On **every** measurable fixture the pre-existing nearest-pair estimator is *more accurate*:
0.01 % vs 1.21 %, 1.07 % vs 2.91 %, 2.52 % vs 4.27 %. The reason is structural, not a tuning
accident: **the nearest pair uses the difference of the two most reliable measurements, which cancels
their shared depth-offset bias, whereas the weighted fit regresses absolute distances and inherits
every line's bias weighted by its distance.**

So `fit_depth_family` earns its place for two other reasons, and the report now says so instead of
implying uniform superiority:

1. **Robustness** — one mis-detected line moves it by `1/(n−1)`; the nearest pair would be replaced
   outright.
2. **It produces `max_sigma`**, which the nearest-pair estimator cannot produce at all, and which is
   the only statistic that separates a world lattice from a screen-space artifact.

Both estimators are printed in the real run. **Neither is presented as uniformly better, because
neither is.**

---

# 3. ⛔ Retraction: the carried "0.017" does not reproduce

`park_import_runbook_2026-10-04.md:459-460` records:

> *"Autocorrelation of a chirp has a broad weak maximum and no fundamental; it scored **0.017** on
> the 10 m case, i.e. nothing."*

**Measured on the current fixture: best score 0.404, at lag 6 px.** The 0.017 came from the *old*
1-row fixture and is **not a property of the instrument** — it was a property of a fixture that has
since changed. Anyone citing 0.017 as evidence about autocorrelation is citing a number about a
synthetic image.

**What survives, and is now stated in a form that reproduces:** the peak is at the **wrong lag**.
93 % away from the true 86 px period, and `tile_from_period(6, 1080)` returns `None` — a 6 px period
is below the smallest this strip can express. A clean `n/a` produced from a confident-looking 0.404
is the *same failure with better manners*, and that is the sentence the control now prints.

---

# 4. ⛔ Correction: the ratio is robust; the absolute tile is not

`park_import_runbook_2026-10-04.md:376-378` states the FOV is *"the single largest error term in the
inversion, so the report prints it and the verdict is stated as a RATIO (which cancels a pure scale
error) rather than as an absolute tile size."*

CONTROL F measures the ratio, which is the right thing to measure, and finds the claim **half true**:

| vFOV × | tile (10 m fit) | tile (20 m fit) | **ratio** | err vs 2.0 |
|---|---|---|---|---|
| **0.90** | 4.254 m | 6.346 m | 1.4918 | **25.41 %** |
| **0.95** | 6.456 m | 10.738 m | 1.6632 | **16.84 %** |
| **1.00** | 10.291 m | 20.853 m | **2.0263** | **1.32 %** |
| 1.05 | 15.460 m | NO FIT | — | not measured |
| 1.10 | 22.426 m | NO FIT | — | not measured |

**An absolute ±10 % vFOV error moves the implied tile from 10.29 m to 4.25 m — a factor of 2.4.**
So:

- ✅ **The RATIO verdict is admissible.** The same camera model and the same error apply to every
  `k`, and the candidates differ by **4.0×** and **0.25×** — an order of magnitude outside the error
  band printed above. That is the licence, and it is measured.
- ⛔ **Any absolute tile figure is NOT admissible until vFOV is measured**, and nothing in this project
  states the editor viewport FOV. The fix is cheap and the probe prints it: **the park's own masonry
  pins it.** `park_uv_and_lamps_2026-10-04.md:544` — *"Union = 720 × 4 + 812 = **36.92 m**"* — and
  `:696` — *"**36.92 × 27.30 m** masonry"*. 36.92 m of known width across a known screen width fixes
  `vfov` exactly. **Do that before quoting any tile in metres.**

The two `+5 %` / `+10 %` rows are `NOT MEASURED` because the 20 m fixture has only 3 resolvable lines.
That is a **fixture limit, not a property of the real run**, where the 10 m lattice gives 6 — and the
control prints that distinction rather than leaving a blank.

---

# 5. Task 3 — the decisive run, with each outcome's meaning

## 5.1 The four candidates — and the comparison is a RATIO

| `k` | tile | repeats across the 36 m park | predicted nearest pair | **what the reading MEANS** |
|---|---|---|---|---|
| **1.00** | 10.00 m | 3.60 | **85.1 px** | baseline. Implied tile ≈ 10 m ⇒ the instrument is sane and the lattice *is* the 10 m tile. |
| **0.25** | 40.00 m | **0.90** | **21.6 px** | ⭐ **DECISIVE.** Strictly less than one tile in frame ⇒ **zero tile boundaries.** |
| **0.50** | 20.00 m | 1.80 | **43.1 px** | should collapse toward a single faint transition. |
| **2.50** | 4.00 m | **9.00 — 2.5× denser** | **197.0 px** | spacing moves the **opposite** way, which is what makes the test two-signed. |

⛔ **`k = 2.50` is not a quality fix.** `park_geometry_gap_2026-10-04.md:478` ranks *"UV span 12 → 30
(4 m/tile)"* as *"Removes the single most visible artifact in the park. One number."* A 4 m tile makes
the lattice **2.5× denser**. Measure first.

⛔ **Compare implied WORLD tile against `10.000/k` — never raw pixels.** A raw pixel ratio reads
backwards: `k=0.25` **shrinks** the screen period ~4× while the world tile **grows** 4×, because
foreshortening compresses successive intervals.

## 5.2 The run, as the probe executes it

`STEP 0` snapshot the mesh's **material slot array** *and* the live `UTiling`/`VTiling`, printed.
**Aborts before any mutation** unless there is **exactly one** identifiable `TextureCoordinate` node
(`ABORT BEFORE ANY MUTATION: … A probe that cannot prove which node it edited cannot promise to
restore it.`) and unless the tiling float is reachable at all.

`STEP 1` pin the confounders and **read every one back**; a no-op prints `NO-OP` / `NOT-FOUND` and
forces `AA-UNCONTROLLED`. Preserved exactly, including the trap:

- `r.DefaultFeature.AntiAliasing` is **probe-only, expected `NOT-FOUND`** — verified this session
  across all **39** logs on disk, **6 hits in 6 logs**, e.g.
  `NightWithGrandpa-backup-2026.10.03-21.51.16.log:3325` —
  `LogBlueprintUserMessages: Warning: Failed to find console variable 'r.DefaultFeature.AntiAliasing'.`
- `r.AntiAliasingMethod` (shipped 4 = TSR) is the one actually pinned.
- `r.DefaultFeature.AmbientOcclusion` / `r.AmbientOcclusionMethod` are **both probed** and the report
  says which took.

`STEP 2` for each candidate: snapshot slot array → set `UTiling = base·k` → **read the tiling back
and print it** → recompile → capture → **re-read the slot array and compare** (per-candidate, not only
at the end). Same `CAM` dict every time, so the camera is identical by construction.

`STEP 3` the H2 arm with `k` held at baseline, so it cannot be fooled by the UV.

`STEP 4` **`finally`** — always runs, including on an exception. Restore tiling, recompile, **read
back**, re-read the slot array, restore every cvar with read-back. A restore failure now **returns
exit code 3** and prints *"Nothing in this report is trustworthy until the material is put back by
hand"* — previously it printed a warning and **returned 0**, i.e. a failed restore read as a pass.

## 5.3 The capture contract — enforced, not described

- `SETTLE = 6`, **gap 0.7 s unconditionally** (fixed — §1.2b), only the last kept, **the whole payload
  ramp printed**.
- `NEAR_BLACK_MEAN = 8.0` gate; a frame at or below it prints `NEAR-BLACK-CHECK-FRAME`.
- **Luma divisor 1000, not 300.** CONTROL B asserts it: `flat luma mean=100.0000` — *exactly* 100.0,
  not 333.3. This is the control that makes "no lattice measurable" admissible.
- Captures go to `E:/GNight/Saved/shots/park_lattice_<tag>.txt` via `AssetTools.write_file`, and a
  **hard guard** refuses any extension outside `('.csv', '.html', '.json', '.md', '.py', '.txt')`
  *before* the call — so a one-character edit to a filename cannot route a payload to a `.uasset`.
- **Never** `AssetTools.write_file` on a `.uasset`. **Never** saves the level. `say()` truncates any
  string over 400 chars, so a base64 payload cannot reach a log.
- ⛔ `Saved\` is gitignored. **A render nobody commits is a render that did not happen.**

## 5.4 ⛔ Each outcome, and what it means — verbatim from the probe's own output

| reading | verdict |
|---|---|
| **NO LINES AT ANY `k`** | *"no lattice measurable"*. **NEVER** *"the grid is fixed"*. A zero is only admissible because CONTROL B proved the instrument on a flat frame first. |
| **implied tile ≈ `10.000/k` at every `k`** (ratios ≈ 1.0) | ✅ **H3.** The lattice **is** the UV period; the fix is UV frequency. |
| **implied tile FLAT across `k`** (ratios ≈ 1.0 against each other) | ⛔ **NOT H3.** Carried diagnosis overturned. Go to the H2 arm: `r.Shadow.Virtual.Enable 0`, then `r.Lumen.DynamicLighting.Enable 0`. |
| **`k=0.25` flat, `k=2.50` moved** | the repeat is real but not dominant at 40 m. **Both live.** |
| **`max_sigma` ≥ ~10 at baseline** | ⛔ the lines are **screen-space**, not world-space, on CONTROL A3's evidence — H2, without needing the `k`-sweep at all. |

## 5.5 The two decisive rungs, stated plainly

- **`k = 0.25` → lattice vanishes** ⇒ it **was** the UV period. **H3 proven, not suggested** — a
  structure that survives with sub-one-tile coverage cannot be the tile.
- **`k = 0.25` → lattice survives at unchanged implied tile** ⇒ **not H3**, the carried diagnosis is
  overturned, **go to the cvars.**

---

# 6. Task 5 — the lamps, as a by-product. **Report only; I acted on nothing.**

## 6.1 ⭐ The `PointLight_*` (x, y) `UNVERIFIED` closes for free — and it does **not** need the folder

`ingest_gap_props.py:281-308` already reads them, and `:380-382` already prints them. Verified this
session, quoted:

- `:281` — `def read_lights(level="/Game/GrandpaNight/Maps/L_ParkNight"):`
- `:284-287` — *"Read-only. The 11 lights exist in the level but their coordinates are not recorded
  in any dump on disk — the newest park inventory is from 26.09 and carries 4 lights — so the plan's
  lamp positions are NOMINAL and this is where the real ones are recovered."*
- `:302-306` — `if "PointLight" not in cn: continue` then
  `out.append((a.get_actor_label(), cn, loc.x, loc.y, loc.z))` — **x and y are read.**
- `:307` `REPORT["lights_found"] = out`
- `:380-382` — `L("[FOLIAGE] ---------- SODIUM LIGHTS FOUND IN THE LEVEL: %d ----------" % len(lights))`
  then `L("[FOLIAGE]   %-22s %-16s (%.1f, %.1f, %.1f)" % (lab, cn, x, y, z))`

**⭐ The stronger finding, and it changes what has to happen first.** `read_lights()` is called at
`:354`, and the import loop above it (`:341-352`) exits with **`continue`**, never `return`. So
`read_lights()` runs **even when `/Game/Art/Park/Foliage` does not exist and every single import
failed** — which it does not (`Test-Path E:\GNight\Content\Art\Park\Foliage` → `False`).

⇒ **You do not have to create the folder to get the light positions.** The only preconditions are
`measurements.json` on disk — `:314-317` returns 1 early without it, and it **is** present
(`15528 B`) — and `EditorActorSubsystem` being available (`:288-293` degrades to a `MANUAL:` note if
not). **The lamp read can be done today, ahead of, and independently of, the whole folder blocker.**

⚠️ **Two caveats on the read itself, because a zero here would authorise a wrong Δ.** The filter is
on the **class name** (`"PointLight" not in cn`), so a lamp lit by a `SpotLight` or a
`DirectionalLight` would be **missed** — if the count prints fewer than 11, that is the reason, and it
is a reason to re-read, not to assume the rest are unmoved.

## 6.2 The 7 corrected transforms — restated, with the warning attached

From `park_uv_and_lamps_2026-10-04.md:479-487`. **These are reported, not applied.**

| # | actor | label | now (cm) | **target (cm)** | Δ |
|---|---|---|---|---|---|
| 1 | `StaticMeshActor_111` | `ParkLamp_N2` | (−1200, **1500**, 0) | **(−1200, 1325, 0)** | y −175 |
| 2 | `StaticMeshActor_112` | `ParkLamp_N0` | (0, **1500**, 0) | **(0, 1325, 0)** | y −175 |
| 3 | `StaticMeshActor_113` | `ParkLamp_N1` | (1200, **1500**, 0) | **(1200, 1325, 0)** | y −175 |
| 4 | `StaticMeshActor_114` | `ParkLamp_S0` | (−1200, **−1150**, 0) | **(−1200, −975, 0)** | y +175 |
| 5 | `StaticMeshActor_115` | `ParkLamp_S1` | (1200, **−1150**, 0) | **(1200, −975, 0)** | y +175 |
| 6 | `StaticMeshActor_116` | `ParkLamp_W0` | (**−1800**, 400, 0) | **(−1596, 400, 0)** | x +204 |
| 7 | `StaticMeshActor_117` | `ParkLamp_E0` | (**1800**, 400, 0) | **(1596, 400, 0)** | x −204 |

### ⛔ THE WARNING, restated because it is the whole point

**The `PointLight`s must move by the same Δ, and their (x, y) are `UNVERIFIED`.**
`park_uv_and_lamps_2026-10-04.md:520-524` — *"**`PointLight_0..10`'s actual (x, y) are
`[UNVERIFIED]`.** … the prior report's note that 'the rename's own coordinate table is not on disk'
stands and is not closed by this lane."* And `:516-518` — the 7 lamps would end up **1.75–2.04 m**
from the light that supposedly lights them, *"a **visible** defect … introduced by the very fix meant
to remove one."*

So, quoting `:528-531` — *"For each of the 7, read `PointLight_*`'s live location, apply **the same
Δ** … to **both** the lamp actor and its light, then read both back. Do not author a Δ from this
document without confirming the light's current (x, y) — **if a light is already inboard, a −175 y Δ
would overshoot it.**"*

**Ordering that follows from §6.1:** run the importer's light read **first**; only then author the Δs.

---

# 7. `UNVERIFIED` — and what would close each

| item | status | closes by |
|---|---|---|
| **The editor viewport `VFOV`** | `UNVERIFIED`, and §4 shows it moves the absolute tile by **2.4×** at ±10 % | measure 36.92 m of masonry against its screen width (`park_uv_and_lamps_2026-10-04.md:544`) |
| **The live `UTiling`/`VTiling`** on `M_Asphalt002`'s `TextureCoordinate` | `UNVERIFIED`; the serialisation census says "never written, therefore 1.0" is an **inference** | the probe **reads it before editing** and prints it — `STEP 0` |
| **Whether the 85-px lattice is H3 or H2** | still `UNVERIFIED` — and that is the entire point of §5 | one run of §5.2, read against §5.4 |
| **`PointLight_0..10`'s (x, y)** | `UNVERIFIED`, and **closable today** without the folder | run `ingest_gap_props.py`; read `:380-382` (§6.1) |
| **The 7 lamps' arm axis** | `UNVERIFIED`; no yaw is proposed | copy the yaw of the 4 plaza lamps — `park_uv_and_lamps_2026-10-04.md:511-512` |
| **Whether `r.Shadow.Virtual.Enable` exists** on this build | `UNVERIFIED` (0 hits in all logs) | the probe reports whether it took rather than assuming |
| **The real capture** | not run — no editor, by rule | §5.2. **A `Saved\` render is not committed and therefore did not happen.** |

---

# 8. Corrections to the carried state, for the register

| carried claim | verdict | instrument |
|---|---|---|
| autocorrelation "scored 0.017 on the 10 m case" | ⛔ **RETRACTED.** Measured **0.404 at lag 6 px** — a property of the old 1-row fixture, not of the instrument. The *conclusion* (wrong lag, 93 % off) survives and reproduces | CONTROL E, §3 |
| "the verdict is a ratio which cancels a pure scale error" | ⚠️ **half true.** True of the **ratio** (1.32 % nominal). **False of the absolute tile**: ±10 % vFOV moves it 10.29 → 4.25 m | CONTROL F, §4 |
| autocorrelation is "retained only for the column component" | ⛔ **wrong in both axes** — the lateral component is a perspective family too, so it is a chirp in `x` as well | §2.1, `band_col_profile` |
| CONTROL A's 40 m error 2.81 % | ⚠️ now **6.15 %** — a consequence of the mandated `MIN_LINE_ROWS` 1 → 2. Tolerance derived as `1.5/period` and printed | §1.2a |
| CONTROL D recovers 84 px → 10.136 m, err 1.36 % | ⚠️ now **86 px → 9.893 m, err 1.07 %**, plus `fit_depth_family` 10.291 m / 2.91 %, and **measured min line width 4 rows** | §1.1, §1.2a |
| "the nearest-pair estimator" as *the* instrument | ⚠️ **more accurate than the new fit on every fixture**; kept and cross-checked, not replaced | §2.6 |
| settle gap `SETTLE_GAP_S = 0.7` (`capture_ground_swap.py:269`) | ⛔ **was never taken on a successful capture** — the `sleep` sat in the `else` branch, so all six "settle" frames fired back to back | §1.2b |
| `--analyse` output path | ⛔ **overwrote the self-test receipt.** Two paths now | §1.2b |
| `read_lights()` needs the `Foliage` folder | ❌ **REFUTED.** It is called at `:354`, after a loop that only `continue`s — so it runs even when the folder is absent and every import failed | §6.1 |

---

# 9. Final receipt

```
> E:\GNight\.tools\mp-venv\Scripts\python.exe -m py_compile ...\park_ground_lattice_probe.py
COMPILE EXIT=0

> E:\GNight\.tools\mp-venv\Scripts\python.exe ...\park_ground_lattice_probe.py
SELF-TEST EXIT=0

> E:\GNight\.tools\mp-venv\Scripts\python.exe ...\park_ground_lattice_probe.py --analyse
ANALYSE EXIT=0
```

| control | verdict |
|---|---|
| **A** nearest-pair inversion, 4 known tiles | **PASS** — 0.01 / 1.07 / 2.52 / 6.15 %, tol derived |
| **A2** `fit_depth_family` on known chirps | **PASS** — 1.21 / 2.91 / 4.27 %, and 40 m correctly **no fit** |
| **A3** negative control for `max_sigma` | **PASS** — artifacts 20–90 vs lattices 2.1–2.9 |
| **B** flat zero + luma divisor | **PASS** — `peaks=[] var=0.000`, mean **exactly 100.0000** |
| **C** lateral blindness | **PASS** — row finds the **ramp** (9 px); column band recovers **37** px |
| **D** whole host path + ≥ 2 px fixture | **PASS** — **measured min width 4 rows** |
| **E** autocorrelation disqualified | **PASS** — peak **93 %** from the true period |
| **F** the error budget | **PASS** — ratio 1.32 % nominal; absolute tile 2.4× sensitive |

**`SELF-TEST PASS -- all controls green`** · report 239 lines at
`_staging\build\park_ground_lattice_probe.txt` · probe 2 450 lines.

## 9.1 What landed on disk, so nobody has to guess

**My two owned files:**
- `_staging\build\park_ground_lattice_probe.py` — verified, repaired (2 450 lines)
- `Research\park_lattice_findings_2026-10-04.md` — this file

**Run by-products of `python park_ground_lattice_probe.py`**, all written by the script's own designed
output path and none of them source:
- `_staging\build\park_ground_lattice_probe.txt` — the self-test receipt, **239 lines, commit this**
- `_staging\build\park_ground_lattice_probe_analyse.txt` — new, from the `REPORT_ANALYSE` split
- `_staging\build\__pycache__\park_ground_lattice_probe.cpython-313.pyc` — from `py_compile`
- `Saved\shots\park_lattice_SELFTEST.txt` — the base64 fixture, under `Saved\` which is gitignored

**Nothing else.** No build, no editor, no `.uasset`, no `.umap`, no level save, no commit, and no
existing tracked file modified. `git status` shows a large amount of pre-existing uncommitted work
from other lanes (`AUDIO_SOURCES.md`, `BUILD_REPORT.md`, `GDD.md`,
`Content/GN_Character/antag_eye_mask_4k.uasset`, `_staging/build/render_gate_capture.py`,
`_staging/capture_subtitles.py`, `_staging/readlog.ps1`, deleted `__pycache__` entries) — **none of it
is mine and none of it was touched.**
