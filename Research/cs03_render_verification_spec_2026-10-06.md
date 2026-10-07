# `CS_03_Dawn` render verification — the decisive capture procedure

**Lane W12-7 · 2026-10-06 · READ-ONLY analysis + this one new file.**
Nothing was edited, built, or launched. No editor boot, no UBT, no `.uasset` touched.
The only files created are this one and two throwaway Python scripts under
`C:\Users\Ignat\AppData\Local\Temp\opencode\`.

---

## 0. What this file is, and what it is not

It is a **procedure that has not been run.** I could not run it — the lane is read-only and
the editor was not mine. So there is not one screenshot in this document that came from a
capture I performed, and nothing below is a claim that any candidate vantage is good.

What it *does* do is settle three things that were previously undecided and that decide
whether the procedure is worth running:

1. §2 shows the two eye counts this whole question turns on — **17/28** and **5/28** — were
   measured on **two different antagonist routes**, so they are **not a controlled
   comparison** and the "regression" they are cited as is not yet established.
2. §4–§6 fix the lens, name the one instrument that is admissible, and say how to obtain the
   camera the sequence will actually use.
3. §5 ranks the candidate vantages and states, per candidate, **what it would have to clear.**
4. §7 pre-declares the acceptance criterion and the revert trigger **before** any capture, so
   the next lane cannot pick the bar after seeing the numbers.

---

## 1. The open item, restated with citations

| Claim | Source |
|---|---|
| `CS_03_Dawn` certifies **4965/4965**, worst off-axis **12.11°**, margin **+5.59°** — best of the three shots | `_staging/w11b_RECEIPT.md:104` |
| The certified lens is a **35.4°-wide frame** (17.7° half-angle) | `author_cutscenes.py:737` `SHOT_HALF_FOV_H = 17.7`; `:790` `SHOT_FOV_H_COMPONENT = SHOT_HALF_FOV_H * 2.0  # 35.4` |
| **No render has confirmed it.** "I am not certifying CS_03 on geometry." | `_staging/w11b_RECEIPT.md:131-140` |
| The shot's own file records that a previous vantage **certified 51/51 while the PNG showed a featureless wall** | `author_cutscenes.py:1667-1670` and again `:1694-1697`, naming `(700,-600,415)` and the PNG `after_w5/L_HomeDawn_CS_03_Dawn_cut_020.png` |
| "A frame that is in-frustum and behind a wall is not a shot." | `author_cutscenes.py:1670` |

⛔ **That last line is the whole reason this file exists.** Cone certification on this shot has
already lied once, in this file's own history, and the sentence that recorded the lie is still
in the source. A second geometry-only pass would be the same mistake wearing a better number.

---

## 2. ⛔ NEW: `17/28` and `5/28` are two different nights. The comparison is not controlled.

This is not in any prior receipt, and it changes the question. Both counts come from
`_staging` result JSONs that are still on disk, and both start the cut at the same place and
**end it 5.8 m apart.**

| | vantage | terminal `threat_loc` | file |
|---|---|---|---|
| BEFORE (the 17/28 night) | `(1300, 120, 415)` | **`(878.4, 1041.8, 348.2)`** | `_staging/w7_pie_BEFORE_w10_result.json` |
| AFTER (the 5/28 night) | `(1550, 60, 415)` | **`(320.6, 1195.2, 348.2)`** | `_staging/w7_pie/result_L_HomeDawn.json` |

Both nights: 32 samples with `view_target_is_cine = true`, and **both start at
`(624.0, 1197.0, 348.2)`** — the same opening hold. From there the BEFORE night carried him
**east and south** (x 624 → 878.4, y 1197 → 1041.8); the AFTER night carried him **west and
level** (x 624 → 320.6, y 1197 → 1195.2). `|Δ| = √(557.8² + 153.4²) = 578.5 cm`.

Two consequences, and both are load-bearing:

1. **The AI's route is not reproducible night to night.** `author_cutscenes.py:537-540` already
   says so in prose ("that night it walked x 371..878, y 1006..1214 … which is the far side of
   the court from where the authored path goes"), and `:550-555` states outright that no camera
   on this level both contains every observed route and keeps him legible. The 5.8 m divergence
   is that fact, measured.
2. **Therefore a vantage change and a route change are confounded in the very comparison the
   project is relying on.** A camera that framed the east route superbly can lose a west route
   with no defect in it, and vice versa. "The eye count fell from 17/28 to 5/28" is, on this
   evidence, **not established** — and `_staging/w11b_RECEIPT.md:131-132` independently refused
   to confirm or refute it for exactly this reason.

### ⛔ THE DESIGN CONSEQUENCE — evaluate every candidate on ONE night

The antagonist's positions are sampled **per frame** during the cut
(`w7_camcut_pie.py:440-445` reads `threat_loc` and `threat_dist_cm` every sample, and the two
receipts above carry 32 such samples each). So one PIE night can serve **every** candidate:

> At each cine sample, for each candidate vantage, **move the live `CineCameraActor` to the
> candidate transform, re-aim it, and screenshot** — then put it back.

That holds the route fixed across all candidates, which is the only way the counts mean
anything. It is also why §4 insists on obtaining the camera **from the live view target**: that
same live actor is the thing you move.

⚠ **Cost, stated so it is not a surprise:** this multiplies screenshots by the candidate count
(9 candidates × 32 states ≈ 288 frames). That is why §8 ranks the candidates — **do not
sweep all nine.** Sweep the top three plus the incumbent control, and only widen if none of
them clears the bar.

---

## 3. What is already on disk — read with my own eyes, not inherited

### 3.1 `Research/evidence/cutscene_w10_vantage/` — 21 PNGs, committed in `1a184d0`

`git ls-files` over the directory returned 0 rows before `1a184d0`; it now returns 21.
1526 × 862 (16:9), largest `x1300_y110.png` at 1 177 978 B. The set is exactly the 21 entries of
`_staging/build/w10_cs03_vantage.json` → `render_poses`.

**The closest existing render of the incumbent vantage is `x1300_y110.png`** — 10 cm off in y
from the shipped `(1300, 120, 415)`, which is the grid's own 50 cm pitch. But it is not the
incumbent, and the difference matters:

| | shipped incumbent | `x1300_y110.png` |
|---|---|---|
| position | `(1300, 120, 415)` | `(1300, 110, 415)` — 10 cm off |
| yaw | **136.00°** (`w7_pie_BEFORE_w10_result.json`, `cine_rot`) | **120.53°** (`w10_cs03_vantage.json` `render_poses[0].aim_bearing_deg`) |
| lens | — | not the cutscene's (see below) |
| subject in frame | 17/28 by eye | **no antagonist exists in the editor world** |

⛔ **So `x1300_y110.png` matches the incumbent's position and misses its aim by 15.5°.** It is
the third-best grid candidate re-aimed, carried as a control. It is **not** a render of the
incumbent vantage, and `author_cutscenes.py:636-638` calls it "the incumbent carried as a
control" — a pointer that points at a near-neighbour, not at the thing named.

### 3.2 ⛔ What those 21 PNGs actually show (opened this session with the `read` tool)

`x1300_y110.png`, `x1550_y60.png` — identical class of artefact:

- **A red on-screen warning**, in Russian, across the top:
  *"Объект постоянной камеры трасспортировки пушей еще не готов, применяется откат."*
  — the persistent camera-transport object is not ready, the fallback is applied.
  **The CineCameraComponent's projection was NOT what drew these frames.**
- Editor UI: yellow wireframe boxes, `X→`/`Y→`/`Z→` axis gizmos, a `BA3DA` actor label —
  despite `bShowUI = false` being requested.
- **No antagonist.** There is none in the editor world; these are vantage scout frames.
- Both show the **large dark rectangular void** in the deck — almost certainly the stairwell
  opening in `SM_Home_Floor`, which is the same actor the AABB in §5 is taken from.

⛔ **These 21 images cannot certify a vantage and never could.** They are level-scouting frames
at a fallback lens with no subject. `author_cutscenes.py:632-638` nevertheless headlines them
`🚨 LINE OF SIGHT IS ESTABLISHED BY RENDER` and cites `x1550_y-290.png` / `x1550_y-440.png` as
the reason further-back candidates were rejected. **The claim is true in kind and empty in
substance**: it establishes that the *level* is not a wall, which was never in doubt, and it
establishes nothing about the *subject*.

### 3.3 `Research/evidence/cutscene_w10_frames/sheet1.png` + `sheet2.png` — the most informative pair on disk

These **are** the post-change PIE frames (`cut_000`, `cut_005`…`cut_031`), 1278 × 1200, 27 tiles
(`cut_003` is in neither sheet). Opened this session. They show, unambiguously:

| frames | what is in the frame |
|---|---|
| `cut_000`, `005`, `006`, `007`, `008` | the hooded spindly figure, plainly readable, upper-left |
| `cut_009` … `cut_030` | a dark lumpy mass filling the lower-left two thirds, and above it **only a thin two-pronged antenna** — the figure's body is not readable |
| `cut_031` | a completely different view: clean roof deck, pergola, one lit window, **no figure** |

**My own count off these two sheets: the antagonist is clearly readable in 5 tiles. That is
exactly the `5/28` figure** (`2323b5c`: *"CS_03_Dawn rendered FIVE EMPTY FRAMES"*; the number
propagated as `5/28` through `_staging/w11_RECEIPT.md:160` and `w11b_RECEIPT.md:131`). ⛔ **So
the `5/28` is confirmed by eye — but see §2: it is not comparable to `17/28`.**

### 3.4 ⛔ The one artefact that documents the historical lie

`Research/evidence/cutscene_camcut_pie/committed_w5/FINDING_CS_03_Dawn_standoff600_in_frustum_but_wall.png`
(opened this session): a featureless brown-orange gradient, one lit window, a faint specular
streak on a floor. **No antagonist.** That is the frame `author_cutscenes.py:1694-1697` cites
as the proof that in-frustum ≠ on-screen. It is real and it is damning, and the screenshot in
this document is its own exhibit.

---

## 4. ⛔ The capture procedure

### 4.1 The lens is SETTLED. Do not re-derive it.

Everything in this subsection is taken as given from `_staging/w11b_RECEIPT.md:11-96`, which
derived it from engine source this session. Restating it only so the procedure cannot drift:

- `UCameraComponent::FieldOfView` is a **FULL horizontal angle**, not a half-angle.
  `CameraStackTypes.cpp:331` `HalfXFOV = DegreesToRadians(ViewInfo.FOV / 2.f)`;
  `:339` `MatrixHalfFOV = ViewInfo.FOV * PI / 360.0f` with the comment *"division by 360
  instead of 180 because we want the half-FOV"*; `CameraComponent.h:37` "The horizontal field
  of view (in degrees)"; `:43` `ClampMax = "360.0"`.
- **37.5 was never authored by this project.** It is UE's stock CineCamera default:
  `2·atan(23.76 / (2·35)) = 37.4974°`, from `CineCameraComponent.cpp:301` with
  `BaseEngine.ini:3609` `SensorWidth=23.76`, `:3621` `DefaultFilmbackPreset`, `:3637`
  `DefaultLensFocalLength=35`.
- ⛔ **On a `CineCameraComponent`, `field_of_view` is DERIVED.** `RecalcDerivedData()`
  (`CineCameraComponent.cpp:534`) overwrites it, and it runs from the ctor `:61`,
  `PostInitProperties` `:134` and **`PostLoad` `:146`** — so a *serialised* `field_of_view` is
  discarded on load. `CineCameraComponent.h:91`: *"Read-only. Control this value with
  CurrentFocalLength."* **The durable input is `current_focal_length`.**
- **Target: `current_focal_length = 37.225 mm` ⇔ `field_of_view = 35.4` ⇔ derived HFOV
  `35.4000` ⇔ 17.70° half-angle.** Round-trip tolerance `±0.05°`
  (`author_cutscenes.py:790`, `:2330-2336`).
- ⛔ **On a spawnable template every component route reports 0 with status `ok`** —
  `get_components_by_class(CineCameraComponent)`, `(CameraComponent)`, `(ActorComponent)`,
  `get_component_by_class` all report nothing/false. **Only
  `get_editor_property('camera_component')` reaches the component**
  (`w11b_RECEIPT.md:69-80`; `author_cutscenes.py:2245-2282` `_camera_component()` documents the
  same thing).

### 4.2 ⛔ How to obtain the camera the sequence will actually use

**Do not wait for a `CineCameraActor` to appear. Do not look in the editor world. Do not look in
a `.umap`.**

- ⛔ No `CineCameraActor` exists in any `.umap`. It is **spawnable** — created by the sequence at
  runtime. `_staging/w11_RECEIPT.md:133-138`: `get_all_actors_of_class(W, CineCameraActor)`
  returned empty for **90.1 s** and the run stopped with `FATAL no CineCameraActor after 90.1s`,
  and `CineCameraActor in EDITOR world = 0`. **0 captures were produced.** Waiting is the known
  failure, not the method.
- ✅ **Get it off the live view target.** `MovieSceneCameraCutGameHandler` already did the work:
  it called `PC->SetViewTarget(CameraActor, …)` (`w7_camcut_pie.py:600`). So:

```python
pc      = unreal.GameplayStatics.get_player_controller(world, 0)
target  = pc.get_view_target()
assert target.get_class().get_name() == "CineCameraActor"     # else DO NOT capture
cam     = target.get_cine_camera_component()                   # w7_camcut_pie.py:432
```

This is **a runtime-spawned instance, not the spawnable template** — which is why
`get_cine_camera_component()` works here while every registry route fails on the template. The
route is **already proven on this machine**: it returned `37.5` on 55 samples and 32 cine rows
in both receipts. Two receipts independently record the actor name: **`CS_03_Dawn_Cam_0`**.

⚠ **This is also §2's instrument.** Moving this actor between candidates is what holds the
route fixed. Do not re-author the `.uasset` per candidate — that is a 198 KB script re-run per
candidate and it dirties a shipped asset for a measurement.

### 4.3 ⛔ `CaptureViewport` is banned as a receipt

Two independent reasons, already measured and written down in
`_staging/w7_camcut_pie.ps1:6-38`:

1. `EditorAppToolset.cpp:1089` reads `GCurrentLevelEditingViewportClient` — the **level-editing**
   viewport, not the PIE one `MovieSceneCameraCutGameHandler` drives. `SLevelViewport.cpp:4991`
   swaps it only under InViewport.
2. `:1117-1121` `SetViewLocation` / `SetViewRotation` **overwrite the view pose** and `:1129-1135`
   put it back. Pinning my own camera replaces the evidence with my own framing.

Plus the empirical fact from §3.2: the `CaptureViewport` frames this project has on disk carry
the camera-transport **fallback** warning, so their lens was never the lens under test.

**The admissible instrument is `unreal.AutomationLibrary.take_high_res_screenshot(w, h, path)`**
(`w7_camcut_pie.py:455`), which routes through
`AutomationBlueprintFunctionLibrary.cpp:1266` `LevelViewport->GetActiveViewport()-
>TakeHighResScreenShot()` — i.e. it photographs **the view target the engine chose**, which is
the thing under test.

### 4.4 ⛔ Launch requirements — three, each of which has already cost a run

| # | Requirement | Why | Source |
|---|---|---|---|
| 1 | `playMode = 'PlayMode_InViewPort'` | On `editor_play_simulate` there is **no local player** — MEASURED, the view target was `SpectatorPawn` for all 75 samples and the pawn `None`, so `MovieSceneCameraCutGameHandler.cpp:406-409` had no controller to `SetViewTarget` on. Python cannot do it (`LevelEditorSubsystem` has no `editor_play_in_viewport` in 5.8). | `w7_camcut_pie.ps1:215-221` |
| 2 | Launch the window **NORMAL**. ⛔ **Never `-WindowStyle Minimized`.** | A minimised window has nothing to render: 75 `take_high_res_screenshot` fires produced **0 files**, returning a valid `AutomationEditorTask` every time and **no error**. "An instrument that returns success and writes nothing." | `w7_camcut_pie.ps1:181-192` |
| 3 | `py <path>`, **not** `-ExecutePythonScript` | `EditorPythonExecuter.cpp:71-78` calls `RequestExit()` → `LogExit: Exiting.` ~30 s in, with **zero** samples written. `py` is the same `PythonScriptPlugin` entry point without the quit logic. ⛔ And the value **must stay quoted** or `ParseExecCommands.cpp:28` splits on the space. | `w7_camcut_pie.ps1:150-178` |

Also: **window = cut length + cue-latency allowance.** Measured latency spread **13.6 s … 21.3 s**
across three levels, because the endpoint waits for `IsMenuOpen()` to go false
(`GNCutsceneEndpoint.cpp:442-445`). The script uses `cs_sec + 34.0`. Under-sizing it **already
lost 7.3 s of `CS_03_Dawn`** once.

### 4.5 ⛔ Print the lens, three numbers, and ASSERT it — on every cine sample

The existing probe records **one** number, `cine_fov` = `field_of_view` rounded to 1 dp
(`w7_camcut_pie.py:434`). That is not enough, and this is the specific gap: **a 37.4974 capture
and a 35.4 capture both look like "a fov number" in a JSON.** The procedure must record, per cine
sample:

```
cine_lens_focal_mm   = cam.get_editor_property('current_focal_length')
cine_lens_fov_prop   = cam.get_editor_property('field_of_view')
cine_lens_fov_derived= cam.get_horizontal_field_of_view()
```

and then, per sample:

```python
if target_class == "CineCameraActor":
    for nm, val in (('focal_mm', f), ('fov_prop', p), ('fov_derived', d)):
        assert abs(val - WANT[nm]) <= TOL[nm], (n, t, nm, val, WANT[nm])
```

- `focal_mm` → `37.225 ± 0.05`
- `fov_prop` and `fov_derived` → `35.4 ± 0.05`

⛔ **A mismatch must FAIL the run, not warn.** This is the exact shape
`author_cutscenes.py:2293-2295` was written to catch — *"a warning would let it reach disk
again."* A capture at 37.4974 that is merely flagged is a wrong receipt wearing a footnote, and
it is the failure that produced `5/28` in the first place: `_staging/w7_pie/result_L_HomeDawn.json`
records **`cine_fov: 37.5` on all 32 cine samples**, because that run was captured at **08:12**,
**2.5 hours before** the lens was authored (`w11b` receipt written 10:23).

> ⛔ **THE MOST IMPORTANT LINE IN THIS DOCUMENT.** The `5/28` regression was measured at
> **`cine_fov = 37.5`** — an **18.75° half-angle**, a **75°-wide frame**. The certification it
> was compared against certifies a **35.4°-wide** frame. **The regression number and the thing
> it was regressed from were never on the same lens.** Whether `5/28` is still the number at
> 35.4° is **unknown**, and §4.5 is how it gets known.

### 4.6 Resolution, and what it costs

`shot_w/shot_h = 1280×720` today (`w7_camcut_pie.ps1:136-137`). ⛔ **`CaptureViewport` at a
different resolution does not change the FOV, but `TakeHighResScreenShot` re-renders at the
requested size and a CineCamera's film-back can constrain aspect — which WOULD move the
horizontal FOV.** §4.5's assert is the guard, and it must be in place before a resolution
change is tried. Recommend **1920×1080** for the eye count (the pixel budget for judging a
2 m figure at 12–20 m is what limits the count, not the shot), and record the printed
`fov_derived` on the first sample of the new size as the proof it held.

### 4.7 ⛔ The per-frame eye count — by eye, with a pre-declared taxonomy

**Do not automate it.** `cutscene_fov_calibration_2026-10-05.md:63-99` records **three rejected
estimators** before the accepted one, and the accepted one is *"vertical-edge centroid,
threshold = 0.30 × frame max, widest contiguous run"* — validated against **hand labels taken
by opening frames individually with the `read` tool**. It is a *cross-check on* eye labels, not
a replacement. Using it as the receipt re-creates the failure being investigated.

- Open **every** unique state full-size with the `read` tool. `W8_RECEIPT.md:69-77` did exactly
  this and it earned a retraction of the lane's own first reading — *"the narrow crops missed
  him; the figure was there the whole time."* ⛔ **Build a wide contact sheet for navigation,
  but open the individual frames to decide.** `cut_008` is in `w8_cs03_presence3.json` with
  `"human": "present_edge_sliver"` and `cut_020` with `"present_occluded"`; the labels are the
  instrument.
- **Pre-declared label set** (the `W8_RECEIPT.md:81-85` taxonomy, so the count is comparable to
  17/28):

  | label | meaning | counted in |
  |---|---|---|
  | `clearly` | the hooded figure is unambiguously readable as a figure | `eyes_clearly` |
  | `clipped` | present but cut by frame edge / beam | `eyes_incl_clipped` |
  | `sliver` | an antenna or a limb only — **not** readable as a figure | `eyes_incl_slivers` |
  | `empty` | no part of him | — |

- Report **`eyes_clearly / N` and `eyes_incl_slivers / N`**, `N` = unique states. Both counts,
  every time. `W8_RECEIPT.md:87` — *"17/28 clearly, 20/28 counting slivers — not 32/32, and not
  28/28."*
- ⛔ **`in_frustum` is not a label.** `author_cutscenes.py:1670` — *"A frame that is in-frustum
  and behind a wall is not a shot."*

---

## 5. The candidate vantages, ranked, with the obstruction each hits

### 5.1 The obstruction — read straight from the census, not inherited

`StaticMeshActor_1`, the deck slab, from `_staging/w10_shell_bounds.json:4-14`:

```
x  -24.0 .. 1584.04      y  -664.01 .. 184.0      z  270.0 .. 420.01     (1608 x 848 x 150 cm)
```

⛔ **It is the ONLY actor in the 19-actor census with `MaxZ` above 420.** Verified:
`w10_shell_bounds.json` → `Where-Object { $_.MaxZ -gt 420 }` returns that one row and nothing
else. So nothing in this level exists above the slab, and any obstruction of a raised camera is
**the slab itself, seen from above** — the sight line must descend past z = 420.

⚠ **Its asset name is `UNVERIFIED`.** It is `PersistentLevel.StaticMeshActor_1`; "deck slab" is
W11's label, "`SM_Home_Floor`" is inferred from `author_cutscenes.py:611-614` calling it "the
floor slab". Neither is confirmed.

### 5.2 ⛔ NEW: at z ≥ 460 the obstruction is caused by **exactly one** subject position

I computed the slab-AABB crossing for every one of the 12 observed `subject_envelope` positions
(`author_cutscenes.py:522-560`) plus the 9 tail path points (`:506-514`) — **21 targets** — from
each candidate. 4000-step segment sampling.

| candidate | lens inside slab | targets blocked | nearest blocker, and which target |
|---|---|---|---|
| **A** `1300,120,415` (incumbent, 5 keys) | **YES** | **21 / 21** | degenerate — every segment starts inside the AABB |
| **A0** `1300,110,415` (aim_locked-grid incumbent) | **YES** | **21 / 21** | degenerate |
| **B** `1550,60,415` (**shipped** `aim_locked`) | **YES** | **21 / 21** | degenerate |
| **C** `1550,60,470` | no | **1 / 21** | **134 cm** → `(1283, 247)` |
| **D** `1550,120,470` | no | **1 / 21** | **121 cm** → `(1283, 247)` |
| **E** `1550,-290,470` | no | **3 / 21** | **246 cm** → `(1283, 247)`; 495 → `(1058, 812)`; 536 → `(700, 700)` |
| **F** `1300,110,470` | no | **1 / 21** | **57 cm** → `(1283, 247)` |
| **G** `1550,250,470` (north of the slab face) | no | **0 / 21** | — |

> **Every raised candidate's obstruction is the SAME single observed position: `(1283, 247)`** —
> the one southern outlier of the whole envelope, and the same point that sits **128 cm** from
> the incumbent camera (`author_cutscenes.py:605-607`). The other 20 targets are clear from
> `z ≥ 460`. The brief's framing — *"every z ≥ 460 candidate is then blocked by that same slab
> at 76–251 cm"* — is **correct, and 20/21 of its obstruction is one data point.**

Cross-check against W11's independently measured clearances: C 143 / D 131 / E 251 / F 76 cm
(`_staging/w11_RECEIPT.md:149-152`). Mine: 134 / 121 / 246 / 57. **All four agree to within
19 cm**, which is what two samplings of the same AABB should do. ⛔ But see §5.4 — an AABB is
not an occluder.

### 5.3 ⛔ NEW: the candidate search never once proposed a vantage outside the obstruction

The grid searched `interior_x −100..1560`, `interior_y −640..1260` — so the northern region
*was* searched. But across **80 candidate y-values** collected from `top_by_union`,
`render_poses`, `pareto_by_standoff`, `incumbent`, `best_interior` and `lock_vs_track`:

```
max y over EVERY retained candidate = 110
count with y > 184 (north of the slab's north face) = 0
```

⛔ **Not one candidate is north of the slab.** The cone optimum at the east wall happens to lie
in the southern half, and the search minimised cone alone — **the best cone and the clear
sight line were never traded against each other.** Vantage `G` in §5.2 is not a new idea; it is
the region the objective function never had a reason to visit. That is the structural gap, and
it is a *statement about the search*, not about the level.

### 5.4 ⛔ An AABB cannot express a hole — and this one has one

Two facts that sit together and neither cancels the other:

1. `author_cutscenes.py:611-616` says the slab occupies `z 270..420` over `y −664..184`, *"so
   z=415 sits inside it"*, and dismisses it: *"the renders show it does not occlude."*
2. **Those renders are the 21 PNGs of §3.2** — fallback lens, no subject, editor UI. And the
   eye-labelled PIE frames from the *incumbent* vantage show the figure in **17 of 28 states**
   from a camera that, by AABB, is inside solid geometry on all 21 targets.

The reconciliation is visible in `x1300_y110.png` and `x1550_y60.png`: **a large dark rectangular
void in the middle of the deck.** `AGENTS.md` §4's `L_HomeDawn` spine row records that *"the
flight is inside `SM_Home_Floor`, not a separate mesh"* — the same actor the AABB is taken from.
**The AABB is the hull of a mesh with a void in
it, and a hull cannot say so.**

> ⛔ **Therefore W11's candidate table is a CONTAINMENT + CLEARANCE test, not a visibility test.**
> "Not inside an AABB" and "N cm from an AABB" are not "the antagonist is visible". §5.2's table
> is a filter, and a cheap one worth keeping — but the next pass **must** use a real line trace
> against geometry per candidate per frame, or it will inherit exactly the defect this lane is
> called to close. This is also why `author_cutscenes.py:632-638`'s "LINE OF SIGHT IS ESTABLISHED
> BY RENDER" over-claims: the renders establish it for the *level*, at the wrong lens, with no
> subject.

### 5.5 The ranked candidate list — **ranked by what is already known, not by the cone**

Rank is by *decisiveness*, i.e. how much a render at that vantage would settle. Cone numbers are
quoted for context and are **not** the ranking key (§8).

| Rank | Candidate | Cone `union_worst` (locked aim) | Obstruction (measured) | What it would have to clear |
|---|---|---|---|---|
| **1** | **`G` `1550,250,470`** — north of the slab face | **not measured — untested** | **0/21 blocked** — the only fully clear one | ⛔ Everything. It is the only candidate with no slab obstruction, and it has **no cone number at all** (§9). Its aim must be derived, not copied. It must not be inside `StaticMeshActor_17` (`y −656..159`, `z 6..248`) — it is not, at z = 470 and y = 250, but that needs a real trace. |
| **2** | **`C` `1550,60,470`** | **12.09°** (best of all; `_staging/w10_cs03_vantage.json` `best_interior`) | 1/21, **134 cm** | Only the single point `(1283, 247)`. Cheapest possible test of "does raising z recover the frame?" — same x/y as shipped, so **the comparison against the current 5/28 is a one-variable change.** |
| **3** | **`E` `1550,-290,470`** | 12.42° · path 4.13° (best path) · dmin 6.00 m | 3/21, **246 cm** — worst of the raised set | Also has `x1550_y-290.png` on disk, so a render exists at z=415 — but ⛔ **that frame was rejected in writing** as *"near floor geometry filling the lower half of frame"* (`author_cutscenes.py:627-630`). At z=470 the framing changes entirely, so **the rejection does not transfer and must not be inherited.** |
| **4** | **`B` `1550,60,415`** — **currently shipped** (`aim_locked`, 4 keys `author_cutscenes.py:646-656`) | 12.09° · dmin 3.26 m | **lens inside the slab AABB**, 21/21 | ⛔ Must clear the slab's void geometry AND beat 5/28 at the authored lens. **This is the incumbent of the comparison and it must be re-measured, not assumed** — its own 5/28 was taken at `cine_fov 37.5`. |
| **5** | **`A0` `1300,110,415`** — the `aim_locked`-grid incumbent, `x1300_y110.png` | locked 4.96°/23.43° · tracked 9.92°/41.99° · **dmin 1.38 m** | **lens inside the slab AABB** | ⛔ The 1.38 m standoff. `author_cutscenes.py:604-609`: *"A lens standing where the subject walks cannot be framed by aiming better."* **This vantage is inside his route volume; no aim can save it.** |
| **6** | **`D` `1550,120,470`** | 18.94° (`w11_RECEIPT.md:150`) | 1/21, **121 cm** | Dominated by `C` — 2.9° worse cone, 13 cm better clearance. Keep only as the `C` replication control. |
| **7** | **`A` `1300,120,415`** — the **true** incumbent (5 keys) | **26.97°** worst of all (`w11_RECEIPT.md:147`) | **lens inside the slab AABB** · dmin 1.38–1.48 m | ⛔ **It is the revert target.** Its value is *historical*: 17/28 on the 05-10 night. Rendering it is how the bar in §7 gets a same-night number instead of an inherited one. |
| **8** | **`F` `1300,110,470`** | 27.06° | 1/21, **57 cm** — worst clearance | ⛔ Worst on both axes. Included **only** as the negative control — if it renders *well*, the obstruction model in §5.4 is wrong and everything above must be re-derived. |
| — | **Negative control: any candidate at `y < −664` or `x > 1584`** | n/a | outside the building | ⛔ `author_cutscenes.py:1672-1685` records that the *previous* lane's "no camera contains the envelope" conclusion came from candidates whose **search region was never clamped to the building**. Do not re-enter that error. |

**⛔ Not on this list, and why.** Every one of the 21 `render_poses` poses other than the ranked
ones (`x1500_y*`, `x1550_y-490/-540/-590/-640`, `x1450_y-590/-640`) has a PNG on disk at
`z = 415` — i.e. **inside the slab**, at a lens that was never the cutscene's, with no subject.
Those frames can rank the *level*, not a *shot*. Re-capturing them is the thing §8's cost
warning forbids.

---

## 6. ⛔ What the procedure must produce, per candidate

| # | Artefact | Where | Gate |
|---|---|---|---|
| 1 | **PNG at the authored lens** via `take_high_res_screenshot` | `Research/evidence/cs03_w12_<label>/` | `fov_derived == 35.4 ± 0.05` **asserted**, §4.5 |
| 2 | **`cine_lens_focal_mm` / `_fov_prop` / `_fov_derived` printed per cine sample** | the result JSON | all three present on **100 %** of cine samples; a missing one fails the run |
| 3 | **Per-frame eye count** with the §4.7 taxonomy | `Research/cs03_eye_counts_<date>.md` + the JSON's per-frame label array | every unique state labelled; `eyes_clearly / eyes_incl_slivers / N` stated |
| 4 | **`threat_loc` per sample** | the result JSON | ⛔ **required**, so the route is on the record and §2 cannot recur |
| 5 | The map asserted **three ways** | the result JSON | `get_current_level()` + the `LogPlayLevel … UEDPIE_0_<Name>` copy line + a literal `World->GetMapName()`. `AGENTS.md` §3 trap 7: `EditorStartupMap` is the park and every script boots there. Load **once** — swapping worlds inside a slate post-tick callback produced `World Memory Leaks` (`EditorServer.cpp:1951`) and killed the run meant to verify the fix. |
| 6 | `bp_threat` hashed at start and end | the receipt | `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, 77 735 B, identical. Never open it for write. |

⛔ **Commit every PNG.** `.gitignore:143` is the blanket `*.png` (overridden only by
`!Content/**/*.png` at `:149`, `!/antag.png` at `:169`, `!Art/**/*.png` at `:170`).
`1a184d0` added its 21 files by naming each path explicitly with `git add -f`.
**A verdict about a frame that nobody can open is not a verdict** — that is precisely the defect
`1a184d0` existed to close.

⚠ **And a pointer inside that very commit message is wrong.** `1a184d0` says it forced the files
past *"the blanket `*.png` at `.gitignore:114`"*. ⛔ **`.gitignore:114` is
`_staging/**/commit*.txt`.** The blanket is at **`:143`**. Same species as the failure the commit
was fixing, three lines into the commit that fixed it — recorded because the next lane reading
`1a184d0` for the `add -f` recipe will inherit the wrong line.

---

## 7. ⛔ THE ACCEPTANCE CRITERION — pre-declared, before any capture

### 7.1 The four-cell matrix — the aim and the vantage are separable

`author_cutscenes.py:578` splits the defect into *"two separable parts"*. They must be tested as
a matrix, not as a pair, because a straight revert throws away the aim fix (cone 29.52° → 15.63°,
real geometry) along with the vantage.

| | **A0 aim** = path-tracked (`_look_at` per frame) | **A1 aim** = `aim_locked (900, 700, 348.2)` |
|---|---|---|
| **V0** = `(1300, 120, 415)` | the **pre-change incumbent** — the 17/28 night | untested combination |
| **V1** = `(1550, 60, 415)` | untested combination | **currently shipped** — the 5/28 night |

### 7.2 The bar

Let `N` = unique states captured on the one shared night. Let `eyes_clearly` and
`eyes_incl_slivers` be as defined in §4.7. **All at `fov_derived = 35.4 ± 0.05`.**

| Outcome | Condition | Action |
|---|---|---|
| ✅ **KEEP** | `eyes_clearly ≥ 17` **AND** `eyes_incl_slivers ≥ 20` | the candidate is a real improvement over **both** prior numbers; ship it and record the PNGs |
| ⚠ **NOT AN IMPROVEMENT** | `14 ≤ eyes_clearly ≤ 16` | ⛔ **Do not ship on the eye metric.** A change that does not beat 17 is not a fix; if it is kept it must be argued on something *other* than framing, in writing |
| ❌ **REGRESSION** | `eyes_clearly ≤ 13` | ⛔ **REVERT.** Unrecoverable against the incumbent |
| 🚫 **NOT DECIDED** | the lens assert fired, or the run did not reach the cut | **no verdict at all.** ⛔ Do not report a count from a failed run — that is the `5/28` mistake one level up |

⛔ **THE REVERT TRIGGER, stated as the brief requires.** If, after sweeping ranks 1–4 (§5.5) plus
the `V0`/`A0` control, **no candidate reaches 17 clearly / 20 including slivers, then the correct
outcome is REVERT** — restore the five keys at `(1300, 120, 415)` and drop `aim_locked` — and
record the revert as the *verified* state, in a commit message that says so.

> **An honest revert is better than another unreported regression.** `2323b5c` shipped a
> regression and named it in the commit body; that was the right call and it is why this
> question is answerable at all. The failure mode to avoid is not reverting — it is reverting
> *quietly*, or reverting only the vantage and leaving `aim_locked` in place so that the next
> reader finds a third unmeasured combination.
>
> ⚠ **And a revert must be re-run, not hand-edited.** Editing `author_cutscenes.py` without
> re-running it leaves the script and `Content/GrandpaNight/Cutscenes/CS_03_Dawn.uasset`
> disagreeing — *strictly worse* than leaving both as the predecessor left them
> (`_staging/w11_RECEIPT.md:184-186`). **File and asset must move together or not at all.**

### 7.3 ⛔ Two ways the bar can be gamed, named in advance

- **Widening the lens.** `w11b_RECEIPT.md:117-125`: narrowing 37.5 → 35.4 added exactly **1.05°**
  to `CS_02_Factory`'s miss, and *"Widening the lens back to hide it would be fixing the
  symptom."* ⛔ **Any capture whose printed `fov_derived` ≠ 35.4 ± 0.05 is void, whatever it
  shows.** The lens is fixed by the certification, not by the picture.
- **Moving the bar.** ⛔ `AGENTS.md` §3 trap 8: four tests in this project asserted the opposite
  of their own stated design. ⛔ **This criterion is written before the capture on purpose.** If
  it is edited afterwards, the edit is part of the receipt and must be committed with it, with
  the old number quoted.

---

## 8. Cost control — do not sweep all nine

§2's one-night sweep is 9 candidates × 32 states ≈ **288 screenshots**, and each is a full
`TakeHighResScreenShot`. ⛔ **Sweep ranks 1, 2 and 4 only — `G`, `C`, `B` — plus rank 7 `A` as the
same-night control.** That is 4 × 32 ≈ 128 frames, and it answers the question:

- does **raising z** recover the frame? → `C` vs `B`, one variable changed
- is there a vantage with **no slab obstruction**? → `G`
- what does the bar actually read **on one night, at the authored lens**? → `A`

Only widen to `D`, `E`, `F` if none of those four clears 17. `F` is the negative control and is
worth its 32 frames on its own — a **good** render from `F` would falsify §5.4's obstruction
model, which is worth more than a fifth candidate.

---

## 9. ⛔ `UNVERIFIED` — every item this file could not check

Marked, not guessed. Per `AGENTS.md` §2.6: *"Any claim not backed by a file, a command, or a boot
log is marked `UNVERIFIED`."*

| # | Item | Why |
|---|---|---|
| 1 | **`G` `1550,250,470`'s cone number and aim.** | **Never computed.** §5.5 rank 1 has *no* cone figure and its aim has not been derived. My own grid attempt over the 21 transcribed positions gave a union-worst I **cannot publish**: `w10_cs03_vantage.json` declares `n_observed: 25` and the file's `subject_envelope` carries 12, so **4 positions are unaccounted for** and my numbers are not comparable to the receipts'. ⛔ *An unreproducible number is exactly what this lane exists to prevent — so it is withheld, not published.* |
| 2 | **Whether the slab's void actually admits the sight line.** | §5.4 argues it from the deck void in the PNGs plus `author_cutscenes.py`'s `L_HomeDawn` record. ⛔ **No line trace was run.** Only a real trace settles it. |
| 3 | **The slab's asset name.** | `PersistentLevel.StaticMeshActor_1`. "deck slab" is W11's label; "`SM_Home_Floor`" is inferred from `author_cutscenes.py:611-614`. Neither confirmed. |
| 4 | **What the 21 committed PNGs' lens actually was.** | §3.2 shows the camera-transport **fallback** warning in `x1300_y110.png`, so it was not the cutscene lens. The **numeric** value is `UNVERIFIED` — I did not read a printed FOV out of a PNG. The 21 PNGs carry no lens receipt. |
| 5 | **The exact editor-viewport FOV of `CaptureViewport`.** | The failure is proven (wrong client, pose overwritten, fallback warning) without needing the number. |
| 6 | **That `5/28` becomes something else at `fov_derived = 35.4`.** | ⛔ **The central unknown.** Its 32 cine samples all read `cine_fov: 37.5` — an 18.75° half-angle. §4.5 is the only way to find out. |
| 7 | **Whether `17/28` was at 37.5 too.** | `w7_pie_BEFORE_w10_result.json` `cine_fov: 37.5` on the samples I read. ⛔ I read the first 12 rows; **all 32 not enumerated.** |
| 8 | **Whether `5/28` is reproducible at all.** | §2 shows the route diverged 578 cm. On the same night it may be 5, or 17, or anything. |
| 9 | **The counts I read off `sheet1.png`/`sheet2.png` (§3.3).** | **My own eyes, from contact-sheet crops, on this session, for 27 of 28 states** (`cut_003` is in neither sheet). ⛔ **Not** a substitute for opening each frame — `W8_RECEIPT.md:70-74` retracted a lane's own count for exactly that reason. It agrees with `5/28`; it does not establish it. |
| 10 | **Whether the two `aim_locked` numbers `(1300,110)` and `(1300,120)` are the same vantage.** | The grid and the receipts use **`(1300, 110)`**; the shipped asset and the PIE camera read **`(1300, 120, 415)`**. 10 cm apart. I have kept them as separate rows (`A` vs `A0`) rather than assume a typo. ⛔ Which is the "incumbent" for a revert is **not settled here** — read it off `CS_03_Dawn.uasset` before reverting. |
| 11 | **The exact W7 run that produced the 5 committed w10 frames.** | §3.3 dates them 06-10 08:18 from `w10_after_frames.json` and `w7_pie/result_L_HomeDawn.json`. ⛔ `w10_after_frames.json` records only frame numbers and timestamps, **not eye labels** — so there is **no on-disk per-frame eye table for the post-change vantage at all**, only the contact sheets and `2323b5c`'s prose. **This is why §2's finding is not already recorded: nobody had a table to compare.** |
| 12 | **Engine source line numbers.** | The FOV facts are quoted from `w11b_RECEIPT.md:11-96`. ⛔ **The engine source tree is not on this machine**, so I could not re-read `CameraStackTypes.cpp:337-339` or `CineCameraComponent.cpp:534` myself. Cited as **received**, per the brief's instruction not to re-litigate. |
| 13 | **Whether `CS_03_Dawn` will play in the window at all.** | W11 waited 90.1 s and got `FATAL no CineCameraActor` (`w11_RECEIPT.md:133-138`). §4.2 is the fix — get the camera from the view target rather than waiting for it — but ⛔ **it is untested.** |
| 14 | **Frame budget / wall-clock for 128 screenshots.** | §8's count is arithmetic, not a measurement. |

---

## 10. ⛔ Do not do

1. **Do not use `CaptureViewport` as a receipt.** §4.3. Its 21 output PNGs are on disk carrying a
   fallback-lens warning and no subject, and they were still cited as line-of-sight proof.
2. **Do not wait for a `CineCameraActor`.** §4.2. 90.1 s, then `FATAL`. It is spawnable.
3. **Do not re-derive the lens.** §4.1. It is settled. Re-deriving it is how the project spent
   two waves.
4. **Do not change candidates between nights.** §2. That is the confounded comparison.
5. **Do not edit the criterion after the capture.** §7.3.
6. **Do not widen the lens to hide a miss.** §7.3.
7. **Do not revert by hand-editing the script.** §7.2 — re-run it, or leave both alone.
8. **Do not edit `author_cutscenes.py` from a lane that has not captured.** It is
   `_staging/build/`, i.e. outside this lane's ownership; this file is a spec and changes nothing.
9. **Do not touch `BP_Threat.uasset`.** Hash-gate it (§6 row 6).
10. **Do not report a count from a run whose lens assert fired.** §7.2 row 4.

---

## 11. One-paragraph summary for the next lane

`CS_03_Dawn` has the best geometry of the three shots and no render. Its own source records that
this certification lied before — 51/51 in frustum, a featureless wall on screen. The two eye
counts this question rests on, **17/28** and **5/28**, are **not comparable**: they come from two
nights whose antagonist routes end **5.8 m apart**, so the regression is not yet established.
The lens is settled at **`current_focal_length = 37.225` mm ⇒ `field_of_view = 35.4` ⇒ 17.7°
half-angle**, it must be read off the **live view target** (a spawnable reports 0 components on
every registry route and no `.umap` contains one), it must be **printed three ways and asserted
per sample**, and the only admissible capture is **`take_high_res_screenshot`** — `CaptureViewport`
photographs the level-editing viewport at a fallback lens, which is how the last lane reached its
conclusion. Sweep **`G (1550,250,470)`**, **`C (1550,60,470)`**, **`B (1550,60,415)`** and the
**`A (1300,120,415)`** control on **one** night, count eyes **by eye** with the
clearly/clipped/sliver/empty taxonomy, and **pre-declared**: keep at **≥ 17 clearly and ≥ 20
including slivers**; if nothing reaches that, **REVERT** and say so in the commit. The closest
existing render of the incumbent is **`Research/evidence/cutscene_w10_vantage/x1300_y110.png`** —
but it is 10 cm off in position, **15.5° off in aim**, at a fallback lens, with no antagonist;
the most informative pair on disk is actually
**`Research/evidence/cutscene_w10_frames/sheet1.png` + `sheet2.png`**, the post-change PIE frames,
which show the figure plainly in five tiles and as a bare antenna for twenty-two. The single
cheapest thing anyone can do next is re-count the incumbent **on the same night, at 35.4°** —
because until that number exists, `5/28` and `17/28` are two claims about two different walks.
