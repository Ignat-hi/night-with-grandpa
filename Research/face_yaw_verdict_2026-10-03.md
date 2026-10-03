# The antagonist's face yaw — measured, corrected, and what the committed fix got wrong

**Lane:** engine lane (UnrealEditor / UBT / MCP :8000 only).
**Date:** 2026-10-03. **Subject:** commit `66236f2` "Turn Grandpa's face 90 degrees toward his nose".
**Verdict:** the compensation is **KEPT**, its **sign is corrected to −90°** and its **mechanism is
corrected** from a constructor `AddLocalRotation` to an absolute assignment in `BeginPlay`.
It is **not** reverted — the rig genuinely faces 90° off the actor's nose.

---

## 1. The measured face azimuth

**`+90.000°` in the rig's own frame**, from **bone orientation**, not from bone positions.

`_staging/build/face_azimuth_measure.py` · `_staging/build/face_azimuth_measure_result.json`

### How orientation was measured, not position

`SkeletalMeshComponent.get_bone_transform()` returns a transform; this lane keeps its **rotation** —
the bone's three local axes, via `Quat.get_axis_x/y/z`. A yaw claim needs exactly that, and the
existing `eyes_face_truth_g2_result.json` could not supply it: its `identity.bones_world` block holds
positions, and **a rotation about Z leaves a vertical spine vertical**, so every bone in it is
consistent with all 360 yaws. That is why `66236f2`'s own commit message concedes the −90 was
"UNVERIFIED as cited".

The frame ambiguity is removed by construction, not by assumption. `get_bone_transform`'s return
frame is undocumented for this call, so the probe mesh is a `SkeletalMeshActor` spawned at
**identity location and identity rotation**: whichever frame the call returns, it *is* the rig
frame. The run asserts it — `identity_frame_ok: true`, component relative rotation `(0,0,0)`,
scale `(1,1,1)`.

### Route B — orientation only, the primary route

A bone's pointing axis is the direction to its child, expressed in the bone's own frame. Which of
`+X/+Y/+Z` that is was **discovered per bone**, not assumed, and two independent identification
methods were cross-checked:

| | result |
|---|---|
| bone axis used across all 24 bones | **`+Y−`** (a single axis — the rig is not twisted) |
| minimum purity | **0.9999** |
| design-tail method vs measured-child method | **19/19 agree** |
| `foot_L` (toes) azimuth | **+90.000°** |
| `foot_R` (toes) azimuth | **+90.000°** |
| `head` (chin line) azimuth | **+90.000°** |
| `jaw` (chin) azimuth | **+90.000°** |
| spread across the four | **0.000°** |

### Route A — the Blender→UE map, solved from 20 bones

`_staging/blender/out/bone_rest_measurements.json` gives every bone's Blender position in metres.
Fitting it against **all eight planar maps** (four rotations, and the same four with Y negated):

| map | mean residual |
|---|---|
| **`mirrorY psi=+0`** | **0.00000 cm** ← winner |
| proper psi=+0 | 5.06000 cm |
| proper psi=±90 | 17.90390 cm |
| mirrorY psi=±90 | 18.09320 cm |
| proper psi=+180 | 22.80000 cm |
| mirrorY psi=+180 | 25.58770 cm |

Separation from the runner-up: **5.06 × 10⁹ ×**. The map is a **Y-mirror**, not a rotation — which
is why an earlier rotation-only fit in this lane scattered across **306.87°** and nearly read as a
broken instrument. Blender's forward is −Y (from `foot_L`: head `(10,−3,10)` → tail `(10,−20,3)`,
the toes), so under that mirror −Y becomes **+Y**, i.e. **+90.000°**.

> **Route A = +90.000°, Route B = +90.000°, agreement 0.000°.**

### Controls, and whether the axis data is self-consistent

- **Identity frame**: relative rotation `(0,0,0)`, scale `(1,1,1)` → the bone frame is the rig frame.
- **Vertical control** (rotation-invariant, so it tests the instrument and not the hypothesis):
  `pelvis→head` measured **63.00 cm** vs Blender **63.00 cm**; `pelvis→jaw` measured **78.50 cm** vs
  Blender **78.50 cm**. Delta **0.00 cm** on both.
- **Axis self-consistency:** every bone uses one and the same one of its own local axes, at purity
  ≥ 0.9999. `foot_L` forward −Y, `clavicle_L` out to +X, `thigh_R` to −X — a normal humanoid.
  **The rig is internally consistent, not twisted.**
- **Independent confirmation from bone positions in PIE** (which do reflect the rotation, unlike the
  ref pose): the `head` bone sits 6 cm off `root` along the rig's +Y, so its world XY offset from the
  actor must rotate with the component yaw. Measured: at `rel_yaw −90` the head is at actor
  `(+4.24, +4.24)` = bearing **+45°** = the actor's own forward; at `rel_yaw 180` it is at
  `(+4.24, −4.24)` = bearing **−45°**. Exactly as the arithmetic predicts.

---

## 2. What the committed `+90` actually did — it never reached the shipping actor

Two actors spawned side by side on this build, mesh `relative_rotation.yaw` read back:

| spawn | `rel_yaw` |
|---|---|
| plain `AGNThreat` (no Blueprint) | **90.0** |
| `BP_Threat_C` (the Blueprint the game spawns) | **180.0** |

A Blueprint instance re-initialises its components from the Blueprint archetype **after** the native
constructor runs, so a relative rotation written in the constructor is **discarded on `BP_Threat`**.
The committed `+90` therefore produced 90 on a bare C++ actor and **left `BP_Threat_C` on its
authored 180** — the one antagonist the game ever spawns. The commit's own `BeginPlay` receipt was
built to catch exactly this and would have reported `applied=0`; it never ran, because the frames it
was checked against were captured in the editor world, where `BeginPlay` does not execute.

### The pre/post "controlled comparison" was not one

`eyes_flicker_gate_e4` and `_e5` record the **same camera orbit** (e4's `az 270` position is e5's
`az 000` position), the same aim `(−2500, 1500, 194)`, the same 150 cm, the same FOV 60, and
**`light: {}` in both** — no added key light in either run. So the camera was controlled.

But both runs spawn with `EditorLevelLibrary.spawn_actor_from_class` into the **editor world**, so
neither ever contained the antagonist as the game spawns him. That is why e4 and e5 are
**geometrically identical** at az 090/180/270 and differ only in exposure — measured head-region
`p50` at az 090: e4 **51.6** vs e5 **87.2**, with the same silhouette. Two photographs of one actor
state.

---

## 3. The arithmetic, and the ruling

| | value |
|---|---|
| rig-frame face azimuth (measured, §1) | **+90.000°** |
| `BP_Threat_C` mesh `rel_yaw`, as shipped | **180.0°** |
| ⇒ **actor-frame face azimuth, as shipped** | **+90 + 180 = 270°** — 90° off his nose, on his **right** |
| ⇒ `rel_yaw` required for his nose | **−90°** (≡ 270°) |
| committed value | **+90** |

**The committed `+90` is wrong by 180°, not by 90°, and it is not the sign error that matters most.**
To move an azimuth of +90 onto 0 you must add **−90**; +90 lands on 180. And −90 is also the textbook
Blender-import correction for exactly this rig — a Blender character faces −Y and needs −90 of yaw in
UE — which is why the sign error was so cheap to make.

**Revert entirely? No.** The rig genuinely faces 90° off the actor, measured twice. Removing the
compensation leaves him moon-walking. The defect is real; the fix's sign and mechanism were not.

### Applied

`Source/GrandpaNight/GNThreat.cpp`, three edits inside the helper the commit added:

1. `GNFaceYawCompensationDeg` `90.0f` → **`-90.0f`**.
2. `AddLocalRotation(FRotator(0, +90, 0))` → **absolute assignment** of the yaw, keeping the
   authored pitch and roll. Assignment is what makes the call idempotent; `AddLocalRotation` is not,
   and the old comment reasoned correctly about the function while reasoning wrongly about the fix —
   the problem was never the second call, it was that the first call did not survive.
3. The call **moved from the constructor to `BeginPlay`**, the first frame that runs after the
   Blueprint construction script. The `BeginPlay` readback block now *applies then verifies* and
   expects `applied=1 rel_yaw=-90.000`.

**BUILD** `Result: Succeeded`, 0 errors (`GrandpaNightEditor` Win64 Development).
**SUITE** `run_suite.ps1 -Tag yawcorrect`, nullrhi: **184 found / 184 completed / 179 Success /
5 Fail / 0 without a verdict** — exactly the known baseline, all five `GrandpaNight.Cloth.*`.
The C++ change introduced no new failure.

---

## 4. Verification in PIE, where the product actually runs

`_staging/build/face_yaw_pie_probe_result.json` · `_staging/build/face_yaw_pie_capture_result.json`

PIE, `L_ParkNight`, map asserted three ways, antagonist found by class + SkeletalMesh asset path:

```
actor        BP_Threat_C_0   @ (-2500, 1500, 116)  actor yaw 45
mesh         /Game/GN_Character/GN_Grandpa
CharacterMesh0.relative_rotation = (0, -90, 0)
[GNLog] threat face yaw applied=1 rel_yaw=-90.000        <- the product's own receipt, from the log
rig(+90) + rel_yaw(-90)  =  face azimuth 0.000°           <- on his nose
```

---

## 5. The eye-slit vs dental-arcade question — both halves, because they have different answers

### The bright GRID in `e4_facehunt_yaw+270.png` is the DENTAL ARCADE

`Research/evidence/face_yaw_correction/e4_facehunt_az270_head_x8.png` (8×, un-brightened — that
frame is already bright). Looking at it: the bright field is **rows and rows of small blocky
tooth-crowns filling the entire mouth region**, in about seven horizontal rows, split down the middle
by the hood's **centre seam**. There is **no isolated symmetric pair anywhere** that could be eyes;
the two dark bars above the arcade are continuous brows/lips, not two compact marks.

**Ruling: the second lane's reading — "the dental arcade itself" — is correct. The "two pale eye
slits above a teeth band" reading is wrong.** A stomatic arcade also explains the detector: the
centre seam splits the front tooth rows into **exactly two symmetric bright masses**, which is what
`PAIR_OF_COMPACT_BLOBS` with a ~13 cm separation would score.

### …but the antagonist DOES have two glowing eyes, and this is the retraction that matters

`Research/evidence/face_yaw_correction/pie_az000_eyes_x8.png` — PIE, post-fix, camera on his nose,
8×. Two eyes, each a horizontally-elongated bright form of two white lobes, **both at the same
height**, separated by ~37 px ≈ **4.2 cm** at 0.1135 cm/px — a plausible interpupillary distance —
on a dark reddish mask field.

**Negative control, same patch, camera directly behind his head**
(`pie_az180_eyes_x8.png`): diffuse blue-grey ground and a black shoulder arc. **No paired bright
features at all.**

So the commit's closing claim — *"the eye-flicker gate has been chasing teeth"* — is **REFUTED**.
The eyes exist, they are emissive, and they are visible from the front once the face is on his nose.
The earlier frames did not show them because of exposure and because the face was pointing at az 270
at the time, not because there are none.

---

## 6. Committed crops

`Research/evidence/face_yaw_correction/` — every frame was looked at before it was measured.

| file | what it is |
|---|---|
| `pie_az000.png` | **PIE, post-fix, camera on his nose — two glowing eyes visible** |
| `pie_az000_eyes_x8.png` | the eyes at 8× |
| `pie_az180_eyes_x8.png` | **negative control** — same patch from behind, no eyes |
| `pie_az270_eyes_x8.png` | post-fix az 270 — right profile, endoskeleton column, no eyes |
| `pie_az090_eyes_x8.png` | post-fix az 090 — left profile |
| `e4_facehunt_az270_head_x8.png` | **the disputed image at 8× — the arcade ruling** |
| `e4_facehunt_az270_head_x8_bright2.png` | same crop ÷2, to check nothing clips at the top end |
| `COMPARE_az270_asauthored_vs_corrected_x3.png` | **the void-editor-world proof** (§7) |

---

## 7. Traps this lane hit, all of them instrument traps

Recorded because each one produced a confident wrong answer first.

1. **`AddLocalRotation` in a C++ constructor is discarded on a Blueprint instance.** Measured: plain
   actor 90, Blueprint instance 180. The readback confirmed the value the whole time.
2. **A component transform written after the actor is registered does not reach the renderer.** Three
   editor-world capture passes each read back the new `rel_yaw` and each drew the old pose.
   `COMPARE_az270_asauthored_vs_corrected_x3.png` is two frames from ONE camera at 180 and −90,
   identical. `USkeletalMeshComponent` exposes no `update_component_to_world` and no
   `mark_render_transform_dirty` in Python on this build, so there is nothing to call — the fix was
   to stop imitating the product and photograph it in PIE instead.
3. **A mirrored map is not a rotation.** The Blender→UE fit is a **Y-mirror**; fitting rotations only
   scattered the answer across 306.87° and read as instrument failure. Fit all eight planar maps.
4. **`R^T·d` and `R·d` were written identically.** `rot_apply_inv` computed the forward transform, so
   every bone's local vector was wrong — foot_L read 44° off its own axis and the toe azimuth came
   out **−90 instead of +90**. The two routes disagreed by 90° and the script correctly refused to
   promote either.
5. **An `atan2(x, y)` wrapper called as `az_of(v.y, v.x)` is a mirrored azimuth.** Every `az_*` in the
   first receipt was wrong while the `axis_*` columns beside it were correct, and the two looked
   self-contradictory. The helper now takes a whole vector.
6. **`-ExecutePythonScript` quits the editor on the first tick after the script returns** unless
   `KeepPythonScriptAlive` is set (`EditorPythonExecuter.cpp:71-78`). Symptom: a clean
   `LogExit: Exiting.` with no traceback, ~4 s in, which reads exactly like a PIE crash.
7. **`editor_play_in_viewport()` kills an unattended minimised editor.** `editor_play_simulate()`
   (Simulate In Editor) is the entry point that works headless.
8. **A light's intensity lives on its COMPONENT, not the actor**, and `PointLight` has no
   `set_intensity` on this build — it spawned at 0 cd and every frame came back black.
   `set_actor_location` needs all three arguments or the light never moves.
9. **`H.drive()` is non-blocking.** A receipt written from a `finally` around it fires immediately —
   elapsed 0.02 s, empty receipt — and the launcher kills the editor before the generator runs.
10. **A checkpoint written to the polled receipt path ends the run.** The first PIE probe was killed
    4 s in by its own early write.

---

## 8. Eye-gate numbers, and what may **not** be claimed from them

Measured on a patch centred between the eye points, `(713, 437, 105, 61)` in `pie_az000.png`:

| | min | mean | max | p50 | p99 |
|---|---|---|---|---|---|
| **az 000 (frontal)** | 0.00 | 3.27 | **255.00** | 0.11 | 85.00 |
| az 180 (behind, control) | 0.00 | 44.72 | 94.33 | 57.66 | 83.18 |
| az 090 | 0.00 | 23.43 | 132.81 | 25.97 | 58.66 |
| az 270 | 0.00 | 29.32 | 134.04 | 16.35 | 69.59 |

- **Criterion 1 (`E4["c1_breathing_min"]`, band 0.15–0.45): NOT EVALUABLE, and no number is
  reported as a flicker verdict.** It is a *temporal* breathing statistic; what was measured is a
  *spatial* contrast on a **single frame**. A saturated 255 eye against a 3.27 mean hood gives
  `(max−min)/mean = 77.99`, and that number is not a flicker rate. **The threshold was not widened
  and no verdict was manufactured.**
- **Criterion 4 (`max/min ≤ 1.5`): NOT EVALUABLE on this patch.** `max/min` is infinite because the
  patch contains pure-black hood pixels; the gate's own 60×60 rect on the eye pair is a different
  rectangle and this is not a substitute for it.
- **Instrument defect, carried forward not fixed:** the nominal 0.5 s sample period is below this
  instrument's floor — `CaptureViewport` alone costs 0.642 s and sampling averages **2.365 s**. No
  flicker rate is claimed from one frame.
- **This is not a run of the gate.** `eyes_flicker_gate_e4/e5.py` owns the gate's rect, settle policy
  and sampling loop; a verdict from a different patch would be the "green by a different instrument"
  move this project keeps retracting.

### A concrete consequence for the gate

The gate's `POSE_OVERRIDE` sits at **az 270**. Post-fix the face is at **az 0**, and az 270 is now his
right profile — measured above, max luminance 134 with no paired features, versus **255 with a clear
pair at az 000**. **The gate's rect must move from az 270 to az 0 or it will measure the back of his
head and report a false negative.**

---

## 9. Objective #7's "pixel-verified" claim: **FALSE**, and still false

Objective #7 claims the emissive eyes are pixel-verified. They are not, and this lane did not make
them so:

- The gate has not been re-run since the correction, and its rect is aimed at the wrong azimuth (§8).
- Criterion 1 is not evaluable from the evidence in hand (§8), so the "breathing" claim has no
  measurement behind it at any point in this investigation.
- What **is** now established, and is a real advance: the eyes exist, they are emissive, they are
  visible from the front, and there is a positive/negative control pair proving it
  (`pie_az000_eyes_x8.png` vs `pie_az180_eyes_x8.png`). That is *existence*, not *flicker*.

---

## 10. UNVERIFIED / out of scope

- **`BP_Threat`'s authored `rel_yaw`** is inferred to be **180**, from: the measured instance value
  180, the plain-`AGNThreat` value 90, and e4/e5 being geometrically identical. Not directly read —
  the Blueprint's component template was not decompiled. The *actionable* fact (the instance reads
  180, and the correction must make it −90) **is** directly measured.
- **The camera-relative PointLight could not be spawned in the PIE game world**
  (`EditorLevelLibrary` is editor-only), so the PIE ring is park-lit. The positive/negative control
  pair makes this a non-issue for the existence claim, but the eight PIE frames are **not** a
  lighting-controlled ring; only the editor-world ring is, and that one is void (§7.2).
- **The three other levels' pawns, navmesh, cloth, RT, and the menu soft-lock** are untouched by this
  lane and were not re-measured.
- **Nothing was measured at the Shipping target**; all of this is Win64 Development Editor.
