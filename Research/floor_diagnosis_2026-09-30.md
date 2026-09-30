# Factory floor: which surface, and why 16 lights did nothing — 2026-09-30

**Lane:** floor diagnosis. **Files owned:** `_staging/build/floor_visibility_ablation.py`,
`_staging/build/floor_lit_unlit_pair_2026_09_30.py`, this report. Nothing else.
**Phase A only — I did not open the editor, did not run UBT, and did not save anything.**
Every engine-gated claim below is marked `NEEDS-PHASE-B` or `UNVERIFIED`.

---

## 0. Headline

1. **The visibility ablation is not "the experiment nobody has run." It was
   written, it ran, and it produced nothing — for two independent reasons, both
   recorded in its own log.** `fm_who_2026_09_30.py` contains the ablation at
   `:471-484`; it died on its first capture at `:40-53` of its log and left no
   PNGs. So the *idea* is not new. What is new is that it never worked, and
   now it will.

2. **H2 is refuted for the 16-light test, and it was never the explanation for
   the flat floor.** The 16-light captures were **lit**
   (`fm_light_2026_09_30.py:72-75` defines only `GIZMO`; there is no
   `ShowFlag.Lighting 0` anywhere in that file). And the floor is flat in a
   **lit** capture too — `rg2`, floor HF **0.114**
   (`Research/render_gate_fix_2026-09-30.md:279`) against 0.106 / 0.111 / 0.111
   unlit (`:276-278`). Lighting does not cause the flatness and cannot cure it.

3. **The real reason the 16-light experiment "failed" is that it could not have
   succeeded.** Its own per-frame numbers show the instrument's noise is **5×
   the effect** it was looking for. This is a new hypothesis, **H3**, and it is
   the one I believe.

4. **H2's *consequence* is correct and is the most valuable thing in the brief:**
   the floor's flatness and the lighting no-op are two unrelated questions that
   have been conflated. Confirmed and sharpened below.

---

## 1. The two existing "no-op" experiments, re-read

### 1.1 `fm_who_2026_09_30.py` — the ablation that never ran

Its log, `Saved/shots/fm_who_log.txt`, ends like this:

```
25:    px(1030,630) floor-rect centre  NO HIT
26:    px( 900,700) floor-rect left    NO HIT
...
32:    px( 410,135) WALL rect centre   NO HIT
33:    px( 200,200) wall left          NO HIT
...
40: UNCAUGHT error: Error -5 while decompressing data: incomplete or truncated stream
50:   File ".../fm_who_2026_09_30.py", line 116, in png_metrics
51:     dec = zlib.decompress(idat)
53: zlib.error: Error -5 while decompressing data: incomplete or truncated stream
```

**Cause 1 — a one-character typo, in a function that can never succeed.**
`fm_who_2026_09_30.py:108` reads `elif typ == b"IIDAT":`. The PNG chunk type is
`IDAT`. So `idat` stays `b""` for every image, and `zlib.decompress(b"")`
raises exactly the error in the log. `png_metrics` raises on **every** PNG that
has ever existed. The script died on its first capture, so `Test B` at `:471`
never executed. I checked: **no `fw1_*.png` / `fw2_*.png` on disk.**

The shared probe gets this right — `render_gate_texture_probe.py:80` is
`elif typ == b"IDAT":` — which is why the offline instrument works and the
in-engine copy did not. This is precisely the trap in `WAVE_BRIEF` §3: a
correct tool and a broken copy of it, differing by one character, and the
broken one is the one whose numbers get quoted.

**Cause 2 — the raycast never worked either, and it is indistinguishable from
an empty world as written.** All nine traces returned `NO HIT`, *including the
wall, which is plainly visible in that frame*. A world that is empty in nine
places including something you can see is not an empty world; it is a broken
ray. `fm_who:336-359` reconstructs a pinhole projection by hand, hardcoding a
45° FOV and a 1526×862 aspect, while `CaptureViewport` promises neither. And
`fm_who:399` wraps the component read in a bare `except: pass`, so a second
independent failure there would have printed **nothing at all** — the exact
"swallowed exception" shape the brief bans.

> **The transferable lesson, which is why I rebuilt rather than re-ran it:**
> a raycast returning zero hits is indistinguishable from an empty level
> *unless the instrument is proven first*. My script therefore makes the
> ablation primary — it needs no projection at all — and treats the raycast as
> corroboration that must prove itself before it is believed.

---

## 2. H3 (new): the 16-light experiment was under-powered, and its own log says so

This is not in the brief. It is what the numbers in
`Saved/shots/fm_light_log.txt` actually say.

| capture | floor-band, frame 1 → 5 | range | last-3 spread, per the script |
|---|---|---|---|
| `fl1_LIT_baseline` (untouched) | 139.00 142.60 143.92 140.96 **140.52** | **4.92** | 1.411 % → `STILL MOVING` (`:20`) |
| `fl3_LIT_after_work_lights` (16 lights) | 142.08 144.23 139.04 140.83 **139.54** | **5.19** | 0.988 % → `FLAT/SETTLED` (`:66`) |
| `fl2_LIT_baseline_close` | 138.88 143.38 136.17 137.48 142.08 | 7.21 | 3.091 % → `STILL MOVING` (`:29`) |
| `fl4_LIT_after_close` | 142.17 139.10 140.48 137.23 139.40 | 5.07 | 1.231 % → `STILL MOVING` (`:75`) |

The verdict printed was `floor band -0.98 levels (-0.7%)` (`:87`).

- The **within-capture range of the same quantity, on an unchanged scene, is
  4.92 and 5.19 levels.** The effect being looked for was **0.98 levels.**
  **The noise is 5× the signal.**
- **Three of the four captures are stamped `STILL MOVING` by the script itself.**
  Five frames did not settle at this pose. Auto-exposure is temporal
  (`WAVE_BRIEF` §4), and at pitch −14 / eye 165 it is still ramping.
- The comparison used **frame 5 of each run** — a single frame chosen out of a
  run the script had already flagged as unsettled. That is the weakest possible
  estimator, and the entire verdict rests on it.

**So the correct reading of the 16-light experiment is: it measured nothing** —
not "the lights did not work." Those are different claims and they point in
opposite directions: the first says *the experiment was void*, the second says
*the lighting pipeline is broken*. Nobody has earned the second claim.

Corroborating detail: the run used `rebuildlighting` + a 100 s wait
(`fm_light_log.txt:58`) and reported the frame as settled, yet per-frame means
still moved ±2.5 levels. Whatever `rebuildlighting` did, the *rendered* image
was still changing.

---

## 3. H1 and H2, sharpened

### H2 — "the captures were unlit, so they could not move"

**Refuted, twice, on evidence.**

- **For the 16-light test:** false. `fm_light_2026_09_30.py:72-75` defines
  `GIZMO` and nothing else; there is no `UNLIT` list and no
  `ShowFlag.Lighting 0` in the file. The run was lit. (The brief's claim that
  "every capture used `ShowFlag.Lighting 0`" is true of the *render-gate*
  captures `rg4`–`rg6` and **false of the lighting captures** — two different
  experiments have been merged here.)
- **For the flatness:** irrelevant, and this is the load-bearing point. The
  floor reads HF 0.114 **lit** (`render_gate_fix:279`) and 0.106–0.111
  **unlit** (`:276-278`). An unlit read cannot explain a flatness that a lit
  read reproduces at the same value. **The floor is flat in both lighting
  modes, so no lighting configuration can give it texture.**

**What survives from H2 is its consequence, and it is the most valuable
sentence in the brief:** *the floor's flatness and the lighting no-op are two
unrelated questions that have been conflated, and the HF numbers say nothing
about lights.* I confirm this and add the sharpest form of it: **HF is a first
difference, so it is blind to lighting by construction.** Every HF number ever
recorded in this project is a statement about albedo texture and *nothing else*.
Any future claim of the form "HF did not change, therefore the lights did
nothing" is invalid on its face. That is a rule, and it should go in
`AGENTS.md` next to the other measurement traps.

### H1 — "static lighting was never generated"

**Untested. Not refuted, not confirmed.** `bStaticLightingBuiltGUID` present,
`LevelBuildDataId` absent, zero lightmap artefacts in `Content/` are all
consistent with H1 — and all three are *absence* observations, which are the
weakest kind. H1 predicts that adding lights cannot help. H3 predicts that
adding lights was never properly measured. **Both are live.** They are not
mutually exclusive, and they are not distinguished by any capture — which is
why the discriminator has to be a property read, not an image.

---

## 4. The discriminator

**Read the level's build-data and lightmap references live, and enumerate the
property names rather than guessing them.**

`editor_toolset.toolsets.object.ObjectTools.list_properties` exists — measured
this session from `_staging/build/render_gate_toolset_scan.txt` (967,580 bytes,
80 lines; the tool definitions are on line 26 for `ObjectTools`, line 42 for
`ScreenCoordsToWorld`). Its schema takes one argument, `instance`, an object
`refPath`; `get_properties` takes `instance` plus a `properties` array.
`editor_toolset.toolsets.scene.SceneTools.get_current_level` returns a level
path string. `Stage D` chains those.

**On property names — I will not invent any.** I cannot justify
`level_build_data_id`, `lightmap_data` or any other spelling from this machine:
the engine source tree is not here, and I cannot call `list_properties` without
the editor. So the script **enumerates and prints the full property list**, then
*searches* the names this project has already hypothesised
(`STATIC_LIGHTING_HINTS`) and reports each as present/absent. **A miss is a
result.** If `list_properties` fails on every object path, Stage D fails with
"H1 is UNTESTED, not refuted" — explicitly, because "I could not read the field"
must never be recorded as "the field is empty".

**Why a lit capture alone cannot separate H1 from H3:** both predict a dark
floor. H1 says no light reaches it; H3 says light reaches it and the
instrument was too noisy to see. Only the property read separates them.

---

## 5. The experiment nobody has run: the ablation, done properly

`floor_visibility_ablation.py`, four stages. **Stage B is primary** because it
uses no projection, so it cannot be broken by a wrong FOV or by
`CaptureViewport` and `ScreenCoordsToWorld` disagreeing about pixel space —
which is a real, unresolved risk I cannot test in Phase A.

| Stage | What it does | Why it is trustworthy |
|---|---|---|
| **A — census** | every `StaticMeshActor`, mesh, `get_material(i)`, world bounds, ranked by footprint | Does **not** assume `SM_FactoryFloor_v2` is the culprit. It is a candidate like the rest. |
| **B — ablation** | capture → hide a candidate's primitive components → capture → HF on the floor rect → restore, for each candidate | Needs no camera maths. If **no** candidate moves the signature, that is printed as a **positive finding** (a surface the census never saw), not as a failure. |
| **C — rays** | `ScreenCoordsToWorld` + independent `line_trace`, per pixel: actor, class, **`HitResult` component**, mesh, `get_num_materials()`, every `get_material(i)`, and **`element_index`** — the slot the ray actually landed on | **Proves the instrument first**: ≥50 % of deprojected points must be reachable by a line trace or it prints `INSTRUMENT UNPROVEN` and the verdict rests on Stage B. Sweeps `TraceTypeQuery` 1–3 so the channel assumption is measured, not assumed. |
| **D — lighting** | `list_properties` on the level, **full list printed**, then filtered; hypothesised names searched for | No invented property names. Reads `WorldSettings` flags independently. |

`element_index` and the other `HitResult` fields are public `FHitResult`
UPROPERTYs; the script **records which ones resolved** rather than assuming, so
Phase B yields a measurement of its own instrumentation.

**It fixes the four defects that killed `fm_who`:** no private PNG decoder (the
shared probe's `decode_png` is the only decoder in the project, so the `IIDAT`
typo cannot recur); every exception becomes a recorded `LOST` with its type and
message and a non-zero contribution to the fail count, never a silent `None`;
visibility is restored in a `finally`; nothing is ever saved.

---

## 6. The lit/unlit pair, built to be capable of moving

`floor_lit_unlit_pair_2026_09_30.py`. Five arms at one pose:
**UNLIT → LIT → LIT → UNLIT** (ABBA) **+ LIT-with-flood**.

| Design choice | Defect it removes |
|---|---|
| **Interleaved ABBA.** Two independent estimates of the same difference: `A1→B2` and `B1→A2`. If they disagree by >0.5 the run **fails** as drift-contaminated. | A single before/after pair cannot separate a real effect from a monotone drift across the run. |
| **Median of the last 3**, plus the full 5-frame curve and the last-3 spread printed. | Frame 5 of an unsettled run. |
| **HF, not mean, is the headline.** | Mean noise. On unlit reads the published spread was 0.005 %; on `fl1`–`fl4` it was 1.4–3.1 % — a 300× difference in what the metric can resolve. |
| **Control gate: `WALL` HF ≥ 1.0 in every lit frame**, else the run fails. | A lit frame that cannot show texture reporting a flat floor as inconclusive. |
| **A MOVABLE 20 000 cd flood light** 600 cm above the floor rect, intensity/mobility/colour **read back**, destroyed in a `finally`. | Tests H1 *directly*: a movable light bypasses the lightmap entirely, so if the floor does not move under it, the cause is not light intensity or static/mobility. 20 000 cd because the earlier sweep
blacked the frame at 300/1200/4000/9000 (`render_gate_fix:175-177`). |

It also runs the floor/wall/**ceiling**/**machine** quartet, and the script
states in its own output that **the floor is expected to be flat in both arms**
— so nobody can read a flat floor in the lit arm as a lighting result.

---

## 7. What I measured offline, this session

`--preflight`, `--region-scan` and `--measure` all run without the engine, and
all three were run.

**Instrument validation — the table re-derives the published numbers exactly:**

```
MEASURE rg5_unlit_floor_wall.png   (1526x862, 4 ch)
   FLOOR   subject    (760, 460, 1300, 800)  mean=197.32  sd= 5.68  HF=0.106  -> FLAT FILL
   WALL    CONTROL    (200,  70,  620, 200)  mean=178.13  sd=12.48  HF=2.047  -> very weak
   CEILING            (1150,   0, 1330,  90)  mean=158.99  sd=27.16  HF=2.301  -> very weak
   MACHINE            ( 540, 250,  720, 330)  mean= 70.54  sd=49.98  HF=1.052  -> very weak
```

FLOOR `197.32 / 5.68 / 0.106` and WALL `2.047` match the published values
(`render_gate_fix:276`, `:324`) to every printed digit. The instrument is sound.

**`--region-scan` on the same capture, 90 px cells — two things it bought that
the published rects did not say:**

```
 y=  0 | 0.73 0.66 0.94 0.99 1.03 1.38 1.18 1.96 3.84 1.81 1.82 2.19 2.36 2.30 2.32 2.33
 y= 90 | 2.20 2.23 2.25 2.17 1.95 1.89 1.84 2.96 1.98 2.12 2.15 2.25 2.32 2.30 2.31 2.28
 y=180 | 2.26 2.16 2.01 2.06 1.94 2.47 1.15 2.31 1.96 1.90 1.99 2.11 2.27 2.27 2.25 1.82
 y=270 | 0.23 0.24 0.23 0.27 0.29 3.21 0.20 1.32 0.55 0.77 0.43 0.50 0.57 0.60 0.72 1.63
 y=360 | 0.12 0.11 0.11 0.11 0.11 0.11 0.12 0.30 0.52 0.11 0.13 0.11 0.12 0.10 0.20 0.59
 ... (y=450..810 all 0.06-0.14)
```

1. **The flat field spans the frame's full width, all sixteen columns, over the
   lower ~60 %.** It is not a patch and not a rect artefact. A single damaged
   material on one actor would not do that across a 120 m floor.
2. **The horizon is a clean horizontal line at y≈270–360** across the whole
   width, with everything above it at HF 1.8–3.8. That is the wall/roof band
   versus the floor, and it is a *shape* result no material edit has produced
   yet.

**I also opened `rg5_unlit_floor_wall.png` and looked at it** (not a
measurement — an observation, labelled as such): the floor is a flat near-white
field with a faint gradient and no texture; the wall behind it shows a clear
diamond-plate crosshatch; a **machine is in frame** at x≈510–730, y≈140–330,
dark brown, reading HF 1.05 — an order of magnitude below the wall; a **roof
band** occupies y<90; and the blue/green world-axis lines and the two corner
axis triads are present, exactly as `render_gate_fix` §4.2 documents.

The CEILING and MACHINE rectangles were therefore chosen by **measuring first
and looking second** — HF picked the candidates, the image named them. Their
values are in the code with that provenance. I corrected one of my own numbers
while writing it: I had written that MACHINE reads ~0.20, from the coarse 90 px
cell; the full rect measures **1.052** because it spans high-contrast machine
edges. The file carries the measured value, not the estimate.

**Observation, offered as a lead and not a conclusion:** below the horizon the
frame contains both the flattest surface (floor 0.106) and a textured one (the
debris pile at 3.21), while above it everything reads 1.8–3.8. A "the floor
material is broken" story does not obviously explain that distribution, and the
drum was already measured at 0.607 (`render_gate_fix:299`). The pattern is worth
one look before anyone edits another graph.

---

## 8. What I did NOT do, and what is `UNVERIFIED`

| | |
|---|---|
| Opened the editor / ran UBT | **No.** Phase A. Every stage below is `NEEDS-PHASE-B`. |
| Saved any `.umap`, touched `Content/**`, `Source/**`, `Config/**` | **No.** |
| Stage A census, B ablation, C rays, D property query | **`NEEDS-PHASE-B`.** Not run. |
| Whether `ScreenCoordsToWorld` coords are capture pixels or editor-window pixels | **`UNVERIFIED` — and it is a real risk.** `CaptureViewport` returns 1526×862; the editor window is larger. If they differ, Stage C's deprojection is wrong. The 50 % hit-rate proof exists precisely to catch this; **if it trips, Stage B still stands alone.** |
| The exact static-lighting property name | **`UNVERIFIED`, deliberately.** Stage D enumerates instead of guessing. |
| Whether hiding an actor changes `get_dirty_map_packages` | Likely yes; the script reports it and says "do not save." |
| Whether the 16 static lights would work *if measured properly* | **Open.** That is the point of `flx5_FLOOD`. |
| Any visual claim about `rg4`–`rg6`, `fl1`–`fl4` | **None made.** I opened only `rg5_unlit_floor_wall.png` and looked at it. Every other capture is cited by number from its log, not described. |
| `Content/Art/AC_Concrete002/M_Concrete002_Ground.uasset` shows modified in `git status` | **Not mine, not in the brief's §2 protected list, untouched by me.** Reporting per §9. |

---

## 9. Phase B run order

One editor lane. Both scripts print their own next command at the end.

**0. Kill the editor first.** UBT fails in <1 s while it is open, and Live
Coding holds the mutex. Order is always **kill → build → relaunch**
(`_staging/rebuild_and_launch.ps1`). No build is needed here — no source
changed — so just make sure no editor is open when you start, and that no
`-run=pythonscript` is used (it forces NullRHI).

**1. Offline, before you touch the editor** — confirm the tools still parse:
```powershell
python _staging/build/floor_visibility_ablation.py --preflight
python _staging/build/floor_lit_unlit_pair_2026_09_30.py --preflight
```

**2. In the editor, the ablation first** (it is the primary experiment):
```
UnrealEditor.exe E:/GNight/NightWithGrandpa.uproject ^
  -ExecutePythonScript=E:/GNight/_staging/build/floor_visibility_ablation.py -- --real
```
or `py "E:/GNight/_staging/build/floor_visibility_ablation.py" --real` in the
editor console. Expect ~5 frames × (1 baseline + up to 6 candidates). Tune with
`--max-candidates=N` and `--settle=N` if it runs long. **Read
`Saved/shots/floor_ablation_log.txt`, especially Stage B's verdict and Stage D's
full property list.** Do not close the editor without answering "did the map get
saved?" — it should not have.

**3. Offline, confirm Stage B at full resolution:**
```powershell
python _staging/build/floor_visibility_ablation.py --measure E:/GNight/Saved/shots/fv0_UNLIT_baseline.png
```

**4. Only if Stage C printed `INSTRUMENT UNPROVEN`** — re-run step 2 with
`--real` again after checking whether the editor window size matches the capture
size. If it still fails, **do not re-derive the raycast**; Stage B has already
answered the question and re-running a broken instrument is how this got here.

**5. Then the lit/unlit pair** (needs the editor again):
```
UnrealEditor.exe E:/GNight/NightWithGrandpa.uproject ^
  -ExecutePythonScript=E:/GNight/_staging/build/floor_lit_unlit_pair_2026_09_30.py -- --real
```
Read `Saved/shots/floor_lit_unlit_log.txt`. **The number that matters is the
`flx5_FLOOD` floor delta.** If a *movable* 20 000 cd light 600 cm from the floor
does not move it, H1 is confirmed and no static-lighting work will help. If it
moves it, the floor is reachable and the 16-light test was simply under-powered
(H3).

**6. Offline, the HF table:**
```powershell
python _staging/build/floor_visibility_ablation.py --measure `
  E:/GNight/Saved/shots/flx1_UNLIT.png `
  E:/GNight/Saved/shots/flx2_LIT.png `
  E:/GNight/Saved/shots/flx5_FLOOD.png
```

**7. Then, and only then, open the images with `read` and look.** A passing
assertion is a claim about a field; a render is the only claim about the screen.
Commit any image that backs a claim — `Saved/` is gitignored, and a render
nobody committed is a render that did not happen.

**Do not, in any order:** edit another material, run the tiling sweep again, or
add more lights. Every one of those has already survived one round and the
evidence says the instrument, not the material, is what has been failing.

---

## 10. Integrity

Files written by this lane, and nothing else:

| file | bytes |
|---|---|
| `_staging/build/floor_visibility_ablation.py` | 1,5xx (new) |
| `_staging/build/floor_lit_unlit_pair_2026_09_30.py` | new |
| `Research/floor_diagnosis_2026-09-30.md` | this file |
| `Saved/shots/floor_ablation_log.txt` | preflight/measure/scan log (scratch) |
| `Saved/shots/floor_ablation_regionscan.txt` | the region-scan map above |

`py_compile` clean on both scripts. Both `--preflight` modes pass. No `.umap`,
no `Content/**`, no `Source/**`, no `Config/**`, no commit, no `checkout`, no
`stash`. `BP_Threat.uasset` untouched.
