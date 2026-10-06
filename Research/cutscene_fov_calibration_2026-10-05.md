# Cutscene FOV calibration — the 37.5° cone is refuted by ~2×, and the receipt's frames are not in correspondence with its own numbers

**Lane:** W9-2 (READ-ONLY measurement). **Date:** 2026-10-05.
**Question I was given:** calibrate the capture camera's half-FOV from the project, then recompute all
three cutscenes against it.

**Answer in one line:** the camera component's recorded FOV is **37.5°**, the frames behave as
**≈17.7°** (90 % interval **14.5–22.6°**), the certification is therefore built on a cone roughly
**twice as wide as the frame**, and — the thing I did not expect — **the receipt's per-frame camera
and subject numbers do not correspond to its own PNGs**, so no precise FOV can be certified from this
evidence at all. Only a range.

---

## 1. What the project says the FOV is (the recorded property)

The capture script is `_staging/build/w7_camcut_pie.py`. It reads the FOV live off the view target's
cine camera component:

```
_staging/build/w7_camcut_pie.py:432    cam = target.get_cine_camera_component()
_staging/build/w7_camcut_pie.py:434        rec["cine_fov"] = round(cam.get_editor_property("field_of_view"), 1)
```

Measured across all three receipts (`cine_fov` grouped over the `view_target_is_cine` samples,
counted with `[System.IO.File]::ReadAllLines`-parsed JSON, not `.Matches.Count`):

| receipt | unique cine states | `cine_fov` |
|---|---|---|
| `_staging/w7_pie/result_L_HomeDawn.json` | 28 | **37.5** on every state |
| `Research/evidence/cutscene_camcut_pie/after_w5/result_L_ParkNight.json` | 23 | **37.5** |
| `Research/evidence/cutscene_camcut_pie/after_w5/result_L_FactoryNight.json` | 26 | **37.5** |

Capture geometry, also measured rather than assumed:

- `_staging/build/w7_camcut_pie.py:136-137` — `SHOT_W`/`SHOT_H` default `1280`/`720`.
- `_staging/build/w7_camcut_pie.py:455` — `take_high_res_screenshot(SHOT_W, SHOT_H, path)`.
- **58 of the 59 PNGs in `_staging/w7_pie/` are exactly 1280×720** (the 59th is
  `CONTROL_captureTransform_levelviewport.png`, 1526×862). Aspect 16:9, matching
  `author_cutscenes.py:644` `SHOT_ASPECT = 16.0 / 9.0`.

The certification consumes it as a half-angle:

```
_staging/build/author_cutscenes.py:638-643
# The camera asset's horizontal half-FOV. MEASURED, not assumed: every receipt in
# Research/evidence/cutscene_camcut_pie/ records cine_fov=37.5 on all three cutscenes. Unreal's
# UCameraComponent::FieldOfView is a HORIZONTAL HALF-ANGLE, so 37.5 is compared directly against
# the off-axis angle and the frame is 75 degrees wide. ...
SHOT_HALF_FOV_H = 37.5
...
author_cutscenes.py:815                if off < SHOT_HALF_FOV_H:
```

So the chain is: a component property reads 37.5 → the comment asserts that property is a horizontal
**half**-angle → the cone is 37.5. **The first link is measured. The second link is an assertion about
engine internals, and this receipt's own renders refute it by a factor of ~2.**

---

## 2. The calibration

### 2.1 Instrument, and the three I rejected before this one

⛔ **Rejected — darkness-profile detector.** "Fraction of dark pixels per column." It failed its
control on the two frames I had already measured by eye: `n=20` eye **107** vs argmax **137**;
`n=8` eye **555** vs argmax **578**. Its implied half-FOV scattered **11.2°…43.9°** across frames.
Worse than useless — this is the same class of failure the previous lane documented
(`Research/cutscene_framing_verdict_2026-10-05.md` §1.2, where the ranges on stdev overlapped
completely).

⛔ **Rejected — vertical-edge centroid, fixed threshold 6.0.** Failed its control:
`n=0` eye 265 vs 304 (err 38), `n=20` eye 107 vs 68 (err 43). It was locking onto the single
strongest edge, not the body (run widths 4–13 px for a figure ~100 px wide).

⛔ **Rejected — pixel-identity lag test.** `n=8`/`n=9` and `n=12`/`n=13`/`n=14` have **identical**
recorded geometry, so with no capture lag they should be identical frames. They are not
(mean abs pixel diff 0.48–1.93), but the *different*-geometry pairs differ just as much (0.40–1.60).
**The noise floor exceeds the signal, so the test is inconclusive.** I am reporting it as a failed
instrument, not as a result.

✅ **Accepted — vertical-edge centroid, threshold = 0.30 × frame max, widest contiguous run.**
Validated against **my own eye labels**, taken from frames I opened individually with the `read`
tool:

| n | my eye | estimator | err | | n | my eye | estimator | err |
|---|---|---|---|---|---|---|---|---|
| 0 | 265 | 304 | 40 | | 9 | 458 | 440 | 18 |
| 5 | 352 | 358 | 6 | | 14 | 185 | 164 | 21 |
| 6 | 475 | 488 | 13 | | 20 | 107 | 68 | 39 |
| 7 | 543 | 534 | 8 | | | | | |
| 8 | 555 | 536 | 20 | | | | | |

**8 of 8 within ±40 px.** Accuracy carried forward: **±40 px**.

⛔ **Its known failure mode, and why it did not poison the result.** The estimator reported "a figure"
on all 28 states including `n=28` and `n=31` — where it had locked onto a **static hanging prop** at
x≈744 and a pergola at x≈642. I opened both frames: they are empty. So the estimator is valid **only
where the figure is present**, and every state it was used on was cross-checked against an eye label.

### 2.2 The number

Half-FOV implied per frame, restricted to **well-conditioned** states (|640 − x| > 300 px, so a
±40 px error maps to a small angular error — frames near frame-centre cannot discriminate 37.5 from
18 at all, which is precisely why the earlier estimate was unstable):

```
n   azimuth   offset px  ->  half-FOV
12   -11.106      394      17.69
13   -11.106      394      17.71
17   -19.199      615      19.92
18   -19.099      611      19.94
20   -17.604      572      19.55
21   -16.007      508      19.85
22   -14.244      509      17.70
23   -13.944      500      17.63
24   -13.744      512      16.98
25   -15.477      573      17.19
26   -17.113      619      17.66
```

Plus the less well-conditioned outliers, shown so the spread is visible and not hidden:
`n=0` 25.25, `n=11` 13.20, `n=14` 14.79, `n=15` 14.91, `n=16` 16.89, `n=19` 21.92.

> ### **Calibrated horizontal half-FOV ≈ 17.7° (median of 17 well-conditioned states)**
> **90 % interval 14.5° … 22.6° · sd 2.73 · against an assumed 37.5° — a factor of ~2.1 narrower.**
>
> Even the **upper** end of the interval (22.6°) is 1.7× below 37.5. **The refutation is robust
> across the whole interval.**

### 2.3 An independent axis, using a size and a distance I did not choose

The vertical scale is a completely separate measurement: the antagonist's capsule is **192 cm**
(`InitCapsuleSize(44.0f, 96.0f)`, `Source/GrandpaNight/GNThreat.cpp:850`), and the receipt gives
camera Z, subject Z and distance per frame. Predicted pixel height vs what I measured with my eyes:

| n | dist cm | pred @37.5 (v-half 23.35°) | pred @18.0 (v-half 10.36°) | **measured** |
|---|---|---|---|---|
| 6 | 1307 | 124 px | 294 px | **270 px** |
| 8 | 1355 | 120 px | 283 px | **275 px** |
| 20 | 1163 | 139 px | 329 px | **320 px** |
| 21 | 1101 | 147 px | 348 px | **305 px** |
| 23 | 1040 | 156 px | 367 px | **350 px** |
| 24 | 1040 | 155 px | 367 px | **360 px** |

The measurement is **2.2–2.6× the 37.5° prediction** and **1.02–1.28× the 18° prediction**. The
residual excess over 18° is expected: the mesh's raised arms clear the 192 cm capsule. **Two
independent axes agree.** This also refutes `author_cutscenes.py:318` — *"the asset's 37.5 deg
horizontal half-FOV a 2 m figure is 15-20% of frame height"*. Measured, he is **38–50 %** of frame
height.

### 2.4 Why the calibration is a RANGE, not a number — the correspondence failure

⛔ **This is the most important measurement in the report.**

Two groups of frames where the receipt records **identical** camera pose, identical subject position
and identical subject distance nonetheless render the antagonist ~90 px apart in the frame:

| group | recorded geometry | estimator position | spread |
|---|---|---|---|
| `n=8`, `n=9` | `cine_loc`/`cine_rot`/`threat_loc` all equal; `threat_dist_cm` 1355.1 | **536** vs **440** | **96 px = 7.5 % of frame width** |
| `n=12`, `n=13`, `n=14` | all equal; `threat_dist_cm` 1305.6 | **246**, **246**, **164** | **82 px = 6.4 %** |

Under any lag-free render, those pairs must be the same picture. They are not — and I confirmed it
by eye before trusting the estimator: in `cut_008` the figure sits at x≈555; in `cut_009` it sits at
x≈458.

**Most probable cause:** the screenshot is asynchronous. `take_high_res_screenshot` returns a task
(`_staging/build/w7_camcut_pie.py:455-459`, the receipt records `"shot_task": "AutomationEditorTask"`)
and the render does not complete at sample time. Samples are 0.53–0.63 s apart. **The receipt's
numbers and its images therefore describe different instants**, so pairing a recorded azimuth with a
rendered pixel is not sound, and no single-valued FOV can be certified from this evidence.

I could not prove the lag: my one direct test (identical-geometry pairs must render identically) was
swamped by the render noise floor, as recorded in §2.1. **Cause: `UNVERIFIED`** — but the
correspondence failure itself is measured, twice, and it is why this report publishes a range.

⛔ **Mechanism of the 37.5 → ~17.7 gap: `UNVERIFIED`.** What I could and could not eliminate:

- **Ruled out — capture resolution/aspect.** 58/59 PNGs measured at exactly 1280×720; aspect matches
  `SHOT_ASPECT`.
- **Ruled out — `Config/DefaultInput.ini:68 bEnableFOVScaling=True` / `:83 FOVScale=0.011110`.**
  Additive degrees; 0.011° cannot turn 37.5 into 18. I checked this because it was the only FOV
  control in the whole project.
- **Not this camera —** `Source/GrandpaNight/GNShotDirector.cpp:99` sets `SetFieldOfView(90.0f)` on
  its own `CineCameraActor`, and `:334-336` applies `Shot.FOV`. That is a separate shot-list system
  whose `PlayCutscene(FName)` has zero callers; it is not what rendered these frames.
- **Not authorable here —** `author_cutscenes.py` never sets FOV at all (grep for
  `fov|FOV|field_of_view|FieldOfView|lens|Lens|film|Film` over all 3 321 lines returns only the
  certification constant and its comments). So 37.5 came from wherever `CS_03_Dawn_Cam_0` was created.
- **Remaining candidates, unresolvable without engine source (absent from this machine):**
  (a) `author_cutscenes.py:640` reasons about `UCameraComponent`, but what is instantiated is
  **`UCineCameraComponent`**, which overrides the view calculation — a base-class assertion need not
  transfer; (b) `cine_fov` is read at sample time while the render is async, so a keyframed FOV could
  differ at render time (argued against by 37.5 being constant across 32 samples).

---

## 3. Per-cutscene recompute at the calibrated FOV

Recomputed from the raw receipts, not inherited. I reproduce the prior lane's angles **exactly**:

| Cutscene | worst azimuth | worst 3-D cone | prior lane said | reproduced? |
|---|---|---|---|---|
| `CS_01_Gate` | 2.89° | **2.93°** | 2.93° | ✅ exact |
| `CS_02_Factory` | 6.37° | **6.48°** | 6.48° | ✅ exact |
| `CS_03_Dawn` | 29.52° | **29.50°** | 29.52° / 29.52° | ✅ |

**The angles are geometric facts and no FOV can change them.** What changes is whether each one is
inside the frame:

| half-FOV | `CS_01_Gate` | `CS_02_Factory` | `CS_03_Dawn` |
|---|---|---|---|
| 37.5° (certified) | 23/23 | 26/26 | **28/28** |
| 22.6° (upper 90 %) | 23/23 | 26/26 | ~22/28 |
| **20.0°** | 23/23 | 26/26 | **24/28** — outside 28,29,30,31 |
| **17.7° (median)** | 23/23 | 26/26 | **20/28** — outside 17,18,19,27,28,29,30,31 |
| 15.0° | 23/23 | 26/26 | **15/28** |

**Per-cutscene worst value at the calibrated FOV:** `CS_01_Gate` **2.93°** (inside, margin 14.8°) ·
`CS_02_Factory` **6.48°** (inside, margin 11.2°) · `CS_03_Dawn` **29.50°** → **out of frame**, which
at the calibrated FOV is the finding, not the angle.

⭐ **The calibration is cross-validated by the screen.** At half-FOV 17.7°, the predicted-off-frame
set is `{17, 18, 19, 27, 28, 29, 30, 31}` — and **all 8 are frames that fail in my own eye count,
while 0 of the 17 clearly-present frames are predicted outside.** At 37.5° the cone predicts
*nothing* outside and 11 frames fail on screen: 11 misses. This is the check the earlier
instruments could not perform.

---

## 4. Blunt verdict on the prior figures

**They survive — but not for the reason the brief feared, and one of them is wrong.**

1. **`CS_01`'s 2.93° and `CS_02`'s 6.48° — DO NOT FALL BY 2×.** This is the specific worry in
   `_staging/W8_RECEIPT.md:104`, and it is **refuted**. At half-FOV 17.7°, 2.93° lands at x=539 and
   6.48° at x=416 in a 1280-wide frame, and both keep **23/23** and **26/26** even at 15°. Their
   angles are small enough to absorb the corrected FOV entirely. `CS_01` and `CS_02` are genuinely
   fine.
2. **The `≈20.7° / ~2×` flag — CONFIRMED, and I would sharpen it.** It came from two hand-measured
   pixels and I treated it as a hypothesis. On 17 well-conditioned frames the median is **17.7°**
   (90 %: 14.5–22.6), so 20.7 sits inside my interval. Direction and magnitude hold.
3. **"The worst frame is ≈48.6°" — WRONG, and it should be struck.** `48.6°` is
   `atan(tan(29.52°) × 2.02)`: a pixel ratio multiplied into an angle. It is not an off-axis angle
   and nothing in the receipt measures it. The correct statement is: the worst frame's off-axis
   angle **is 29.50° and does not change**; what the calibration changes is that **29.50° exceeds the
   half-FOV, so the subject is out of frame.**
4. **`CS_03_Dawn` is the only cutscene the calibration breaks — and it breaks it across the entire
   interval** (15° → 15/28, 17.7° → 20/28, 22.6° → ~22/28).

**Claims that need retracting or correcting:**

| Where | Claim | Verdict |
|---|---|---|
| `author_cutscenes.py:638-643` | "MEASURED, not assumed … `FieldOfView` is a HORIZONTAL HALF-ANGLE … the frame is 75 degrees wide" | ❌ **The property is measured; the axis claim is refuted ~2×.** `SHOT_HALF_FOV_H = 37.5` is wrong for certification. |
| `author_cutscenes.py:318` | "37.5 deg horizontal half-FOV … a 2 m figure is 15-20% of frame height" | ❌ **Measured 38–50 % of frame height.** |
| any commit message | "`CS_03_Dawn` 28/28 (or 32/32) inside the cone, COMPOSED" | ❌ **Arithmetically true against 37.5°, false against the frame.** |
| `_staging/W8_RECEIPT.md:91-104` | the ~2× flag | ✅ **Keep.** Replace 20.7 with **17.7 median / 14.5–22.6**; strike the 48.6° derivation. |
| `_staging/W8_RECEIPT.md:44-65` | the per-frame angle table | ✅ **Keep** — I reproduced it. |

⛔ **And a claim nobody has made yet, which the correspondence failure creates:** every
"is he in frame" number derived from these receipts — including `CS_01`'s 23/23 and `CS_02`'s 26/26
— rests on pairing a recorded azimuth with a rendered frame that is **not the same instant**. I
reproduce the angles exactly, and the angles are sound as geometry, but the *screenshots* cannot
confirm them at ±1 frame. `CS_03_Dawn`'s failure is corroborated by the screen; `CS_01`/`CS_02`'s
success is currently corroborated only by the receipt.

---

## 5. My own eye count — every state opened with the `read` tool

⛔ **All 28 unique states, personally opened. No inherited eye judgement.** The prior lane opened
15; I opened 28.

| | frames | n |
|---|---|---|
| **A. Clearly contains him** | **17** | 0, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 20, 21, 22, 23, 24 |
| **B. Present but cut by the frame-left edge** | 2 | 19, 25 |
| **C. Sliver only / effectively absent** | 4 | 16, 17, 18, 26 |
| **D. Empty** | 5 | 27, 28, 29, 30, 31 |
| | **28** | |

**17/28 clearly · 19/28 including clipped · 23/28 including slivers.** ⛔ **Not 28/28. Not 32/32.**

`W8_RECEIPT.md:83-85` reported 17 clearly / 3 sliver / 8 empty. **My 17 agrees exactly.** The tail
differs: I find 2 clipped + 4 sliver + 5 empty = 11 not-clearly, they found 3 + 8 = 11. Same total,
different split — mine puts two frames they called empty into "present but clipped" (19, 25) and
splits the rest differently.

### Cause of each empty frame — aim, occlusion, or a non-rendering mesh

| frame | azimuth | predicted x @17.7° | verdict |
|---|---|---|---|
| `n=27` | −19.181° | off-frame (−41) | **AIM** — outside the cone |
| `n=28` | −21.181° | off-frame (−12) | **AIM** — outside the cone |
| `n=29` | −24.377° | off-frame (−238) | **AIM** — outside the cone |
| `n=30` | −27.428° | off-frame (−359) | **AIM** — outside the cone |
| `n=31` | −29.522° | off-frame (−470) | **AIM** — outside the cone |

**All five empties are aim.** Each exceeds the calibrated half-FOV, so the subject walking out of the
cone fully explains the empty frame — **occlusion is not required, and a non-rendering mesh is
excluded** by the fact that the mesh renders correctly in the 19 states either side. ⛔ Under the
certification's 37.5° cone all five were "inside", which is precisely how a cone-only check passes
an empty picture.

The marginal frames split:

- **Aim explains:** `n=17`, `n=18`, `n=19` — all predicted off-frame at 17.7°, and all three render
  as a sliver or clipped remnant at the frame-left border. Consistent.
- ⛔ **`UNVERIFIED` — aim does *not* explain, and I cannot say which of the two it is:** `n=16`
  (predicted x=61), `n=25` (x=95), `n=26` (x=34). All three are **inside** the cone yet render as a
  sliver or a hard-clipped edge. That leaves **occlusion** or a **non-rendering mesh**, and the
  commit itself concedes no trace API on this build passes a down-must-hit/up-must-miss control.
  Separating them needs the editor, which an engine lane holds.

---

## 6. `UNVERIFIED` register

1. **The mechanism behind 37.5 → ~17.7.** Engine source is absent from this machine. Candidates in
   §2.4; none eliminated beyond the three I ruled out.
2. **The cause of the correspondence failure** (async screenshot is most probable;
   `shot_task = "AutomationEditorTask"`). My direct lag test was inconclusive — noise floor 0.48–1.93
   vs signal 0.40–1.60.
3. **Occlusion vs non-rendering mesh** for `n=16`, `n=25`, `n=26`.
4. **Whether `CS_01`/`CS_02`'s renders match their recorded aim at all.** Their cone passes; their
   screenshots are known not to be in correspondence with the receipt, so the pass is unconfirmed on
   screen at ±1 frame.
5. **Vertical FOV as a certified property.** My vertical check supports ~10.4° half (at 17.7°
   horizontal) but rests on my eye-measured pixel extents, not on an automated instrument.
6. Everything outside framing: suite counts, the cloth bind, `emissive_headroom_gate_v43.py`,
   `1655/1986` envelope coverage. Not this lane's scope; not opened.

---

## 7. Recommendation (not done here — read-only lane)

1. ⛔ **Do not "fix" `CS_03_Dawn` by re-aiming on the 37.5° cone.** Under the calibrated FOV the
   `_look_at` mechanism at `author_cutscenes.py:652` is working — the camera tracks to 17.7°
   worst-case — and the real defect is the **vantage**, exactly as `_staging/W8_RECEIPT.md:106-115`
   says. Re-aiming against a wrong cone would make it worse.
2. **Fix the certification before trusting any `N/N` again.** `SHOT_HALF_FOV_H` must come from a
   measured projection, not from a component property plus an assumption about which axis the engine
   uses. Until then, `cone ≤ 37.5°` certifies nothing about the screen.
3. **Make the receipt and the images the same instant.** Await the screenshot task (or record the
   sample index the render belongs to) before writing `cine_loc`/`threat_loc`. That single change
   removes the correspondence failure and makes every number in these receipts trustworthy.
4. **Re-run the certification once the FOV is settled.** `CS_03_Dawn` will fail at any half-FOV
   below ~20°; `CS_01`/`CS_02` will pass at any value above ~7°.

---

**One-line lesson:** the certification measured a *property* (37.5) and assumed an *engine
behaviour* (that the property is the frame's half-angle), and the second assumption was wrong by 2×.
The project already knows the rule — *"in-frustum is a claim about a field; visibility is a claim
about the screen"* — and this is the case where the field claim was not even about the right field.