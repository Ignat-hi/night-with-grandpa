# P1-5 — AAA art gates: reachability verdicts, the 27 items, and one bounded run

**Lane:** aaa-gates (read-only design). **Date:** 2026-12-09. **HEAD:** `820b5bf`.
**Only write made:** this file. No editor, no UBT, no MCP, no `Content/`, no `Config/`,
no `Source/`, no commit.

**Question put to this lane (`docs/ROADMAP.md:396`):** AAA detail is "1 of 27 items" with
"0 of 4 acceptance gates ever ran", and two gates are called *structurally unreachable*
(`GN_Face` has no Normal input and is `MSM_DefaultLit`; `GN_Cloth` is `BLEND_Opaque`, so the
masked tatter pass is "impossible by blend mode"). Either change the materials or rewrite the
two unreachable gates.

---

## 0. The answer, in ten lines

1. **0 of 27, not 1 of 27.** `Research/aaa_detail_execution_plan.md` §7 holds exactly
   **27 `- [ ]` lines and 0 `- [x]`** (counted this session over the whole file).
2. **No gate is "structurally unreachable" as a whole.** F4 and C4 each have **exactly one**
   blocked criterion; M3 and E4 have none. The other criteria are runnable today.
3. **`MSM_DefaultLit` is a shading model, not a material domain and not a blend mode.**
   The blend mode of all three materials is `BLEND_Opaque`. `MSM_DefaultLit` does **not** block
   the Normal input: `GN_Metal` is `MSM_DefaultLit` **with a Normal map wired**, and that is the
   project's own positive control in the same build.
4. **`GN_Cloth`'s blend mode is not the blocker.** Flipping it is a two-property edit that is
   visually inert with no `OpacityMask` expression; the real blocker is that **no tatter mask
   asset exists**. The project's own script says this in its log (`_staging/build/setup_cloth.py:662-663`).
5. **The two real face defects are in the albedo texture, not in the material graph.**
   `antag_face_4k` carries hard white rectangles painted over both eyes and a striped band over
   the mouth (cropped and viewed this session). No shading-model, Normal-input or blend-mode
   change can remove them; it is texture retouching on the identity source.
6. **E4 has run — at least four times on 2026-10-03 — and always failed ≥1 criterion.** Two of
   the runs scored 3 of 4 numeric criteria; the PIE series read c1 FAIL / c4 PASS; none exists
   after the 2026-10-04 retune `04ce2dd`. The "0 of 4 ever ran" is false for E4 only.
7. **M3, C4 and F4 have never run** and have no harness. That is the actual gap.
8. **E4's protocol was never achieved by its instrument:** the series ran at **1.164 s** per
   frame against a 0.5 s protocol — about **3.9 samples per 4.55 s breath cycle**, below the
   harness's own 4-sample reliability floor (its JSON prints the ratio inverted as `0.256` and
   grades the estimate `UNRELIABLE`), so no frequency was reported.
9. **Recommended disposition: rewrite F4-3 and C4-3/C4-4 into reachable form (document-only,
   minutes), do NOT change either material to unblock a gate, then run one bounded editor stage
   that executes M3 + the F4/C4 baselines, and one PIE stage that re-runs E4.** The two material
   changes worth doing are product work with their own render gates, not gate unblockers.
10. **The stage design is fully specified in §4 against UE 5.9 source read this session** —
    `set_level_viewport_camera_info` + `take_high_res_screenshot(bForceGameView=False)` for the
    static gates, the player pawn as the camera for the PIE series. `CaptureViewport` does not
    exist on 5.9 (byte-scan receipt, §4.1).

---

## 1. Premise corrections (measured, this session)

| # | Inherited claim | Measured | Evidence |
|---|---|---|---|
| 1 | "AAA detail: **1 of 27** items closed" (`README.md:1044`; `docs_1_outcomes.md:57`) | **0 of 27** | `Research/aaa_detail_execution_plan.md` §7 `:387-443`: 27 `- [ ]`, 0 `- [x]` |
| 2 | "`GN_Face`: blend mode — **`MSM_DefaultLit`**" (`README.md:1046`; roadmap row) | **Category error.** `MSM_DefaultLit` is the *shading model*; blend is `BLEND_Opaque` | `_staging/w258_material_audit.json` → `materials.GN_Face.shading_model = MSM_DEFAULT_LIT`, `.blend_mode = BLEND_OPAQUE` |
| 3 | "`MSM_DefaultLit` ⇒ pores/SSS cannot run" | **Half true, mis-attributed.** DefaultLit blocks *SubsurfaceColor*, not Normal. SSS was already rejected on measured grounds | `Research/MATERIAL_SPEC.md:519-541` (Subsurface block cut: 0.35 opacity loses the deferred path; 0.056 albedo has no transport energy); positive control: `GN_Metal` is `MSM_DEFAULT_LIT` with Normal wired |
| 4 | "Two of four gates **structurally unreachable**" | **Overstated: one blocked criterion per gate.** F4-3 is already cut by the project's own spec; C4-3 needs a missing asset, not a different blend mode | `MATERIAL_SPEC.md:549` (F4-3 `❌ CUT`); `setup_cloth.py:655-663` |
| 5 | "**0 of 4** acceptance gates ever executed" | **False for E4.** Four gate runs on 2026-10-03 (05:26, 13:47, 19:02, 20:51), plus six time-base experiments 21:29–22:18 | `_staging/build/eyes_flicker_gate_e4_result.json` (`started_utc 2026-10-03T05:26:01Z`, `numeric_criteria_passed: 3/4`, `numeric_verdict: FAIL`); `eyes_flicker_gate_e5_result.json` (13:47:13Z, 3/4 FAIL); `eyes_flicker_gate_e4_pie_result.json` (19:02:47Z, verdict null — missing `EDITORLevelLibrary`); `eyes_flicker_series_pie_result.json` (20:51:05Z, c1 FAIL / c4 PASS) |
| 6 | "`GN_Cloth: BLEND_Opaque` makes the masked pass **impossible by blend mode**" | **Mechanically true, causally backwards.** The blend flip is trivial; with no `OpacityMask` expression it renders identically. The mask asset does not exist | `w258` audit → `GN_Cloth.props.opacity_mask.node = null`, `.blend_mode = BLEND_OPAQUE`; `setup_cloth.py:662-663` "NOT SET: the OpacityMask *expression*. It needs T_Cloth_Tatter, which does not exist yet. Clip value alone masks nothing." |
| 7 | "`GN_Face` has **no Normal input**" (`GN_Face`) | **True at the last live read; statically confirmable at HEAD.** The asset references only two textures, and neither is a normal map | `w258` audit → `GN_Face.props.normal.node = null`; byte scan of `Content/GN_Character/GN_Face.uasset` (21 186 B) finds only `/Game/GN_Character/antag_face_4k` and `/Game/GN_Character/antag_eye_mask_4k` |
| 8 | *(new, this pass)* The eye "rectangular plate" and the mouth band are emissive/mask artifacts | **False. They are painted into `antag_face_4k`.** The eye mask asset is two smooth ellipses | `Art/WIP/v43_D_face_material.png` (1024², viewed: hard white rectangles, striped mouth band); `_staging/shots/asset_antag_eye_mask_4k.png` (viewed: feathered ellipses); `Art/WIP/antag_face_4k.png` crops at y 2100–2700 and 2400–3000 (viewed: the same rectangles and band are in the texture) |
| 9 | "`GN_Cloth` is a 1-node placeholder" (older wording) | **Stale.** One normal sample (`SAMPLERTYPE_Normal`) + constants; `MSM_Cloth` | `w258` audit; `GN_Cloth.uasset` (11 921 B) name table; `_staging/w300_material.py:1-9`, `:205-217` |

**One more correction this pass is worth stating on its own:** the face's albedo is a
**1080² source upscaled 4× to 4320²** (`antag.png` 1080×1080, `Art/WIP/antag_face_4k.png`
4320×4320, both re-measured with PIL this session). Pores at 1 mm are ~0.55 px at 1080 and
cannot be recovered by any normal map; the spec's pore-cut is the correct call and is already
written into the gate.

---

## 2. The four gates — definitions, verdicts, options, recommendations

The four acceptance gates are **M3** (metal), **C4** (cloth), **F4** (face), **E4** (eyes).
Definitions quoted from the plan; the expanded criteria tables live in `MATERIAL_SPEC.md`.

### 2.1 F4 — face (`aaa_detail_execution_plan.md:248-263`; expanded `MATERIAL_SPEC.md:547-553`)

**Definition (verbatim criteria):**
F4-1 identity Pearson `corr ≥ 0.90` and `≥ corr_before − 0.02`; F4-2 forehead high-frequency
variance `≥ 0.8×` the raw 1080 master; F4-3 cheek `transitions63` 12–30 (pores); F4-4 wrinkle-band
RMS contrast `≥ +30 %`; F4-5 (plan) VLM DRIFTED/SAME check. The spec adds **F4-5** mean linear
albedo `0.056 ± 0.008`, **F4-6** eyes brightest at 2.5 m, **F4-7** no rectangular plate around
either eye (`[VERIFIED] currently FAILING`).

**Reachability:** **reachable, with F4-3 already cut.** F4-3 is the only criterion that needed
pore data, and `MATERIAL_SPEC.md:549` cuts it because the source is 1080². **None of the
surviving criteria requires a Normal input.** F4-7 is a real, currently failing product defect —
and §1 row 8 shows it lives in the albedo texture, not the shading model.

**Option A — change the material (wire a Normal input).** Bake a first-party cavity/wrinkle
normal from `antag.png` (headless PIL/numpy high-pass), import as `TC_NORMALMAP`, connect
`MP_NORMAL` on `GN_Face`, sample as `SAMPLERTYPE_NORMAL`, sRGB off. Cost: ~half a day headless +
one editor stage + one shader compile + a render gate. **Buys visual wrinkle relief; unblocks
no criterion.** Switching the shading model to `MSM_Subsurface` must **not** be done — already
rejected on measured grounds at `MATERIAL_SPEC.md:519-541`.

**Option B — rewrite the gate.** Ratify the pore cut (`MATERIAL_SPEC.md:549`), adopt F4-5/F4-6/F4-7
as the gate's real criteria, and fix the plan text at `:258-259`. Cost: one document edit,
minutes. The visual claim lost is "pores visible at closeup" — which was never achievable from a
1080² source. The claim kept is "identity + wrinkle contrast + albedo + no plate", all measurable.

**Recommendation: B now; A only if F4-4 fails after the baseline.** Trade-off: B is free and
removes a false blocker; A is real art work with a real render gate and no gate-unblocking value.

### 2.2 C4 — cloth (`aaa_detail_execution_plan.md:187-200`; expanded `MATERIAL_SPEC.md:871-878`)

**Definition:** C4-1 weave `transitions63 ≥ 8`; C4-2 hood-patch `stdev 0.008–0.05`; C4-3 fray
`transitions63 ≥ 4` across a hole boundary; C4-4 ≥ 14 visible holes; C4-5 2.5 m silhouette still
reads as a hooded figure; spec adds C4-6 fold-valley contrast, C4-7 no back-face hole, C4-8 no
world-space crawl.

**Reachability:** **reachable except C4-3, and C4-4 is arithmetically suspect.** C4-3 needs an
`OpacityMask` driven by a tatter asset that does not exist. C4-4's "≥ 14" was asserted from "14
geometric holes", but the measured census of the working garment is **11 boundary loops — ten at
the hem and one 23-vertex notch — and the hood has 0 boundary edges**
(`Research/w277_cloak_shape_2026-11-16.md:66-73`, `:93-107`). If the shipped mesh carries 10
loops, C4-4's "≥ 14" cannot be satisfied by any render (same defect class as the tower test's
impossible bracket).

**Option A — change the material (Masked + tatter mask).** `blend_mode → BLEND_MASKED`,
`opacity_mask_clip_value = 0.33`, author `T_Cloth_Tatter` (R/G/B) + `T_Cloth_AO`, wire the
`Max(...)` chain with the polarity **proven on a frame** (the plan and the spec disagree on
polarity — one keeps holes, the other cuts everything else). Cost: ~1–2 days (bake + import +
wire + the shipped-mesh census) plus a real perf risk on the largest mesh; the project already
permits masked early-Z (`r.EarlyZPass=3`, `r.EarlyZPassOnlyMaterialMasking=True`), but it must be
verified at runtime. **The blend flip alone is inert** — do not perform it as a "fix".

**Option B — rewrite the gate.** Re-point C4-3 at the **geometric hem silhouette** (the ten hem
loops already supply tattered geometry), mark the alpha-tatter pass "material-optional, not
implemented", and set C4-4's count from the **shipped-mesh** boundary-loop census (one Blender
headless run) instead of the inherited 14. Cost: one document edit + one 10-minute census.

**Recommendation: B now; A only if the owner wants the alpha-tatter look and the census shows
enough rim loops.** Trade-off: B makes the gate satisfiable and keeps the flat charcoal cloak;
A adds rim fray at a masked-material cost and a polarity trap.

### 2.3 M3 — metal (`aaa_detail_execution_plan.md:119-133`; expanded `MATERIAL_SPEC.md:686-692`)

**Definition:** M3-1 rust coverage 15–35 % on the metal crop; M3-2 `|Δlum60| ≥ 0.15` rust vs clean;
M3-3 `transitions63 ≥ 8` across a rust patch; M3-4 ≤ 3 bright pixels in a 100×100 flat panel;
spec adds M3-5 clean-metal mean linear albedo 0.15–0.19, M3-6 metal < face < eyes at 2.5 m,
M3-7 not orange-painted chrome.

**Reachability:** **fully reachable, never run.** `GN_Metal` is `MSM_DefaultLit` / `BLEND_Opaque`
with BaseColor, Normal and ORM wired (`SAMPLERTYPE_Masks` on the ORM, `ComponentMask` G/B) — the
material is ready. Headless pre-check this session on the source map
(`_staging/tex/T_GNMetal_BaseColor.jpg`, 2048²): **rust 15.7 %** (inside M3-1's band), **mean
linear luminance 0.0730**, **clean-region mean 0.0697** — the last is below M3-5's 0.15–0.19, but
M3-5 measures the **render**, not the map, so it is a risk flag, not a verdict.

**Option A — change the material.** Only warranted **after** the baseline says M3-5 or M3-7
fails: regrade/bake the metal maps or adjust the graph, then re-run. Cost: one bake + one editor
stage + a render gate. Doing it now would destroy the "before" baseline the gate needs.

**Option B — rewrite the gate.** No structural blocker. The only defensible edits: define M3-5's
"clean-metal region" explicitly (whole map vs clean pixels), and let M3-6 reuse the same 2.5 m
frame as C4-5/F4-6. Cost: minutes. Changes no threshold.

**Recommendation: neither yet — run it.** Trade-off: one editor stage converts three
`[TARGET — UNMEASURED]` rows into numbers; pre-emptive material work would confound the baseline.

### 2.4 E4 — eyes (`aaa_detail_execution_plan.md:294-313`; expanded `MATERIAL_SPEC.md:1079-1087`)

**Definition:** E4-1 `(max−min)/mean` of eye-patch luminance over 12 captures at 0.5 s ∈ 0.15–0.45;
E4-2 frame-to-frame `|Δ| ≤ 0.08`; E4-3 ≥ 2 sign changes; E4-4 `max/min ≤ 1.5`; E4-5 eyes read at
2.5 m. Spec adds E4-6 mask conformance ±8 px (offline), E4-7 no rectangular plate (failing),
E4-8 2.06° eye-line tilt preserved (passing), E4-9 mouth plate not visible (failing).

**Reachability:** **reachable; it has run and failed.** The graph landed (two
`Time → Sine → Multiply → Add` chains → `Clamp`, audit expressions 1–11; retuned `04ce2dd`
2026-10-04). The gate is instrument-limited: the 2026-10-03 series ran at **1.164 s per frame**,
about 3.9 samples per 4.55 s cycle — under the harness's own 4-sample floor — so its frequency
estimate is `UNRELIABLE` and none is reported. E4-7 and E4-9 are **texture defects** (albedo
plates, §1 row 8), so they will keep failing until the texture is retouched, regardless of the
flicker.

**Option A — change the material/texture.** Retouch `antag_face_4k`: remove the white eye
rectangles and the mouth band (clone/heal from surrounding skin, or repaint the eye region from
the mask), and change the mask sample from `SAMPLERTYPE_COLOR` to `SAMPLERTYPE_MASKS` (linear).
Cost: image work on the **identity source** (owner-gated), one editor rewire, a render gate; the
risk is changing the face's look. This is the only option that can make E4-7/E4-9 pass.

**Option B — rewrite the gate.** Make the protocol executable by the instrument: ≥ 1.0 s cadence,
20 frames, frequency reported **only** if ≥ 2 samples/cycle, otherwise `UNVERIFIED`; and split
E4-7/E4-9 out as a named "texture defect" precondition so the numeric flicker gate can pass or
fail on its own. Cost: minutes, document-only.

**Recommendation: B now and run it; A is a separate product lane.** Trade-off: the numeric gate
becomes executable this week; the plate defect stays recorded as a visible, named failure instead
of silently invalidating the flicker measurement.

### 2.5 Disposition summary

| Gate | Whole-gate status | Blocked criterion | Recommended | Cost |
|---|---|---|---|---|
| F4 | reachable | F4-3 (cut already) | **B** rewrite; run it | minutes + 1 stage |
| C4 | reachable | C4-3 (missing asset), C4-4 (bad count) | **B** rewrite; run baselines | minutes + 1 census |
| M3 | reachable | none | **RUN it** | 1 stage |
| E4 | reachable | none (product fails E4-7/9) | **B** protocol + run; A later | minutes + 1 stage |

---

## 3. The 27-item table

Statuses: **DONE** = delivered with evidence; **PARTIAL** = delivered differently or partly;
**OPEN** = never done; **SUPERSEDED** = the plan's version is void; **MOOT** = sequencing item
that cannot be restored.

| # | Item (`aaa_detail_execution_plan.md` §7) | Status | Evidence / gap |
|---|---|---|---|
| 1 | M0 baseline captures + metrics (rust ≈ 0, Δlum ≈ 0) | **OPEN** | no `gn16_m0_metal_before.png`; `fd gn16_` finds 0 files repo-wide |
| 2 | M1 Blender rust node graph (Noise/ColorRamp/Voronoi/Pointiness) | **SUPERSEDED** | the metal is texture-driven, not a Blender bake: `GN_Metal.uasset` (16 147 B) wires `T_GNMetal_BaseColor/Normal/ORM` |
| 3 | M1 2K bakes `T_Metal_BC/RustM/N/Rough` | **SUPERSEDED** | shipped maps are `T_GNMetal_*` (2048², `_staging/tex/`) |
| 4 | M2 UE graph `M_GN_Metal` with RustM lerp | **PARTIAL** | no master material `M_GN_Metal` and no RustM lerp; `GN_Metal` is a direct UMaterial: 3 samples + `ComponentMask` on ORM (`w258` audit) |
| 5 | M3 ask-eyes + metrics | **OPEN** | never run; no harness; headless pre-check rust 15.7 %, clean albedo 0.0697 |
| 6 | Option B bevel re-export | **OPEN** | not done; no recorded eyes demand for true edge glints |
| 7 | C0 baseline (`transitions63 < 3`) | **OPEN** | no `gn16_c0_cloth_before.png` |
| 8 | C1 weave `T_Cloth_Weave_N` (1.5 mm, tiling 8×) | **PARTIAL** | `T_GNCloth_Normal` is wired (`SAMPLERTYPE_Normal`, `GN_Cloth.uasset` name table); not the specified Wave bake; tiling unverified |
| 9 | C2 tatter mask + Masked pass | **OPEN** | no `T_Cloth_Tatter`; `setup_cloth.py:662-663` records the refusal; blend stays `BLEND_OPAQUE` (`w258`: `opacity_mask.node = null`) |
| 10 | C3 values (0.035 base, rough 0.62, spec 0.35, sheen 0.35) | **PARTIAL** | shipped values differ: charcoal sRGB 57/57/62, metallic 0, rough 0.9, spec 0.15 (`_staging/w300_material.py:1-9`, `:205-217`) |
| 11 | C4 gate | **OPEN** | never run |
| 12 | F0 identity baseline (`corr_before`, cheek < 5) | **OPEN** | no `gn16_f0_face_before.png` |
| 13 | F1 pore normal from photo high-pass | **OPEN / CUT** | no normal asset; F4-3 cut (`MATERIAL_SPEC.md:549`); 1080² source (`antag.png` measured 1080×1080) |
| 14 | F2 wrinkle cavity → albedo darken, bump 0.6 | **OPEN** | `GN_Face` BaseColor is a bare `TextureSample` (`w258` audit) — no cavity multiply |
| 15 | F3 SSS values (Subsurface model, opacity 0.35) | **DECIDED AGAINST** | `MATERIAL_SPEC.md:519-541`: keep DefaultLit, Subsurface Weight 0, Opacity 1.0 |
| 16 | F4 gate | **OPEN** | never run |
| 17 | No external skin assets | **DONE** | `GN_Face` references only `antag_face_4k` + `antag_eye_mask_4k` (byte scan) |
| 18 | E1 `T_EyeMask_4K` (threshold + blur + rethreshold) | **PARTIAL** | `antag_eye_mask_4k` (31 297 B) exists and is sampled, but as `SAMPLERTYPE_COLOR`; it is two smooth ellipses (viewed); the rectangles are in the albedo, not the mask |
| 19 | E2 graph (Time→Sin→Clamp 0.8–1.2, per-eye desync) | **DONE** | `w258` audit expressions 1–11: two Time/Sine/Multiply/Add chains → `Clamp`; retuned `04ce2dd` (2026-10-04) |
| 20 | E3 12 PIE captures 0.5 s apart | **PARTIAL** | ran 2026-10-03 at **1.164–1.319 s** gaps; the 28-frame series spans 6.9 cycles at ~3.9 samples/cycle, graded `UNRELIABLE`, frequency not reported (`eyes_flicker_series_pie_result.json` `sampling`/`frequency`) |
| 21 | E4 gate | **PARTIAL / FAIL** | 4 runs 2026-10-03; two at 3/4 criteria; series c1 FAIL / c4 PASS; none after `04ce2dd` |
| 22 | All M/C/F/E done BEFORE #15 Chaos Cloth | **MOOT** | #15 already shipped (`CA_GN_Cloak` bound and simulating); the ordering cannot be restored |
| 23 | 5-frame full-suite static gate → freeze materials | **OPEN** | no such capture set exists |
| 24 | #15 cloth paint + config + motion gate | **DONE ELSEWHERE** | the cloak is bound/simulating with repaired constraints; the motion gate as specified was never run |
| 25 | Constraint logged: no re-import after #15 without re-paint | **DONE** | written at `aaa_detail_execution_plan.md:351-353`; its value is demonstrated by the v4 re-import regression and repair |
| 26 | CC0 provenance table verified in a browser | **OPEN** | the plan's own §6 marks every row `[UNCITED]`; no verification recorded |
| 27 | Face = `antag.png` only | **DONE** | byte scan: exactly two textures, both first-party-derived |

**Reading the table:** 5 DONE, 5 PARTIAL, 12 OPEN, 2 SUPERSEDED, 2 MOOT/DECIDED-AGAINST, 1 DONE
ELSEWHERE (counts overlap where an item has two clauses). **No checkbox was ever ticked** — the
five DONE rows were delivered without updating the plan's §7, which is why the checklist reads 0.

---

## 4. The bounded editor stage

### 4.1 Why the old harness cannot run, and what the 5.9 route is

| 5.8 assumption | 5.9 reality (measured) |
|---|---|
| MCP `EditorAppToolset.CaptureViewport` | **Does not exist on 5.9.** Byte scan of `UnrealEditor-EditorToolset.dll`: `CaptureViewport` 0 hits ASCII / 0 UTF-16, with positive controls `CaptureEditorImage` 1/2, `SetCameraTransform` 1/1, `GetCameraTransform` 1/1 (`_staging/roadmap/w10a/render_capture.py:5-22`, receipt `park_census_prep_receipt.md` §3) |
| `SetCameraTransform` for framing | Gone with the toolset. The Python route is `UnrealEditorSubsystem.set_level_viewport_camera_info` (`UnrealEditorSubsystem.h:42`), with a **read-back** available at `:32` |
| `take_high_res_screenshot(w,h,path)` just works | 5.9 signature adds `bForceGameView=true` **by default** (`AutomationBlueprintFunctionLibrary.h:143-144`), and the implementation **toggles the viewport into game view** when true (`.cpp:1246-1250`). In the editor world (no PIE) that is the wrong viewport — pass `bForceGameView=False` |
| the path argument is honoured | It is **not reliable**; frames land in `FPaths::ScreenShotDir()` (`_staging/build/art_pass_park.py:943-955`). Harvest from `Saved/Screenshots` by filename stem + mtime |
| the call is cheap | `TakeHighResScreenshot` calls `FinishLoadingBeforeScreenshot() → FAssetCompilingManager::FinishAllCompilation()` **synchronously on the game thread** (`.cpp:1265`). On a cold editor this wedged a run for 10+ min while shader jobs failed (`_staging/roadmap/editor_wave_receipt.md:30-66`) |

**The two proven 5.9 routes:**

- **Editor world (static gates):** `set_level_viewport_camera_info(loc, rot)` → read back with
  `get_level_viewport_camera_info()` and require ≤ 1 cm delta → `take_high_res_screenshot(1280,
  720, name, None, False, False, ComparisonTolerance.LOW, "", 0.0, force_game_view=False)` →
  harvest `Saved/Screenshots/*name*` with mtime freshness. Optional lens control:
  `LevelEditorSubsystem.set_level_viewport_fov(fov, "LevelViewport")` (`LevelEditorSubsystem.h:177`).
  **Keyword spelling:** UE Python drops the leading `b` on bool parameters — measured in this
  project at `_staging/build/setup_cloth.py:659` (`bOnlyIfIsDirty` → `only_if_is_dirty`), so
  `bForceGameView` is expected as `force_game_view`. The stage must probe and **print** the
  accepted spelling once before the first capture; a wrong keyword raises, it does not silently
  ignore, but the probe makes the failure legible.
- **PIE (E4 series):** the player pawn is the camera. Teleport it to the station
  (`pawn.set_actor_location`), aim with `PlayerController.set_control_rotation`, then
  `take_high_res_screenshot(..., bForceGameView=True)` captures the game view. PIE is started by
  `_staging/roadmap/w10a/w10a_common.py:598` (`start_pie`, MCP `StartPIE` → subsystem fallback).

### 4.2 Stage A — static gate pack (M3 + F4 + C4 baselines), editor world, no PIE

**Script:** `_staging/roadmap/aaa/aaa_gates_static.py` (new; editor lane owns it).
**Runner:** either add two entries to `_staging/roadmap/w18/w18_run.ps1` `$STAGES` (clean), or use
the zero-edit override form, which the runner already supports:
`w18_run.ps1 -Stage E7 -ScriptPath E:\GNight\_staging\roadmap\aaa\aaa_gates_static.py -Tag aaa_static -Marker "AAA STATIC DONE" -PassPattern "AAA STATIC VERDICT:\s*PASS" -TimeoutSeconds 1200 -Rhi`
(E7 is the `file` route; `-Rhi` forces RHI on — `w18_run.ps1:254-256`).

**Sequence (all bounded, nothing saved):**
1. **Close the three `[UNVERIFIED at HEAD]` rows first** (cheap, read-only):
   `get_editor_property` on `GN_Face`/`GN_Cloth`/`GN_Metal` for `blend_mode`, `shading_model`,
   `opacity_mask_clip_value`, `two_sided`; and `MaterialEditingLibrary.get_material_property_input_node(mat,
   MP_NORMAL)` for each. Write them to the JSON before any capture, so a capture failure still
   yields the property verdict.
2. **Load `L_ParkNight` explicitly** and assert the map name three ways (`get_current_level()`,
   the engine's PIE copy line if present, and a literal world-name print) — AGENTS §3 trap 7.
3. **Find the threat** (`BP_Threat_C` / `GNThreat`) in the editor world; read its actor transform
   and the world z of the `head` bone (`SkeletalMeshComponent.get_bone_transform`), with a bare
   fallback of `actor_z + 170` recorded as a fallback, never silently used.
4. **Spawn one transient DirectionalLight** via
   `EditorActorSubsystem.spawn_actor_from_class(cls, loc, rot, transient=True)` — C++
   `bTransient` (`EditorActorSubsystem.h:230`), Python spelling by the same `b`-drop rule; the
   stage probes and prints it. Intensity read back, `light_color = unreal.Color(255,255,255,255)`
   (the 5.8 type trap is recorded at `_staging/build/render_gate_capture.py:670-682`). Destroy it
   in a `finally` (`destroy_actor`, `:236`). **Never save the level; never save the light.**
5. **Four stations**, camera computed from the threat's yaw (the reusable math is
   `_staging/build/eyes_flicker_gate_e4.py:1259-1305` — it is camera *math*, not the dead MCP
   transport):
   | Frame | Distance | Aim | Lens | Gate |
   |---|---|---|---|---|
   | `face` | 150 cm, front (yaw + 270° measured face azimuth) | head z | FOV 25° (long lens; head ≈ 66 % of frame) | F4-1…F4-7 |
   | `cloth` | 100 cm | chest/hem midpoint | FOV 40° | C4-1, C4-2, C4-3, C4-4 |
   | `metal` | 120 cm, 3/4 (yaw + 35°) | skull z | FOV 35° | M3-1…M3-7 |
   | `body` | 250 cm | z ≈ 100 cm | FOV 60° | C4-5/6/7, M3-6, F4-6 |
6. **Per station:** 3 settle frames, keep the last, record the full mean-luminance ramp (a
   climbing ramp = `EXPOSURE-NOT-SETTLED`, which fails the frame — the settled-frame rule from
   `_staging/build/capture_eyes_gate_towerhome.py:1-40`). Then **one unlit albedo companion**:
   console `SHOW_ShowFlag.Lighting 0`, `SHOW_ShowFlag.Tonemapper 0`,
   `SHOW_ShowFlag.EyeAdaptation 0` via `SystemLibrary.execute_console_command(world, cmd)`
   (`render_gate_capture.py:96-110`, `:371`), restore after. The unlit frame is the one M3-1/M3-5
   read; the lit frame is M3-2/3/4.
7. **Metrics headlessly** in `_staging/roadmap/aaa/aaa_metrics.py` (PIL 12.3.0 + numpy 2.5.3,
   both present): rust %, `lum60`, `transitions63`, bright-pixel count, hood `stdev`, fold
   contrast, mean linear albedo, eye/face/metal luminance ratios. Output
   `_staging/roadmap/aaa/aaa_static.json`.
8. **Verdict split, on purpose:** `AAA STATIC VERDICT: PASS` means *the instrument ran* (all four
   stations captured, fresh, metrics computed). The **art** verdict is a separate line per gate —
   `AAA GATE M3: 4/7 PASS`, `AAA GATE F4: …` — so an art failure can never be read as a broken run,
   and a broken run can never be read as an art verdict.
9. **Native Read** on the four kept frames by the orchestrator; the render gate is the eyes, not
   the JSON.

### 4.3 Stage B — E4 re-run, PIE

**Script:** `_staging/roadmap/aaa/aaa_gates_e4.py` (new). **Runner:** zero-edit form
`w18_run.ps1 -Stage E2 -ScriptPath … -Tag aaa_e4 -Marker "AAA E4 DONE" -PassPattern "AAA E4 VERDICT:\s*PASS" -TimeoutSeconds 1800`
(E2 is `exec` + RHI + MCP — the PIE shape, `w18_run.ps1:100-116`).

1. PIE on `L_HomeDawn` (the CS_03 station is the one place where the face is already framed and
   the rim light is the specified sodium rim; E3P proved the framing) **or** `L_ParkNight` with
   `gn.night.autoplay` and the pawn teleported to the station.
2. Teleport the pawn to 150 cm in front of the head, aim with `set_control_rotation`; verify the
   eye pair is in frame on capture 1 by locating the brightest connected region inside the head
   box (the 5.8 harness's `POSE_OVERRIDE az=270` is the starting constant; confirm, do not
   inherit).
3. **20 captures at the fastest achievable cadence**, recording every measured gap. Do **not**
   claim 0.5 s. Compute E4-1..E4-4; report the frequency only if ≥ 2 samples/cycle, else
   `UNVERIFIED` (this is the correction the 2026-10-03 series already proved necessary).
4. One 2.5 m frame for E4-5; one native Read for E4-7/E4-9 (expected FAIL until the albedo
   retouch — that is a product finding, not a stage failure).
5. Stop the PIE and wait for the game world to end (`w10a_common.stop_pie`, `wait_no_game_world`).

### 4.4 Cost and stop rules

- **Stage A:** one editor boot (warm DDC, ~4–8 min) + 8 captures + metrics ≈ **10–15 min**;
  timeout 1200 s. **Stage B:** one PIE boot + a 20 s series ≈ **10–20 min**; timeout 1800 s.
- **Both are the ONE editor lane of their wave** (AGENTS §2.1 rule 5) and require a **green build
  first** — the working tree currently carries uncompiled `Source/` changes (w17 wave).
- **Stop rules:** no fresh PNG → `UNVERIFIED`, never PASS; camera read-back > 1 cm → FAIL the
  frame; near-black after the light sweep → record and stop, do not brighten the verdict; any
  `save`/`save_loaded_asset` call is a defect in the stage script (the static stage must leave
  `git status Content/` unchanged, which is checkable afterwards).

---

## 5. UNVERIFIED register (each with the check that closes it)

| Item | Why it matters | Closing check |
|---|---|---|
| Live `blend_mode` / `shading_model` at HEAD | the audit is a 2026-11-16 read; the 5.9 resave is 2026-12-06 | Stage A step 1 (editor property read) |
| `GN_Face` Normal pin unconnected at HEAD | strongest evidence is the byte scan (no normal texture) + the Nov-16 read | Stage A step 1 (`get_material_property_input_node(MP_NORMAL)`) |
| Shipped `GN_Grandpa_v43` boundary-loop count | C4-4's "≥ 14" may be unsatisfiable (working blend has 10 hem loops) | Blender headless census of `Art/GN_Grandpa_v43.fbx` |
| Whether the masked cape enters early-Z | overdraw on the largest mesh, only if A is chosen | PIE + `r.EarlyZPass` dump after a Masked build |
| Exact E2 clamp values (0.8–1.2) | the audit lists classes, not constants | Stage A step 1 or the E4 graph walk |
| Whether the mouth band is albedo or a second mesh card | the crop shows it in the texture; a card would change the fix | one native Read of the unlit face frame after retouch, or a mesh-material census |
| `T_GNCloth_*` / `T_GNMetal_*` licences | release hygiene; the plan's own provenance table is `[UNCITED]` | read the source licence pages (browser) and record |

---

## 6. Decisions requested

1. **Ratify the two gate rewrites** (F4-3 cut already in the spec; C4-3 → geometric hem, C4-4 →
   measured loop count). Document-only, no product change. Recommended: yes.
2. **Authorize Stage A (static) and Stage B (E4) as the next editor lane(s).** Both are
   measurements, not art changes; together they convert **12** `[TARGET — UNMEASURED]` rows and
   three `[UNVERIFIED]` rows into verdicts. Recommended: yes.
3. **Do not flip `GN_Cloth` to Masked without a mask asset.** If the alpha-tatter look is wanted,
   fund the `T_Cloth_Tatter` bake + shipped-mesh census as a separate art lane with its own render
   gate.
4. **The face retouch is the only fix for F4-7/E4-7/E4-9**, and it edits the identity source.
   Owner sign-off required before any pixel of `antag_face_4k` changes.
5. **Correct the records** (not owned by this lane): `README.md:1037-1055`, `docs_1_outcomes.md:57`
   and `docs/ROADMAP.md:396` should read **0 of 27**, "**one blocked criterion per gate**", and
   "**E4 ran, failed, not re-run after `04ce2dd`**" instead of "0 of 4 ever ran".

---

## 7. Evidence index (every file read or measured this session)

- Checklist and gates: `Research/aaa_detail_execution_plan.md` (443 lines; §7 at `:387-443`);
  `Research/MATERIAL_SPEC.md:509-553`, `:686-692`, `:815-878`, `:1079-1105`.
- Live material audit (2026-11-16): `_staging/w258_material_audit.json`.
- Byte scans: `Content/GN_Character/GN_Face.uasset` (21 186 B), `GN_Cloth.uasset` (11 921 B),
  `GN_Metal.uasset` (16 147 B).
- Material authoring: `_staging/build/setup_cloth.py:650-663`; `_staging/w300_material.py:1-9`,
  `:205-217`.
- E4 receipts: `_staging/build/eyes_flicker_gate_e4_result.json`,
  `eyes_flicker_gate_e5_result.json`, `eyes_flicker_gate_e4_pie_result.json`,
  `eyes_flicker_series_pie_result.json`; retune commit `04ce2dd` (2026-10-04).
- Frames: `Art/WIP/v43_D_face_material.png` (1024², viewed); `_staging/shots/asset_antag_eye_mask_4k.png`
  (viewed); `Art/WIP/antag_face_4k.png` crops y 2100–2700 / 2400–3000 (viewed); `antag.png`
  1080×1080, `antag_face_4k.png` 4320×4320 (PIL).
- Metal source map: `_staging/tex/T_GNMetal_BaseColor.jpg` (2048²; rust 15.7 %, mean linear
  0.0730, clean 0.0697).
- Cloth census: `Research/w277_cloak_shape_2026-11-16.md:66-73`, `:93-107`.
- 5.9 capture route: `_staging/roadmap/w10a/render_capture.py:1-150`, `:600-900`;
  `_staging/roadmap/w10a/w10a_common.py:88`, `:598-660`;
  `_staging/roadmap/w18/w18_run.ps1:18-31`, `:85-256`, `:300-400`;
  `_staging/roadmap/w18/w18_e3_hood.py:630-700`;
  `_staging/roadmap/editor_wave_receipt.md:30-66`;
  `_staging/build/render_gate_capture.py:1-70`, `:96-110`, `:643-700`;
  `_staging/build/art_pass_park.py:943-955`;
  `_staging/build/eyes_flicker_gate_e4.py:1259-1305`;
  `_staging/build/capture_eyes_gate_towerhome.py:1-40`, `:1490-1560`.
- Engine 5.9 source: `Engine/Source/Editor/UnrealEd/Public/Subsystems/UnrealEditorSubsystem.h:32`,
  `:42`; `Engine/Source/Developer/FunctionalTesting/Public/AutomationBlueprintFunctionLibrary.h:143-144`;
  `.../Private/AutomationBlueprintFunctionLibrary.cpp:1234-1277`;
  `Engine/Source/Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:230`, `:236`;
  `Engine/Source/Editor/LevelEditor/Public/LevelEditorSubsystem.h:177`.
- Records: `docs/ROADMAP.md:396`; `_staging/roadmap/docs_1_outcomes.md:57`; `README.md:1037-1055`.
- HEAD: `820b5bf` (2026-12-09).
