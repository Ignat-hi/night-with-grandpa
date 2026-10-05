# Cutscene framing verdict — audit of commit `5bfb381`

**Lane:** W6-2 (READ-ONLY). **Date:** 2026-10-05.
**Question:** does `5bfb381`'s claim — *"The cuts fire and two of the three now frame him; the
third is the AI, not the camera"* — hold?

**Short answer: HALF. The "two of the three" is true and I verified it by looking. The "the third
is the AI, not the camera" is REFUTED by the commit's own receipt: `CS_03_Dawn`'s camera yaw is a
frozen constant for all 32 frames, which is precisely a camera defect, and the park and factory
receipts prove a *tracking* yaw was available and was used there.**

Everything below was measured in this session. Where I could not verify a claim I say
`UNVERIFIED` rather than repeating it.

---

## 1. Method, and the two instruments I refused to trust

Two candidate shortcuts were rejected before use, and both rejections are part of the finding.

**1.1 The receipt's own arithmetic — accepted, but only after I reproduced it independently.**
`_staging/w5_framing_verdict.txt` is a human-readable receipt. A receipt is a claim with a file
attached, so I recomputed every angle from the raw per-frame `cine_loc` / `cine_rot` /
`threat_loc` in `Research/evidence/cutscene_camcut_pie/after_w5/result_L_*.json`.

Off-axis = the angle between the camera's forward axis and the camera→antagonist vector, in 3D
(UE rotator convention, `forward = (cos(p)cos(y), cos(p)sin(y), sin(p))`). This is the conservative
measure: a 3D cone angle is always ≥ the azimuth-only figure.

**The instrument was proven on controls before any result was quoted:**

| Control | Expected | Got |
|---|---|---|
| camera dead-on target | cone 0 | **0.000** |
| +X-facing cam, target due +Y | az 90 | **90.000** |
| +X-facing cam, target 30° off | az 30 | **30.000** |
| +X cam yawed 45°, target 30° off | az 15 | **15.000** |
| the real worst frame, full precision | 35.14 | **35.14** |

⛔ **I published a wrong zero first and caught it.** An early version of my sweep reported
`MAX cone angle = 0.00` for all three cutscenes, which would have been a spectacular finding
("the camera aims exactly at him on every frame"). It was my bug: PowerShell split the nested commas
inside `[Math]::Min(1,[Math]::Max(-1,$dot))` when it appeared in a `-f` format argument list, so
`Acos` received garbage. The tell was that `dot = 0.8177` and `cone = 0.0000` appeared on the same
line. With the value hoisted into a variable the true answer is `arccos(0.8177) = 35.14°`.
**A zero from an arithmetic exception is not a result.**

**1.2 "Is the subject on screen?" by image statistics — REJECTED, it failed its control.**
The obvious cheap instrument is a luminance/colour statistic. I built it (mean, standard deviation,
quantised-colour count) and tested it on **10 frames whose ground truth I had already established by
opening them with the `read` tool**:

| | subject-visible frames (6) | empty frames (4) |
|---|---|---|
| stdev range | 4.47 … 49.72 | 3.00 … 48.03 |
| quantised colours | 7 … 64 | 21 … 46 |

**The ranges overlap completely.** The flat banded "wall" frames score stdev 48; the factory frame
with a clearly readable full-body antagonist scores **7** colours (it is near-monochrome dark red).
Separation on stdev: **−43.56**. On colour count: **−39**. The instrument is worse than useless here —
it would have inverted the answer on the factory shot.

**So I did not use it to classify anything.** Every subject-present / subject-absent judgement below
is an eye judgement on a frame I opened, and I name the file. Where I did not open every frame I
report a **bounded range**, never a count.

---

## 2. The per-cutscene table

`half-FOV = 37.5°` in all three (the receipt's own figure, and `cine_fov: 37,5` in the JSON).

| Cutscene | Renders? | Subject in frame — **verified by eye** | Worst off-axis (my recompute) | Margin to edge | Verdict |
|---|---|---|---|---|---|
| `CS_01_Gate` (park) | yes | **YES** — `cut_011`, `cut_020`, `cut_024` all show the hooded figure, eye-glint visible, behind the red railing | **2.93°** | 34.57° | ✅ **FIXED** — but its **final** frame `cut_025` is empty |
| `CS_02_Factory` | yes | **YES** — `cut_018`, `cut_025` show a full-body hooded figure, red key light, endoskeleton ribs legible | **6.48°** | 31.02° | ✅ **FIXED** — but its **final** frame `cut_026` is empty |
| `CS_03_Dawn` (home) | yes | **PARTIAL** — `cut_000`, `cut_008`, `cut_016` show him large and centred; `cut_020` at the right edge; **`cut_023` reduced to a sliver at the extreme right border**; **`cut_025`, `cut_030` = flat banded wall, no subject; `cut_031` = exterior rooftop, no subject** | **35.14°** | **2.36°** | ❌ **NOT FIXED** — `32/32` is false on the screen |

### Frames I opened and what was in them

| File | Subject? | What I actually saw |
|---|---|---|
| `committed_w5/CS_01_Gate_COMPOSED_cut_011.png` | **yes** | hooded silhouette centre-frame behind red railing, white eye glint |
| `committed_w5/CS_01_Gate_COMPOSED_cut_020.png` | **yes** | same, slightly pushed in, figure right of centre |
| `after_w5/L_ParkNight_CS_01_Gate_cut_024.png` | **yes** | figure dead centre, fully readable silhouette |
| `after_w5/L_ParkNight_CS_01_Gate_cut_025.png` | **NO** | bare ground plane, dark sky, one bare branch. Empty. |
| `committed_w5/CS_02_Factory_COMPOSED_cut_018.png` | **yes** | full-body hooded figure, red-lit, ribs/tatters legible |
| `after_w5/L_FactoryNight_CS_02_Factory_cut_025.png` | **yes** | full-body figure right of centre, red-lit, cloak fringe + legs visible |
| `after_w5/L_FactoryNight_CS_02_Factory_cut_026.png` | **NO** | dark red interior, industrial racks. No figure. |
| `committed_w5/CS_03_Dawn_COMPOSED_cut_000.png` | **yes** | hooded figure ~48% across, large, dawn-lit |
| `committed_w5/CS_03_Dawn_COMPOSED_cut_008.png` | **yes** | same shot, figure ~51% across |
| `after_w5/L_HomeDawn_CS_03_Dawn_cut_016.png` | **yes** | figure large, ~59% across |
| `after_w5/L_HomeDawn_CS_03_Dawn_cut_020.png` | **yes, marginal** | figure hard against the right border, ~90% across |
| `after_w5/L_HomeDawn_CS_03_Dawn_cut_023.png` | **barely** | only a sliver of hood at the extreme right edge |
| `after_w5/L_HomeDawn_CS_03_Dawn_cut_025.png` | **NO** | four flat horizontal bands. Featureless. |
| `after_w5/L_HomeDawn_CS_03_Dawn_cut_030.png` | **NO** | four flat horizontal bands. Featureless. |
| `after_w5/L_HomeDawn_CS_03_Dawn_cut_031.png` | **NO** | exterior rooftop, roof-monitor railing, window; no figure |

⛔ **The commit ships no PNG at all.** `git show 5bfb381 --stat` lists 26 files, none of them an
image. The six `*_COMPOSED_*.png` and three `FINDING_*.png` under
`Research/evidence/cutscene_camcut_pie/committed_w5/` exist on disk but are **not in the commit**.
A render nobody committed is a render that did not happen (`AGENTS.md` §4.1).

⛔ **And for `CS_03_Dawn` the shipped selection is the two best frames in the shot.** The committed
evidence is `cut_000` and `cut_008`; the worst frame is `cut_031` at 35.14°, and `cut_025`/`cut_030`
are bare walls. The frames that would falsify the claim were not the ones kept.

---

## 3. The "before" baseline is real — I reproduced it

Recomputed from the pre-change receipts in the parent directory
`Research/evidence/cutscene_camcut_pie/result_L_*.json`:

| Cutscene | before, in-frustum | before, cone range | after, in-frustum | after, cone range |
|---|---|---|---|---|
| `CS_01_Gate` | **0 / 27** | 121.53° … 127.57° | 26 / 26 | 0.04° … 2.93° |
| `CS_02_Factory` | **0 / 29** | 72.62° … 103.08° | 27 / 27 | 0.02° … 6.48° |
| `CS_03_Dawn` | **15 / 32** | 14.23° … 55.99° | 32 / 32 | 0.00° … 35.14° |

This matches the brief's prior figures (0/27 @ 121.5–127.6°, 0/29 @ 72.6–103.1°, 15/32) **exactly**.
So the improvement in *aim* is real and large: the park went from 127° off-axis to under 3°. That
part of the commit is solid and I confirm it.

Control that these are not zeros-from-exceptions: `result_L_ParkNight.json` carries 62 samples of
which 26 are `view_target_is_cine=True` and all 26 have both `cine_loc` and `threat_loc`;
`result_L_FactoryNight.json` 71/27/27; `result_L_HomeDawn.json` 62/32/32.

---

## 4. Root cause of the `CS_03_Dawn` failure — and it is the camera

This is the part that refutes the commit's headline, so here are the raw camera tracks.

**Park and factory: the yaw TRACKS the antagonist.**

- `CS_01_Gate` yaw `144.4 → 144.6 → 144.3 → 142.0`; worst cone **2.93°**
- `CS_02_Factory` yaw `142.4 → 149.8 → 155.7 → 161.1`; worst cone **6.48°**

In both, the camera's *position* stops moving partway through and only the yaw keeps rotating — i.e.
the shot dollies in, then pans to hold the subject. That is exactly the behaviour the commit
describes: *"each shot carries the antagonist's MEASURED path, and `_look_at` derives the aim."*

**Home: the yaw is a CONSTANT.**

`CS_03_Dawn` yaw is **`90.0` on all 32 frames** — it never changes by a tenth of a degree. Meanwhile
the antagonist walks: stationary at `(700, 700)` through frame 16, then off to `x = 42`,
`y = 1024` by frame 31. The cone therefore grows monotonically:

```
n=16  cone 0.01   n=22  cone 16.74   n=27  cone 22.41
n=20  cone 12.69  n=24  cone 19.91   n=29  cone 28.53
n=23  cone 18.43  n=26  cone 22.41   n=31  cone 35.14   <- 2.36 deg from the frame edge
```

With the camera at `x = 700` yawed due north, camera-right is west (−X), so a subject walking to
*lower* `x` drifts to the **right** of frame — which is precisely what I see: centred at `cut_016`,
at the edge at `cut_020`, a sliver at `cut_023`, gone by `cut_025`.

⛔ **So the defect is a frozen camera yaw.** The commit's own remedy — derive the aim from the
measured path — was applied to the park and the factory and **not applied to Home**, which was
authored as a fixed hold on `(700, 700)`. The claim *"the third is the AI, not the camera" is
therefore refuted on the commit's own data*: a tracking yaw held the other two shots to ≤ 6.48°
while the AI was wandering just as randomly.

The commit does defend the choice honestly — *"a fixed key cannot promise more than the hold"* —
and it separately concedes that envelope coverage is *"a figure (1655/1986) rather than a pass."*
But a 35.14° worst frame and an empty picture for the back third of the cut is a **camera**
outcome, and calling it AI-only misattributes it.

---

## 5. Why the certification passes frames that are empty

The certification is `cone ≤ 37.5°`. That is a claim about a **field**, and the commit itself uses
the project's own aphorism — *"In-frustum is a claim about a FIELD; visibility is a claim about the
SCREEN"* — in the same message. It then does not apply it to its own headline number.

The certification is additionally **occlusion-blind**, and the commit says so: *"no trace API
reachable from Python passes a down-must-hit/up-must-miss control on this build, so occlusion is NOT
measurable here."*

That concession is exactly what defeats `CS_03_Dawn`. At `cut_025` the recorded cone is **21.23°**,
which puts him at ~78% across frame — plainly visible *if unobstructed*. The frame is empty.
**Deduction, not measurement:** the geometry says in-frustum and the render says nothing is there,
therefore he is occluded (or his mesh is not rendering). I could not measure which — that needs the
editor, which is out of scope for a read-only lane. Cause: `UNVERIFIED`.

### A separate, smaller defect: the last frame of every cut is not a cut frame

The **final** `view_target_is_cine=True` sample of each cutscene shows no subject, and in each case
it is the frame immediately after a frame that does:

| Cutscene | second-to-last | last cine frame | last frame's cone |
|---|---|---|---|
| `CS_01_Gate` | `cut_024` — subject dead centre | `cut_025` — **empty** | 2.93° |
| `CS_02_Factory` | `cut_025` — subject clear | `cut_026` — **empty** | 6.48° |
| `CS_03_Dawn` | `cut_030` — already empty | `cut_031` — **empty** | 35.14° |

For the park this cannot be a framing failure: `cut_024` (cone 2.74°) and `cut_025` (cone 2.93°) are
almost the same camera and the same subject position, yet one shows him dead centre and the other
shows bare ground. **Most probable cause is a capture/state lag — the final sample's screenshot was
taken after the camera cut released the view target — but I did not prove it. `UNVERIFIED`.**
Either way the `N/N` totals are each over-stated by one.

---

## 6. What I could not verify — `UNVERIFIED`

Everything in the commit beyond framing and the receipt's arithmetic:

1. **Suite counts** — `219 found / 219 / 218 Success + 1 Fail` and `225 / 225 / 224 + 1`, and the
   identity of `GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` as the deliberate red.
   No editor, no build in this lane. `UNVERIFIED`.
2. **"53/53 self-test still green"** for `emissive_headroom_gate_v43.py`. `UNVERIFIED`.
3. **The `sigma_floor_luma` → `sigma_floor_linear` rename** and its line reference (`:1581`).
   `UNVERIFIED` — I did not open the file.
4. **"the map assertion caught it twice before a single image was taken"** — a claim about history.
   `UNVERIFIED`.
5. **Whether the empty `CS_03_Dawn` frames are occlusion or a non-rendering mesh.** `UNVERIFIED`.
6. **Whether the empty final frame of each cut is a capture lag or a real fault.** `UNVERIFIED`.
7. **The `1655/1986` envelope coverage figure.** `UNVERIFIED`.
8. **Vertical FOV.** Every angle above is horizontal-or-cone; the receipt certifies only the
   horizontal. Worst elevation I measured is 3.01° (home), so this is almost certainly immaterial,
   but the certification does not check it. `UNVERIFIED` as a certified property.
9. **Exact frame counts of subject-visible frames.** I opened 15 frames. I can bound home as
   "visible through ~`cut_022`, marginal at `cut_023`, absent `cut_025` onward" but I will **not**
   quote a precise `k/32`, because the instrument that would produce one failed its control (§1.2).

---

## 7. Verdict

> **"The cuts fire and two of the three now frame him" — ✅ CONFIRMED.**
> Both `CS_01_Gate` and `CS_02_Factory` put the antagonist in a composed, readable frame, verified by
> opening the PNGs, not by the arithmetic. The park goes from 127.57° off-axis to 2.93°; the factory
> from 103.08° to 6.48°. That is a real, large, correctly-diagnosed fix. The commit's account of
> the *cause* — hand-guessed angles with nothing to catch them being wrong — is right, and replacing
> angles with positions plus a derived aim is the right repair.

> **"The third is the AI, not the camera" — ❌ REFUTED.**
> `CS_03_Dawn`'s camera yaw is a frozen `90.0°` across all 32 frames while the antagonist walks to
> 35.14° off-axis. The park and factory receipts prove a tracking yaw was available and used. The
> subject leaves frame-right mid-shot (`cut_020` at the border, `cut_023` a sliver, `cut_025` and
> `cut_030` bare walls) while the receipt certifies `32/32 … COMPOSED`. The `32/32` is arithmetically
> true and visually false, and the difference is occlusion — which the certification explicitly
> cannot see.

> **Two defects the headline hides.** (a) `CS_03_Dawn`'s worst frame sits **2.36° from the frame
> edge**, and the drift is monotonic and outward, so the shot is arithmetically "inside" only by
> 6% of the half-width. (b) The final cine frame of **all three** cutscenes shows no subject, so
> every `N/N` is over-stated by one.

**The one-line version of the lesson:** the commit built a *field* check (is he inside the cone?)
and then reported it as a *screen* check (is he in the picture?). Those are different claims, the
project's own §4.1 says so, and `CS_03_Dawn` is the frame where the difference is worth 3 seconds of
cutscene.