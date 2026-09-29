# PhysicsAsset + Chaos Cloth — apply plan, 2026-09-28

> **Scope of this pass.** Fixes the two failing checks in the physics-table
> auditor, settles the mass figure and the joint-overlap figure, writes the
> Chaos Cloth asset plan, and produces the `.uproject` diff and restart order.
> **Nothing was applied to the engine, no `.uasset` was created or modified, no
> C++ was touched, and the editor was not driven.** One finding below is new
> and it blocks the cloth pin outright; it is the most important thing here.
>
> **Ownership.** New scripts under `_staging\blender\` and this file only.
> `physics_table_verify.py` was deliberately **not edited** — see §1.1.

---

## 0. TL;DR

| # | item | outcome |
|---|---|---|
| 1 | Two verifier FAILs | **Both resolved.** One was testing the wrong artefact, one was never a check. **9 PASS / 0 FAIL / 1 carried REFUTED.** |
| 2 | Mass figure | **42.000 kg**, carried by the 18 live bodies. The other three figures in circulation are retired with reasons. |
| 3 | Joint overlap | **+3.00 cm** on 12 joints, **+10.00 cm at pelvis.** The proposed `+6.0`/`+13.0` comment is wrong twice. |
| 4 | Cloth asset plan | §5. Executable in one editor window, with engine-verified node and property names. |
| 5 | `.uproject` diff + restart | §6. Machine-generated, JSON-validated, **unapplied.** |
| 6 | `MeshResizing` risk | §7. Experimental, and worth it anyway — with the cost stated. |
| — | **NEW BLOCKER** | **The cloak pin does not exist in the shipped FBX.** Proven, root-caused, fixed, and the fixed FBX is built and verified. §4. |

---

## 1. The two FAILs

`physics_table_verify.py` reported **8 PASS / 2 FAIL**. Both are real. They are
also two *different kinds* of wrong, and the difference is the whole lesson.

### 1.1 Why a successor script and not an edit

This lane owns **new** scripts under `_staging\blender\`, not the existing ones.
`AGENTS.md` §2.1.2 records that two agents concurrently editing one file has
already destroyed work twice in this project. So the fix lives in
**`physics_table_verify_v2.py`** and `physics_table_verify.py` is left
byte-identical and still runnable, so the two can be diffed. The orchestrator
should retire v1 once v2 is accepted.

v1's own outputs (`out\physics_apply_params.json`, `out\physics_audit.json`) are
also left in place. v2 writes `*_v2.json`.

```
$ python physics_table_verify_v2.py
  9 checks, 9 PASS, 0 FAIL, plus 1 carried REFUTED verdict
```

### 1.2 C4 — a real defect, caused by testing the wrong artefact

**Predicate in v1:** `abs(42 * V_qap / V_all − 42) < 0.5`.
`42 × 25746.9 / 28171.8 = 38.385`, so the gap is `3.615` and the check can
**never** pass. That is structural, not incidental: it compares the *inherited
mass column* against the design target, and the inherited column is wrong.

**The underlying defect, which is real and is in the inherited table.**
`physics_table_gen.py:208-212` normalised mass over the volume of **all 24
rows**. But 6 rows are `NoCollision` and `apply_physics_table_ue.py:73-78` calls
`empty_elements()` on them, so their volume carries no mass at all:

| | volume | inherited mass |
|---|---|---|
| all 24 rows | 28 171.8 cm³ | 41.998 kg |
| 6 `NoCollision` rows | 2 424.9 cm³ (8.6 %) | 3.616 kg |
| **18 `QueryAndPhysics` rows** | **25 746.9 cm³ (91.4 %)** | **38.382 kg** |

So normalising over 24 rows silently threw away **8.6 %** of the design mass.

**The fix.** C4 now tests the artefact the applier actually consumes. v1
already built that map — the `applied` dict, mass renormalised over QAP volume
only — and it was already correct; C4 just was not looking at it. Renormalising
`42 × vol_b / Σ vol_qap` makes the 18 live bodies carry **42.000 kg** exactly,
and because mass stays proportional to volume, **the distribution is unchanged**
— every live body simply gains 9.42 %. No bone's share of the mass moves.

C3 keeps the faithful reproduction of the generator's arithmetic, relabelled
from *"this is the mass"* to *"this is what the generator did"*. v1's C3 passed
while C4 failed, and the reason that was not contradictory is now stated in the
script: a check that only asks *did the generator do what it said* is worth
keeping, but nothing may treat its PASS as an endorsement. That conflation is
exactly how 41.998 kg came to be quoted as the mass.

### 1.3 C10 — not a check at all

```python
check("C10", "generator-skip claim", False, ...)   # v1:474
```

Hardcoded `False`. It could never pass, so it contributed a permanent FAIL that
said nothing about the current data and buried the one real unfixable finding
under a count of 8/10.

**The fix is a category, not a verdict change.** v2 introduces a third result
class, `REFUTED`: carried, printed at the same weight as a FAIL, excluded from
the PASS/FAIL denominator, and reported separately in the summary and the JSON.
It is **not** converted to PASS. The claim still fails to hold, and the
refutation is preserved in full with its engine citations:

* `FPhysAssetCreateParams::MinBoneSize = 20.0f` — `PhysicsAssetUtils.h:46`
* The tested quantity is the **AABB diagonal of the mesh vertices
  dominant-weighted to that bone**, not a bone length —
  `PhysicsAssetUtils.cpp:160-177` (`return BoneBox.GetExtent().Size();`),
  fed by `CalcBoneVertInfos(..., EVW_DominantWeight, ...)` at `:307`
* The mechanism is **weld to parent**, not skip —
  `PhysicsAssetUtils.cpp:325-353` merges upward; `:379-398` `ShouldMakeBone`
* `bWalkPastSmall` (`PhysicsAssetUtils.h:54`, `:105`) is **dead** — declared,
  never read
* `hand_L/R` (span 12.06 cm, R 2.6 → diagonal ≈ 14 cm) and `neck`
  (span 10.05 cm, R 6.0 → diagonal ≈ 19.7 cm) sit in the danger band, and the
  table *wants* both as real bodies

**Still open.** One run of `physics_apply_ue_v2.py` in the editor prints the
body list UE actually produced, which settles it. This pass cannot close that.

### 1.4 What was *not* done

No number was tuned to make a check pass. C4 changed because the check stopped
measuring an artefact nobody applies. The mass figure changed because the
inherited one was an arithmetic error. C10 changed category, not conclusion.

---

## 2. The single agreed mass figure

> ## **42.000 kg — the design target, carried by the 18 live `QueryAndPhysics` bodies.**

**Why this one.** It is the only figure in the history that was ever
*chosen*: `physics_table_gen.py` normalised to it, and it is the value
`out\physics_table_24.json` declares as `total_mass_kg`. The other three are
arithmetic consequences of how that column was built, not decisions.

**The three retired figures**, all recorded in
`out\physics_apply_params_v2.json → mass_figure_not_in_use` so nobody
re-quotes them:

| figure | what it was | why it is not the number |
|---|---|---|
| **41.998 kg** | inherited column summed over all 24 rows | float sum of a column normalised over rows that carry no shape |
| **38.385 kg** | `42 × V_qap/V_all`; the column over QAP rows only | the arithmetic consequence of that same error — the bug's output, not a target |
| **25.747 kg** | what Chaos would compute at the default 1.0 g/cm³ | a consequence of the capsule **volumes**, not a chosen target |

**The Chaos figure needs its own sentence, because it is the one most likely to
be mistaken for a rival.** Chaos derives body mass from shape volume × density.
At UE's default 1.0 g/cm³ the 18 capsules weigh 25.747 kg. Making that 42.000 kg
would need density **1.632 g/cm³** (1 632 kg/m³). Nothing sets that anywhere.
So the 42.000 kg figure is a **design record**, and it is the *shape volume* that
is physically real, not the mass.

### 2.1 Mass is documentation, and saying so is the point

```
$ grep -rn "SimulatePhysics" Source/GrandpaNight/*.cpp Source/GrandpaNight/*.h
0 hits
```

**Nothing in this project simulates the PhysicsAsset.** The bodies are
kinematic; `GNThreat.cpp:110` pins the mesh to `PhysicsActor`, `:163-167` sets
`ECC_PhysicsBody → ECR_Ignore` and the other channels, `:206` re-applies the
table through `ApplyEndoskeletonCollision()`, and `:121-126` records that the
animation rewrites the body transforms every frame. `CharacterMovement` uses the
R44/H96 capsule from `GNThreat.cpp:44`, never the asset.

Therefore: **tuning this number would change nothing at runtime.** It is
recorded because a *future* change that enables simulation must start from a
correct figure — not because moving it would move anything today. The
distribution is otherwise sound: heaviest single body 15.43 % (`head`, allowed
for a cast-iron skull), COM at **0.621 H** with zero lateral offset, fully
enclosed by the movement capsule, no float and no tip mechanism available even
in principle.

---

## 3. The joint-overlap figure

**True overlap is `total − span`, geometrically.** `Length` already contains
`+2 × 1.5 cm`, so `physics_table_gen.py:276`'s `max(0, total − span) + 2×OVERLAP`
double-counts it.

Measured across the 13 `QAP→QAP` chain joints:

| | value | count |
|---|---|---|
| chain joints | **+3.00 cm** | 12 |
| **pelvis** | **+10.00 cm** | 1 |

**Pelvis is different by construction, not by accident.** Its span is 7.00 cm
and its radius 8.50 cm, so `span − 2R + 2·overlap = −7.00` clamps to `Length = 0`.
The capsule becomes a pure **17.00 cm sphere**, which is longer than the bone it
represents, hence 10.00 cm of overlap with its children.

### 3.1 ⚠ The proposed production comment would be wrong — twice

`cloth_physics_plan_2026-09-28.md` §5.2 reports that `GNThreat.cpp:140-146`
justifies `ECR_Ignore` with *"the rebuild's own body table has consecutive
capsules overlapping by ~10 cm at the knee and ~11 cm at the hip"*, and proposes
correcting it to:

> *"This table's measured overlaps are **+6.0 cm at every chain joint** and
> **+13.0 cm at the pelvis**."*

**Both numbers in that replacement are wrong.** The true values are **+3.00 cm**
and **+10.00 cm**. Applying that edit would replace a stale comment with a
differently-wrong one, and would assert a *uniformity* that does not exist —
which is the more damaging half, because a reader would then stop looking for
the pelvis case.

The comment's **conclusion is unaffected**: the overlaps are harmless precisely
because that line sets `Ignore`. Only the numbers are stale.

**I did not edit `GNThreat.cpp`** — it is production C++ and outside this lane's
ownership. Recommended replacement text, for whoever owns it:

```
//   table's capsules overlap by 3.0 cm along the chain, and 10.0 cm at the
//   pelvis, whose length clamps to zero and leaves a 17.0 cm sphere.
```

---

## 4. ⚠ NEW BLOCKER: the cloak pin is not in the shipped FBX

This was not on the brief. It was found while validating the pin weighting the
cloth plan needs, and it blocks the pin completely.

**The claim under test.** `out\cloth_split_report.json` records `GN_ClothPin`
re-authored on the cloak: **2 757 verts, 26.69 % of the sheet, 158 distinct
weights, 0.1700…1.0000.** The brief's premise is that this pin feeds the cloth
asset.

**The finding.** A string scan of `out\GN_Cloak_Sim.fbx` found `LayerElement`
24×, `LayerElementNormal`/`UV`/`Material` present — and `LayerElementWeight`
**0×**, `GN_ClothPin` **0×**. A string count alone cannot distinguish *absent*
from *encoded elsewhere*, so the file was **imported back into an empty scene**:

```
  mesh GN_Cloak_Sim: 10330 verts
  vertex groups      : 6  pelvis, spine_01, spine_02, spine_03, clavicle.L, clavicle.R
  GN_ClothPin        present=False  weighted verts=0
```

**The `.blend` is correct; the exporter is the problem.** `GN_ClothPin` is
present in `GN_Endo_v47_ClothSplit.blend` with all 2 757 verts and 158 distinct
values. Three controls, `pin_name_mechanism_test.py`:

| control | result |
|---|---|
| **A** — pin as vertex group `GN_ClothPin`, armature exported | **DROPPED** |
| **B** — the same 2 757 weights written into the **existing** bone group `head` | **SURVIVES**, all 2 757 verts |
| **C** — as-is, armature excluded from export | **DROPPED** |

> **ROOT CAUSE: Blender 5.2's FBX exporter emits a vertex group only when its
> name matches an armature bone.** The 6 survivors are exactly the bone-named
> groups with non-zero weight; the 17 missing ones are bone-named but
> zero-weight; the pin is non-zero-weight but not bone-named. A simple 2×2
> predicts all 24. The loss is silent — no warning, no error, a smaller file
> that looks fine.

> **Self-correction, recorded because it nearly produced a false negative:** an
> earlier version of control B renamed the group via
> `vertex_groups.new(name="head")`. `head` **already existed** as a zero-weight
> group, so this created `head.001`, put the weights somewhere nothing reads,
> and the test reported "still lost" — the opposite of the truth. The fixed
> control writes into the existing group and asserts in memory that 2 757 verts
> landed *before* exporting.

**Renaming the pin to a bone name is not the fix**, for two independent reasons:
it would collide with that bone's skin weight, and the solver does not want a
bone name anyway — see below.

### 4.1 The name is a *second, independent* blocker

`SimulationMaxDistanceConfigNode.h:24-25`:

```cpp
UPROPERTY(EditAnywhere, Category = "MaxDistance Properties", ...)
FChaosClothAssetWeightedValue MaxDistance = { true, 0.f, 100.f, TEXT("MaxDistance") };
```

The 4th field is the **weight-map name the node looks up**. A map called
`GN_ClothPin` is simply not found, and the header's own fallback at `:20-22`
then applies: *"Otherwise all particles are considered to have a zero weight,
and only the Low value is meaningful."* With `Low = 0` that is a **completely
unpinned cloak**, which falls off the character on the first frame.

Interpolation, same header `:20-22`: weight 1 → `High` (100 cm from the animated
position, effectively kinematic); weight 0 → `Low` (0 cm, free). `:28-31` adds
`InKinematic` on top.

**So even a perfect export would have produced a silently unpinned cloak.**

### 4.2 The fix, built and verified

Carry the pin in a **vertex-colour channel** named `MaxDistance`. Colour layers
are per-corner mesh data, not bone-addressed, so FBX always keeps them.
`cloth_pin_carrier_build.py` adds the channel alongside the existing group —
additive, reversible, and **the `.blend` on disk is never saved** — then exports
and verifies by round trip:

```
  -> E:\GNight\_staging\blender\out\GN_Cloak_Sim_PinFix.fbx (2784268 bytes)
      LayerElementColor      2
      MaxDistance            1

  checked 10330 vertex indices (all of them: yes)
  pinned recovered       : 2757 / 2757
  pinned verts lost      : 0
  unpinned verts gained  : 0
  max |source - recovered| = 0.003432 at vertex 10002
  8-bit colour step        = 0.003922
  ==> VERIFIED                                    (exit 0)
```

Residuals are within 8-bit colour quantisation, which is expected and harmless:
the pin is a 0…1 weight and the solver interpolates it.

> **The original `out\GN_Cloak_Sim.fbx` is NOT overwritten.** It is the
> 65/65-verified artefact for the topology work and must stay reproducible.

> ⚠ **The same class of silent loss now moves to the UE side.** The FBX importer
> **must have vertex colours enabled**, or `MaxDistance` is dropped on import
> and the pin reverts to zero — with no error. That is read 7 in §6.4.

---

## 5. The Chaos Cloth asset plan

Executable in **one editor window**, after §6's restart. Every node and property
name below was read from the engine source in this install, not from memory.

### 5.0 Read this first: in 5.8 the cloth asset is **Dataflow-backed**

This changes the shape of the whole task, and a plan written against the 4.x/5.0
UI would be wrong here.

* `UChaosClothAsset` carries `UPROPERTY(EditAnywhere, Category="Dataflow")
  FDataflowInstance DataflowInstance` — `ClothAssetBase.h:456-457`
* `HasDataflow()` is `GetDataflow() != nullptr` — `ClothAssetBase.h:322-324`
* `Skeleton` and `PhysicsAsset` are gated `EditCondition = "!HasDataflow()"` —
  `ClothAsset.h:244-249`. **On a Dataflow-backed asset those detail-panel fields
  are inert.**
* `bHasDataflowAsset` is `UE_DEPRECATED(5.8, "Use HasDataflow instead.")` —
  `ClothAssetBase.h:512-514`

**So the simulation parameters are not asset properties. They are nodes in a
Dataflow graph.** The node library is `ChaosClothAssetDataflowNodes`, which is
already a declared dependency of the editor shell (§7).

Templates on disk to start from: `DF_SkeletalMeshClothTemplate.uasset`,
`DF_ClothSolver.uasset`, `DF_EmptyClothAssetTemplate.uasset`.

### 5.1 Engine defaults, so the plan states deltas

Read from `CollectionClothFabricFacade.h:11-27` and `CollectionClothFacade.h:27-32`:

| constant | default | node |
|---|---|---|
| `FDefaultSolver::Gravity` | `(0, 0, −980.665)` cm/s² | `SimulationGravityConfig` |
| `FDefaultSolver::AirDamping` | `0.035` | `SimulationDampingConfig` |
| `FDefaultSolver::TimeStep` | `0.033` s | `SimulationSolverConfig` |
| `FDefaultFabric::Damping` | `0.1` | `SimulationDampingConfig` |
| `FDefaultFabric::SelfCollisionThickness` | `0.5` **per side** | `SimulationSelfCollisionConfig` |
| `FDefaultFabric::SelfFriction` | `0.0` | `SimulationSelfCollisionConfig` |
| `FDefaultFabric::CollisionThickness` | `1.0` | `SimulationCollisionConfig` |
| `FDefaultFabric::Friction` | `0.8` | `SimulationCollisionConfig` |
| `FDefaultFabric::Density` | `0.35` | `SimulationMassConfig` |
| `SelfCollisionDisableNeighborDistance` | `5` (int, 1–10) | `SimulationSelfCollisionConfig` |
| `SelfCollisionStiffness` | `0.5` | `SimulationSelfCollisionConfig` |
| `NumIterations` / `MaxNumIterations` | `1` / `6` | `SimulationSolverConfig` |
| `bEnableSimpleColliders` / `bEnableComplexColliders` | `true` / `true` | `SimulationCollisionConfig` |
| `bEnableSkinnedTriangleMeshCollisions` | `true` | `SimulationCollisionConfig` |

> ⚠ **Factor-of-two trap, and it is in the spec the plan inherits.**
> `SimulationSelfCollisionConfigNode.h:29-30` states: *"The self collision offset
> **per side**. Total thickness of cloth is 2× this value."*
> `cloth_physics_plan_2026-09-28.md` §4.3 carries forward
> `GN_chaos_cloth_spec_v43.md`'s *"Cloth thickness 0.3 cm"* and *"self-collision
> Distance 0.6 cm"* without resolving which side they are on.
> **For a 0.3 cm total cloth thickness, `SelfCollisionThickness` = 0.15, not
> 0.3.** Set 0.3 and the cloak is twice as thick as specified.

### 5.2 Step 1 — import the cloak

1. `GN_Cloak_Sim_PinFix.fbx` → SkeletalMesh, skeletal, `GN_Endo` skeleton.
2. **FBX importer: `Import Vertex Colors` = ON.** Non-negotiable — see §4.2.
3. Name it `SK_GN_Cloak_Sim`.
4. Verify after import: the mesh has a vertex-colour channel named
   **`MaxDistance`**, and its **R** channel is non-zero on **2 757** vertices
   out of 10 330. Zero non-zero here ⇒ the importer dropped it, stop and re-import.

### 5.3 Step 2 — the Dataflow graph

Author against `DF_SkeletalMeshClothTemplate.uasset`. Node order, with the
values this design needs. **Values marked ⚙ are design choices, not engine
defaults**; the rest are left at default deliberately.

| # | node | setting | value | why |
|---|---|---|---|---|
| 1 | `SkeletalMeshImport` | source | `SK_GN_Cloak_Sim` | the cloak only |
| 2 | `AddWeightMap` | name | **`MaxDistance`** | **the exact name `SimulationMaxDistanceConfigNode.h:25` looks up** (§4.1) |
| 3 | `SimulationGravityConfig` | `GravityScale` | `1.0` (default) | full gravity. A wet cloak should hang, not float. Do **not** use `bUseGravityOverride` — the world already applies gravity, and overriding would double it |
| 4 | `SimulationDampingConfig` | `DampingCoefficient` | ⚙ `0.15` | default is `0.035`. Grandpa moves fast and the Charge is violent; a little extra damping stops the hem oscillating. **Raise, never lower** — lower damping is the main cause of a cloak that never settles |
| 5 | `SimulationSolverConfig` | `NumIterations` | ⚙ `6` | default `1`, `MaxNumIterations` `6`. A cape that stretches into a sheet reads as cloth that is not there. More iterations = stiffer without the instability that stiffness *parameters* would cause |
| 6 | `SimulationCollisionConfig` | `bEnableSimpleColliders` | `true` | default. Keep |
| 7 | `SimulationCollisionConfig` | `bEnableComplexColliders` | `true` | default. **Do not disable** — the endoskeleton is thin metal tubing, and simple colliders will miss it |
| 8 | `SimulationCollisionConfig` | `bEnableSkinnedTriangleMeshCollisions` | `true` | default. Required, since the skeleton moves |
| 9 | `SimulationCollisionConfig` | `CollisionThickness` | ⚙ `0.5` | default `1.0`. The endoskeleton tubes are thin; 1.0 cm of offset makes the cloak float off the frame. 0.5 keeps contact without hover |
| 10 | `SimulationSelfCollisionConfig` | `bUseSelfCollisions` | `true` | `VisibleAnywhere`, already true |
| 11 | `SimulationSelfCollisionConfig` | `SelfCollisionThickness` | **`0.15`** | **per side** → 0.30 cm total, matching the 0.3 cm spec. See the §5.1 trap |
| 12 | `SimulationSelfCollisionConfig` | `SelfCollisionStiffness` | ⚙ `0.2` | default `0.5`. **Lower is the anti-explosion setting.** Self-collision is a stiff constraint fighting the solver; 0.5 on a 10 330-vert sheet is the usual cause of a cape that detonates on frame one. 0.2 still stops the hem passing through itself on the Charge, which is the stated purpose |
| 13 | `SimulationSelfCollisionConfig` | `SelfCollisionDisableNeighborDistance` | ⚙ `3` | default `5`. This disables self-collision between vertices within an N-ring. The cloak is finely tessellated, so 5 skips genuine neighbours *and* lets the hem interpenetrate. 3 is tighter without becoming expensive |
| 14 | `SimulationSelfCollisionConfig` | `bUseSelfIntersections` | leave default | this is the `Experimental` category. **Left alone deliberately** — see §7.2 |
| 15 | `SimulationMaxDistanceConfig` | `MaxDistance` | leave `Low=0`, `High=100` | the node interpolates these by the `MaxDistance` weight map (§4.1). This is the **entire pin mechanism** — there is no separate "pin" toggle |
| 16 | `SetPhysicsAsset` | asset | the 24-body asset | binds cloth↔body collision. **Deferred to the second session** — see §5.6 |
| 17 | `Terminal` / `MakeClothAsset` | output | `CA_GN_Cloak` | |

**Reading the pin result.** `cloth_split_report.json` gives the authored
profile, and it maps directly onto node 15:

| authored band | z range (m) | verts | solver effect at `MaxDistance` |
|---|---|---|---|
| weight 1.0 | `z ≥ 1.4102` | 1 248 | `High` = 100 cm from the animated position ⇒ effectively **kinematic** |
| linear 1.0 → 0.0 | `1.2952 … 1.4102` | 1 509 | interpolated, a graded shoulder |
| weight 0 | `z < 1.2952` | 7 573 | `Low` = 0 cm ⇒ **free** (the hem) |

That is a 26.69 % pinned share on a **cloak**, taken at the shoulder ring — not
on the hood crown, which is where the original 481-vert pin sat and which would
have pinned the wrong sheet entirely.

### 5.4 Step 3 — verify the pin before anything else

This is the read that matters most, and it is cheap:

1. Open the cloth graph, select the `MaxDistance` weight map, and confirm the
   editor reports a non-empty map.
2. In the cloth viewport, switch the debug draw to **Max Distance / Kinematic
   vertices**. The 1 248 fully-pinned verts must sit on the **shoulders**, and
   the hem must be visibly free.
3. Play. The cloak must hang from the shoulders and swing. **If the whole sheet
   collapses**, the weight map did not bind — go back to §4.1, the name is
   wrong or the importer dropped the colour channel. This is the single most
   likely failure and it fails *silently*.

### 5.5 Step 4 — how `GN_Hood_Rigid` is excluded, not merely unpinned

**Decision, already established and re-confirmed from disk:** the hood is a
closed **torus** — χ = 0, **0 boundary edges**, genus 1, 0 free rims
(`cloth_split_report.json`). A solver has nothing to hang from, so the tube
cinches shut. It is **bone-driven**, not simulated.

The distinction the brief asks for, made concrete:

| approach | why it is wrong |
|---|---|
| **Leave the hood in the cloth asset, unpinned** | an unpinned closed surface with no boundary has no anchor. Under gravity it collapses onto itself and the solver fights it. This is the failure mode, and it is why the plan §1.1 chose option B |
| **Leave it in and pin it** | you have built a simulation for geometry that must not move. It will still jitter, still cost solver time, and still collide wrongly |
| ✅ **Keep it out of the asset entirely** | the cloth asset contains only `GN_Cloak_Sim`. `GN_Hood_Rigid` is never imported as a sim mesh |

**Concretely, three mechanisms, in order of strength:**

1. **Primary — it is a separate file.** `GN_Cloak_Sim_PinFix.fbx` contains only
   the cloak; `GN_Hood_Rigid.fbx` is a separate export and is **not** fed to
   `SkeletalMeshImport`. The hood cannot enter the asset because it is never
   offered.
2. **Belt-and-braces — assert it after the graph is built.** Read the cloth
   asset's simulation-mesh vertex count: it must be **10 330** (the cloak).
   The hood is 6 372. Any other number means the wrong mesh got imported, and
   16 702 means both did.
3. **In the skeletal mesh — the hood stays on `head`.** `GN_Hood_Rigid` is
   imported as a static piece skinned to the `head` bone with **no cloth
   section and no physics asset**. It is then bone-driven, which is the design.

**Do not** "temporarily" include the hood to get the cloak working. The failure
is silent — it will not error, it will simply cinch.

### 5.6 What is deliberately deferred, and why

**`SetPhysicsAsset` (node 16) is a second session.** The reason is specific and
already on record: `PHYSICS_REBUILD.md:382` records that
`UPhysicsAsset::PostLoad` rebuilds `BodySetupIndexMap`, so the level must be
closed and reopened before the bodies are queryable. Getting the cloak to hang
correctly does not depend on it. Do node 16 only after the physics table has
been applied and the editor has been restarted once.

**And the honest risk on that node, which is unresolved:** `GNThreat.cpp:163-167`
sets `ECC_PhysicsBody → ECR_Ignore` on the mesh. It is **`UNVERIFIED`** whether
Chaos Cloth consults that channel table at all — `cloth_physics_plan_2026-09-28.md`
§5.3 says so explicitly, and this pass does not resolve it. Cloth's internal
collision against a PhysicsAsset may be a pure geometry test with no channel
query at all. So the cloth may collide with the body correctly, or may not.
**Settling it needs a PIE run**, which has never happened on this machine
(`AGENTS.md` §4: 0 PIE markers across all 12 logs). If the cloak passes through
the legs in PIE, that is the first thing to check.

---

## 6. The `.uproject` diff and the restart order

### 6.1 The diff — UNAPPLIED

Generated mechanically by `make_cloth_plugin_diff.py` from the real file, not
hand-written. The hunk header is computed; **do not retype it.**

```diff
--- a/NightWithGrandpa.uproject
+++ b/NightWithGrandpa.uproject
@@ -73,6 +73,10 @@
 				"Win64",
 				"Linux"
 			]
+		},
+		{
+			"Name": "ChaosClothAssetEditorCore",
+			"Enabled": true
 		}
 	],
 	"TargetPlatforms": [
```

Tabs are literal tabs; the file is CRLF.

**Validation of the patched result, all measured:**

| assertion | result |
|---|---|
| `json.loads` on the patched text | **parses** |
| `Plugins` count | 11 → **12** (+1, exactly one entry) |
| `Modules` count | 1 → **1** unchanged |
| `TargetPlatforms` | unchanged |
| every pre-existing plugin entry byte-identical | **True** |

> **One entry is sufficient, and adding the node plugin separately is
> redundant.** `ChaosClothAssetEditorCore.uplugin` declares **9** dependencies,
> and `ChaosClothAssetDataflowNodes` is one of them (`:42-45`). The node plugin
> is a *library of Dataflow node types* consumed by the editor's graph — it
> contains no editor, no asset type and no window. One entry, not two: two
> sources of truth for one plugin is the drift class recorded at
> `Research\reaper_halo_resolution_2026-09-28.md` §5b.
>
> **Do not** enable `ChaosClothAssetEditor`: its own `FriendlyName` is
> *"Chaos Cloth Asset Editor (Deprecated)"*, its `Modules` array is empty, and it
> drags in the USD path.

> **Hunk-header note.** `restart_window_2026-09-28.md` §6.4 records this hunk as
> `@@ -73,6 +77,10 @@`; difflib computes `@@ -73,6 +73,10 @@`. The **four added
> lines are identical** — the two headers differ only in where the generator
> places the new-file start line. Apply the content, and prefer
> `python make_cloth_plugin_diff.py --apply-copy <dir>` over either, so the
> pre/post copies you diff are the ones that were actually validated.

### 6.2 Restart order — kill → apply → build → relaunch

**Order is not optional and apply-then-kill is wrong.** The editor rewrites
`.uproject` on save; the two race. `rebuild_and_launch.ps1:9` kills first.

| # | step | who | note |
|---|---|---|---|
| 0 | **Close the editor** | editor lane | must be closed *before* the `.uproject` edit |
| 1 | Apply the §6.1 diff | orchestrator | one entry, nothing else |
| 2 | Run `_staging\rebuild_and_launch.ps1` | editor lane | **do not hand-roll a UBT call.** A live editor holds the Live Coding mutex and any UBT run after it fails in <1 s with `Unable to build while Live Coding is active` and **zero compile errors** |
| 3 | Verify §6.4 | editor lane | before opening any cloth editor |
| 4 | Import `GN_Cloak_Sim_PinFix.fbx` (§5.2) | cloth lane | vertex colours **ON** |
| 5 | Build the cloth asset (§5.3) | cloth lane | |
| 6 | Verify the pin (§5.4) | cloth lane | |
| 7 | *Second restart*, then `SetPhysicsAsset` (§5.6) | physics lane | needs the `PostLoad` / `BodySetupIndexMap` rebuild |

> ⚠ **`PackageRestoreData.json` must be re-armed to `RestoreEnabled: false`
> before launch** — `rebuild_and_launch.ps1:24-32` does it. With `true`, the
> editor restores autosaves on the game thread, never enters `FEngineLoop::Tick`,
> binds `:8000` and never services HTTP, so **every MCP call times out** while
> looking healthy. The restart doc recorded it as `true` and therefore *armed*
> at the time of writing.

### 6.3 Baseline confirmed on the current boot log

Measured directly, so read 1's "expect 3" is anchored to something this pass
checked rather than inherited:

```
$ Select-String -Path Saved\Logs\NightWithGrandpa.log `
    -Pattern 'LogPluginManager: Mounting Engine plugin (ChaosClothAssetEditorCore|ChaosClothAssetDataflowNodes|MeshResizing|ChaosClothAsset)$'
  ...LogPluginManager: Mounting Engine plugin ChaosClothAsset
$ (Select-String ... -Pattern 'LogPluginManager: Mounting Engine plugin').Count
  299
```

So **`ChaosClothAsset` is already mounted** and the other **three are not** —
which is the whole point of the diff, and why the expectation after the restart
is **3 new mount lines** and a total of **302**.

Note the distinction, because two documents phrase it differently and both are
right: "in `.uproject`" and "mounted" are different questions. `make_cloth_plugin_diff.py`
reports **0 of the 9** dependencies named in `.uproject`, while the log shows
**7 of 9 already mounted** — they arrive by other routes. The recommendation is
unaffected: the three that are missing are exactly the three the diff adds.

### 6.4 Verification reads that prove each step landed

Each of these is a log line or a count, not "looks right".

| # | after | read | expect |
|---|---|---|---|
| 1 | step 2 | `Select-String -Path Saved\Logs\NightWithGrandpa.log -Pattern 'LogPluginManager: Mounting Engine plugin (ChaosClothAssetEditorCore\|ChaosClothAssetDataflowNodes\|MeshResizing)$'` | **exactly 3 hits**, one per name. Fewer ⇒ the diff did not land or the editor was not restarted. **The most important read here** |
| 2 | step 2 | `Select-String … -Pattern "InternalLoadLibrary: 'ChaosClothAssetEditor('"` | **1 hit**, and the DLL path must be `…/Engine/Plugins/ChaosClothAssetEditorCore/Binaries/Win64/UnrealEditor-ChaosClothAssetEditor.dll`. Anywhere else ⇒ the wrong plugin got enabled |
| 3 | step 2 | `Select-String … -Pattern 'Failed to load.*ChaosCloth\|Missing.*ChaosCloth'` | **0 hits**. A dependency that fails to load is invisible to read 1 |
| 4 | step 2 | mount count | 299 → **302** (+`EditorCore`, +`DataflowNodes`, +`MeshResizing`). Any other delta means something else changed |
| 5 | step 2 | the script's last line | `rebuild_and_launch.ps1:48` prints `MCP serving (HTTP 200)` only on a real 200. `MCP NOT serving` ⇒ the `PackageRestoreData` re-arm did not hold |
| 6 | step 2 | navmesh did not regress | boot log still shows `LogNavigationDataBuild … agent radius 44.0`. The restart is a `SetConfig` path and could in principle disturb it |
| 7 | step 4 | the imported mesh's vertex colours | a channel named **`MaxDistance`**, non-zero on **2 757** of **10 330** verts. **0 ⇒ the importer dropped it; stop** |
| 8 | step 6 | cloth debug draw, Max Distance | 1 248 kinematic verts on the **shoulders**; hem free |
| 9 | step 6 | play | cloak hangs from the shoulders. Whole sheet collapsing ⇒ weight map unbound (§5.4) |

> **Read 7 and read 8 are the ones this pass earned.** Everything above them
> could pass while the pin is still absent, because the failure is silent at
> every layer above it.

---

## 7. `MeshResizing`, and whether `ChaosClothAssetEditorCore` is worth it

### 7.1 The risk, stated plainly

`MeshResizing.uplugin` on disk:

```json
"EnabledByDefault": false,
"IsExperimentalVersion": true,
"Modules": [
  { "Name": "MeshResizingCore",           "Type": "Runtime" },
  { "Name": "MeshResizingDataflowNodes",  "Type": "Runtime" },
  { "Name": "MeshResizingEditorTools",    "Type": "Editor"  }
]
```

**You are adding an experimental plugin to the project to get the cloth
editor.** `ChaosClothAssetEditorCore.uplugin:64-67` hard-requires it; there is no
supported way to take the editor without it.

The specific worry, and it is a real one: **two of its three modules are
`Runtime`**, not `Editor`. They are reached only through an `Editor`-typed
parent, so a cook *should* skip them — `ChaosClothAssetEditorCore`'s own two
modules are both `Type: "Editor"`. **That is reasoning, not a measurement.**
It is marked `UNVERIFIED` for a cook in `restart_window_2026-09-28.md` §7 item 2
and remains so here. If this ever matters, a real cook is the only answer.

Its 4 own dependencies — `Dataflow`, `GeometryCollectionPlugin`,
`GeometryProcessing`, `HairStrands` — are all already mounted per the boot log,
so it pulls nothing else new.

### 7.2 Is it worth it? Yes — with the cost stated

**The dependency is unavoidable.** The editor shell is the only route to a
cloth asset, and it requires `MeshResizing`. The real question is not *whether*
to accept the experimental flag but *what it is buying*.

It is buying: a working Dataflow cloth editor, which is the only way to set
gravity, damping, collision and the pin weighting that §5.3 needs. The
alternative is authoring a cloth asset with no editor at all, which on 5.8 means
hand-building a Dataflow graph — not a realistic option.

**What the risk is *not*.** It cannot affect a build target through the editor
lane, because the reachable modules are `Editor`-typed. It is a packaging-hygiene
concern for a future cook, not a correctness concern for the editor session, and
not a runtime concern for a project that is distributed to friends rather than
shipped.

**Recommendation: accept it, and record the cook as an open item.** The
alternative — no cloth editor — costs far more than an experimental flag on an
editor-only plugin costs.

**The related experimental risk that is *not* worth taking.** In
`SimulationSelfCollisionConfigNode.h:145-166`, `bUseSelfIntersections`,
`bUseGlobalIntersectionAnalysis`, `bUseContourMinimization` and
`SelfCollisionProximityStiffness` all sit in `Category = "Experimental"`. The
node has **two variants** and the second set defaults to `false`. The plan
(§5.3 node 14) leaves these alone deliberately: self-intersection resolution is
a second experimental surface stacked on top of the first, and for a cape whose
stated requirement is *"must not explode"* the conservative path is the stable
subset. If the hem still interpenetrates visibly, that is when to reach for it.

---

## 8. What I could NOT verify without the editor

Stated plainly, so none of it is cited as done.

| # | item | why it needs the editor |
|---|---|---|
| 1 | **C10** — whether `hand_L/R` and `neck` survive as real bodies | the tested quantity is a per-bone mesh AABB diagonal (`PhysicsAssetUtils.cpp:160-177`), not a bone length. One run of `physics_apply_ue_v2.py` prints the body list UE actually produced. **The single question this pass cannot close** |
| 2 | That `ChaosClothAssetEditor` opens a working cloth editor on 5.8.3 | the `.uplugin` graph is proven from disk; the UI is a runtime question |
| 3 | That the 24-body table applies, and that the two "danger band" bones are queryable | the applier has never been executed. `PostLoad` also needs a second launch (§5.6) |
| 4 | That `MeshResizing` survives a **cook** | its `MeshResizingCore` and `MeshResizingDataflowNodes` are `Runtime`. Should not cook; **not proven** |
| 5 | Whether Chaos Cloth consults `ECC_PhysicsBody` | `GNThreat.cpp:163-167` sets `Ignore`; whether cloth honours it is `UNVERIFIED` in the source's own comment (§5.3) and needs PIE |
| 6 | That the pin binds in the solver | the FBX is verified to carry `MaxDistance`; whether UE's importer keeps it, and whether the node matches the name, is read 7 and read 8 |
| 7 | Any visual verdict on the cloak | the exposure trap applies — a single unadapted frame is not measurable (`Research\CAPTURE_EXPOSURE_ARTIFACT.md`) |
| 8 | Whether PIE has ever run | not in this lane, and `AGENTS.md` §4 records 0 PIE markers across all 12 logs |

**Also not done, deliberately:** `GNThreat.cpp` was read but **not edited**, so
the §3.1 stale comment is still stale. `NightWithGrandpa.uproject` was read but
**not modified**. No `.uasset` was created or modified. No `.blend` was created
or modified — the pin carrier is added in memory and the file on disk is
untouched.

---

## 9. Files

| file | what |
|---|---|
| `_staging\blender\physics_table_verify_v2.py` | **the fixed auditor.** 9 PASS / 0 FAIL / 1 REFUTED. Emits `out\physics_apply_params_v2.json`, `out\physics_audit_v2.json` |
| `_staging\blender\pin_name_mechanism_test.py` | the three controls that root-caused the FBX pin loss |
| `_staging\blender\fbx_roundtrip_probe.py` | imports the shipped FBX and reports what actually arrives |
| `_staging\blender\pin_export_diag.py` | separates data-defect from export-defect |
| `_staging\blender\pin_carrier_fix_test.py` | validates the colour-channel fix, all 10 330 indices |
| `_staging\blender\cloth_pin_carrier_build.py` | **builds `out\GN_Cloak_Sim_PinFix.fbx`**, verified 2 757/2 757, exit 0 |
| `_staging\blender\make_cloth_plugin_diff.py` | **generates and validates the `.uproject` diff** |
| `_staging\blender\out\GN_Cloak_Sim_PinFix.fbx` | **the cloak with a solver-readable pin.** NEW |
| `_staging\blender\out\cloth_pin_carrier.json` | its verification numbers |
| `Research\physics_cloth_apply_2026-09-28.md` | this file |
| `physics_table_verify.py`, its two `out\*.json`, `out\GN_Cloak_Sim.fbx`, the source `.blend` | **untouched**, left reproducible |

**Blender's MCP bridge on `127.0.0.1:9876` was down** for this whole pass, so
every Blender-side script was validated with
`blender --background --factory-startup --python …` on **Blender 5.2.1 LTS**,
as the brief required. Nothing was silently skipped.

**Two of my own errors are recorded above rather than quietly corrected**,
because both would have produced a confident wrong answer: control B's
`head.001` false negative (§4), and a first fix-test run that compared
per-**loop** colour data by **vertex** index and then ranged over
`range(len(src))` = 2 757 indices instead of all 10 330 — which made "0 lost,
0 spurious" vacuous. Both are fixed in the shipped scripts.
