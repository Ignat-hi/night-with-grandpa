# PASS E — eye flicker gate: E3 measured, E4 verdict

**Date:** 2026-10-03 · **Engine:** `5.8.3-58210709+++UE5+Release-5.8` (from
`_staging/build/eyes_flicker_gate_e4_result.json` → `engine`) · **Level:** `L_ParkNight`
· **Elapsed:** 76.33 s · **Run clean:** `run_clean: true`, zero failures

> **This gate had never been run.** It was `UNVERIFIED` for its entire life because the
> instrument that was supposed to measure it had never been pointed at a face. It has now been run
> end to end. **E4 FAILS**, and the reason is not "the emissive does not breathe" — it is that
> **the breathing is compressed into ~2 of 255 display levels by the tonemapper**, because
> `EyeEmissive` defaults to **64.0**, eight times the 8.0 the plan authored. Below that finding
> sit two instrument defects that would each have produced a meaningless number on their own.

---

## 1. What was run

| | |
|---|---|
| Harness | `_staging/build/eyes_flicker_gate_e4.py` (new; **imports** `capture_eyes_gate_towerhome.py` unmodified and reuses its MCP transport, PNG decoder, cvar neutralisation and tick pump) |
| Launcher | `_staging/launch_eyes_flicker_e4.ps1` (new) |
| Frames | `Research/evidence/eyes_flicker_e4/` — 21 PNGs |
| Machine result | `_staging/build/eyes_flicker_gate_e4_result.json` |
| Offline verifier | `_staging/build/eyes_motion_probe.py`, `_staging/build/crop_magnify.py` (new) |
| Source files touched | **none** — no build was required or run |

### The subject, resolved from the level rather than assumed

- Antagonist: `GN_Grandpa_Threat`, class `BP_Threat_C`, at `(-2500, 1500, 116)`, rot `(0, 45, 0)`.
- Its three material slots resolve to `/Game/GN_Character/GN_Face`, `GN_Metal`, `GN_Cloth` —
  **so the emissive chain under test really is on this actor** (`materials[0]`).
- Skeleton, read off the mesh via `SkinnedMeshComponent.h:1511-1516`
  (`/// Get world-space bone transform.` / `FTransform GetBoneTransform(FName, ERelativeTransformSpace = RTS_World)`),
  in world cm: `root z=20`, `pelvis z=115`, `spine_03 z=154`, `neck z=168`, **`head z=178`**,
  **`jaw z=193.5`**. Feet at z=20 is the park floor, which is the control that proves the actor
  origin is a capsule centre and not a foot.

### Which way he faces — measured, because two earlier framings were wrong

A four-azimuth sweep at 1.5 m (`e4_facehunt_yaw+000/090/180/270.png`):

| yaw offset | what is there | eyes? |
|---|---|---|
| +0 | smooth white cone, dark speckled patch | no |
| +90 | pale ovoid mask, **bronze rod across the brow**, grey chevron plate | **no** |
| +180 | cone from behind, the rod from the far side | no |
| **+270** | **dark hooded head, studded face plate, two glowing eyes** | **yes** |

The actor's `+X` is **270° from where the face points.** Every capture in this record uses `az=270`.

---

## 2. E3 — the measurement

12 captures, fixed camera at **150 cm** (E3's jumpscare range), temporary 150 cd / 3200 K
`PointLight`, 60×60 patch at `(739, 426)` — the measured eye-pair rectangle, §4.

Reference frame exposure settled and clean: settle ramp
`34.53, 35.01, 35.35, 34.99, 35.35`, `frame_verdict: OK`, camera read-back delta **0.0 cm**.

**The 12 `lum60` values** (Rec.601 mean over the 60×60 patch, **normalised ÷255** — see §5 for why
that is the only scale E4's thresholds have units in):

| # | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **0–255** | 125.804 | 121.954 | 124.070 | 121.446 | 124.185 | 124.782 | 120.873 | 124.144 | 123.685 | 123.068 | 123.593 | 120.985 |
| **0–1** | 0.49335 | 0.47825 | 0.48655 | 0.47626 | 0.48700 | 0.48934 | 0.47401 | 0.48684 | 0.48504 | 0.48262 | 0.48468 | 0.47445 |

min **0.47401** · max **0.49335** · mean **0.48320** · Δ-series
`−0.01510, +0.00830, −0.01029, +0.01074, +0.00234, −0.01533, +0.01283, −0.00180, −0.00242, +0.00206, −0.01023`

**E3 is executed. Two things about it are wrong and are recorded as defects, not smoothed over:**

1. **The sampling interval is 2.41 s, not E3's 0.5 s.** `CaptureViewport` costs **0.643 s** per call
   (`capture_cost_mean_s`), below the 0.5 s cadence only if it cost nothing. E3's own comment
   ("CaptureViewport costs ~1 s") anticipated this. **A protocol whose sampling rate is below its
   instrument's per-call cost is not executable with that instrument.**
2. **Between any two consecutive captures, ~96 % of the pixels on *any* detailed geometry change
   by more than 3/255.** Three regions, same 11 frame-pairs, from `eyes_motion_probe.py`:

   | region | moving pixels per pair-pair | mean per pair |
   |---|---|---|
   | eye patch (739,426 60×60) | 38 032 | **96.04 %** |
   | **bare ground, 200 px away, no emissive material at all** (200,700 80×80) | 67370 | **95.70 %** |
   | cloak, smooth surface far from any emissive (720,700 80×80) | 67982 | **96.57 %** |
   | sky control (static gradient) | 106 | 0.05 % |

   The ground control is the important one: it moves as much as the eye patch, so the churn is
   **not** the emissive and **not** the character — it is per-pixel raster jitter on everything with
   detail in it. The sky is stable only because a flat gradient has no detail to jitter.
   Temporal upsampling was **not** the cause: the cvars took, and every one was read back —
   `r.AntiAliasingMethod 4 → 1`, `r.TemporalAA.Upsampling 1 → 0`, `r.NGX.DLSS.Enable 1 → 0`,
   `r.TSR.History.ScreenPercentage 200 → 100`.

---

## 3. E4 — the five criteria

Evaluated **as written**. No threshold was moved.

| # | Criterion | Measured | Threshold | Verdict |
|---|---|---|---|---|
| 1 | Breathing visible, (max−min)/mean | **0.04002** | 0.15 – 0.45 | **FAIL** — "below 0.15 = the dead-LED reading E4 criterion 1 names" |
| 2 | Not strobe, frame-to-frame \|Δ\| | **0.01533** | ≤ 0.08 | PASS |
| 3 | Periodic, sign changes of the Δ-series | **8** turning points | ≥ 2 | PASS |
| 4 | Range clamp, max/min | **1.0408** | ≤ 1.5 | PASS |
| 5 | Silhouette intact, eyes read at 2.5 m | judged from the frames, §4 | — | **PASS, with a caveat** |

**Numeric verdict: 3 of 4 computed criteria pass; criterion 1 fails. E4 = FAIL.**

### Criteria 2, 3 and 4 pass *because* criterion 1 failed, and that is not reassuring

They are not independent. If the 0.8–1.2 breathing is compressed into ±2/255 of display range,
then automatically: no hard jumps (2), almost no turning-point structure worth the name (3 — the 8
"turning points" are the ±0.015 jitter, not a breath), and a max/min ratio near 1.0 (4). **A dead
LED scores 3/4 on this gate.** Criterion 1 is the only one of the four carrying information.

---

## 4. What I saw — the frames, judged by eye

`read` on the PNGs, not on the numbers.

**The face** (`crop_headbox_x5.png`, `(660,330) 210×210` at ×5): a **rectangular face plate covered
in a dense grid of small cream/tan pyramidal studs**, inside a smooth pale pointed hood. Across the
top of the plate sits a **bronze/tan cylindrical rod** — the "jaw rod bisecting the face" defect,
and it is plainly visible. On the plate, **two soft white glowing eyes**, left and right of centre.

**The measured patch** (`e4_selected_patch_crop_x8.png`, exact rect `(739,426) 60×60` at ×8): the
studded plate with **one bright glow at its left edge**. The 60×60 patch holds one eye, not two.

**Criterion 5 — the 2.5 m gameplay range** (`crop_25m_head_x5.png`, same crop at 2.5 m, ×5):
**the two eyes read as two separate soft glowing points**, at frame ≈(746,466) and ≈(780,468),
symmetric about the hood's centre line. **PASS on separability.** The honest caveats:

- they are **soft glows, not eyes** — no pupil, no iris, no eye-white, no lid. `GDD.md`'s
  "pupils absent / white cataract" is not what renders; there is no eye geometry behind the glow;
- they sit on a **busy studded surface**, so they are less legible than they would be on a plain
  one — which is the same "doll / studded mask" defect PASS D was written to remove;
- the **jaw rod crosses directly above them**, which at 2.5 m reads as a brow bar over the glows.

`e4_ref_1.5m_settled.png` at native scale shows him as a near-black silhouette with no face detail
at all — the head region measures Rec.601 **p50 = 1.11/255** under the level's own lighting. That
is why the temporary light exists: E3 asks for "flashlight OFF + faint sodium rim light" and the
level supplies neither. **The light is spawned, used, and destroyed** (`light: temporary light
DESTROYED`); the level is never saved.

---

## 5. Why criterion 1 fails — the product finding

**The emissive chain is fully wired.** Graph walk from the material's own property pins
(`MaterialEditingLibrary.h:141/317/325/337/345`), 19 expressions, 15-node chain:

```
MP_EMISSIVE_COLOR <- Multiply
  ├── Multiply
  │     ├── TextureSample  /Game/GN_Character/antag_eye_mask_4k  (4320x4320)
  │     └── ScalarParameter  EyeEmissive
  └── Clamp
        └── Add
              ├── Add
              │     ├── Multiply <- Sine <- Multiply <- Time
              │     └── Multiply
              └── …
```

That is E2's topology exactly. `MP_ROUGHNESS <- LinearInterpolate(0.5, 0.05, antag_eye_mask_4k)`
is E2's wet-reflection ramp, also wired. `MP_BASE_COLOR <- TextureSample antag_face_4k`. Two
deviations from the plan, both real:

- **E1 was never implemented as written.** There is no `T_EyeMask_4K`; the emissive and roughness
  both read `antag_eye_mask_4k` directly, so the plan's "feathered soft-edge mask, baked R channel"
  does not exist.
- **`BreathAmp` / `BreathSpeed` / `MicroAmp` / `MicroSpeed` do not exist** as scalar parameters.
  `EyeEmissive` is the *only* scalar parameter in the material. The frequencies are baked as
  `MaterialExpressionConstant`, so they are not live-tunable in PIE as the plan claimed.

**And the scalar is 64.0, not 8.0:**

> `EyeEmissive DEFAULT = 64.0   (E2 authored 8.0; the gate's 6.4-9.6 range assumes it)`

With the graph's hard `Clamp` at 0.8–1.2, the effective emissive at the eye pixels is
**51.2 … 76.8** against the plan's intended **6.4 … 9.6** — eight times over.

**That is why the breathing is invisible, and it is measurable rather than inferred.** The eye
pixels render at **233.6 – 238.4 of 255** (`patch_max_255_over_series`) with only
**0.003 %** of the frame clipped. 238/255 is deep in the tonemapper's shoulder: a ×0.8 change in a
linear value that already sits many stops above white moves the *displayed* pixel by only a few
levels. The observed series spread is exactly that: **120.9 – 125.8, i.e. ±2.5/255, c1 = 0.040**,
where a linear 0.8–1.2 breath would have needed **±21/255** to reach c1 = 0.15.

**E4 criterion 1 assumes `lum60` tracks the 0.8–1.2 multiplier *linearly*.** That assumption holds
only while the displayed value is on the linear part of the curve. At `EyeEmissive = 64` it is not,
so the gate is measuring the shoulder. **This is a product defect and an instrument finding at
once:** the emissive is authored so far above the displayable range that its own modulation cannot
survive to screen, and a gate that asserts "no strobing, ratio ≤ 1.5" will keep passing on it for
exactly that reason.

**Independently of the shoulder, the gate could not have resolved the signal at 2.41 s sampling
even if the emissive were at 8.0.** A true 0.22 Hz breath is 4.55 s long; at 2.41 s that is 1.9
samples per cycle. Verified arithmetically before the run
(`_staging/build/eyes_flicker_gate_e4.py` self-test): a *perfect* 0.8–1.2 sine gives
c1 = 0.385 at 0.5 s sampling but c2 = 0.344 at 1.5 s — already **4.3× over criterion 2's 0.08**.
Criterion 2's threshold is authored for 0.5 s sampling and this instrument cannot deliver it.

---

## 6. Verdict

**E4: FAIL.** Criterion 1 measures **0.04002** against a floor of 0.15, and the cause is
identified rather than guessed: `EyeEmissive` defaults to **64.0** instead of the authored 8.0, so
the eyes render at 233–238/255 in the tonemapper's shoulder and the 0.8–1.2 breathing compresses
to ±2.5/255. The emissive chain itself is correctly built and connected — this is a value defect,
not a wiring defect.

**Two blockers must be cleared before this gate can be re-run meaningfully, and both are in the
instrument rather than the art:**

1. **Sampling.** `CaptureViewport` costs 0.643 s; E3 asks for 0.5 s. Either the gate accepts
   2.4 s and drops criterion 2's 0.08 (rewriting it as a function of the interval), or the capture
   path changes — a render target read back in-engine would be the honest fix.
2. **Patch placement.** Three automatic selectors were built and **all three fail on this
   subject**, each for a recorded reason: argmax-of-mean over the whole frame selects the moonlit
   ground (mean 143.24); the same with a centre tie-break still selects ground/hood rim; and
   argmax-of-`p98 − median` *inside the aimed head box* selects the hood's lit rim against the sky
   (contrast 218.73 at `(803,387)` — its crop is saved as evidence of the failure). The rect used
   here was placed by eye from the frame and confirmed by crop. It holds **one** of the two eyes;
   at the viewport FOV the pair measures ~58 px apart, so a 60×60 "(both eyes)" patch cannot quite
   hold both, and at 25° FOV (~180 px apart) it cannot at all.

**Not claims, recorded as `UNVERIFIED`:** whether `EyeEmissive = 64` is deliberate (no document says
so; `aaa_detail_execution_plan.md:288` and `:290` both state 8.0 and 6.4–9.6); and the reason for
the global per-pixel raster jitter, which is a separate investigation — it is *not* DLSS/TSR, since
those cvars took and read back, and *not* the emissive, since bare ground moves as much as the eyes.

**Also recorded, against the brief's warning about the old mesh:** the two known defects are
**confirmed present and are worse than "partly obscured"** — the jaw rod is a solid bronze bar
across the face at both 1.5 m and 2.5 m, and the mask reads as a studded plate with no eyes in it
at all. `BP_Threat` references `GN_Grandpa`, not `GN_Grandpa_v43`
(8 `GN_Grandpa` refs in `BP_Threat.uasset`; `GN_Grandpa_v43.uasset` 6 410 524 B unreferenced), so
v43's fixes are not on screen.

---

## 7. Files

> ⚠️ **ACTION REQUIRED BEFORE COMMIT — the 34 evidence PNGs are gitignored.**
> `.gitignore:98` is `*.png`, and `git status` reports **0** of them as untracked, so they will not
> be picked up by an ordinary `git add`. This is not a problem the previous evidence lanes hit,
> because they solved it: **30 PNGs are already tracked in this repo**, including **16** in the
> sibling `Research/evidence/eyes_gate/`, all force-added past the same rule. `AGENTS.md` §4.1 states
> the consequence plainly — *"a render nobody committed is a render that did not happen"* — and this
> record's findings are unreadable without its images.
>
> ```
> git add -f Research/evidence/eyes_flicker_e4
> ```
>
> I did **not** run this: the brief says *do NOT git commit*, and staging into the shared index
> while other lanes are mid-flight is not mine to do unasked. It is one command and it is the
> difference between this being a record and this being a claim.

**Created**

- `_staging/build/eyes_flicker_gate_e4.py` — the gate harness
- `_staging/build/eyes_motion_probe.py` — offline per-pixel motion probe
- `_staging/build/crop_magnify.py` — crop/magnify for looking at a frame
- `_staging/launch_eyes_flicker_e4.ps1` — launcher (kill → pre-arm → launch → poll)
- `_staging/build/eyes_flicker_gate_e4_result.json` — machine result (+ 9 `.prev_*` snapshots)
- `Research/evidence/eyes_flicker_e4/` — 21 PNGs
- `Research/eyes_flicker_gate_e4_2026-10-03.md` — this file

**Not touched:** any `Source/` file (no build was needed or run); any `.uasset`;
`Config/`; `BP_Threat.uasset`; `antag_eye_mask_4k.uasset`; `capture_eyes_gate_towerhome.py`
(imported unmodified — see §8).

### Bug found in the shared harness, reported not patched

`capture_eyes_gate_towerhome.py:1170-1176` `editor_world()` returns the **bound method**, not a
`UWorld`, because `probe_attr` at `:1167` does `return getattr(obj, attr)` and never calls it. It
is latent only because every call site inside that harness forwards the value to `console_cmd()`,
which tries a real actor as its `WorldContextObject` first and succeeds. Any caller that treats the
return value as a `UWorld` — as this lane's first run did — dies on
`'builtin_function_or_method_with_closure' object has no attribute 'get_name'`. The file is clean in
git and other lanes run against it, so it was **not** edited; this harness resolves the world
properly in `real_editor_world()` instead.