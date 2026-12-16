# GAP-21 — `EyeEmissive` owner decision sheet

**Lane:** w24 L11 · **Date:** 2026-12-16 · **HEAD:** `b8efc36` (working tree holds the uncommitted w24 wave)
**Writable path:** this file only. Read-only investigation; no asset, spec, test, config or source edit made.

**Question for the owner:** pick one of three options for `GN_Face.uasset`'s `EyeEmissive` scalar:
(A) accept the shipped saturation, (B) adopt a value in the computed robust window **0.36–0.82**,
or (C) revert to the authored **8.0** — then the two spec files get reconciled with the asset.

---

## 1. Verified evidence (all re-read this session)

### 1.1 Spec 8.0 — pointers valid, no drift

| File:line | Exact text |
|---|---|
| `Research/MATERIAL_SPEC.md:1047` | `[Emissive] = T_EyeMask.R * (1.00, 0.97, 0.90) * ScalarParam(EyeEmissive = 8.0) * Flicker` |
| `Research/MATERIAL_SPEC.md:1055` | `| \`EyeEmissive\` | **8.0** | effective 6.4 – 9.6 with the 0.8–1.2 clamp |` |
| `Research/LIGHTING_SPEC.md:361` | `` `EyeEmissive=8.0` was chosen against a 0.056-albedo face in a `` (line continues `sodium-lit park…`) |
| `Research/LIGHTING_SPEC.md:393` | `| \`EyeEmissive\` | **8.0**, effective **6.4 – 9.6** | \`MATERIAL_SPEC.md\` §5.7 |` |
| `Research/LIGHTING_SPEC.md:411` | `| **Grandpa's eyes** | \`GN_Face\` emissive | \`EyeEmissive = 8.0\` × Flicker 0.8–1.2 | the only emissive on the character |` |

Additional spec context, same section: `MATERIAL_SPEC.md:221` (`keep \`EyeEmissive\` high`),
`:1061-1068` ("Why 8.0 is the right magnitude here"), `LIGHTING_SPEC.md:376-380` (art direction:
eyes are the only bright thing), `:401-405` (the ~143:1 margin is carried entirely by `EyeEmissive`).

**Drift note — spec vs asset beyond `EyeEmissive`:** the spec's flicker chain (`MATERIAL_SPEC.md:1044-1046`, `:1056-1059`)
is `Multiply 0.2` / `Add 1.0` → clamp `0.80–1.20`, `BreathAmp 0.20`. The shipped asset was retuned by
`04ce2dd` (commit message + `Research/build_report_truthpass_2026-10-07.md:126-132`) to clamp window
**0.55–1.45** (`FlickerMin 0.55`, `FlickerMax 1.45`) with amplitude **0.42** (+ micro 0.03), period
4.5464 s unchanged. So any spec reconciliation must touch the window/amp lines too, not only the
`EyeEmissive` number. `emissive_headroom_plan_2026-10-04.md:89`, `:122`, `:731` and
`_staging/build/eyes_probe_set_emissive_result.json` `after_state.scalars` confirm the on-disk triple
`EyeEmissive`, `FlickerMin 0.55`, `FlickerMax 1.45`.

### 1.2 Shipped 4.0 — measured saturating at 251/255

| File:line | Exact text |
|---|---|
| `Research/build_report_truthpass_2026-10-07.md:29-37` | `## 2. \`ffc5f5c\` — GN_Face: EyeEmissive default back to authored 8.0` … `the writable \`DefaultValue\` UPROPERTY was the handle` |
| `Research/build_report_truthpass_2026-10-07.md:45-48` | `NOTE: base value was later retuned to 4.0 by \`04ce2dd\` — the shipped value at HEAD is 4.0, so "8.0" is historical. Also retracted by \`a8b9494\` as a shipped value that saturates (coreMax 251); the GN_Face in-flight probe was reverted byte-exact per that message.` |
| `Research/build_report_truthpass_2026-10-07.md:144-146` | `EyeEmissive 4.0 saturates (coreMax 251, clipped_px 1 on 30/30) — owner decision, probed at 0.8, GN_Face reverted byte-exact.` |
| `Research/build_report_truthpass_2026-10-07.md:126-132` | `04ce2dd`: `GN_Face.uasset` 19897 → 21187, "Base 8.0 -> 4.0, BreathAmp 0.2 -> 0.42, period unchanged 4.5464 s; displayed c1 = 0.2948 … max/min 1.3567 <= 1.5"; cold-read "emissive envelope [0.5502, 1.4500], root f(0)=4.0 vs f(T/4)=5.793". |

Underlying receipts re-read:
- `_staging/build/eyes_flicker_time_base_result.json` — `n=30` samples, `max_255` per sample spans
  **251.0–251.587**, `clipped_px` is **1** in every sample (set `{1}`), `verdict_c1 = FAIL`.
- `Research/eyes_flicker_time_verdict_2026-10-04.md:96-100`: "At the authored `EyeEmissive = 4.0`
  (emissive range 2.20–5.80), **30/30 samples** read `coreMax = 251.0` with `clipped_px = 1`. The eye lobe
  is pinned at the top of the range: both extremes of the multiplier clip to the same white, so **no
  breath can be visible in the render at that value even with the clock running.**"
- Visual verdict same file `:146`: "Two glowing eyes, each with **two white lobes** … Eyes **blown to
  featureless white** — saturation visible by eye, matching `coreMax 251`."

**Counter-evidence / conflicting receipts (must be recorded, neither is silently dropped):**
- `Research/emissive_headroom_result_2026-10-04.md:301-336` §8: on the committed ladder crops, at
  EyeEmissive 4.00 the crop measured **peak 251, 0 pixels at 255, within-lobe spread 0.469** — it
  refutes "solid white, no gradient" and re-diagnoses the defect as **Filmic shoulder compression**, not
  hard clipping ("Saturation and invisibility are different defects"). Same file `:338-343` carries the
  provenance caveat: single frame, auto-exposure not adapted, `v43` mesh `UNVERIFIED`; and `:392` the
  gate asserts `shipped EyeEmissive 4.0 really does breach the crest ceiling 251.00 >= 245`.
- `Research/outcome_audit_2026-10-05.md:132-139` cites `_staging/build/w4_emissive_baseline.json`
  (generated 2026-10-04 22:28:11): `crest_luma = 72.29` over n=34, `clipped_px_per_sample` all 0,
  `criterion_1` and `criterion_4` **INVALID** (patch not flat; no liveness max/min 1.01576 < 1.020),
  mesh `GN_Grandpa_v43` while `BP_Threat.uasset` names `GN_Grandpa`. `_staging/build/emissive_headroom_v43_result.json`
  (generated 2026-10-05 08:21:37) similarly records `emissive_applied.ok = false` (setter TypeError),
  `emissive_value_fitted = 4.0`, sample `coreMax` ~70.8–72.29, 0 clipped, `all_patches_uniform = false`,
  `solved_target = null`. These two runs measured a much dimmer eye than the 251 series; they did not
  establish a clean breath verdict either (`liveness.live = false`). **The 251 reading and the 72.29
  reading come from different runs/instruments; the evidence is not unanimous — a fresh measurement at
  the chosen value is required before closing.**

### 1.3 Computed target 0.575 — robust window 0.36–0.82

`Research/emissive_headroom_plan_2026-10-04.md:12-22` re-read verbatim:
- `:13` `> ## Set \`EyeEmissive\` = **0.575** (from **4.0**).`
- `:14-15` predicted crest **187–210 / 255** depending on wiring, "Neither clips. The crest ceiling is 245 and the hard clip is 255."
- `:19` target 0.575 "solved through the engine's own Filmic curve, §3"
- `:20` robust window **0.36 – 0.82**
- `:21` predicted crest **210.0 / 255** (full-window wiring) · **187.4 / 255** (clamp-floored wiring)
- `:22` predicted trough **152.1 / 255**
- `:23` predicted c1 **0.310** · **0.216** (band 0.15–0.45)
- `:25` exposure gain **K = 0.894627** — "**UNVERIFIED until measured**"

Same file `:436-450`: at 0.575, crest 187.44 (M1) / 210.03 (M2), c1 0.2163 / 0.3102 — in band under both
wirings; `:448-450` "The robust window is `EyeEmissive ∈ [0.36, 0.82]` … 0.575 is its comfortable middle."
`Research/emissive_headroom_result_2026-10-04.md:357-359` reproduces band **0.369–0.821**, centre 0.595,
predicted crest @0.575 = 187.44–210.03; `:447-448` records `K` **UNVERIFIED** and `0.575` **not applied**
(`GN_Face.uasset` untouched, 21 187 B). `Research/emissive_setter_method_2026-10-04.md:272-285`:
`EyeEmissive` sits upstream of the clamp — lowering it removes clipping but leaves the crest/trough ratio
**2.64× unchanged** (it is the right lever for clipping/headroom, not for breath depth).

### 1.4 Owner probe at 0.80 — measured, then reverted byte-exact

- `Research/eyes_flicker_time_verdict_2026-10-04.md:102-105`: "`EyeEmissive = 0.80` (range 0.44–1.16,
  `box_max` 198.3) was used for the decisive runs. **I reverted `GN_Face` to its byte-exact pre-probe state**
  (`9108D87D…`)".
- `_staging/build/eyes_probe_set_emissive_result.json`: `requested_value: 0.8`, `before: 4.0`,
  `after: 0.800000011920929`, `emissive_range: [0.44, 1.16]`, disk sha256 `38124433…`, 21 187 B
  (this is the probe-write receipt; the revert restored the pre-probe hash).
- `_staging/build/eyes_flicker_time_lowE_result.json`: 30 samples, `clipped_px` all **0**,
  `max_255` **198.0–205.0**, transcript prints `box_max_255 198.3`.
- `Research/eyes_flicker_time_verdict_2026-10-04.md:85-87`: with the clock running at 0.80, c1 =
  **0.31 / 0.285 / 0.261** (three runs, band 0.15–0.45, all PASS), c4 1.346/1.314; `:140` "All 30 samples
  in the decisive runs had `clipped_px = 0` at `EyeEmissive 0.80`." Visual `:148`: "dimmer with visible
  internal structure — clearly unclipped, matching `box_max 198.3`."
- Caveat `:122-128`: the clean reproducible numbers are the two-eye bright-pixel statistic; a clean
  single-eye E4 criterion-1 verdict is **UNVERIFIED** (he animates, patch drifts).

### 1.5 Asset state and ruling state — unchanged since 2026-10-04

- `git log --all --oneline -- Content/GN_Character/GN_Face.uasset`:
  `ce1fa9e` (2026-12-07, w99 5.9 migration, **21187 → 21186 bytes**, 1-byte resave),
  `04ce2dd` (2026-10-04, 19897 → 21187, base 8.0 → 4.0),
  `ffc5f5c` (2026-10-03, 19824 → 19897, 64.0 → 8.0),
  `2857d31` (recovery baseline). (`--all` also shows `512f0f4 pi rewind snapshot` 21229 B and
  `3d45c86 pi rewind store` → 0 B, both 2026-11-30, not on the current HEAD lineage.)
- Working tree clean for the asset (`git status --porcelain -- Content/GN_Character/GN_Face.uasset` empty);
  current disk: **21 186 B**, mtime 2026-12-06 19:56:47, sha256
  `b43abf4923e291de5e3042e10af830cd62784a60de3a66a6720752c820ae8bd5`. Note the pre-5.9 hash cited in
  `a8b9494` / `green_vs_runtime` (`9108D87D…`, 21 187 B) is now superseded by the `ce1fa9e` resave.
- `a8b9494` message (re-read): line 41-43 "EyeEmissive 4.0 saturates the render: coreMax = 251.0 and
  clipped_px = 1 on … Probed at 0.80 (box_max 198.3). GN_Face is reverted…"; line 64
  "GN_Face.uasset = 9108D87D...63DDF reverted to pre-probe."
- `docs/ROADMAP.md:716` GAP-21 is still the open row; the uncommitted ROADMAP diff (2 lines) does not
  touch GAP-21. `_staging/roadmap/owner_rulings_2026-12-08.md` (10 rulings) contains **no**
  `EyeEmissive` ruling. `grep EyeEmissive|0.575|box_max _staging/roadmap/**` finds only
  `mining_opencode_2026-12-09.md:49` (a "0 hits" note) — **no later receipt or ruling changed the state.**
- Tests: `grep -ri 'EyeEmissive|emissive' Source Config` → **0 hits** (43 test files under
  `Source/GrandpaNight/Tests`). **No C++ test pins `EyeEmissive`.** Python gate scripts only print/comment
  the old value: `_staging/build/eyes_flicker_gate_e4.py:569` and `eyes_flicker_gate_e5.py:567` print
  "(E2 authored 8.0; the gate's 6.4-9.6 range assumes it)" — text only, no assertion; the one-shot author
  script `_staging/build/eyes_flicker_author_e5.py:529` asserts `EyeEmissive_is_4` (a retune driver, not
  a suite test).

---

## 2. Decision matrix

| Option | What the evidence says | Asset change | Spec reconcile | Risks / costs |
|---|---|---|---|---|
| **A. Accept saturation — keep 4.0** | 30/30 samples `coreMax 251`, `clipped_px 1`; eye reads blown-white (`eyes_flicker_time_verdict_2026-10-04.md:96-100`, `:146`); crest 251 ≥ 245 ceiling (`emissive_headroom_result:392`); both breath extremes quantize to the same white so the flicker chain is invisible at the shipped value; 8.0 is worse (255 + 9 px at 255, ladder `:318`). Counter-receipts measured 4.0 at crest 72.29 with 0 clipped but INVALID criteria (no clean breath proof there either). | none | `MATERIAL_SPEC.md:1047,1055` 8.0→4.0 (+ window 0.55–1.45, amp 0.42 at `:1044-1046,1056,1059`); `LIGHTING_SPEC.md:361,393,411` 8.0→4.0, effective range 2.20–5.80, `:401-405` ratio note; `ROADMAP.md:716` record ruling "saturation accepted; breath unobservable" | Objective #7's flicker chain stays effectively dead at the shipped value; no editor work needed; zero visual change to current builds |
| **B. Adopt a value in 0.36–0.82 (recommended)** | Computed target **0.575**: predicted crest 187–210 (both wirings, < 245 ceiling), c1 0.216–0.310 in band (0.15–0.45); `K=0.894627` UNVERIFIED. Empirically probed **0.80**: `box_max 198.3`, `clipped_px 0` on 30/30, c1 0.261–0.31 PASS with clock running — the only in-window value with an actual PIE receipt. Both keep eyes as the only bright thing. | `GN_Face.uasset` `EyeEmissive` DefaultValue 4.0 → chosen value (editor/Python write via `eyes_probe_set_emissive.py` route; cold verify with `get_material_default_scalar_parameter_value`) — needs an editor lane | `MATERIAL_SPEC.md:1047,1055` to chosen value (+ window/amp lines to shipped 0.55–1.45/0.42); `LIGHTING_SPEC.md:361-368,393,401-411`; `ROADMAP.md:716` close with ruling + new measurement receipt | Requires editor + fresh flicker re-measure at the shipped value (c1 in band + clipped_px 0 on 30/30); `K` still unverified; 0.575 has only a predicted crest, 0.80 has a measured one |
| **C. Revert to authored 8.0** | Matches both spec files verbatim; measured ladder at 8.00: peak **255**, **9 px at 255** (`emissive_headroom_result:318`); `ffc5f5c` message measured c1 0.0283 FAIL at 8.0 (with clock-paused confound); worst saturation of all candidates; `GN_Face` originally shipped at 64.0 by accident then 8.0 then 4.0. | `GN_Face.uasset` `EyeEmissive` 4.0 → 8.0 via editor; (if full spec fidelity is wanted, also re-author clamp window 0.55–1.45 → 0.8–1.2 and amp 0.42 → 0.2, a graph edit, not just one scalar) | `MATERIAL_SPEC.md`/`LIGHTING_SPEC.md` already say 8.0; still reconcile window/amp lines `:1044-1046,1056,1059` / `:367,411`; `ROADMAP.md:716` close | Confirmed worse clipping than 4.0; eye flattens to pure white; breath even less visible; requires editor work and re-measurement |

---

## 3. Recommendation

**Option B — adopt an in-window value; recommend `0.575` (computed target) and treat `0.80`
(probe-proven) as the accepted in-window fallback if the post-change measurement disagrees.**

Reason: `MATERIAL_SPEC.md`/`LIGHTING_SPEC.md` both require the eyes to be the only bright thing and to
lead the frame (`LIGHTING_SPEC.md:376-380`, `:401-405`). Both 4.0 and 8.0 put the crest at/above 251–255,
breach the 245 crest ceiling, and collapse the breath chain the project built (`04ce2dd`, c1
0.02–0.05 with a stopped clock; 251 plateau at 4.0) — the "flicker wired" objective is not visible at
either. A value in 0.36–0.82 (0.575 computed; 0.80 measured at `box_max 198.3`, `clipped_px 0` on
30/30, c1 0.261–0.31 PASS) keeps the eye dominant while making the authored breath visible and keeping
the crest under 245. Choose A only if the owner explicitly wants a permanently blown-white eye and
accepts that the breath is invisible; choose C only if spec fidelity at 8.0 outweighs confirmed worse
clipping.

**Mandatory after any ruling (all options):** reconcile the two spec files with the asset's real
`EyeEmissive`, `FlickerMin/Max 0.55–1.45`, and amplitude `0.42`; record the ruling on
`docs/ROADMAP.md:716`; for B/C run one fresh PIE measurement at the shipped value and cold-verify the
asset value, because the existing 4.0 receipts disagree (251 vs 72.29) and `K` is still UNVERIFIED.

---

## 4. Exact edit list per option (proposed; NOT applied by this lane)

Shared, in every option: `docs/ROADMAP.md:716` — replace "decision record owed" with the ruling and its
receipt; update `AGENTS.md`/ROADMAP only where GAP-21 is indexed.

### Option A (keep 4.0)
1. No asset edit.
2. `Research/MATERIAL_SPEC.md:1047` — `ScalarParam(EyeEmissive = 8.0)` → `4.0`.
3. `Research/MATERIAL_SPEC.md:1055` — `**8.0** | effective 6.4 – 9.6 with the 0.8–1.2 clamp` → `4.0` and real effective range `2.20 – 5.80` with `0.55–1.45` clamp.
4. `Research/MATERIAL_SPEC.md:1044-1046`, `:1056`, `:1059` — window/amp reconcile to shipped `0.55–1.45`, amp `0.42` (micro `0.03`) if stating the real asset (or mark spec as superseded).
5. `Research/MATERIAL_SPEC.md:221`, `:1061-1068` — add note that the shipped value is 4.0 and the crest at 251 is accepted saturation.
6. `Research/LIGHTING_SPEC.md:361-363` — update 8.0 wording to 4.0/accepted saturation.
7. `Research/LIGHTING_SPEC.md:393` — `**8.0**, effective **6.4 – 9.6**` → `**4.0**`, effective `2.20 – 5.80`; `:401-405` ratio statement (~143:1) recompute for 4.0.
8. `Research/LIGHTING_SPEC.md:411` — `EyeEmissive = 8.0` × Flicker 0.8–1.2 → `4.0` × Flicker 0.55–1.45.
9. `docs/ROADMAP.md:716` — close GAP-21 with ruling A and the saturation evidence.

### Option B (adopt 0.575 or 0.80)
1. `Content/GN_Character/GN_Face.uasset` — `EyeEmissive` scalar DefaultValue 4.0 → chosen value (0.575
   recommended; 0.80 in-window fallback), via the editor script path in
   `Research/emissive_setter_method_2026-10-04.md` §11 / `_staging/build/eyes_probe_set_emissive.py`,
   save with `save_loaded_asset(mat, only_if_is_dirty=False)`, then cold-verify in a fresh process with
   `get_material_default_scalar_parameter_value(mat, "EyeEmissive")`. (New asset hash receipt required.)
2. `Research/MATERIAL_SPEC.md:1047` — `8.0` → chosen value.
3. `Research/MATERIAL_SPEC.md:1055` — value + effective range `[0.55v, 1.45v]`.
4. `Research/MATERIAL_SPEC.md:1044-1046`, `:1056`, `:1059` — reconcile clamp window/amp to shipped `0.55–1.45` / `0.42` (unless also restoring 0.8–1.2).
5. `Research/MATERIAL_SPEC.md:221`, `:1061-1068` — replace "why 8.0" with the Filmic-curve rationale for the chosen value (`emissive_headroom_plan_2026-10-04.md:13-27`).
6. `Research/LIGHTING_SPEC.md:361-368` — update value and the `AT-HOME-EYES-1` note (re-tune still per-level note).
7. `Research/LIGHTING_SPEC.md:393`, `:401-405` — value/effective range and ratio recompute.
8. `Research/LIGHTING_SPEC.md:411` — value and flicker window.
9. `docs/ROADMAP.md:716` — close GAP-21 with ruling B, the chosen value, cold-read receipt, and the
   fresh flicker measurement receipt (must show c1 in 0.15–0.45 with clock running and `clipped_px = 0`
   on 30/30).
10. Optional cleanup in test tooling (not a suite test): `_staging/build/eyes_flicker_gate_e4.py:569`
    and `_staging/build/eyes_flicker_gate_e5.py:567` stale print text; `_staging/build/eyes_flicker_author_e5.py:529`
    (`EyeEmissive_is_4` assertion) only relevant if that one-shot driver is ever rerun.
11. No `Source/`, `Config/`, or C++ test edit is required — grep found zero `EyeEmissive` references there.

### Option C (revert to 8.0)
1. `Content/GN_Character/GN_Face.uasset` — `EyeEmissive` 4.0 → 8.0 via the same editor route; optionally
   also restore graph constants `FlickerMin 0.8`, `FlickerMax 1.2`, amp `0.2` if "authored state" means
   the full E2 spec (that is a node edit beyond the scalar).
2. `Research/MATERIAL_SPEC.md:1047,1055` — already 8.0; keep, and fix the clamp window/amp drift at
   `:1044-1046,1056,1059` to match whichever asset state is shipped.
3. `Research/LIGHTING_SPEC.md:361,393,411` — already 8.0; fix `:367`/`:411` window text if asset window changes.
4. `docs/ROADMAP.md:716` — close GAP-21 with ruling C and the measurement receipt at 8.0 (expected peak
   255, ≥9 px at 255 per `emissive_headroom_result:318`).

---

## 5. UNVERIFIED / open

- `K = 0.894627` (exposure gain) — `UNVERIFIED` (`emissive_headroom_plan:25`, `emissive_headroom_result:447`).
  The 0.575 target inherits it; 0.80 has a direct PIE receipt instead.
- No fresh flicker measurement exists at the shipped value after the 5.9 resave; current asset hash
  `b43abf49…` (21 186 B) differs from the pre-5.9 `9108D87D…` (21 187 B) only by the `ce1fa9e` resave,
  not a retune (`git log` 1-byte diff; content base 4.0 unchanged per commit history).
- The 4.0 saturation reading (251, clipped_px 1, 30/30) and the w4/headroom reading (crest 72.29, 0
  clipped, 34 samples, INVALID criteria) are from different runs/instruments; both are recorded as
  measured, neither is treated as the sole truth.
- This lane made no edits outside `_staging/roadmap/w24/audits/gap21_eye_emissive_decision.md`.
