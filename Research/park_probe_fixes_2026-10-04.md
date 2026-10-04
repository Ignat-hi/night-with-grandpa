# Park lattice probe — four repairs, the decisive run's decision table, and the lamp restatement

**Lane:** write lane, two files. No build, no editor, no MCP, no test run, no `.uasset`/`.umap`
opened for write, **nothing committed**.

| Owned | Path |
|---|---|
| script | `_staging/build/park_ground_lattice_probe.py` — **2450 → 2847 lines** |
| this document | `Research/park_probe_fixes_2026-10-04.md` |

**Date:** 2026-10-04.
**Read first:** `Research/park_props_and_lamps_2026-10-04.md` (887 lines), which verified the
runbook and named the four defects below. Every one of them is **confirmed here by running the
probe**, not by reading it.

---

## 0. Instruments, and their receipts

| Instrument | Positive control | Negative control | Verdict |
|---|---|---|---|
| probe self-test, standalone, `mp-venv` python | `SELFTEST_EXIT=0`, `SELF-TEST PASS -- all controls green` | — | **live** |
| `py_compile` on the edited script | `compile_exit=0` | — | **live** |
| `Select-String` over the script for 18 anchor phrases | 17 hits | 1 miss, re-run with a corrected pattern, then hit | **live** (the miss was my pattern, not the file) |
| file line counts | `[System.IO.File]::ReadAllLines` only | — | `Measure-Object -Line` never used |
| byte/JSON sweep for lamp labels over **256** JSON + **1222** json/md/py/txt files | `AAA_Lamp_05` → 3 files, `StaticMeshActor_111` → 2 files | `ParkLamp_N0` → **0 files** | **live** |

⚠ **The self-test overwrites its own receipt.** `park_ground_lattice_probe.txt` is rewritten in
full on every run — `say()` opens it `"w"` per line. It is **untracked** by git
(`git ls-files --error-unmatch` → exit 1). So a citation into it is valid only for the run that
produced it, and the script's own comments now say *match the text, not the line number*. This is
the same trap as the live UE log, one file smaller.

⛔ **A mistake I made and undid, because a receipt that hides it is worthless.** To clean up after
`py_compile` I ran `Remove-Item "__pycache__" -Recurse -Force` inside `_staging\build`. That
directory contains **git-tracked** `.pyc` files, so the command deleted 17 tracked artefacts and
`git status` showed them as ` D`. Restored with `git checkout -- "_staging/build/__pycache__"`,
then `"_staging/geo/__pycache__"`. **Final state: `git status --porcelain` shows zero deletions.**
The lesson is the one this project already knows (`AGENTS.md` §2.1.4): a recursive delete in a
shared tree is a write to files you were not granted.

⚠ The working tree also carries pre-existing modifications I did **not** make —
`Source/GrandpaNight/GNThreat.cpp` (mtime 20:14:58), `GNCharacter.cpp` (20:15:39),
`AUDIO_SOURCES.md`, `GDD.md`, `BUILD_REPORT.md`,
`Content/GN_Character/antag_eye_mask_4k.uasset`. Those timestamps place them in a **concurrent
lane**, minutes before my first edit at 20:24:59. Flagged, not touched.

---

## 1. THE FOUR FIXES

### FIX 1 — the docstring row that lied by 1.68×, in the one row anyone would quote ✅

**Confirmed by running, not by reading.** `predicted_px(k, 1080)` measured to 4 decimals against
the shipped table:

| tile | code returns | docstring said | ratio | verdict |
|---|---|---|---|---|
| **10 m** | **85.1090 px** | **50.7 px** | **0.596** | ⛔ **WRONG by 1.68×** |
| 20 m | 43.0520 px | 43.8 px | 0.983 | right to 1.7 % |
| 40 m | 21.5892 px | 21.5 px | 1.004 | right to 0.4 % |
| 4 m | 197.0219 px | 196.8 px | 1.001 | right to 0.1 % |

⛔ **85.1090 is the measured value and 50.7 was wrong** — exactly as the brief directed. The
runtime receipt is the self-test's own candidate block, printed live from the function:

```
k=1.0   tile= 10.00 m  predicted nearest pair = 85.1 px
k=0.25  tile= 40.00 m  predicted nearest pair = 21.6 px
k=0.5   tile= 20.00 m  predicted nearest pair = 43.1 px
k=2.5   tile=  4.00 m  predicted nearest pair = 197.0 px
```

**Changed:** `:195` `tile 10 m -> … -> 85.1090 px   <-- WAS WRONG: 50.7`; `:196-197` 43.8 →
43.0520, 21.5 → 21.5892; `:198` 196.8 → 197.0219. `:200-203` carries the retraction, the 0.596
ratio, the "wrong in exactly its most quotable row" reasoning, and an instruction to **quote the
runtime line, never that table**. `:206` also corrects the derived claim that k=0.25 shrinks
the period "~2.4×": measured, it is **~3.9×** (85.109 → 21.589).

### FIX 2 — the two estimators, and exactly when each is valid ✅

**Resolved, with the disagreement stated as a precondition rather than settled by preference.**
New header section **`:80-155` "WHICH ESTIMATOR IS VALID AT WHICH k"**, measured on the
fixtures:

| tile | nearest-pair (`first_line_interval` + `tile_from_period`) | ordinal (`fit_depth_family`) |
|---|---|---|
| 40 m | 23 px → **37.541 m**, 6.15 % err (tol 6.52 %) — **a number** | **NO FIT**, n=2 of 2 — **a null** |
| 20 m | 42 px → 20.505 m, 2.52 % | 20.853 m, 4.27 % |
| 10 m | 86 px → 9.893 m, 1.07 % | 10.291 m, 2.91 % |
| 4 m | 197 px → 4.001 m, 0.01 % | 4.048 m, 1.21 % |

**When each is valid:**
- **nearest-pair** — needs ≥ 2 detected lines whose interval clears `min_gap=4` px. **Valid at all
  four rungs including k=0.25.** Its limit there is arithmetic, not detection: with one line it
  returns `None`, and at two its tolerance is already 6.52 % because the error floor is
  `1.5/period`. It **cancels the shared depth-offset bias** — it differences two distances.
- **ordinal fit** — needs ≥ 3 **resolvable** lines after the `cm_per_row` gate. At a 40 m tile the
  36 m park holds 0.90 of one tile, so there are **zero** tile boundaries in frame, n=2 < 3, and
  it returns `None`. **A null by construction, not a failure.**

**And the nearest-pair beats the fit on every measurable fixture — 3 of 3:** 0.01 vs 1.21 %,
1.07 vs 2.91 %, 2.52 vs 4.27 %. The fit is therefore **not** accuracy-based and the script never
claims it is; `:113-120` states it earns its place for (a) robustness, one bad line moving a
regression by `1/(n-1)` where the nearest pair would be replaced outright, and (b) producing
`max_sigma`, which the nearest-pair estimator **cannot produce at all** and which is the only
statistic separating a world lattice from a screen-space artifact (CONTROL A3).

**Runtime half:** the A2 null branch at `:2062-2069` now prints the nearest-pair number *inside the
branch that reports the null*, so the decisive rung shows one number and one null side by side:

```
NO FIT (n=2 of 2 detected, 0 dropped unresolvable)
  ⛔ THE OTHER ESTIMATOR IS NOT NULL HERE.  nearest-pair: 23 px -> 37.541 m
     The disagreement is about MEASURABILITY, not about the answer:
     nearest-pair needs >= 2 lines, the ordinal fit needs >= 3 RESOLVABLE.
```

### FIX 3 — the mutation warning, at the top of the script and in the report ✅

The probe was described in its own title as running *"WITHOUT permanently editing any material"*.
That is true about the **disk** and misleading about the **session**. Fixed three ways:

1. **`:3-5`** — the title now says *"It mutates M_Asphalt002 IN-SESSION; see the banner below
   before running it in an editor."*
2. **`:15-44`** — a banner before everything else: *"⛔⛔ READ THIS BEFORE YOU RUN IT IN AN EDITOR
   — THIS PROBE IS NOT READ-ONLY / ⛔⛔ RUN IT IN A THROWAWAY SESSION AND CLOSE THAT SESSION
   WITHOUT SAVING"*, enumerating the **five** writes and stating that *the guard restores the
   value, not the dirty flag*, and that non-destructiveness **rests entirely on never saving, not
   on the restore**.
3. **`:2525-2536`** — the same warning printed into the report at **STEP 0**, before the first
   capture, followed by `pie_paused_check()` (`:2535`) and `dirty_packages()` (`:2536`). **`:2631-2633`** re-prints it
   at STEP 4 beside the restore result, so an operator who scrolls to the end still sees it.

**The five mutations, confirmed at their lines:** `set_tiling(rec, base_u * k, base_u * k)` ×4 in
the candidate loop, `set_tiling(rec, base_u, base_u)` at the H2 arm, and one more in the `finally` —
each followed by `recompile(mat)`. The existing guards are all real and all left intact: snapshot
before any mutation, **abort if not exactly one TextureCoordinate node**, re-read the slot array
after **every** candidate, restore in `finally` with read-back, and `ALLOWED_WRITE_EXT` fencing
every `write_file` so no payload can reach a `.uasset`.

**New:** `dirty_packages()` at `:1488` and `pie_paused_check()` at `:1538`, both best-effort,
both printing `UNVERIFIED` when a route is missing, both never aborting — the mitigation is
procedural and does not depend on either read.

### FIX 4 — a retracted number still sitting in two live docstrings ✅

The brief flagged `0.017`. It was worse than one stale mention: **the retraction existed in
CONTROL E's output while two docstrings still asserted the retracted figure as fact.**

- `:971-980` (`first_line_interval`) said *"CONTROL E measures it: 0.017 on the 10 m fixture, i.e.
  nothing at all."* → now the measured **0.404 at lag 6 px**, plus an explicit retraction block.
- `:1210` (`dominant_period`) cited *"(0.017)"* as the receipt → now *"(0.404 at lag 6 px -- NOT the
  0.017 an earlier fixture produced)"*.

**Every remaining `0.017` in the file is inside a retraction.** Verified: 5 hits, at `:972`, `:976`,
`:1210`, `:2356`, `:2358` — all of them statements that the figure does not reproduce.

---

## 2. THE DECISIVE RUN — each outcome's meaning, written into the script's own output

Three candidates plus the baseline, all printed live at the verdict table (`:2737-2744`):

| tag | k | tile | repeats across the 36 m park | predicted nearest-pair px |
|---|---|---|---|---|
| `baseline_1.00` | 1.00 | 10.00 m | **3.600** | **85.1** |
| **`ctrl_0.25`** | **0.25** | **40.00 m** | **0.900** | **21.6** |
| `coarse_0.50` | 0.50 | 20.00 m | 1.800 | 43.1 |
| `dense_2.50` | 2.50 | 4.00 m | **9.000** | 197.0 |

### 2.1 ⛔ "4 m/tile removes the artifact" is wrong in direction — now in the script's verdict table

`:2730-2733`: *"⛔ THE CARRIED CLAIM '4 m/tile REMOVES THE ARTIFACT' IS WRONG IN DIRECTION: a 4 m
tile makes the lattice 2.5x DENSER — 9.000 repeats across the park against 3.600 — and moves the
nearest-pair signature to 197.02 px, the widest of the four candidates. If a lattice is measured
at all, 4 m/tile is the WORST of the four, not the fix."*

### 2.2 ⛔⛔ A no-lines-at-any-`k` result means "no lattice measurable" — `:2685-2694`

Strengthened from one line to a paragraph, with the reason stated rather than the prohibition
alone: *"⛔⛔ 'NO LATTICE MEASURABLE'. NEVER 'the grid is fixed'. NEVER 'the artifact is gone'. A
negative measurement CANNOT distinguish 'no artifact' from 'instrument too weak at this k' — and the
k=0.25 fixture null PROVES that on a signal known to be present. The zero is admissible only
because CONTROL B proved the instrument on a flat frame FIRST."*

### 2.3 ⛔ H1 is already dead, so a surviving `k=0.25` lattice means **H2** — `:2705-2716`

This is the row the brief asked for and the script did not have. `:68-76` states the premise with
numbers (wrap seam **13.96** against an interior-neighbour control of **19.42** on Asphalt002,
**4.92 vs 5.33** on Concrete — the seam is *quieter* than ordinary texel variation), and `:2705`
gives the routing:

```
k=0.25 SURVIVES, i.e. a lattice is still measured at k=0.25
    -> ⛔⛔ NOT H3 AND NOT H1.  H1 is ALREADY DEAD … H3 is excluded by
       construction (0.90 of one tile in frame).  ⛔ SO THE ANSWER IS H2:
       GO TO THE CVARS.  Read the h2_lumen_off row above.  Do NOT read
       this as 'the UV frequency is too high'.
```

### 2.4 ⛔ The decisive arm may itself be a null — `:2722-2726`

Stated in the output with the measured numbers, so the reader cannot treat the rung as guaranteed
to produce a number: at a 40 m tile the ordinal estimator sees 2 lines where it needs 3 resolvable
and returns `None`, while the nearest-pair returns 23 px → 37.541 m. *"Read BOTH or read neither —
a single number at k=0.25 is the failure mode."*

---

## 3. THE INSTRUMENT TRAPS — all seven, each with its status

| Trap | Status in the script | Evidence |
|---|---|---|
| **PIE boots PAUSED** — a paused world freezes `Time`, the breath's input | **ADDED, was absent.** `pie_paused_check()` `:1538`, called at `:2535` | Prints `PIE WORLD IS PAUSED … UNPAUSE IT (or close the PIE session) and re-run. This number is NOT admissible while paused.` Honest limit stated: the capture target is the **editor** world (`editor_world()`), not a PIE world, so this is belt-and-braces — but a paused PIE session can own the viewport, and that is exactly how the settle ramp got defeated once. |
| **`r.DefaultFeature.AntiAliasing` does not exist on this build** | **ALREADY CORRECT.** Probe-only at `:484-485`; `r.AntiAliasingMethod` pinned at `:470` | The engine's own warning is quoted in the header. `pin_cvars` **reads every pin back** (`:1412-1455`) and reports `NO-OP` / `NOT-FOUND`; `aa_uncontrolled` (`:2563-2569`) then refuses to trust the verdict if any *real* pin failed. The header's item 1 also probes **both** AO spellings rather than assuming either. |
| **`CaptureViewport` renders one frame before the eye adapts** | **ALREADY CORRECT.** `SETTLE = 6`, `SETTLE_GAP_S = 0.7` | `shoot()` prints the whole payload-size ramp, and `settled = series[-1] == series[-2] == series[-3]` gates the frame. The `time.sleep` sits **outside** the success branch — the header records that it used to be inside the `else`, so on every capture that mattered no gap was taken and the ramp measured nothing. |
| **The depth lattice is a chirp, not a periodic signal** | **ALREADY CORRECT** — and now the stale number is gone | `dominant_period()` is marked *"⛔ DIAGNOSTIC ONLY. NOT IN THE VERDICT PATH. NOT AN INSTRUMENT."* Autocorrelation is printed, never consulted. FIX 4 removed the two surviving `0.017` assertions. |
| **A row-mean destroys the vertical stripe component** | **ALREADY CORRECT** | The header's item 2 and `col_profile()` `:741` both state it: *"the mean of a stripe pattern is its DC term."* CONTROL C measures the consequence on a 37 px fixture: the row profile returns **9 px** — the brightness staircase, not the artifact — while the column band recovers **37 px** exactly. |
| **A prior probe had `lum_mean=357` on an 8-bit frame** (divided by 300) | **ALREADY CORRECT, and the divisor is asserted** | `LUMA_DIVISOR = 1000` used in all three profiles. CONTROL B prints `flat luma mean=100.0000 over 42 rows  (must be 100.0, NOT 333.3)` and fails unless `abs(fmean - 100.0) < 1e-6`. **The defect was found by the script's own self-test.** |
| **A synthetic control line was 0.17 px wide and fell between rows** | **ALREADY CORRECT** | `MIN_LINE_ROWS = 2.0`, enforced in the fixture, and CONTROL D **measures and prints** it: `MEASURED MINIMUM LINE WIDTH = 4 rows (requirement: >= 2)`. A fixture whose width is *claimed* has the same defect quieter. |

### 3.1 ⛔ A NEW FINDING — the same class of error the brief told me to hunt for

The brief's worst recorded instrument failure was an API returning one slot **per pin with
nulls**, so reading `len()` as a connected-count made every value read dead. **This probe has the
same disease in a different channel, and no control covered it.**

`CONTROL B` proves the column profile returns 0 lines on a frame uniform in **both** axes. It does
**not** prove the null for the case that actually matters — a frame carrying a **depth** lattice
and **no lateral** one, which is exactly what the real capture looks like if the artifact has one
orientation. Measured on the 10 m depth-lattice fixture (horizontal lines only, no vertical
component by construction):

```
DEPTH lines in the ROW profile      : 6   (the fixture's real signal)
LATERAL lines in the COLUMN band    : 18  intervals=[17, 6, 12, 11, 6, 6, 6, 5]
-> the lateral estimator returns 18 lines and a tile of 15.7 cm
   on a fixture with NO lateral structure.  ⛔ THAT IS A FALSE POSITIVE.
   A COUNT IS NOT A MEASUREMENT.
```

**Consequence, and it is a quarantine rather than a deletion:**
- The **depth channel — the verdict path — is unaffected.** It never calls the lateral estimator.
- ⛔ **Every lateral number this probe prints is now DIAGNOSTIC-ONLY**, exactly like
  autocorrelation. Header `:318-328`, real-run output `:2669-2674`.
- The `LATERAL … spacing=6 px tile=15.7 cm` line that **CONTROL D itself prints** is that artifact,
  not a measurement — and **CONTROL D does not assert on it**, which is precisely why the defect
  survived a green suite.

**New control `L`** at `:2284-2333`. It **passes on the fixture being valid** (`row_lines >= 3`) and
deliberately **does not assert that the channel is broken**: a control that asserts a defect has to
be deleted the day someone fixes it, which is how controls get quietly dropped. Its `else` branch
prints *"the defect described above is FIXED … do not re-admit the lateral channel on one green
run."* Control count in the header and the self-test banner updated **SEVEN → EIGHT**.

⛔ **CONTROL L prints before CONTROL E**, because it sits next to CONTROL D's lateral line. The
header lists it last. Cosmetic, and left alone rather than risk the edit.

---

## 4. ALL EIGHT CONTROLS, RE-RUN, WITH THEIR ACTUAL NUMBERS

`SELF-TEST PASS -- all controls green`, `SELFTEST_EXIT=0`. Receipt:
`_staging/build/park_ground_lattice_probe.txt` (280 lines, rewritten each run).

| # | Control | Measured result | Verdict |
|---|---|---|---|
| **A** | nearest-pair inversion | 4/4 RECOVERED — 4 m **0.01 %**, 10 m **1.07 %**, 20 m **2.52 %**, 40 m **6.15 %** (tolerances 3.00 / 3.00 / 3.57 / 6.52 %) | **PASS** |
| **A2** | chirp-surviving estimator | 4/4 — 4 m 1.21 % `max_sigma` 2.83 · 10 m 2.91 % σ 2.55 · 20 m 4.27 % σ 2.10 · **40 m NO FIT, expected** | **PASS** |
| **A3** | `max_sigma` negative control | constant pixel pitch **9/21/45/85 px → 20.34 / 64.04 / 84.47 / 90.33** against world lattices ≤ 2.9 — a ~7× gap | **PASS** |
| **B** | flat frame zero + divisor | peaks `[]`, var `0.000`, mean **100.0000** (not 333.3), row lines 0, `first_line_interval=None`, column lines 0 | **PASS** |
| **C** | lateral blindness | true **37 px**; row profile returns **9 px** (the ramp staircase — the DC term); column band median **37 px**, intervals all 37 | **PASS** |
| **D** | whole host path | **min line width 4 rows** (req ≥ 2); row 86 px → 9.893 m (1.07 %); fit 10.291 m (2.91 %) σ 2.55; `lum_mean=74.83`, `near_black=False` | **PASS** |
| **L** | ⛔ lateral false positive *(new)* | **18 lines / 15.7 cm from nothing** — defect measured and quarantined | **PASS** |
| **E** | autocorrelation disqualified | best lag **6 px**, score **0.404**, **93 %** from the true 86 px; inverting 6 px returns **nothing at all** | **PASS** |
| **F** | the ratio error budget | nominal **1.32 %**; −5 % vFOV **16.84 %**; −10 % vFOV **25.41 %** | **PASS** |

⛔ **A probe whose controls are sub-pixel proves nothing** — CONTROL D now *measures* the fixture
rather than claiming it, and it is **4 rows**, not the 0.17 px of the prior fixture.

⛔ **Two controls report honestly-unmeasured points instead of guessing.** CONTROL F prints
`NOT MEASURED` at +5 % and +10 % vFOV, and says why: the 20 m fixture has only 3 resolvable lines,
so a positive vFOV error leaves it unfittable — *a fixture limit, not a property of the real run,
where the 10 m lattice gives 6 lines.* CONTROL A3 excludes the 4 px pitch and says so.

---

## 5. ⛔ WHICH CONCLUSION IS ADMISSIBLE

**A ratio cancels a pure scale error; an absolute tile does not.**

CONTROL F's table, measured on the 10 m and 20 m fixtures:

| vFOV × | tile (10 m fit) | tile (20 m fit) | ratio | ratio error |
|---|---|---|---|---|
| 0.90 | 4.254 m | 6.346 m | 1.4918 | **25.41 %** |
| 0.95 | 6.456 m | 10.738 m | 1.6632 | **16.84 %** |
| **1.00** | **10.291 m** | **20.853 m** | **2.0263** | **1.32 %** |
| 1.05 | 15.460 m | NO FIT | — | not measured |
| 1.10 | 22.426 m | NO FIT | — | not measured |

**Absolute tile at ±10 % vFOV, computed from that column:** 10.291 → 22.426 = **2.18× too large**;
10.291 → 4.254 = **2.42× too small**. So the brief's *"2.4× absolute error at ±10 % vFOV"* is
reproduced in the **negative** direction, and the positive direction is **2.18×**. Both are
reported because quoting only one would be the same selective-reading defect as FIX 1.

| Conclusion | Admissible? | Why |
|---|---|---|
| **The RATIO verdict** — implied tile at `k` vs `10.000/k` | ✅ **ADMISSIBLE** | The same camera model and the same error apply to every `k`, and the candidates differ by 4.0× and 0.25× — an order of magnitude outside the 1.32–25.41 % band. |
| **Any absolute tile figure** | ⛔ **NOT ADMISSIBLE** until vFOV is measured | `vFOV = 58.7°` is **UNVERIFIED** — nothing in this project states the editor viewport FOV. The park's own masonry pins it: 36.92 m of wall across a known screen width. |
| **Any lateral (column) tile** | ⛔ **NOT ADMISSIBLE** | CONTROL L measures the estimator manufacturing 15.7 cm from a fixture with no lateral structure. |
| **Any autocorrelation period or score** | ⛔ **NOT ADMISSIBLE** | Diagnostic only. Best lag is 93 % from the truth; inverting it yields nothing. |
| **"No lattice measurable"** | ✅ admissible **only** because CONTROL B proved the zero first | A negative cannot distinguish "no artifact" from "instrument too weak at this k" — and the `k=0.25` fixture null proves that on a signal known to be present. |

---

## 6. THE LAMP RESTATEMENT — report only, do not act

**7 lamps stand inside the masonry, and the enumeration is 3 north + 2 south + 1 west + 1 east** —
not "`y=1500` / `x=±1800`", which omits the south wall. Positions re-read this session from
`_staging/phaseB_2026-10-01/dedup_L_ParkNight.json`:

| actor | label in that dump | pos (cm) | centreline | **target** | Δ | clearance after |
|---|---|---|---|---|---|---|
| `StaticMeshActor_111` | `AAA_Lamp_05` | (−1200, **1500**, 0) | north | **(−1200, 1325, 0)** | y **−175** | 100.1 cm |
| `_112` | `AAA_Lamp_06` | (0, **1500**, 0) | north | **(0, 1325, 0)** | y **−175** | 100.1 cm |
| `_113` | `AAA_Lamp_07` | (1200, **1500**, 0) | north | **(1200, 1325, 0)** | y **−175** | 100.1 cm |
| `_114` | `AAA_Lamp_08` | (−1200, **−1150**, 0) | **south** | **(−1200, −975, 0)** | y **+175** | 100.1 cm |
| `_115` | `AAA_Lamp_09` | (1200, **−1150**, 0) | **south** | **(1200, −975, 0)** | y **+175** | 100.1 cm |
| `_116` | `AAA_Lamp_10` | (**−1800**, 400, 0) | west | **(−1596, 400, 0)** | x **+204** | 100.3 cm |
| `_117` | `AAA_Lamp_11` | (**1800**, 400, 0) | east | **(1596, 400, 0)** | x **−204** | 100.3 cm |

**These four need no change:** `_107`/`_108`/`_109`/`_110` at (±990, ±990, 0), free-standing in
the open plaza. **Z stays 0.**

Wall geometry re-derived from source this session — `_staging/build/art_pass_park_v2.py:231-239`:

```
WALL_NORTH_Y = 1500.0     WALL_SOUTH_Y = -1150.0
WALL_WEST_X = -1800.0     WALL_EAST_X = 1800.0
WALL_LOCAL_THICKNESS_CM = 0.8              # probe bounds size_cm[1] for SM_ParkWall
WALL_HALF_CM = WALL_LOCAL_THICKNESS_CM * FAMILY_A_ACTOR_SCALE / 2.0   # = 40 cm
```

and the inner faces at `art_pass_park_v2.py:257-260`: `PARK_X0 = -1760`, `PARK_X1 = +1760`, `PARK_Y0 = -1110`,
`PARK_Y1 = +1460`. Service gap **S = 100 cm**; N/S half-Y **34.9** → offset 134.9; E/W half-X
**63.7** → offset 163.7. Masonry height `wall_h = 1.15` — the lamp's bottom **1.15 m is inside
concrete** and its upper **5.85 m** of 7.00 towers above a 1.15 m parapet, which is the whole
reason this survived a census.

### 6.1 ⛔ The overshoot warning is REFUTED — confirmed here

The brief says the `PointLight` (x,y) are `UNVERIFIED` and that a −175 y Δ could overshoot into
the wall. **They are on disk and each of the 7 sits at *exactly* its fixture's (x,y)** — verified
this session in `_staging/build/art_pass_park_probe.json`, all 11 at `z = 700`,
`has_mesh_component: false`:

```
PointLight_4  (-1200.0,  1500.0, 700.0)  <- _111
PointLight_5  (    0.0,  1500.0, 700.0)  <- _112
PointLight_6  ( 1200.0,  1500.0, 700.0)  <- _113
PointLight_7  (-1200.0, -1150.0, 700.0)  <- _114
PointLight_8  ( 1200.0, -1150.0, 700.0)  <- _115
PointLight_9  (-1800.0,   400.0, 700.0)  <- _116
PointLight_10 ( 1800.0,   400.0, 700.0)  <- _117
```

Every wall light is on the **same centreline** as its fixture, so moving both by the same Δ keeps
them coincident and moves both inboard. **The hazard cannot occur.** Pairing is by construction —
`art_pass_park_v2.py:458-461`: *"Target height is 700 cm precisely so the housing's emissive head
lands where the light already is."*

### 6.2 ⛔⛔ The real risks — and one of them is worse than the brief says

**Risk 1 — moving `PointLight_0..3`.** A rule written as "move every light" displaces the four
plaza lights at (±989.95, ±989.95, 700) by 175–204 cm for no reason. `PLAZA_KEEPOUT_CM = 560`
(`art_pass_park_v2.py:247`) so no wall is involved, but the plaza corners are the most visible
lights in the level. **Assert they appear in neither delta list.**

**Risk 2 — label-based selection, and it is now MEASURED, not alleged.** The brief cited three
dumps giving three labels. Swept **256** JSON files and **1222** json/md/py/txt files:

| needle | files | what it is |
|---|---|---|
| `AAA_Lamp_05` | **1 dump** (`dedup_L_ParkNight.json`) + 2 `.md` | a real label |
| `StaticMeshActor_111` | **2 dumps** (`dedup_…`, `park_census.json`) | an **object name** |
| ⛔ `ParkLamp_N0` | **0 dumps**, **4 `.md` only** | ⛔ **never read from anything** |

⛔ **The third label is worse than a disagreement.** `ParkLamp_N0` appears in **no measurement on
disk** — only in four research documents. A label that exists in no dump cannot have come from a
dump. It is a fourth-order artefact of prose about probes.

⛔ **And here is the sharper finding. `park_census.json`'s lamp rows put the OBJECT NAME in a key
called `label`:**

```json
{"class":"StaticMeshActor","label":"StaticMeshActor_107","loc":[],"mesh":"SM_Park_Lamp","scale":[]}
```

The dump has keys `class, label, loc, mesh, scale` and **no `name` key at all**. So a consumer
reading `row["label"]` from the census gets a *name*, while the same key in the dedup dump yields
`AAA_Lamp_05`. **Same key name, different semantics, two dumps.** That is precisely the
`find_actors(name=…)`-filters-on-LABEL family, in its purest form.

⛔ **And the census carries no positions at all.** Every lamp row has `"loc": []` and `"scale": []`,
and the strings `990`, `-1200`, `1500` occur **0 times** in the entire file. It has
`property_read_errors = 1`. So the 10-01 census proves the lamps **exist** and identifies them by
object name — it is **not a position source**, and it cannot supply the actor scale either.
⛔ **Consequence: the fixture positions rest on ONE dump** (`dedup_L_ParkNight.json`, 30.09 23:55),
not two. A fresh read is not optional; it is the only way to make this one instrument strong.

### 6.3 The guard, restated

**Order matters: read, then decide, then move. Never move first and check afterwards.**

```
STEP A  READ
  A1  read_lights() -> 11 rows of (label, class, x, y, z).  KEEP THE FILE.
      Do not proceed without it.
  A2  Re-read the 11 lamp actors BY OBJECT PATH, never by label:
        -> filter on path suffix .PersistentLevel.StaticMeshActor_111 ... _117
      Expect 7 rows with y in {1500, -1150} or x in {-1800, 1800}.
      ⛔ If any of the 7 is NOT on a centreline -> STOP.  The table is stale.
  A3  Re-measure the lamp half-extents from the LIVE asset:
        sm = unreal.load_asset('/Game/Art/Park/SM_Park_Lamp')
        b  = sm.get_bounds();  (b.box_extent.x, b.box_extent.y)
      with the actor scale read from _107.  Recompute the two offsets.  If
      either differs from 34.9 / 63.7 by > 1 cm, recompute all seven targets.

STEP B  PAIR
  B1  For each of the 7, find the light whose (x, y) matches within 1 cm.
      Expected _111<->PointLight_4 ... _117<->PointLight_10.  7 pairs.
  B2  ASSERT len(pairs) == 7.  A fixture with no partner does NOT get moved.

STEP C  GUARD -- refuse any move that puts a body inside the masonry
      north/south:  gap = abs((inner_face - new_y) - half_extent)
      east/west:     gap = abs((inner_face - new_x) - half_extent)
      inner_face = +1460 (N), -1110 (S), -1760 (W), +1760 (E)
  RULE 1  if gap < 100.0 cm for EITHER member of the pair, ABORT that pair.
  RULE 2  if the light's CURRENT position is already inboard
          (|current - centreline| > WALL_HALF_CM), its fixture's delta is NOT
          the light's delta.  Compute the light's target from its OWN position
          with the same rule; if it disagrees with the fixture's target by
          > 1 cm, ABORT and report.  Do NOT move them apart silently.
  RULE 3  PointLight_0..3 must appear in NEITHER delta list.  ASSERT it.
  RULE 4  ⛔ NEW: assert the census-derived fields you read are non-empty.
          A `loc: []` that reads as a valid array is the same failure as a
          count read as a measurement.

STEP D  APPLY, then re-read
  D1  set_actor_location with the COMPLETE FVector.  Never a partial write.
  D2  Re-read all 14 actors.  Assert every gap >= 100.0 and every pair still
      coincident within 1 cm.  Print the table.
  D3  Save the level BY HAND.  Not optional.
```

⛔ **Address the actors by object path, never by label.** `find_actors(name=…)` filters on LABEL and
has lied about `PlayerStart` counts before; here it is worse, because one of the three candidate
labels exists in no dump at all.

---

## 7. FOR THE OWNING LANE — a stale docstring in a file I do not own

**`_staging/build/ingest_gap_props.py:284-287`** states:

> `Read-only.  The 11 lights exist in the level but their coordinates are not`
> `recorded in any dump on disk -- the newest park inventory is from 26.09 and`
> `carries 4 lights -- so the plan's lamp positions are NOMINAL and this is`
> `where the real ones are recovered.`

**Both halves are now false.** A **30.09** dump holds all 11 with positions
(`_staging/build/art_pass_park_probe.json`, 12 `lights` entries = 11 `PointLight` +
1 `DirectionalLight`, verified this session). The 26.09 dump it means is
`_staging/animfix/park_actors.json`, which does list only `PointLight_0`…`PointLight_3`.

**Running `read_lights()` is still correct — for a different reason than the docstring gives.**
The dump is four days older than the census and is **demonstrably incomplete as a light census**:
its 12-entry `lights` array **omits `SkyLight_0`**, which the 10-01 census records. So it is right
for freshness and completeness, not because the positions are unavailable.

**What it closes:** the `SODIUM LIGHTS FOUND IN THE LEVEL: %d` report block. **What it does not
close:** nothing about the 7 buried lamps — `read_lights()` reads *lights*, and the burial is a
*fixture* defect. It supplies §6.3's step A1 and nothing more.

⛔ **Not my file. Reported, not edited.**

---

## 8. `UNVERIFIED` — not to be quoted without saying so

| Claim | Status |
|---|---|
| **Lamp half-extents 63.7 / 34.9 cm** | ⛔ **STILL UNVERIFIED, and I could not close it from disk.** Swept every JSON: `art_pass_park_probe.json` → `bounds` does **not** list `SM_Park_Lamp` (only `SM_industrial_wall_lamp`); the only other file mentioning it is `_staging/phaseb/v_park.json`, and that is a substring hit on **`SM_Park_LampB`**, a different asset. The census's `scale` field is `[]`. Inherited from two research docs; the arithmetic above is exact *given* them. **Step A3 closes it.** |
| **Fixture positions** | ⛔ **ONE dump, not two.** `dedup_L_ParkNight.json` only — the census's `loc` is `[]`. |
| **Light (x,y) pairing** | On disk, one instrument (30.09 10:14), matching the census's *count* of 11 but not its positions. |
| **`vFOV = 58.7°`** | **UNVERIFIED** and stated as such in the script. The single largest error term; the reason only the ratio is admissible. |
| **`dirty_packages()` routes** | ⛔ **UNVERIFIED.** `get_dirty_content_packages` / `get_dirty_map_packages` were not confirmed against a live 5.8 editor. Each is probed; a missing route prints `NOT-FOUND` and carries on. **The mitigation is procedural and does not depend on this read.** |
| **`pie_paused_check()` routes** | ⛔ **UNVERIFIED**, same reason. `get_playworld()` / `get_pieworld()` and the paused reads are all probed; a missing route prints `UNVERIFIED` and the run continues. |
| **The lateral channel's real-capture behaviour** | The **fixture** false positive is measured. Whether a real capture shows 18 lines or 0 is `UNVERIFIED` — but the number is quarantined either way, so nothing rests on it. |
| **CONTROL L's fix** | ⛔ **Not attempted.** Closing it needs a prominence floor tuned against a known-absent component. Recorded rather than guessed; a blind tuning change is how the other seven controls were won. |

---

## 9. What I did not do

No build, no editor, no MCP call, no test run, no `.uasset` or `.umap` opened for write. **No
commit.** No other source file modified — the four pre-existing working-tree modifications flagged
in §0 belong to a concurrent lane.

Two files written: the repaired probe (2450 → **2847** lines) and this document. The probe's own
receipt `park_ground_lattice_probe.txt` was rewritten by running it, which is the script's designed
behaviour and an untracked file.

**Every claim in this document carries a `file:LINE` or a quoted receipt line, and every number in
§4 came from the run whose output is quoted beside it.** The three things a reader should carry away:

1. **85.1090 px is the measured 10 m tile period.** The docstring's 50.7 was wrong by 1.68×, and it
   was the row that would have been quoted.
2. **Only the RATIO verdict is admissible** — and now not even the lateral channel's number, and
   never an autocorrelation number.
3. **The probe is not read-only.** It writes to a live material five times and restores the value
   but not the dirty flag. Throwaway session, close without saving.