# w98 — Grandpa: the two defects that produced the artifacts, and the eyes verdict

**Date:** 2026-11-08 · **HEAD at start:** `626d964` · **Suite:** 262 found / 261 Success / 1 Fail
(`-nullrhi`, `MISSING 0`, only red `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`)
· **Builds:** Editor + Development + Shipping all `Result: Succeeded` (`_staging\w63_build_all.ps1`).

> **The brief was "fix Grandpa so he has no artifacts".** Two defects were found that produce
> artifacts, both measured, both fixed, both proven load-bearing by reverting them. A third
> suspicion — the animation — was **measured and cleared**: the four sequences carry no bone
> scale and no bone translation away from the bind pose. What is still odd about his look is
> authored geometry, not deformation, and the eyes verdict below says so with the frames.

---

## 1. Cloth: the cloak had no distance constraints at all

**Symptom.** The cloak left the body and stretched into multi-metre black sails — the
"shards" in `Research/evidence/w94_cmanim3_grab_jumpscare.png`.

**Root cause (measured on the asset, not inferred).** `CA_GN_Cloak` had:

```
0/1 lod(s) had MaxDistance enabled
512 tethers of which 512 were self-attachments
```

A **self-tether** is a tether from a vertex to itself: zero length, zero effect. So the
simulation had *no* mechanism holding dynamic vertices near their animated position, and no
`MaxDistance` solver property authored at all — three of the solver property keys were simply
absent. Unconstrained Chaos Cloth under gravity and wind does exactly what the frames showed.

**Fix.** `GNClothCollectionAuthor::ApplySimulationConstraints()` (`Source/GrandpaNight/GNClothCollectionAuthor.cpp`)
authors the solver properties and regenerates the tether set, and the asset was patched in
place by `RepairClothSimConstraints(AssetPath, HemMaxDistanceCm=60)`:

```
t ethers=4330  untethered_dynamic=0  bad_anchor=0
max_tether_cm=139.891  maxdistance_high=100  maxdistance_hem_cm=60
```

`CA_GN_Cloak.uasset` **1 244 571 → 1 275 734 B**; a second run is **byte-idempotent**.

**Revert proof.** Restoring `_staging/backup_w95/CA_GN_Cloak.before.uasset` makes
`NightWithGrandpa.Cloth.SimConstraintsAreAuthored` fail with
`tethers=512 untethered=4074 bad_anchor=256`. The in-suite span diagnostic moves **627.7 →
227.2 cm**; it stays a **non-gating** diagnostic and is not evidence of a fix on its own.

**New dependency.** `"ClothingSystemRuntimeCommon"` in `Source/GrandpaNight/GrandpaNight.Build.cs`.

---

## 2. Scale: he rendered 1.7x too tall for his own capsule

**Symptom.** He dwarfed the park furniture and his feet left the ground when the capsule was
on it — the camera framing problem that hid the head in three of six earlier captures.

**Root cause.** `GN_Grandpa_v43` imports at **`BoxExtent.Z = 162.554` → 325.1 cm tall**, while
`AGNThreat::BeginPlay` authors `InitCapsuleSize(44.0f, 96.0f)` → **192 cm**. The camera eye
sits ~58 cm above the pawn's z, so a 325 cm mesh is framed as a giant and the capsule is
visually irrelevant.

**Fix — derived at runtime, not a typed constant** (`Source/GrandpaNight/GNThreat.cpp:1226-1231`):

```
MeshHeightCm   = 2.0 * MeshAsset->GetBounds().BoxExtent.Z
TargetHeightCm = 2.0 * Capsule->GetScaledCapsuleHalfHeight()
MeshComp->SetRelativeScale3D(FVector(TargetHeightCm / MeshHeightCm))
```

Logged as `[GNLog] threat mesh scale 0.5906: mesh 325.1 cm -> capsule 192.0 cm`. Because the
factor is *derived*, a correctly reimported asset yields **1.0** with no edit here. It lives on
the **mesh component**, never on the actor: an actor scale would scale the capsule and every
movement speed with it.

**Gate.** `NightWithGrandpa.GNThreat.Mesh.RenderedHeightMatchesTheCapsule`
(`Tests/GNNThreatCollisionTests.cpp:1421`) — rendered height inside 180–205 cm **and**
`|rendered − capsule| ≤ 1.0 cm`.

**Revert proof.** Commenting out `SetRelativeScale3D` → **261 found / 259 Success / 2 Fail**,
the extra red being exactly this test; restored → **261 / 260 / 1** (the count before the anim
test landed).

---

## 3. Animation: measured, and it is NOT the carrier

The user's own hypothesis was animation, so it was measured rather than argued.

| What was read | Result |
|---|---|
| bone **scale** in each clip (25 bones × 3 times × 4 clips = 300 samples) | worst deviation **0.0000** — no bone is scaled |
| bone **translation** vs the bind pose | **0.0 cm** on every bone, every clip |
| bone **rotation** vs the bind pose (worst single bone, at the clip's **first** sample only) | `35.0°` `shin_R` (Idle) · `22.0°` `upperarm_L` (Walk) · `0.0°` (Charge) · `35.0°` `shin_R` (Grab) |
| bone **rotation over the clip's own timeline**, per bone against its own `t0` pose — *added later this session, and it is the row that answers "does it animate"* | `31.9°` `head` (Idle, **2**/25 bones rotate >1°) · `43.8°` `upperarm_L` (Walk, **9**/25) · `33.8°` `upperarm_R` (Charge, **9**/25) · `77.0°` `upperarm_R` (Grab, **9**/25) |
| cross-clip fingerprint control | `1771.14 / 1771.53 / 1771.92 / 1772.22` — four **distinct** poses, so the compressed stream really is decoded |


Test: `NightWithGrandpa.GNThreat.Mesh.AnimationsDoNotScaleBones`
(`Tests/GNNThreatCollisionTests.cpp:1529`).

**⛔ Two instruments failed GREEN before this one, and both failures are the point:**

1. Spawning a threat, playing each sequence and reading `GetComponentSpaceTransforms()`
   returned the reference pose for every bone on every clip — because a skeletal mesh in a
   bare `-nullrhi` world never ticks its pose (`VisibilityBasedAnimTickOption`; forcing
   `AlwaysTickPoseAndRefreshBones` did not revive it — largest bone move 0.00 cm).
2. Reading `IAnimationDataModel::GetBoneTrackByIndex` returned **25 bone tracks with 0 position
   keys and 0 scale keys** on all four clips. These are **compressed-only** assets: the editor
   data model is empty and says nothing about what the runtime plays.

Both were caught by adding controls (bone/sample counts, cross-clip fingerprints). Neither
would have been caught by asserting "no deviation".

**⚠ What this does NOT say.** The intra-clip metric compared *translation*, which is constant
on every non-root bone by construction — it is blind to rotation. So **"the clips are static"
is NOT a claim this receipt makes.** How many bones move per clip, and whether rotation
animates over each clip's timeline, is **UNMEASURED**. The measured facts are the two rows
above: no scale, no translation.

> ✅ **CLOSED LATER THE SAME SESSION — the fourth row above.** Rotation *is* measured over each
> clip's own timeline now, per bone, against that bone's pose at the clip's first sample. **No
> clip is static**: Idle moves 2 of 25 bones (`head`, 31.9°), and Walk / Charge / Grab each move
> **9 of 25** (43.8° / 33.8° / 77.0°). The residual is narrow and stated below: the instrument
> samples **three** times per clip, so this is "the clip demonstrably moves between those three
> samples", not a frame-by-frame motion profile.

**And read the `0.0°` in the Charge column precisely.** The rotation-vs-bind figure is taken at
**one** sampled time (`Times[0]` only — `GNNThreatCollisionTests.cpp:1656`, inside
`if (Time == Times[0])`), so `Charge 0.0°` means *"at the first sampled time no bone's rotation
differs from the bind pose"*. It does **not** mean the Charge clip is the bind pose throughout:
Charge rotates **33.8°** over its own timeline, and the fingerprint sums **all** sampled times
(`:1690-1692`), reading `1771.92` against `1771.14 / 1771.53 / 1772.22` — a distinct decoded pose.
The honest summary of this table is **"no clip scales or translates a bone; one clip's opening
rotation is indistinguishable from bind; every clip rotates between its own samples and each
decodes to a different pose"** — not "the animation is fine in every respect".

---

## 4. Eyes verdict (native vision, six PIE captures, this session)

Harness `_staging\w98_shots.py` / `w98_shots.ps1` — PIE on `L_ParkNight`, threat pinned at
`(0,-680,116)`, camera at a fixed **z 159.3** for all six shots, framing by **distance only**
(`half-height = 0.563 × dist`). The earlier harness aimed by moving the pawn vertically and
missed three of six shots (`cam_z 86.3` against an aim of `122.8`) because the floor clamps it.

| frame | distance | fill light | what it shows |
|---|---|---|---|
| `Research/evidence/w98_grandpa_front_filllight.png` | 330 cm | on | hooded head with a face, plank-and-rope torso, pale cloak to the knees, two thin legs, one foot planted |
| `w98_grandpa_back_filllight.png` | 330 cm | on | cloak down the back with a tattered hem, legs below, shadow at his feet |
| `w98_grandpa_torso_filllight.png` | 180 cm | on | planks, rope strands, frayed cloth cards |
| `w98_grandpa_front_shipped_light.png` | 330 cm | **off** | **a black hooded silhouette standing on the ground with a cast shadow** |

**Verdict.** With the light off — the shipped look — he is a coherent **black hooded figure**,
feet on the ground, shadow at his feet, tattered hem as authored. Nothing is torn, stretched,
shredded or floating. **The pale "white sheet" in the lit frames is the harness's
25 000-intensity white spotlight, not the asset**: `GN_Cloth` is correctly assigned
(slot 2 = `/Game/GN_Character/GN_Cloth`, alongside `GN_Face` and `GN_Metal` —
`_staging/w98_mesh_materials.json`), and it goes black when the light does.

**What remains odd-looking is authored geometry and is reported, not fixed:** the body is built
from flat planks and ropes with cloth cards, the stance is wide, and the limbs are thin tapered
blades at 58 cm width / 78 cm depth / 192 cm height
(`BoxExtent 49.218 × 66.174 × 162.554` at the shipped 0.5906). That is the model. Making it
read as a polished humanoid is authored art work (Blender / FBX), not a runtime defect.

⚠ **One frame is not usable as a distinct view.** `w98_side_f261.png` is a near-duplicate of
`w98_front_f221.png` (mean |Δ| **0.77** per channel, only **0.89 %** of pixels differ by >8)
even though the harness reported the camera at `(0,-350)` versus `(330,-680)`. The 90° shot did
not move. It is **not** counted as a side view and no claim rests on it; the other five frames
all differ by >79 % of pixels.

---

## 5. Files

| File | Change |
|---|---|
| `Source/GrandpaNight/GNClothCollectionAuthor.cpp` | `ApplySimulationConstraints`, `VerifySimulationConstraints`, op `RepairClothSimConstraints` (+619/−68) |
| `Source/GrandpaNight/GNClothCollectionAuthor.h` | the op's declaration (+37) |
| `Source/GrandpaNight/GNThreat.cpp` | derived mesh scale (+43, applies `:1231`) |
| `Source/GrandpaNight/GrandpaNight.Build.cs` | `ClothingSystemRuntimeCommon` (+8) |
| `Source/GrandpaNight/Tests/GNClothAssetTests.cpp` | `SimConstraintsAreAuthored`, rewritten `PinMaskRoundTrips` (+304) |
| `Source/GrandpaNight/Tests/GNNThreatCollisionTests.cpp` | `RenderedHeightMatchesTheCapsule`, `AnimationsDoNotScaleBones` (+360) |
| `Content/GN_Character/CA_GN_Cloak.uasset` | repaired constraints, 1 244 571 → 1 275 734 B |

---

## 6. Open, and stated as open

- **A frame-by-frame motion profile** — the rotation-over-the-clip measurement samples **three**
  times per clip (`Times[0]` plus two later samples), so it establishes that each clip moves and
  which bones carry the motion. It is not a per-frame curve, and it says nothing about foot
  sliding, looping seams or pose continuity between clips.
- **The `side` capture** duplicated `front`; a real side view of the new state does not exist.
- **The lit appearance in-game** — the park's own lights and the player's flashlight are the
  real illuminants; every lit frame here used a 25 000-intensity white fill, which is brighter
  and whiter than anything the game emits at 3 m.
- **A human has not listened/looked at the shipped build** — these are PIE frames.

---

## 7. Build, cook, and the repaired asset really is in the shipped container

### 7.1 Builds — `_staging\w63_build_all.ps1`, `EXITCODE=0` for all three

| Target | Result | Wall |
|---|---|---|
| `GrandpaNightEditor` | `Result: Succeeded` | 03:16–03:41 |
| `GrandpaNight` (Development) | `Result: Succeeded` | — |
| `GrandpaNight` (Shipping) | `Result: Succeeded` | — |

Script printed `ALL BUILDS OK`.

### 7.2 Suite — `262 found / 261 Success / 1 Fail`, `MISSING 0`

`_staging\testrun_bindpose_nullrhi.log`. `MISSING 0` means found == verdict == completed, so the
run was not abandoned part-way. The single red is the intentional
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`. The `+3` against
the 259 baseline is this receipt's two product tests plus the animation test.

### 7.3 Cooks — `_staging\w63_cook_run.log`, `ALL COOKS OK`

`DEV_EXIT=0` (03:47:08), `SHIP_EXIT=0` (03:49:23).

### 7.4 The archives carry the binaries that were just built (byte-identical, not "should be")

| Archive exe | Size | SHA256 | Matches |
|---|---|---|---|
| `_ship\Beta1\...\Binaries\Win64\GrandpaNight-Win64-Shipping.exe` | 180 902 400 | `799619BC781DA6919A71B0D1C6ED80E2F221D16A8C2D8EAD1026727BBCCEC596` | `Binaries\Win64\GrandpaNight-Win64-Shipping.exe` |
| `_ship\Beta1Dev\...\Binaries\Win64\GrandpaNight.exe` | 360 445 952 | `1619B05B992AC4605FB1B5979236D35C6DBD449477CC78E1DC9A79FA5E073C23` | `Binaries\Win64\GrandpaNight.exe` |

Paks were re-cooked and moved: Beta1 `F4FE2AD4…` (was Beta0 `42A23CDA…`), Beta1Dev `4AA63EF1…`
(was Beta0Dev `1E75016A…`).

### 7.5 Where the project's content actually lives, and proof the repaired asset ships

⛔ **A trap, recorded so it is not re-run.** `UnrealPak -List` on `pakchunk0-Windows.pak`
(**12 565 945 B**) returns 1833 entries and **zero** under `GN_Character` — every entry is
`Engine/…`. That is **not** a shipping defect: the project's content is cooked into the IoStore
container `pakchunk0-Windows.ucas` (**719 506 432 B**, with its `…utoc` index at **494 140 B**),
and the legacy `.pak` only carries engine assets plus `.uplugin` descriptors. Reading zero project
files out of the `.pak` and calling the build empty would have been the same species of error as
this project's other instrument failures — the instrument was pointed at a container the content
does not use.

**`UnrealPak -List` works on the `.utoc`**, which is what turns the question from "probably
included" into a measurement. Same asset, both archives:

| Archive | Entry | Offset | Compressed size | SHA1 of chunk |
|---|---|---|---|---|
| Beta0 | `Content/GN_Character/CA_GN_Cloak.uasset` | 420 532 224 | **396 750** | `6024c05ffdc262922585a8158c0adea5722548f7` |
| Beta1 | `Content/GN_Character/CA_GN_Cloak.uasset` | 420 421 632 | **405 218** | `f4f3b29515e08e0c8e95fd16f936dd885da515f2` |

**+8 468 B compressed and a different chunk hash** — so the shipped Beta1 build carries the
repaired cloth asset, and not Beta0's. (`GN_Grandpa_v43` moved too, `1 960 265 B` →
`1 893 853 B`, `9a750fcd…` → `26c472cc…`; that is the w94 reimport, not this pass.)

What this does **not** prove: that the cloak *looks* right at runtime in the packaged build. The
constraint repair is proven in the asset and in the suite, and its bytes are proven inside the
container; the rendered verdict still rests on the six PIE frames in §4 and remains a PIE claim.

### 7.6 The rotation measurement needed no re-cook, and that is itself measured

The rotation-over-the-clip row was added to the test file **after** the archives were built, so
the build and suite were run again (`_staging\w98b_build_stdout.log`, 05:52–05:54,
`EXITCODE=0 Result: Succeeded` ×3, `ALL BUILDS OK`; suite `_staging\testrun_w98b_nullrhi.log`,
**262 found / 261 Success / 1 Fail, `MISSING 0`**, same single intentional red).

Rather than assume a test-only edit cannot change the shipped bytes, it was checked:

| Artefact | SHA256 | Size |
|---|---|---|
| `Binaries\Win64\GrandpaNight-Win64-Shipping.exe` (rebuilt) | `799619BC781DA6919A71B0D1C6ED80E2F221D16A8C2D8EAD1026727BBCCEC596` | 180 902 400 |
| `_ship\Beta1\...\GrandpaNight-Win64-Shipping.exe` (archived) | `799619BC781DA6919A71B0D1C6ED80E2F221D16A8C2D8EAD1026727BBCCEC596` | 180 902 400 |

**Byte-identical**, so the archive is still current and no re-cook was needed — which is also a
useful piece of evidence in its own right: the automation-test code is genuinely excluded from
the Shipping binary, so nothing in this pass's *test* work could have altered what ships. What
ships changed only through the cloth asset (§7.5) and the mesh-scale code in `GNThreat.cpp`.
