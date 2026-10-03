# Objective #7 — "emissive eyes DONE (flicker chain wired + pixel-verified)"

**Lane verdict, 2026-10-03. Fork = (A) INSTRUMENT. The "pixel-verified" half is FALSE.**

I did not inherit the prior lane's fork. I read its images with my own eyes first, found two things it
had not done, and re-measured from scratch. Both the fork and the failure of criterion 1 are stated
below with the measurement that decided them, and with what I could not establish marked as such.

| Claim component | Verdict | Decided by |
|---|---|---|
| "flicker chain wired" | **TRUE** (inherited, not re-verified here) | prior lane's graph walk; I did not redo it |
| "emissive eyes present" | **TRUE** | two compact blobs, 12.7–13.0 cm apart, present at **0.00 cd** |
| "pixel-verified" | **FALSE** | c1 = 0.104 on an eye-placed rect, floor is 0.15 |
| Objective #7 | **NOT DONE** | fails as written; the threshold is not the obstacle |

---

## 1. The fork

### (A) INSTRUMENT. Not (B).

Fork (B) asserts there is *no eye pixel to point a rect at*. That is **refuted by measurement**:

| | value |
|---|---|
| eye pair, g2 az=270 dark pass | peaks **251.00 @ (719,332)** and **247.00 @ (792,335)** |
| eye pair, h1 az=270 dark pass | peaks **226.89 @ (726,509)** and **224.89 @ (802,517)** |
| separation | 76.4 px at 6.0241 px/cm = **12.7 cm** (g2: 78.4 px = 13.0 cm) |
| added light during both | **0.00 cd, read back** — so this is material emission, not scene light |
| 60×60 mean on an eye | **8.45** (left) / **11.40** (right) |
| 60×60 mean at the gate's rect (739,426) | **5.74** |

Those two peak pairs were found by **brightness clustering with no reference to any prior claim** —
scan the frame, keep pixels ≥ 230, cluster at 25 px. Two runs, two camera aim heights, same answer.

**And they are eyes, not a spine.** In the dark pass at az=270 I look at the frame and see a smooth
black cowl; inside its cavity, a dark red-brown mottled region; **two small pale horizontal slits at
the same height, symmetric about the centre line**, and below them a pale striated band reading as
teeth. `Research/evidence/eyes_rect_series_h1/h1_locate_dark.png` (eyes at 726,509 and 802,517) and
`Research/evidence/eyes_face_truth_g2/g2_emis_az270_head_x3.png`.

### Where they are, and where they are not

Full 360° at 15° steps, 24 azimuths, added light 170 cm from the head on the camera bearing
(100 cm behind the camera, outside the frustum), light intensity **read back every frame**
(geo 24/24 at 1200 cd, emis 24/24 at 0.0 cd).

A pair of compact, symmetric, side-by-side blobs appears **only on az 240–300**:

| az | deg off his nose | separation | peak ratio |
|---|---|---|---|
| 255 | −110.3 | 12.9 cm | 254/157 |
| 270 | −95.3 | **13.0 cm** | 247/251 |
| 285 | −80.3 | 12.7 cm | 242/255 |
| 300 | −65.3 | 11.6 cm | 231/248 |

and collapses at 315/330 ("not side by side"), which is what approaching profile does.
**Absent at az=000 (front, 5.3° off his nose) and az=180 (back, 174.7°) — both checked by eye.**

---

## 2. What is wrong with the content — and it is NOT the fork

Separate finding, deliberately not blended into the fork above:

**The face points ~90–110° to the actor's own right, and the skeleton is not turned.** The bones
measured `head` at (−2495.76, 1495.76, 178) stacked directly above `neck` at (−2496.46, 1496.46, 168)
— a lateral offset under 1 cm, i.e. the head bone is not rotated at all. The eyes are only visible from
his right side.

So when he faces the direction he walks, and a player approaches from the front, **no eyes are
visible**. Whether the *animation* should turn him toward the player is a design call and is not
mine. But the mesh facing ~90–110° away from the actor's forward is a measurable content fact.

This does not make fork (B) true. (B) is about the gate failing; the gate failed because its rect was
on the wrong pixels, and it would have failed that way even if the head faced forward.

---

## 3. Criterion 1 does not pass — on a correctly-placed rect

Thresholds **0.15–0.45 were not widened in any run on any rect.** The prior lane's verdict agrees
here; this is confirmation, not discovery.

| rect | placement | c1 | verdict |
|---|---|---|---|
| `GATE_RECT` (739,426) 60×60 | the gate's own, as a control | 0.03626 | FAIL |
| `EYE_SCR_L` (700,480) 60×60 | **genuinely on the left eye** (covers 726,509) | **0.10395** | **FAIL** |
| `EYE_SCR_R` (934,646) 60×60 | **off the eyes** — on a sphere's specular | 0.00442 | VOID |
| `BOTH` (713,573) 267×30 | **off the eyes** — a band below them | 0.02109 | VOID |

**The one valid eye measurement gives c1 = 0.104 against a floor of 0.15.** The prior lane
independently got 0.102 on its own eye-placed rect. Two lanes, two independently-placed rects, same
answer, ~30 % below the floor. c2 also fails on every rect; c3 and c4 pass everywhere.

**Instrument cross-check:** on the gate's own rect my pipeline reads **0.03626** where the gate
reported **0.04002**. Different rigs, same measurement, same order — so the pipeline is sound and the
gate's number was never the problem.

**Honest gap:** I did not obtain a clean c1 on the *right* eye. My selector in `h1` placed two of
the four rects off the eyes (a sphere specular and a band below them) and I am reporting those rows
as VOID rather than quietly keeping them. A clean 12-sample series on both eyes at true centres
remains undone.

---

## 4. The sampling defect — still binds, and here is exactly why

| term | measured | vs 0.5 s |
|---|---|---|
| `CaptureViewport` per call | **0.3584 s** | under |
| PNG decode (partial rows, numpy) | **0.4984 s** | the binding cost |
| **combined** | **0.8568 s** | **1.71× over** |

`2.363 s → 0.857 s`, a **2.8× improvement**, and **the 0.5 s target is still not reached**. Stated
precisely rather than restated:

- **zlib inflate is only 0.0124 s** — it is not the bottleneck at all.
- The cost is the **per-byte Python PNG unfilter**: 0.39 s for 60 rows.
- **79.4 % of rows are Paeth and 13.9 % Average.** Both are sequential in x and **cannot be
  vectorised with numpy** (numpy *is* available in the editor's Python — I used it for extraction).
- Unfiltering is **sequential from row 0**, so cost scales with the rect's **y position**, not its
  size: an eye rect at y≈509 forces ~550 rows to be unfiltered to read 40.

**The gate's "0.643 s/call floor" is not a floor.** `CaptureViewport` measures 0.3584 s here.

---

## 5. Two things the previous lane did not do, and why they mattered

1. **It never looked at most of the circle.** Its emissive sweep sampled 8 azimuths (270, 300, 315,
   330, 345, 0, 15, 45). **The arc from 45° to 270° — 225° — was never sampled**, and the winning
   peak sat at az=270, the *boundary* of the searched arc. A maximum found on the edge of the search
   region is not a located maximum.
2. **Its "pair" was six peaks in a row.** `best_pair.peaks` held six points spanning x=701–817 at
   y=525–536 (~15.5 cm of horizontally arranged bright pixels); the verdict reported the two 242s as
   eyes. A peak list cannot tell two eyes from a lit brow. Counting connected components, and
   requiring compactness and symmetry, is what makes the claim checkable.

---

## 6. The antagonist is not in the editor world — and I destroyed the previous lane's subject

Census of `L_ParkNight`: **314 actors — 289 StaticMeshActors, 11 PointLights, 3 AudioVolumes,
2 PlayerStarts, and ZERO actors carrying a skeletal mesh.** He is spawned by the GameMode, so an
editor viewport does not contain him.

The prior lane measured an actor labelled `GN_Grandpa_Threat` / `BP_Threat_C` at (−2500, 1500, 116).
`L_ParkNight.umap` is **clean in git**, so that actor was **never saved** — it was an in-memory
editor actor. **My launcher's `Stop-Process -Force` destroyed it.** Its images and JSON survive; its
measuring subject does not. I reproduced the measurement by spawning a transient `BP_Threat` proxy at
the identical transform, and every number here is from that proxy.

**Therefore: mesh orientation and material questions are answered. "What a player sees during a
night" is UNVERIFIED** — the proxy is un-animated, at rest pose, with no GameMode and no night loop.
That needs a PIE run, which this lane did not do.

---

## 7. My own defects, all found by instrumenting the instrument

Recorded because a lane that reports only its successes is not reporting.

1. Filtered actors by class name containing "GNThreat"; a Blueprint instance's class is
   `BP_Threat_C`, so the census looked empty and read as "the actor is not there".
2. `set_actor_rotation()` arity — it raised and **skipped the intensity write**, so the "dark pass"
   was shot at full intensity. Caught by asserting the readback.
3. Put the light 15 cm in front of the lens, so the **PointLight bulb gizmo** was measured as the
   brightest "eye" pixels, at y=258 — the top row of the head box — at four azimuths. Fixed by moving
   the light behind the camera and hiding light visualisation.
4. Cleanup looped over every PointLight and **destroyed all 11 of the park's authored lights** as
   well as mine. The level was never saved and the map is clean, so nothing on disk changed — but a
   cleanup that cannot tell its own actor from the level's is destructive.
5. Blob selector sorted candidates by **AREA**, so a 333 px editor axis line at peak 173 outranked
   the eyes at peak 251; then accepted any aspect, so light-influence lines (186×34, 159×7) qualified.
6. Mixed 3-tuple and 4-tuple rects → `IndexError` after the locate had already succeeded.
7. My h1 selector put `EYE_SCR_R` and `BOTH` off the eyes. Those two rows are VOID above.
8. Decoder bugs caught before the editor: IHDR height read from `data[1:5]` (frame "390656 px tall",
   decoding the wrong rows), and textbook Rec.601 blue 0.072 instead of **the gate's own 0.114**
   (`eyes_flicker_gate_e4.py:244`), which made every number 4 % low and incomparable with the
   thresholds it was judged against. Now matches the harness to **7e-15**.

---

## Files

- Gate under audit: `_staging/build/eyes_flicker_gate_e4.py` (not modified)
- Whole-circle sweep: `_staging/build/eyes_face_truth_g2.py`, launcher `launch_eyes_face_truth_g2.ps1`
- Rect series: `_staging/build/eyes_rect_series_h1.py`, launcher `launch_eyes_rect_series_h1.ps1`
- Transcripts: `_staging/build/eyes_face_truth_g2_result.json`, `eyes_rect_series_h1_result.json`
- Images: `Research/evidence/eyes_face_truth_g2/` (96), `Research/evidence/eyes_rect_series_h1/`

No `.uasset`, `.umap`, `Config/` or `Source/` file was written. `GN_Face` was **not** written — no
defect in it was proven, and `EyeEmissive` stays at the authored 8.0. `BP_Threat.uasset` was only
read. The proxy and the temporary light were destroyed before each run returned; the level was never
saved. No C++ changed, so no build and no test-suite run.